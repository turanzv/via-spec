# Phase 5: Homomorphic Gates - Context

**Gathered:** 2026-03-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Homomorphic multiplexer (CMux), demultiplexer (DMux), their recursive binary tree variants (1-out-of-2^m CMux, 1-to-2^m DMux), controlled rotation (CRot), and RLWE-to-RGSW conversion. These are the encrypted selection and routing primitives consumed by Phase 7 (QueryDecomp uses RLWE-to-RGSW, Answer pipeline uses DMux/CMux/CRot) and Phase 8 (full protocol integration). Builds on Phase 3's external_product.

</domain>

<decisions>
## Implementation Decisions

### Module organization
- Single `pir/primitives/gates.py` for all gate operations: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw
- Gates are tightly related — all use external_product, all are homomorphic selectors/routers, ~150-200 lines total
- RLWE-to-RGSW conversion (CONV-05) lives in gates.py — it produces RGSW ciphertexts that gates consume, keeps Phase 5 self-contained
- No new key wrapper type for RLWE-to-RGSW conversion key — raw RLevCiphertext (encrypting S^2) is sufficient, function signature documents intent
- Single `tests/primitives/test_gates.py` covering all operations — matches one-test-file-per-source-file pattern

### Function naming
- `cmux` / `dmux` — short, matches paper terminology directly, consistent with existing short names (mod_switch, key_switch, gen_rsk)
- `cmux_tree` / `dmux_tree` — tree suffix describes the binary tree data structure used by Algorithm 1 and Algorithm 2
- `crot` — matches paper's CRot abbreviation, consistent with cmux/dmux pattern
- `rlwe_to_rgsw` — explicit type conversion name, clear for downstream callers in Phase 7 QueryDecomp
- `rotate` — public helper for deterministic ciphertext rotation (multiply by X^k)

### Tree variant API shape
- Control bits: `list[RGSWCiphertext]` for all tree-based operations (cmux_tree, dmux_tree, crot)
- cmux_tree inputs: `list[RLWECiphertext]` — flat list of 2^m ciphertexts to select from
- dmux_tree return: `list[RLWECiphertext]` — flat list of 2^m output ciphertexts
- Input size validation: ValueError if `len(inputs) != 2^len(bits)` — consistent with project's validation-at-boundaries pattern

### CRot interface design
- `crot(bits, ct, ...)` takes list of RGSW-encrypted rotation bits, where bit i controls rotation by 2^i positions
- CRot calls `cmux` internally at each step — CRot is a loop of CMux(b_i, ct, rotate(ct, 2^i)) applications, matching the paper
- Public `rotate(ct, k)` function exposed in gates.py — multiplies both mask and body by X^k with negacyclic wrapping
- Rotation implemented at ciphertext level only — coefficient index manipulation inside rotate(), no new PolynomialRing method needed

### Claude's Discretion
- Recursive vs iterative implementation for cmux_tree/dmux_tree (both produce same result)
- Negacyclic coefficient rotation implementation details inside rotate()
- Test parameter selection (small params where gates work with enough noise budget)
- Exact RLWE-to-RGSW conversion construction (gadget product with RLev of S^2, following VIA paper)
- Error handling for edge cases (empty bit lists, single-element inputs)

</decisions>

<specifics>
## Specific Ideas

- CRot is explicitly a composition of CMux calls over power-of-2 rotations — each step calls cmux(b_i, ct, rotate(ct, 2^i)), making the paper's algorithm directly visible in code
- Rotation bits arrive as individual RGSW ciphertexts because QueryDecomp (Phase 7) converts each LWE-encrypted bit independently via LWE→RLWE→RGSW — this is protocol-driven, not an API choice
- No wrapper types for tree results or conversion keys — keep types minimal, function signatures document intent

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `external_product` (`pir/primitives/rlwe.py`): Foundation for CMux and DMux — both gates are thin wrappers around external_product
- `RGSWCiphertext`, `RLWECiphertext`, `RLevCiphertext` (`pir/primitives/ciphertext.py`): All ciphertext types consumed and produced by gates
- `gadget_product` (`pir/primitives/rlwe.py`): Used by rlwe_to_rgsw for converting RLWE to RGSW via RLev(S^2)
- `encrypt_rgsw`, `encrypt_rlev` (`pir/primitives/rlwe.py`): Used in tests to create RGSW-encrypted control bits

### Established Patterns
- [0, q) coefficient invariant — all ring elements auto-reduce via PolynomialRing constructor
- Standalone module-level functions for all operations (not methods on types)
- Integer-only arithmetic throughout
- Raw parameter passing (n, q, base, depth) decoupled from PIRParams
- Frozen dataclasses for all types with __post_init__ validation
- ValueError for invalid arguments, validated at boundaries

### Integration Points
- `pir/primitives/__init__.py` needs updated imports and __all__ with: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw
- `pir/primitives/README.md` needs gates.py module description
- Phase 7 will import rlwe_to_rgsw for QueryDecomp (LWE→RLWE→RGSW pipeline)
- Phase 8 will import cmux_tree, dmux_tree, crot for the Answer pipeline

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 05-homomorphic-gates*
*Context gathered: 2026-03-09*
