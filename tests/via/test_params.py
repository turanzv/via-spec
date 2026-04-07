"""Tests for VIA parameter presets, VIAPublicParams, types, and setup_db.

Tests cover:
- Parameter preset validation (TOY_PARAMS, REALISTIC_PARAMS)
- create_params factory function
- VIAPublicParams validation and frozen behavior
- VIAQuery and VIAAnswer placeholder types
- setup_db database encoding with record recovery
- VIA vs VIA-C parameter isolation
- Module-level exports from pir.via
"""

import dataclasses

import pytest

from pir.primitives.params import PIRParams
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import project
from pir.via.params import (
    REALISTIC_I,
    REALISTIC_J,
    REALISTIC_PARAMS,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
    VIAAnswer,
    VIAPublicParams,
    VIAQuery,
    create_params,
    setup_db,
)


class TestParams:
    """Tests for parameter presets and create_params factory."""

    def test_toy_params_valid(self) -> None:
        """TOY_PARAMS constructs without error, has expected n1=128, n2=32, d=4, p=256."""
        assert TOY_PARAMS.n1 == 128
        assert TOY_PARAMS.n2 == 32
        assert TOY_PARAMS.d == 4
        assert TOY_PARAMS.p == 256
        assert TOY_PARAMS.security_param == 0

    def test_realistic_params_valid(self) -> None:
        """REALISTIC_PARAMS constructs without error, has expected n1=2048, n2=512, d=4, p=256."""
        assert REALISTIC_PARAMS.n1 == 2048
        assert REALISTIC_PARAMS.n2 == 512
        assert REALISTIC_PARAMS.d == 4
        assert REALISTIC_PARAMS.p == 256
        assert REALISTIC_PARAMS.q1 == 268369921 * 536608769
        assert REALISTIC_PARAMS.security_param == 128

    def test_create_params_toy(self) -> None:
        """create_params('toy') returns PIRParams matching TOY_PARAMS."""
        params = create_params("toy")
        assert isinstance(params, PIRParams)
        assert params == TOY_PARAMS

    def test_create_params_realistic(self) -> None:
        """create_params('realistic') returns PIRParams matching REALISTIC_PARAMS."""
        params = create_params("realistic")
        assert isinstance(params, PIRParams)
        assert params == REALISTIC_PARAMS

    def test_create_params_invalid(self) -> None:
        """create_params('unknown') raises ValueError."""
        with pytest.raises(ValueError, match="Unknown preset"):
            create_params("unknown")


class TestPublicParams:
    """Tests for VIAPublicParams validation and frozen behavior."""

    def test_valid_construction(self) -> None:
        """VIAPublicParams constructs with valid params, num_rows, num_cols."""
        pp = VIAPublicParams(params=TOY_PARAMS, num_rows=2, num_cols=2)
        assert pp.params == TOY_PARAMS
        assert pp.num_rows == 2
        assert pp.num_cols == 2

    def test_validation_zero_rows(self) -> None:
        """VIAPublicParams rejects num_rows=0."""
        with pytest.raises(ValueError, match="num_rows must be positive"):
            VIAPublicParams(params=TOY_PARAMS, num_rows=0, num_cols=2)

    def test_validation_zero_cols(self) -> None:
        """VIAPublicParams rejects num_cols=0."""
        with pytest.raises(ValueError, match="num_cols must be positive"):
            VIAPublicParams(params=TOY_PARAMS, num_rows=2, num_cols=0)

    def test_frozen(self) -> None:
        """VIAPublicParams is frozen -- assignment raises FrozenInstanceError."""
        pp = VIAPublicParams(params=TOY_PARAMS, num_rows=2, num_cols=2)
        with pytest.raises(dataclasses.FrozenInstanceError):
            pp.num_rows = 5  # type: ignore[misc]


