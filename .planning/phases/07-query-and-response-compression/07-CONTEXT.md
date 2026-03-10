# Phase 7: Query and Response Compression - Context

**Gathered:** 2026-03-10
**Status:** Ready for planning

<domain>
## Phase Boundary

Query compression reduces client queries to O(log N) LWE ciphertexts (QueryCompSetup, QueryComp, QueryDecomp), and response compression shrinks server answers via modulus switching + ring switching (RespCompSetup, RespComp, RespCompRecover), with correct roundtrip recovery. These are the final building blocks before Phase 8's full protocol integration. Builds on Phase 4 (mod_switch, ring_switch, gen_rsk), Phase 5 (rlwe_to_rgsw), and Phase 6 (lwe_to_rlwe, gen_lwe_to_rlwe_key, encrypt_lwe).

</domain>

<decisions>
## Implementation Decisions

### Module layout
- Two source files: `pir/primitives/query_comp.py` (query_comp_setup, query_comp, query_decomp, decompose_index) and `pir/primitives/resp_comp.py` (resp_comp_setup, resp_comp, resp_comp_recover)
- Two test files: `tests/primitives/test_query_comp.py` and `tests/primitives/test_resp_comp.py`
- Two plans: 07-01 for query compression (types + query_comp.py + tests), 07-02 for response compression (resp_comp.py + tests + re-exports + README)
- New types in `pir/primitives/ciphertext.py` alongside existing types

### Function naming
- Snake case throughout, matching established convention: `query_comp_setup`, `query_comp`, `query_decomp`, `decompose_index`, `resp_comp_setup`, `resp_comp`, `resp_comp_recover`
- Parallels existing names: mod_switch, key_switch, gen_rsk, encrypt_lwe

### Key types
- `QueryCompressionKey`: frozen dataclass in ciphertext.py bundling `lwe_to_rlwe_key: LWEToRLWEKey` + `rlwe_to_rgsw_key: RLevCiphertext` (encrypting S²). Clean single-object API for setup output and decomp input.
- `DecompressedQuery`: frozen dataclass with `dmux_bits: tuple[RGSWCiphertext, ...]`, `cmux_bits: tuple[RGSWCiphertext, ...]`, `crot_bits: tuple[RGSWCiphertext, ...]`. Named fields for Phase 8's Answer pipeline to consume by purpose.
- No new type for resp_comp_setup — returns existing `RingSwitchKey` from Phase 4

### Index decomposition
- `decompose_index(index, I, J, n1) -> tuple[int, int, int]` as a public function in query_comp.py
- Returns (alpha, beta, gamma): row index for DMux, column index for CMux, rotation amount for CRot
- Independently testable, reusable by Phase 8

### QueryComp API
- `query_comp` takes raw integer index + SecretKey + database dimensions (I, J, n1) and handles decomposition + encryption internally
- Uses SecretKey type (not raw integers) — Phase 6's encrypt_lwe pattern derives LWE key components from SecretKey coefficients
- Returns `list[MLWECiphertext]` (LWE ciphertexts at gadget-scaled levels)

### Response compression
- `resp_comp_setup` is a thin wrapper around Phase 4's `gen_rsk(S1, S2, ...)`, returns `RingSwitchKey`
- `resp_comp` is a thin composition: calls `mod_switch(ct, q3, q4)` (asymmetric) then `ring_switch(switched, rsk, base, depth)`
- `resp_comp_recover` calls `decrypt(ct, s2, p)` and returns the plaintext `PolynomialRing` — record extraction (interpreting polynomial as data) belongs in Phase 8's Recover step

### Test parameters
- Response compression tests match Phase 4's ring_switch test parameter sizes (n1=8, n2=4, q large enough for noise)
- Add moduli chain values: q2 (source), q3 (mask target), q4 (body target)
- Two secret keys: S1 (degree n1), S2 (degree n2)

### Claude's Discretion
- QueryComp internal bit encryption: how bits are encrypted at gadget levels, LWE ciphertext organization
- QueryDecomp algorithm: how LWE→RLWE→RGSW pipeline processes gadget-level ciphertexts into RLev then RGSW
- Query compression test parameter selection (small params where LWE→RLWE→RGSW cascade works with enough noise budget)
- Error handling for edge cases (invalid index, incompatible dimensions)
- Internal helper functions within query_comp.py and resp_comp.py

</decisions>

<specifics>
## Specific Ideas

- QueryCompressionKey bundles exactly what the server needs: LWE-to-RLWE conversion key + RLWE-to-RGSW conversion key (RLev of S²). No extra metadata — downstream knows the parameters.
- DecompressedQuery groups RGSW ciphertexts by their purpose in the Answer pipeline — Phase 8 accesses `query.dmux_bits`, `query.cmux_bits`, `query.crot_bits` without slicing a flat list.
- resp_comp and resp_comp_recover are intentionally thin wrappers — they exist for paper-to-code traceability (named algorithms) rather than adding new logic.

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `gen_lwe_to_rlwe_key` (`pir/primitives/mlwe.py`): Generates LWE-to-RLWE conversion keys — called by query_comp_setup
- `lwe_to_rlwe` (`pir/primitives/mlwe.py`): Full LWE-to-RLWE cascade — called by query_decomp
- `encrypt_lwe` (`pir/primitives/mlwe.py`): Encrypts scalar as rank-n dim-1 MLWE — used by query_comp to encrypt bits
- `rlwe_to_rgsw` (`pir/primitives/gates.py`): Converts RLWE to RGSW via gadget product with RLev(S²) — called by query_decomp
- `mod_switch` (`pir/primitives/modswitch.py`): Asymmetric modulus switching — called by resp_comp
- `ring_switch` (`pir/primitives/ring_switch.py`): Ring dimension reduction — called by resp_comp
- `gen_rsk` (`pir/primitives/ring_switch.py`): Generates ring-switching key — called by resp_comp_setup
- `decrypt` (`pir/primitives/rlwe.py`): RLWE decryption — called by resp_comp_recover
- `SecretKey`, `LWEToRLWEKey`, `RLevCiphertext`, `RGSWCiphertext`, `RLWECiphertext`, `MLWECiphertext`, `RingSwitchKey` (`pir/primitives/ciphertext.py`): All existing types consumed and produced

### Established Patterns
- [0, q) coefficient invariant — all ring elements auto-reduce via PolynomialRing constructor
- Standalone module-level functions for all operations (not methods on types)
- Integer-only arithmetic throughout
- Raw parameter passing (n, q, base, depth) decoupled from PIRParams
- Frozen dataclasses for all types with __post_init__ validation
- One test file per source file

### Integration Points
- `pir/primitives/ciphertext.py` needs QueryCompressionKey and DecompressedQuery added
- `pir/primitives/__init__.py` needs updated imports and __all__ with all new public names
- `pir/primitives/README.md` needs query_comp.py and resp_comp.py module descriptions
- Phase 8 will import query_comp_setup + resp_comp_setup for Setup, query_comp for Query, query_decomp + resp_comp for Answer, resp_comp_recover for Recover

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 07-query-and-response-compression*
*Context gathered: 2026-03-10*
