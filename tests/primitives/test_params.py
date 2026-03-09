"""Tests for PIRParams validation and derived properties.

Exercises PIRParams construction, invariant validation, derived property
computation, and frozen-dataclass immutability.
"""

import dataclasses

import pytest

from pir.primitives.params import PIRParams


def _make_params(**overrides: object) -> PIRParams:
    """Construct PIRParams with toy defaults, overriding specific fields.

    Default parameter set:
      n1=64, n2=16, q1=65537, q2=8192, q3=4096, q4=256, p=16,
      gadget_base_1=4, gadget_depth_1=3, gadget_base_2=4, gadget_depth_2=2,
      gadget_base_rsk=4, gadget_depth_rsk=2,
      key_dist_1="ternary", key_dist_2="bounded_uniform", key_bound_2=1.
    """
    defaults: dict[str, object] = dict(
        n1=64,
        n2=16,
        q1=65537,
        q2=8192,
        q3=4096,
        q4=256,
        p=16,
        gadget_base_1=4,
        gadget_depth_1=3,
        gadget_base_2=4,
        gadget_depth_2=2,
        gadget_base_rsk=4,
        gadget_depth_rsk=2,
        key_dist_1="ternary",
        key_dist_2="bounded_uniform",
        key_bound_2=1,
    )
    defaults.update(overrides)
    return PIRParams(**defaults)  # type: ignore[arg-type]


# --- Construction -----------------------------------------------------------


class TestPIRParamsConstruction:
    """Test valid PIRParams construction."""

    def test_valid_toy_params(self) -> None:
        """Toy parameter set with small values constructs without error."""
        params = _make_params()
        assert params.n1 == 64
        assert params.n2 == 16
        assert params.q1 == 65537

    def test_valid_realistic_params(self) -> None:
        """Realistic parameter set from VIA C++ constructs without error."""
        params = PIRParams(
            n1=2048,
            n2=512,
            q1=137438822401 * 274810798081,
            q2=17175674881,
            q3=8380417,
            q4=4096,
            p=256,
            gadget_base_1=16,
            gadget_depth_1=7,
            gadget_base_2=16,
            gadget_depth_2=4,
            gadget_base_rsk=16,
            gadget_depth_rsk=3,
            key_dist_1="ternary",
            key_dist_2="bounded_uniform",
            key_bound_2=1,
        )
        assert params.n1 == 2048
        assert params.n2 == 512

    def test_default_security_param(self) -> None:
        """Security parameter defaults to 128 when not specified."""
        params = _make_params()
        assert params.security_param == 128


# --- Validation --------------------------------------------------------------


class TestPIRParamsValidation:
    """Test PIRParams rejects invalid configurations."""

    def test_n1_not_power_of_2(self) -> None:
        """n1 must be a power of 2."""
        with pytest.raises(ValueError, match="n1 must be a power of 2"):
            _make_params(n1=100)

    def test_n2_not_power_of_2(self) -> None:
        """n2 must be a power of 2."""
        with pytest.raises(ValueError, match="n2 must be a power of 2"):
            _make_params(n2=100)

    def test_n1_equal_to_n2(self) -> None:
        """n1 must be strictly greater than n2."""
        with pytest.raises(ValueError, match="n1 must be > n2"):
            _make_params(n1=16, n2=16)

    def test_n1_less_than_n2(self) -> None:
        """n1 must be strictly greater than n2."""
        with pytest.raises(ValueError, match="n1 must be > n2"):
            _make_params(n1=8, n2=16)

    def test_moduli_q1_not_greater_than_q2(self) -> None:
        """q1 must be > q2 in the moduli chain."""
        with pytest.raises(ValueError, match="strictly decreasing"):
            _make_params(q1=100, q2=8192)

    def test_moduli_q2_not_greater_than_q3(self) -> None:
        """q2 must be > q3 in the moduli chain."""
        with pytest.raises(ValueError, match="strictly decreasing"):
            _make_params(q2=4096, q3=4096)

    def test_moduli_q3_not_greater_than_q4(self) -> None:
        """q3 must be > q4 in the moduli chain."""
        with pytest.raises(ValueError, match="strictly decreasing"):
            _make_params(q3=200, q4=256)

    def test_moduli_q4_not_greater_than_p(self) -> None:
        """q4 must be > p in the moduli chain."""
        with pytest.raises(ValueError, match="strictly decreasing"):
            _make_params(q4=16, p=16)

    def test_negative_modulus(self) -> None:
        """Negative moduli are rejected."""
        with pytest.raises(ValueError, match="must be positive"):
            _make_params(q1=-1)

    def test_invalid_key_dist(self) -> None:
        """Invalid key distribution names are rejected."""
        with pytest.raises(ValueError, match="key_dist_1"):
            _make_params(key_dist_1="invalid")

    def test_zero_gadget_depth_1(self) -> None:
        """gadget_depth_1 = 0 is rejected."""
        with pytest.raises(ValueError, match="gadget_depth_1 must be positive"):
            _make_params(gadget_depth_1=0)

    def test_zero_gadget_depth_2(self) -> None:
        """gadget_depth_2 = 0 is rejected."""
        with pytest.raises(ValueError, match="gadget_depth_2 must be positive"):
            _make_params(gadget_depth_2=0)

    def test_zero_gadget_depth_rsk(self) -> None:
        """gadget_depth_rsk = 0 is rejected."""
        with pytest.raises(ValueError, match="gadget_depth_rsk must be positive"):
            _make_params(gadget_depth_rsk=0)


