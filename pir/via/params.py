"""VIA protocol parameters, presets, and database encoding.

Implements: VIA Section 3, protocol configuration and database structure.

Provides:
- VIAPublicParams: frozen dataclass with PIRParams + layout dimensions (no key material)
- VIAQuery / VIAAnswer: placeholder frozen dataclasses for Phase 12/13
- TOY_PARAMS / REALISTIC_PARAMS: parameter preset constants
- create_params: factory function for parameter presets with overrides
- setup_db: database encoding into I x J matrix over R_{n1,p}

SEC: VIA Figure 3, database structure parameters.
"""

from __future__ import annotations

from dataclasses import dataclass

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RGSWCiphertext,
    RingSwitchKey,
    RLWECiphertext,
)
from pir.primitives.params import PIRParams
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed


# ---------------------------------------------------------------------------
# Public parameter and wrapper types
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class VIAPublicParams:
    """Public parameters for the VIA PIR protocol.

    SEC: VIA Figure 3, database structure parameters.

    VIA eliminates offline communication: no key material in public
    params. Keys are generated fresh per-query and flow through VIAQuery.

    Args:
        params: PIR scheme parameters (ring dimensions, moduli, gadget params).
        num_rows: Number of rows I in the database matrix.
        num_cols: Number of columns J in the database matrix.

    Raises:
        ValueError: If num_rows or num_cols is not positive.
    """

    params: PIRParams
    num_rows: int
    num_cols: int

    def __post_init__(self) -> None:
        """Validate layout dimensions are positive."""
        if self.num_rows <= 0:
            raise ValueError(
                f"num_rows must be positive, got {self.num_rows}"
            )
        if self.num_cols <= 0:
            raise ValueError(
                f"num_cols must be positive, got {self.num_cols}"
            )


@dataclass(frozen=True)
class VIAQuery:
    """VIA PIR query: direct RGSW ciphertexts and ring-switching key.

    SEC: VIA Figure 4, Query output.

    Contains all material the server needs to compute an answer:
    c_rot (RLWE ciphertext for DMux root), C_ctrl (RGSW control bits
    for DMux row selection), C_sel (RGSW select bits for CMux column
    selection), and the ring-switching key for dimension reduction.

    Satisfies PIRQuery marker protocol via structural typing.
    """

    c_rot: RLWECiphertext
    c_ctrl: list[RGSWCiphertext]
    c_sel: list[RGSWCiphertext]
    ring_switch_key: RingSwitchKey


@dataclass(frozen=True)
class VIAAnswer:
    """VIA PIR answer: single asymmetric-moduli ciphertext.

    SEC: VIA Figure 4, Answer output.

    The server applies the asymmetric modulus switch before returning:
    mask at q3, body at q4. Client recover() decrypts using S2.

    Satisfies PIRAnswer marker protocol via structural typing.
    """

    answer: ModSwitchedCiphertext


# ---------------------------------------------------------------------------
# Parameter presets
# ---------------------------------------------------------------------------

# SEC: Toy parameters for fast tests with p=256. security_param=0 indicates
# no security claim.
# Moduli chain scaled for p=256: q4/p=256 gives adequate rounding margin.
# Gadget depths fully cover their respective moduli (B^l >= q).
TOY_PARAMS = PIRParams(
    n1=128, n2=32,
    q1=2**40, q2=2**32, q3=2**24, q4=2**16, p=256,
    gadget_base_1=4, gadget_depth_1=20,
    gadget_base_2=4, gadget_depth_2=16,
    gadget_base_rsk=4, gadget_depth_rsk=16,
    key_dist_1="ternary", key_dist_2="ternary", key_bound_2=1,
    security_param=0,
)
TOY_I = 2
TOY_J = 2

