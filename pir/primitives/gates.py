"""Homomorphic gate primitives for VIA-C PIR.

Implements: VIA Section 3 (CMux, DMux, Algorithms 1-2) and
Section 4.2 (CRot, RLWE-to-RGSW conversion).

Provides encrypted selection and routing gates consumed by the
VIA Answer pipeline (Phase 8) and QueryDecomp (Phase 7). All gates
are thin wrappers around external_product and gadget_product from
the RLWE module.

Functions:
    cmux: Homomorphic 1-out-of-2 multiplexer.
    dmux: Homomorphic 1-to-2 demultiplexer.
    cmux_tree: Recursive 1-out-of-2^m selection (Algorithm 1).
    dmux_tree: Recursive 1-to-2^m distribution (Algorithm 2).
    crot: Controlled rotation using RGSW-encrypted rotation bits.
    rotate: Deterministic ciphertext rotation by X^k.
    rlwe_to_rgsw: Convert RLWE ciphertext to RGSW using conversion key.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import external_product, gadget_product


def _rotate_poly(poly: PolynomialRing, k: int) -> PolynomialRing:
    """Multiply polynomial by X^k with negacyclic wrapping.

    Coefficient at position i moves to position (i+k) mod n.
    When i+k >= n, the coefficient is negated (X^n = -1).

    Args:
        poly: Polynomial in R_{n,q}.
        k: Rotation amount (non-negative integer).

    Returns:
        Polynomial poly * X^k in R_{n,q}.

    SEC: Negacyclic ring R_{n,q} = Z_q[X]/(X^n+1).
    """
    n = poly.degree
    q = poly.modulus
    k = k % n  # Normalize to [0, n)
    if k == 0:
        return poly  # No rotation needed
    coeffs = poly.coefficients
    new_coeffs = [0] * n
    for i in range(n):
        target = (i + k) % n
        if i + k >= n:
            new_coeffs[target] = (-coeffs[i]) % q
        else:
            new_coeffs[target] = coeffs[i]
    return PolynomialRing.from_coefficients(new_coeffs, n, q)


def rotate(ct: RLWECiphertext, k: int) -> RLWECiphertext:
    """Rotate RLWE ciphertext by k positions (multiply by X^k).

    Both mask and body are multiplied by X^k with negacyclic wrapping.
    The decryption of the result is M * X^k (the plaintext rotated by k).

    Args:
        ct: RLWE ciphertext to rotate.
        k: Rotation amount (non-negative integer).

    Returns:
        RLWE ciphertext encrypting original_message * X^k.

    SEC: VIA Section 3.1, ciphertext of rotation.
    """
    return RLWECiphertext(
        mask=_rotate_poly(ct.mask, k),
        body=_rotate_poly(ct.body, k),
    )


def cmux(
    select_bit: RGSWCiphertext,
    ct0: RLWECiphertext,
    ct1: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Homomorphic multiplexer: select ct0 (if b=0) or ct1 (if b=1).

    Given RGSW-encrypted select bit b and two RLWE ciphertexts,
    output RLWE(M_b). Computed as c0 + RGSW(b) (x) (c1 - c0).

    Args:
        select_bit: RGSW encryption of the selection bit (0 or 1).
        ct0: RLWE ciphertext selected when bit = 0.
        ct1: RLWE ciphertext selected when bit = 1.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext encrypting ct0's message (b=0) or ct1's (b=1).

    SEC: VIA Section 3, CMux definition.
    """
    diff = RLWECiphertext(
        mask=ct1.mask - ct0.mask,
        body=ct1.body - ct0.body,
    )
    product = external_product(select_bit, diff, base, depth)
    return RLWECiphertext(
        mask=ct0.mask + product.mask,
        body=ct0.body + product.body,
    )


def dmux(
    control_bit: RGSWCiphertext,
    ct: RLWECiphertext,
    base: int,
    depth: int,
) -> tuple[RLWECiphertext, RLWECiphertext]:
    """Homomorphic demultiplexer: route ct to position b.

    Given RGSW-encrypted control bit b and one RLWE ciphertext,
    output (RLWE(M*(1-b)), RLWE(M*b)). Position 0 gets M when b=0,
    position 1 gets M when b=1.

    Args:
        control_bit: RGSW encryption of the control bit (0 or 1).
        ct: RLWE ciphertext to route.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        Tuple (result0, result1) where result0 = ct - ext_prod(C, ct)
        and result1 = ext_prod(C, ct).

    SEC: VIA Section 3, DMux definition.
    """
    product = external_product(control_bit, ct, base, depth)
    result0 = RLWECiphertext(
        mask=ct.mask - product.mask,
        body=ct.body - product.body,
    )
    result1 = product
    return (result0, result1)


