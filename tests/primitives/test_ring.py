"""Comprehensive tests for PolynomialRing negacyclic arithmetic.

Tests cover construction, negacyclic multiplication, addition/subtraction,
scalar multiplication, negation, equality, algebraic properties (100 random
triples), cross-parameter rejection, and Protocol compliance.

All hand-verifiable examples use R_{4,17} (n=4, q=17).
"""

import pytest

from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler
from pir.protocols import RingElement


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------


class TestConstruction:
    """Tests for PolynomialRing construction and factory methods."""

    def test_from_coefficients_zero_pads(self) -> None:
        """from_coefficients([1, 2, 3], 4, 17) zero-pads to [1, 2, 3, 0]."""
        r = PolynomialRing.from_coefficients([1, 2, 3], 4, 17)
        assert r.coefficients == [1, 2, 3, 0]

    def test_from_coefficients_rejects_too_many(self) -> None:
        """from_coefficients with len > n raises ValueError."""
        with pytest.raises(ValueError, match="Too many coefficients"):
            PolynomialRing.from_coefficients([1, 2, 3, 4, 5], 4, 17)

    def test_from_coefficients_auto_reduces_mod_q(self) -> None:
        """from_coefficients([20, -3], 4, 17) auto-reduces to [3, 14, 0, 0]."""
        r = PolynomialRing.from_coefficients([20, -3], 4, 17)
        assert r.coefficients == [3, 14, 0, 0]

    def test_zero_creates_all_zeros(self) -> None:
        """zero(4, 17) creates element with coefficients [0, 0, 0, 0]."""
        r = PolynomialRing.zero(4, 17)
        assert r.coefficients == [0, 0, 0, 0]

    def test_monomial_creates_x_squared(self) -> None:
        """monomial(2, 4, 17) creates [0, 0, 1, 0] (X^2)."""
        r = PolynomialRing.monomial(2, 4, 17)
        assert r.coefficients == [0, 0, 1, 0]

    def test_monomial_rejects_degree_ge_n(self) -> None:
        """monomial(4, 4, 17) raises ValueError (degree >= n)."""
        with pytest.raises(ValueError, match="degree"):
            PolynomialRing.monomial(4, 4, 17)

    def test_properties(self) -> None:
        """Properties return correct n, q, and coefficient list."""
        r = PolynomialRing.from_coefficients([1, 2, 3], 4, 17)
        assert r.degree == 4
        assert r.modulus == 17
        assert r.coefficients == [1, 2, 3, 0]

    def test_coefficients_returns_copy(self) -> None:
        """Modifying returned coefficients does not alter the element."""
        r = PolynomialRing.from_coefficients([1, 2, 3], 4, 17)
        coeffs = r.coefficients
        coeffs[0] = 999
        assert r.coefficients == [1, 2, 3, 0]

    def test_n_must_be_power_of_2(self) -> None:
        """Non-power-of-2 degree raises ValueError."""
        with pytest.raises(ValueError, match="power of 2"):
            PolynomialRing.from_coefficients([1], 3, 17)

    def test_q_must_be_positive(self) -> None:
        """Non-positive modulus raises ValueError."""
        with pytest.raises(ValueError, match="positive"):
            PolynomialRing.from_coefficients([1], 4, 0)

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_construction_at_multiple_sizes(self, n: int, q: int) -> None:
        """Construction works at all target parameter sizes."""
        r = PolynomialRing.from_coefficients([1, 2], n, q)
        assert r.degree == n
        assert r.modulus == q
        assert len(r.coefficients) == n


# ---------------------------------------------------------------------------
# Negacyclic Multiplication (CRITICAL)
# ---------------------------------------------------------------------------


