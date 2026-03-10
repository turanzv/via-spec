"""Tests for MLWE ciphertext types and operations.

Tests CONV-01 (MLWECiphertext/LWEToRLWEKey type construction and validation)
and CONV-02 (MLWE embedding correctness, type conversions, LWE encrypt/decrypt).
"""

from __future__ import annotations

import dataclasses
import math

import pytest

from pir.primitives.ciphertext import (
    MLWECiphertext,
    LWEToRLWEKey,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.mlwe import (
    decrypt_lwe,
    embed_mlwe,
    encrypt_lwe,
    mlwe_to_rlwe,
    rlwe_to_mlwe,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed_at
from pir.primitives.rlwe import (
    decode,
    decrypt,
    encode,
    encrypt,
    keygen,
)
from pir.primitives.sampling import DeterministicSampler


# ---------------------------------------------------------------------------
# TestMLWECiphertextType (CONV-01)
# ---------------------------------------------------------------------------


class TestMLWECiphertextType:
    """Tests for MLWECiphertext frozen dataclass construction and validation."""

    def test_construction_rank2(self) -> None:
        """MLWECiphertext with rank 2 stores masks and body correctly."""
        n, q = 4, 17
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        m1 = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        body = PolynomialRing.from_coefficients([9, 10, 11, 12], n, q)
        ct = MLWECiphertext(masks=(m0, m1), body=body)
        assert ct.masks == (m0, m1)
        assert ct.body == body

    def test_rank_property(self) -> None:
        """rank equals len(masks)."""
        n, q = 4, 17
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        m1 = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        m2 = PolynomialRing.from_coefficients([9, 10, 11, 12], n, q)
        body = PolynomialRing.from_coefficients([0, 0, 0, 0], n, q)
        ct = MLWECiphertext(masks=(m0, m1, m2), body=body)
        assert ct.rank == 3

    def test_degree_property(self) -> None:
        """degree equals body.degree."""
        n, q = 8, 97
        m0 = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = MLWECiphertext(masks=(m0,), body=body)
        assert ct.degree == n

    def test_modulus_property(self) -> None:
        """modulus equals body.modulus."""
        n, q = 4, 97
        m0 = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = MLWECiphertext(masks=(m0,), body=body)
        assert ct.modulus == q

    def test_empty_masks_raises(self) -> None:
        """Empty masks tuple raises ValueError."""
        n, q = 4, 17
        body = PolynomialRing.zero(n, q)
        with pytest.raises(ValueError, match="empty"):
            MLWECiphertext(masks=(), body=body)

    def test_mismatched_degree_raises(self) -> None:
        """Masks with different degree than body raises ValueError."""
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        body = PolynomialRing.from_coefficients([1, 2, 3, 4, 5, 6, 7, 8], 8, 17)
        with pytest.raises(ValueError, match="degree"):
            MLWECiphertext(masks=(m0,), body=body)

    def test_mismatched_modulus_raises(self) -> None:
        """Masks with different modulus than body raises ValueError."""
        n = 4
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], n, 17)
        body = PolynomialRing.from_coefficients([1, 2, 3, 4], n, 97)
        with pytest.raises(ValueError, match="modulus"):
            MLWECiphertext(masks=(m0,), body=body)

    def test_mismatched_degree_between_masks_raises(self) -> None:
        """Two masks with different degrees raises ValueError."""
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        m1 = PolynomialRing.from_coefficients([1, 2, 3, 4, 5, 6, 7, 8], 8, 17)
        body = PolynomialRing.from_coefficients([1, 2, 3, 4], 4, 17)
        with pytest.raises(ValueError, match="degree"):
            MLWECiphertext(masks=(m0, m1), body=body)

    def test_frozen_immutability(self) -> None:
        """MLWECiphertext is frozen -- cannot set attributes."""
        n, q = 4, 17
        m0 = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = MLWECiphertext(masks=(m0,), body=body)
        with pytest.raises(dataclasses.FrozenInstanceError):
            ct.body = body  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TestLWEToRLWEKeyType (CONV-01)
# ---------------------------------------------------------------------------


