"""Tests for RLWE encryption primitives.

Tests ciphertext types, discrete Gaussian sampling, keygen,
encode/decode roundtrip, encrypt/decrypt roundtrip, RLev/RGSW
encryption, gadget product, external product, key switching,
and noise measurement.
"""

from __future__ import annotations

import dataclasses
import math

import pytest

from pir.primitives.ciphertext import (
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import (
    decode,
    decrypt,
    encode,
    encrypt,
    encrypt_rlev,
    encrypt_rgsw,
    external_product,
    gadget_product,
    key_switch,
    keygen,
    measure_noise,
)
from pir.primitives.sampling import DeterministicSampler


# ---------------------------------------------------------------------------
# TestCiphertextTypes
# ---------------------------------------------------------------------------


class TestCiphertextTypes:
    """Tests for ciphertext frozen dataclass types."""

    def test_secret_key_construction(self) -> None:
        """SecretKey wraps a PolynomialRing."""
        poly = PolynomialRing.from_coefficients([1, 0, 1, 0], 4, 17)
        sk = SecretKey(poly=poly)
        assert sk.poly == poly

    def test_secret_key_immutable(self) -> None:
        """SecretKey is frozen -- cannot set attributes."""
        poly = PolynomialRing.from_coefficients([1, 0, 1, 0], 4, 17)
        sk = SecretKey(poly=poly)
        with pytest.raises(dataclasses.FrozenInstanceError):
            sk.poly = poly  # type: ignore[misc]

    def test_rlwe_ciphertext_construction(self) -> None:
        """RLWECiphertext stores mask and body."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        assert ct.mask == mask
        assert ct.body == body

    def test_rlwe_ciphertext_degree_modulus(self) -> None:
        """RLWECiphertext exposes degree and modulus properties."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        assert ct.degree == n
        assert ct.modulus == q

    def test_rlwe_ciphertext_mismatched_degree_raises(self) -> None:
        """RLWECiphertext raises ValueError if mask/body degree differ."""
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        body = PolynomialRing.from_coefficients([1, 2, 3, 4, 5, 6, 7, 8], 8, 17)
        with pytest.raises(ValueError, match="degree"):
            RLWECiphertext(mask=mask, body=body)

    def test_rlwe_ciphertext_mismatched_modulus_raises(self) -> None:
        """RLWECiphertext raises ValueError if mask/body modulus differ."""
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        body = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 97)
        with pytest.raises(ValueError, match="modulus"):
            RLWECiphertext(mask=mask, body=body)

    def test_rlwe_ciphertext_immutable(self) -> None:
        """RLWECiphertext is frozen -- cannot set attributes."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        with pytest.raises(dataclasses.FrozenInstanceError):
            ct.mask = mask  # type: ignore[misc]

    def test_rlev_ciphertext_construction(self) -> None:
        """RLevCiphertext stores a tuple of RLWECiphertexts."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct1 = RLWECiphertext(mask=mask, body=body)
        ct2 = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct1, ct2))
        assert rlev.samples == (ct1, ct2)

    def test_rlev_ciphertext_depth(self) -> None:
        """RLevCiphertext depth equals number of samples."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct, ct, ct))
        assert rlev.depth == 3

    def test_rlev_ciphertext_immutable(self) -> None:
        """RLevCiphertext is frozen -- cannot set attributes."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct,))
        with pytest.raises(dataclasses.FrozenInstanceError):
            rlev.samples = (ct,)  # type: ignore[misc]

    def test_rgsw_ciphertext_construction(self) -> None:
        """RGSWCiphertext stores neg_s_m and m RLev components."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev1 = RLevCiphertext(samples=(ct,))
        rlev2 = RLevCiphertext(samples=(ct,))
        rgsw = RGSWCiphertext(neg_s_m=rlev1, m=rlev2)
        assert rgsw.neg_s_m == rlev1
        assert rgsw.m == rlev2

    def test_rgsw_ciphertext_immutable(self) -> None:
        """RGSWCiphertext is frozen -- cannot set attributes."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct,))
        rgsw = RGSWCiphertext(neg_s_m=rlev, m=rlev)
        with pytest.raises(dataclasses.FrozenInstanceError):
            rgsw.m = rlev  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TestDiscreteGaussian