class TestNegacyclicMultiplication:
    """Tests for negacyclic multiplication in R_{n,q} = Z_q[X]/(X^n + 1)."""

    def test_x3_times_x_equals_neg1(self) -> None:
        """X^3 * X = X^4 = -1 mod (X^4+1), so coeffs = [16, 0, 0, 0]."""
        x3 = PolynomialRing.monomial(3, 4, 17)
        x1 = PolynomialRing.monomial(1, 4, 17)
        result = x3 * x1
        # X^4 = -1 mod (X^4 + 1), and -1 mod 17 = 16
        assert result.coefficients == [16, 0, 0, 0]

    def test_one_plus_x_squared(self) -> None:
        """(1+X) * (1+X) = 1 + 2X + X^2, so coeffs = [1, 2, 1, 0]."""
        a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        result = a * a
        assert result.coefficients == [1, 2, 1, 0]

    def test_x2_times_x3_equals_neg_x(self) -> None:
        """X^2 * X^3 = X^5 = -X mod (X^4+1), so coeffs = [0, 16, 0, 0]."""
        x2 = PolynomialRing.monomial(2, 4, 17)
        x3 = PolynomialRing.monomial(3, 4, 17)
        result = x2 * x3
        # X^5 = X * X^4 = X * (-1) = -X, and -1 mod 17 = 16
        assert result.coefficients == [0, 16, 0, 0]

    def test_xn_evaluates_to_neg1(self) -> None:
        """X^n evaluates to -1 (negacyclic, NOT cyclic) for all parameter sizes."""
        for n, q in [(4, 17), (8, 97), (16, 257), (64, 65537)]:
            # X^{n-1} * X = X^n = -1 mod (X^n + 1)
            x_n_minus_1 = PolynomialRing.monomial(n - 1, n, q)
            x = PolynomialRing.monomial(1, n, q)
            result = x_n_minus_1 * x
            expected = [q - 1] + [0] * (n - 1)  # -1 mod q
            assert result.coefficients == expected, (
                f"X^{n} should be -1 mod (X^{n}+1) at (n={n}, q={q})"
            )

    def test_multiply_by_zero(self) -> None:
        """Any element times zero is zero."""
        a = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        z = PolynomialRing.zero(4, 17)
        assert (a * z).coefficients == [0, 0, 0, 0]

    def test_multiply_by_one(self) -> None:
        """Any element times 1 (constant polynomial) is itself."""
        a = PolynomialRing.from_coefficients([3, 5, 7, 11], 4, 17)
        one = PolynomialRing.from_coefficients([1], 4, 17)
        assert (a * one).coefficients == [3, 5, 7, 11]


# ---------------------------------------------------------------------------
# Addition / Subtraction
# ---------------------------------------------------------------------------


class TestAdditionSubtraction:
    """Tests for coefficient-wise addition and subtraction mod q."""

    def test_add_basic(self) -> None:
        """(1 + X) + (2 + 3X) = (3 + 4X) in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        b = PolynomialRing.from_coefficients([2, 3], 4, 17)
        result = a + b
        assert result.coefficients == [3, 4, 0, 0]

    def test_sub_basic(self) -> None:
        """(1 + X) - (2 + 3X) = (-1 - 2X) = (16 + 15X) in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        b = PolynomialRing.from_coefficients([2, 3], 4, 17)
        result = a - b
        # -1 mod 17 = 16, -2 mod 17 = 15
        assert result.coefficients == [16, 15, 0, 0]

    def test_add_zero_identity(self) -> None:
        """a + zero = a for any a."""
        a = PolynomialRing.from_coefficients([5, 10, 15, 2], 4, 17)
        z = PolynomialRing.zero(4, 17)
        assert (a + z).coefficients == a.coefficients

    def test_add_with_modular_wraparound(self) -> None:
        """Addition wraps around modulus correctly."""
        a = PolynomialRing.from_coefficients([15], 4, 17)
        b = PolynomialRing.from_coefficients([5], 4, 17)
        result = a + b
        # 15 + 5 = 20, 20 mod 17 = 3
        assert result.coefficients == [3, 0, 0, 0]


# ---------------------------------------------------------------------------
# Scalar Multiplication
# ---------------------------------------------------------------------------


