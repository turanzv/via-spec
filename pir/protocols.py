"""Protocol interfaces for VIA-C PIR reference specification.

This module defines structural (Protocol-based) interfaces that any
implementation can satisfy via duck typing. Protocols grow phase-by-phase:
Phase 1 adds RingElement, later phases add RLWEScheme, PIR protocols, etc.
"""

from typing import Protocol, Self, runtime_checkable


@runtime_checkable
class RingElement(Protocol):
    """Protocol for elements of polynomial ring R_{n,q} = Z_q[X]/(X^n + 1).

    Implements: Section 2.2, RLWE ring definition.

    Ring elements support full arithmetic: add, subtract, multiply
    (negacyclic), scalar multiply, negate, and compare for equality.
    Arithmetic between elements with different (n, q) is undefined;
    implementations SHOULD raise ValueError.

    The ring R_{n,q} = Z_q[X]/(X^n + 1) consists of polynomials of degree
    less than n with coefficients in Z_q, where multiplication is reduced
    modulo the cyclotomic polynomial X^n + 1 (negacyclic: X^n = -1).
    """

    @property
    def degree(self) -> int:
        """Ring degree n (number of coefficients)."""
        ...

    @property
    def modulus(self) -> int:
        """Ring modulus q (coefficients live in Z_q)."""
        ...

    @property
    def coefficients(self) -> list[int]:
        """Coefficient list [a_0, a_1, ..., a_{n-1}] in [0, q)."""
        ...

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
        ...

    @classmethod
    def zero(cls, n: int, q: int) -> Self:
        """Create the zero element of R_{n,q}.

        Args:
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            The additive identity (all-zero coefficients).
        """
        ...

    @classmethod
    def monomial(cls, degree: int, n: int, q: int) -> Self:
        """Create the monomial X^degree in R_{n,q}.

        Args:
            degree: Exponent of X (must be in [0, n)).
            n: Ring degree (must be a power of 2).
            q: Ring modulus (positive integer).

        Returns:
            Ring element X^degree.

        Raises:
            ValueError: If degree is not in [0, n).
        """
        ...

    def __add__(self, other: "RingElement") -> "RingElement":
        """Add two ring elements coefficient-wise mod q."""
        ...

    def __sub__(self, other: "RingElement") -> "RingElement":
        """Subtract two ring elements coefficient-wise mod q."""
        ...

    def __mul__(self, other: "RingElement | int") -> "RingElement":
        """Multiply by another ring element (negacyclic) or scalar mod q."""
        ...

    def __rmul__(self, other: int) -> "RingElement":
        """Right-multiply by a scalar integer."""
        ...

    def __neg__(self) -> "RingElement":
        """Negate all coefficients mod q."""
        ...

    def __eq__(self, other: object) -> bool:
        """Check equality of ring elements (same degree, modulus, coefficients)."""
        ...

    def __ne__(self, other: object) -> bool:
        """Check inequality of ring elements."""
        ...

    def __repr__(self) -> str:
        """String representation for debugging."""
        ...