# ---------------------------------------------------------------------------


class TestDiscreteGaussian:
    """Tests for discrete Gaussian sampling."""

    def test_deterministic_output(self) -> None:
        """Same seed produces same Gaussian samples."""
        s1 = DeterministicSampler(b"gauss-test")
        s2 = DeterministicSampler(b"gauss-test")
        result1 = s1.discrete_gaussian_poly(16, 3.2)
        result2 = s2.discrete_gaussian_poly(16, 3.2)
        assert result1 == result2

    def test_returns_correct_count(self) -> None:
        """discrete_gaussian_poly returns exactly n values."""
        sampler = DeterministicSampler(b"count-test")
        result = sampler.discrete_gaussian_poly(32, 3.2)
        assert len(result) == 32

    def test_all_integers(self) -> None:
        """All samples are integers."""
        sampler = DeterministicSampler(b"int-test")
        result = sampler.discrete_gaussian_poly(64, 3.2)
        for val in result:
            assert isinstance(val, int)

    def test_distribution_shape(self) -> None:
        """Most Gaussian samples should be small (within 3*sigma)."""
        sampler = DeterministicSampler(b"shape-test")
        sigma = 3.2
        result = sampler.discrete_gaussian_poly(1000, sigma)
        # At least 95% should be within 3*sigma
        within_3sigma = sum(1 for v in result if abs(v) <= 3 * sigma)
        assert within_3sigma >= 950, (
            f"Only {within_3sigma}/1000 within 3*sigma"
        )


# ---------------------------------------------------------------------------
# TestKeygen
# ---------------------------------------------------------------------------


class TestKeygen:
    """Tests for key generation."""

    def test_keygen_ternary(self) -> None:
        """Ternary keygen produces a SecretKey with correct degree."""
        sampler = DeterministicSampler(b"keygen-ternary")
        sk = keygen(sampler, 16, 257, "ternary")
        assert isinstance(sk, SecretKey)
        assert sk.poly.degree == 16
        assert sk.poly.modulus == 257
        # Ternary coefficients: each should be 0, 1, or q-1
        for c in sk.poly.coefficients:
            assert c in {0, 1, 256}  # 256 = -1 mod 257

    def test_keygen_gaussian(self) -> None:
        """Gaussian keygen produces a SecretKey with correct degree."""
        sampler = DeterministicSampler(b"keygen-gaussian")
        sk = keygen(sampler, 16, 257, "gaussian", sigma=3.2)
        assert isinstance(sk, SecretKey)
        assert sk.poly.degree == 16
        assert sk.poly.modulus == 257

    def test_keygen_uniform_bounded(self) -> None:
        """Uniform bounded keygen produces a SecretKey with correct degree."""
        sampler = DeterministicSampler(b"keygen-bounded")
        sk = keygen(sampler, 16, 257, "bounded_uniform", bound=1)
        assert isinstance(sk, SecretKey)
        assert sk.poly.degree == 16
        assert sk.poly.modulus == 257
        # Bounded by 1: coefficients in {0, 1, 256} (i.e., {-1, 0, 1} mod 257)
        for c in sk.poly.coefficients:
            assert c in {0, 1, 256}

    def test_keygen_deterministic(self) -> None:
        """Same seed produces same key."""
        s1 = DeterministicSampler(b"keygen-det")
        s2 = DeterministicSampler(b"keygen-det")
        sk1 = keygen(s1, 16, 257, "ternary")
        sk2 = keygen(s2, 16, 257, "ternary")
        assert sk1.poly == sk2.poly

    def test_keygen_invalid_distribution_raises(self) -> None:
        """Invalid distribution string raises ValueError."""
        sampler = DeterministicSampler(b"bad-dist")
        with pytest.raises(ValueError, match="distribution"):
            keygen(sampler, 16, 257, "invalid_dist")


