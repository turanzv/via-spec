"""Tests for modulus switching primitives.

Tests _round_scale helper, symmetric and asymmetric mod_switch,
ModSwitchedCiphertext type validation, and RingSwitchKey type validation.
"""

from __future__ import annotations

import dataclasses

import pytest

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RingSwitchKey,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.modswitch import _round_scale, mod_switch
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import decrypt, encode, encrypt, keygen
from pir.primitives.sampling import DeterministicSampler


# ---------------------------------------------------------------------------
# TestRoundScale
# ---------------------------------------------------------------------------


class TestRoundScale:
    """Tests for the _round_scale helper function."""

    def test_identity(self) -> None:
        """_round_scale(c, q, q) == c for any coefficient c."""
        for c in [0, 1, 50, 99, 100]:
            assert _round_scale(c, 100, 100) == c

    def test_known_values(self) -> None:
        """_round_scale produces correct nearest-integer results."""
        # 50 * 10 / 100 = 5.0 -> 5
        assert _round_scale(50, 100, 10) == 5
        # 33 * 10 / 100 = 3.3 -> nearest is 3
        assert _round_scale(33, 100, 10) == 3
        # 35 * 10 / 100 = 3.5 -> rounds to 4 (nearest-integer with +q_src//2)
        assert _round_scale(35, 100, 10) == 4
        # 0 stays 0
        assert _round_scale(0, 100, 10) == 0

    def test_integer_only(self) -> None:
        """_round_scale works with large moduli (2**75) using integer-only arithmetic."""
        q_src = 2**75
        q_dst = 2**50
        c = 2**74  # Large coefficient
        result = _round_scale(c, q_src, q_dst)
        # c * q_dst / q_src = 2^74 * 2^50 / 2^75 = 2^49
        assert result == 2**49
        # Verify the result is an int (not float)
        assert isinstance(result, int)


# ---------------------------------------------------------------------------
# TestModSwitch
# ---------------------------------------------------------------------------


class TestModSwitch:
    """Tests for the mod_switch function."""

    def test_symmetric_correctness(self) -> None:
        """Symmetric mod_switch: decrypt under reduced key recovers plaintext."""
        n, q_src, q_dst, p = 64, 65537, 4096, 16

        # Generate key at q_src
        key_sampler = DeterministicSampler(b"ms-correct-key")
        sk_src = keygen(key_sampler, n, q_src, "ternary")

        # Encrypt message at q_src
        msg_coeffs = [i % p for i in range(n)]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q_src, p)
        enc_sampler = DeterministicSampler(b"ms-correct-enc")
        ct = encrypt(encoded, sk_src, enc_sampler, n, q_src)

        # Modulus switch to q_dst
        ct_switched = mod_switch(ct, q_dst)

        # Decrypt at q_dst with key reduced to q_dst.
        # Key coefficients must be centered before reducing to new modulus:
        # a coefficient c in [0, q_src) represents c if c <= q_src//2,
        # or c - q_src if c > q_src//2.
        sk_coeffs_centered = [
            c if c <= q_src // 2 else c - q_src
            for c in sk_src.poly.coefficients
        ]
        sk_dst = SecretKey(
            poly=PolynomialRing.from_coefficients(
                sk_coeffs_centered, n, q_dst
            )
        )
        decrypted = decrypt(ct_switched, sk_dst, q_dst, p)
        assert decrypted == msg

    def test_symmetric_zero(self) -> None:
        """Symmetric mod_switch of encryption of zero decrypts to zero."""
        n, q_src, q_dst, p = 64, 65537, 4096, 16

        key_sampler = DeterministicSampler(b"ms-zero-key")
        sk_src = keygen(key_sampler, n, q_src, "ternary")

        # Encrypt zero
        zero_msg = PolynomialRing.zero(n, p)
        encoded = encode(zero_msg, q_src, p)
        enc_sampler = DeterministicSampler(b"ms-zero-enc")
        ct = encrypt(encoded, sk_src, enc_sampler, n, q_src)

        # Modulus switch
        ct_switched = mod_switch(ct, q_dst)

        # Decrypt with centered key coefficients
        sk_coeffs_centered = [
            c if c <= q_src // 2 else c - q_src
            for c in sk_src.poly.coefficients
        ]
        sk_dst = SecretKey(
            poly=PolynomialRing.from_coefficients(
                sk_coeffs_centered, n, q_dst
            )
        )
        decrypted = decrypt(ct_switched, sk_dst, q_dst, p)
        assert decrypted == zero_msg

    def test_returns_rlwe(self) -> None:
        """Symmetric mod_switch returns RLWECiphertext (not ModSwitchedCiphertext)."""
        n, q_src, q_dst = 64, 65537, 4096

        key_sampler = DeterministicSampler(b"ms-type-key")
        sk = keygen(key_sampler, n, q_src, "ternary")

        msg = PolynomialRing.zero(n, q_src)
        enc_sampler = DeterministicSampler(b"ms-type-enc")
        ct = encrypt(msg, sk, enc_sampler, n, q_src)

        result = mod_switch(ct, q_dst)
        assert isinstance(result, RLWECiphertext)
        assert not isinstance(result, ModSwitchedCiphertext)

    def test_asymmetric_returns_modswitched(self) -> None:
        """Asymmetric mod_switch returns ModSwitchedCiphertext."""
        n, q_src, q_dst, q_dst_body = 64, 65537, 4096, 2048

        key_sampler = DeterministicSampler(b"ms-asym-key")
        sk = keygen(key_sampler, n, q_src, "ternary")

        msg = PolynomialRing.zero(n, q_src)
        enc_sampler = DeterministicSampler(b"ms-asym-enc")
        ct = encrypt(msg, sk, enc_sampler, n, q_src)

        result = mod_switch(ct, q_dst, q_dst_body)
        assert isinstance(result, ModSwitchedCiphertext)

    def test_asymmetric_different_moduli(self) -> None:
        """Asymmetric result has different moduli on mask and body."""
        n, q_src, q_dst, q_dst_body = 64, 65537, 4096, 2048

        key_sampler = DeterministicSampler(b"ms-moduli-key")
        sk = keygen(key_sampler, n, q_src, "ternary")

        msg = PolynomialRing.zero(n, q_src)
        enc_sampler = DeterministicSampler(b"ms-moduli-enc")
        ct = encrypt(msg, sk, enc_sampler, n, q_src)

        result = mod_switch(ct, q_dst, q_dst_body)
        assert isinstance(result, ModSwitchedCiphertext)
        assert result.mask.modulus == q_dst
        assert result.body.modulus == q_dst_body


