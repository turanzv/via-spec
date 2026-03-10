"""Tests for query compression (QueryComp, QueryDecomp).

Tests: VIA Section 4.2, Figure 6 -- query compression and decompression.

Covers:
    - decompose_index: flat index to (alpha, beta, gamma) decomposition
    - query_comp_setup: key generation produces valid QueryCompressionKey
    - query_comp: compressed query has correct number of LWE ciphertexts
    - query_decomp: decompressed query has correctly-sized RGSW groups
    - Full roundtrip: compress -> decompress -> cmux verification
"""

from __future__ import annotations

import math

from pir.primitives.ciphertext import (
    DecompressedQuery,
    QueryCompressionKey,
    RGSWCiphertext,
)
from pir.primitives.gates import cmux
from pir.primitives.query_comp import (
    decompose_index,
    query_comp,
    query_comp_setup,
    query_decomp,
)
from pir.primitives.ring import PolynomialRing
from pir.primitives.rlwe import decrypt, encode, encrypt, keygen
from pir.primitives.sampling import DeterministicSampler


class TestDecomposeIndex:
    """Test decompose_index for various inputs."""

    def test_basic(self) -> None:
        """decompose_index(5, 2, 4, 8) == (1, 1, 0)."""
        assert decompose_index(5, 2, 4, 8) == (1, 1, 0)

    def test_with_gamma(self) -> None:
        """decompose_index(8, 2, 4, 8) == (0, 0, 1)."""
        assert decompose_index(8, 2, 4, 8) == (0, 0, 1)

    def test_zero(self) -> None:
        """decompose_index(0, 2, 4, 8) == (0, 0, 0)."""
        assert decompose_index(0, 2, 4, 8) == (0, 0, 0)

    def test_max(self) -> None:
        """decompose_index(15, 2, 4, 8) == (1, 3, 1)."""
        assert decompose_index(15, 2, 4, 8) == (1, 3, 1)


class TestQueryCompSetup:
    """Test query_comp_setup produces valid key material."""

    def test_returns_valid_key(self) -> None:
        """Setup returns QueryCompressionKey with correct structure."""
        n = 8
        q = 65537
        base_conv = 8
        depth_conv = 6
        ck_base = 2
        ck_depth = 16

        sampler = DeterministicSampler(b"test_qc_setup")
        sk = keygen(sampler, n, q, "ternary")
        comp_key = query_comp_setup(
            sk, sampler, n, q, base_conv, depth_conv, ck_base, ck_depth
        )

        assert isinstance(comp_key, QueryCompressionKey)
        assert comp_key.lwe_to_rlwe_key.target_degree == n
        assert comp_key.rlwe_to_rgsw_key.depth == ck_depth


class TestQueryComp:
    """Test query_comp produces correct number of LWE ciphertexts."""

    def test_ciphertext_count(self) -> None:
        """For I=2, J=2, n1=8, n2=4: 3 bits * 6 levels = 18 LWE cts."""
        n = 8
        q = 65537
        base = 8
        depth = 6
        I, J, n1, n2 = 2, 2, 8, 4

        sampler = DeterministicSampler(b"test_qc_count")
        sk = keygen(sampler, n, q, "ternary")
        result = query_comp(3, sk, sampler, I, J, n1, n2, q, base, depth)

        # num_bits = log2(2) + log2(2) + log2(8/4) = 1 + 1 + 1 = 3
        # total LWE = 3 * 6 = 18
        assert len(result) == 18

    def test_all_lwe(self) -> None:
        """All returned ciphertexts have degree=1 and rank=n."""
        n = 8
        q = 65537
        base = 8
        depth = 6
        I, J, n1, n2 = 2, 2, 8, 4

        sampler = DeterministicSampler(b"test_qc_lwe")
        sk = keygen(sampler, n, q, "ternary")
        result = query_comp(3, sk, sampler, I, J, n1, n2, q, base, depth)

        for ct in result:
            assert ct.degree == 1
            assert ct.rank == n


