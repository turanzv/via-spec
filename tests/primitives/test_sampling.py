"""Tests for DeterministicSampler determinism and distribution correctness.

All tests use fixed seeds for reproducibility. No stdlib random module
is used anywhere.
"""

import pytest

from pir.primitives.sampling import DeterministicSampler


# --- Determinism --------------------------------------------------------------


class TestDeterminism:
    """Test that same seed produces identical output."""

    def test_same_seed_same_output(self) -> None:
        """Two samplers with the same seed produce identical randbelow sequences."""
        s1 = DeterministicSampler(b"determinism-test")
        s2 = DeterministicSampler(b"determinism-test")
        values_1 = [s1.randbelow(1000) for _ in range(20)]
        values_2 = [s2.randbelow(1000) for _ in range(20)]
        assert values_1 == values_2

    def test_different_seed_different_output(self) -> None:
        """Two samplers with different seeds produce different sequences."""
        s1 = DeterministicSampler(b"seed-alpha")
        s2 = DeterministicSampler(b"seed-beta")
        values_1 = [s1.randbelow(1000) for _ in range(20)]
        values_2 = [s2.randbelow(1000) for _ in range(20)]
        assert values_1 != values_2

    def test_uniform_poly_deterministic(self) -> None:
        """Same seed produces identical uniform_poly output."""
        s1 = DeterministicSampler(b"uniform-poly-det")
        s2 = DeterministicSampler(b"uniform-poly-det")
        assert s1.uniform_poly(16, 97) == s2.uniform_poly(16, 97)

    def test_ternary_poly_deterministic(self) -> None:
        """Same seed produces identical ternary_poly output."""
        s1 = DeterministicSampler(b"ternary-poly-det")
        s2 = DeterministicSampler(b"ternary-poly-det")
        assert s1.ternary_poly(16) == s2.ternary_poly(16)


# --- Randbelow ----------------------------------------------------------------


class TestRandbelow:
    """Test randbelow range and edge cases."""

    def test_range(self) -> None:
        """1000 samples from randbelow(17) all lie in [0, 17)."""
        s = DeterministicSampler(b"range-test")
        for _ in range(1000):
            val = s.randbelow(17)
            assert 0 <= val < 17

    def test_bound_1(self) -> None:
        """randbelow(1) always returns 0."""
        s = DeterministicSampler(b"bound-1")
        for _ in range(100):
            assert s.randbelow(1) == 0

    def test_large_bound(self) -> None:
        """randbelow with a large bound (2^64) produces a valid result."""
        s = DeterministicSampler(b"large-bound")
        bound = 2**64
        val = s.randbelow(bound)
        assert 0 <= val < bound


# --- Uniform Poly -------------------------------------------------------------


class TestUniformPoly:
    """Test uniform_poly length, range, and coverage."""

    def test_length(self) -> None:
        """uniform_poly(4, 17) returns a list of length 4."""
        s = DeterministicSampler(b"up-length")
        poly = s.uniform_poly(4, 17)
        assert len(poly) == 4

    def test_range(self) -> None:
        """All coefficients in uniform_poly lie in [0, q)."""
        s = DeterministicSampler(b"up-range")
        poly = s.uniform_poly(64, 17)
        for c in poly:
            assert 0 <= c < 17

    def test_coverage(self) -> None:
        """Over many samples at q=17, all values 0-16 appear."""
        s = DeterministicSampler(b"up-coverage")
        seen: set[int] = set()
        for _ in range(1000):
            poly = s.uniform_poly(1, 17)
            seen.add(poly[0])
        assert seen == set(range(17))


# --- Ternary Poly -------------------------------------------------------------


class TestTernaryPoly:
    """Test ternary_poly values and coverage."""

    def test_length(self) -> None:
        """ternary_poly(8) returns a list of length 8."""
        s = DeterministicSampler(b"tp-length")
        poly = s.ternary_poly(8)
        assert len(poly) == 8

    def test_values(self) -> None:
        """All values in ternary_poly are in {-1, 0, 1}."""
        s = DeterministicSampler(b"tp-values")
        poly = s.ternary_poly(100)
        for v in poly:
            assert v in {-1, 0, 1}

    def test_all_values_appear(self) -> None:
        """Over 100 samples, all three ternary values appear."""
        s = DeterministicSampler(b"tp-coverage")
        seen: set[int] = set()
        for _ in range(100):
            poly = s.ternary_poly(1)
            seen.add(poly[0])
        assert seen == {-1, 0, 1}


# --- Bounded Uniform Poly ----------------------------------------------------


class TestBoundedUniformPoly:
    """Test bounded_uniform_poly range and coverage."""

    def test_length(self) -> None:
        """bounded_uniform_poly(4, 3) returns a list of length 4."""
        s = DeterministicSampler(b"bup-length")
        poly = s.bounded_uniform_poly(4, 3)
        assert len(poly) == 4

    def test_range(self) -> None:
        """All values in bounded_uniform_poly(n, 3) lie in [-3, 3]."""
        s = DeterministicSampler(b"bup-range")
        poly = s.bounded_uniform_poly(200, 3)
        for v in poly:
            assert -3 <= v <= 3

    def test_includes_negatives(self) -> None:
        """Some values in bounded_uniform_poly are negative."""
        s = DeterministicSampler(b"bup-neg")
        poly = s.bounded_uniform_poly(100, 3)
        assert any(v < 0 for v in poly)