# ---------------------------------------------------------------------------
# TestEncodeDecode
# ---------------------------------------------------------------------------


class TestEncodeDecode:
    """Tests for encode and decode roundtrip."""

    def test_roundtrip_zero(self) -> None:
        """Encode then decode of zero polynomial recovers zero."""
        n, q, p = 16, 257, 4
        msg = PolynomialRing.zero(n, p)
        encoded = encode(msg, q, p)
        decoded = decode(encoded, q, p)
        assert decoded == msg

    def test_roundtrip_single_coefficient(self) -> None:
        """Encode then decode with single non-zero coefficient."""
        n, q, p = 16, 257, 4
        for val in range(p):
            coeffs = [val] + [0] * (n - 1)
            msg = PolynomialRing.from_coefficients(coeffs, n, p)
            encoded = encode(msg, q, p)
            decoded = decode(encoded, q, p)
            assert decoded == msg, f"Failed for val={val}"

    def test_roundtrip_all_max_coefficient(self) -> None:
        """Encode then decode with all coefficients at p-1."""
        n, q, p = 16, 257, 4
        coeffs = [p - 1] * n
        msg = PolynomialRing.from_coefficients(coeffs, n, p)
        encoded = encode(msg, q, p)
        decoded = decode(encoded, q, p)
        assert decoded == msg

    def test_roundtrip_random_message(self) -> None:
        """Encode then decode of random messages recovers originals."""
        n, q, p = 16, 257, 4
        sampler = DeterministicSampler(b"encode-random")
        for _ in range(10):
            coeffs = [sampler.randbelow(p) for _ in range(n)]
            msg = PolynomialRing.from_coefficients(coeffs, n, p)
            encoded = encode(msg, q, p)
            decoded = decode(encoded, q, p)
            assert decoded == msg

    def test_encode_scales_by_delta(self) -> None:
        """Encoded coefficients equal original * Delta."""
        n, q, p = 16, 257, 4
        delta = -(-q // p)  # ceil(257/4) = 65
        coeffs = [1, 2, 3, 0] + [0] * (n - 4)
        msg = PolynomialRing.from_coefficients(coeffs, n, p)
        encoded = encode(msg, q, p)
        for i, c in enumerate(coeffs):
            assert encoded.coefficients[i] == (c * delta) % q

    def test_encode_output_ring_params(self) -> None:
        """Encoded message has ring parameters (n, q)."""
        n, q, p = 16, 257, 4
        msg = PolynomialRing.from_coefficients([1] * n, n, p)
        encoded = encode(msg, q, p)
        assert encoded.degree == n
        assert encoded.modulus == q

    def test_decode_output_ring_params(self) -> None:
        """Decoded message has ring parameters (n, p)."""
        n, q, p = 16, 257, 4
        msg = PolynomialRing.from_coefficients([1] * n, n, p)
        encoded = encode(msg, q, p)
        decoded = decode(encoded, q, p)
        assert decoded.degree == n
        assert decoded.modulus == p


# ---------------------------------------------------------------------------
# TestEncryptDecrypt
# ---------------------------------------------------------------------------


class TestEncryptDecrypt:
    """Tests for RLWE encrypt and decrypt roundtrip."""

    # Test parameters with sufficient noise budget:
    # n=64, q=65537, p=16 -> Delta=4097, tolerance ~2048
    # Ternary key + ternary error: max noise ~ n + 1 = 65 << 2048

    def test_roundtrip_ternary_key(self) -> None:
        """Encrypt then decrypt with ternary key recovers plaintext."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-ternary-key")
        enc_sampler = DeterministicSampler(b"enc-ternary-enc")
        sk = keygen(key_sampler, n, q, "ternary")
        msg_coeffs = [i % p for i in range(n)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        decrypted = decrypt(ct, sk, q, p)
        assert decrypted == msg

    def test_roundtrip_gaussian_key(self) -> None:
        """Encrypt then decrypt with Gaussian key recovers plaintext."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-gauss-key")
        enc_sampler = DeterministicSampler(b"enc-gauss-enc")
        sk = keygen(key_sampler, n, q, "gaussian", sigma=3.2)
        msg_coeffs = [i % p for i in range(n)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        decrypted = decrypt(ct, sk, q, p)
        assert decrypted == msg

    def test_roundtrip_bounded_uniform_key(self) -> None:
        """Encrypt then decrypt with bounded uniform key recovers plaintext."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-bounded-key")
        enc_sampler = DeterministicSampler(b"enc-bounded-enc")
        sk = keygen(key_sampler, n, q, "bounded_uniform", bound=1)
        msg_coeffs = [i % p for i in range(n)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        decrypted = decrypt(ct, sk, q, p)
        assert decrypted == msg

    def test_roundtrip_zero_message(self) -> None:
        """Encrypt zero polynomial, decrypt recovers zero."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-zero-key")
        enc_sampler = DeterministicSampler(b"enc-zero-enc")
        sk = keygen(key_sampler, n, q, "ternary")
        msg = PolynomialRing.zero(n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        decrypted = decrypt(ct, sk, q, p)
        assert decrypted == msg

    def test_roundtrip_multiple_messages(self) -> None:
        """Encrypt 5 different messages, all decrypt correctly."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-multi-key")
        sk = keygen(key_sampler, n, q, "ternary")
        msg_sampler = DeterministicSampler(b"enc-multi-msg")
        for i in range(5):
            enc_sampler = DeterministicSampler(f"enc-multi-{i}".encode())
            coeffs = [msg_sampler.randbelow(p) for _ in range(n)]
            msg = PolynomialRing.from_coefficients(coeffs, n, p)
            encoded = encode(msg, q, p)
            ct = encrypt(encoded, sk, enc_sampler, n, q)
            decrypted = decrypt(ct, sk, q, p)
            assert decrypted == msg, f"Failed on message {i}"

    def test_wrong_key_fails(self) -> None:
        """Decrypt with different key produces different plaintext."""
        n, q, p = 64, 65537, 16
        key_sampler1 = DeterministicSampler(b"enc-wrong-key1")
        key_sampler2 = DeterministicSampler(b"enc-wrong-key2")
        enc_sampler = DeterministicSampler(b"enc-wrong-enc")
        sk1 = keygen(key_sampler1, n, q, "ternary")
        sk2 = keygen(key_sampler2, n, q, "ternary")
        # Non-zero message to ensure wrong key produces different result
        msg_coeffs = [1] * n
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk1, enc_sampler, n, q)
        decrypted_wrong = decrypt(ct, sk2, q, p)
        assert decrypted_wrong != msg

    def test_different_seeds_different_ciphertexts(self) -> None:
        """Same message with different samplers produces different ciphertexts."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-diff-key")
        sk = keygen(key_sampler, n, q, "ternary")
        msg_coeffs = [1] * n
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        enc_sampler1 = DeterministicSampler(b"enc-diff-seed1")
        enc_sampler2 = DeterministicSampler(b"enc-diff-seed2")
        ct1 = encrypt(encoded, sk, enc_sampler1, n, q)
        ct2 = encrypt(encoded, sk, enc_sampler2, n, q)
        # Different random masks means different ciphertexts
        assert ct1.mask != ct2.mask or ct1.body != ct2.body

    def test_ciphertext_has_correct_type(self) -> None:
        """encrypt returns an RLWECiphertext instance."""
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"enc-type-key")
        enc_sampler = DeterministicSampler(b"enc-type-enc")
        sk = keygen(key_sampler, n, q, "ternary")
        msg = PolynomialRing.zero(n, p)
        encoded = encode(msg, q, p)
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        assert isinstance(ct, RLWECiphertext)
        assert ct.degree == n
        assert ct.modulus == q