class TestScalarMultiplication:
    """Tests for scalar * ring and ring * scalar operations."""

    def test_scalar_mul_right(self) -> None:
        """(1 + X) * 3 = (3 + 3X) in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        result = a * 3
        assert result.coefficients == [3, 3, 0, 0]

    def test_scalar_mul_left(self) -> None:
        """3 * (1 + X) = (3 + 3X) in R_{4,17} (commutative with int)."""
        a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        result = 3 * a
        assert result.coefficients == [3, 3, 0, 0]

    def test_scalar_mul_zero(self) -> None:
        """0 * any = zero."""
        a = PolynomialRing.from_coefficients([5, 10, 15], 4, 17)
        result = 0 * a
        assert result.coefficients == [0, 0, 0, 0]

    def test_scalar_mul_with_wraparound(self) -> None:
        """Scalar multiply wraps mod q."""
        a = PolynomialRing.from_coefficients([10], 4, 17)
        result = a * 5
        # 10 * 5 = 50, 50 mod 17 = 16
        assert result.coefficients == [16, 0, 0, 0]


# ---------------------------------------------------------------------------
# Negation
# ---------------------------------------------------------------------------


class TestNegation:
    """Tests for unary negation (additive inverse)."""

    def test_negate_basic(self) -> None:
        """-(1 + 2X) = (16 + 15X) in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1, 2], 4, 17)
        result = -a
        # -1 mod 17 = 16, -2 mod 17 = 15
        assert result.coefficients == [16, 15, 0, 0]

    def test_negate_zero(self) -> None:
        """-zero = zero."""
        z = PolynomialRing.zero(4, 17)
        assert (-z).coefficients == [0, 0, 0, 0]

    def test_double_negate_identity(self) -> None:
        """-(-a) == a."""
        a = PolynomialRing.from_coefficients([3, 7, 11, 13], 4, 17)
        assert (-(-a)).coefficients == a.coefficients


# ---------------------------------------------------------------------------
# Equality
# ---------------------------------------------------------------------------


class TestEquality:
    """Tests for equality and inequality comparison."""

    def test_equal_with_zero_padding(self) -> None:
        """[1, 2] == [1, 2, 0, 0] when both are in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1, 2], 4, 17)
        b = PolynomialRing.from_coefficients([1, 2, 0, 0], 4, 17)
        assert a == b

    def test_not_equal_different_coeffs(self) -> None:
        """[1] != [2] in R_{4,17}."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        b = PolynomialRing.from_coefficients([2], 4, 17)
        assert a != b

    def test_not_equal_different_type(self) -> None:
        """PolynomialRing != non-PolynomialRing."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        assert a != 42
        assert a != "not a ring"

    def test_repr(self) -> None:
        """__repr__ includes coefficients, n, and q."""
        r = PolynomialRing.from_coefficients([1, 2], 4, 17)
        s = repr(r)
        assert "PolynomialRing" in s
        assert "1" in s
        assert "2" in s


# ---------------------------------------------------------------------------
# Algebraic Properties (100 random triples at n=4, q=17)
# ---------------------------------------------------------------------------


class TestAlgebraicProperties:
    """Property tests with 100 random triples at small parameters."""

    @pytest.fixture(autouse=True)
    def _setup(self) -> None:
        """Set up random elements for property testing."""
        self.n = 4
        self.q = 17
        self.sampler = DeterministicSampler(b"algebraic-properties-seed")
        self.iterations = 100

    def _random_element(self) -> PolynomialRing:
        """Generate a random ring element using the deterministic sampler."""
        coeffs = self.sampler.uniform_poly(self.n, self.q)
        return PolynomialRing.from_coefficients(coeffs, self.n, self.q)

    def test_addition_commutativity(self) -> None:
        """a + b == b + a for 100 random pairs."""
        for _ in range(self.iterations):
            a = self._random_element()
            b = self._random_element()
            assert a + b == b + a

    def test_multiplication_commutativity(self) -> None:
        """a * b == b * a for 100 random pairs."""
        for _ in range(self.iterations):
            a = self._random_element()
            b = self._random_element()
            assert a * b == b * a

    def test_addition_associativity(self) -> None:
        """(a + b) + c == a + (b + c) for 100 random triples."""
        for _ in range(self.iterations):
            a = self._random_element()
            b = self._random_element()
            c = self._random_element()
            assert (a + b) + c == a + (b + c)

    def test_multiplication_associativity(self) -> None:
        """(a * b) * c == a * (b * c) for 100 random triples."""
        for _ in range(self.iterations):
            a = self._random_element()
            b = self._random_element()
            c = self._random_element()
            assert (a * b) * c == a * (b * c)

    def test_distributivity(self) -> None:
        """a * (b + c) == a*b + a*c for 100 random triples."""
        for _ in range(self.iterations):
            a = self._random_element()
            b = self._random_element()
            c = self._random_element()
            assert a * (b + c) == a * b + a * c

    def test_additive_identity(self) -> None:
        """a + zero == a for 100 random elements."""
        z = PolynomialRing.zero(self.n, self.q)
        for _ in range(self.iterations):
            a = self._random_element()
            assert a + z == a

    def test_additive_inverse(self) -> None:
        """a + (-a) == zero for 100 random elements."""
        z = PolynomialRing.zero(self.n, self.q)
        for _ in range(self.iterations):
            a = self._random_element()
            assert a + (-a) == z


# ---------------------------------------------------------------------------
# Cross-parameter rejection
# ---------------------------------------------------------------------------


class TestCrossParameterRejection:
    """Operations on elements with different (n, q) must raise ValueError."""

    def test_add_different_n(self) -> None:
        """Adding elements with different n raises ValueError."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        b = PolynomialRing.from_coefficients([1], 8, 17)
        with pytest.raises(ValueError, match="[Cc]ompatible|degree|modulus"):
            _ = a + b

    def test_add_different_q(self) -> None:
        """Adding elements with different q raises ValueError."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        b = PolynomialRing.from_coefficients([1], 4, 97)
        with pytest.raises(ValueError, match="[Cc]ompatible|degree|modulus"):
            _ = a + b

    def test_sub_different_params(self) -> None:
        """Subtracting elements with different params raises ValueError."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        b = PolynomialRing.from_coefficients([1], 8, 97)
        with pytest.raises(ValueError, match="[Cc]ompatible|degree|modulus"):
            _ = a - b

    def test_mul_different_params(self) -> None:
        """Multiplying elements with different params raises ValueError."""
        a = PolynomialRing.from_coefficients([1], 4, 17)
        b = PolynomialRing.from_coefficients([1], 8, 17)
        with pytest.raises(ValueError, match="[Cc]ompatible|degree|modulus"):
            _ = a * b


