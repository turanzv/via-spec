"""Tests for VIA approximate gadget decomposition.

Tests ENC-07: gadget_vector, gadget_decompose, and reconstruct
following VIA Section 2.2 conventions.
"""

import pytest

from pir.primitives.ring import PolynomialRing


class TestGadgetVector:
    """Tests for gadget_vector(q, base, depth) -> list[int]."""

    def test_known_values_base2_depth3_q17(self) -> None:
        """gadget_vector(17, 2, 3) == [9, 4, 2]."""
        from pir.primitives.gadget import gadget_vector

        result = gadget_vector(17, 2, 3)
        # 17/2 = 8.5 -> 9, 17/4 = 4.25 -> 4, 17/8 = 2.125 -> 2
        assert result == [9, 4, 2]

    def test_known_values_base4_depth2_q97(self) -> None:
        """gadget_vector(97, 4, 2) == [24, 6]."""
        from pir.primitives.gadget import gadget_vector

        result = gadget_vector(97, 4, 2)
        # 97/4 = 24.25 -> 24, 97/16 = 6.0625 -> 6
        assert result == [24, 6]

    def test_known_values_base2_depth4_q65537(self) -> None:
        """gadget_vector(65537, 2, 4) == [32769, 16384, 8192, 4096]."""
        from pir.primitives.gadget import gadget_vector

        result = gadget_vector(65537, 2, 4)
        # 65537/2 = 32768.5 -> 32769
        # 65537/4 = 16384.25 -> 16384
        # 65537/8 = 8192.125 -> 8192
        # 65537/16 = 4096.0625 -> 4096
        assert result == [32769, 16384, 8192, 4096]

    def test_length_equals_depth(self) -> None:
        """Result length must equal depth parameter."""
        from pir.primitives.gadget import gadget_vector

        for depth in range(1, 6):
            result = gadget_vector(257, 2, depth)
            assert len(result) == depth

    def test_integer_only_rounding(self) -> None:
        """Uses integer arithmetic, no float precision issues."""
        from pir.primitives.gadget import gadget_vector

        # Large modulus where float precision matters
        q = 2**40 + 1
        result = gadget_vector(q, 2, 10)
        # Verify each entry via integer formula
        for i, val in enumerate(result):
            divisor = 2 ** (i + 1)
            expected = (q + divisor // 2) // divisor
            assert val == expected

    def test_base8_depth2_q257(self) -> None:
        """gadget_vector(257, 8, 2) matches integer rounding."""
        from pir.primitives.gadget import gadget_vector

        result = gadget_vector(257, 8, 2)
        # 257/8 = 32.125 -> 32, 257/64 = 4.015625 -> 4
        assert result == [32, 4]


class TestGadgetDecompose:
    """Tests for gadget_decompose(elem, base, depth) -> list[PolynomialRing]."""

    def test_returns_list_of_correct_length(self) -> None:
        """Decomposition returns depth ring elements."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 17
        elem = PolynomialRing.from_coefficients([5, 3, 7, 1], n, q)
        result = gadget_decompose(elem, 2, 3)
        assert len(result) == 3

    def test_output_elements_same_ring(self) -> None:
        """Each output element has same (n, q) as input."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 17
        elem = PolynomialRing.from_coefficients([5, 3, 7, 1], n, q)
        result = gadget_decompose(elem, 2, 3)
        for digit in result:
            assert digit.degree == n
            assert digit.modulus == q

    def test_signed_balanced_digits_base2(self) -> None:
        """For B=2, centered digits are in {0, 1} = (-1, 1]."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 17
        elem = PolynomialRing.from_coefficients([5, 3, 7, 1], n, q)
        result = gadget_decompose(elem, 2, 3)
        for digit in result:
            for c in digit.coefficients:
                # Centered: c if c <= q//2 else c - q
                centered = c if c <= q // 2 else c - q
                # For B=2: digits in (-1, 1] = {0, 1}
                assert centered in (0, 1), (
                    f"Base-2 digit {centered} not in {{0, 1}}"
                )

    def test_signed_balanced_digits_base4(self) -> None:
        """For B=4, centered digits are in {-1, 0, 1, 2} = (-2, 2]."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 97
        elem = PolynomialRing.from_coefficients([50, 23, 77, 11], n, q)
        result = gadget_decompose(elem, 4, 2)
        for digit in result:
            for c in digit.coefficients:
                centered = c if c <= q // 2 else c - q
                # For B=4: digits in (-2, 2] = {-1, 0, 1, 2}
                assert -2 < centered <= 2, (
                    f"Base-4 digit {centered} not in (-2, 2]"
                )

    def test_signed_balanced_digits_base8(self) -> None:
        """For B=8, centered digits are in {-3, -2, -1, 0, 1, 2, 3, 4} = (-4, 4]."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 257
        elem = PolynomialRing.from_coefficients([100, 200, 50, 150], n, q)
        result = gadget_decompose(elem, 8, 2)
        for digit in result:
            for c in digit.coefficients:
                centered = c if c <= q // 2 else c - q
                # For B=8: digits in (-4, 4]
                assert -4 < centered <= 4, (
                    f"Base-8 digit {centered} not in (-4, 4]"
                )

    def test_zero_element_decomposes_to_zeros(self) -> None:
        """Zero element produces all-zero digits."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 17
        zero = PolynomialRing.zero(n, q)
        result = gadget_decompose(zero, 2, 3)
        for digit in result:
            assert digit == PolynomialRing.zero(n, q)

    def test_constant_polynomial(self) -> None:
        """Constant polynomial decomposes correctly."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 4, 17
        const = PolynomialRing.from_coefficients([5], n, q)
        result = gadget_decompose(const, 2, 3)
        # All output elements should be valid ring elements
        assert len(result) == 3
        for digit in result:
            assert digit.degree == n
            assert digit.modulus == q


class TestReconstruct:
    """Tests for reconstruct(digits, q, base) -> PolynomialRing."""

    def test_reconstruct_approximates_original(self) -> None:
        """reconstruct(decompose(M)) approximates M within bounded error."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = 4, 17
        elem = PolynomialRing.from_coefficients([5, 3, 7, 1], n, q)
        digits = gadget_decompose(elem, 2, 3)
        recovered = reconstruct(digits, q, 2)

        # Check per-coefficient error is small
        orig = elem.coefficients
        rec = recovered.coefficients
        for i in range(n):
            diff = (orig[i] - rec[i]) % q
            # Center the difference
            if diff > q // 2:
                diff = q - diff
            # Error should be small relative to q
            # For B=2, depth=3: q/B^depth = 17/8 ~ 2, so error bounded
            assert diff <= q // (2 ** 3), (
                f"Coeff {i}: error {diff} > {q // 8}"
            )

    def test_reconstruct_zero_digits(self) -> None:
        """Reconstructing zero digits gives zero."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = 4, 17
        zero = PolynomialRing.zero(n, q)
        digits = gadget_decompose(zero, 2, 3)
        recovered = reconstruct(digits, q, 2)
        assert recovered == zero

    def test_reconstruct_uses_gadget_vector_entries(self) -> None:
        """reconstruct computes sum(digits[i] * round(q/B^(i+1)))."""
        from pir.primitives.gadget import (
            gadget_decompose,
            gadget_vector,
            reconstruct,
        )

        n, q = 4, 97
        base, depth = 4, 2
        elem = PolynomialRing.from_coefficients([50, 23, 77, 11], n, q)
        digits = gadget_decompose(elem, base, depth)
        recovered = reconstruct(digits, q, base)

        # Manual reconstruction using gadget_vector
        gv = gadget_vector(q, base, depth)
        manual = PolynomialRing.zero(n, q)
        for i in range(depth):
            manual = manual + digits[i] * gv[i]
        assert recovered == manual

    def test_roundtrip_multiple_params(
        self, ring_params: tuple[int, int]
    ) -> None:
        """Roundtrip works across multiple (n, q) parameter sets."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = ring_params
        base, depth = 2, 4
        # Create element with varied coefficients
        coeffs = [(i * 7 + 3) % q for i in range(n)]
        elem = PolynomialRing.from_coefficients(coeffs, n, q)
        digits = gadget_decompose(elem, base, depth)
        recovered = reconstruct(digits, q, base)

        # Per-coefficient centered error bounded
        orig = elem.coefficients
        rec = recovered.coefficients
        for i in range(n):
            diff = (orig[i] - rec[i]) % q
            if diff > q // 2:
                diff = q - diff
            assert diff <= q // (base**depth) + 1, (
                f"n={n}, q={q}: coeff {i} error {diff}"
            )

    def test_roundtrip_base4_depth3(self) -> None:
        """Roundtrip with B=4, l=3."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = 8, 97
        base, depth = 4, 3
        coeffs = [i * 13 % q for i in range(n)]
        elem = PolynomialRing.from_coefficients(coeffs, n, q)
        digits = gadget_decompose(elem, base, depth)
        recovered = reconstruct(digits, q, base)

        orig = elem.coefficients
        rec = recovered.coefficients
        for i in range(n):
            diff = (orig[i] - rec[i]) % q
            if diff > q // 2:
                diff = q - diff
            assert diff <= q // (base**depth) + 1

    def test_roundtrip_base8_depth2(self) -> None:
        """Roundtrip with B=8, l=2."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = 16, 257
        base, depth = 8, 2
        coeffs = [i * 19 % q for i in range(n)]
        elem = PolynomialRing.from_coefficients(coeffs, n, q)
        digits = gadget_decompose(elem, base, depth)
        recovered = reconstruct(digits, q, base)

        orig = elem.coefficients
        rec = recovered.coefficients
        for i in range(n):
            diff = (orig[i] - rec[i]) % q
            if diff > q // 2:
                diff = q - diff
            assert diff <= q // (base**depth) + 1


