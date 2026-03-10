"""Tests for response compression primitives.

Tests resp_comp_setup (ring-switching key generation wrapper),
resp_comp (modulus switch + ring switch compression), and
resp_comp_recover (decryption of compressed answer) from VIA
Section 4.3, Figure 7.
"""

from __future__ import annotations

from pir.primitives.ciphertext import RingSwitchKey, RLWECiphertext
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import project_at
from pir.primitives.rlwe import decrypt, encode, encrypt, keygen
from pir.primitives.sampling import DeterministicSampler

from pir.primitives.resp_comp import resp_comp, resp_comp_recover, resp_comp_setup


# ---------------------------------------------------------------------------
# Test parameters matching Phase 4 ring_switch test sizes
# ---------------------------------------------------------------------------
# n1=64, n2=16, q2=65537 (source modulus), q3=8192 (compression modulus),
# p=16, base=8, depth=6.
# With symmetric mod_switch to q3: Delta = q3/p = 512, ample noise budget
# for mod_switch + ring_switch pipeline.


class TestRespCompSetup:
    """Tests for resp_comp_setup (ring-switching key generation wrapper)."""

    def test_returns_ring_switch_key(self) -> None:
        """resp_comp_setup returns a valid RingSwitchKey."""
        n1, n2, q = 64, 16, 65537
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-setup-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-setup-gen")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q, base, depth)

        assert isinstance(rsk, RingSwitchKey)
        assert rsk.source_degree == n1
        assert rsk.target_degree == n2
        assert len(rsk.samples) == n1 // n2  # d = 4

    def test_deterministic(self) -> None:
        """Same seeds produce identical ring-switching keys."""
        n1, n2, q = 64, 16, 65537
        base, depth = 8, 6

        # First generation
        ks1 = DeterministicSampler(b"resp-det-key")
        sk1a = keygen(ks1, n1, q, "ternary")
        sk2a = keygen(ks1, n2, q, "ternary")
        gs1 = DeterministicSampler(b"resp-det-gen")
        rsk_a = resp_comp_setup(sk1a, sk2a, gs1, n2, q, base, depth)

        # Second generation with same seeds
        ks2 = DeterministicSampler(b"resp-det-key")
        sk1b = keygen(ks2, n1, q, "ternary")
        sk2b = keygen(ks2, n2, q, "ternary")
        gs2 = DeterministicSampler(b"resp-det-gen")
        rsk_b = resp_comp_setup(sk1b, sk2b, gs2, n2, q, base, depth)

        # All RLev samples must match
        for j in range(len(rsk_a.samples)):
            for i in range(len(rsk_a.samples[j].samples)):
                assert rsk_a.samples[j].samples[i].mask == rsk_b.samples[j].samples[i].mask
                assert rsk_a.samples[j].samples[i].body == rsk_b.samples[j].samples[i].body