class TestQueryDecomp:
    """Test query_decomp output structure."""

    def test_output_structure(self) -> None:
        """After decomp, RGSW groups have correct sizes."""
        n = 8
        q = 65537
        base = 4
        depth = 3
        base_conv = 8
        depth_conv = 6
        ck_base = 2
        ck_depth = 16
        I, J, n1, n2 = 2, 2, 8, 4

        sampler = DeterministicSampler(b"test_qd_struct")
        sk = keygen(sampler, n, q, "ternary")

        comp_key = query_comp_setup(
            sk, sampler, n, q, base_conv, depth_conv, ck_base, ck_depth
        )
        compressed = query_comp(
            3, sk, sampler, I, J, n1, n2, q, base, depth
        )
        decompressed = query_decomp(
            compressed, comp_key, I, J, n1, n2,
            q, base, depth, base_conv, depth_conv, ck_base, ck_depth,
        )

        assert isinstance(decompressed, DecompressedQuery)
        assert len(decompressed.dmux_bits) == int(math.ceil(math.log2(I)))
        assert len(decompressed.cmux_bits) == int(math.ceil(math.log2(J)))
        assert len(decompressed.crot_bits) == int(math.ceil(math.log2(n1 // n2)))


class TestQueryCompRoundtrip:
    """Full roundtrip test: compress -> decompress -> cmux verification."""

    def test_roundtrip_recovers_correct_bits(self) -> None:
        """Verify each decompressed RGSW bit matches expected via cmux."""
        n = 8
        q = 65537
        p = 2
        base = 4
        depth = 3
        base_conv = 8
        depth_conv = 6
        ck_base = 2
        ck_depth = 16
        I, J, n1, n2 = 2, 2, 8, 4

        sampler = DeterministicSampler(b"test_roundtrip")
        sk = keygen(sampler, n, q, "ternary")

        # Setup
        comp_key = query_comp_setup(
            sk, sampler, n, q, base_conv, depth_conv, ck_base, ck_depth
        )

        # Compress index 3 -> alpha=1, beta=1, gamma=0
        index = 3
        compressed = query_comp(
            index, sk, sampler, I, J, n1, n2, q, base, depth
        )

        # Decompress
        decompressed = query_decomp(
            compressed, comp_key, I, J, n1, n2,
            q, base, depth, base_conv, depth_conv, ck_base, ck_depth,
        )

        # Expected bits:
        # alpha=1, DMux MSB-first (1 bit): [1]
        # beta=1, CMux LSB-first (1 bit): [1]
        # gamma=0, CRot LSB-first (1 bit): [0]
        expected_bits = [1, 1, 0]

        # Verify each RGSW bit via cmux:
        # Encrypt RLWE(0) and RLWE(1), cmux(rgsw_bit, ct0, ct1) should
        # decrypt to the expected bit value.
        all_rgsw = (
            list(decompressed.dmux_bits)
            + list(decompressed.cmux_bits)
            + list(decompressed.crot_bits)
        )

        assert len(all_rgsw) == len(expected_bits)

        verify_sampler = DeterministicSampler(b"test_roundtrip_verify")
        for i, (rgsw_bit, expected) in enumerate(
            zip(all_rgsw, expected_bits)
        ):
            # Encrypt 0 and 1 as RLWE ciphertexts
            msg_zero = PolynomialRing.from_coefficients([0] * n, n, p)
            msg_one = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, p)
            enc_zero = encode(msg_zero, q, p)
            enc_one = encode(msg_one, q, p)
            ct_zero = encrypt(enc_zero, sk, verify_sampler, n, q)
            ct_one = encrypt(enc_one, sk, verify_sampler, n, q)

            # CMux: if bit=0 select ct_zero, if bit=1 select ct_one
            result = cmux(rgsw_bit, ct_zero, ct_one, base, depth)
            decrypted = decrypt(result, sk, q, p)

            assert decrypted.coefficients[0] == expected, (
                f"Bit {i}: expected {expected}, "
                f"got {decrypted.coefficients[0]}"
            )