class TestParameterVariations:
    """Tests that decomposition works correctly for multiple base/depth combos."""

    @pytest.mark.parametrize(
        ("base", "depth"),
        [(2, 4), (4, 3), (8, 2)],
    )
    def test_digit_range_various_params(
        self, base: int, depth: int
    ) -> None:
        """Signed balanced digit range is valid for various (base, depth)."""
        from pir.primitives.gadget import gadget_decompose

        n, q = 16, 257
        coeffs = [(i * 11 + 5) % q for i in range(n)]
        elem = PolynomialRing.from_coefficients(coeffs, n, q)
        digits = gadget_decompose(elem, base, depth)

        assert len(digits) == depth
        half_base = base // 2
        for digit in digits:
            for c in digit.coefficients:
                centered = c if c <= q // 2 else c - q
                assert -half_base < centered <= half_base, (
                    f"B={base}: digit {centered} not in "
                    f"(-{half_base}, {half_base}]"
                )

    @pytest.mark.parametrize(
        ("base", "depth"),
        [(2, 4), (4, 3), (8, 2)],
    )
    def test_roundtrip_various_params(
        self, base: int, depth: int
    ) -> None:
        """Roundtrip reconstruction approximates original for various params."""
        from pir.primitives.gadget import gadget_decompose, reconstruct

        n, q = 64, 65537
        coeffs = [(i * 37 + 13) % q for i in range(n)]
        elem = PolynomialRing.from_coefficients(coeffs, n, q)
        digits = gadget_decompose(elem, base, depth)
        recovered = reconstruct(digits, q, base)

        orig = elem.coefficients
        rec = recovered.coefficients
        for i in range(n):
            diff = (orig[i] - rec[i]) % q
            if diff > q // 2:
                diff = q - diff
            assert diff <= q // (base**depth) + 1, (
                f"B={base}, l={depth}: coeff {i} error {diff}"
            )