class TestLWEToRLWEKeyType:
    """Tests for LWEToRLWEKey frozen dataclass construction and validation."""

    def _make_rlev(self, n: int, q: int) -> RLevCiphertext:
        """Create a dummy RLevCiphertext for testing."""
        mask = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        ct = RLWECiphertext(mask=mask, body=body)
        return RLevCiphertext(samples=(ct,))

    def test_construction_target_degree_8(self) -> None:
        """LWEToRLWEKey with target_degree=8 needs 2*log2(8)=6 step_keys."""
        n, q = 8, 65537
        step_keys = tuple(self._make_rlev(n, q) for _ in range(6))
        key = LWEToRLWEKey(step_keys=step_keys, target_degree=8)
        assert key.step_keys == step_keys
        assert key.target_degree == 8

    def test_wrong_step_keys_count_raises(self) -> None:
        """Wrong number of step_keys raises ValueError."""
        n, q = 8, 65537
        # target_degree=8 needs 6 step_keys, providing 4 should fail
        step_keys = tuple(self._make_rlev(n, q) for _ in range(4))
        with pytest.raises(ValueError):
            LWEToRLWEKey(step_keys=step_keys, target_degree=8)

    def test_target_degree_4_needs_4_keys(self) -> None:
        """LWEToRLWEKey with target_degree=4 needs 2*log2(4)=4 step_keys."""
        n, q = 4, 65537
        step_keys = tuple(self._make_rlev(n, q) for _ in range(4))
        key = LWEToRLWEKey(step_keys=step_keys, target_degree=4)
        assert len(key.step_keys) == 4

    def test_frozen_immutability(self) -> None:
        """LWEToRLWEKey is frozen -- cannot set attributes."""
        n, q = 8, 65537
        step_keys = tuple(self._make_rlev(n, q) for _ in range(6))
        key = LWEToRLWEKey(step_keys=step_keys, target_degree=8)
        with pytest.raises(dataclasses.FrozenInstanceError):
            key.target_degree = 4  # type: ignore[misc]


# ---------------------------------------------------------------------------
# TestTypeConversions (CONV-02)
# ---------------------------------------------------------------------------


