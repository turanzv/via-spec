"""Tests for VIA ring embedding and projection operations.

Tests RING-06 (embedding iota) and RING-07 (projection pi) following
VIA Section 3, page 7 conventions.

Embedding maps: iota_j: R_{n2,q} -> R_{n1,q}, f_i x^i -> f_i x^{d*i+j}
Projection maps: pi_j: R_{n1,q} -> R_{n2,q}, f_i x^i -> f_{d*i+j} x^i
where d = n1/n2.
"""

import pytest

from pir.primitives.ring import PolynomialRing


class TestEmbedAt:
    """Tests for embed_at(elem, slot, d, target_n) -> PolynomialRing."""

    def test_slot0_places_at_stride_positions(self) -> None:
        """embed_at([1,2,3,4], 0, 4, 16) puts coeffs at 0,4,8,12."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        result = embed_at(elem, 0, 4, 16)

        assert result.degree == 16
        assert result.modulus == 17
        coeffs = result.coefficients
        assert coeffs[0] == 1
        assert coeffs[4] == 2
        assert coeffs[8] == 3
        assert coeffs[12] == 4
        # All other positions should be zero
        for i in range(16):
            if i not in (0, 4, 8, 12):
                assert coeffs[i] == 0, f"Position {i} should be 0, got {coeffs[i]}"

    def test_slot1_places_at_offset_positions(self) -> None:
        """embed_at([1,2,3,4], 1, 4, 16) puts coeffs at 1,5,9,13."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        result = embed_at(elem, 1, 4, 16)

        coeffs = result.coefficients
        assert coeffs[1] == 1
        assert coeffs[5] == 2
        assert coeffs[9] == 3
        assert coeffs[13] == 4
        for i in range(16):
            if i not in (1, 5, 9, 13):
                assert coeffs[i] == 0

    def test_slot2_places_at_offset_positions(self) -> None:
        """embed_at([1,2,3,4], 2, 4, 16) puts coeffs at 2,6,10,14."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        result = embed_at(elem, 2, 4, 16)

        coeffs = result.coefficients
        assert coeffs[2] == 1
        assert coeffs[6] == 2
        assert coeffs[10] == 3
        assert coeffs[14] == 4

    def test_slot3_places_at_offset_positions(self) -> None:
        """embed_at([1,2,3,4], 3, 4, 16) puts coeffs at 3,7,11,15."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        result = embed_at(elem, 3, 4, 16)

        coeffs = result.coefficients
        assert coeffs[3] == 1
        assert coeffs[7] == 2
        assert coeffs[11] == 3
        assert coeffs[15] == 4

    def test_zero_element_embeds_to_zero(self) -> None:
        """Zero element embeds to zero in larger ring."""
        from pir.primitives.ring_ops import embed_at

        zero = PolynomialRing.zero(4, 17)
        result = embed_at(zero, 0, 4, 16)
        assert result == PolynomialRing.zero(16, 17)

    def test_d_equals_1_copies_element(self) -> None:
        """When d=1, embed_at(f, 0, 1, n) copies f."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([3, 7, 11, 2], 4, 17)
        result = embed_at(elem, 0, 1, 4)
        assert result == elem

    def test_preserves_modulus(self) -> None:
        """Result has same modulus as input."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([5, 10], 2, 97)
        result = embed_at(elem, 0, 4, 8)
        assert result.modulus == 97

    def test_d_equals_2_with_n8_q97(self) -> None:
        """embed_at with d=2, n2=4, n1=8."""
        from pir.primitives.ring_ops import embed_at

        elem = PolynomialRing.from_coefficients([10, 20, 30, 40], 4, 97)
        result = embed_at(elem, 0, 2, 8)
        coeffs = result.coefficients
        # Positions 0, 2, 4, 6
        assert coeffs[0] == 10
        assert coeffs[2] == 20
        assert coeffs[4] == 30
        assert coeffs[6] == 40
        assert coeffs[1] == 0
        assert coeffs[3] == 0
        assert coeffs[5] == 0
        assert coeffs[7] == 0


