"""Tests for VIA server: constructor, protocol conformance, and pipeline helpers.

Tests cover:
- TestServerConstructor: constructor encodes DB, stores _encoded_db, PIRServer conformance
- TestDmuxStep: _dmux_step output count and modulus
- TestModSwitchStep: _mod_switch_step converts list from q1 to q2
- TestFirstDim: _first_dim returns J ciphertexts at q2
- TestRingSwitchCols: _ring_switch_cols converts from R_{n1,q2} to R_{n2,q2} (SRV-02)
- TestCmuxStep: _cmux_step returns single RLWECiphertext in R_{n2,q2}
- TestFinalModSwitch: _final_mod_switch returns VIAAnswer with mask at q3, body at q4
"""

import math

from pir.primitives.ciphertext import (
    RGSWCiphertext,
    RLWECiphertext,
)
from pir.primitives.modswitch import mod_switch
from pir.primitives.resp_comp import _rekey
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_switch import gen_rsk
from pir.primitives.rlwe import encode, encrypt, encrypt_rgsw, keygen
from pir.primitives.sampling import DeterministicSampler
from pir.protocols import PIRServer
from pir.via.params import (
    TOY_I,
    TOY_J,
    TOY_PARAMS,
    VIAAnswer,
    VIAPublicParams,
    setup_db,
)
from pir.via.server import (
    Server,
    _cmux_step,
    _dmux_step,
    _final_mod_switch,
    _first_dim,
    _mod_switch_step,
    _ring_switch_cols,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_toy_db() -> list[list[int]]:
    """Create a small database for tests: N = I * J * d records."""
    p = TOY_PARAMS
    d = p.n1 // p.n2  # 4
    N = TOY_I * TOY_J * d  # 16
    return [
        [(rec_idx * p.n2 + c) % p.p for c in range(p.n2)]
        for rec_idx in range(N)
    ]


def _make_server() -> Server:
    """Create a Server with a toy database and VIAPublicParams."""
    database = _make_toy_db()
    pp = VIAPublicParams(params=TOY_PARAMS, num_rows=TOY_I, num_cols=TOY_J)
    return Server(database, pp)


def _make_dmux_inputs(
    seed: bytes = b"dmux-test",
) -> tuple[list[RGSWCiphertext], RLWECiphertext]:
    """Create real encrypted c_ctrl bits and c_rot for DMux testing."""
    p = TOY_PARAMS
    sampler = DeterministicSampler(seed)
    sk1 = keygen(sampler, p.n1, p.q1, p.key_dist_1)

    # c_rot: encrypt Delta * 1 under S1 at q1
    msg = PolynomialRing.from_coefficients([1], p.n1, p.p)
    encoded = encode(msg, p.q1, p.p)
    c_rot = encrypt(encoded, sk1, sampler, p.n1, p.q1)

    # c_ctrl: LOG_ROW = log2(TOY_I) = 1 RGSW bits (alpha=0 -> bit=0)
    log_row = int(math.log2(TOY_I))
    c_ctrl: list[RGSWCiphertext] = []
    for _i in range(log_row):
        bit_msg = PolynomialRing.from_coefficients([0], p.n1, p.q1)
        rgsw = encrypt_rgsw(
            bit_msg, sk1, sampler, p.n1, p.q1,
            p.gadget_base_1, p.gadget_depth_1,
        )
        c_ctrl.append(rgsw)

    return c_ctrl, c_rot


# ---------------------------------------------------------------------------
# Test classes
# ---------------------------------------------------------------------------


class TestServerConstructor:
    """Tests for Server constructor and protocol conformance."""

    def test_constructor_encodes_db(self) -> None:
        """Server(database, VIAPublicParams) stores _encoded_db as I x J matrix."""
        server = _make_server()
        assert hasattr(server, "_encoded_db")
        assert len(server._encoded_db) == TOY_I
        for row in server._encoded_db:
            assert len(row) == TOY_J
            for cell in row:
                assert isinstance(cell, PolynomialRing)
                assert cell.degree == TOY_PARAMS.n1
                assert cell.modulus == TOY_PARAMS.p

    def test_protocol_conformance(self) -> None:
        """Server satisfies PIRServer protocol via isinstance check."""
        server = _make_server()
        assert isinstance(server, PIRServer)


class TestDmuxStep:
    """Tests for _dmux_step helper."""

    def test_dmux_output_count(self) -> None:
        """_dmux_step with LOG_ROW control bits returns I = 2^LOG_ROW ciphertexts."""
        p = TOY_PARAMS
        c_ctrl, c_rot = _make_dmux_inputs()
        results = _dmux_step(c_ctrl, c_rot, p.gadget_base_1, p.gadget_depth_1)
        assert len(results) == TOY_I

    def test_dmux_output_modulus(self) -> None:
        """Each DMux output ciphertext has modulus == q1."""
        p = TOY_PARAMS
        c_ctrl, c_rot = _make_dmux_inputs(seed=b"dmux-mod-test")
        results = _dmux_step(c_ctrl, c_rot, p.gadget_base_1, p.gadget_depth_1)
        for ct in results:
            assert isinstance(ct, RLWECiphertext)
            assert ct.modulus == p.q1


class TestModSwitchStep:
    """Tests for _mod_switch_step helper."""

    def test_mod_switch_output_modulus(self) -> None:
        """_mod_switch_step converts list of RLWE at q1 to list at q2."""
        p = TOY_PARAMS
        c_ctrl, c_rot = _make_dmux_inputs(seed=b"modswitch-test")
        dmux_results = _dmux_step(c_ctrl, c_rot, p.gadget_base_1, p.gadget_depth_1)
        switched = _mod_switch_step(dmux_results, p.q2)
        assert len(switched) == len(dmux_results)
        for ct in switched:
            assert isinstance(ct, RLWECiphertext)
            assert ct.modulus == p.q2


class TestFirstDim:
    """Tests for _first_dim helper."""

    def test_first_dim_output_count(self) -> None:
        """_first_dim returns exactly J ciphertexts."""
        p = TOY_PARAMS
        # Create I synthetic ciphertexts at q2
        sampler = DeterministicSampler(b"firstdim-count")
        sk1 = keygen(sampler, p.n1, p.q2, p.key_dist_1)
        c_switched = []
        for _i in range(TOY_I):
            msg = PolynomialRing.from_coefficients([1], p.n1, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk1, sampler, p.n1, p.q2)
            c_switched.append(ct)

        # Encode DB
        database = _make_toy_db()
        encoded_db = setup_db(database, TOY_I, TOY_J, p.n1, p.n2, p.p)

        results = _first_dim(c_switched, encoded_db, TOY_I, TOY_J, p.n1, p.q2)
        assert len(results) == TOY_J

    def test_first_dim_output_modulus(self) -> None:
        """Each _first_dim output has modulus q2."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"firstdim-mod")
        sk1 = keygen(sampler, p.n1, p.q2, p.key_dist_1)
        c_switched = []
        for _i in range(TOY_I):
            msg = PolynomialRing.from_coefficients([1], p.n1, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk1, sampler, p.n1, p.q2)
            c_switched.append(ct)

        database = _make_toy_db()
        encoded_db = setup_db(database, TOY_I, TOY_J, p.n1, p.n2, p.p)

        results = _first_dim(c_switched, encoded_db, TOY_I, TOY_J, p.n1, p.q2)
        for ct in results:
            assert ct.modulus == p.q2


class TestRingSwitchCols:
    """Tests for _ring_switch_cols helper (SRV-02)."""

    def test_ring_switch_output_degree(self) -> None:
        """After _ring_switch_cols, output degree == n2 (SRV-02)."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"rswitch-degree")
        # Generate keys for RSK
        sk1 = keygen(sampler, p.n1, p.q2, p.key_dist_1)
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)
        rsk = gen_rsk(sk1, sk2, sampler, p.n2, p.q2,
                      p.gadget_base_rsk, p.gadget_depth_rsk)

        # Create J synthetic ciphertexts in R_{n1,q2}
        cts = []
        for _j in range(TOY_J):
            msg = PolynomialRing.from_coefficients([42], p.n1, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk1, sampler, p.n1, p.q2)
            cts.append(ct)

        results = _ring_switch_cols(cts, rsk, p.gadget_base_rsk, p.gadget_depth_rsk)
        assert len(results) == TOY_J
        for ct in results:
            assert ct.degree == p.n2

    def test_ring_switch_output_modulus(self) -> None:
        """After _ring_switch_cols, output modulus == q2 (SRV-02)."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"rswitch-mod")
        sk1 = keygen(sampler, p.n1, p.q2, p.key_dist_1)
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)
        rsk = gen_rsk(sk1, sk2, sampler, p.n2, p.q2,
                      p.gadget_base_rsk, p.gadget_depth_rsk)

        cts = []
        for _j in range(TOY_J):
            msg = PolynomialRing.from_coefficients([42], p.n1, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk1, sampler, p.n1, p.q2)
            cts.append(ct)

        results = _ring_switch_cols(cts, rsk, p.gadget_base_rsk, p.gadget_depth_rsk)
        for ct in results:
            assert ct.modulus == p.q2


class TestCmuxStep:
    """Tests for _cmux_step helper."""

    def test_cmux_output_type(self) -> None:
        """_cmux_step returns single RLWECiphertext."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"cmux-type")
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)

        # Create LOG_COL RGSW select bits at n2/q2
        log_col = int(math.log2(TOY_J))
        c_sel: list[RGSWCiphertext] = []
        for _i in range(log_col):
            bit_msg = PolynomialRing.from_coefficients([0], p.n2, p.q2)
            rgsw = encrypt_rgsw(
                bit_msg, sk2, sampler, p.n2, p.q2,
                p.gadget_base_2, p.gadget_depth_2,
            )
            c_sel.append(rgsw)

        # Create J candidates at n2/q2
        candidates = []
        for _j in range(TOY_J):
            msg = PolynomialRing.from_coefficients([_j + 1], p.n2, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk2, sampler, p.n2, p.q2)
            candidates.append(ct)

        result = _cmux_step(c_sel, candidates, p.gadget_base_2, p.gadget_depth_2)
        assert isinstance(result, RLWECiphertext)

    def test_cmux_output_ring(self) -> None:
        """CMux output has degree n2 and modulus q2."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"cmux-ring")
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)

        log_col = int(math.log2(TOY_J))
        c_sel: list[RGSWCiphertext] = []
        for _i in range(log_col):
            bit_msg = PolynomialRing.from_coefficients([0], p.n2, p.q2)
            rgsw = encrypt_rgsw(
                bit_msg, sk2, sampler, p.n2, p.q2,
                p.gadget_base_2, p.gadget_depth_2,
            )
            c_sel.append(rgsw)

        candidates = []
        for _j in range(TOY_J):
            msg = PolynomialRing.from_coefficients([_j + 1], p.n2, p.p)
            encoded = encode(msg, p.q2, p.p)
            ct = encrypt(encoded, sk2, sampler, p.n2, p.q2)
            candidates.append(ct)

        result = _cmux_step(c_sel, candidates, p.gadget_base_2, p.gadget_depth_2)
        assert result.degree == p.n2
        assert result.modulus == p.q2


class TestFinalModSwitch:
    """Tests for _final_mod_switch helper."""

    def test_final_mod_switch_output(self) -> None:
        """_final_mod_switch returns VIAAnswer with mask.modulus == q3, body.modulus == q4."""
        p = TOY_PARAMS
        sampler = DeterministicSampler(b"final-ms")
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, bound=p.key_bound_2)

        # Create a ciphertext in R_{n2,q2}
        msg = PolynomialRing.from_coefficients([42], p.n2, p.p)
        encoded = encode(msg, p.q2, p.p)
        ct = encrypt(encoded, sk2, sampler, p.n2, p.q2)

        answer = _final_mod_switch(ct, p.q3, p.q4)
        assert isinstance(answer, VIAAnswer)
        assert answer.answer.mask.modulus == p.q3
        assert answer.answer.body.modulus == p.q4