# ---------------------------------------------------------------------------
# TestModSwitchedCiphertext
# ---------------------------------------------------------------------------


class TestModSwitchedCiphertext:
    """Tests for the ModSwitchedCiphertext frozen dataclass."""

    def test_validates_degree(self) -> None:
        """Raises ValueError when mask.degree != body.degree."""
        mask = PolynomialRing.from_coefficients([1, 2], 4, 17)
        body = PolynomialRing.from_coefficients([3, 4, 5, 6, 7, 8, 9, 10], 8, 17)
        with pytest.raises(ValueError, match="same degree"):
            ModSwitchedCiphertext(mask=mask, body=body)

    def test_allows_different_moduli(self) -> None:
        """Does NOT raise when mask.modulus != body.modulus."""
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 31)
        # Should not raise
        ct = ModSwitchedCiphertext(mask=mask, body=body)
        assert ct.mask.modulus == 17
        assert ct.body.modulus == 31

    def test_frozen(self) -> None:
        """Assignment raises FrozenInstanceError."""
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], 4, 31)
        ct = ModSwitchedCiphertext(mask=mask, body=body)
        with pytest.raises(dataclasses.FrozenInstanceError):
            ct.mask = mask  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TestRingSwitchKey
# ---------------------------------------------------------------------------


class TestRingSwitchKey:
    """Tests for the RingSwitchKey frozen dataclass."""

    def test_validates_sample_count(self) -> None:
        """Raises ValueError when len(samples) != source_degree // target_degree."""
        # source=64, target=16 -> need 4 samples, provide 2
        n, q = 16, 17
        mask = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct,))
        # Only 2 samples but need 4
        with pytest.raises(ValueError, match="Expected 4 samples"):
            RingSwitchKey(
                samples=(rlev, rlev),
                source_degree=64,
                target_degree=16,
            )

    def test_frozen(self) -> None:
        """Assignment raises FrozenInstanceError."""
        n, q = 16, 17
        mask = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct,))
        rsk = RingSwitchKey(
            samples=(rlev, rlev, rlev, rlev),
            source_degree=64,
            target_degree=16,
        )
        with pytest.raises(dataclasses.FrozenInstanceError):
            rsk.samples = ()  # type: ignore[misc]

    def test_valid_construction(self) -> None:
        """Accepts correct sample count (4 samples for n1=64, n2=16)."""
        n, q = 16, 17
        mask = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        rlev = RLevCiphertext(samples=(ct,))
        rsk = RingSwitchKey(
            samples=(rlev, rlev, rlev, rlev),
            source_degree=64,
            target_degree=16,
        )
        assert len(rsk.samples) == 4
        assert rsk.source_degree == 64
        assert rsk.target_degree == 16