class TestTypeConversions:
    """Tests for rlwe_to_mlwe and mlwe_to_rlwe conversion helpers."""

    def test_rlwe_to_mlwe_produces_rank1(self) -> None:
        """rlwe_to_mlwe wraps RLWE as rank-1 MLWE."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        rlwe = RLWECiphertext(mask=mask, body=body)

        mlwe = rlwe_to_mlwe(rlwe)

        assert isinstance(mlwe, MLWECiphertext)
        assert mlwe.rank == 1
        assert mlwe.masks == (mask,)
        assert mlwe.body == body

    def test_mlwe_to_rlwe_recovers_original(self) -> None:
        """mlwe_to_rlwe on rank-1 MLWE recovers the original RLWE."""
        n, q = 4, 17
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        body = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        rlwe_orig = RLWECiphertext(mask=mask, body=body)

        mlwe = rlwe_to_mlwe(rlwe_orig)
        rlwe_recovered = mlwe_to_rlwe(mlwe)

        assert isinstance(rlwe_recovered, RLWECiphertext)
        assert rlwe_recovered.mask == mask
        assert rlwe_recovered.body == body

    def test_mlwe_to_rlwe_rank_gt1_raises(self) -> None:
        """mlwe_to_rlwe on rank > 1 raises ValueError."""
        n, q = 4, 17
        m0 = PolynomialRing.zero(n, q)
        m1 = PolynomialRing.zero(n, q)
        body = PolynomialRing.zero(n, q)
        mlwe = MLWECiphertext(masks=(m0, m1), body=body)

        with pytest.raises(ValueError, match="rank"):
            mlwe_to_rlwe(mlwe)

    def test_roundtrip_rlwe_mlwe_rlwe(self) -> None:
        """RLWE -> MLWE -> RLWE roundtrip preserves ciphertext."""
        n, q = 8, 65537
        mask = PolynomialRing.from_coefficients([1, 2, 3, 4, 5, 6, 7, 8], n, q)
        body = PolynomialRing.from_coefficients([9, 10, 11, 12, 13, 14, 15, 16], n, q)
        rlwe_orig = RLWECiphertext(mask=mask, body=body)

        rlwe_back = mlwe_to_rlwe(rlwe_to_mlwe(rlwe_orig))
        assert rlwe_back.mask == rlwe_orig.mask
        assert rlwe_back.body == rlwe_orig.body


# ---------------------------------------------------------------------------
# TestEmbedMLWE (CONV-02)
# ---------------------------------------------------------------------------


class TestEmbedMLWE:
    """Tests for embed_mlwe: embedding (m,n)-MLWE into (m,nd)-MLWE."""

    def test_embed_doubles_dimension(self) -> None:
        """embed_mlwe with d=2 doubles degree of all components."""
        n, q = 4, 65537
        m0 = PolynomialRing.from_coefficients([1, 2, 3, 4], n, q)
        m1 = PolynomialRing.from_coefficients([5, 6, 7, 8], n, q)
        body = PolynomialRing.from_coefficients([9, 10, 11, 12], n, q)
        ct = MLWECiphertext(masks=(m0, m1), body=body)

        embedded = embed_mlwe(ct, 2)

        assert embedded.degree == n * 2
        assert embedded.rank == ct.rank  # rank preserved

    def test_embed_preserves_rank(self) -> None:
        """embed_mlwe preserves the number of masks (rank)."""
        n, q = 4, 65537
        masks = tuple(PolynomialRing.zero(n, q) for _ in range(3))
        body = PolynomialRing.zero(n, q)
        ct = MLWECiphertext(masks=masks, body=body)

        embedded = embed_mlwe(ct, 2)
        assert embedded.rank == 3

    def test_embed_correctness_decrypt(self) -> None:
        """Encrypt RLWE, convert to MLWE, embed, convert back -- decrypt recovers embedded message."""
        n, q, p = 4, 65537, 16
        d = 2
        target_n = n * d  # 8

        # Generate key in R_{n,q}
        key_sampler = DeterministicSampler(b"embed-mlwe-key")
        sk = keygen(key_sampler, n, q, "ternary")

        # Encrypt a message under the original key
        msg_coeffs = [1, 3, 5, 7]
        msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
        encoded = encode(msg, q, p)
        enc_sampler = DeterministicSampler(b"embed-mlwe-enc")
        rlwe_ct = encrypt(encoded, sk, enc_sampler, n, q)

        # Convert to MLWE and embed with d=2
        mlwe_ct = rlwe_to_mlwe(rlwe_ct)
        embedded_ct = embed_mlwe(mlwe_ct, d)

        # Create the embedded secret key: embed_at(sk.poly, 0, d, target_n)
        embedded_sk_poly = embed_at(sk.poly, 0, d, target_n)
        embedded_sk = SecretKey(poly=embedded_sk_poly)

        # Convert back to RLWE
        rlwe_embedded = mlwe_to_rlwe(embedded_ct)

        # Decrypt under embedded key
        decrypted = decrypt(rlwe_embedded, embedded_sk, q, p)

        # The message should be iota_0(original message)
        expected_msg = embed_at(msg, 0, d, target_n)
        # Compare as embedded message in R_{target_n, p}
        expected_in_p = PolynomialRing.from_coefficients(
            expected_msg.coefficients, target_n, p
        )
        assert decrypted == expected_in_p


# ---------------------------------------------------------------------------
# TestLWEEncryptDecrypt (CONV-02)
# ---------------------------------------------------------------------------


class TestLWEEncryptDecrypt:
    """Tests for encrypt_lwe and decrypt_lwe helpers."""

    def test_encrypt_lwe_produces_correct_rank(self) -> None:
        """encrypt_lwe produces (n,1)-MLWE where n is the key degree."""
        n, q, p = 8, 65537, 16
        key_sampler = DeterministicSampler(b"lwe-enc-rank-key")
        sk = keygen(key_sampler, n, q, "ternary")
        enc_sampler = DeterministicSampler(b"lwe-enc-rank-enc")

        ct = encrypt_lwe(3, sk, enc_sampler, q, p)

        assert isinstance(ct, MLWECiphertext)
        assert ct.rank == n
        assert ct.degree == 1

    def test_encrypt_lwe_degree1_components(self) -> None:
        """All masks and body are degree-1 PolynomialRing elements."""
        n, q, p = 8, 65537, 16
        key_sampler = DeterministicSampler(b"lwe-enc-deg-key")
        sk = keygen(key_sampler, n, q, "ternary")
        enc_sampler = DeterministicSampler(b"lwe-enc-deg-enc")

        ct = encrypt_lwe(5, sk, enc_sampler, q, p)

        for mask in ct.masks:
            assert mask.degree == 1
        assert ct.body.degree == 1

    def test_decrypt_lwe_roundtrip(self) -> None:
        """encrypt_lwe then decrypt_lwe recovers the original scalar."""
        n, q, p = 8, 65537, 16
        key_sampler = DeterministicSampler(b"lwe-roundtrip-key")
        sk = keygen(key_sampler, n, q, "ternary")
        enc_sampler = DeterministicSampler(b"lwe-roundtrip-enc")

        for message in range(p):
            enc_sampler_i = DeterministicSampler(f"lwe-roundtrip-{message}".encode())
            ct = encrypt_lwe(message, sk, enc_sampler_i, q, p)
            recovered = decrypt_lwe(ct, sk, q, p)
            assert recovered == message, f"Failed for message={message}"

    def test_decrypt_lwe_returns_int(self) -> None:
        """decrypt_lwe returns an integer, not a polynomial."""
        n, q, p = 8, 65537, 16
        key_sampler = DeterministicSampler(b"lwe-int-key")
        sk = keygen(key_sampler, n, q, "ternary")
        enc_sampler = DeterministicSampler(b"lwe-int-enc")

        ct = encrypt_lwe(7, sk, enc_sampler, q, p)
        result = decrypt_lwe(ct, sk, q, p)
        assert isinstance(result, int)

    def test_encrypt_lwe_zero_message(self) -> None:
        """encrypt_lwe/decrypt_lwe roundtrip works for message=0."""
        n, q, p = 8, 65537, 16
        key_sampler = DeterministicSampler(b"lwe-zero-key")
        sk = keygen(key_sampler, n, q, "ternary")
        enc_sampler = DeterministicSampler(b"lwe-zero-enc")

        ct = encrypt_lwe(0, sk, enc_sampler, q, p)
        recovered = decrypt_lwe(ct, sk, q, p)
        assert recovered == 0
