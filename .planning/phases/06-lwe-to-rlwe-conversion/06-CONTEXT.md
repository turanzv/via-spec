# Phase 6: LWE-to-RLWE Conversion - Context

**Gathered:** 2026-03-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Convert LWE ciphertexts (rank-n, dim-1 MLWE) to RLWE ciphertexts (rank-1, dim-n) through an iterative MLWE-to-MLWE cascade with 2 log n key-switching steps. Includes MLWE ciphertext type, MLWE embedding, single-step Conv_d, full LWE-to-RLWE conversion, and key generation. This enables query decompression on the server (Phase 7 QueryDecomp). Builds on Phase 3 (key_switch, ciphertext types) and Phase 2 (ring embedding).

</domain>

<decisions>
## Implementation Decisions

### MLWE ciphertext type
- Frozen dataclass with `masks: tuple[PolynomialRing, ...]` and `body: PolynomialRing`
- Derived properties: `rank` (from `len(masks)`), `degree`, `modulus` — no redundant stored fields
- Full `__post_init__` validation: all masks + body must share identical degree and modulus
- Separate types: MLWECiphertext and RLWECiphertext remain distinct; conversion helpers bridge them

### RLWE/MLWE conversion
- Explicit conversion helpers: `rlwe_to_mlwe(ct)` and `mlwe_to_rlwe(ct)` in mlwe.py
- `mlwe_to_rlwe` asserts rank == 1 before converting
- No type unification — existing Phase 3-5 code using RLWECiphertext untouched

### Conversion key design
- New `LWEToRLWEKey` frozen dataclass holding `step_keys: tuple[RLevCiphertext, ...]` and `target_degree: int`
- Validates `len(step_keys) == 2 * log2(target_degree)` in `__post_init__`
- `gen_lwe_to_rlwe_key` lives in Phase 6 (mlwe.py), matching Phase 4's gen_rsk + ring_switch pattern
- Phase 7 QueryCompSetup will call gen_lwe_to_rlwe_key; QueryDecomp will consume LWEToRLWEKey

### Public API surface
- All building blocks are public, independently testable functions:
  - `embed_mlwe` — MLWE embedding: (m,n)-MLWE → (m,nd)-MLWE (CONV-02)
  - `conv_d` — single MLWE-to-MLWE step: (md,n)-MLWE → (m,nd)-MLWE (CONV-03)
  - `lwe_to_rlwe` — full cascade: 2 log n calls to conv_d (CONV-04)
  - `gen_lwe_to_rlwe_key` — generate all step keys for the cascade
  - `encrypt_lwe` — encrypt a scalar as rank-n dim-1 MLWE (testing helper)
  - `decrypt_lwe` — decrypt rank-n dim-1 MLWE to scalar (testing helper)
  - `rlwe_to_mlwe` / `mlwe_to_rlwe` — type conversion helpers

### LWE representation
- LWE ciphertexts are MLWECiphertext with degree=1 (no separate LWE type)
- PolynomialRing(degree=1) holds a single scalar — degree=1 is valid since 1 = 2^0
- The conversion naturally progresses: rank-n dim-1 → rank-1 dim-n
- `encrypt_lwe` and `decrypt_lwe` helpers make tests readable

### Module layout
- Types in `pir/primitives/ciphertext.py`: MLWECiphertext, LWEToRLWEKey (alongside existing types)
- All operations in new `pir/primitives/mlwe.py`: embed_mlwe, conv_d, lwe_to_rlwe, gen_lwe_to_rlwe_key, encrypt_lwe, decrypt_lwe, rlwe_to_mlwe, mlwe_to_rlwe
- Tests in new `tests/primitives/test_mlwe.py`
- Update `pir/primitives/__init__.py` re-exports and `pir/primitives/README.md`

### Claude's Discretion
- Conv_d internal algorithm: how embedding + key switching compose within each step
- gen_lwe_to_rlwe_key internal construction: which key-switching keys to produce at each step
- encrypt_lwe / decrypt_lwe implementation details (how to map SecretKey coefficients to degree-1 polynomials)
- Test parameter selection (small params where the cascade works with enough noise budget)
- Error handling for edge cases (incompatible ranks, non-power-of-2 degrees)

</decisions>

<specifics>
## Specific Ideas

- LWE as MLWECiphertext(degree=1) avoids a separate type and makes the cascade a natural loop over conv_d — rank halves and dimension doubles at each step until rank=1
- Phase 4's gen_rsk + ring_switch pattern is the direct model: gen_lwe_to_rlwe_key + lwe_to_rlwe parallels it
- All building blocks are public for independent testing, matching CONV-01 through CONV-04 requirements map

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `key_switch` (`pir/primitives/rlwe.py`): Key switching via gadget product — used inside conv_d for each conversion step
- `embed`, `embed_at` (`pir/primitives/ring_ops.py`): Ring embedding ι: R_{n2} → R_{n1} — used by embed_mlwe to embed each MLWE component
- `encrypt_rlev` (`pir/primitives/rlwe.py`): Creates RLev ciphertexts — used by gen_lwe_to_rlwe_key for step key generation
- `RLWECiphertext`, `RLevCiphertext`, `SecretKey` (`pir/primitives/ciphertext.py`): Existing types consumed and produced
- `DeterministicSampler` (`pir/primitives/sampling.py`): For key and error generation in gen_lwe_to_rlwe_key and encrypt_lwe
- `encode`, `decode` (`pir/primitives/rlwe.py`): For encrypt_lwe/decrypt_lwe delta scaling

### Established Patterns
- [0, q) coefficient invariant — all ring elements auto-reduce via PolynomialRing constructor
- Standalone module-level functions for all operations (not methods on types)
- Integer-only arithmetic throughout
- Raw parameter passing (n, q, base, depth) decoupled from PIRParams
- Frozen dataclasses for all types with __post_init__ validation
- _is_power_of_2 validation already passes for degree=1 (1 = 2^0)

### Integration Points
- `pir/primitives/ciphertext.py` needs MLWECiphertext and LWEToRLWEKey added
- `pir/primitives/__init__.py` needs updated `__all__` with all new public names
- `pir/primitives/README.md` needs mlwe.py module description
- Phase 7 will import gen_lwe_to_rlwe_key for QueryCompSetup, lwe_to_rlwe for QueryDecomp
- Phase 7 QueryComp will produce MLWECiphertext(degree=1) as LWE ciphertexts

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 06-lwe-to-rlwe-conversion*
*Context gathered: 2026-03-09*
