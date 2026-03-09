"""VIA approximate gadget decomposition.

Implements: VIA Section 2.2, approximate gadget decomposition.

Provides gadget_vector, gadget_decompose, and reconstruct for breaking
ring elements into low-norm components. The gadget convention follows VIA:
g = [round(q/B), round(q/B^2), ..., round(q/B^l)], NOT the standard GSW
convention [1, B, B^2, ...].

Decomposition is approximate: reconstruct(decompose(M)) recovers M within
a small bounded error (not exact equality). This is sufficient for the
PIR scheme's correctness because the error is absorbed into ciphertext noise.
"""

from __future__ import annotations

from pir.primitives.ring import PolynomialRing


def gadget_vector(q: int, base: int, depth: int) -> list[int]:
    """Compute the VIA approximate gadget vector.

    Returns [round(q/B), round(q/B^2), ..., round(q/B^depth)] using
    integer-only rounding to avoid float precision issues with large moduli.

    Args:
        q: Ring modulus.
        base: Gadget base B (typically 2, 4, or 8).
        depth: Gadget depth l (number of decomposition levels).

    Returns:
        List of depth integers, the gadget vector entries.
    """
    result: list[int] = []
    divisor = 1
    for _ in range(depth):
        divisor *= base
        # Integer rounding: round(q / divisor) = (q + divisor // 2) // divisor
        val = (q + divisor // 2) // divisor
        result.append(val)
    return result


def gadget_decompose(
    elem: PolynomialRing, base: int, depth: int
) -> list[PolynomialRing]:
    """Decompose a ring element into signed balanced digits.

    Produces a list of depth PolynomialRing elements where each coefficient
    (in centered representation) lies in (-B/2, B/2]. The decomposition
    satisfies: elem ~ sum(digits[i] * round(q / base^(i+1))).

    The algorithm processes each coefficient independently:
    1. Lift to centered representation (-q/2, q/2].
    2. Scale to B^l range: val = round(c_centered * B^l / q).
    3. Extract signed balanced base-B digits from scaled value.
    4. Reverse digit order so result[0] is the most significant digit,
       matching the gadget vector ordering g[0] = round(q/B).

    This follows the VIA C++ reference (functions.cpp lines 176-242),
    adapted for non-power-of-2 moduli using integer arithmetic.

    Args:
        elem: Ring element to decompose.
        base: Gadget base B.
        depth: Number of decomposition levels.

    Returns:
        List of depth PolynomialRing elements with signed balanced digit
        coefficients. Each element has the same (n, q) as the input.
        result[0] corresponds to g[0] = round(q/B) (most significant).
    """
    n = elem.degree
    q = elem.modulus
    coeffs = elem.coefficients
    half_base = base // 2
    base_pow_l = base**depth

    # Initialize output: depth lists of n coefficients (LSB first)
    digit_coeffs_lsb: list[list[int]] = [[] for _ in range(depth)]

    for c in coeffs:
        # Lift to centered representation: c_centered in (-q/2, q/2]
        c_centered = c if c <= q // 2 else c - q

        # Scale to B^l range: val = round(c_centered * B^l / q)
        # Uses integer rounding: (|c| * B^l + q // 2) // q, with sign
        if c_centered >= 0:
            val = (c_centered * base_pow_l + q // 2) // q
        else:
            val = -((-c_centered * base_pow_l + q // 2) // q)

        # Extract signed balanced base-B digits (LSB first)
        for level in range(depth):
            digit = val % base
            if digit > half_base:
                digit -= base
            digit_coeffs_lsb[level].append(digit)
            val = (val - digit) // base

    # Reverse to MSB-first ordering to match gadget vector:
    # result[0] * g[0] + result[1] * g[1] + ...
    # where g[0] = round(q/B) is the largest entry
    result: list[PolynomialRing] = []
    for level in range(depth - 1, -1, -1):
        ring_elem = PolynomialRing.from_coefficients(
            digit_coeffs_lsb[level], n, q
        )
        result.append(ring_elem)
    return result


def reconstruct(
    digits: list[PolynomialRing], q: int, base: int
) -> PolynomialRing:
    """Reconstruct a ring element from its gadget decomposition.

    Computes sum(digits[i] * round(q / base^(i+1))) for i in range(len(digits)).
    The result approximates the original element (not exact due to rounding
    in gadget vector entries).

    Args:
        digits: List of ring elements from gadget_decompose.
        q: Ring modulus.
        base: Gadget base B.

    Returns:
        Reconstructed ring element (same n, q as digit elements).
    """
    depth = len(digits)
    n = digits[0].degree
    gv = gadget_vector(q, base, depth)

    result = PolynomialRing.zero(n, q)
    for i in range(depth):
        result = result + digits[i] * gv[i]
    return result
