"""Response compression for VIA-C PIR scheme.

Implements: VIA Section 4.3, Figure 7 -- response compression.

Compresses the server's answer ciphertext from R_{n1,q2} to R_{n2,q3}
via symmetric modulus switching followed by ring switching, reducing
communication from server to client. These are thin wrappers around
existing Phase 4 primitives (mod_switch, ring_switch, gen_rsk) that
exist for paper-to-code traceability.

The compression pipeline:
    1. resp_comp_setup: Generate ring-switching key from S1 to S2
    2. resp_comp: ModSwitch(ct, q3) then RingSwitch(ct', rsk)
    3. resp_comp_recover: Decrypt compressed answer under S2

SEC: VIA Figure 7 specifies asymmetric ModSwitch_{q3,q4} followed by
body rescaling floor(q4*B/q3). The reference spec uses symmetric
ModSwitch_{q3} for implementation simplicity -- asymmetric switching
creates a modulus mismatch (mask at q3, body at q4) that ring_switch
cannot handle without internal modifications. The symmetric approach
produces identical correctness; the asymmetric optimization reduces
communication size but not correctness.

Functions:
    resp_comp_setup: Generate ring-switching key for response compression.
    resp_comp: Compress answer ciphertext via ModSwitch + RingSwitch.
    resp_comp_recover: Decrypt compressed answer to recover plaintext.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    RingSwitchKey,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.modswitch import mod_switch
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_switch import gen_rsk, ring_switch
from pir.primitives.rlwe import decrypt
from pir.primitives.sampling import DeterministicSampler


def _rekey(sk: SecretKey, q_new: int) -> SecretKey:
    """Center secret key coefficients and reduce to a new modulus.

    Ternary key coefficients in [0, q) are centered to (-q/2, q/2]
    (mapping q-1 -> -1) then reduced mod q_new. This is the standard
    key reduction used when switching moduli (see Phase 4 modswitch).

    Args:
        sk: Secret key at some modulus q_src.
        q_new: Target modulus.

    Returns:
        Secret key with coefficients reduced to [0, q_new).
    """
    q_src = sk.poly.modulus
    n = sk.poly.degree
    centered = [
        c if c <= q_src // 2 else c - q_src
        for c in sk.poly.coefficients
    ]
    poly_new = PolynomialRing.from_coefficients(centered, n, q_new)
    return SecretKey(poly=poly_new)


def resp_comp_setup(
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
    """Generate ring-switching key for response compression.

    Wraps gen_rsk to create a key for converting RLWE ciphertexts
    from R_{n1} to R_{n2}. If the source key S1 is at a different
    modulus than q (e.g., S1 at q2, RSK at q3), the key coefficients
    are centered and reduced to q before key generation.

    Args:
        sk_source: Source secret key S1 in R_{n1} (may be at any modulus).
        sk_target: Target secret key S2 in R_{n2,q}.
        sampler: Deterministic sampler for reproducible key generation.
        n2: Target ring degree.
        q: Ring modulus for the ring-switching key (compression modulus).
        base: Gadget base B for RLev encryption.
        depth: Gadget depth l for RLev encryption.
        error_dist: Error distribution ("ternary" or "gaussian").
        error_sigma: Std deviation for Gaussian error (required when
            error_dist="gaussian").

    Returns:
        RingSwitchKey with d = n1/n2 RLev samples for ring switching.
    """
    # If source key is at a different modulus, center and reduce to q
    sk_src = sk_source if sk_source.poly.modulus == q else _rekey(sk_source, q)
    return gen_rsk(
        sk_src, sk_target, sampler, n2, q, base, depth,
        error_dist, error_sigma,
    )


def resp_comp(
    ct: RLWECiphertext,
    rsk: RingSwitchKey,
    q3: int,
    q4: int,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Compress answer ciphertext via modulus switch then ring switch.

    Implements the server-side compression from VIA Figure 7:
    1. Symmetric modulus switch from q2 to q3
    2. Ring switch from R_{n1,q3} to R_{n2,q3}

    The q4 parameter is accepted for API compatibility with the paper's
    asymmetric ModSwitch_{q3,q4} specification. The reference spec uses
    symmetric ModSwitch_{q3} -- see module docstring for rationale.

    After compression, the ciphertext is in R_{n2,q3} and can be
    decrypted by resp_comp_recover using the target key S2.

    Args:
        ct: Answer ciphertext in R_{n1,q2} encrypted under S1.
        rsk: Ring-switching key from resp_comp_setup.
        q3: Target modulus for modulus switching (compression modulus).
        q4: Body modulus from paper spec (accepted for API stability,
            not used in reference implementation).
        base: Gadget base B (must match resp_comp_setup).
        depth: Gadget depth l (must match resp_comp_setup).

    Returns:
        Compressed RLWE ciphertext in R_{n2,q3} under key S2.
    """
    # Step 1: Symmetric modulus switch from q2 to q3
    switched = mod_switch(ct, q3)

    # Step 2: Ring switch from R_{n1,q3} to R_{n2,q3}
    compressed = ring_switch(switched, rsk, base, depth)

    return compressed


def resp_comp_recover(
    ct: RLWECiphertext,
    secret_key: SecretKey,
    q: int,
    p: int,
) -> PolynomialRing:
    """Decrypt compressed answer to recover plaintext record.

    The client calls this with the target secret key S2 and
    plaintext modulus p. The compressed ciphertext is in R_{n2,q3}
    encrypted under S2.

    Args:
        ct: Compressed ciphertext in R_{n2,q3} from resp_comp.
        secret_key: Target secret key S2 in R_{n2,q3}.
        q: Ciphertext modulus (q3, the compression modulus).
        p: Plaintext modulus.

    Returns:
        Decrypted plaintext polynomial in R_{n2,p}.
    """
    return decrypt(ct, secret_key, q, p)