# ---------------------------------------------------------------------------
# TestGadgetProduct
# ---------------------------------------------------------------------------


class TestGadgetProduct:
    """Tests for gadget product: plaintext x RLev -> RLWE."""

    # Parameters: n=64, q=65537, p=2, base=4, depth=3
    # Delta = ceil(65537/2) = 32769, noise tolerance ~16384

    def test_gadget_product_correctness(self) -> None:
        """Gadget product of M1 and RLev(M2) decrypts to M1*M2 mod p."""
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"gp-correct-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # M2: small polynomial (constant 1 -- the identity)
        m2 = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, q)
        rlev_sampler = DeterministicSampler(b"gp-correct-rlev")
        rlev = encrypt_rlev(m2, sk, rlev_sampler, n, q, base, depth)

        # M1: encoded message
        msg1_coeffs = [1, 0, 1, 0] + [0] * (n - 4)
        msg1 = PolynomialRing.from_coefficients(msg1_coeffs, n, p)
        encoded_m1 = encode(msg1, q, p)

        # Gadget product: should approximate RLWE(encoded_m1 * m2) = RLWE(encoded_m1)
        result = gadget_product(encoded_m1, rlev, base, depth)
        assert isinstance(result, RLWECiphertext)

        # Decrypt the result
        decrypted = decrypt(result, sk, q, p)
        assert decrypted == msg1

    def test_gadget_product_identity(self) -> None:
        """Gadget product with RLev(1) and encoded message recovers message.

        Using RLev encrypting the identity polynomial (constant 1), the
        gadget product with an encoded plaintext M should give back
        RLWE(M * 1) = RLWE(M).
        """
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"gp-identity-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # RLev encrypting the identity (constant 1)
        identity = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, q)
        rlev_sampler = DeterministicSampler(b"gp-identity-rlev")
        rlev = encrypt_rlev(identity, sk, rlev_sampler, n, q, base, depth)

        # Encoded message M as plaintext for gadget product
        msg_coeffs = [1, 1, 0, 1] + [0] * (n - 4)
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded_msg = encode(msg, q, p)

        # gadget_product(encoded_M, RLev(1)) should give RLWE(encoded_M * 1)
        result = gadget_product(encoded_msg, rlev, base, depth)
        decrypted = decrypt(result, sk, q, p)
        assert decrypted == msg