# --- Derived Properties -------------------------------------------------------


class TestPIRParamsDerivedProperties:
    """Test computed properties on PIRParams."""

    def test_d_computation_toy(self) -> None:
        """d = n1 / n2 for toy parameters."""
        params = _make_params(n1=64, n2=16)
        assert params.d == 4

    def test_d_computation_realistic(self) -> None:
        """d = n1 / n2 for realistic parameters."""
        params = _make_params(n1=2048, n2=512)
        assert params.d == 4

    def test_delta_computation(self) -> None:
        """delta = ceil(q1 / p) for toy parameters."""
        params = _make_params(q1=65537, p=16)
        assert params.delta == 4097

    def test_delta_computation_exact_division(self) -> None:
        """delta = q1 / p when q1 is exactly divisible by p."""
        params = _make_params(q1=65536, q2=8192, q3=4096, q4=256, p=16)
        assert params.delta == 4096

    def test_delta_computation_large(self) -> None:
        """delta is correct for large moduli (no floating point error)."""
        q1 = 137438822401 * 274810798081
        p = 256
        params = PIRParams(
            n1=2048, n2=512,
            q1=q1, q2=17175674881, q3=8380417, q4=4096, p=p,
            gadget_base_1=16, gadget_depth_1=7,
            gadget_base_2=16, gadget_depth_2=4,
            gadget_base_rsk=16, gadget_depth_rsk=3,
            key_dist_1="ternary", key_dist_2="bounded_uniform", key_bound_2=1,
        )
        expected = -(-q1 // p)
        assert params.delta == expected

    def test_log_n1_toy(self) -> None:
        """log_n1 for n1=64 is 6."""
        params = _make_params(n1=64)
        assert params.log_n1 == 6

    def test_log_n1_realistic(self) -> None:
        """log_n1 for n1=2048 is 11."""
        params = _make_params(n1=2048, n2=512)
        assert params.log_n1 == 11

    def test_log_n2_toy(self) -> None:
        """log_n2 for n2=16 is 4."""
        params = _make_params(n2=16)
        assert params.log_n2 == 4

    def test_log_n2_realistic(self) -> None:
        """log_n2 for n2=512 is 9."""
        params = _make_params(n1=2048, n2=512)
        assert params.log_n2 == 9


# --- Frozen Immutability ------------------------------------------------------


class TestPIRParamsFrozen:
    """Test that PIRParams is immutable (frozen dataclass)."""

    def test_immutable(self) -> None:
        """Assigning to any field raises FrozenInstanceError."""
        params = _make_params()
        with pytest.raises(dataclasses.FrozenInstanceError):
            params.n1 = 128  # type: ignore[misc]
