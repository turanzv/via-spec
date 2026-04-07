"""Communication size computation for VIA PIR.

Provides formula-based computation of query, answer, and public parameter
sizes in bits, with component breakdowns. VIA queries send direct RGSW
ciphertexts (no LWE compression), and VIA eliminates offline communication
(public_param_size_bits returns 0).

All computations use integer arithmetic via ``int.bit_length()`` to avoid
float precision issues with large moduli.

SEC: VIA Figure 4, communication cost analysis.

Functions:
    query_size_bits: Query size with component breakdown (c_ctrl, c_sel,
        c_rot, ring_switch_key).
    answer_size_bits: Asymmetric answer size (mask at q3, body at q4).
    public_param_size_bits: Always 0 -- VIA eliminates offline communication.
"""

from __future__ import annotations

import math

from pir.primitives.params import PIRParams


def _bits_per_ring_element(n: int, q: int) -> int:
    """Bits to represent one polynomial in R_{n,q}.

    Each coefficient requires ``q.bit_length()`` bits, and there are *n*
    coefficients per ring element.

    Args:
        n: Ring degree (number of coefficients).
        q: Ring modulus.

    Returns:
        Total bits: ``n * q.bit_length()``.
    """
    return n * q.bit_length()


def _bits_per_rlwe(n: int, q: int) -> int:
    """Bits for one RLWE ciphertext (mask + body).

    An RLWE ciphertext consists of two ring elements in R_{n,q}.

    Args:
        n: Ring degree.
        q: Ring modulus.

    Returns:
        Total bits: ``2 * n * q.bit_length()``.
    """
    return 2 * _bits_per_ring_element(n, q)


def _bits_per_rlev(n: int, q: int, depth: int) -> int:
    """Bits for one RLev ciphertext (depth RLWE samples).

    An RLev ciphertext consists of *depth* RLWE samples, each in R_{n,q}.

    Args:
        n: Ring degree.
        q: Ring modulus.
        depth: Number of RLWE samples in the RLev.

    Returns:
        Total bits: ``depth * 2 * n * q.bit_length()``.
    """
    return depth * _bits_per_rlwe(n, q)


def _bits_per_rgsw(n: int, q: int, depth: int) -> int:
    """Bits for one RGSW ciphertext (two RLev components).

    An RGSW ciphertext consists of two RLev ciphertexts (neg_s_m and m),
    each with *depth* RLWE samples.

    Args:
        n: Ring degree.
        q: Ring modulus.
        depth: Number of RLWE samples per RLev component.

    Returns:
        Total bits: ``2 * depth * 2 * n * q.bit_length()``.
    """
    return 2 * _bits_per_rlev(n, q, depth)


def query_size_bits(
    params: PIRParams, num_rows: int, num_cols: int,
) -> dict[str, int]:
    """Compute VIA query size in bits with component breakdown.

    VIA queries send direct RGSW ciphertexts (no LWE compression):
    - C_ctrl: LOG_ROW RGSW ciphertexts in R_{n1,q1} for DMux row selection
    - C_sel: LOG_COL RGSW ciphertexts in R_{n2,q2} for CMux column selection
    - c_rot: 1 RLWE ciphertext in R_{n1,q1} (DMux root seed)
    - ring_switch_key: d RLev ciphertexts in R_{n2,q2} for dimension reduction

    SEC: VIA Figure 4, Query output structure.

    Args:
        params: PIR scheme parameters.
        num_rows: Number of rows I in the database layout.
        num_cols: Number of columns J in the database layout.

    Returns:
        Dict with keys: total_bits, total_bytes, c_ctrl_bits, c_sel_bits,
        c_rot_bits, ring_switch_key_bits, num_ctrl_rgsw, num_sel_rgsw.
    """
    log_row = int(math.ceil(math.log2(num_rows))) if num_rows > 1 else 0
    log_col = int(math.ceil(math.log2(num_cols))) if num_cols > 1 else 0
    d = params.d  # n1 // n2

    c_ctrl_bits = log_row * _bits_per_rgsw(
        params.n1, params.q1, params.gadget_depth_1
    )
    c_sel_bits = log_col * _bits_per_rgsw(
        params.n2, params.q2, params.gadget_depth_2
    )
    c_rot_bits = _bits_per_rlwe(params.n1, params.q1)
    rsk_bits = d * _bits_per_rlev(
        params.n2, params.q2, params.gadget_depth_rsk
    )

    total = c_ctrl_bits + c_sel_bits + c_rot_bits + rsk_bits
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "c_ctrl_bits": c_ctrl_bits,
        "c_sel_bits": c_sel_bits,
        "c_rot_bits": c_rot_bits,
        "ring_switch_key_bits": rsk_bits,
        "num_ctrl_rgsw": log_row,
        "num_sel_rgsw": log_col,
    }


def answer_size_bits(params: PIRParams) -> dict[str, int]:
    """Compute VIA answer size in bits.

    The VIA answer uses asymmetric modulus switching: mask at q3,
    body at q4, both polynomials in R_{n2}. This differs from VIA-C
    which returns a symmetric RLWE in R_{n2,q3}.

    SEC: VIA Figure 4, Answer output (ModSwitchedCiphertext).

    Args:
        params: PIR scheme parameters.

    Returns:
        Dict with keys: total_bits, total_bytes, mask_bits, body_bits,
        ring_degree.
    """
    mask_bits = _bits_per_ring_element(params.n2, params.q3)
    body_bits = _bits_per_ring_element(params.n2, params.q4)
    total = mask_bits + body_bits
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "mask_bits": mask_bits,
        "body_bits": body_bits,
        "ring_degree": params.n2,
    }


def public_param_size_bits(params: PIRParams) -> dict[str, int]:
    """Compute VIA public parameter size in bits.

    VIA eliminates offline communication entirely. Unlike VIA-C which
    requires LWE-to-RLWE, RLWE-to-RGSW, and ring-switching keys to be
    exchanged during setup, VIA generates all key material fresh per-query
    and sends it as part of the query itself.

    SEC: VIA Figure 4, Setup output (params + layout only, no keys).

    Args:
        params: PIR scheme parameters (unused, included for API
            consistency with VIA-C sizes module).

    Returns:
        Dict with total_bits: 0, total_bytes: 0.
    """
    return {"total_bits": 0, "total_bytes": 0}
