"""MLWE operations for LWE-to-RLWE conversion.

Implements: VIA Section 4.1, MLWE embedding, Conv_d conversion, and
LWE-to-RLWE iterative cascade.

Provides standalone functions for MLWE embedding, RLWE/MLWE type
conversion, LWE encrypt/decrypt testing helpers, the single-step Conv_2
MLWE-to-MLWE conversion, the full LWE-to-RLWE cascade, and the
conversion key generation. These compose existing RLWE key switching
(Phase 3) with ring embedding/projection (Phase 2) to convert LWE
ciphertexts into RLWE ciphertexts through iterative rank-halving steps.

Functions:
    embed_mlwe: Embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding.
    rlwe_to_mlwe: Convert RLWECiphertext to rank-1 MLWECiphertext.
    mlwe_to_rlwe: Convert rank-1 MLWECiphertext to RLWECiphertext.
    encrypt_lwe: Encrypt a scalar as (n,1)-MLWE ciphertext.
    decrypt_lwe: Decrypt (n,1)-MLWE ciphertext to a scalar.
    conv_d: Single Conv_2 step: (2m,n)-MLWE to (m,2n)-MLWE.
    gen_lwe_to_rlwe_key: Generate 2*log2(n) step keys for the cascade.
    lwe_to_rlwe: Full cascade: (n,1)-MLWE to (1,n)-MLWE.
"""

from __future__ import annotations

import math

