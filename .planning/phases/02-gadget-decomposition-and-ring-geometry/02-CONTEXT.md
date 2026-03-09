# Phase 2: Gadget Decomposition and Ring Geometry - Context

**Gathered:** 2026-03-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Approximate gadget decomposition breaks ring elements into low-norm components for homomorphic multiplication. Ring embedding and projection map between rings of different dimensions (R_{n2} <-> R_{n1}) for record packing and dimension reduction. These are standalone mathematical primitives that Phase 3 (encryption) and Phase 4 (ring switching) build on.

</domain>

<decisions>
## Implementation Decisions

### Module layout
- Two new files: `pir/primitives/gadget.py` (decomposition, reconstruction, gadget vector) and `pir/primitives/ring_ops.py` (embed, project, slot-indexed variants)
- Test files mirror source: `tests/primitives/test_gadget.py` and `tests/primitives/test_ring_ops.py`
- Update `pir/primitives/__init__.py` re-exports to include all new public API
- Update `pir/primitives/README.md` at phase end with new modules

### API style
- All functions are standalone (not methods on PolynomialRing)
- `protocols.py` unchanged in Phase 2 — no Protocol growth, no Protocol wrappers for utility functions
- Function type signatures in `gadget.py` and `ring_ops.py` serve as the contract; mypy enforces them

### Gadget decomposition
- VIA's gadget convention: g = [q/B, q/B^2, ..., q/B^l] (not Respire's base-z digits)
- `gadget_decompose(elem, base, depth)` returns `list[PolynomialRing]` — one ring element per gadget level
- Decompose M into (M_1, ..., M_l) where M ≈ Σ M_i · q/B^i, with each M_i having coefficients in (-B/2, B/2]
- `reconstruct(digits, q, base)` computes Σ M_i · round(q/B^i) — public function for testing and verification
- `gadget_vector(q, base, depth)` returns `list[int]` = [round(q/B), ..., round(q/B^l)] — exposed for Phase 3 RLev construction

### Signed balanced digit convention
- Follow Respire's (-B/2, B/2] interval (open left, closed right)
- For even B=4: digits are {-1, 0, 1, 2}
- Stored as [0, q) via mod q reduction (PolynomialRing's existing invariant) — mathematically equivalent, -3 mod q works correctly in all arithmetic

### Ring embedding and projection
- Individual slot operations: `embed_at(elem, slot, d, target_n)` for ι_j and `project_at(elem, slot, target_n)` for π_j
- Full operations: `embed(elems, target_n)` packs d elements (Σ ι_j(F_j)) and `project(elem, target_n)` extracts all d sub-polynomials
- VIA's definitions: ι_j sends f_i x^i → f_i x^{d·i+j}, π_j sends f_i x^i → f_{d·i+j} x^i

### Parameter passing
- All primitives take raw parameters (base, depth, target_n, etc.), decoupled from PIRParams
- Higher-level code (Phase 3+) extracts from PIRParams at call sites: `gadget_decompose(m, params.gadget_base_1, params.gadget_depth_1)`

### Claude's Discretion
- Internal decomposition algorithm implementation details
- Test parameter choices beyond the established tiny/small convention
- Exact rounding behavior for gadget vector computation (round vs floor vs ceil)
- Error handling for edge cases (d not dividing n1, base <= 1, etc.)

</decisions>

<specifics>
## Specific Ideas

- Gadget decomposition follows VIA Section 2.2's approximate decomposition, not the standard GSW base-B decomposition — the gadget vector scales by q/B^i, not B^i
- Signed balanced digit range follows Respire paper's explicit specification: (-z/2, z/2] (Respire Section 2.1, page 4)
- Embed/project slot indexing matches VIA paper's ι_j and π_j notation (Section 3, page 7) — needed for SetupDB which packs records at specific slots

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `PolynomialRing` (`pir/primitives/ring.py`): Foundation type — gadget_decompose returns list of these, embed/project operate on these
- `PolynomialRing.from_coefficients(coeffs, n, q)`: Factory for constructing results from coefficient manipulation
- `PolynomialRing.coefficients` property: Read-only access for embed/project to extract and rearrange coefficients
- `PIRParams` (`pir/primitives/params.py`): Has `gadget_base_1`, `gadget_depth_1`, `d` (n1/n2) — used by higher-level callers, not by primitives directly

### Established Patterns
- Standalone module-level functions for operations (like `_negacyclic_mul` in ring.py)
- [0, q) coefficient invariant — all results auto-reduce mod q via PolynomialRing constructor
- `_is_power_of_2` validation for ring degrees
- `__slots__` for memory efficiency on PolynomialRing

### Integration Points
- `pir/primitives/__init__.py` needs updated `__all__` with new public names
- `pir/primitives/README.md` needs new module descriptions
- `tests/conftest.py` fixtures (ring_params, sampler) available for test reuse
- Phase 3 will import `gadget_decompose`, `gadget_vector` for RLev/RGSW/gadget product
- Phase 4 will import `embed`, `project`, `embed_at`, `project_at` for ring switching
- Phase 8 will import `embed_at` for SetupDB record packing

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 02-gadget-decomposition-and-ring-geometry*
*Context gathered: 2026-03-09*
