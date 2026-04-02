"""RLWE encryption and decryption operations.

Implements: VIA Section 2.2, RLWE secret-key encryption scheme.

Provides standalone functions for key generation, encoding/decoding
with Delta scaling, RLWE encryption/decryption, RLev/RGSW encryption,
gadget product, external product, key switching, and noise measurement.
All operations use integer-only arithmetic (no floating point) except
where noted (measure_noise returns float, discrete Gaussian uses float).

Functions:
    keygen: Generate a secret key from a specified distribution.
    encode: Scale plaintext by Delta = ceil(q/p) into R_{n,q}.
    decode: Recover plaintext in R_{n,p} from noisy encoded message.
    encrypt: Encrypt an encoded message to an RLWE ciphertext.
    decrypt: Decrypt an RLWE ciphertext to plaintext.
    decrypt_asymmetric: Decrypt ModSwitchedCiphertext with asymmetric moduli.
    encrypt_rlev: Encrypt message as RLev (tuple of RLWE at gadget-scaled messages).
    encrypt_rgsw: Encrypt message as RGSW (pair of RLev: -S*M and M).
    gadget_product: Compute plaintext x RLev -> RLWE via gadget decomposition.
    external_product: Compute RGSW x RLWE -> RLWE (homomorphic multiplication).
    key_switch: Convert RLWE ciphertext from key S to key S'.
    measure_noise: Measure log2 of max coefficient noise for debugging.
"""

from __future__ import annotations

import math

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.gadget import gadget_decompose, gadget_vector
from pir.primitives.modswitch import _round_scale
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler


def keygen(
    sampler: DeterministicSampler,
    n: int,
    q: int,
    distribution: str,
    **kwargs: float | int,
) -> SecretKey:
    """Generate a secret key from the specified distribution.

    Dispatches on the distribution string to sample the key polynomial,
    then wraps in a SecretKey for type safety.

    Args:
        sampler: Deterministic sampler for reproducible key generation.
        n: Ring degree (must be a power of 2).
        q: Ring modulus.
        distribution: One of "ternary", "gaussian", "bounded_uniform".
        **kwargs: Distribution-specific parameters:
            - sigma (float): Standard deviation for "gaussian".
            - bound (int): Bound for "bounded_uniform".

    Returns:
        A SecretKey wrapping the generated polynomial in R_{n,q}.

    Raises:
        ValueError: If distribution is not recognized.
    """
    if distribution == "ternary":
        coeffs = sampler.ternary_poly(n)
    elif distribution == "gaussian":
        sigma = float(kwargs["sigma"])
        coeffs = sampler.discrete_gaussian_poly(n, sigma)
    elif distribution == "bounded_uniform":
        bound = int(kwargs["bound"])
        coeffs = sampler.bounded_uniform_poly(n, bound)
    else:
        raise ValueError(
            f"Unknown distribution: {distribution!r}. "
            f"Must be 'ternary', 'gaussian', or 'bounded_uniform'."
        )
    poly = PolynomialRing.from_coefficients(coeffs, n, q)
    return SecretKey(poly=poly)


