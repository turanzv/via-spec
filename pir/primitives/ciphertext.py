"""Ciphertext type hierarchy for RLWE encryption.

Implements: VIA Section 2.2, ciphertext types.

Provides ten frozen dataclass types:
- SecretKey: wraps a PolynomialRing for type safety
- RLWECiphertext: (mask, body) pair with validation
- RLevCiphertext: tuple of RLWE ciphertexts at gadget-scaled messages
- RGSWCiphertext: pair of RLev components for homomorphic multiplication
- ModSwitchedCiphertext: (mask, body) with potentially different moduli
- RingSwitchKey: tuple of RLev ciphertexts for ring dimension reduction
- MLWECiphertext: (masks, body) for rank-m MLWE ciphertexts
- LWEToRLWEKey: step keys for LWE-to-RLWE conversion cascade
- QueryCompressionKey: LWE-to-RLWE key + RLWE-to-RGSW conversion key
- DecompressedQuery: RGSW ciphertexts grouped by purpose (dmux, cmux, crot)

All types are immutable (frozen=True) to prevent accidental ciphertext
mutation during homomorphic operations.
"""

from __future__ import annotations

import math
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


@dataclass(frozen=True)
class ModSwitchedCiphertext:
    """Ciphertext with mask and body at potentially different moduli.

    Transient intermediate produced by asymmetric modulus switching,
    consumed by ring_switch. The mask and body may have different
    moduli (mask at q_dst, body at q_dst_body).

    Unlike RLWECiphertext, this type does NOT validate modulus equality --
    that is the entire point. It only validates degree equality.

    Args:
        mask: The mask polynomial (at one modulus).
        body: The body polynomial (at potentially different modulus).

    Raises:
        ValueError: If mask and body have different degree.
    """

    mask: PolynomialRing
    body: PolynomialRing

    def __post_init__(self) -> None:
        """Validate that mask and body have compatible degree."""
        if self.mask.degree != self.body.degree:
            raise ValueError(
                f"mask and body must have same degree: "
                f"{self.mask.degree} != {self.body.degree}"
            )
        # Note: moduli may differ (that's the point of this type)


@dataclass(frozen=True)
class RingSwitchKey:
    """Ring-switching key: tuple of RLev ciphertexts for dimension reduction.

    Contains d = source_degree // target_degree RLev ciphertexts,
    where the j-th sample encrypts pi_j(S1) under key S2.

    Args:
        samples: Tuple of RLev ciphertexts, one per projection slot.
        source_degree: Ring degree n1 of the source ciphertext.
        target_degree: Ring degree n2 of the target ciphertext.

    Raises:
        ValueError: If len(samples) != source_degree // target_degree.
    """

    samples: tuple[RLevCiphertext, ...]
    source_degree: int
    target_degree: int

    def __post_init__(self) -> None:
        """Validate sample count matches dimension ratio."""
        expected = self.source_degree // self.target_degree
        if len(self.samples) != expected:
            raise ValueError(
                f"Expected {expected} samples (d = {self.source_degree} // "
                f"{self.target_degree}), got {len(self.samples)}"
            )


@dataclass(frozen=True)
class MLWECiphertext:
    """MLWE ciphertext: rank-m ciphertext with m masks and one body.

    An (m, n)-MLWE ciphertext consists of m mask polynomials
    A_0, ..., A_{m-1} in R_{n,q} and one body polynomial
    B = sum(A_i * S_i) + E + Delta*M in R_{n,q}.

    For LWE ciphertexts (degree=1), each component is a scalar
    wrapped in a degree-1 PolynomialRing.

    Args:
        masks: Tuple of mask polynomials (A_0, ..., A_{m-1}) in R_{n,q}.
        body: The body polynomial B in R_{n,q}.

    Raises:
        ValueError: If masks is empty, or if any mask or body has
            different degree or modulus from the others.
    """

    masks: tuple[PolynomialRing, ...]
    body: PolynomialRing

    def __post_init__(self) -> None:
        """Validate non-empty masks and consistent degree/modulus."""
        if len(self.masks) == 0:
            raise ValueError("masks must not be empty")
        expected_degree = self.body.degree
        expected_modulus = self.body.modulus
        for i, mask in enumerate(self.masks):
            if mask.degree != expected_degree:
                raise ValueError(
                    f"mask[{i}] degree {mask.degree} != "
                    f"body degree {expected_degree}"
                )
            if mask.modulus != expected_modulus:
                raise ValueError(
                    f"mask[{i}] modulus {mask.modulus} != "
                    f"body modulus {expected_modulus}"
                )

    @property
    def rank(self) -> int:
        """Number of masks m (MLWE rank)."""
        return len(self.masks)

    @property
    def degree(self) -> int:
        """Ring degree n of this ciphertext."""
        return self.body.degree

    @property
    def modulus(self) -> int:
        """Ring modulus q of this ciphertext."""
        return self.body.modulus


@dataclass(frozen=True)
class LWEToRLWEKey:
    """Key material for LWE-to-RLWE conversion cascade.

    Contains 2*(target_degree - 1) RLev key-switching keys used
    by the conv_d cascade that converts an (n,1)-MLWE (LWE) ciphertext
    into a (1,n)-MLWE (RLWE) ciphertext through iterative rank-halving
    and dimension-doubling steps. Uses the per-component key-switching
    approach where each MLWE mask is key-switched individually, requiring
    sum_{k=0}^{log_n-1} n/2^k = 2*(n-1) keys total.

    Args:
        step_keys: Tuple of RLev ciphertexts for each conversion step.
        target_degree: The target RLWE ring degree n.

    Raises:
        ValueError: If len(step_keys) != 2 * (target_degree - 1).
    """

    step_keys: tuple[RLevCiphertext, ...]
    target_degree: int

    def __post_init__(self) -> None:
        """Validate step_keys count matches 2*(target_degree - 1)."""
        expected = 2 * (self.target_degree - 1)
        if len(self.step_keys) != expected:
            raise ValueError(
                f"Expected {expected} step_keys "
                f"(2 * ({self.target_degree} - 1)), "
                f"got {len(self.step_keys)}"
            )


@dataclass(frozen=True)
class QueryCompressionKey:
    """Key material for query decompression.

    Bundles the LWE-to-RLWE conversion key and the RLWE-to-RGSW
    conversion key (RLev encryption of S^2) needed by the server to
    decompress compressed LWE queries into RGSW ciphertexts.

    Args:
        lwe_to_rlwe_key: Step keys for LWE-to-RLWE cascade.
        rlwe_to_rgsw_key: RLev_S(S^2) for RLWE-to-RGSW conversion.
    """

    lwe_to_rlwe_key: LWEToRLWEKey
    rlwe_to_rgsw_key: RLevCiphertext


@dataclass(frozen=True)
class DecompressedQuery:
    """Decompressed query: RGSW ciphertexts grouped by purpose in the Answer pipeline.

    After query decompression, the compressed LWE query is converted
    into RGSW ciphertexts that control the DMux tree (row selection),
    CMux tree (column selection), and CRot (rotation) stages of the
    VIA Answer pipeline.

    Args:
        dmux_bits: RGSW ciphertexts for DMux control (log I bits).
        cmux_bits: RGSW ciphertexts for CMux selection (log J bits).
        crot_bits: RGSW ciphertexts for CRot rotation (log(n1/n2) bits).
    """

    dmux_bits: tuple[RGSWCiphertext, ...]
    cmux_bits: tuple[RGSWCiphertext, ...]
    crot_bits: tuple[RGSWCiphertext, ...]