def cmux_tree(
    select_bits: list[RGSWCiphertext],
    inputs: list[RLWECiphertext],
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Homomorphic 1-out-of-2^m selection via binary CMux tree.

    Iterative bottom-up: at level i, pair adjacent elements with
    cmux using select_bits[i], halving the list each level. After
    m levels, return the single remaining element.

    Args:
        select_bits: List of m RGSW-encrypted selection bits.
        inputs: List of 2^m RLWE ciphertexts to select from.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext encrypting the selected element.

    Raises:
        ValueError: If len(inputs) != 2^len(select_bits).

    SEC: VIA Algorithm 1.
    """
    m = len(select_bits)
    if len(inputs) != (1 << m):
        raise ValueError(
            f"inputs must have 2^m = {1 << m} elements, "
            f"got {len(inputs)}"
        )
    res = list(inputs)  # Copy to avoid modifying caller's list
    for i in range(m):
        new_res: list[RLWECiphertext] = []
        for j in range(0, len(res), 2):
            new_res.append(cmux(select_bits[i], res[j], res[j + 1], base, depth))
        res = new_res
    return res[0]


def dmux_tree(
    control_bits: list[RGSWCiphertext],
    input_ct: RLWECiphertext,
    base: int,
    depth: int,
) -> list[RLWECiphertext]:
    """Homomorphic 1-to-2^m distribution via binary DMux tree.

    Iterative top-down: start with [input_ct], at level i split
    each element with dmux using control_bits[i], doubling the list.
    After m levels, return the 2^m element list.

    Args:
        control_bits: List of m RGSW-encrypted control bits.
        input_ct: RLWE ciphertext to distribute.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        List of 2^m RLWE ciphertexts.

    SEC: VIA Algorithm 2.
    """
    res: list[RLWECiphertext] = [input_ct]
    for i in range(len(control_bits)):
        new_res: list[RLWECiphertext] = []
        for j in range(len(res)):
            r0, r1 = dmux(control_bits[i], res[j], base, depth)
            new_res.append(r0)
            new_res.append(r1)
        res = new_res
    return res


def crot(
    rotation_bits: list[RGSWCiphertext],
    ct: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Controlled rotation using RGSW-encrypted rotation bits.

    Loop over rotation_bits with enumerate(i, bit). At each step:
    rotated = rotate(result, 2^i), result = cmux(bit, result, rotated).
    The final result encrypts M * X^(sum of gamma_i * 2^i).

    Args:
        rotation_bits: List of m RGSW-encrypted rotation bits.
        ct: RLWE ciphertext to rotate.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext encrypting the conditionally rotated message.

    SEC: VIA Section 4.2, CRot definition.
    """
    result = ct
    for i, bit in enumerate(rotation_bits):
        rotated = rotate(result, 1 << i)
        result = cmux(bit, result, rotated, base, depth)
    return result


def rlwe_to_rgsw(
    ct_levels: list[RLWECiphertext],
    conversion_key: RLevCiphertext,
    m_rlev: RLevCiphertext,
    ck_base: int,
    ck_depth: int,
) -> RGSWCiphertext:
    """Convert per-gadget-level RLWE ciphertexts to RGSW using conversion key.

    In the VIA-C pipeline, the LWE-to-RLWE conversion produces
    per-gadget-level RLWE ciphertexts: ct_levels[i] = RLWE(M*g[i]).
    These are used to construct the neg_s_m RLev component via
    the conversion key RLev_S(S^2). The m component is provided
    separately.

    The conversion key typically uses a finer gadget decomposition
    (smaller base, larger depth) than the output RGSW to keep the
    conversion noise small enough for downstream gate operations.

    For each level i, the neg_s_m sample is computed as:
        (B_i, 0) + gadget_product(A_i, RLev_S(S^2))
    which produces RLWE_S(-S*M*g[i]).

    Args:
        ct_levels: Per-gadget-level RLWE ciphertexts. ct_levels[i]
            encrypts M*g[i] where g is the output gadget vector.
            Length determines the output RGSW depth.
        conversion_key: RLev_S(S^2) -- the conversion key, potentially
            at a finer decomposition than the output RGSW.
        m_rlev: RLev_S(M) -- the m component of the output RGSW.
        ck_base: Gadget base for the conversion key decomposition.
        ck_depth: Gadget depth for the conversion key decomposition.

    Returns:
        RGSW ciphertext with neg_s_m and m RLev components.

    SEC: VIA Section 4.2, RLWE-to-RGSW conversion.
    """
    # neg_s_m component: build RLev_S(-S*M) with per-gadget-level samples.
    # For each level i: (B_i, 0) + gadget_product(A_i, RLev_S(S^2))
    # produces RLWE_S(-S*M*g[i]) because:
    #   decrypt: product.body - (B_i + product.mask)*S
    #   = E' + A_i*S^2 - B_i*S - product.mask*S
    #   = E' + A_i*S^2 - (A_i*S + E_i + M*g[i])*S
    #   = E' - E_i*S - S*M*g[i]
    neg_s_m_samples: list[RLWECiphertext] = []
    for ct_i in ct_levels:
        product = gadget_product(ct_i.mask, conversion_key, ck_base, ck_depth)
        neg_s_m_sample = RLWECiphertext(
            mask=ct_i.body + product.mask,
            body=product.body,
        )
        neg_s_m_samples.append(neg_s_m_sample)
    neg_s_m_rlev = RLevCiphertext(samples=tuple(neg_s_m_samples))
    return RGSWCiphertext(neg_s_m=neg_s_m_rlev, m=m_rlev)
