"""Query compression for VIA-C PIR.

Implements: VIA Section 4.2, Figure 6 -- query compression and decompression.

Query compression reduces client queries from O(N) ring elements to
O(log N) LWE ciphertexts by encrypting each control/select/rotation bit
at gadget-scaled levels. The server decompresses these via the LWE-to-RLWE
and RLWE-to-RGSW cascades (Phases 5-6) to recover RGSW ciphertexts for
the Answer pipeline.

Functions:
    decompose_index: Split flat index into (alpha, beta, gamma) components.
    query_comp_setup: Generate QueryCompressionKey from a secret key.
    query_comp: Compress an index into depth * total_bits LWE ciphertexts.
    query_decomp: Decompress LWE query back to RGSW ciphertexts.
"""

from __future__ import annotations

import math

from pir.primitives.ciphertext import (
    DecompressedQuery,
    MLWECiphertext,
    QueryCompressionKey,
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.gadget import gadget_vector
from pir.primitives.gates import rlwe_to_rgsw
from pir.primitives.mlwe import (
    gen_lwe_to_rlwe_key,
    lwe_to_rlwe,
    mlwe_to_rlwe,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import encrypt_rlev
from pir.primitives.sampling import DeterministicSampler


def decompose_index(
    index: int, I: int, J: int, n1: int
) -> tuple[int, int, int]:
    """Decompose flat database index into (alpha, beta, gamma).

    The flat index maps to row (alpha), column (beta), and rotation
    (gamma) components for the VIA-C PIR scheme:
        index = gamma * I * J + alpha * J + beta

    Args:
        index: Flat database index.
        I: Number of rows (DMux dimension).
        J: Number of columns (CMux dimension).
        n1: Source ring degree (used for gamma range).

    Returns:
        Tuple (alpha, beta, gamma) where alpha in [0, I),
        beta in [0, J), gamma in [0, N/(I*J)).

    SEC: VIA Section 4.2, index decomposition.
    """
    group = I * J
    gamma = index // group
    alpha = (index % group) // J
    beta = index % J
    return (alpha, beta, gamma)


def _encrypt_lwe_raw(
    message: int,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    q: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> MLWECiphertext:
    """Encrypt a raw integer as (n,1)-MLWE WITHOUT Delta scaling.

    Identical to encrypt_lwe from mlwe.py except omits delta*message,
    using message directly. This is needed because query compression
    encrypts gadget-scaled bit values (b * g[i]) directly, not
    Delta-encoded plaintexts.

    body = sum(a_i * s_i) + e + message (mod q)

    Args:
        message: Raw integer value to encrypt (already gadget-scaled).
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        q: Ciphertext modulus.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        (n,1)-MLWE ciphertext encrypting the raw message.
    """
    n = secret_key.poly.degree
    sk_coeffs = secret_key.poly.coefficients

    # Create n uniform degree-1 masks
    masks: list[PolynomialRing] = []
    for _ in range(n):
        a_val = sampler.randbelow(q)
        masks.append(PolynomialRing.from_coefficients([a_val], 1, q))

    # Sample error
    if error_dist == "gaussian":
        assert error_sigma is not None, "error_sigma required for gaussian error"
        e_val = sampler.discrete_gaussian_poly(1, error_sigma)[0]
    else:
        e_val = sampler.ternary_poly(1)[0]

    # Compute body = sum(a_i * s_i) + e + message (mod q)
    body_val = 0
    for i in range(n):
        body_val = (body_val + masks[i].coefficients[0] * sk_coeffs[i]) % q
    body_val = (body_val + e_val + message) % q

    body = PolynomialRing.from_coefficients([body_val], 1, q)
    return MLWECiphertext(masks=tuple(masks), body=body)


def query_comp_setup(
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    base: int,
    depth: int,
    ck_base: int,
    ck_depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> QueryCompressionKey:
    """Generate query compression key material.

    Produces the LWE-to-RLWE conversion key (for the cascade) and the
    RLWE-to-RGSW conversion key (RLev_S(S^2) for the final conversion).

    Args:
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for reproducible key generation.
        n: Ring degree.
        q: Ring modulus.
        base: Gadget base B for LWE-to-RLWE cascade.
        depth: Gadget depth l for LWE-to-RLWE cascade.
        ck_base: Gadget base for the RLWE-to-RGSW conversion key.
        ck_depth: Gadget depth for the RLWE-to-RGSW conversion key.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        QueryCompressionKey with LWE-to-RLWE and RLWE-to-RGSW keys.

    SEC: VIA Section 4.2, QueryCompSetup.
    """
    # LWE-to-RLWE cascade keys
    lwe_rlwe_key = gen_lwe_to_rlwe_key(
        secret_key, secret_key, sampler, n, q, base, depth,
        error_dist, error_sigma,
    )

    # RLWE-to-RGSW conversion key: RLev_S(S^2)
    s_squared = secret_key.poly * secret_key.poly
    rlwe_rgsw_key = encrypt_rlev(
        s_squared, secret_key, sampler, n, q, ck_base, ck_depth,
        error_dist, error_sigma,
    )

    return QueryCompressionKey(
        lwe_to_rlwe_key=lwe_rlwe_key,
        rlwe_to_rgsw_key=rlwe_rgsw_key,
    )


def query_comp(
    index: int,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    I: int,
    J: int,
    n1: int,
    n2: int,
    q: int,
    base: int,
    depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> list[MLWECiphertext]:
    """Compress a database index into LWE ciphertexts.

    Decomposes the index into (alpha, beta, gamma), converts each to
    bits, and encrypts each bit at every gadget level as a raw LWE
    ciphertext (without Delta scaling). The result is a list of
    depth * total_bits LWE ciphertexts.

    Bit orderings:
    - DMux (alpha): MSB-first -- bits[0] is MSB, controlling first split.
    - CMux (beta): LSB-first -- bits[0] pairs adjacent leaves.
    - CRot (gamma): LSB-first -- bits[i] controls 2^i rotation.

    Args:
        index: Flat database index to query.
        secret_key: Client secret key S in R_{n,q}.
        sampler: Deterministic sampler for encryption.
        I: Number of rows (DMux dimension).
        J: Number of columns (CMux dimension).
        n1: Source ring degree.
        n2: Target ring degree (for rotation bit count).
        q: Ciphertext modulus.
        base: Gadget base B.
        depth: Gadget depth l.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        List of depth * total_bits (n,1)-MLWE ciphertexts.

    SEC: VIA Section 4.2, QueryComp.
    """
    alpha, beta, gamma = decompose_index(index, I, J, n1)

    # Compute bit counts
    num_dmux = int(math.ceil(math.log2(I))) if I > 1 else 0
    num_cmux = int(math.ceil(math.log2(J))) if J > 1 else 0
    d = n1 // n2
    num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0

    # Extract bits
    # DMux: MSB-first
    dmux_bits = [
        (alpha >> (num_dmux - 1 - i)) & 1 for i in range(num_dmux)
    ]
    # CMux: LSB-first
    cmux_bits = [(beta >> i) & 1 for i in range(num_cmux)]
    # CRot: LSB-first
    crot_bits = [(gamma >> i) & 1 for i in range(num_crot)]

    all_bits = dmux_bits + cmux_bits + crot_bits

    # Gadget vector for scaling
    gv = gadget_vector(q, base, depth)

    # Encrypt each bit at each gadget level
    result: list[MLWECiphertext] = []
    for b in all_bits:
        for i in range(depth):
            scaled_msg = (b * gv[i]) % q
            ct = _encrypt_lwe_raw(
                scaled_msg, secret_key, sampler, q,
                error_dist, error_sigma,
            )
            result.append(ct)

    return result


def query_decomp(
    lwe_query: list[MLWECiphertext],
    comp_key: QueryCompressionKey,
    I: int,
    J: int,
    n1: int,
    n2: int,
    q: int,
    base: int,
    depth: int,
    base_conv: int,
    depth_conv: int,
    ck_base: int,
    ck_depth: int,
) -> DecompressedQuery:
    """Decompress LWE query into RGSW ciphertexts.

    Converts each group of depth LWE ciphertexts through the
    LWE-to-RLWE cascade, then the RLWE-to-RGSW conversion, to
    produce RGSW ciphertexts grouped by purpose.

    Args:
        lwe_query: Compressed query (depth * total_bits LWE ciphertexts).
        comp_key: Query compression key material.
        I: Number of rows (DMux dimension).
        J: Number of columns (CMux dimension).
        n1: Source ring degree.
        n2: Target ring degree.
        q: Ciphertext modulus.
        base: Gadget base B for the output RGSW.
        depth: Gadget depth l for the output RGSW.
        base_conv: Gadget base for LWE-to-RLWE cascade.
        depth_conv: Gadget depth for LWE-to-RLWE cascade.
        ck_base: Gadget base for RLWE-to-RGSW conversion key.
        ck_depth: Gadget depth for RLWE-to-RGSW conversion key.

    Returns:
        DecompressedQuery with RGSW ciphertexts grouped by purpose.

    SEC: VIA Section 4.2, QueryDecomp.
    """
    # Compute bit counts
    num_dmux = int(math.ceil(math.log2(I))) if I > 1 else 0
    num_cmux = int(math.ceil(math.log2(J))) if J > 1 else 0
    d = n1 // n2
    num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0
    total_bits = num_dmux + num_cmux + num_crot

    assert len(lwe_query) == total_bits * depth, (
        f"Expected {total_bits * depth} LWE ciphertexts, "
        f"got {len(lwe_query)}"
    )

    rgsw_bits: list[RGSWCiphertext] = []

    for bit_idx in range(total_bits):
        # Extract depth LWE ciphertexts for this bit
        lwe_levels = lwe_query[bit_idx * depth : (bit_idx + 1) * depth]

        # Convert each LWE to RLWE via the cascade
        rlwe_levels: list[RLWECiphertext] = []
        for lwe_ct in lwe_levels:
            mlwe_out = lwe_to_rlwe(
                lwe_ct, comp_key.lwe_to_rlwe_key, base_conv, depth_conv
            )
            rlwe_ct = mlwe_to_rlwe(mlwe_out)
            rlwe_levels.append(rlwe_ct)

        # Build the m_rlev component from the RLWE levels
        m_rlev = RLevCiphertext(samples=tuple(rlwe_levels))

        # Convert to RGSW via rlwe_to_rgsw
        rgsw = rlwe_to_rgsw(
            rlwe_levels,
            comp_key.rlwe_to_rgsw_key,
            m_rlev,
            ck_base,
            ck_depth,
        )
        rgsw_bits.append(rgsw)

    # Split into groups by purpose
    dmux = rgsw_bits[:num_dmux]
    cmux_list = rgsw_bits[num_dmux : num_dmux + num_cmux]
    crot = rgsw_bits[num_dmux + num_cmux :]

    return DecompressedQuery(
        dmux_bits=tuple(dmux),
        cmux_bits=tuple(cmux_list),
        crot_bits=tuple(crot),
    )
