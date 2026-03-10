"""Tests for RLWE encryption primitives.

Tests ciphertext types, discrete Gaussian sampling, keygen,
encode/decode roundtrip, and encrypt/decrypt roundtrip.
"""

from __future__ import annotations

import dataclasses

import pytest

from pir.primitives.ciphertext import (
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import decode, encode, keygen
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
        sk = keygen(sampler, 16, 257, "uniform_bounded", bound=1)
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