# ---------------------------------------------------------------------------
# TestExternalProduct
# ---------------------------------------------------------------------------


class TestExternalProduct:
    """Tests for external product: RGSW x RLWE -> RLWE."""

    # Parameters: n=64, q=65537, p=2, base=4, depth=3

    def test_external_product_correctness(self) -> None:
        """RGSW(1) * RLWE(M) decrypts to 1*M = M."""
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"ep-correct-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # RGSW of bit b=1
        bit_one = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, q)
        rgsw_sampler = DeterministicSampler(b"ep-correct-rgsw")
        rgsw = encrypt_rgsw(bit_one, sk, rgsw_sampler, n, q, base, depth)

        # RLWE of message M
        msg_coeffs = [1, 0, 1, 1] + [0] * (n - 4)
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded_msg = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"ep-correct-enc")
        rlwe = encrypt(encoded_msg, sk, enc_sampler, n, q)

        # External product: RGSW(1) * RLWE(M) should decrypt to M
        result = external_product(rgsw, rlwe, base, depth)
        decrypted = decrypt(result, sk, q, p)
        assert decrypted == msg

    def test_external_product_zero_bit(self) -> None:
        """RGSW(0) * RLWE(M) decrypts to 0."""
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"ep-zero-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # RGSW of bit b=0
        bit_zero = PolynomialRing.zero(n, q)
        rgsw_sampler = DeterministicSampler(b"ep-zero-rgsw")
        rgsw = encrypt_rgsw(bit_zero, sk, rgsw_sampler, n, q, base, depth)

        # RLWE of non-zero message M
        msg_coeffs = [1, 1, 1, 1] + [0] * (n - 4)
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded_msg = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"ep-zero-enc")
        rlwe = encrypt(encoded_msg, sk, enc_sampler, n, q)

        # External product: RGSW(0) * RLWE(M) should decrypt to 0
        result = external_product(rgsw, rlwe, base, depth)
        decrypted = decrypt(result, sk, q, p)
        zero_msg = PolynomialRing.zero(n, p)
        assert decrypted == zero_msg

    def test_external_product_with_polynomial(self) -> None:
        """RGSW(M1) * RLWE(M2) decrypts to M1*M2 mod p."""
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"ep-poly-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # M1: small polynomial for RGSW (must be in R_{n,q})
        # Use constant 1 + X for a simple polynomial product test
        m1 = PolynomialRing.from_coefficients([1, 1] + [0] * (n - 2), n, q)
        rgsw_sampler = DeterministicSampler(b"ep-poly-rgsw")
        rgsw = encrypt_rgsw(m1, sk, rgsw_sampler, n, q, base, depth)

        # M2: message encoded for RLWE
        # Use constant 1 so product is just m1
        msg2_coeffs = [1] + [0] * (n - 1)
        msg2 = PolynomialRing.from_coefficients(msg2_coeffs, n, p)
        encoded_msg2 = encode(msg2, q, p)
        enc_sampler = DeterministicSampler(b"ep-poly-enc")
        rlwe = encrypt(encoded_msg2, sk, enc_sampler, n, q)

        # External product: RGSW(1+X) * RLWE(Enc(1)) should give RLWE((1+X)*Delta)
        # Decrypt: m1 * m2 mod p in plaintext space
        result = external_product(rgsw, rlwe, base, depth)
        decrypted = decrypt(result, sk, q, p)

        # Expected: (1+X) * 1 = (1+X) mod p
        expected_coeffs = [1, 1] + [0] * (n - 2)
        expected = PolynomialRing.from_coefficients(expected_coeffs, n, p)
        assert decrypted == expected


