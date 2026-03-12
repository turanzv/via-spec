"""VIA-C protocol parameters, presets, and database encoding.

Implements: VIA Section 3, protocol configuration and database structure.

Provides:
- PublicParams: frozen dataclass bundling all public key material and layout
- CompressedQuery / CompressedAnswer: thin wrappers for PIR marker conformance
- TOY_PARAMS / REALISTIC_PARAMS: parameter preset constants
- create_params: factory function for parameter presets with overrides
- setup_db: database encoding into I x J matrix over R_{n1,p}

SEC: VIA-C Figure 8, Setup output pp = (pp_qck, pp_rck).
"""

from __future__ import annotations

from dataclasses import dataclass

from pir.primitives.ciphertext import (
    MLWECiphertext,
    QueryCompressionKey,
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
class PublicParams:
    """Public parameters for the VIA-C PIR protocol.

    SEC: VIA-C Figure 8, Setup output pp = (pp_qck, pp_rck).

    Bundles the query compression key, ring-switching key, PIR parameters,
    and database layout (num_rows x num_cols). The server uses these to
    decompress queries and process them against the encoded database.

    Args:
        query_comp_key: Key material for query decompression (LWE-to-RLWE + RLWE-to-RGSW).
        ring_switch_key: Key material for ring dimension reduction (n1 -> n2).
        params: PIR scheme parameters (ring dimensions, moduli, gadget params).
        num_rows: Number of rows I in the database matrix.
        num_cols: Number of columns J in the database matrix.
        ck_base: Conversion key gadget base for RLWE-to-RGSW conversion.
        ck_depth: Conversion key gadget depth for RLWE-to-RGSW conversion.

    Raises:
        ValueError: If num_rows or num_cols is not positive.
    """

    query_comp_key: QueryCompressionKey
    ring_switch_key: RingSwitchKey
    params: PIRParams
    num_rows: int
    num_cols: int
    ck_base: int
    ck_depth: int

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
class CompressedQuery:
    """Compressed PIR query: list of MLWE ciphertexts.

    SEC: VIA-C Figure 8, QueryComp output.

    Thin wrapper providing PIRQuery marker conformance via structural typing.

    Args:
        ciphertexts: List of MLWE ciphertexts encoding the compressed query.
    """

    ciphertexts: list[MLWECiphertext]


@dataclass(frozen=True)
class CompressedAnswer:
    """Compressed PIR answer: single RLWE ciphertext.

    SEC: VIA-C Figure 8, RespComp output.

    Thin wrapper providing PIRAnswer marker conformance via structural typing.

    Args:
        ciphertext: RLWE ciphertext encoding the compressed answer.
    """

    ciphertext: RLWECiphertext


# ---------------------------------------------------------------------------
# Parameter presets
# ---------------------------------------------------------------------------

# SEC: Toy parameters for fast tests. security_param=0 indicates no security claim.
# OPT: Moduli chosen to survive full 7-step pipeline noise budget at small
# dimensions. Gadget depths fully cover their respective moduli (B^l >= q)
# to minimize truncation noise in external products.
TOY_PARAMS = PIRParams(
    n1=64, n2=16,
    q1=2**40, q2=2**32, q3=2**16, q4=2**12, p=16,
    gadget_base_1=4, gadget_depth_1=20,
    gadget_base_2=4, gadget_depth_2=16,
    gadget_base_rsk=4, gadget_depth_rsk=8,
    key_dist_1="ternary", key_dist_2="ternary", key_bound_2=1,
    security_param=0,
)
TOY_I = 2
TOY_J = 2
TOY_CK_BASE = 2
TOY_CK_DEPTH = 40

# VIA paper Appendix B, Tables 4-6
# SEC: Realistic parameters matching C++ reference implementation.
REALISTIC_PARAMS = PIRParams(
    n1=2048, n2=512,
    q1=137438822401 * 274810798081,  # ~2^75 (two NTT-friendly primes)
    q2=17175674881,                   # ~2^34
    q3=8380417,                       # ~2^23
    q4=4096,                          # 2^12
    p=16,
    gadget_base_1=55879, gadget_depth_1=2,
    gadget_base_2=81, gadget_depth_2=2,
    gadget_base_rsk=8, gadget_depth_rsk=8,
    key_dist_1="gaussian", key_dist_2="gaussian", key_bound_2=26,
    key_sigma_1=1.0, key_sigma_2=1.0, error_sigma=1.0,
    security_param=128,
)
REALISTIC_I = 2**11    # 2048 rows
REALISTIC_J = 2**14    # 16384 columns
REALISTIC_CK_BASE = 18
REALISTIC_CK_DEPTH = 18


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
