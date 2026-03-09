"""Ring embedding and projection operations for VIA-C PIR.

Implements: VIA Section 3, page 7 -- ring maps between R_{n2,q} and R_{n1,q}.

Embedding (iota_j) maps a polynomial from a smaller ring into a specific
slot of a larger ring by spreading coefficients at stride d = n1/n2.
Projection (pi_j) extracts a sub-polynomial from a larger ring by
collecting coefficients at stride d starting from offset j.

The roundtrip property project(embed(elems)) == elems is essential for
PIR correctness: records are packed via embedding in SetupDB (Phase 8)
and unpacked via projection during answer extraction.

All functions are standalone (not methods on PolynomialRing) and take
raw parameters decoupled from PIRParams, per locked CONTEXT.md decisions.
"""

from __future__ import annotations

from pir.primitives.ring import PolynomialRing


def embed_at(
    elem: PolynomialRing, slot: int, d: int, target_n: int
) -> PolynomialRing:
    """Embed a ring element into a specific slot of the larger ring.

    Implements iota_j from VIA Section 3: maps f_i x^i -> f_i x^{d*i+j},
    placing the source element's coefficients at stride-d positions with
    offset j in a zero-initialized target polynomial.

    Args:
        elem: Source element in R_{n2,q} where n2 = target_n / d.
        slot: Slot index j, 0-based in {0, 1, ..., d-1}.
        d: Dimension ratio n1/n2 (number of slots).
        target_n: Target ring degree n1.

    Returns:
        Element in R_{target_n, q} with coefficients spread at stride d.
    """
    coeffs = elem.coefficients
    n2 = elem.degree
    q = elem.modulus
    result = [0] * target_n
    for i in range(n2):
        result[d * i + slot] = coeffs[i]
    return PolynomialRing.from_coefficients(result, target_n, q)


def project_at(
    elem: PolynomialRing, slot: int, target_n: int
) -> PolynomialRing:
    """Project a ring element to extract a specific slot sub-polynomial.

    Implements pi_j from VIA Section 3: maps f_i x^i -> f_{d*i+j} x^i,
    extracting every d-th coefficient starting at offset j.

    Args:
        elem: Source element in R_{n1,q}.
        slot: Slot index j, 0-based in {0, 1, ..., d-1}.
        target_n: Target ring degree n2 where d = n1/n2.

    Returns:
        Element in R_{target_n, q} with extracted coefficients.
    """
    coeffs = elem.coefficients
    n1 = elem.degree
    q = elem.modulus
    d = n1 // target_n
    result = [coeffs[d * i + slot] for i in range(target_n)]
    return PolynomialRing.from_coefficients(result, target_n, q)


def embed(
    elems: list[PolynomialRing], target_n: int
) -> PolynomialRing:
    """Pack multiple ring elements into one element of the larger ring.

    Implements iota from VIA Section 3: computes the sum of embed_at for
    each slot, packing d elements of R_{n2,q} into one element of R_{n1,q}
    where n1 = target_n and d = len(elems).

    Args:
        elems: List of d elements in R_{n2,q} where n2 = target_n / d.
        target_n: Target ring degree n1 = n2 * d.

    Returns:
        Single element in R_{target_n, q} containing all input elements.
    """
    d = len(elems)
    q = elems[0].modulus
    result = PolynomialRing.zero(target_n, q)
    for j in range(d):
        result = result + embed_at(elems[j], j, d, target_n)
    return result


def project(
    elem: PolynomialRing, target_n: int
) -> list[PolynomialRing]:
    """Extract all sub-polynomials from an element of the larger ring.

    Implements pi from VIA Section 3: returns the list of d projections
    (pi_0(f), pi_1(f), ..., pi_{d-1}(f)) where d = n1/target_n.

    Args:
        elem: Source element in R_{n1,q}.
        target_n: Target ring degree n2 where d = n1/n2.

    Returns:
        List of d elements in R_{target_n, q}, one per slot.
    """
    d = elem.degree // target_n
    return [project_at(elem, j, target_n) for j in range(d)]