class TestProjectAt:
    """Tests for project_at(elem, slot, target_n) -> PolynomialRing."""

    def test_slot0_extracts_stride_positions(self) -> None:
        """project_at(elem, 0, 4) extracts positions 0, 4, 8, 12."""
        from pir.primitives.ring_ops import project_at

        # Element in R_{16,17} with known coefficients
        coeffs = list(range(16))  # [0,1,2,...,15]
        elem = PolynomialRing.from_coefficients(coeffs, 16, 17)
        result = project_at(elem, 0, 4)

        assert result.degree == 4
        assert result.modulus == 17
        assert result.coefficients == [0, 4, 8, 12]

    def test_slot1_extracts_offset_positions(self) -> None:
        """project_at(elem, 1, 4) extracts positions 1, 5, 9, 13."""
        from pir.primitives.ring_ops import project_at

        coeffs = list(range(16))
        elem = PolynomialRing.from_coefficients(coeffs, 16, 17)
        result = project_at(elem, 1, 4)

        assert result.coefficients == [1, 5, 9, 13]

    def test_slot2_extracts_offset_positions(self) -> None:
        """project_at(elem, 2, 4) extracts positions 2, 6, 10, 14."""
        from pir.primitives.ring_ops import project_at

        coeffs = list(range(16))
        elem = PolynomialRing.from_coefficients(coeffs, 16, 17)
        result = project_at(elem, 2, 4)

        assert result.coefficients == [2, 6, 10, 14]

    def test_slot3_extracts_offset_positions(self) -> None:
        """project_at(elem, 3, 4) extracts positions 3, 7, 11, 15."""
        from pir.primitives.ring_ops import project_at

        coeffs = list(range(16))
        elem = PolynomialRing.from_coefficients(coeffs, 16, 17)
        result = project_at(elem, 3, 4)

        assert result.coefficients == [3, 7, 11, 15]

    def test_zero_element_projects_to_zero(self) -> None:
        """Projecting zero gives zero."""
        from pir.primitives.ring_ops import project_at

        zero = PolynomialRing.zero(16, 17)
        result = project_at(zero, 0, 4)
        assert result == PolynomialRing.zero(4, 17)

    def test_d_equals_1_copies_element(self) -> None:
        """When target_n == n1, project_at(f, 0, n1) copies f."""
        from pir.primitives.ring_ops import project_at

        elem = PolynomialRing.from_coefficients([3, 7, 11, 2], 4, 17)
        result = project_at(elem, 0, 4)
        assert result == elem

    def test_preserves_modulus(self) -> None:
        """Result has same modulus as input."""
        from pir.primitives.ring_ops import project_at

        elem = PolynomialRing.from_coefficients([5, 10, 15, 20, 25, 30, 35, 40], 8, 97)
        result = project_at(elem, 0, 4)
        assert result.modulus == 97

    def test_d_equals_2_with_n8_q97(self) -> None:
        """project_at with d=2, n1=8, target_n=4."""
        from pir.primitives.ring_ops import project_at

        coeffs = [10, 20, 30, 40, 50, 60, 70, 80]
        elem = PolynomialRing.from_coefficients(coeffs, 8, 97)
        result = project_at(elem, 0, 4)
        # d=2, slot=0: positions 0, 2, 4, 6
        assert result.coefficients == [10, 30, 50, 70]

    def test_d_equals_2_slot1_with_n8_q97(self) -> None:
        """project_at with d=2, slot=1, n1=8, target_n=4."""
        from pir.primitives.ring_ops import project_at

        coeffs = [10, 20, 30, 40, 50, 60, 70, 80]
        elem = PolynomialRing.from_coefficients(coeffs, 8, 97)
        result = project_at(elem, 1, 4)
        # d=2, slot=1: positions 1, 3, 5, 7
        assert result.coefficients == [20, 40, 60, 80]


