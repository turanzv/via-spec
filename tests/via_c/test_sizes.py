"""Tests for VIA-C communication size computation.

Tests the formula-based size computation functions in pir.via_c.sizes,
verifying correct bit/byte counts for query, answer, and public parameters
with both toy and realistic parameter presets.

SEC: DIAG-02, communication size computation validation.
"""

from __future__ import annotations

import math

from pir.via_c.params import (
    REALISTIC_CK_BASE,
    REALISTIC_CK_DEPTH,
    REALISTIC_I,
    REALISTIC_J,
    REALISTIC_PARAMS,
    TOY_CK_BASE,
    TOY_CK_DEPTH,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
)
from pir.via_c.sizes import (
    answer_size_bits,
    public_param_size_bits,
    query_size_bits,
    query_size_bits_uncompressed,
)


class TestQuerySizeBits:
    """Tests for query_size_bits function (compressed, PRG seed formula)."""

    def test_returns_dict_with_required_keys(self) -> None:
        """query_size_bits returns dict with all expected keys."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        expected_keys = {
            "total_bits",
            "total_bytes",
            "num_lwe_ciphertexts",
            "bits_per_body_scalar",
            "prg_seed_bits",
            "num_dmux_bits",
            "num_cmux_bits",
            "num_crot_bits",
        }
        assert set(result.keys()) == expected_keys

    def test_total_bits_positive(self) -> None:
        """total_bits > 0 for toy params."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        assert result["total_bits"] > 0

    def test_total_bytes_consistent(self) -> None:
        """total_bytes == ceil(total_bits / 8)."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        assert result["total_bytes"] == (result["total_bits"] + 7) // 8

    def test_component_counts_toy(self) -> None:
        """TOY params: I=2 -> 1 dmux bit, J=2 -> 1 cmux bit, d=4 -> 2 crot bits."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        assert result["num_dmux_bits"] == 1, f"Expected 1, got {result['num_dmux_bits']}"
        assert result["num_cmux_bits"] == 1, f"Expected 1, got {result['num_cmux_bits']}"
        assert result["num_crot_bits"] == 2, f"Expected 2, got {result['num_crot_bits']}"

    def test_num_lwe_ciphertexts(self) -> None:
        """num_lwe_ciphertexts = total_bit_count * gadget_depth_1."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        total_bit_count = (
            result["num_dmux_bits"]
            + result["num_cmux_bits"]
            + result["num_crot_bits"]
        )
        expected = total_bit_count * TOY_PARAMS.gadget_depth_1
        assert result["num_lwe_ciphertexts"] == expected

    def test_total_bits_formula(self) -> None:
        """total_bits = prg_seed_bits + num_lwe * bits_per_body_scalar."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        assert result["total_bits"] == (
            result["prg_seed_bits"]
            + result["num_lwe_ciphertexts"] * result["bits_per_body_scalar"]
        )

    def test_bits_per_body_scalar(self) -> None:
        """bits_per_body_scalar = q1.bit_length()."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        expected = TOY_PARAMS.q1.bit_length()
        assert result["bits_per_body_scalar"] == expected

    def test_prg_seed_bits_toy(self) -> None:
        """For TOY_PARAMS (security_param=0), prg_seed_bits is 0."""
        result = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        assert result["prg_seed_bits"] == 0

    def test_prg_seed_bits_realistic(self) -> None:
        """For REALISTIC_PARAMS (security_param=128), prg_seed_bits is 128."""
        result = query_size_bits(REALISTIC_PARAMS, REALISTIC_I, REALISTIC_J)
        assert result["prg_seed_bits"] == 128


class TestQuerySizeBitsUncompressed:
    """Tests for query_size_bits_uncompressed function (full LWE ciphertexts)."""

    def test_returns_dict_with_required_keys(self) -> None:
        """query_size_bits_uncompressed returns dict with all expected keys."""
        result = query_size_bits_uncompressed(TOY_PARAMS, TOY_I, TOY_J)
        expected_keys = {
            "total_bits",
            "total_bytes",
            "num_lwe_ciphertexts",
            "bits_per_lwe",
            "num_dmux_bits",
            "num_cmux_bits",
            "num_crot_bits",
        }
        assert set(result.keys()) == expected_keys

    def test_bits_per_lwe(self) -> None:
        """bits_per_lwe = (n1 + 1) * q1.bit_length()."""
        result = query_size_bits_uncompressed(TOY_PARAMS, TOY_I, TOY_J)
        expected = (TOY_PARAMS.n1 + 1) * TOY_PARAMS.q1.bit_length()
        assert result["bits_per_lwe"] == expected

    def test_total_bits_formula(self) -> None:
        """total_bits = num_lwe * bits_per_lwe."""
        result = query_size_bits_uncompressed(TOY_PARAMS, TOY_I, TOY_J)
        assert result["total_bits"] == (
            result["num_lwe_ciphertexts"] * result["bits_per_lwe"]
        )

    def test_num_lwe_matches_compressed(self) -> None:
        """num_lwe_ciphertexts is the same in both compressed and uncompressed."""
        compressed = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
        uncompressed = query_size_bits_uncompressed(TOY_PARAMS, TOY_I, TOY_J)
        assert compressed["num_lwe_ciphertexts"] == uncompressed["num_lwe_ciphertexts"]


class TestAnswerSizeBits:
    """Tests for answer_size_bits function."""

    def test_returns_dict_with_required_keys(self) -> None:
        """answer_size_bits returns dict with all expected keys."""
        result = answer_size_bits(TOY_PARAMS)
        expected_keys = {
            "total_bits",
            "total_bytes",
            "num_ring_elements",
            "ring_degree",
            "ring_modulus_bits",
        }
        assert set(result.keys()) == expected_keys

    def test_toy_total_bits(self) -> None:
        """TOY: total_bits = 2 * n2 * q3.bit_length() = 2 * 16 * 16 = 512."""
        result = answer_size_bits(TOY_PARAMS)
        # n2=16, q3=2^16 -> bit_length=17 (since 2^16 = 65536 which is 17 bits)
        expected = 2 * TOY_PARAMS.n2 * TOY_PARAMS.q3.bit_length()
        assert result["total_bits"] == expected

    def test_toy_total_bytes(self) -> None:
        """total_bytes consistent with total_bits."""
        result = answer_size_bits(TOY_PARAMS)
        assert result["total_bytes"] == (result["total_bits"] + 7) // 8

    def test_ring_metadata(self) -> None:
        """num_ring_elements=2, ring_degree=n2, ring_modulus_bits=q3.bit_length()."""
        result = answer_size_bits(TOY_PARAMS)
        assert result["num_ring_elements"] == 2
        assert result["ring_degree"] == TOY_PARAMS.n2
        assert result["ring_modulus_bits"] == TOY_PARAMS.q3.bit_length()


class TestPublicParamSizeBits:
    """Tests for public_param_size_bits function."""

    def test_returns_dict_with_required_keys(self) -> None:
        """public_param_size_bits returns dict with all expected keys."""
        result = public_param_size_bits(TOY_PARAMS, TOY_CK_BASE, TOY_CK_DEPTH)
        expected_keys = {
            "total_bits",
            "total_bytes",
            "lwe_to_rlwe_key_bits",
            "rlwe_to_rgsw_key_bits",
            "ring_switch_key_bits",
        }
        assert set(result.keys()) == expected_keys

    def test_components_sum_to_total(self) -> None:
        """Component bits sum to total_bits."""
        result = public_param_size_bits(TOY_PARAMS, TOY_CK_BASE, TOY_CK_DEPTH)
        component_sum = (
            result["lwe_to_rlwe_key_bits"]
            + result["rlwe_to_rgsw_key_bits"]
            + result["ring_switch_key_bits"]
        )
        assert result["total_bits"] == component_sum

    def test_total_bytes_consistent(self) -> None:
        """total_bytes == ceil(total_bits / 8)."""
        result = public_param_size_bits(TOY_PARAMS, TOY_CK_BASE, TOY_CK_DEPTH)
        assert result["total_bytes"] == (result["total_bits"] + 7) // 8

    def test_all_components_positive(self) -> None:
        """All component sizes are positive."""
        result = public_param_size_bits(TOY_PARAMS, TOY_CK_BASE, TOY_CK_DEPTH)
        assert result["lwe_to_rlwe_key_bits"] > 0
        assert result["rlwe_to_rgsw_key_bits"] > 0
        assert result["ring_switch_key_bits"] > 0


class TestRealisticParams:
    """Test size functions with REALISTIC_PARAMS (large moduli)."""

    def test_query_size_realistic(self) -> None:
        """query_size_bits works with realistic params (no float precision issues)."""
        result = query_size_bits(REALISTIC_PARAMS, REALISTIC_I, REALISTIC_J)
        assert result["total_bits"] > 0
        assert result["total_bytes"] == (result["total_bits"] + 7) // 8
        # Compressed: bits_per_body_scalar = q1.bit_length(), prg_seed_bits = 128
        assert result["bits_per_body_scalar"] == REALISTIC_PARAMS.q1.bit_length()
        assert result["prg_seed_bits"] == 128

    def test_answer_size_realistic(self) -> None:
        """answer_size_bits works with realistic params."""
        result = answer_size_bits(REALISTIC_PARAMS)
        assert result["total_bits"] > 0
        expected = (
            2 * REALISTIC_PARAMS.n2 * REALISTIC_PARAMS.q3.bit_length()
        )
        assert result["total_bits"] == expected

    def test_public_param_size_realistic(self) -> None:
        """public_param_size_bits works with realistic params."""
        result = public_param_size_bits(
            REALISTIC_PARAMS, REALISTIC_CK_BASE, REALISTIC_CK_DEPTH
        )
        assert result["total_bits"] > 0
        component_sum = (
            result["lwe_to_rlwe_key_bits"]
            + result["rlwe_to_rgsw_key_bits"]
            + result["ring_switch_key_bits"]
        )
        assert result["total_bits"] == component_sum
