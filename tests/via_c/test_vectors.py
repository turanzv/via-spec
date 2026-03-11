"""Cross-implementation test vector validation for VIA-C PIR.

Tests that the reference implementation produces outputs matching the
committed JSON test vectors. Any correct VIA-C implementation should
pass these same tests.

Validates:
- TEST-08: E2e roundtrip vectors with deterministic seeding.
- TEST-09: Intermediate pipeline step vectors at each Answer stage.

SEC: VIA-C Figure 8, full protocol correctness via test vectors.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import pytest

from pir.primitives.ciphertext import RLWECiphertext
from pir.primitives.gates import cmux, cmux_tree, dmux_tree, rotate
from pir.primitives.modswitch import mod_switch
from pir.primitives.query_comp import decompose_index, query_decomp
from pir.primitives.resp_comp import _rekey, resp_comp
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import decrypt
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client,
    Server,
    TOY_CK_BASE,
    TOY_CK_DEPTH,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
)
from pir.via_c.server import _mod_switch_rgsw

VECTORS_DIR = Path(__file__).parent.parent / "vectors"


class TestE2ERoundtripVectors:
    """Validate e2e roundtrip test vectors (TEST-08)."""

    @pytest.fixture(scope="class")
    def e2e_data(self) -> dict:
        """Load e2e roundtrip test vectors from JSON."""
        with open(VECTORS_DIR / "e2e_roundtrip.json") as f:
            return json.load(f)

    def test_vectors_exist(self, e2e_data: dict) -> None:
        """JSON file loads and has expected structure."""
        assert "vectors" in e2e_data
        assert len(e2e_data["vectors"]) >= 3

    def test_params_match_toy(self, e2e_data: dict) -> None:
        """Params in JSON match TOY_PARAMS."""
        p = e2e_data["params"]
        assert p["n1"] == TOY_PARAMS.n1
        assert p["n2"] == TOY_PARAMS.n2
        assert p["q1"] == TOY_PARAMS.q1
        assert p["q2"] == TOY_PARAMS.q2
        assert p["q3"] == TOY_PARAMS.q3
        assert p["q4"] == TOY_PARAMS.q4
        assert p["p"] == TOY_PARAMS.p
        assert p["gadget_base_1"] == TOY_PARAMS.gadget_base_1
        assert p["gadget_depth_1"] == TOY_PARAMS.gadget_depth_1
        assert p["gadget_base_2"] == TOY_PARAMS.gadget_base_2
        assert p["gadget_depth_2"] == TOY_PARAMS.gadget_depth_2
        assert p["gadget_base_rsk"] == TOY_PARAMS.gadget_base_rsk
        assert p["gadget_depth_rsk"] == TOY_PARAMS.gadget_depth_rsk

    def test_layout_matches_toy(self, e2e_data: dict) -> None:
        """Layout in JSON matches TOY layout constants."""
        layout = e2e_data["layout"]
        assert layout["num_rows"] == TOY_I
        assert layout["num_cols"] == TOY_J
        assert layout["ck_base"] == TOY_CK_BASE
        assert layout["ck_depth"] == TOY_CK_DEPTH

    def test_database_has_correct_size(self, e2e_data: dict) -> None:
        """Database has I * J * d records, each with n2 coefficients."""
        db = e2e_data["database"]
        expected_n = TOY_I * TOY_J * TOY_PARAMS.d
        assert len(db) == expected_n
        for rec in db:
            assert len(rec) == TOY_PARAMS.n2

    def test_roundtrip_matches_vectors(self, e2e_data: dict) -> None:
        """Run roundtrip for each vector and compare to expected_output."""
        for vec in e2e_data["vectors"]:
            client = Client(TOY_PARAMS)
            setup_sampler = DeterministicSampler(vec["setup_seed"].encode())
            pp = client.setup(
                setup_sampler,
                e2e_data["layout"]["num_rows"],
                e2e_data["layout"]["num_cols"],
                e2e_data["layout"]["ck_base"],
                e2e_data["layout"]["ck_depth"],
            )
            server = Server(e2e_data["database"], pp)
            query_sampler = DeterministicSampler(vec["query_seed"].encode())
            query = client.query(vec["query_index"], query_sampler)
            answer = server.answer(query)
            result = client.recover(answer)
            assert result == vec["expected_output"], (
                f"Vector {vec['name']}: "
                f"expected {vec['expected_output']}, got {result}"
            )


# ---------------------------------------------------------------------------
# Pipeline step instrumented helper (test-only, does NOT modify Server)
# ---------------------------------------------------------------------------


def _run_pipeline_with_intermediates(
    client: Client,
    server: Server,
    query: object,
) -> dict:
    """Re-execute the Answer pipeline and capture decrypted intermediates.

    Mirrors server.answer() step-by-step but decrypts the intermediate
    ciphertexts at each stage using the client's secret keys.

    Args:
        client: Initialized Client (must have _sk1, _sk2 from setup).
        server: Initialized Server (has _encoded_db, _public_params).
        query: CompressedQuery from client.query().

    Returns:
        Dictionary with decrypted plaintexts at each of the 7 steps.
    """
    pp = server._public_params
    params = pp.params
    n1, n2, p = params.n1, params.n2, params.p
    q1, q2, q3, q4 = params.q1, params.q2, params.q3, params.q4
    base1, depth1 = params.gadget_base_1, params.gadget_depth_1
    base2, depth2 = params.gadget_base_2, params.gadget_depth_2
    base_rsk, depth_rsk = params.gadget_base_rsk, params.gadget_depth_rsk
    I, J = pp.num_rows, pp.num_cols

    sk1 = client._sk1
    sk2 = client._sk2
    assert sk1 is not None and sk2 is not None

    steps: dict = {}

    # Step 1: QueryDecomp
    decompressed = query_decomp(
        query.ciphertexts, pp.query_comp_key,  # type: ignore[attr-defined]
        I, J, n1, n2, q1,
        base1, depth1, base1, depth1,
        pp.ck_base, pp.ck_depth,
    )

    num_dmux = int(math.ceil(math.log2(I))) if I > 1 else 0
    num_cmux = int(math.ceil(math.log2(J))) if J > 1 else 0
    d = n1 // n2
    num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0

    steps["after_query_decomp"] = {
        "num_dmux": num_dmux,
        "num_cmux": num_cmux,
        "num_crot": num_crot,
    }

    # Step 2: DMux
    delta = -(-q1 // p)
    trivial_ct = RLWECiphertext(
        mask=PolynomialRing.zero(n1, q1),
        body=PolynomialRing.from_coefficients([delta], n1, q1),
    )
    dmux_results = dmux_tree(
        list(decompressed.dmux_bits), trivial_ct, base1, depth1
    )
    dmux_plaintexts = [
        decrypt(ct, sk1, q1, p).coefficients for ct in dmux_results
    ]
    steps["after_dmux"] = {"plaintexts": dmux_plaintexts}

    # Step 3: ModSwitch
    c_switched = [mod_switch(ct, q2) for ct in dmux_results]
    sk1_q2 = _rekey(sk1, q2)
    modswitch_plaintexts = [
        decrypt(ct, sk1_q2, q2, p).coefficients for ct in c_switched
    ]
    steps["after_modswitch"] = {"plaintexts": modswitch_plaintexts}

    # Step 4: FirstDim
    first_dim_results = []
    for j in range(J):
        acc_mask = PolynomialRing.zero(n1, q2)
        acc_body = PolynomialRing.zero(n1, q2)
        for i in range(I):
            db_q2 = PolynomialRing.from_coefficients(
                server._encoded_db[i][j].coefficients, n1, q2
            )
            acc_mask = acc_mask + c_switched[i].mask * db_q2
            acc_body = acc_body + c_switched[i].body * db_q2
        first_dim_results.append(RLWECiphertext(mask=acc_mask, body=acc_body))
    firstdim_plaintexts = [
        decrypt(ct, sk1_q2, q2, p).coefficients for ct in first_dim_results
    ]
    steps["after_first_dim"] = {"plaintexts": firstdim_plaintexts}

    # Step 5: CMux
    cmux_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.cmux_bits]
    selected = cmux_tree(cmux_bits_q2, first_dim_results, base2, depth2)
    cmux_pt = decrypt(selected, sk1_q2, q2, p)
    steps["after_cmux"] = {"plaintext": cmux_pt.coefficients}

    # Step 6: CRot (negative rotation, matching server.py)
    crot_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.crot_bits]
    rotated = selected
    for i, bit in enumerate(crot_bits_q2):
        rot_ct = rotate(rotated, n1 - (1 << i))
        neg_rot_ct = RLWECiphertext(
            mask=-rot_ct.mask,
            body=-rot_ct.body,
        )
        rotated = cmux(bit, rotated, neg_rot_ct, base2, depth2)
    crot_pt = decrypt(rotated, sk1_q2, q2, p)
    steps["after_crot"] = {"plaintext": crot_pt.coefficients}

    # Step 7: RespComp
    compressed = resp_comp(
        rotated, pp.ring_switch_key,
        q3, q4, base_rsk, depth_rsk,
    )
    respcomp_pt = decrypt(compressed, sk2, q3, p)
    steps["after_resp_comp"] = {"plaintext": respcomp_pt.coefficients}

    return steps


class TestPipelineStepVectors:
    """Validate pipeline intermediate value vectors (TEST-09)."""

    @pytest.fixture(scope="class")
    def pipeline_data(self) -> dict:
        """Load pipeline step test vectors from JSON."""
        with open(VECTORS_DIR / "pipeline_steps.json") as f:
            return json.load(f)

    def test_pipeline_vectors_exist(self, pipeline_data: dict) -> None:
        """JSON file loads and has all 7 step entries."""
        steps = pipeline_data["steps"]
        assert "after_query_decomp" in steps
        assert "after_dmux" in steps
        assert "after_modswitch" in steps
        assert "after_first_dim" in steps
        assert "after_cmux" in steps
        assert "after_crot" in steps
        assert "after_resp_comp" in steps

    def test_query_decomp_bits_match_index(self, pipeline_data: dict) -> None:
        """QueryDecomp bits match the index decomposition."""
        idx = pipeline_data["query_index"]
        I = pipeline_data["layout"]["num_rows"]
        J = pipeline_data["layout"]["num_cols"]
        n1 = pipeline_data["params"]["n1"]
        n2 = pipeline_data["params"]["n2"]

        alpha, beta, gamma = decompose_index(idx, I, J, n1)

        num_dmux = int(math.ceil(math.log2(I))) if I > 1 else 0
        num_cmux = int(math.ceil(math.log2(J))) if J > 1 else 0
        d = n1 // n2
        num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0

        expected_dmux = [
            (alpha >> (num_dmux - 1 - i)) & 1 for i in range(num_dmux)
        ]
        expected_cmux = [(beta >> i) & 1 for i in range(num_cmux)]
        expected_crot = [(gamma >> i) & 1 for i in range(num_crot)]

        step = pipeline_data["steps"]["after_query_decomp"]
        assert step["dmux_bits"] == expected_dmux
        assert step["cmux_bits"] == expected_cmux
        assert step["crot_bits"] == expected_crot

    def test_final_output_matches_database(self, pipeline_data: dict) -> None:
        """Final output matches database[query_index]."""
        idx = pipeline_data["query_index"]
        db = pipeline_data["database"]
        assert pipeline_data["final_output"] == db[idx]

    def test_pipeline_reproduces_intermediates(self, pipeline_data: dict) -> None:
        """Re-run the pipeline and verify intermediate decrypted plaintexts match."""
        params = TOY_PARAMS
        I = pipeline_data["layout"]["num_rows"]
        J = pipeline_data["layout"]["num_cols"]
        ck_base = pipeline_data["layout"]["ck_base"]
        ck_depth = pipeline_data["layout"]["ck_depth"]

        # Re-create client/server with the same seeds
        client = Client(params)
        setup_sampler = DeterministicSampler(
            pipeline_data["setup_seed"].encode()
        )
        pp = client.setup(setup_sampler, I, J, ck_base, ck_depth)
        server = Server(pipeline_data["database"], pp)

        query_sampler = DeterministicSampler(
            pipeline_data["query_seed"].encode()
        )
        query = client.query(pipeline_data["query_index"], query_sampler)

        # Re-run instrumented pipeline
        reproduced = _run_pipeline_with_intermediates(client, server, query)

        # Compare each step's decrypted plaintext
        expected_steps = pipeline_data["steps"]

        # Step 2: DMux plaintexts
        assert reproduced["after_dmux"]["plaintexts"] == (
            expected_steps["after_dmux"]["plaintexts"]
        ), "DMux plaintexts mismatch"

        # Step 3: ModSwitch plaintexts
        assert reproduced["after_modswitch"]["plaintexts"] == (
            expected_steps["after_modswitch"]["plaintexts"]
        ), "ModSwitch plaintexts mismatch"

        # Step 4: FirstDim plaintexts
        assert reproduced["after_first_dim"]["plaintexts"] == (
            expected_steps["after_first_dim"]["plaintexts"]
        ), "FirstDim plaintexts mismatch"

        # Step 5: CMux plaintext
        assert reproduced["after_cmux"]["plaintext"] == (
            expected_steps["after_cmux"]["plaintext"]
        ), "CMux plaintext mismatch"

        # Step 6: CRot plaintext
        assert reproduced["after_crot"]["plaintext"] == (
            expected_steps["after_crot"]["plaintext"]
        ), "CRot plaintext mismatch"

        # Step 7: RespComp plaintext
        assert reproduced["after_resp_comp"]["plaintext"] == (
            expected_steps["after_resp_comp"]["plaintext"]
        ), "RespComp plaintext mismatch"