class TestEmbed:
    """Tests for embed(elems, target_n) -> PolynomialRing."""

    def test_packs_d_elements(self) -> None:
        """embed packs d=4 elements into one R_{16,17} element."""
        from pir.primitives.ring_ops import embed

        f0 = PolynomialRing.from_coefficients([1, 0, 0, 0], 4, 17)
        f1 = PolynomialRing.from_coefficients([0, 1, 0, 0], 4, 17)
        f2 = PolynomialRing.from_coefficients([0, 0, 1, 0], 4, 17)
        f3 = PolynomialRing.from_coefficients([0, 0, 0, 1], 4, 17)

        result = embed([f0, f1, f2, f3], 16)

        # f0 at slot 0: pos 0
        # f1 at slot 1: pos 1
        # f2 at slot 2: pos 2
        # f3 at slot 3: pos 3
        coeffs = result.coefficients
        assert coeffs[0] == 1  # f0[0] at d*0+0=0
        assert coeffs[1] == 0  # f1[0] at d*0+1=1 (f1[0]=0)
        assert coeffs[4] == 0  # f0[1] at d*1+0=4 (f0[1]=0)
        assert coeffs[5] == 1  # f1[1] at d*1+1=5

    def test_packs_general_elements(self) -> None:
        """embed packs elements with general coefficients."""
        from pir.primitives.ring_ops import embed

        f0 = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        f1 = PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 17)
        f2 = PolynomialRing.from_coefficients([9, 10, 11, 12], 4, 17)
        f3 = PolynomialRing.from_coefficients([13, 14, 15, 16], 4, 17)

        result = embed([f0, f1, f2, f3], 16)

        coeffs = result.coefficients
        # f0 at slot 0: positions 0, 4, 8, 12 -> [1, 2, 3, 4]
        assert coeffs[0] == 1
        assert coeffs[4] == 2
        assert coeffs[8] == 3
        assert coeffs[12] == 4
        # f1 at slot 1: positions 1, 5, 9, 13 -> [5, 6, 7, 8]
        assert coeffs[1] == 5
        assert coeffs[5] == 6
        assert coeffs[9] == 7
        assert coeffs[13] == 8
        # f2 at slot 2: positions 2, 6, 10, 14 -> [9, 10, 11, 12]
        assert coeffs[2] == 9
        assert coeffs[6] == 10
        assert coeffs[10] == 11
        assert coeffs[14] == 12
        # f3 at slot 3: positions 3, 7, 11, 15 -> [13, 14, 15, 16]
        assert coeffs[3] == 13
        assert coeffs[7] == 14
        assert coeffs[11] == 15
        assert coeffs[15] == 16

    def test_single_element_d1(self) -> None:
        """embed with d=1 (single element) copies it."""
        from pir.primitives.ring_ops import embed

        elem = PolynomialRing.from_coefficients([3, 7, 11, 2], 4, 17)
        result = embed([elem], 4)
        assert result == elem

    def test_zero_elements_embed_to_zero(self) -> None:
        """Embedding all-zero elements gives zero."""
        from pir.primitives.ring_ops import embed

        zeros = [PolynomialRing.zero(4, 17) for _ in range(4)]
        result = embed(zeros, 16)
        assert result == PolynomialRing.zero(16, 17)

    def test_d_equals_2_with_n8_q97(self) -> None:
        """embed with d=2, n2=4, target_n=8."""
        from pir.primitives.ring_ops import embed

        f0 = PolynomialRing.from_coefficients([10, 20, 30, 40], 4, 97)
        f1 = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 97)

        result = embed([f0, f1], 8)
        coeffs = result.coefficients
        # f0 at slot 0: positions 0, 2, 4, 6 -> [10, 20, 30, 40]
        # f1 at slot 1: positions 1, 3, 5, 7 -> [1, 2, 3, 4]
        assert coeffs == [10, 1, 20, 2, 30, 3, 40, 4]


