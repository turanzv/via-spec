"""RLWE encryption and decryption operations.

Implements: VIA Section 2.2, RLWE secret-key encryption scheme.

Provides standalone functions for key generation, encoding/decoding
with Delta scaling, and RLWE encryption/decryption. All operations
use integer-only arithmetic (no floating point) except where noted.

Functions:
    keygen: Generate a secret key from a specified distribution.
    encode: Scale plaintext by Delta = ceil(q/p) into R_{n,q}.
    decode: Recover plaintext in R_{n,p} from noisy encoded message.
    encrypt: Encrypt an encoded message to an RLWE ciphertext.
    decrypt: Decrypt an RLWE ciphertext to plaintext.
"""

from __future__ import annotations

from pir.primitives.ciphertext import RLWECiphertext, SecretKey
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
        distribution: One of "ternary", "gaussian", "uniform_bounded".
        **kwargs: Distribution-specific parameters:
            - sigma (float): Standard deviation for "gaussian".
            - bound (int): Bound for "uniform_bounded".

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
    elif distribution == "uniform_bounded":
        bound = int(kwargs["bound"])
        coeffs = sampler.bounded_uniform_poly(n, bound)
    else:
        raise ValueError(
            f"Unknown distribution: {distribution!r}. "
            f"Must be 'ternary', 'gaussian', or 'uniform_bounded'."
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
) -> RLWECiphertext:
    """Encrypt an encoded message M to RLWE ciphertext (A, A*S + E + M).

    Samples a uniform random mask A and ternary error E, then computes
    body = A*S + E + M.

    Args:
        encoded_message: Encoded plaintext M = Delta*m in R_{n,q}.
        secret_key: Secret key S in R_{n,q}.
        sampler: Deterministic sampler for mask and error generation.
        n: Ring degree.
        q: Ring modulus.

    Returns:
        RLWE ciphertext (mask=A, body=A*S+E+M).
    """
    a_coeffs = sampler.uniform_poly(n, q)
    mask = PolynomialRing.from_coefficients(a_coeffs, n, q)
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
