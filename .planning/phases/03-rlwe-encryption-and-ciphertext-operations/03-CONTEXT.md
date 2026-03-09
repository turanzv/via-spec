# Phase 3: RLWE Encryption and Ciphertext Operations - Context

**Gathered:** 2026-03-09
**Status:** Ready for planning

<domain>
## Phase Boundary

RLWE encryption and decryption with correct encode/decode roundtrip. Ciphertext type hierarchy (RLWE, RLev, RGSW) supporting homomorphic multiplication via gadget product and external product. Key switching via gadget product. Noise measurement helper for debugging. This builds on Phase 1 (ring arithmetic) and Phase 2 (gadget decomposition) and is consumed by all subsequent phases.

</domain>

<decisions>
## Implementation Decisions

### Ciphertext type design
- All ciphertext types are frozen dataclasses (@dataclass(frozen=True)) — immutable, validated, with convenience properties
- RLWECiphertext: fields `mask` (A) and `body` (B = A*S + E + Delta*M), with `degree` and `modulus` properties
- RLevCiphertext: field `samples` (tuple of RLWECiphertexts), with `depth` property
- RGSWCiphertext: fields `neg_s_m` (RLev(-S*M)) and `m` (RLev(M))
- SecretKey: frozen dataclass wrapping a PolynomialRing (field `poly`), providing type safety over raw polynomials
- Field names use descriptive Pythonic names (mask/body), not paper notation (a/b)

### API style
- All operations are standalone functions, consistent with Phase 2's pattern (gadget_decompose, embed, project)
- Functions: keygen, encode, decode, encrypt, decrypt, encrypt_rlev, encrypt_rgsw, gadget_product, external_product, key_switch
- Raw parameter passing (n, q, p, base, depth) decoupled from PIRParams — higher-level code extracts at call sites
- Key distribution specified as string: "ternary", "gaussian", "uniform_bounded" — validated at call site, matches PIRParams.key_distribution field

### Protocol growth
- protocols.py unchanged in Phase 3 — no RLWEScheme Protocol added yet
- Standalone function signatures in rlwe.py serve as the contract; mypy enforces them
- Phase 8 adds PIR Protocol interfaces when the full pipeline needs swappable implementations

### Module layout
- Two new source files: `pir/primitives/ciphertext.py` (all ciphertext dataclasses + SecretKey) and `pir/primitives/rlwe.py` (all operations)
- One test file: `tests/primitives/test_rlwe.py` covering types, basic encryption, gadget product, external product, key switching, noise measurement
- All new public names re-exported from `pir/primitives/__init__.py`
- Update `pir/primitives/README.md` at phase end with new modules

### Noise measurement
- measure_noise lives in rlwe.py alongside decrypt (closely related — computes same B - A*S step)
- Returns log2 of max coefficient error as float — standard FHE convention for comparing noise budget
- Tests use measure_noise to assert noise stays below modulus budget, in addition to decrypt correctness checks — catches silent regressions and validates DIAG-01

### Claude's Discretion
- Discrete Gaussian sampling implementation in sampling.py (simple integer-rounded approach)
- Error distribution for encryption (follow VIA paper convention)
- RLev/RGSW encryption construction details (encrypt each gadget-scaled message)
- Test parameter selection (small params where encryption works with enough noise budget)
- Exact validation logic in ciphertext __post_init__
- Internal implementation of encode/decode rounding

</decisions>

<specifics>
## Specific Ideas

- Frozen dataclass pattern chosen for consistency with PIRParams (already in codebase) and to prevent accidental ciphertext mutation
- SecretKey wrapper provides mypy-level protection against passing a random polynomial where a key is expected
- The user confirmed all four gray areas and made consistent choices favoring the recommended patterns from Phases 1-2

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `PolynomialRing` (`pir/primitives/ring.py`): Foundation type for all ciphertext fields (mask, body, secret key polynomial)
- `gadget_decompose`, `gadget_vector` (`pir/primitives/gadget.py`): Used by gadget_product and external_product — decompose plaintext/ciphertext before inner product with RLev samples
- `reconstruct` (`pir/primitives/gadget.py`): Available for testing gadget product correctness
- `DeterministicSampler` (`pir/primitives/sampling.py`): Provides ternary_poly and bounded_uniform_poly for key/error generation; needs discrete Gaussian added
- `PIRParams` (`pir/primitives/params.py`): Has gadget_base_1, gadget_depth_1, key_distribution, delta property — used by higher-level callers, not by primitives directly

### Established Patterns
- [0, q) coefficient invariant — all ring elements auto-reduce mod q via PolynomialRing constructor
- Standalone module-level functions for all operations (not methods on types)
- `__slots__` for memory efficiency on PolynomialRing
- Integer-only arithmetic — no floating point anywhere (Phase 1: -(-q1 // p) for ceiling division)
- MSB-first gadget ordering: result[0] corresponds to g[0] = round(q/B)

### Integration Points
- `pir/primitives/__init__.py` needs updated `__all__` with all new public names from ciphertext.py and rlwe.py
- `pir/primitives/sampling.py` needs discrete Gaussian method added
- Phase 4 will import encrypt, decrypt, key_switch for modulus/ring switching
- Phase 5 will import external_product, RGSWCiphertext for CMux/DMux gates
- Phase 6 will import RLWECiphertext, key_switch for MLWE-to-MLWE conversion

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 03-rlwe-encryption-and-ciphertext-operations*
*Context gathered: 2026-03-09*
