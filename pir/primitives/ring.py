"""Reference implementation of polynomial ring R_{n,q} = Z_q[X]/(X^n + 1).

Implements: Section 2.2, negacyclic polynomial ring.

Provides a concrete PolynomialRing class that structurally satisfies the
RingElement Protocol. Uses schoolbook multiplication for clarity over
performance. All coefficients are stored in reduced form [0, q).

The ring R_{n,q} = Z_q[X]/(X^n + 1) consists of polynomials of degree
less than n with integer coefficients modulo q. Multiplication reduces
modulo the cyclotomic polynomial X^n + 1, which gives negacyclic
semantics: X^n = -1 (not +1).
"""

from __future__ import annotations

from typing import Self


def _is_power_of_2(n: int) -> bool:
    """Check if n is a positive power of 2.

    Args:
        n: Integer to check.

    Returns:
        True if n is a positive power of 2.
    """
    return n > 0 and (n & (n - 1)) == 0


def _negacyclic_mul(a: list[int], b: list[int], n: int, q: int) -> list[int]:
    """Schoolbook multiplication in R_{n,q} = Z_q[X]/(X^n + 1).

    Implements: Section 2.2, polynomial multiplication.

    For indices i+j < n, the product coefficient is added normally.
    For indices i+j >= n, X^(i+j) = X^(i+j-n) * X^n = -X^(i+j-n)
    because X^n = -1 mod (X^n + 1). So the product coefficient
    is subtracted at position (i+j - n).

    Args:
        a: Coefficients of first polynomial (length n, reduced mod q).
        b: Coefficients of second polynomial (length n, reduced mod q).
        n: Ring degree.
        q: Ring modulus.

    Returns:
        Coefficients of the product polynomial (length n, reduced mod q).
    """
    result = [0] * n
    for i in range(n):
        for j in range(n):
            idx = i + j
            if idx < n:
                result[idx] = (result[idx] + a[i] * b[j]) % q
            else:
                result[idx - n] = (result[idx - n] - a[i] * b[j]) % q
    return result


