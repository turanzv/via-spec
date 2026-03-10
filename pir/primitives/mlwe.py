"""MLWE operations for LWE-to-RLWE conversion.

Implements: VIA Section 3, MLWE embedding and type conversion helpers.

Provides standalone functions for MLWE embedding, RLWE/MLWE type
conversion, and LWE encrypt/decrypt testing helpers. These building
blocks are used by the conv_d cascade (Plan 02) to convert LWE
ciphertexts into RLWE ciphertexts.

Functions:
    embed_mlwe: Embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding.
    rlwe_to_mlwe: Convert RLWECiphertext to rank-1 MLWECiphertext.
    mlwe_to_rlwe: Convert rank-1 MLWECiphertext to RLWECiphertext.
    encrypt_lwe: Encrypt a scalar as (n,1)-MLWE ciphertext.
    decrypt_lwe: Decrypt (n,1)-MLWE ciphertext to a scalar.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    LWEToRLWEKey,
    MLWECiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed_at
from pir.primitives.rlwe import decode, encode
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
) -> MLWECiphertext:
    """Encrypt a scalar message as an (n,1)-MLWE ciphertext.

    The secret key S in R_{n,q} has coefficients (s_0, ..., s_{n-1}).
    Creates n uniform degree-1 masks a_i, samples a ternary error e,
    and computes body = sum(a_i * s_i) + e + Delta * message as a
    degree-1 polynomial. The result is an MLWECiphertext with rank n
    and degree 1.

    Args:
        message: Scalar plaintext in [0, p).
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        q: Ciphertext modulus.
        p: Plaintext modulus.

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

    # Sample ternary error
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

    Implements a single Conv_2 step of the LWE-to-RLWE cascade.
    Partitions the input masks into 2 groups, embeds each group,
    performs MLWE key switching via Insert+KeySwitch+Extract,
    and combines the results with the embedded body.

    Args:
        ct: Input (2m, n)-MLWE ciphertext.
        step_keys: 2 RLev key-switching keys, one per group.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        (m, 2n)-MLWE ciphertext under the target key.
    """
    raise NotImplementedError("conv_d not yet implemented")


def gen_lwe_to_rlwe_key(
    sk_lwe: SecretKey,
    sk_rlwe: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    base: int,
    depth: int,
) -> LWEToRLWEKey:
    """Generate all step keys for the LWE-to-RLWE conversion cascade.

    Produces 2*log2(n) RLev key-switching keys. At each cascade step k,
    two keys (one per group in Conv_2) convert from the Inserted source
    key chunk to the RLWE target key, both operating in R_{n,q}.

    Args:
        sk_lwe: LWE secret key (RLWE SecretKey whose coefficients form
            the LWE key vector).
        sk_rlwe: Target RLWE secret key in R_{n,q}.
        sampler: Deterministic sampler for reproducible key generation.
        n: Target RLWE ring degree.
        q: Ring modulus.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        LWEToRLWEKey with 2*log2(n) step keys.
    """
    raise NotImplementedError("gen_lwe_to_rlwe_key not yet implemented")


def lwe_to_rlwe(
    ct: MLWECiphertext,
    key: LWEToRLWEKey,
    base: int,
    depth: int,
) -> MLWECiphertext:
    """Convert (n,1)-MLWE (LWE) to (1,n)-MLWE (RLWE) via iterative cascade.

    Applies log2(n) Conv_2 steps, each halving the rank and doubling
    the degree. Consumes 2 step keys per step from the LWEToRLWEKey.

    Args:
        ct: Input (n,1)-MLWE ciphertext (LWE).
        key: LWEToRLWEKey with 2*log2(n) step keys.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        (1,n)-MLWE ciphertext under the RLWE target key.
    """
    raise NotImplementedError("lwe_to_rlwe not yet implemented")
