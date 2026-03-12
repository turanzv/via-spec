"""Ring switching for RLWE ciphertexts.

Implements: VIA Section 3, ring switching via homomorphic projection.

Converts an RLWE ciphertext encrypted under key S1 in R_{n1,q} to an
RLWE ciphertext encrypted under key S2 in R_{n2,q} where n2 < n1.
The decrypted result is pi_0(original_message) -- the slot-0 projection
of the original message into the smaller ring.

The key algebraic identity enabling ring switching in the negacyclic
ring R_{n,q} = Z_q[X]/(X^n + 1) is:

    pi_0(A * S) = sum_{j=0}^{d-1} pi_0(X^j * A) * pi_0(X^{-j} * S)

where X^{-j} = -X^{n1-j} in the negacyclic ring (since X^{n1} = -1).

GenRsk generates d = n1/n2 RLev ciphertexts, where sample j encrypts
pi_0(X^{-j} * S1) under S2 in R_{n2,q}. Ring switching uses the public
decomposition pi_0(X^j * A) with these key samples via gadget product.

Functions:
    gen_rsk: Generate ring-switching key from source and target secret keys.
    ring_switch: Convert RLWE ciphertext from R_{n1,q} to R_{n2,q}.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RingSwitchKey,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import project_at
from pir.primitives.rlwe import encrypt_rlev, gadget_product
from pir.primitives.sampling import DeterministicSampler


def gen_rsk(
    sk_source: SecretKey,
    sk_target: SecretKey,
    sampler: DeterministicSampler,
    n2: int,
    q: int,
    base: int,
    depth: int,
    error_dist: str = "ternary",
    error_sigma: float | None = None,
) -> RingSwitchKey:
    """Generate a ring-switching key from source key S1 to target key S2.

    Produces d = n1/n2 RLev ciphertexts. The j-th sample encrypts
    pi_0(X^{-j} * S1) under S2 in R_{n2,q}, where X^{-j} = -X^{n1-j}
    in the negacyclic ring. For j=0, this is simply pi_0(S1).

    This key material enables ring_switch to homomorphically evaluate
    pi_0(A * S1) = sum_j pi_0(X^j * A) * pi_0(X^{-j} * S1).

    Args:
        sk_source: Source secret key S1 in R_{n1,q}.
        sk_target: Target secret key S2 in R_{n2,q}.
        sampler: Deterministic sampler for reproducible key generation.
        n2: Target ring degree.
        q: Ring modulus.
        base: Gadget base B for RLev encryption.
        depth: Gadget depth l for RLev encryption.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        RingSwitchKey with d RLev samples for ring switching.
    """
    n1 = sk_source.poly.degree
    d = n1 // n2

    rlev_samples = []
    for j in range(d):
        if j == 0:
            # pi_0(S1) -- standard slot-0 projection
            key_proj = project_at(sk_source.poly, 0, n2)
        else:
            # pi_0(X^{-j} * S1) where X^{-j} = -X^{n1-j}
            neg_x_inv_j = (
                PolynomialRing.zero(n1, q)
                - PolynomialRing.monomial(n1 - j, n1, q)
            )
            shifted_key = neg_x_inv_j * sk_source.poly
            key_proj = project_at(shifted_key, 0, n2)

        # Encrypt key projection under S2 as RLev in R_{n2,q}
        rlev_j = encrypt_rlev(
            key_proj, sk_target, sampler, n2, q, base, depth,
            error_dist, error_sigma,
        )
        rlev_samples.append(rlev_j)

    return RingSwitchKey(
        samples=tuple(rlev_samples),
        source_degree=n1,
        target_degree=n2,
    )


def ring_switch(
    ct: RLWECiphertext | ModSwitchedCiphertext,
    rsk: RingSwitchKey,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Convert an RLWE ciphertext from R_{n1,q} to R_{n2,q} via ring switching.

    Homomorphically evaluates the slot-0 projection: the result decrypts
    under S2 to pi_0(original_message) in R_{n2}.

    Algorithm (VIA Section 3, negacyclic homomorphic projection):

    The key identity for X^{n1}+1 rings:
        pi_0(A * S) = sum_{j=0}^{d-1} pi_0(X^j * A) * pi_0(X^{-j} * S)

    1. For each j: compute pi_0(X^j * A) as the public mask decomposition
    2. Project body at slot 0: pi_0(B)
    3. For each j: gadget_product(pi_0(X^j * A), rsk[j]) approximates
       pi_0(X^j * A) * pi_0(X^{-j} * S1) under key S2
    4. Result = (0, pi_0(B)) - sum_j gadget_product(...)

    Accepts both RLWECiphertext and ModSwitchedCiphertext as input.
    Both types have .mask and .body attributes accessed uniformly.

    Args:
        ct: Input ciphertext in R_{n1,q} (RLWE or ModSwitched).
        rsk: Ring-switching key from gen_rsk.
        base: Gadget base B (must match gen_rsk).
        depth: Gadget depth l (must match gen_rsk).

    Returns:
        RLWE ciphertext in R_{n2,q} decryptable under the target key S2.
    """
    n1 = rsk.source_degree
    n2 = rsk.target_degree
    d = n1 // n2
    q = ct.mask.modulus

    # Project body: slot 0 only
    body_proj_0 = project_at(ct.body, 0, n2)

    # Initialize result
    result_mask = PolynomialRing.zero(n2, q)
    result_body = body_proj_0

    # Accumulate gadget products with ring-switching key samples
    for j in range(d):
        # Public decomposition: pi_0(X^j * A)
        if j == 0:
            mask_proj_j = project_at(ct.mask, 0, n2)
        else:
            x_j = PolynomialRing.monomial(j, n1, q)
            shifted_mask = x_j * ct.mask
            mask_proj_j = project_at(shifted_mask, 0, n2)

        gp = gadget_product(mask_proj_j, rsk.samples[j], base, depth)
        result_mask = result_mask - gp.mask
        result_body = result_body - gp.body

    return RLWECiphertext(mask=result_mask, body=result_body)
