"""Tests for VIA client operations: decrypt_asymmetric, key gen, query, recover.

Tests cover:
- TestDecryptAsymmetric: roundtrip decryption with asymmetric moduli (CLI-03 foundation)
- TestKeyGeneration: fresh per-query key generation (CLI-01)
- TestQueryConstruction: query structure and c_rot decryption (CLI-02)
- TestRecover: recover noiseless answer (CLI-03)
- TestProtocol: PIRClient conformance and error handling
"""

import math

import pytest

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RGSWCiphertext,
    RingSwitchKey,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.modswitch import mod_switch
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import (
    decrypt,
    decrypt_asymmetric,
    encode,
    encrypt,
    keygen,
)
from pir.primitives.sampling import DeterministicSampler
from pir.via.params import TOY_I, TOY_J, TOY_PARAMS, VIAAnswer, VIAPublicParams


class TestDecryptAsymmetric:
    """Tests for the decrypt_asymmetric primitive (CLI-03 foundation)."""

    def _make_asymmetric_ct(
        self, msg_coeffs: list[int], seed: bytes = b"test-decrypt-asym",
    ) -> tuple[ModSwitchedCiphertext, SecretKey]:
        """Helper: encrypt msg under S2 at q2, then asymmetric modswitch to (q3, q4)."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(seed)
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)
        msg = PolynomialRing.from_coefficients(msg_coeffs, p.n2, p.p)
        encoded = encode(msg, p.q2, p.p)
        ct = encrypt(encoded, sk2, sampler, p.n2, p.q2)
        ms_ct = mod_switch(ct, p.q3, p.q4)
        return ms_ct, sk2

    def test_noiseless_roundtrip(self) -> None:
        """Encrypt known plaintext, asymmetric modswitch, decrypt_asymmetric recovers it."""
        msg_coeffs = [(i * 17 + 3) % 256 for i in range(TOY_PARAMS.n2)]
        ms_ct, sk2 = self._make_asymmetric_ct(msg_coeffs)
        result = decrypt_asymmetric(ms_ct, sk2, TOY_PARAMS.q3, TOY_PARAMS.q4, TOY_PARAMS.p)
        assert result.coefficients == msg_coeffs

    def test_known_plaintext_values(self) -> None:
        """Decrypt_asymmetric recovers constant-1 plaintext [1, 0, ..., 0]."""
        msg_coeffs = [1] + [0] * (TOY_PARAMS.n2 - 1)
        ms_ct, sk2 = self._make_asymmetric_ct(msg_coeffs, seed=b"known-plain")
        result = decrypt_asymmetric(ms_ct, sk2, TOY_PARAMS.q3, TOY_PARAMS.q4, TOY_PARAMS.p)
        assert result.coefficients == msg_coeffs

    def test_rekey_s2_from_q2_to_q3(self) -> None:
        """S2 generated at q2 is internally reduced to q3 by decrypt_asymmetric."""
        msg_coeffs = [42] + [0] * (TOY_PARAMS.n2 - 1)
        ms_ct, sk2 = self._make_asymmetric_ct(msg_coeffs, seed=b"rekey-test")
        # sk2 is at q2 -- decrypt_asymmetric must handle reduction to q3
        assert sk2.poly.modulus == TOY_PARAMS.q2
        result = decrypt_asymmetric(ms_ct, sk2, TOY_PARAMS.q3, TOY_PARAMS.q4, TOY_PARAMS.p)
        assert result.coefficients == msg_coeffs


class TestKeyGeneration:
    """Tests for VIA key generation (CLI-01)."""

    def test_fresh_keys_per_query(self) -> None:
        """Two successive query() calls with different samplers produce different S2 keys."""
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        sampler_a = DeterministicSampler(b"seed-a")
        sampler_b = DeterministicSampler(b"seed-b")
        client.setup(DeterministicSampler(b"setup"))
        q1 = client.query(0, sampler_a)
        q2 = client.query(0, sampler_b)
        # Different sampler seeds must produce different c_rot ciphertexts
        assert q1.c_rot.mask.coefficients != q2.c_rot.mask.coefficients

    def test_sk2_stored_after_query(self) -> None:
        """After query(), client._sk2 is not None and has correct degree/modulus."""
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        sampler = DeterministicSampler(b"sk2-test")
        client.setup(DeterministicSampler(b"setup"))
        client.query(0, sampler)
        assert client._sk2 is not None
        assert client._sk2.poly.degree == TOY_PARAMS.n2
        assert client._sk2.poly.modulus == TOY_PARAMS.q2


class TestQueryConstruction:
    """Tests for VIA query construction (CLI-02)."""

    def test_query_structure(self) -> None:
        """query() returns VIAQuery with correct component types and dimensions."""
        from pir.via.client import Client
        from pir.via.params import VIAQuery

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        client.setup(DeterministicSampler(b"setup"))
        q = client.query(0, DeterministicSampler(b"query"))
        assert isinstance(q, VIAQuery)
        # c_rot: RLWECiphertext at n1, q1
        assert isinstance(q.c_rot, RLWECiphertext)
        assert q.c_rot.degree == TOY_PARAMS.n1
        assert q.c_rot.modulus == TOY_PARAMS.q1
        # c_ctrl: LOG_ROW = log2(TOY_I) = 1 RGSW ciphertexts
        log_row = int(math.log2(TOY_I))
        assert len(q.c_ctrl) == log_row
        for rgsw in q.c_ctrl:
            assert isinstance(rgsw, RGSWCiphertext)
        # c_sel: LOG_COL = log2(TOY_J) = 1 RGSW ciphertexts
        log_col = int(math.log2(TOY_J))
        assert len(q.c_sel) == log_col
        for rgsw in q.c_sel:
            assert isinstance(rgsw, RGSWCiphertext)
        # ring_switch_key
        assert isinstance(q.ring_switch_key, RingSwitchKey)

    def test_c_rot_decrypts_to_x_neg_gamma(self) -> None:
        """For index=0 (gamma=0), c_rot decrypts to Delta*X^0 = Delta*1."""
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        client.setup(DeterministicSampler(b"setup"))
        # index=0 => alpha=0, beta=0, gamma=0 => X^{-0} = X^0 = 1
        q = client.query(0, DeterministicSampler(b"crot-test"))
        # Decrypt c_rot under S1 to verify the plaintext
        result = decrypt(q.c_rot, client._sk1, TOY_PARAMS.q1, TOY_PARAMS.p)
        # Coefficient 0 should be 1 (X^0 = constant 1 polynomial)
        assert result.coefficients[0] == 1
        # All other coefficients should be 0
        for coeff in result.coefficients[1:]:
            assert coeff == 0


class TestRecover:
    """Tests for VIA recover (CLI-03)."""

    def test_recover_noiseless(self) -> None:
        """Construct synthetic VIAAnswer, recover returns correct plaintext."""
        from pir.via.client import Client

        p = TOY_PARAMS
        client = Client(p, TOY_I, TOY_J)
        client.setup(DeterministicSampler(b"setup"))
        client.query(0, DeterministicSampler(b"recover-test"))
        # Build synthetic answer: encrypt known plaintext under client._sk2 at q2
        known_msg = [(i * 7 + 11) % p.p for i in range(p.n2)]
        msg_poly = PolynomialRing.from_coefficients(known_msg, p.n2, p.p)
        encoded = encode(msg_poly, p.q2, p.p)
        sampler_ans = DeterministicSampler(b"answer-encrypt")
        ct_q2 = encrypt(encoded, client._sk2, sampler_ans, p.n2, p.q2)
        # Asymmetric modswitch to (q3, q4)
        ms_ct = mod_switch(ct_q2, p.q3, p.q4)
        answer = VIAAnswer(answer=ms_ct)
        result = client.recover(answer)
        assert result == known_msg


class TestProtocol:
    """Tests for PIRClient conformance and error handling."""

    def test_pir_client_conformance(self) -> None:
        """Client satisfies PIRClient protocol via isinstance check."""
        from pir.protocols import PIRClient
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        assert isinstance(client, PIRClient)

    def test_setup_returns_via_public_params(self) -> None:
        """setup() returns VIAPublicParams with matching fields."""
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        pp = client.setup(DeterministicSampler(b"setup"))
        assert isinstance(pp, VIAPublicParams)
        assert pp.params is TOY_PARAMS
        assert pp.num_rows == TOY_I
        assert pp.num_cols == TOY_J

    def test_query_before_setup_raises(self) -> None:
        """query() before setup() raises RuntimeError."""
        from pir.via.client import Client

        client = Client(TOY_PARAMS, TOY_I, TOY_J)
        with pytest.raises(RuntimeError, match="setup"):
            client.query(0, DeterministicSampler(b"no-setup"))

    def test_recover_before_query_raises(self) -> None:
        """recover() before query() raises RuntimeError."""
        from pir.via.client import Client

        p = TOY_PARAMS
        client = Client(p, TOY_I, TOY_J)
        client.setup(DeterministicSampler(b"setup"))
        # Create a dummy answer to pass to recover
        dummy_mask = PolynomialRing.zero(p.n2, p.q3)
        dummy_body = PolynomialRing.zero(p.n2, p.q4)
        dummy_answer = VIAAnswer(answer=ModSwitchedCiphertext(
            mask=dummy_mask, body=dummy_body,
        ))
        with pytest.raises(RuntimeError, match="query"):
            client.recover(dummy_answer)