class TestProtocolConformance:
    """Tests for VIA placeholder types and frozen behavior."""

    def test_via_query_constructible(self) -> None:
        """VIAQuery constructs with required ciphertext fields."""
        from pir.primitives.ring import PolynomialRing
        from pir.primitives.ciphertext import (
            RLWECiphertext, RGSWCiphertext, RLevCiphertext, RingSwitchKey,
        )
        n, q = 8, 97
        zero = PolynomialRing.zero(n, q)
        rlwe = RLWECiphertext(mask=zero, body=zero)
        rlev = RLevCiphertext(samples=(rlwe,))
        rgsw = RGSWCiphertext(neg_s_m=rlev, m=rlev)
        rsk = RingSwitchKey(samples=(rlev, rlev), source_degree=8, target_degree=4)
        query = VIAQuery(
            c_rot=rlwe,
            c_ctrl=[rgsw],
            c_sel=[rgsw],
            ring_switch_key=rsk,
        )
        assert query.c_rot == rlwe
        assert len(query.c_ctrl) == 1
        assert len(query.c_sel) == 1
        assert query.ring_switch_key == rsk

    def test_via_answer_constructible(self) -> None:
        """VIAAnswer constructs with required answer field."""
        from pir.primitives.ring import PolynomialRing
        from pir.primitives.ciphertext import ModSwitchedCiphertext
        n = 8
        mask = PolynomialRing.zero(n, 100)
        body = PolynomialRing.zero(n, 200)
        ms = ModSwitchedCiphertext(mask=mask, body=body)
        answer = VIAAnswer(answer=ms)
        assert answer.answer == ms

    def test_via_public_params_constructible(self) -> None:
        """VIAPublicParams constructs with valid arguments."""
        pp = VIAPublicParams(params=TOY_PARAMS, num_rows=2, num_cols=2)
        assert pp is not None

    def test_types_are_frozen_dataclasses(self) -> None:
        """All three types are frozen dataclasses (fields exist, assignment raises)."""
        from pir.primitives.ring import PolynomialRing
        from pir.primitives.ciphertext import (
            ModSwitchedCiphertext, RLWECiphertext, RGSWCiphertext,
            RLevCiphertext, RingSwitchKey,
        )

        # VIAPublicParams has 3 fields and is frozen
        fields = dataclasses.fields(VIAPublicParams)
        assert len(fields) == 3
        pp = VIAPublicParams(params=TOY_PARAMS, num_rows=2, num_cols=2)
        with pytest.raises(dataclasses.FrozenInstanceError):
            pp.num_cols = 99  # type: ignore[misc]

        # VIAQuery has 4 fields and is frozen
        n, mod = 8, 97
        zero = PolynomialRing.zero(n, mod)
        rlwe = RLWECiphertext(mask=zero, body=zero)
        rlev = RLevCiphertext(samples=(rlwe,))
        rgsw = RGSWCiphertext(neg_s_m=rlev, m=rlev)
        rsk = RingSwitchKey(samples=(rlev, rlev), source_degree=8, target_degree=4)
        q = VIAQuery(c_rot=rlwe, c_ctrl=[rgsw], c_sel=[rgsw], ring_switch_key=rsk)
        query_fields = dataclasses.fields(VIAQuery)
        assert len(query_fields) == 4
        with pytest.raises(dataclasses.FrozenInstanceError):
            q.c_rot = rlwe  # type: ignore[misc]

        # VIAAnswer has 1 field and is frozen
        mask = PolynomialRing.zero(n, 100)
        body = PolynomialRing.zero(n, 200)
        ms = ModSwitchedCiphertext(mask=mask, body=body)
        a = VIAAnswer(answer=ms)
        answer_fields = dataclasses.fields(VIAAnswer)
        assert len(answer_fields) == 1
        with pytest.raises(dataclasses.FrozenInstanceError):
            a.answer = ms  # type: ignore[misc]


