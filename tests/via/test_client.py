"""Tests for VIA client operations: decrypt_asymmetric and scaffolding.

Tests cover:
- TestDecryptAsymmetric: roundtrip decryption with asymmetric moduli (CLI-03 foundation)
- TestKeyGeneration: placeholder for Plan 02 (CLI-01)
- TestQueryConstruction: placeholder for Plan 02 (CLI-02)
- TestRecover: placeholder for Plan 02 (CLI-03)
- TestProtocol: placeholder for Plan 02 (PIRClient conformance)
"""

import pytest

from pir.primitives.ciphertext import ModSwitchedCiphertext, SecretKey
from pir.primitives.modswitch import mod_switch
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import (
    decrypt_asymmetric,
    encode,
    encrypt,
    keygen,
)
from pir.primitives.sampling import DeterministicSampler
from pir.via.params import TOY_PARAMS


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
    """Placeholder tests for VIA key generation (CLI-01, Plan 02)."""

    def test_fresh_keys_per_query(self) -> None:
        """Placeholder: fresh key generation tested in Plan 02."""
        assert True


class TestQueryConstruction:
    """Placeholder tests for VIA query construction (CLI-02, Plan 02)."""

    def test_query_structure(self) -> None:
        """Placeholder: query structure tested in Plan 02."""
        assert True


class TestRecover:
    """Placeholder tests for VIA recover (CLI-03, Plan 02)."""

    def test_recover_noiseless(self) -> None:
        """Placeholder: recover tested in Plan 02."""
        assert True


class TestProtocol:
    """Placeholder tests for PIRClient conformance (Plan 02)."""

    def test_pir_client_conformance(self) -> None:
        """Placeholder: PIRClient protocol conformance tested in Plan 02."""
        assert True