# ---------------------------------------------------------------------------
# TestKeySwitch
# ---------------------------------------------------------------------------


class TestKeySwitch:
    """Tests for key switching: convert ciphertext between keys.

    Uses p=16, base=8, depth=6 for sufficient noise budget.
    Key switching with ternary keys adds noise proportional to
    n * B/2 * depth, so we need larger gadget depth to keep
    decomposition error small enough.
    """

    # Parameters: n=64, q=65537, p=16, base=8, depth=6
    # Higher depth reduces gadget approximation error

    def test_key_switch_correctness(self) -> None:
        """Key-switched ciphertext decrypts correctly under new key."""
        n, q, p = 64, 65537, 16
        base, depth = 8, 6

        # Generate two keys
        key_sampler1 = DeterministicSampler(b"ks-correct-key1")
        sk1 = keygen(key_sampler1, n, q, "ternary")
        key_sampler2 = DeterministicSampler(b"ks-correct-key2")
        sk2 = keygen(key_sampler2, n, q, "ternary")

        # Create key-switching key: ksk = RLev_{sk2}(sk1.poly)
        ksk_sampler = DeterministicSampler(b"ks-correct-ksk")
        ksk = encrypt_rlev(sk1.poly, sk2, ksk_sampler, n, q, base, depth)

        # Encrypt message under sk1
        msg_coeffs = [i % p for i in range(n)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"ks-correct-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n, q)

        # Key switch to sk2
        ct_switched = key_switch(ct, ksk, base, depth)

        # Decrypt under sk2 should recover original plaintext
        decrypted = decrypt(ct_switched, sk2, q, p)
        assert decrypted == msg

    def test_key_switch_different_keys(self) -> None:
        """Decryption under original key fails after key switch."""
        n, q, p = 64, 65537, 16
        base, depth = 8, 6

        # Generate two keys
        key_sampler1 = DeterministicSampler(b"ks-diff-key1")
        sk1 = keygen(key_sampler1, n, q, "ternary")
        key_sampler2 = DeterministicSampler(b"ks-diff-key2")
        sk2 = keygen(key_sampler2, n, q, "ternary")

        # Create key-switching key
        ksk_sampler = DeterministicSampler(b"ks-diff-ksk")
        ksk = encrypt_rlev(sk1.poly, sk2, ksk_sampler, n, q, base, depth)

        # Encrypt non-zero message under sk1
        msg_coeffs = [1] * n
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"ks-diff-enc")
        ct = encrypt(encoded, sk1, enc_sampler, n, q)

        # Key switch to sk2
        ct_switched = key_switch(ct, ksk, base, depth)

        # Decrypt under sk1 (wrong key) should NOT give original message
        decrypted_wrong = decrypt(ct_switched, sk1, q, p)
        assert decrypted_wrong != msg