# VIA paper Appendix B
# SEC: Realistic parameters matching C++ reference implementation
# (core.hpp, non-C-suffixed constants).
REALISTIC_PARAMS = PIRParams(
    n1=2048, n2=512,
    q1=268369921 * 536608769,   # ~2^57 (two NTT-friendly primes)
    q2=34359214081,              # ~2^35
    q3=2147352577,               # ~2^31
    q4=32768,                    # 2^15
    p=256,                       # 2^8
    gadget_base_1=370758, gadget_depth_1=2,
    gadget_base_2=24, gadget_depth_2=4,
    gadget_base_rsk=24, gadget_depth_rsk=4,
    key_dist_1="gaussian", key_dist_2="gaussian", key_bound_2=759,
    key_sigma_1=1.0, key_sigma_2=1.0, error_sigma=1.0,
    security_param=128,
)
REALISTIC_I = 1 << 8    # 256 rows (LOG_ROW=8 from core.hpp)
REALISTIC_J = 1 << 13   # 8192 columns (LOG_COL=13 from core.hpp)


# ---------------------------------------------------------------------------
# Database encoding
# ---------------------------------------------------------------------------


def setup_db(
    database: list[list[int]],
    num_rows: int,
    num_cols: int,
    n1: int,
    n2: int,
    p: int,
) -> list[list[PolynomialRing]]:
    """Encode a flat database into an I x J matrix over R_{n1,p}.

    SEC: VIA Figure 3, database structure.

    Each cell db[i,j] = iota^{n2->n1}((X_{kIJ+iJ+j})_{k in [d]})
    packs d = n1/n2 records per cell via ring embedding. Records beyond
    the database length are zero-padded.

    Args:
        database: List of N records, each a list of n2 int coefficients mod p.
        num_rows: Number of rows I in the matrix layout.
        num_cols: Number of columns J in the matrix layout.
        n1: Large ring degree.
        n2: Small ring degree (record polynomial degree).
        p: Plaintext modulus.

    Returns:
        I x J matrix of PolynomialRing elements in R_{n1,p}, where each
        cell packs d records via ring embedding.
    """
    d = n1 // n2
    N = len(database)
    result: list[list[PolynomialRing]] = []

    for i in range(num_rows):
        row: list[PolynomialRing] = []
        for j in range(num_cols):
            # Collect d records for this cell
            records: list[PolynomialRing] = []
            for k in range(d):
                flat_idx = k * num_rows * num_cols + i * num_cols + j
                if flat_idx < N:
                    poly = PolynomialRing.from_coefficients(
                        database[flat_idx], n2, p
                    )
                else:
                    poly = PolynomialRing.zero(n2, p)
                records.append(poly)
            # Pack d records into one R_{n1,p} element via embedding
            cell = embed(records, n1)
            row.append(cell)
        result.append(row)

    return result


# ---------------------------------------------------------------------------
# Parameter factory
# ---------------------------------------------------------------------------

_PRESETS: dict[str, PIRParams] = {
    "toy": TOY_PARAMS,
    "realistic": REALISTIC_PARAMS,
}


def create_params(preset: str = "toy", **overrides: int | str) -> PIRParams:
    """Create PIR parameters from a named preset with optional overrides.

    Args:
        preset: Preset name ("toy" or "realistic").
        **overrides: Field overrides applied on top of the preset.

    Returns:
        PIRParams instance with the preset values and any overrides.

    Raises:
        ValueError: If preset name is not recognized.
    """
    if preset not in _PRESETS:
        raise ValueError(
            f"Unknown preset '{preset}', must be one of {sorted(_PRESETS.keys())}"
        )
    base = _PRESETS[preset]
    if not overrides:
        return base
    # Apply overrides by reconstructing with updated fields
    fields = {
        "n1": base.n1, "n2": base.n2,
        "q1": base.q1, "q2": base.q2, "q3": base.q3, "q4": base.q4, "p": base.p,
        "gadget_base_1": base.gadget_base_1, "gadget_depth_1": base.gadget_depth_1,
        "gadget_base_2": base.gadget_base_2, "gadget_depth_2": base.gadget_depth_2,
        "gadget_base_rsk": base.gadget_base_rsk, "gadget_depth_rsk": base.gadget_depth_rsk,
        "key_dist_1": base.key_dist_1, "key_dist_2": base.key_dist_2,
        "key_bound_2": base.key_bound_2,
        "key_sigma_1": base.key_sigma_1, "key_sigma_2": base.key_sigma_2,
        "error_sigma": base.error_sigma,
        "security_param": base.security_param,
    }
    fields.update(overrides)
    return PIRParams(**fields)  # type: ignore[arg-type]
