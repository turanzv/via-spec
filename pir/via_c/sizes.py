"""Communication size computation for VIA-C PIR.

Provides formula-based computation of query, answer, and public parameter
sizes in bits, with component breakdowns. All computations use integer
arithmetic via ``int.bit_length()`` to avoid float precision issues with
large moduli.

SEC: DIAG-02, communication size reporting.

Functions:
    query_size_bits: Compressed query size with LWE ciphertext breakdown.
    answer_size_bits: Compressed answer size (single RLWE in R_{n2,q3}).
    public_param_size_bits: Public parameter size with key component breakdown.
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


def query_size_bits(
    params: PIRParams, num_rows: int, num_cols: int,
) -> dict[str, int]:
    """Compute compressed query size in bits with component breakdown.

    The compressed query consists of LWE ciphertexts encoding bit
    decompositions of the row index (DMux), column index (CMux), and
    sub-record position (CRot). Each bit is gadget-expanded into
    ``gadget_depth_1`` LWE samples.

    SEC: VIA-C Figure 8, QueryComp output structure.

    Args:
        params: PIR scheme parameters.
        num_rows: Number of rows I in the database layout.
        num_cols: Number of columns J in the database layout.

    Returns:
        Dict with keys: total_bits, total_bytes, num_lwe_ciphertexts,
        bits_per_lwe, num_dmux_bits, num_cmux_bits, num_crot_bits.
    """
    d = params.d

    # Bit counts for index decomposition.
    # Use math.ceil(math.log2(x)) for these small values (< 2^20).
    num_dmux = int(math.ceil(math.log2(num_rows))) if num_rows > 1 else 0
    num_cmux = int(math.ceil(math.log2(num_cols))) if num_cols > 1 else 0
    num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0

    total_bit_count = num_dmux + num_cmux + num_crot
    depth = params.gadget_depth_1
    num_lwe = total_bit_count * depth

    # Each LWE ciphertext: (n1 + 1) scalars mod q1
    # (n1 mask scalars + 1 body scalar)
    bits_per_lwe = (params.n1 + 1) * params.q1.bit_length()

    total = num_lwe * bits_per_lwe

    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "num_lwe_ciphertexts": num_lwe,
        "bits_per_lwe": bits_per_lwe,
        "num_dmux_bits": num_dmux,
        "num_cmux_bits": num_cmux,
        "num_crot_bits": num_crot,
    }


def answer_size_bits(params: PIRParams) -> dict[str, int]:
    """Compute compressed answer size in bits.

    The compressed answer is a single RLWE ciphertext in R_{n2,q3},
    consisting of two ring elements (mask and body).

    SEC: VIA-C Figure 8, RespComp output.

    Args:
        params: PIR scheme parameters.

    Returns:
        Dict with keys: total_bits, total_bytes, num_ring_elements,
        ring_degree, ring_modulus_bits.
    """
    total = _bits_per_rlwe(params.n2, params.q3)
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "num_ring_elements": 2,
        "ring_degree": params.n2,
        "ring_modulus_bits": params.q3.bit_length(),
    }


def public_param_size_bits(
    params: PIRParams, ck_base: int, ck_depth: int,
) -> dict[str, int]:
    """Compute public parameter size in bits with component breakdown.

    Public parameters consist of three key components:

    1. **LWE-to-RLWE key:** ``2*(n1-1)`` RLev ciphertexts in R_{n1,q1},
       each with ``gadget_depth_1`` RLWE samples.
    2. **RLWE-to-RGSW key:** ``ck_depth`` RLWE samples in R_{n1,q1}
       (the conversion key for reconstructing RGSW from RLWE hints).
    3. **Ring-switching key:** ``d = n1/n2`` RLev ciphertexts in R_{n2,q3},
       each with ``gadget_depth_rsk`` RLWE samples.

    SEC: VIA-C Figure 8, Setup output pp = (pp_qck, pp_rck).

    Args:
        params: PIR scheme parameters.
        ck_base: Conversion key gadget base (unused in size formula,
            included for API consistency).
        ck_depth: Conversion key gadget depth (number of RLWE samples
            in the RLWE-to-RGSW key).

    Returns:
        Dict with keys: total_bits, total_bytes, lwe_to_rlwe_key_bits,
        rlwe_to_rgsw_key_bits, ring_switch_key_bits.
    """
    d = params.d

    # LWE-to-RLWE key: 2*(n1-1) RLev ciphertexts at (n1, q1, depth_1)
    lwe_rlwe = 2 * (params.n1 - 1) * _bits_per_rlev(
        params.n1, params.q1, params.gadget_depth_1
    )

    # RLWE-to-RGSW key: ck_depth RLWE samples at (n1, q1)
    rlwe_rgsw = ck_depth * _bits_per_rlwe(params.n1, params.q1)

    # Ring-switching key: d RLev ciphertexts at (n2, q3, depth_rsk)
    rsk = d * _bits_per_rlev(
        params.n2, params.q3, params.gadget_depth_rsk
    )

    total = lwe_rlwe + rlwe_rgsw + rsk

    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "lwe_to_rlwe_key_bits": lwe_rlwe,
        "rlwe_to_rgsw_key_bits": rlwe_rgsw,
        "ring_switch_key_bits": rsk,
    }