from pir.primitives.ciphertext import (
    LWEToRLWEKey,
    MLWECiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed, embed_at, project_at
from pir.primitives.rlwe import decrypt, encode, encrypt_rlev, key_switch
from pir.primitives.sampling import DeterministicSampler


def embed_mlwe(ct: MLWECiphertext, d: int) -> MLWECiphertext:
    """Embed (m,n)-MLWE ciphertext into (m,nd)-MLWE ciphertext.

    Applies the ring embedding iota_0 (embed_at with slot=0) to each
    mask and the body, mapping all components from R_{n,q} to R_{nd,q}.
    This preserves the encrypted message under the correspondingly
    embedded key.

    Args:
        ct: MLWE ciphertext with components in R_{n,q}.
        d: Dimension expansion factor.

    Returns:
        MLWE ciphertext with components in R_{n*d,q}, same rank.
    """
    n = ct.degree
    target_n = n * d
    embedded_masks = tuple(
        embed_at(mask, 0, d, target_n) for mask in ct.masks
    )
    embedded_body = embed_at(ct.body, 0, d, target_n)
    return MLWECiphertext(masks=embedded_masks, body=embedded_body)


def rlwe_to_mlwe(ct: RLWECiphertext) -> MLWECiphertext:
    """Convert an RLWECiphertext to a rank-1 MLWECiphertext.

    Wraps the single mask as a 1-tuple to create a rank-1 MLWE
    ciphertext with the same body.

    Args:
        ct: RLWE ciphertext (mask, body).

    Returns:
        Rank-1 MLWECiphertext with masks=(ct.mask,) and body=ct.body.
    """
    return MLWECiphertext(masks=(ct.mask,), body=ct.body)


def mlwe_to_rlwe(ct: MLWECiphertext) -> RLWECiphertext:
    """Convert a rank-1 MLWECiphertext to an RLWECiphertext.

    Extracts the single mask from the MLWE ciphertext. Raises
    ValueError if rank is not 1.

    Args:
        ct: Rank-1 MLWECiphertext.

    Returns:
        RLWECiphertext with mask=ct.masks[0] and body=ct.body.

    Raises:
        ValueError: If ct.rank != 1.
    """
    if ct.rank != 1:
        raise ValueError(
            f"mlwe_to_rlwe requires rank 1, got rank {ct.rank}"
        )
    return RLWECiphertext(mask=ct.masks[0], body=ct.body)


def encrypt_lwe(
    message: int,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    q: int,
    p: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> MLWECiphertext:
    """Encrypt a scalar message as an (n,1)-MLWE ciphertext.

    The secret key S in R_{n,q} has coefficients (s_0, ..., s_{n-1}).
    Creates n uniform degree-1 masks a_i, samples error e (ternary or
    Gaussian), and computes body = sum(a_i * s_i) + e + Delta * message
    as a degree-1 polynomial. The result is an MLWECiphertext with
    rank n and degree 1.

    Args:
        message: Scalar plaintext in [0, p).
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        q: Ciphertext modulus.
        p: Plaintext modulus.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        (n,1)-MLWE ciphertext encrypting the scalar message.
    """
    n = secret_key.poly.degree
    sk_coeffs = secret_key.poly.coefficients
    delta = -(-q // p)  # ceil(q/p), integer only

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

    # Compute body = sum(a_i * s_i) + e + Delta * message (mod q)
    body_val = 0
    for i in range(n):
        body_val = (body_val + masks[i].coefficients[0] * sk_coeffs[i]) % q
    body_val = (body_val + e_val + delta * message) % q

    body = PolynomialRing.from_coefficients([body_val], 1, q)
    return MLWECiphertext(masks=tuple(masks), body=body)


def decrypt_lwe(
    ct: MLWECiphertext,
    secret_key: SecretKey,
    q: int,
    p: int,
) -> int:
    """Decrypt an (n,1)-MLWE ciphertext to a scalar.

    Computes body - sum(masks[i] * s_i), decodes the degree-1 result,
    and returns coefficient 0 as the recovered scalar.

    Args:
        ct: (n,1)-MLWE ciphertext to decrypt.
        secret_key: Secret key S in R_{n,q}.
        q: Ciphertext modulus.
        p: Plaintext modulus.

    Returns:
        Decrypted scalar in [0, p).
    """
    sk_coeffs = secret_key.poly.coefficients
    n = ct.rank

    # Compute body - sum(masks[i] * s_i) as a scalar mod q
    noisy_val = ct.body.coefficients[0]
    for i in range(n):
        noisy_val = (noisy_val - ct.masks[i].coefficients[0] * sk_coeffs[i]) % q

    # Decode the scalar: same rounding as rlwe.decode but for one coefficient
    # Center to (-q/2, q/2]
    c_centered = noisy_val if noisy_val <= q // 2 else noisy_val - q
    # Round: (p * c_centered + q // 2) // q
    val = (p * c_centered + q // 2) // q
    return val % p


def conv_d(
    ct: MLWECiphertext,
    step_keys: tuple[RLevCiphertext, ...],
    base: int,
    depth: int,
) -> MLWECiphertext:
    """Convert (2m, n)-MLWE to (m, 2n)-MLWE via embedding + key switching.

    Implements a single Conv_2 step of the LWE-to-RLWE cascade
    (VIA Section 4.1) using the per-component key-switching approach.
    Each mask is independently embedded from R_{n,q} to R_{2n,q} and
    key-switched from its source key component to the corresponding
    target key component.

    Algorithm:
        1. Split 2m masks into 2 groups of m
        2. Embed body: B' = iota_0(B) in R_{2n,q}
        3. For each mask A_j in each group:
           a. Embed: A_j' = iota_0(A_j) in R_{2n,q}
           b. Key-switch (A_j', 0) from iota_0(source_key_j) to target
           c. Accumulate into output slot j mod m
        4. Result body = B' + sum of all key-switch bodies

    step_keys layout: For a (2m,n) input, step_keys has 2m keys total.
    Keys are ordered: [group0_mask0, group0_mask1, ..., group0_mask_{m-1},
                       group1_mask0, ..., group1_mask_{m-1}].

    Args:
        ct: Input (2m, n)-MLWE ciphertext.
        step_keys: 2m RLev key-switching keys, one per mask.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        (m, 2n)-MLWE ciphertext under the target key.
    """
    d = 2  # Always 2 for the iterative cascade
    m = ct.rank // d
    n = ct.degree
    nd = n * d  # Output component degree = 2n
    q = ct.modulus

    # Embed body: iota_0(B) into R_{nd,q}
    embedded_body = embed_at(ct.body, 0, d, nd)

    # Initialize result
    result_masks = [PolynomialRing.zero(nd, q) for _ in range(m)]
    result_body = embedded_body

    # Process each group, each mask
    key_idx = 0
    for i in range(d):
        for j in range(m):
            # Mask index in the original ciphertext
            mask = ct.masks[m * i + j]

            # Embed the mask: iota_0 into R_{nd,q}
            embedded_mask = embed_at(mask, 0, d, nd)

            # Create RLWE ciphertext (embedded_mask, 0) in R_{nd,q}
            rlwe_ct = RLWECiphertext(
                mask=embedded_mask,
                body=PolynomialRing.zero(nd, q),
            )

            # Key-switch from embedded source key to target key component
            switched = key_switch(rlwe_ct, step_keys[key_idx], base, depth)
            key_idx += 1

            # Accumulate into output slot j
            result_masks[j] = result_masks[j] + switched.mask
            result_body = result_body + switched.body

    return MLWECiphertext(masks=tuple(result_masks), body=result_body)


def gen_lwe_to_rlwe_key(
    sk_lwe: SecretKey,
    sk_rlwe: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    base: int,
    depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> LWEToRLWEKey:
    """Generate all step keys for the LWE-to-RLWE conversion cascade.

    Produces 2*(n-1) RLev key-switching keys using the per-component
    approach. At each cascade step k, each mask in each group gets its
    own key-switching key that converts from the embedded source key
    component to the target key component, both in R_{2^{k+1}, q}.

    At step k:
    - Current MLWE has rank = n/2^k, degree = 2^k
    - Conv_2 has 2 groups of m = n/2^{k+1} masks
    - For mask j in group i: source component is
      iota_0(project_at(S, m*i+j, 2^k)) in R_{2^{k+1},q}
    - Target key component: project_at(S, j, 2^{k+1}) in R_{2^{k+1},q}
    - ksk = RLev_{target_comp}(source_comp) in R_{2^{k+1},q}

    Total keys per step: 2m = n/2^k.
    Grand total: sum_{k=0}^{log_n-1} n/2^k = 2*(n-1).

    Args:
        sk_lwe: LWE secret key (RLWE SecretKey whose coefficients form
            the LWE key vector). Typically the same as sk_rlwe.
        sk_rlwe: Target RLWE secret key in R_{n,q}.
        sampler: Deterministic sampler for reproducible key generation.
        n: Target RLWE ring degree.
        q: Ring modulus.
        base: Gadget base B.
        depth: Gadget depth l.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        LWEToRLWEKey with 2*(n-1) step keys.
    """
    num_steps = int(math.log2(n))
    all_keys: list[RLevCiphertext] = []

    for step in range(num_steps):
        deg_k = 1 << step  # 2^k: current component degree
        deg_out = deg_k * 2  # 2^{k+1}: degree after embedding
        rank_k = n >> step  # n/2^k: current rank
        m = rank_k // 2  # Components per group

        for group in range(2):
            for j in range(m):
                # Source key component: project of S at current step's
                # decomposition, then embedded with iota_0
                source_comp = project_at(sk_rlwe.poly, m * group + j, deg_k)
                source_embedded = embed_at(source_comp, 0, 2, deg_out)

                # Target key component at the next step's decomposition
                target_comp = project_at(sk_rlwe.poly, j, deg_out)
                target_sk = SecretKey(poly=target_comp)

                # Encrypt source under target as RLev in R_{deg_out, q}
                rlev = encrypt_rlev(
                    source_embedded, target_sk, sampler,
                    deg_out, q, base, depth,
                    error_dist, error_sigma,
                )
                all_keys.append(rlev)

    return LWEToRLWEKey(step_keys=tuple(all_keys), target_degree=n)


def lwe_to_rlwe(
    ct: MLWECiphertext,
    key: LWEToRLWEKey,
    base: int,
    depth: int,
) -> MLWECiphertext:
    """Convert (n,1)-MLWE (LWE) to (1,n)-MLWE (RLWE) via iterative cascade.

    Applies log2(n) Conv_2 steps, each halving the rank and doubling
    the degree. Consumes the appropriate number of step keys per step
    from the LWEToRLWEKey (n/2^k keys at step k).

    Cascade progression for n=8:
        (8,1)-MLWE -> (4,2)-MLWE -> (2,4)-MLWE -> (1,8)-MLWE

    Args:
        ct: Input (n,1)-MLWE ciphertext (LWE).
        key: LWEToRLWEKey with 2*(n-1) step keys.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        (1,n)-MLWE ciphertext under the RLWE target key.
    """
    n = key.target_degree
    num_steps = int(math.log2(n))
    current = ct
    key_offset = 0

    for step in range(num_steps):
        # Number of keys consumed by this Conv_2 step = current rank
        num_keys = current.rank
        step_keys = key.step_keys[key_offset : key_offset + num_keys]
        key_offset += num_keys
        current = conv_d(current, step_keys, base, depth)

    return current