def encode(message: PolynomialRing, q: int, p: int) -> PolynomialRing:
    """Encode plaintext m in R_{n,p} to M = Delta*m in R_{n,q}.

    Scales each coefficient by Delta = ceil(q/p) using integer-only
    ceiling division. The result lives in R_{n,q}.

    Args:
        message: Plaintext polynomial in R_{n,p} with coefficients in [0, p).
        q: Ciphertext modulus.
        p: Plaintext modulus.

    Returns:
        Encoded polynomial in R_{n,q} with coefficients scaled by Delta.
    """
    delta = -(-q // p)  # ceil(q/p), integer only
    n = message.degree
    scaled_coeffs = [(c * delta) % q for c in message.coefficients]
    return PolynomialRing.from_coefficients(scaled_coeffs, n, q)


def decode(noisy_message: PolynomialRing, q: int, p: int) -> PolynomialRing:
    """Decode noisy M back to plaintext m in R_{n,p}.

    Centers each coefficient to (-q/2, q/2], then rounds via
    (p * c_centered + q // 2) // q to recover the plaintext
    coefficient mod p. All arithmetic is integer-only.

    Args:
        noisy_message: Noisy encoded polynomial in R_{n,q}.
        q: Ciphertext modulus.
        p: Plaintext modulus.

    Returns:
        Decoded plaintext polynomial in R_{n,p}.
    """
    n = noisy_message.degree
    coeffs = noisy_message.coefficients
    result: list[int] = []
    for c in coeffs:
        # Center: c_centered in (-q/2, q/2]
        c_centered = c if c <= q // 2 else c - q
        # Round: floor(p * c_centered / q + 1/2) via integer arithmetic
        # For positive: (p * c_centered + q // 2) // q
        # For negative: Python integer division floors toward -inf,
        # which is correct for rounding toward nearest integer.
        val = (p * c_centered + q // 2) // q
        result.append(val % p)
    return PolynomialRing.from_coefficients(result, n, p)


def encrypt(
    encoded_message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> RLWECiphertext:
    """Encrypt an encoded message M to RLWE ciphertext (A, A*S + E + M).

    Samples a uniform random mask A and error E (ternary or Gaussian),
    then computes body = A*S + E + M.

    Args:
        encoded_message: Encoded plaintext M = Delta*m in R_{n,q}.
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        n: Ring degree.
        q: Ring modulus.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        RLWE ciphertext (mask=A, body=A*S+E+M).
    """
    a_coeffs = sampler.uniform_poly(n, q)
    mask = PolynomialRing.from_coefficients(a_coeffs, n, q)
    if error_dist == "gaussian":
        assert error_sigma is not None, "error_sigma required for gaussian error"
        e_coeffs = sampler.discrete_gaussian_poly(n, error_sigma)
    else:
        e_coeffs = sampler.ternary_poly(n)
    error = PolynomialRing.from_coefficients(e_coeffs, n, q)
    body = mask * secret_key.poly + error + encoded_message
    return RLWECiphertext(mask=mask, body=body)


def decrypt(
    ciphertext: RLWECiphertext,
    secret_key: SecretKey,
    q: int,
    p: int,
) -> PolynomialRing:
    """Decrypt RLWE ciphertext to plaintext in R_{n,p}.

    Computes B - A*S to recover the noisy encoded message, then
    decodes to recover the plaintext.

    Args:
        ciphertext: RLWE ciphertext (A, B) to decrypt.
        secret_key: Secret key S used during encryption.
        q: Ciphertext modulus.
        p: Plaintext modulus.

    Returns:
        Decrypted plaintext polynomial in R_{n,p}.
    """
    noisy = ciphertext.body - ciphertext.mask * secret_key.poly
    return decode(noisy, q, p)


def decrypt_asymmetric(
    ct: ModSwitchedCiphertext,
    secret_key: SecretKey,
    q3: int,
    q4: int,
    p: int,
) -> PolynomialRing:
    """Decrypt ModSwitchedCiphertext with asymmetric moduli.

    SEC: VIA Figure 7, RespCompRecover.
    d = floor(p * (B' - floor(q4 * A' * S2 / q3)) / q4)

    The mask is at modulus q3, the body is at modulus q4.
    The secret key (originally at q2) is centered and reduced to q3.

    Args:
        ct: ModSwitchedCiphertext with mask at q3, body at q4.
        secret_key: Secret key S2 (will be reduced to q3 internally).
        q3: Mask modulus.
        q4: Body modulus.
        p: Plaintext modulus.

    Returns:
        Decrypted plaintext polynomial in R_{n,p}.
    """
    n = ct.mask.degree

    # Step 1: Reduce S2 to q3 (center coefficients and mod reduce)
    # SEC: S2 generated at q2 for C_sel RGSW encryptions, reduced to q3 for decryption
    q_src = secret_key.poly.modulus
    centered = [
        c if c <= q_src // 2 else c - q_src
        for c in secret_key.poly.coefficients
    ]
    sk_q3 = PolynomialRing.from_coefficients(centered, n, q3)

    # Step 2: Compute mask * S2 in R_{n,q3}
    product = ct.mask * sk_q3

    # Step 3: Modswitch product from q3 to q4: floor(q4 * product / q3)
    switched_coeffs = [_round_scale(c, q3, q4) for c in product.coefficients]
    switched = PolynomialRing.from_coefficients(switched_coeffs, n, q4)

    # Step 4: noisy = body - switched in R_{n,q4}
    noisy = ct.body - switched

    # Step 5: Decode to plaintext in R_{n,p}
    return decode(noisy, q4, p)


def encrypt_rlev(
    message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    base: int,
    depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> RLevCiphertext:
    """Encrypt message as RLev: tuple of RLWE at gadget-scaled messages.

    An RLev encryption of M consists of l RLWE ciphertexts, each
    encrypting M * g[i] where g[i] is the i-th gadget vector entry.
    The message is NOT Delta-encoded -- the gadget entries serve as
    the scaling.

    Args:
        message: Raw message polynomial in R_{n,q} (not encoded).
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        n: Ring degree.
        q: Ring modulus.
        base: Gadget base B.
        depth: Gadget depth l (number of decomposition levels).
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        RLev ciphertext with depth RLWE samples.
    """
    gv = gadget_vector(q, base, depth)
    samples: list[RLWECiphertext] = []
    for i in range(depth):
        scaled = message * gv[i]
        ct = encrypt(scaled, secret_key, sampler, n, q, error_dist, error_sigma)
        samples.append(ct)
    return RLevCiphertext(samples=tuple(samples))


def encrypt_rgsw(
    message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
    base: int,
    depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> RGSWCiphertext:
    """Encrypt message as RGSW: pair of RLev(-S*M) and RLev(M).

    The RGSW encryption of M under key S consists of:
    - neg_s_m: RLev_S(-S*M)
    - m: RLev_S(M)

    This structure enables the external product (homomorphic
    multiplication) by decomposing an RLWE ciphertext's mask and
    body separately.

    Args:
        message: Raw message polynomial in R_{n,q}.
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        n: Ring degree.
        q: Ring modulus.
        base: Gadget base B.
        depth: Gadget depth l.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        RGSW ciphertext with neg_s_m and m RLev components.
    """
    neg_s_m = -(secret_key.poly * message)
    rlev_neg_s_m = encrypt_rlev(
        neg_s_m, secret_key, sampler, n, q, base, depth,
        error_dist, error_sigma,
    )
    rlev_m = encrypt_rlev(
        message, secret_key, sampler, n, q, base, depth,
        error_dist, error_sigma,
    )
    return RGSWCiphertext(neg_s_m=rlev_neg_s_m, m=rlev_m)


def gadget_product(
    plaintext: PolynomialRing,
    rlev: RLevCiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Compute plaintext x RLev -> RLWE via gadget decomposition.

    Decomposes the plaintext polynomial into low-norm digits using
    gadget_decompose, then computes the inner product with the RLev
    samples. The result is an RLWE ciphertext encrypting
    plaintext * message (the RLev's encrypted message).

    Args:
        plaintext: Polynomial to multiply with (in R_{n,q}).
        rlev: RLev ciphertext encrypting the other factor.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext encrypting plaintext * rlev_message.
    """
    digits = gadget_decompose(plaintext, base, depth)
    n = plaintext.degree
    q = plaintext.modulus
    result_mask = PolynomialRing.zero(n, q)
    result_body = PolynomialRing.zero(n, q)
    for i in range(depth):
        result_mask = result_mask + digits[i] * rlev.samples[i].mask
        result_body = result_body + digits[i] * rlev.samples[i].body
    return RLWECiphertext(mask=result_mask, body=result_body)


def external_product(
    rgsw: RGSWCiphertext,
    rlwe: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Compute RGSW x RLWE -> RLWE (homomorphic multiplication).

    Decomposes the RLWE ciphertext components (mask A and body B),
    applies gadget product with the corresponding RGSW RLev components,
    and sums. The result encrypts the product of the two encrypted
    messages.

    Args:
        rgsw: RGSW ciphertext encrypting M1.
        rlwe: RLWE ciphertext encrypting M2.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext encrypting M1 * M2.
    """
    ct1 = gadget_product(rlwe.mask, rgsw.neg_s_m, base, depth)
    ct2 = gadget_product(rlwe.body, rgsw.m, base, depth)
    return RLWECiphertext(
        mask=ct1.mask + ct2.mask,
        body=ct1.body + ct2.body,
    )


def key_switch(
    ciphertext: RLWECiphertext,
    ksk: RLevCiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Switch ciphertext from key S to key S' using ksk = RLev_{S'}(S).

    Applies gadget product to the mask with the key-switching key,
    then subtracts from (0, body) to produce a ciphertext decryptable
    under the new key S'.

    The formula: c' = (0, B) - gadget_product(A, ksk)
    = (-product.mask, B - product.body)

    Args:
        ciphertext: RLWE ciphertext (A, B) under key S.
        ksk: Key-switching key: RLev_{S'}(S).
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        RLWE ciphertext under key S' with same plaintext.
    """
    n = ciphertext.degree
    q = ciphertext.modulus
    product = gadget_product(ciphertext.mask, ksk, base, depth)
    zero = PolynomialRing.zero(n, q)
    new_mask = zero - product.mask
    new_body = ciphertext.body - product.body
    return RLWECiphertext(mask=new_mask, body=new_body)


def measure_noise(
    ciphertext: RLWECiphertext,
    secret_key: SecretKey,
) -> float:
    """Measure log2 of max coefficient noise in an RLWE ciphertext.

    Computes B - A*S (the noisy encoded message), centers each
    coefficient to (-q/2, q/2], and returns log2 of the maximum
    absolute value. This tells how much noise budget remains:
    if measure_noise(ct, sk) < log2(q / (2*p)), decryption succeeds.

    Returns float('-inf') for a noiseless ciphertext (zero noise).

    Args:
        ciphertext: RLWE ciphertext to measure.
        secret_key: Secret key used for encryption.

    Returns:
        log2 of max absolute centered coefficient of B - A*S.
    """
    noisy = ciphertext.body - ciphertext.mask * secret_key.poly
    q = ciphertext.modulus
    max_noise = 0
    for c in noisy.coefficients:
        centered = c if c <= q // 2 else c - q
        max_noise = max(max_noise, abs(centered))
    if max_noise == 0:
        return float("-inf")
    return math.log2(max_noise)