class TestRespComp:
    """Tests for resp_comp (answer compression via mod_switch + ring_switch)."""

    def test_produces_rlwe_ciphertext(self) -> None:
        """resp_comp returns an RLWECiphertext at the compression modulus."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-comp-type-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-comp-type-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        # Encrypt message under sk1 at q2
        msg = PolynomialRing.from_coefficients(
            [i % p for i in range(n1)], n1, p
        )
        encoded = encode(msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-comp-type-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        # Compress
        compressed = resp_comp(ct, rsk, q3, q3, base, depth)

        assert isinstance(compressed, RLWECiphertext)
        assert compressed.degree == n2
        assert compressed.modulus == q3


class TestRespCompRecover:
    """Tests for resp_comp_recover (decrypt compressed answer)."""

    def test_returns_polynomial_ring(self) -> None:
        """resp_comp_recover returns a PolynomialRing in R_{n2,p}."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-recover-type-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-recover-type-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        # Encrypt zero
        zero_msg = PolynomialRing.zero(n1, p)
        encoded = encode(zero_msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-recover-type-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        # Compress and recover
        compressed = resp_comp(ct, rsk, q3, q3, base, depth)
        recovered = resp_comp_recover(compressed, sk2, q3, p)

        assert isinstance(recovered, PolynomialRing)
        assert recovered.degree == n2
        assert recovered.modulus == p


class TestRespCompRoundtrip:
    """Full roundtrip tests: encrypt -> resp_comp -> resp_comp_recover."""

    def test_roundtrip_recovers_projection(self) -> None:
        """Full roundtrip recovers pi_0(message) in R_{n2,p}.

        Encrypt msg under sk1 at q2, compress via mod_switch + ring_switch,
        decrypt under sk2. Result equals project_at(msg, 0, n2).
        """
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        # Generate keys: sk1 at q2, sk2 at q3
        key_sampler = DeterministicSampler(b"resp-rt-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        # Generate ring-switching key at q3 (compression modulus)
        rsk_sampler = DeterministicSampler(b"resp-rt-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        # Encrypt message under sk1 at q2
        msg_coeffs = [i % p for i in range(n1)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n1, p)
        encoded = encode(msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-rt-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        # Compress: mod_switch to q3 then ring_switch
        compressed = resp_comp(ct, rsk, q3, q3, base, depth)

        # Recover: decrypt under sk2
        recovered = resp_comp_recover(compressed, sk2, q3, p)

        # Expected: pi_0(msg) -- slot 0 projection
        expected = project_at(msg, 0, n2)
        assert recovered == expected

    def test_roundtrip_zero_message(self) -> None:
        """Roundtrip with zero message recovers zero in R_{n2,p}."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-rt-zero-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-rt-zero-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        zero_msg = PolynomialRing.zero(n1, p)
        encoded = encode(zero_msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-rt-zero-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        compressed = resp_comp(ct, rsk, q3, q3, base, depth)
        recovered = resp_comp_recover(compressed, sk2, q3, p)

        expected = PolynomialRing.zero(n2, p)
        assert recovered == expected

    def test_roundtrip_single_coefficient(self) -> None:
        """Roundtrip with single nonzero coefficient at position 0."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-rt-single-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-rt-single-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        # Message with only coefficient 0 nonzero
        msg_coeffs = [7] + [0] * (n1 - 1)
        msg = PolynomialRing.from_coefficients(msg_coeffs, n1, p)
        encoded = encode(msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-rt-single-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        compressed = resp_comp(ct, rsk, q3, q3, base, depth)
        recovered = resp_comp_recover(compressed, sk2, q3, p)

        # pi_0 of [7, 0, 0, ...] = [7, 0, 0, ...] in R_{n2}
        expected = project_at(msg, 0, n2)
        assert recovered == expected

    def test_dimension_reduction(self) -> None:
        """Compressed ciphertext has degree n2 < n1."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-rt-dim-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-rt-dim-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        msg = PolynomialRing.from_coefficients(
            [i % p for i in range(n1)], n1, p
        )
        encoded = encode(msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-rt-dim-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        compressed = resp_comp(ct, rsk, q3, q3, base, depth)

        # Source was at degree n1=64, compressed is at n2=16
        assert ct.degree == n1
        assert compressed.degree == n2

    def test_modulus_reduction(self) -> None:
        """Compressed ciphertext has modulus q3 < q2."""
        n1, n2 = 64, 16
        q2, q3, p = 65537, 8192, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"resp-rt-mod-key")
        sk1 = keygen(key_sampler, n1, q2, "ternary")
        sk2 = keygen(key_sampler, n2, q3, "ternary")

        rsk_sampler = DeterministicSampler(b"resp-rt-mod-rsk")
        rsk = resp_comp_setup(sk1, sk2, rsk_sampler, n2, q3, base, depth)

        msg = PolynomialRing.from_coefficients(
            [i % p for i in range(n1)], n1, p
        )
        encoded = encode(msg, q2, p)
        enc_sampler = DeterministicSampler(b"resp-rt-mod-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q2)

        compressed = resp_comp(ct, rsk, q3, q3, base, depth)

        # Source was at q2=65537, compressed is at q3=8192
        assert ct.modulus == q2
        assert compressed.modulus == q3