class TestProject:
    """Tests for project(elem, target_n) -> list[PolynomialRing]."""

    def test_extracts_d_subpolynomials(self) -> None:
        """project extracts d=4 sub-polynomials from R_{16,17} element."""
        from pir.primitives.ring_ops import project

        coeffs = list(range(16))
        elem = PolynomialRing.from_coefficients(coeffs, 16, 17)
        result = project(elem, 4)

        assert len(result) == 4
        # Slot 0: positions 0, 4, 8, 12
        assert result[0].coefficients == [0, 4, 8, 12]
        # Slot 1: positions 1, 5, 9, 13
        assert result[1].coefficients == [1, 5, 9, 13]
        # Slot 2: positions 2, 6, 10, 14
        assert result[2].coefficients == [2, 6, 10, 14]
        # Slot 3: positions 3, 7, 11, 15
        assert result[3].coefficients == [3, 7, 11, 15]

    def test_zero_projects_to_zeros(self) -> None:
        """Projecting zero gives list of zeros."""
        from pir.primitives.ring_ops import project

        zero = PolynomialRing.zero(16, 17)
        result = project(zero, 4)
        assert len(result) == 4
        for sub in result:
            assert sub == PolynomialRing.zero(4, 17)

    def test_d_equals_1_returns_single_copy(self) -> None:
        """project with target_n == n returns list with one copy."""
        from pir.primitives.ring_ops import project

        elem = PolynomialRing.from_coefficients([3, 7, 11, 2], 4, 17)
        result = project(elem, 4)
        assert len(result) == 1
        assert result[0] == elem

    def test_all_results_correct_ring_params(self) -> None:
        """Each projected element has correct (target_n, q)."""
        from pir.primitives.ring_ops import project

        elem = PolynomialRing.from_coefficients(list(range(16)), 16, 257)
        result = project(elem, 4)
        for sub in result:
            assert sub.degree == 4
            assert sub.modulus == 257

    def test_d_equals_2_with_n8_q97(self) -> None:
        """project with d=2, n1=8, target_n=4."""
        from pir.primitives.ring_ops import project

        coeffs = [10, 1, 20, 2, 30, 3, 40, 4]
        elem = PolynomialRing.from_coefficients(coeffs, 8, 97)
        result = project(elem, 4)

        assert len(result) == 2
        # Slot 0: positions 0, 2, 4, 6
        assert result[0].coefficients == [10, 20, 30, 40]
        # Slot 1: positions 1, 3, 5, 7
        assert result[1].coefficients == [1, 2, 3, 4]


class TestSingleSlotRoundtrip:
    """Tests for project_at(embed_at(f, j, d, n1), j, n2) == f."""

    def test_slot0_roundtrip(self) -> None:
        """project_at(embed_at(f, 0, d, n1), 0, n2) == f."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        embedded = embed_at(f, 0, 4, 16)
        recovered = project_at(embedded, 0, 4)
        assert recovered == f

    def test_slot1_roundtrip(self) -> None:
        """project_at(embed_at(f, 1, d, n1), 1, n2) == f."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 17)
        embedded = embed_at(f, 1, 4, 16)
        recovered = project_at(embedded, 1, 4)
        assert recovered == f

    def test_slot2_roundtrip(self) -> None:
        """project_at(embed_at(f, 2, d, n1), 2, n2) == f."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([9, 10, 11, 12], 4, 17)
        embedded = embed_at(f, 2, 4, 16)
        recovered = project_at(embedded, 2, 4)
        assert recovered == f

    def test_slot3_roundtrip(self) -> None:
        """project_at(embed_at(f, 3, d, n1), 3, n2) == f."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([13, 14, 15, 16], 4, 17)
        embedded = embed_at(f, 3, 4, 16)
        recovered = project_at(embedded, 3, 4)
        assert recovered == f


class TestCrossSlotIsolation:
    """Tests for project_at(embed_at(f, j, d, n1), k, n2) == 0 when k != j."""

    def test_slot0_isolated_from_slot1(self) -> None:
        """project_at(embed_at(f, 0), 1) == zero."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        embedded = embed_at(f, 0, 4, 16)
        cross = project_at(embedded, 1, 4)
        assert cross == PolynomialRing.zero(4, 17)

    def test_slot1_isolated_from_slot0(self) -> None:
        """project_at(embed_at(f, 1), 0) == zero."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 17)
        embedded = embed_at(f, 1, 4, 16)
        cross = project_at(embedded, 0, 4)
        assert cross == PolynomialRing.zero(4, 17)

    def test_all_cross_slots_are_zero(self) -> None:
        """All cross-slot projections are zero for all slots."""
        from pir.primitives.ring_ops import embed_at, project_at

        f = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        d = 4
        n1 = 16
        n2 = 4
        zero = PolynomialRing.zero(n2, 17)

        for j in range(d):
            embedded = embed_at(f, j, d, n1)
            for k in range(d):
                if k != j:
                    cross = project_at(embedded, k, n2)
                    assert cross == zero, (
                        f"Cross-slot (j={j}, k={k}) should be zero"
                    )


