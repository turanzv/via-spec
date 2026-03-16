# Phase 2: Gadget Decomposition and Ring Geometry - Research

**Researched:** 2026-03-09
**Domain:** Lattice-based cryptographic primitives (gadget decomposition, ring embedding/projection)
**Confidence:** HIGH

## Summary

Phase 2 implements two standalone mathematical primitives that underpin the VIA-C PIR scheme: (1) approximate gadget decomposition, which breaks ring elements into low-norm components for homomorphic multiplication, and (2) ring embedding and projection, which map polynomials between rings of different dimensions for record packing and dimension reduction.

Both primitives are well-defined by the VIA paper (Section 2.2 and Section 3 page 7) and have clear reference implementations in the VIA C++ codebase (`functions.cpp` lines 176-277) and the Respire Rust codebase (`gadget.rs`, `int_mod_cyclo.rs` lines 332-352). The mathematics are deterministic coefficient manipulations with no randomness, no encryption, and no external dependencies -- pure integer arithmetic on polynomial coefficient arrays.

**Primary recommendation:** Implement as two standalone module files (`gadget.py`, `ring_ops.py`) with functions that accept and return `PolynomialRing` instances, following the exact API signatures locked in CONTEXT.md. The key subtlety is in the gadget decomposition: VIA uses an approximate decomposition where `M ~ sum(M_i * round(q/B^i))` with signed balanced digits in `(-B/2, B/2]`, NOT the standard GSW base-B decomposition where the gadget vector is `[1, B, B^2, ...]`.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Two new files: `pir/primitives/gadget.py` (decomposition, reconstruction, gadget vector) and `pir/primitives/ring_ops.py` (embed, project, slot-indexed variants)
- Test files mirror source: `tests/primitives/test_gadget.py` and `tests/primitives/test_ring_ops.py`
- Update `pir/primitives/__init__.py` re-exports to include all new public API
- Update `pir/primitives/README.md` at phase end with new modules
- All functions are standalone (not methods on PolynomialRing)
- `protocols.py` unchanged in Phase 2 -- no Protocol growth, no Protocol wrappers
- Function type signatures serve as the contract; mypy enforces them
- VIA's gadget convention: g = [q/B, q/B^2, ..., q/B^l] (not Respire's base-z digits)
- `gadget_decompose(elem, base, depth)` returns `list[PolynomialRing]`
- `reconstruct(digits, q, base)` computes sum(M_i * round(q/B^i))
- `gadget_vector(q, base, depth)` returns `list[int]` = [round(q/B), ..., round(q/B^l)]
- Signed balanced digit convention: (-B/2, B/2] interval (open left, closed right)
- For even B=4: digits are {-1, 0, 1, 2}
- Stored as [0, q) via mod q reduction (PolynomialRing's existing invariant)
- Individual slot operations: `embed_at(elem, slot, d, target_n)` for iota_j and `project_at(elem, slot, target_n)` for pi_j
- Full operations: `embed(elems, target_n)` packs d elements and `project(elem, target_n)` extracts all d sub-polynomials
- VIA's definitions: iota_j sends f_i x^i -> f_i x^{d*i+j}, pi_j sends f_i x^i -> f_{d*i+j} x^i
- All primitives take raw parameters (base, depth, target_n, etc.), decoupled from PIRParams

### Claude's Discretion
- Internal decomposition algorithm implementation details
- Test parameter choices beyond the established tiny/small convention
- Exact rounding behavior for gadget vector computation (round vs floor vs ceil)
- Error handling for edge cases (d not dividing n1, base <= 1, etc.)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| ENC-07 | Approximate gadget decomposition with configurable base B and depth l (signed balanced representation) | Gadget decomposition algorithm from VIA Section 2.2 with VIA's approximate convention g=[q/B,...,q/B^l]; signed balanced digits from Respire's (-z/2, z/2] convention; reconstruction verifies M ~ sum(M_i * g_i) |
| RING-06 | Ring embedding iota: R_{n2} -> R_{n1} (coefficients spread by factor d = n1/n2) | VIA Section 3 page 7 embedding function iota_j: f_i x^i -> f_i x^{d*i+j}; VIA C++ `ring_embed` (line 246); Respire `include_dim` (line 340) |
| RING-07 | Ring projection pi: R_{n1} -> R_{n2}^d (extract d sub-polynomials) | VIA Section 3 page 7 projection function pi_j: f_i x^i -> f_{d*i+j} x^i; VIA C++ `ring_project` (line 274); Respire `project_dim` (line 332) |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PolynomialRing | Phase 1 | Ring element type for inputs/outputs | Existing foundation; all coefficient manipulation goes through this |
| Python stdlib only | 3.11+ | Integer arithmetic, list operations | Zero dependencies per project constraint |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | latest | Test framework | All test files |
| mypy | latest | Type checking (strict mode) | CI and development |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Standalone functions | Methods on PolynomialRing | Locked decision: standalone functions keep PolynomialRing focused on ring arithmetic |
| VIA approximate gadget | Standard GSW base-B decomposition | VIA's convention is required -- g=[q/B,...,q/B^l] not [1,B,...,B^{l-1}] |

## Architecture Patterns

### Recommended Project Structure
```
pir/primitives/
    __init__.py          # Updated re-exports
    ring.py              # Existing - PolynomialRing
    params.py            # Existing - PIRParams
    sampling.py          # Existing - DeterministicSampler
    gadget.py            # NEW - gadget_decompose, reconstruct, gadget_vector
    ring_ops.py          # NEW - embed, project, embed_at, project_at
    README.md            # Updated with new modules
tests/primitives/
    test_ring.py         # Existing
    test_params.py       # Existing
    test_sampling.py     # Existing
    test_gadget.py       # NEW
    test_ring_ops.py     # NEW
```

### Pattern 1: Standalone Module-Level Functions
**What:** All new operations are module-level functions, not methods on PolynomialRing.
**When to use:** Always for Phase 2 primitives (locked decision).
**Example:**
```python
# Source: CONTEXT.md locked decision + Phase 1 established pattern
def gadget_decompose(
    elem: PolynomialRing, base: int, depth: int
) -> list[PolynomialRing]:
    """Decompose ring element into signed balanced digits."""
    ...

def embed_at(
    elem: PolynomialRing, slot: int, d: int, target_n: int
) -> PolynomialRing:
    """Embed element at specific slot: iota_j."""
    ...
```

### Pattern 2: Coefficient-Level Manipulation via Properties
**What:** Access coefficients via `elem.coefficients`, manipulate as plain Python lists, construct results via `PolynomialRing.from_coefficients(coeffs, n, q)`. The `from_coefficients` constructor auto-reduces mod q.
**When to use:** All gadget and ring_ops functions.
**Example:**
```python
# Source: Existing ring.py pattern
coeffs = elem.coefficients  # Returns a copy, list[int]
# ... manipulate coeffs ...
result = PolynomialRing.from_coefficients(new_coeffs, n, q)
# Constructor auto-reduces mod q, so -3 mod q is handled correctly
```

### Pattern 3: Raw Parameter Passing (Decoupled from PIRParams)
**What:** Functions take raw integers (base, depth, target_n) not PIRParams. Higher-level callers extract from PIRParams at call sites.
**When to use:** All Phase 2 functions (locked decision).
**Example:**
```python
# Phase 2 function signature
def gadget_decompose(elem: PolynomialRing, base: int, depth: int) -> list[PolynomialRing]: ...

# Phase 3+ call site pattern (not implemented in Phase 2)
# gadget_decompose(m, params.gadget_base_1, params.gadget_depth_1)
```

### Anti-Patterns to Avoid
- **Adding methods to PolynomialRing:** Locked decision says standalone functions only. Do not add `elem.decompose()` or `elem.embed()`.
- **Growing protocols.py:** Locked decision says no Protocol growth in Phase 2.
- **Accepting PIRParams as parameter:** Functions must be decoupled; take raw integers.
- **Using float division for gadget vector:** Use Python integer arithmetic (`round(q / base**i)` or equivalent) to avoid float precision issues with large moduli. The Phase 1 decision used `-(-q1 // p)` for ceiling; follow the same integer-only discipline.
- **Forgetting mod q reduction on negative digits:** Signed balanced digits like -3 must be stored as `(-3) % q = q - 3` in [0, q). The PolynomialRing constructor handles this automatically via `c % q`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Mod q reduction | Custom reduction logic | `PolynomialRing.from_coefficients()` | Auto-reduces via constructor; handles negative values correctly |
| Zero-padding polynomials | Manual list padding | `PolynomialRing.from_coefficients()` | Constructor zero-pads to degree n automatically |
| Ring element creation | Direct `__init__` | `PolynomialRing.from_coefficients(coeffs, n, q)` | Validates n is power of 2, q > 0, reduces coefficients |

**Key insight:** The PolynomialRing constructor is the single point of truth for coefficient invariants. All Phase 2 functions should construct results through it, never bypass it.

## Common Pitfalls

### Pitfall 1: VIA vs GSW Gadget Convention Confusion
**What goes wrong:** Implementing standard GSW gadget g=[1, B, B^2, ...] instead of VIA's approximate gadget g=[q/B, q/B^2, ..., q/B^l].
**Why it happens:** Most lattice crypto literature uses GSW's convention. VIA Section 2.2 explicitly uses the approximate decomposition from [40].
**How to avoid:** The gadget vector is `[round(q/B), round(q/B^2), ..., round(q/B^l)]`. Decomposition produces M_i such that `M ~ sum(M_i * g_i)`. This is approximate (not exact) because rounding introduces error.
**Warning signs:** If `reconstruct(decompose(M)) == M` exactly for all M, you may be using the wrong convention. VIA's decomposition is approximate -- reconstruction recovers M within a small error bounded by the approximation.

### Pitfall 2: Signed Balanced Digit Interval Off-by-One
**What goes wrong:** Using [-B/2, B/2] (closed both sides) or (-B/2, B/2) (open both sides) instead of (-B/2, B/2] (open left, closed right).
**Why it happens:** Different papers use different conventions. Respire explicitly specifies (-z/2, z/2].
**How to avoid:** For even B=4, valid digits are {-1, 0, 1, 2} (not {-2, -1, 0, 1} and not {-1, 0, 1}). The digit B/2 IS included; the digit -B/2 is NOT included.
**Warning signs:** For B=4, if digit -2 appears or digit 2 never appears, the interval is wrong.

### Pitfall 3: Float Precision in Gadget Vector Computation
**What goes wrong:** Computing `round(q / B**i)` with floating-point division when q is large (e.g., 65537 or larger).
**Why it happens:** Python float has ~53 bits of precision; large integer ratios lose precision.
**How to avoid:** Use integer-only rounding: `round(q, B_i)` can be computed as `(q + B_i // 2) // B_i` for positive integers (banker's rounding may differ slightly). The VIA C++ code uses power-of-2 bases and bit shifts, avoiding this issue entirely.
**Warning signs:** Gadget vector values that differ by 1 from expected values at large moduli.

### Pitfall 4: Embed/Project Index Convention Mismatch
**What goes wrong:** Confusing which index is the slot index j vs the coefficient index i in the embedding/projection formulas.
**Why it happens:** VIA paper uses j in [d] for slot index, i for coefficient index. The mapping is `iota_j: f_i x^i -> f_i x^{d*i+j}` and `pi_j: f_i x^i -> f_{d*i+j} x^i`.
**How to avoid:** For embed_at (iota_j): the source element's i-th coefficient goes to position `d*i + j` in the target. For project_at (pi_j): extract coefficients at positions `d*i + j` from the source element.
**Warning signs:** Embed then project does not roundtrip correctly; slot 0 works but other slots produce garbage.

### Pitfall 5: Forgetting That VIA Uses j in [d] = {0, ..., d-1}
**What goes wrong:** Using 1-based slot indices instead of 0-based.
**Why it happens:** VIA paper says "for j in [d]" which is defined as {0, 1, ..., d-1} in Section 2 Preliminaries.
**How to avoid:** All slot indices are 0-based: j in range(d).
**Warning signs:** Off-by-one errors in coefficient placement during embedding.

### Pitfall 6: Respire vs VIA Embedding Notation
**What goes wrong:** Confusing Respire's kappa (single subring embedding) with VIA's slot-indexed iota_j.
**Why it happens:** Respire's `kappa: R_{d2} -> R_{d1}` maps `f_i x^i -> f_i x^{k*i}` (Eq 3.1), which is equivalent to VIA's `iota_0` (slot 0 only). VIA extends this to arbitrary slots with `iota_j`.
**How to avoid:** VIA's `iota_0` = Respire's `kappa`. VIA's `iota` (full embedding) = `sum_{j=0}^{d-1} iota_j(F_j)` = Respire's ring packing function Pi. Implement VIA's notation directly.
**Warning signs:** Only slot-0 embedding works; other slots silently misplace coefficients.

## Code Examples

Verified patterns from the VIA paper and reference implementations:

### Gadget Vector Construction
```python
# Source: VIA Section 2.2, gadget_vector g = [q/B, q/B^2, ..., q/B^l]
def gadget_vector(q: int, base: int, depth: int) -> list[int]:
    """Compute the VIA approximate gadget vector.

    Returns [round(q/B), round(q/B^2), ..., round(q/B^depth)].
    Uses integer-only rounding to avoid float precision issues.
    """
    result: list[int] = []
    for i in range(1, depth + 1):
        divisor = base ** i
        # Integer rounding: round(q / divisor) = (q + divisor // 2) // divisor
        val = (q + divisor // 2) // divisor
        result.append(val)
    return result
```

### Signed Balanced Digit Decomposition (Per-Coefficient)
```python
# Source: VIA Section 2.2 + Respire Section 2.1 digit convention
# Convention: (-B/2, B/2] -- for B=4, digits are {-1, 0, 1, 2}
#
# Algorithm per coefficient c (integer in [0, q)):
# 1. Lift to centered representation: c' in (-q/2, q/2]
# 2. For each level i from 1 to l:
#    - Compute digit d_i = c' mod B, centered to (-B/2, B/2]
#    - Subtract d_i from c'
#    - Divide c' by B (exact since d_i was subtracted)
#    - The digit d_i is the i-th decomposition component
#
# The result satisfies: c' ~ sum(d_i * round(q / B^i))
#
# Note: This is APPROXIMATE because the gadget vector entries
# are rounded values of q/B^i, not exact.
```

### VIA C++ Gadget Decomposition (Reference Pattern)
```python
# Source: VIA C++ functions.cpp lines 229-242 (simplified scalar loop)
# The C++ does per-coefficient:
#   1. Add HALF_BASE_POW_LEV = B^l / 2 (to center)
#   2. Right-shift by (log_q - log_B * l) bits
#   3. For each level: extract base-B digit, sign-extend, shift right
#
# In Python without bit tricks, the equivalent is:
# For each coefficient c:
#   c_shifted = (c + base**depth // 2) >> (log_q - log_base * depth)
#   for level in range(depth):
#       digit = c_shifted & (base - 1)  # low bits
#       digit = digit if digit <= base//2 else digit - base  # sign balance
#       c_shifted = (c_shifted + base//2) >> log_base  # carry and shift
```

### Ring Embedding (iota_j)
```python
# Source: VIA paper Section 3 page 7
# iota_j: R_{n2} -> R_{n1}, maps f_i x^i -> f_i x^{d*i+j}
# where d = n1/n2
#
# VIA C++ (functions.cpp line 246-253):
#   void ring_embed(deg_src, deg_dst, idx, src, dst):
#       temp = deg_dst / deg_src  // this is d
#       fill dst with zeros
#       for i in range(deg_src):
#           dst[idx + i * temp] = src[i]
#
def embed_at(
    elem: PolynomialRing, slot: int, d: int, target_n: int
) -> PolynomialRing:
    """Embed elem into slot j of the larger ring.

    iota_j: f_i x^i -> f_i x^{d*i+j}
    """
    coeffs = elem.coefficients
    n2 = elem.degree
    q = elem.modulus
    result = [0] * target_n
    for i in range(n2):
        result[d * i + slot] = coeffs[i]
    return PolynomialRing.from_coefficients(result, target_n, q)
```

### Ring Projection (pi_j)
```python
# Source: VIA paper Section 3 page 7
# pi_j: R_{n1} -> R_{n2}, maps f_i x^i -> f_{d*i+j} x^i
# where d = n1/n2, extracts every d-th coefficient starting at offset j
#
# Respire (int_mod_cyclo.rs line 332-338):
#   fn project_dim<D_SMALL>(&self) -> IntModCyclo<D_SMALL, N>:
#       self.coeff.iter().step_by(D / D_SMALL).copied().collect()
#   // Note: Respire's project_dim is equivalent to pi_0 (slot 0 only)
#
def project_at(
    elem: PolynomialRing, slot: int, target_n: int
) -> PolynomialRing:
    """Project elem to extract slot j sub-polynomial.

    pi_j: f_i x^i -> f_{d*i+j} x^i
    """
    coeffs = elem.coefficients
    n1 = elem.degree
    q = elem.modulus
    d = n1 // target_n
    result = [coeffs[d * i + slot] for i in range(target_n)]
    return PolynomialRing.from_coefficients(result, target_n, q)
```

### Full Embed and Project
```python
# Source: VIA paper Section 3 page 7
# iota: R_{n2,q}^d -> R_{n1,q}, defined as sum_{j=0}^{d-1} iota_j(F_j)
# pi: R_{n1,q} -> R_{n2,q}^d, defined as (pi_0(F), ..., pi_{d-1}(F))

def embed(elems: list[PolynomialRing], target_n: int) -> PolynomialRing:
    """Pack d elements into one element of the larger ring."""
    d = len(elems)
    # Sum of embed_at for each slot
    ...

def project(elem: PolynomialRing, target_n: int) -> list[PolynomialRing]:
    """Extract d sub-polynomials from element of larger ring."""
    d = elem.degree // target_n
    return [project_at(elem, j, target_n) for j in range(d)]
```

### Roundtrip Properties
```python
# Source: VIA paper + Respire Section 3 (Eq 3.1-3.2)
#
# Property 1: pi(iota(F_0, ..., F_{d-1})) == (F_0, ..., F_{d-1})
#   Embedding then projecting recovers the original elements exactly.
#
# Property 2: iota(pi(F)) != F in general
#   Projecting then embedding loses information (non-slot coefficients zeroed).
#   But: iota(pi_0(F)) places F's slot-0 coefficients correctly.
#
# Property 3 (from Respire): kappa^{-1}(kappa(f)) = f for all f in R_{n2}
#   Which is iota_0 then pi_0 roundtrips. This is exact.
#
# Property 4: For single-slot operations:
#   project_at(embed_at(f, j, d, n1), j, n2) == f
#   project_at(embed_at(f, j, d, n1), k, n2) == 0  for k != j
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| GSW base-B gadget [1, B, B^2, ...] | VIA approximate gadget [q/B, q/B^2, ..., q/B^l] | VIA paper (2025) | Gadget product multiplies decomposed digits by rounded q/B^i values |
| Single subring embedding (kappa) | Slot-indexed embedding (iota_j) | VIA extends Respire's notation | Enables record packing at arbitrary slots, not just slot 0 |
| Exact gadget decomposition | Approximate decomposition | VIA Section 2.2 | Reconstruction has small bounded error; sufficient for PIR correctness |

**Important distinction:** The VIA C++ reference implementation uses power-of-2 bases with bit-shift operations for efficiency. Our Python reference uses arbitrary integer bases for generality and clarity, matching the paper's mathematical description.

## Open Questions

1. **Rounding behavior for gadget_vector**
   - What we know: VIA C++ uses bit shifts (assumes power-of-2 bases). Python's `round()` uses banker's rounding (round half to even). Integer formula `(q + d // 2) // d` always rounds half up.
   - What's unclear: Which rounding convention to use when q/B^i falls exactly on a half-integer.
   - Recommendation: Use integer rounding `(q + divisor // 2) // divisor` for consistency. For the test parameters used in this project, exact half-integer cases are unlikely, but the formula should be deterministic. This falls under "Claude's Discretion" per CONTEXT.md.

2. **Error bound on approximate reconstruction**
   - What we know: `reconstruct(decompose(M))` does not exactly equal M. The error is bounded by the rounding in gadget vector entries.
   - What's unclear: The exact error bound formula.
   - Recommendation: Test that `|reconstruct(decompose(M)) - M|` (per coefficient, in centered representation) is small relative to q. For correctness verification, check that reconstruction recovers M within the gadget approximation, not that it is exact. The test should verify the coefficients of the difference are bounded.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest, from pyproject.toml dev deps) |
| Config file | `pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `python -m pytest tests/primitives/test_gadget.py tests/primitives/test_ring_ops.py -x -q` |
| Full suite command | `python -m pytest tests/ -x -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ENC-07a | gadget_vector returns correct [round(q/B), ..., round(q/B^l)] | unit | `python -m pytest tests/primitives/test_gadget.py::TestGadgetVector -x` | No -- Wave 0 |
| ENC-07b | gadget_decompose produces signed balanced digits in (-B/2, B/2] | unit | `python -m pytest tests/primitives/test_gadget.py::TestGadgetDecompose -x` | No -- Wave 0 |
| ENC-07c | reconstruct(decompose(M)) recovers M within approximation error | unit | `python -m pytest tests/primitives/test_gadget.py::TestReconstruct -x` | No -- Wave 0 |
| ENC-07d | Decomposition works with multiple base/depth parameter combinations | unit | `python -m pytest tests/primitives/test_gadget.py::TestParameterVariations -x` | No -- Wave 0 |
| RING-06a | embed_at(f, j, d, n1) places coefficients at positions d*i+j | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestEmbedAt -x` | No -- Wave 0 |
| RING-06b | embed(elems, target_n) packs d elements correctly | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestEmbed -x` | No -- Wave 0 |
| RING-07a | project_at(f, j, n2) extracts coefficients from positions d*i+j | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestProjectAt -x` | No -- Wave 0 |
| RING-07b | project(f, target_n) extracts all d sub-polynomials | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestProject -x` | No -- Wave 0 |
| RING-06+07 | embed then project roundtrip recovers original elements | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestRoundtrip -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/primitives/test_gadget.py tests/primitives/test_ring_ops.py -x -q`
- **Per wave merge:** `python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_gadget.py` -- covers ENC-07 (gadget_vector, gadget_decompose, reconstruct)
- [ ] `tests/primitives/test_ring_ops.py` -- covers RING-06, RING-07 (embed_at, project_at, embed, project, roundtrip)
- [ ] No framework install needed -- pytest already in dev dependencies
- [ ] No new conftest fixtures needed -- existing `ring_params`, `small_ring_params` from `tests/conftest.py` are sufficient

## Sources

### Primary (HIGH confidence)
- VIA paper (refs/2025-2074-3.pdf) Section 2.2 pages 5-6 -- Approximate gadget decomposition definition, gadget vector g=[q/B,...,q/B^l], RLev/RGSW definitions
- VIA paper Section 3 page 7 -- Ring embedding iota_j and projection pi_j definitions, slot indexing, full embedding/projection
- VIA C++ implementation (refs/VIA/src/functions.cpp) lines 176-277 -- GadgetDecomposition*, ring_embed, ring_project implementations
- Respire paper (refs/2024-1165-3.pdf) Section 2.1 page 4 -- Gadget matrix definition, signed balanced digit convention (-z/2, z/2]
- Respire paper Section 3 pages 6-7 -- Subring embedding kappa (Eq 3.1), dimension reduction kappa^{-1} (Eq 3.2), ring packing Pi (Eq 3.3)
- Respire Rust implementation (refs/respire/src/math/gadget.rs) -- IntModDecomposition with signed balanced digits, gadget_inverse
- Respire Rust implementation (refs/respire/src/math/int_mod_cyclo.rs) lines 332-352 -- project_dim (step_by for projection), include_dim (interleave zeros for embedding)
- Existing codebase: `pir/primitives/ring.py` -- PolynomialRing class, from_coefficients, coefficients property, mod q auto-reduction
- Existing codebase: `pir/primitives/params.py` -- PIRParams with gadget_base_1, gadget_depth_1, d property

### Secondary (MEDIUM confidence)
- VIA C++ (refs/VIA/src/core.hpp) lines 89-123 -- Concrete gadget parameter values showing multiple base/depth configurations

### Tertiary (LOW confidence)
- None

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- No new dependencies; pure Python integer arithmetic on existing PolynomialRing
- Architecture: HIGH -- Module layout, API signatures, and parameter passing all locked in CONTEXT.md with clear mathematical definitions from the papers
- Pitfalls: HIGH -- Cross-verified between VIA paper, VIA C++ implementation, Respire paper, and Respire Rust implementation; all pitfalls verified against actual code

**Research date:** 2026-03-09
**Valid until:** 2026-04-09 (stable mathematical primitives, no library version concerns)
