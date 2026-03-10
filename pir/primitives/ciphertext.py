"""Ciphertext type hierarchy for RLWE encryption.

Implements: VIA Section 2.2, ciphertext types.

Provides four frozen dataclass types:
- SecretKey: wraps a PolynomialRing for type safety
- RLWECiphertext: (mask, body) pair with validation
- RLevCiphertext: tuple of RLWE ciphertexts at gadget-scaled messages
- RGSWCiphertext: pair of RLev components for homomorphic multiplication

All types are immutable (frozen=True) to prevent accidental ciphertext
mutation during homomorphic operations.
"""

from __future__ import annotations

from dataclasses import dataclass

from pir.primitives.ring import PolynomialRing


@dataclass(frozen=True)
class SecretKey:
    """Secret key wrapping a PolynomialRing for type safety.

    Provides mypy-level protection against passing a random polynomial
    where a key is expected.

    Args:
        poly: The secret key polynomial in R_{n,q}.
    """

    poly: PolynomialRing


@dataclass(frozen=True)
class RLWECiphertext:
    """RLWE ciphertext (mask, body) where body = mask*S + E + Delta*M.

    The mask (A) and body (B) are polynomials in R_{n,q}. They must
    share the same ring parameters (degree n and modulus q).

    Args:
        mask: The random mask polynomial A in R_{n,q}.
        body: The body polynomial B = A*S + E + Delta*M in R_{n,q}.

    Raises:
        ValueError: If mask and body have different degree or modulus.
    """

    mask: PolynomialRing
    body: PolynomialRing

    def __post_init__(self) -> None:
        """Validate that mask and body have compatible ring parameters."""
        if self.mask.degree != self.body.degree:
            raise ValueError(
                f"mask and body must have same degree: "
                f"{self.mask.degree} != {self.body.degree}"
            )
        if self.mask.modulus != self.body.modulus:
            raise ValueError(
                f"mask and body must have same modulus: "
                f"{self.mask.modulus} != {self.body.modulus}"
            )

    @property
    def degree(self) -> int:
        """Ring degree n of this ciphertext."""
        return self.mask.degree

    @property
    def modulus(self) -> int:
        """Ring modulus q of this ciphertext."""
        return self.mask.modulus


@dataclass(frozen=True)
class RLevCiphertext:
    """RLev ciphertext: tuple of RLWE ciphertexts at gadget-scaled messages.

    An RLev encryption of M consists of l RLWE ciphertexts, each
    encrypting M * g[i] where g[i] is the i-th gadget vector entry.

    Args:
        samples: Tuple of RLWECiphertext instances.
    """

    samples: tuple[RLWECiphertext, ...]

    @property
    def depth(self) -> int:
        """Number of RLWE samples (gadget depth l)."""
        return len(self.samples)


@dataclass(frozen=True)
class RGSWCiphertext:
    """RGSW ciphertext: pair of RLev encrypting -S*M and M.

    The RGSW encryption of M under key S consists of:
    - neg_s_m: RLev_S(-S*M)
    - m: RLev_S(M)

    This structure enables the external product (homomorphic multiplication)
    by decomposing an RLWE ciphertext's mask and body separately.

    Args:
        neg_s_m: RLev encryption of -S*M.
        m: RLev encryption of M.
    """

    neg_s_m: RLevCiphertext
    m: RLevCiphertext
