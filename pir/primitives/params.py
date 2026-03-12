"""PIRParams frozen dataclass with validation.

Implements: Section 3.1, protocol parameters.

Holds all configurable parameters for the VIA-C PIR scheme: ring
dimensions, moduli chain, gadget decomposition parameters, key
distributions, and security parameter. All invariants are validated
on construction.
"""

from dataclasses import dataclass

_VALID_KEY_DISTS = {"ternary", "bounded_uniform", "gaussian"}


def _is_power_of_2(n: int) -> bool:
    """Check if n is a positive power of 2."""
    return n > 0 and (n & (n - 1)) == 0


@dataclass(frozen=True)
class PIRParams:
    """Parameters for VIA-C PIR scheme.

    Implements: Section 3.1, protocol parameters.

    All fields are validated on construction. Ring degrees must be powers
    of 2 with n1 > n2. The moduli chain must be strictly decreasing:
    q1 > q2 > q3 > q4 > p. Key distributions must be one of "ternary",
    "bounded_uniform", or "gaussian".

    Args:
        n1: Large ring degree (e.g., 2048). Must be a power of 2.
        n2: Small ring degree (e.g., 512). Must be a power of 2, < n1.
        q1: Largest ciphertext modulus.
        q2: Ciphertext modulus after modulus switch.
        q3: Ciphertext modulus after ring switch.
        q4: Final small modulus.
        p: Plaintext modulus.
        gadget_base_1: Gadget base for large ring decomposition.
        gadget_depth_1: Gadget depth (l) for large ring.
        gadget_base_2: Gadget base for small ring decomposition.
        gadget_depth_2: Gadget depth for small ring.
        gadget_base_rsk: Gadget base for ring-switching key.
        gadget_depth_rsk: Gadget depth for ring-switching key.
        key_dist_1: Distribution for S1 key (e.g., "ternary").
        key_dist_2: Distribution for S2 key (e.g., "bounded_uniform").
        key_bound_2: Bound for S2 distribution.
        key_sigma_1: Std deviation for S1 Gaussian key (required when
            key_dist_1="gaussian", None otherwise).
        key_sigma_2: Std deviation for S2 Gaussian key (required when
            key_dist_2="gaussian", None otherwise).
        error_sigma: Std deviation for Gaussian error distribution
            in encrypt (None means ternary error).
        security_param: Security parameter in bits (default 128).
    """

    # Ring dimensions
    n1: int
    n2: int

    # Moduli chain (decreasing): q1 > q2 > q3 > q4 > p
    q1: int
    q2: int
    q3: int
    q4: int
    p: int

    # Gadget parameters
    gadget_base_1: int
    gadget_depth_1: int
    gadget_base_2: int
    gadget_depth_2: int
    gadget_base_rsk: int
    gadget_depth_rsk: int

    # Key distributions
    key_dist_1: str
    key_dist_2: str
    key_bound_2: int

    # Gaussian sigma fields (required when key_dist is "gaussian")
    key_sigma_1: float | None = None
    key_sigma_2: float | None = None
    error_sigma: float | None = None

    # Security
    security_param: int = 128

    def __post_init__(self) -> None:
        """Validate all invariants on construction.

        Raises:
            ValueError: If any invariant is violated.
        """
        # Ring degree validation
        if not _is_power_of_2(self.n1):
            raise ValueError(f"n1 must be a power of 2, got {self.n1}")
        if not _is_power_of_2(self.n2):
            raise ValueError(f"n2 must be a power of 2, got {self.n2}")
        if self.n1 <= self.n2:
            raise ValueError(
                f"n1 must be > n2 for ring switching, "
                f"got n1={self.n1}, n2={self.n2}"
            )

        # Moduli chain must be strictly decreasing and positive
        moduli = [
            ("q1", self.q1),
            ("q2", self.q2),
            ("q3", self.q3),
            ("q4", self.q4),
            ("p", self.p),
        ]
        for name, val in moduli:
            if val <= 0:
                raise ValueError(f"{name} must be positive, got {val}")
        for i in range(len(moduli) - 1):
            name_a, val_a = moduli[i]
            name_b, val_b = moduli[i + 1]
            if val_a <= val_b:
                raise ValueError(
                    f"Moduli chain must be strictly decreasing: "
                    f"{name_a}={val_a} must be > {name_b}={val_b}"
                )

        # Gadget depth validation
        if self.gadget_depth_1 <= 0:
            raise ValueError(
                f"gadget_depth_1 must be positive, got {self.gadget_depth_1}"
            )
        if self.gadget_depth_2 <= 0:
            raise ValueError(
                f"gadget_depth_2 must be positive, got {self.gadget_depth_2}"
            )
        if self.gadget_depth_rsk <= 0:
            raise ValueError(
                f"gadget_depth_rsk must be positive, got {self.gadget_depth_rsk}"
            )

        # Key distribution validation
        if self.key_dist_1 not in _VALID_KEY_DISTS:
            raise ValueError(
                f"key_dist_1 must be one of {_VALID_KEY_DISTS}, "
                f"got '{self.key_dist_1}'"
            )
        if self.key_dist_2 not in _VALID_KEY_DISTS:
            raise ValueError(
                f"key_dist_2 must be one of {_VALID_KEY_DISTS}, "
                f"got '{self.key_dist_2}'"
            )

        # Gaussian sigma validation
        if self.key_dist_1 == "gaussian" and self.key_sigma_1 is None:
            raise ValueError(
                "key_sigma_1 must be provided when key_dist_1='gaussian'"
            )
        if self.key_dist_2 == "gaussian" and self.key_sigma_2 is None:
            raise ValueError(
                "key_sigma_2 must be provided when key_dist_2='gaussian'"
            )

    @property
    def d(self) -> int:
        """Dimension ratio d = n1 / n2."""
        return self.n1 // self.n2

    @property
    def delta(self) -> int:
        """Encoding scale delta = ceil(q1 / p)."""
        return -(-self.q1 // self.p)

    @property
    def log_n1(self) -> int:
        """log2(n1), i.e., the exponent such that 2^log_n1 = n1."""
        return self.n1.bit_length() - 1

    @property
    def log_n2(self) -> int:
        """log2(n2), i.e., the exponent such that 2^log_n2 = n2."""
        return self.n2.bit_length() - 1