# ---------------------------------------------------------------------------
# Protocol compliance
# ---------------------------------------------------------------------------


class TestProtocolCompliance:
    """PolynomialRing must structurally satisfy the RingElement Protocol."""

    def test_isinstance_check(self) -> None:
        """isinstance(PolynomialRing.zero(4, 17), RingElement) is True."""
        r = PolynomialRing.zero(4, 17)
        assert isinstance(r, RingElement)

    def test_isinstance_from_coefficients(self) -> None:
        """isinstance check on from_coefficients result."""
        r = PolynomialRing.from_coefficients([1, 2, 3], 4, 17)
        assert isinstance(r, RingElement)

    def test_isinstance_monomial(self) -> None:
        """isinstance check on monomial result."""
        r = PolynomialRing.monomial(2, 4, 17)
        assert isinstance(r, RingElement)


# ---------------------------------------------------------------------------
# Multiple parameter sizes
# ---------------------------------------------------------------------------


class TestMultipleParameterSizes:
    """Verify core behaviors at all four parameter sizes."""

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_negacyclic_semantics(self, n: int, q: int) -> None:
        """X^{n-1} * X = -1 at all parameter sizes."""
        x_nm1 = PolynomialRing.monomial(n - 1, n, q)
        x = PolynomialRing.monomial(1, n, q)
        result = x_nm1 * x
        expected = [q - 1] + [0] * (n - 1)
        assert result.coefficients == expected

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_add_sub_roundtrip(self, n: int, q: int) -> None:
        """(a + b) - b == a at all parameter sizes."""
        a = PolynomialRing.from_coefficients([1, 2, 3], n, q)
        b = PolynomialRing.from_coefficients([4, 5, 6], n, q)
        assert (a + b) - b == a

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_scalar_mul(self, n: int, q: int) -> None:
        """Scalar multiplication at all parameter sizes."""
        a = PolynomialRing.from_coefficients([1, 1], n, q)
        result = 3 * a
        expected = [3, 3] + [0] * (n - 2)
        assert result.coefficients == expected

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_negation(self, n: int, q: int) -> None:
        """Negation at all parameter sizes."""
        a = PolynomialRing.from_coefficients([1, 2], n, q)
        result = -a
        expected = [q - 1, q - 2] + [0] * (n - 2)
        assert result.coefficients == expected

    @pytest.mark.parametrize("n,q", [(4, 17), (8, 97), (16, 257), (64, 65537)])
    def test_protocol_compliance(self, n: int, q: int) -> None:
        """Protocol compliance at all parameter sizes."""
        r = PolynomialRing.zero(n, q)
        assert isinstance(r, RingElement)