class PolynomialRing:
    """Reference implementation of polynomial ring R_{n,q} = Z_q[X]/(X^n + 1).

    Implements: Section 2.2, negacyclic polynomial ring.

    Uses schoolbook multiplication for clarity over performance. All
    coefficients are stored in canonical reduced form [0, q).

    Structurally satisfies the RingElement Protocol defined in
    pir/protocols.py. Arithmetic between elements with different
    (n, q) raises ValueError.

    Example:
        >>> a = PolynomialRing.from_coefficients([1, 1], 4, 17)
        >>> b = PolynomialRing.from_coefficients([1, 1], 4, 17)
        >>> (a * b).coefficients
        [1, 2, 1, 0]
    """

    __slots__ = ("_coefficients", "_n", "_q")

    def __init__(self, coefficients: list[int], n: int, q: int) -> None:
        """Create a polynomial ring element.

        Args:
            coefficients: Coefficient list. Zero-padded if shorter than n.
                Must not exceed length n.
            n: Ring degree (must be a positive power of 2).
            q: Ring modulus (must be a positive integer).

        Raises:
            ValueError: If n is not a power of 2, q is not positive,
                or len(coefficients) > n.
        """
        if not _is_power_of_2(n):
            raise ValueError(
                f"n must be a positive power of 2, got {n}"
            )
        if q <= 0:
            raise ValueError(
                f"q must be a positive integer, got {q}"
            )
        if len(coefficients) > n:
            raise ValueError(
                f"Too many coefficients: got {len(coefficients)}, max {n}"
            )
        # Zero-pad to length n and reduce mod q
        padded = coefficients + [0] * (n - len(coefficients))
        self._coefficients = [c % q for c in padded]
        self._n = n
        self._q = q

    @property
    def degree(self) -> int:
        """Ring degree n (number of coefficients)."""
        return self._n

    @property
    def modulus(self) -> int:
        """Ring modulus q (coefficients live in Z_q)."""
        return self._q

    @property
    def coefficients(self) -> list[int]:
        """Coefficient list [a_0, a_1, ..., a_{n-1}] in [0, q).

        Returns a copy to prevent external mutation.
        """
        return list(self._coefficients)

    @classmethod
    def from_coefficients(cls, coeffs: list[int], n: int, q: int) -> Self:
        """Create a ring element from a coefficient list.

        Args:
            coeffs: Coefficient list. Padded with zeros if shorter than n.
                Must not exceed length n.
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            Ring element with the given coefficients reduced mod q.

        Raises:
            ValueError: If len(coeffs) > n, or n is not a power of 2.
        """
        return cls(coeffs, n, q)

    @classmethod
    def zero(cls, n: int, q: int) -> Self:
        """Create the zero element of R_{n,q}.

        Args:
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            The additive identity (all-zero coefficients).
        """
        return cls([], n, q)

    @classmethod
    def monomial(cls, degree: int, n: int, q: int) -> Self:
        """Create the monomial X^degree in R_{n,q}.

        Args:
            degree: Exponent of X (must be in [0, n)).
            n: Ring degree (power of 2).
            q: Ring modulus (positive integer).

        Returns:
            Ring element X^degree.

        Raises:
            ValueError: If degree is not in [0, n).
        """
        if not (0 <= degree < n):
            raise ValueError(
                f"degree must be in [0, {n}), got {degree}"
            )
        coeffs = [0] * n
        coeffs[degree] = 1
        return cls(coeffs, n, q)

    def _check_compatible(self, other: PolynomialRing) -> None:
        """Check that other has the same (n, q) parameters.

        Args:
            other: Another ring element.

        Raises:
            ValueError: If degree or modulus differs.
        """
        if self._n != other._n or self._q != other._q:
            raise ValueError(
                f"Incompatible ring parameters: "
                f"(n={self._n}, q={self._q}) vs "
                f"(n={other._n}, q={other._q})"
            )

    def __add__(self, other: object) -> PolynomialRing:
        """Add two ring elements coefficient-wise mod q.

        Args:
            other: Ring element to add.

        Returns:
            Sum of the two elements.

        Raises:
            ValueError: If (n, q) parameters differ.
        """
        if not isinstance(other, PolynomialRing):
            return NotImplemented
        self._check_compatible(other)
        coeffs = [
            (a + b) % self._q
            for a, b in zip(self._coefficients, other._coefficients)
        ]
        return PolynomialRing(coeffs, self._n, self._q)

    def __sub__(self, other: object) -> PolynomialRing:
        """Subtract two ring elements coefficient-wise mod q.

        Args:
            other: Ring element to subtract.

        Returns:
            Difference of the two elements.

        Raises:
            ValueError: If (n, q) parameters differ.
        """
        if not isinstance(other, PolynomialRing):
            return NotImplemented
        self._check_compatible(other)
        coeffs = [
            (a - b) % self._q
            for a, b in zip(self._coefficients, other._coefficients)
        ]
        return PolynomialRing(coeffs, self._n, self._q)

    def __mul__(self, other: PolynomialRing | int) -> PolynomialRing:
        """Multiply by another ring element (negacyclic) or scalar mod q.

        Args:
            other: Ring element for polynomial multiplication, or
                integer for scalar multiplication.

        Returns:
            Product of the two elements.

        Raises:
            ValueError: If polynomial multiply with incompatible (n, q).
        """
        if isinstance(other, int):
            coeffs = [(c * other) % self._q for c in self._coefficients]
            return PolynomialRing(coeffs, self._n, self._q)
        if isinstance(other, PolynomialRing):
            self._check_compatible(other)
            coeffs = _negacyclic_mul(
                self._coefficients, other._coefficients,
                self._n, self._q,
            )
            return PolynomialRing(coeffs, self._n, self._q)
        return NotImplemented

    def __rmul__(self, other: int) -> PolynomialRing:
        """Right-multiply by a scalar integer.

        Args:
            other: Scalar integer.

        Returns:
            Scalar product.
        """
        if isinstance(other, int):
            return self.__mul__(other)
        return NotImplemented

    def __neg__(self) -> PolynomialRing:
        """Negate all coefficients mod q.

        Returns:
            Additive inverse of this element.
        """
        coeffs = [(-c) % self._q for c in self._coefficients]
        return PolynomialRing(coeffs, self._n, self._q)

    def __eq__(self, other: object) -> bool:
        """Check equality of ring elements.

        Two elements are equal if they have the same degree, modulus,
        and coefficients.

        Args:
            other: Object to compare with.

        Returns:
            True if equal, False otherwise.
        """
        if not isinstance(other, PolynomialRing):
            return NotImplemented
        return (
            self._n == other._n
            and self._q == other._q
            and self._coefficients == other._coefficients
        )

    def __ne__(self, other: object) -> bool:
        """Check inequality of ring elements.

        Args:
            other: Object to compare with.

        Returns:
            True if not equal, False otherwise.
        """
        result = self.__eq__(other)
        if result is NotImplemented:
            return NotImplemented
        return not result

    def __repr__(self) -> str:
        """String representation for debugging.

        Returns:
            String like 'PolynomialRing(coeffs=[1, 2, 0, 0], n=4, q=17)'.
        """
        return (
            f"PolynomialRing(coeffs={self._coefficients}, "
            f"n={self._n}, q={self._q})"
        )