class TestFullRoundtrip:
    """Tests for project(embed(elems, n1), n2) == elems."""

    def test_roundtrip_d4_n4_q17(self) -> None:
        """Full embed-then-project roundtrip with d=4."""
        from pir.primitives.ring_ops import embed, project

        elems = [
            PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17),
            PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 17),
            PolynomialRing.from_coefficients([9, 10, 11, 12], 4, 17),
            PolynomialRing.from_coefficients([13, 14, 15, 16], 4, 17),
        ]
        packed = embed(elems, 16)
        recovered = project(packed, 4)

        assert len(recovered) == 4
        for i in range(4):
            assert recovered[i] == elems[i], (
                f"Slot {i}: expected {elems[i].coefficients}, "
                f"got {recovered[i].coefficients}"
            )

    def test_roundtrip_d2_n4_q97(self) -> None:
        """Full roundtrip with d=2."""
        from pir.primitives.ring_ops import embed, project

        elems = [
            PolynomialRing.from_coefficients([10, 20, 30, 40], 4, 97),
            PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 97),
        ]
        packed = embed(elems, 8)
        recovered = project(packed, 4)

        assert len(recovered) == 2
        for i in range(2):
            assert recovered[i] == elems[i]

    def test_roundtrip_d1(self) -> None:
        """Full roundtrip with d=1 (trivial packing)."""
        from pir.primitives.ring_ops import embed, project

        elem = PolynomialRing.from_coefficients([3, 7, 11, 2], 4, 17)
        packed = embed([elem], 4)
        recovered = project(packed, 4)

        assert len(recovered) == 1
        assert recovered[0] == elem

    def test_roundtrip_zeros(self) -> None:
        """Full roundtrip with all-zero elements."""
        from pir.primitives.ring_ops import embed, project

        zeros = [PolynomialRing.zero(4, 17) for _ in range(4)]
        packed = embed(zeros, 16)
        recovered = project(packed, 4)

        for i in range(4):
            assert recovered[i] == PolynomialRing.zero(4, 17)

    def test_roundtrip_random_elements(
        self, seeded_sampler: "DeterministicSampler"  # noqa: F821
    ) -> None:
        """Roundtrip works with random elements from seeded sampler."""
        from pir.primitives.ring_ops import embed, project
        from pir.primitives.sampling import DeterministicSampler

        sampler = DeterministicSampler(b"roundtrip-test-seed")
        n2, q = 4, 97
        d = 4
        n1 = n2 * d

        elems = [
            PolynomialRing.from_coefficients(
                sampler.uniform_poly(n2, q), n2, q
            )
            for _ in range(d)
        ]

        packed = embed(elems, n1)
        recovered = project(packed, n2)

        for i in range(d):
            assert recovered[i] == elems[i], f"Slot {i} roundtrip failed"

    def test_roundtrip_multiple_ring_params(
        self, ring_params: tuple[int, int]
    ) -> None:
        """Roundtrip works for all parametrized (n, q) pairs."""
        from pir.primitives.ring_ops import embed, project
        from pir.primitives.sampling import DeterministicSampler

        n1, q = ring_params
        if n1 < 4:
            pytest.skip("Need n1 >= 4 for d=2 test")
        d = 2
        n2 = n1 // d

        sampler = DeterministicSampler(b"multi-param-seed")
        elems = [
            PolynomialRing.from_coefficients(
                sampler.uniform_poly(n2, q), n2, q
            )
            for _ in range(d)
        ]

        packed = embed(elems, n1)
        recovered = project(packed, n2)

        for i in range(d):
            assert recovered[i] == elems[i], (
                f"n1={n1}, q={q}: slot {i} roundtrip failed"
            )

    def test_roundtrip_d4_with_larger_ring(self) -> None:
        """Roundtrip with d=4, n2=16, n1=64, q=65537."""
        from pir.primitives.ring_ops import embed, project
        from pir.primitives.sampling import DeterministicSampler

        n2, q = 16, 65537
        d = 4
        n1 = n2 * d

        sampler = DeterministicSampler(b"large-roundtrip")
        elems = [
            PolynomialRing.from_coefficients(
                sampler.uniform_poly(n2, q), n2, q
            )
            for _ in range(d)
        ]

        packed = embed(elems, n1)
        recovered = project(packed, n2)

        for i in range(d):
            assert recovered[i] == elems[i]
