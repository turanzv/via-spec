"""Tests for ring switching primitives.

Tests gen_rsk (ring-switching key generation) and ring_switch
(ring dimension reduction) from VIA Section 3.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RLevCiphertext,
    RingSwitchKey,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import project_at
from pir.primitives.ring_switch import gen_rsk, ring_switch
from pir.primitives.rlwe import decrypt, encode, encrypt, keygen
from pir.primitives.sampling import DeterministicSampler


# ---------------------------------------------------------------------------
# TestGenRsk
# ---------------------------------------------------------------------------


class TestGenRsk:
    """Tests for the gen_rsk (ring-switching key generation) function."""

    def test_sample_count(self) -> None:
        """gen_rsk with n1=64, n2=16 produces RingSwitchKey with 4 samples."""
        n1, n2, q = 64, 16, 65537
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"rsk-count-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        rsk_sampler = DeterministicSampler(b"rsk-count-gen")
        rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

        assert isinstance(rsk, RingSwitchKey)
        assert len(rsk.samples) == 4  # d = 64 // 16 = 4
        assert rsk.source_degree == n1
        assert rsk.target_degree == n2

    def test_deterministic(self) -> None:
        """Same seeds produce identical RingSwitchKey."""
        n1, n2, q = 64, 16, 65537
        base, depth = 8, 6

        # First generation
        key_sampler1 = DeterministicSampler(b"rsk-det-key")
        sk1_a = keygen(key_sampler1, n1, q, "ternary")
        sk2_a = keygen(key_sampler1, n2, q, "ternary")
        rsk_sampler1 = DeterministicSampler(b"rsk-det-gen")
        rsk_a = gen_rsk(sk1_a, sk2_a, rsk_sampler1, n2, q, base, depth)

        # Second generation with same seeds
        key_sampler2 = DeterministicSampler(b"rsk-det-key")
        sk1_b = keygen(key_sampler2, n1, q, "ternary")
        sk2_b = keygen(key_sampler2, n2, q, "ternary")
        rsk_sampler2 = DeterministicSampler(b"rsk-det-gen")
        rsk_b = gen_rsk(sk1_b, sk2_b, rsk_sampler2, n2, q, base, depth)

        # All samples should be identical
        assert len(rsk_a.samples) == len(rsk_b.samples)
        for j in range(len(rsk_a.samples)):
            rlev_a = rsk_a.samples[j]
            rlev_b = rsk_b.samples[j]
            assert len(rlev_a.samples) == len(rlev_b.samples)
            for i in range(len(rlev_a.samples)):
                assert rlev_a.samples[i].mask == rlev_b.samples[i].mask
                assert rlev_a.samples[i].body == rlev_b.samples[i].body

    def test_samples_are_rlev(self) -> None:
        """Each sample is RLevCiphertext with correct depth."""
        n1, n2, q = 64, 16, 65537
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"rsk-rlev-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        rsk_sampler = DeterministicSampler(b"rsk-rlev-gen")
        rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

        for sample in rsk.samples:
            assert isinstance(sample, RLevCiphertext)
            assert sample.depth == depth


# ---------------------------------------------------------------------------
# TestRingSwitch
# ---------------------------------------------------------------------------


class TestRingSwitch:
    """Tests for the ring_switch function."""

    def test_correctness(self) -> None:
        """Encrypt msg under sk1 in R_{n1,q}, ring_switch, decrypt under sk2.

        Result should equal project_at(msg, 0, n2).
        """
        n1, n2, q, p = 64, 16, 65537, 16
        base, depth = 8, 6

        # Generate keys
        key_sampler = DeterministicSampler(b"rs-correct-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        # Generate ring-switching key
        rsk_sampler = DeterministicSampler(b"rs-correct-rsk")
        rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

        # Encrypt a message under sk1 in R_{n1,q}
        msg_coeffs = [i % p for i in range(n1)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n1, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"rs-correct-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q)

        # Ring switch: R_{n1,q} -> R_{n2,q}
        ct_switched = ring_switch(ct, rsk, base, depth)

        # Decrypt under sk2
        decrypted = decrypt(ct_switched, sk2, q, p)

        # Expected: pi_0(msg) -- slot 0 projection of the original message
        expected = project_at(msg, 0, n2)
        assert decrypted == expected

    def test_zero_message(self) -> None:
        """Ring switching encryption of zero decrypts to zero in R_{n2}."""
        n1, n2, q, p = 64, 16, 65537, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"rs-zero-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        rsk_sampler = DeterministicSampler(b"rs-zero-rsk")
        rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

        # Encrypt zero
        zero_msg = PolynomialRing.zero(n1, p)
        encoded = encode(zero_msg, q, p)
        enc_sampler = DeterministicSampler(b"rs-zero-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q)

        # Ring switch
        ct_switched = ring_switch(ct, rsk, base, depth)

        # Decrypt
        decrypted = decrypt(ct_switched, sk2, q, p)

        # pi_0(zero) == zero in R_{n2}
        expected = PolynomialRing.zero(n2, p)
        assert decrypted == expected

    def test_modswitched_input(self) -> None:
        """ring_switch accepts ModSwitchedCiphertext (same modulus for simple test).

        This validates the union type path: ring_switch works with
        ModSwitchedCiphertext input (not just RLWECiphertext).
        """
        n1, n2, q, p = 64, 16, 65537, 16
        base, depth = 8, 6

        key_sampler = DeterministicSampler(b"rs-modsw-key")
        sk1 = keygen(key_sampler, n1, q, "ternary")
        sk2 = keygen(key_sampler, n2, q, "ternary")

        rsk_sampler = DeterministicSampler(b"rs-modsw-rsk")
        rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

        # Encrypt a message
        msg_coeffs = [i % p for i in range(n1)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n1, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"rs-modsw-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n1, q)

        # Wrap as ModSwitchedCiphertext with same modulus (simple test case)
        ct_modswitched = ModSwitchedCiphertext(mask=ct.mask, body=ct.body)

        # Ring switch should work the same
        ct_switched = ring_switch(ct_modswitched, rsk, base, depth)

        # Decrypt under sk2
        decrypted = decrypt(ct_switched, sk2, q, p)

        # Expected: pi_0(msg)
        expected = project_at(msg, 0, n2)
        assert decrypted == expected
