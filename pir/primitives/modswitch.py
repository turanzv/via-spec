"""Modulus switching for RLWE ciphertexts.

Implements: VIA Section 2.2, modulus switching.

Rescales an RLWE ciphertext from modulus q_src to q_dst using
nearest-integer rounding. Supports both symmetric switching (both
components scale to q_dst, returning RLWECiphertext) and asymmetric
switching (mask scales to q_dst, body scales to q_dst_body, returning
ModSwitchedCiphertext).

All arithmetic is integer-only -- no floating point. Python's
arbitrary-precision integers handle moduli of any size without
overflow, correcting the precision bugs in the VIA C++ reference
implementation with 75-bit moduli.

Functions:
    mod_switch: Rescale ciphertext from q_src to q_dst (or q_dst_body).
    _round_scale: Helper for nearest-integer coefficient rounding.
"""

from __future__ import annotations

from typing import overload

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RLWECiphertext,
)
from pir.primitives.ring import PolynomialRing


def _round_scale(c: int, q_src: int, q_dst: int) -> int:
    """Scale coefficient c from q_src to q_dst with nearest-integer rounding.

    Computes round(c * q_dst / q_src) using integer-only arithmetic:
    (c * q_dst + q_src // 2) // q_src.

    No floating point is used. Python's arbitrary-precision integers
    ensure correctness for moduli of any size (including 75-bit+).

    Args:
        c: Coefficient value (in [0, q_src)).
        q_src: Source modulus.
        q_dst: Target modulus.

    Returns:
        Rounded scaled coefficient as an integer.
    """
    return (c * q_dst + q_src // 2) // q_src


@overload
def mod_switch(ct: RLWECiphertext, q_dst: int) -> RLWECiphertext: ...


@overload
def mod_switch(
    ct: RLWECiphertext, q_dst: int, q_dst_body: int
) -> ModSwitchedCiphertext: ...


def mod_switch(
    ct: RLWECiphertext,
    q_dst: int,
    q_dst_body: int | None = None,
) -> RLWECiphertext | ModSwitchedCiphertext:
    """Rescale ciphertext from q_src to q_dst (symmetric or asymmetric).

    Symmetric (q_dst_body is None):
        Scales both mask and body coefficients to q_dst.
        Returns RLWECiphertext. The result decrypts correctly under the
        same secret key reduced to q_dst.

    Asymmetric (q_dst_body is provided):
        Scales mask coefficients to q_dst and body coefficients to
        q_dst_body. Returns ModSwitchedCiphertext with different moduli
        on mask and body. Used by VIA-C response compression.

    Each coefficient is rounded using nearest-integer rounding:
    (c * q_dst + q_src // 2) // q_src. Output coefficients are
    auto-reduced mod the target modulus via PolynomialRing.from_coefficients.

    Args:
        ct: RLWE ciphertext at modulus q_src.
        q_dst: Target modulus for the mask (and body in symmetric mode).
        q_dst_body: Target modulus for the body in asymmetric mode.
            If None, symmetric switching is used.

    Returns:
        RLWECiphertext if symmetric, ModSwitchedCiphertext if asymmetric.
    """
    q_src = ct.modulus
    n = ct.degree

    # Scale mask coefficients to q_dst
    mask_coeffs = [_round_scale(c, q_src, q_dst) for c in ct.mask.coefficients]
    mask = PolynomialRing.from_coefficients(mask_coeffs, n, q_dst)

    if q_dst_body is None:
        # Symmetric: body also scales to q_dst
        body_coeffs = [
            _round_scale(c, q_src, q_dst) for c in ct.body.coefficients
        ]
        body = PolynomialRing.from_coefficients(body_coeffs, n, q_dst)
        return RLWECiphertext(mask=mask, body=body)
    else:
        # Asymmetric: body scales to q_dst_body
        body_coeffs = [
            _round_scale(c, q_src, q_dst_body) for c in ct.body.coefficients
        ]
        body = PolynomialRing.from_coefficients(body_coeffs, n, q_dst_body)
        return ModSwitchedCiphertext(mask=mask, body=body)
