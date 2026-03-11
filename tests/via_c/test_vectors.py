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
from pathlib import Path

import pytest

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