# ---------------------------------------------------------------------------
# TestMeasureNoise
# ---------------------------------------------------------------------------


class TestMeasureNoise:
    """Tests for noise measurement helper."""

    def test_noise_below_budget(self) -> None:
        """Fresh ciphertext of zero message has noise below log2(q/(2p)).

        measure_noise returns log2(max |B - A*S|). For a zero message
        (Delta*0 = 0), B - A*S = E (the error), so this measures raw
        error which should be well below the decryption budget.
        """
        n, q, p = 64, 65537, 16
        key_sampler = DeterministicSampler(b"noise-budget-key")
        sk = keygen(key_sampler, n, q, "ternary")
        # Use zero message so B - A*S = E (pure error, no message contribution)
        msg = PolynomialRing.zero(n, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"noise-budget-enc")
        ct = encrypt(encoded, sk, enc_sampler, n, q)

        noise = measure_noise(ct, sk)
        # Noise budget: log2(q / (2*p)) = log2(65537 / 32) ~ 11.0
        # Fresh ternary error has max abs coeff ~1, so noise should be ~0
        budget = math.log2(q / (2 * p))
        assert noise < budget, (
            f"Noise {noise:.2f} exceeds budget {budget:.2f}"
        )

    def test_noise_increases_after_product(self) -> None:
        """Noise increases after external product operation.

        Uses zero message so measure_noise reflects pure error only
        (B - A*S = E without Delta*M contribution). After external
        product with RGSW(1), the noise grows due to gadget
        decomposition error accumulation.
        """
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        key_sampler = DeterministicSampler(b"noise-grow-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # Fresh RLWE encryption of zero message (pure error)
        msg = PolynomialRing.zero(n, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"noise-grow-enc")
        ct = encrypt(encoded, sk, enc_sampler, n, q)
        noise_before = measure_noise(ct, sk)

        # RGSW encryption of identity (1)
        identity = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, q)
        rgsw_sampler = DeterministicSampler(b"noise-grow-rgsw")
        rgsw = encrypt_rgsw(identity, sk, rgsw_sampler, n, q, base, depth)

        # External product: RGSW(1) * RLWE(0) = RLWE(0) with more noise
        result_ct = external_product(rgsw, ct, base, depth)

        noise_after = measure_noise(result_ct, sk)
        assert noise_after > noise_before, (
            f"Noise did not increase: before={noise_before:.2f}, "
            f"after={noise_after:.2f}"
        )

    def test_noiseless_ciphertext(self) -> None:
        """Noiseless ciphertext (zero noise) returns -inf."""
        n, q = 64, 65537
        key_sampler = DeterministicSampler(b"noise-zero-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # Manually create a noiseless ciphertext: body = mask * sk (no error)
        mask = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = RLWECiphertext(mask=mask, body=body)

        noise = measure_noise(ct, sk)
        assert noise == float("-inf")