class TestSetupDB:
    """Tests for setup_db database encoding."""

    def test_setup_db_dimensions(self) -> None:
        """setup_db with I=2, J=2, n1=128, n2=32 returns 2x2 matrix of R_{128,256}."""
        n1, n2, p = 128, 32, 256
        I, J = 2, 2
        d = n1 // n2  # 4
        N = I * J * d  # 16

        # Create N records, each with n2 coefficients
        database = [[k % p for _ in range(n2)] for k in range(N)]

        result = setup_db(database, I, J, n1, n2, p)

        # Check dimensions
        assert len(result) == I
        for row in result:
            assert len(row) == J
            for cell in row:
                assert isinstance(cell, PolynomialRing)
                assert cell.degree == n1
                assert cell.modulus == p

    def test_setup_db_record_recovery(self) -> None:
        """Each encoded cell, when projected back, recovers the original records."""
        n1, n2, p = 128, 32, 256
        I, J = 2, 2
        d = n1 // n2  # 4

        # Create distinct records
        database: list[list[int]] = []
        for idx in range(I * J * d):
            record = [(idx + c) % p for c in range(n2)]
            database.append(record)

        result = setup_db(database, I, J, n1, n2, p)

        # Verify roundtrip: project each cell back and check records
        for i in range(I):
            for j in range(J):
                cell = result[i][j]
                projected = project(cell, n2)
                assert len(projected) == d
                for k in range(d):
                    flat_idx = k * I * J + i * J + j
                    expected = database[flat_idx]
                    actual = projected[k].coefficients
                    assert actual == expected, (
                        f"Mismatch at cell ({i},{j}) slot {k}: "
                        f"expected {expected}, got {actual}"
                    )

    def test_setup_db_zero_padding(self) -> None:
        """When N < I*J*d, excess slots are zero."""
        n1, n2, p = 128, 32, 256
        I, J = 2, 2
        d = n1 // n2  # 4
        capacity = I * J * d  # 16

        # Only provide 3 records (capacity is 16)
        database = [[(idx + c) % p for c in range(n2)] for idx in range(3)]

        result = setup_db(database, I, J, n1, n2, p)

        # Count non-zero slots by projecting
        zero_poly = PolynomialRing.zero(n2, p)
        non_zero_count = 0
        zero_count = 0

        for i in range(I):
            for j in range(J):
                projected = project(result[i][j], n2)
                for k in range(d):
                    flat_idx = k * I * J + i * J + j
                    if flat_idx < 3:
                        # Should have actual data
                        assert projected[k].coefficients == database[flat_idx]
                        non_zero_count += 1
                    else:
                        # Should be zero
                        assert projected[k] == zero_poly, (
                            f"Expected zero at flat_idx={flat_idx}, "
                            f"got {projected[k].coefficients}"
                        )
                        zero_count += 1

        assert non_zero_count == 3
        assert zero_count == capacity - 3


class TestIsolation:
    """Tests that VIA params are independent from VIA-C params."""

    def test_via_params_differ_from_via_c(self) -> None:
        """VIA REALISTIC_PARAMS differ from VIA-C REALISTIC_PARAMS in key fields."""
        from pir.via.params import REALISTIC_PARAMS as via_rp
        from pir.via_c.params import REALISTIC_PARAMS as via_c_rp

        assert via_rp.q1 != via_c_rp.q1
        assert via_rp.p != via_c_rp.p
        assert via_rp.gadget_depth_rsk != via_c_rp.gadget_depth_rsk

    def test_no_via_c_imports_in_via_params(self) -> None:
        """pir/via/params.py does not import from pir.via_c."""
        import pathlib

        via_params_path = pathlib.Path(__file__).resolve().parents[2] / "pir" / "via" / "params.py"
        content = via_params_path.read_text()
        assert "via_c" not in content, "pir/via/params.py must not reference via_c"
        assert "from pir.via_c" not in content, "pir/via/params.py must not import from pir.via_c"


class TestModuleExports:
    """Tests for pir.via module-level exports."""

    def test_via_module_exports(self) -> None:
        """pir.via exports all expected symbols."""
        import pir.via as via

        expected_attrs = [
            "Client",
            "Server",
            "TOY_PARAMS",
            "REALISTIC_PARAMS",
            "VIAQuery",
            "VIAAnswer",
            "VIAPublicParams",
            "setup_db",
            "create_params",
            "TOY_I",
            "TOY_J",
            "REALISTIC_I",
            "REALISTIC_J",
        ]
        for attr in expected_attrs:
            assert hasattr(via, attr), f"pir.via missing export: {attr}"
