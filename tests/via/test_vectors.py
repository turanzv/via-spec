"""Cross-implementation test vector validation for VIA PIR.

Tests that the reference implementation produces outputs matching the
committed JSON test vectors. Any correct VIA implementation should
pass these same tests.

Validates:
- VEC-01: E2e roundtrip vectors with deterministic seeding.
- VEC-01: Intermediate pipeline step vectors at each Answer stage.

SEC: VIA Figure 4, full protocol correctness via test vectors.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pir.primitives.resp_comp import _rekey
from pir.primitives.rlwe import decrypt, decrypt_asymmetric
from pir.primitives.sampling import DeterministicSampler
from pir.via import Client, Server, TOY_I, TOY_J, TOY_PARAMS
from pir.via.server import (
    _cmux_step,
    _dmux_step,
    _final_mod_switch,
    _first_dim,
    _mod_switch_step,
    _ring_switch_cols,
)

VECTORS_DIR = Path(__file__).parent / "vectors"


# ---------------------------------------------------------------------------
# Pipeline step instrumented helper (test-only, does NOT modify Server)
# ---------------------------------------------------------------------------


def _run_pipeline_with_intermediates(
    client: Client,
    server: Server,
    query: object,
) -> dict[str, dict[str, object]]:
    """Re-execute the VIA Answer pipeline and capture decrypted intermediates.

    Mirrors server.answer() step-by-step but decrypts the intermediate
    ciphertexts at each stage using the client's secret keys.

    VIA uses two secret keys:
    - sk1: steps 1-3 (DMux, ModSwitch, FirstDim) in R_{n1}
    - sk2: steps 4-6 (RingSwitch, CMux, FinalModSwitch) in R_{n2}

    Args:
        client: Initialized Client (must have _sk1, _sk2 from query()).
        server: Initialized Server (has _encoded_db, _public_params).
        query: VIAQuery from client.query().

    Returns:
        Dictionary with decrypted plaintexts at each of the 6 steps.
    """
    pp = server._public_params
    params = pp.params
    sk1 = client._sk1
    sk2 = client._sk2
    assert sk1 is not None and sk2 is not None
    sk1_q2 = _rekey(sk1, params.q2)

    steps: dict[str, dict[str, object]] = {}

    # Step 1: DMux (decrypt with sk1 at q1)
    dmux_results = _dmux_step(
        query.c_ctrl, query.c_rot,  # type: ignore[attr-defined]
        params.gadget_base_1, params.gadget_depth_1,
    )
    steps["after_dmux"] = {
        "plaintexts": [
            decrypt(ct, sk1, params.q1, params.p).coefficients
            for ct in dmux_results
        ],
    }

    # Step 2: ModSwitch (decrypt with sk1 rekeyed to q2)
    c_switched = _mod_switch_step(dmux_results, params.q2)
    steps["after_modswitch"] = {
        "plaintexts": [
            decrypt(ct, sk1_q2, params.q2, params.p).coefficients
            for ct in c_switched
        ],
    }

    # Step 3: FirstDim (decrypt with sk1 rekeyed to q2)
    first_dim = _first_dim(
        c_switched, server._encoded_db,
        pp.num_rows, pp.num_cols, params.n1, params.q2,
    )
    steps["after_first_dim"] = {
        "plaintexts": [
            decrypt(ct, sk1_q2, params.q2, params.p).coefficients
            for ct in first_dim
        ],
    }

    # Step 4: RingSwitch (decrypt with sk2 at q2 -- KEY BOUNDARY)
    ring_switched = _ring_switch_cols(
        first_dim, query.ring_switch_key,  # type: ignore[attr-defined]
        params.gadget_base_rsk, params.gadget_depth_rsk,
    )
    steps["after_ring_switch"] = {
        "plaintexts": [
            decrypt(ct, sk2, params.q2, params.p).coefficients
            for ct in ring_switched
        ],
    }

    # Step 5: CMux (decrypt with sk2 at q2)
    selected = _cmux_step(
        query.c_sel, ring_switched,  # type: ignore[attr-defined]
        params.gadget_base_2, params.gadget_depth_2,
    )
    steps["after_cmux"] = {
        "plaintext": decrypt(selected, sk2, params.q2, params.p).coefficients,
    }

    # Step 6: Final ModSwitch (decrypt_asymmetric with sk2)
    answer = _final_mod_switch(selected, params.q3, params.q4)
    steps["after_final_modswitch"] = {
        "plaintext": decrypt_asymmetric(
            answer.answer, sk2, params.q3, params.q4, params.p,
        ).coefficients,
    }

    return steps


# ---------------------------------------------------------------------------
# E2e roundtrip vector tests
# ---------------------------------------------------------------------------


class TestE2ERoundtripVectors:
    """Validate VIA e2e roundtrip test vectors (VEC-01)."""

    @pytest.fixture(scope="class")
    def e2e_data(self) -> dict:
        """Load VIA e2e roundtrip test vectors from JSON."""
        with open(VECTORS_DIR / "e2e_roundtrip.json") as f:
            return json.load(f)

    def test_vectors_exist(self, e2e_data: dict) -> None:
        """JSON file loads and has expected structure."""
        assert "vectors" in e2e_data
        assert len(e2e_data["vectors"]) >= 3

    def test_params_match_toy(self, e2e_data: dict) -> None:
        """Params in JSON match VIA TOY_PARAMS."""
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
        """Layout in JSON matches VIA TOY layout constants."""
        layout = e2e_data["layout"]
        assert layout["num_rows"] == TOY_I
        assert layout["num_cols"] == TOY_J
        # VIA layout has NO ck_base/ck_depth (unlike VIA-C)
        assert "ck_base" not in layout
        assert "ck_depth" not in layout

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
            # VIA Client takes (params, num_rows, num_cols)
            client = Client(
                TOY_PARAMS,
                e2e_data["layout"]["num_rows"],
                e2e_data["layout"]["num_cols"],
            )
            setup_sampler = DeterministicSampler(vec["setup_seed"].encode())
            pp = client.setup(setup_sampler)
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
# Pipeline step vector tests
# ---------------------------------------------------------------------------


class TestPipelineStepVectors:
    """Validate VIA pipeline intermediate value vectors (VEC-01)."""

    @pytest.fixture(scope="class")
    def pipeline_data(self) -> dict:
        """Load VIA pipeline step test vectors from JSON."""
        with open(VECTORS_DIR / "pipeline_steps.json") as f:
            return json.load(f)

    def test_pipeline_vectors_exist(self, pipeline_data: dict) -> None:
        """JSON file loads and has all 6 VIA step entries."""
        steps = pipeline_data["steps"]
        # VIA has 6 steps (not 7 like VIA-C)
        assert "after_dmux" in steps
        assert "after_modswitch" in steps
        assert "after_first_dim" in steps
        assert "after_ring_switch" in steps
        assert "after_cmux" in steps
        assert "after_final_modswitch" in steps
        # VIA-C steps that should NOT be present
        assert "after_query_decomp" not in steps
        assert "after_crot" not in steps
        assert "after_resp_comp" not in steps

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

        # VIA Client takes (params, num_rows, num_cols)
        client = Client(params, I, J)
        setup_sampler = DeterministicSampler(
            pipeline_data["setup_seed"].encode()
        )
        pp = client.setup(setup_sampler)
        server = Server(pipeline_data["database"], pp)

        query_sampler = DeterministicSampler(
            pipeline_data["query_seed"].encode()
        )
        query = client.query(pipeline_data["query_index"], query_sampler)

        # Re-run instrumented pipeline
        reproduced = _run_pipeline_with_intermediates(client, server, query)

        expected_steps = pipeline_data["steps"]

        # Step 1: DMux (sk1 at q1)
        assert reproduced["after_dmux"]["plaintexts"] == (
            expected_steps["after_dmux"]["plaintexts"]
        ), "DMux plaintexts mismatch"

        # Step 2: ModSwitch (sk1 rekeyed to q2)
        assert reproduced["after_modswitch"]["plaintexts"] == (
            expected_steps["after_modswitch"]["plaintexts"]
        ), "ModSwitch plaintexts mismatch"

        # Step 3: FirstDim (sk1 rekeyed to q2)
        assert reproduced["after_first_dim"]["plaintexts"] == (
            expected_steps["after_first_dim"]["plaintexts"]
        ), "FirstDim plaintexts mismatch"

        # Step 4: RingSwitch (sk2 at q2 -- KEY BOUNDARY)
        assert reproduced["after_ring_switch"]["plaintexts"] == (
            expected_steps["after_ring_switch"]["plaintexts"]
        ), "RingSwitch plaintexts mismatch"

        # Step 5: CMux (sk2 at q2)
        assert reproduced["after_cmux"]["plaintext"] == (
            expected_steps["after_cmux"]["plaintext"]
        ), "CMux plaintext mismatch"

        # Step 6: Final ModSwitch (sk2, asymmetric q3/q4)
        assert reproduced["after_final_modswitch"]["plaintext"] == (
            expected_steps["after_final_modswitch"]["plaintext"]
        ), "FinalModSwitch plaintext mismatch"
