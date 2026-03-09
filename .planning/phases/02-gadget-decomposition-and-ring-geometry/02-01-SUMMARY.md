---
phase: 02-gadget-decomposition-and-ring-geometry
plan: 01
subsystem: crypto-primitives
tags: [gadget-decomposition, signed-balanced-digits, ring-arithmetic, via-section-2.2]

# Dependency graph
requires:
  - phase: 01-ring-foundation
    provides: PolynomialRing with from_coefficients, coefficients, arithmetic operators
provides:
  - gadget_vector function for VIA approximate gadget vector construction
  - gadget_decompose function for signed balanced digit decomposition
  - reconstruct function for roundtrip verification
affects: [03-encryption-primitives, 04-ring-switching]

# Tech tracking
tech-stack:
  added: []
  patterns: [scale-then-extract decomposition, MSB-first digit ordering, integer-only rounding]

key-files:
  created:
    - pir/primitives/gadget.py
    - tests/primitives/test_gadget.py
  modified:
    - pir/primitives/__init__.py

key-decisions:
  - "Scale-then-extract algorithm: scale coefficient to B^l range before digit extraction, matching VIA C++ approach"
  - "MSB-first digit ordering: result[0] multiplies g[0]=q/B (largest gadget entry), reversed from extraction order"
  - "Integer-only rounding for scaling: (|c|*B^l + q//2) // q avoids float precision loss"

patterns-established:
  - "VIA approximate decomposition: scale c to B^l/q range, extract base-B digits, reverse to match gadget vector"
  - "Error bound convention: per-coefficient centered error bounded by q/B^l + 1"

requirements-completed: [ENC-07]

# Metrics
duration: 7min
completed: 2026-03-09
---

# Phase 2 Plan 01: Gadget Decomposition Summary

**VIA approximate gadget decomposition with scale-then-extract algorithm, signed balanced digits in (-B/2, B/2], and MSB-first ordering matching gadget vector g=[q/B, ..., q/B^l]**

## Performance

- **Duration:** 7 min
- **Started:** 2026-03-09T22:10:40Z
- **Completed:** 2026-03-09T22:17:49Z
- **Tasks:** 3 (TDD red/green/refactor)
- **Files modified:** 3

## Accomplishments
- Implemented gadget_vector with integer-only rounding for arbitrary moduli
- Implemented gadget_decompose with correct VIA convention (scale-then-extract, not standard base-B decomposition)
- Implemented reconstruct for roundtrip verification with bounded approximation error
- Updated __init__.py re-exports for public API access
- 28 new tests covering known values, digit ranges, zero elements, roundtrips, and parameter variations

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): Failing tests** - `92121d3` (test)
2. **Task 2 (GREEN): Implementation** - `c785373` (feat)
3. **Task 3 (REFACTOR): __init__.py update** - `cddf639` (refactor)

## Files Created/Modified
- `pir/primitives/gadget.py` - gadget_vector, gadget_decompose, reconstruct functions
- `tests/primitives/test_gadget.py` - 28 tests across 4 test classes
- `pir/primitives/__init__.py` - Added re-exports for gadget module public API

## Decisions Made
- **Scale-then-extract algorithm:** The naive approach of extracting base-B digits directly from the centered coefficient and then multiplying by VIA's gadget entries produces large errors because the digit-to-gadget-entry mapping is misaligned. The correct approach (matching VIA C++ functions.cpp) scales each coefficient to the B^l range first: `val = round(c * B^l / q)`, then extracts standard signed balanced base-B digits.
- **MSB-first digit ordering:** Base-B digit extraction produces digits LSB first, but the gadget vector g=[q/B, q/B^2, ..., q/B^l] has the largest entry first. The output list is reversed so result[0] (most significant digit) multiplies g[0]=q/B.
- **Integer-only rounding for scaling:** Uses `(|c| * B^l + q // 2) // q` with sign preservation, avoiding float precision issues for large moduli (tested with 2^40+1).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed decomposition algorithm: scale-then-extract with reversed ordering**
- **Found during:** Task 2 (GREEN - implementation)
- **Issue:** Initial implementation used standard base-B digit extraction of centered coefficient without scaling, producing large reconstruction errors (up to ~q/2). The plan's pseudocode described the standard approach which doesn't match VIA's approximate convention.
- **Fix:** Implemented scale-then-extract algorithm from VIA C++ reference: scale coefficient to B^l range before digit extraction, then reverse digit ordering to match gadget vector. Per-coefficient error now bounded by q/B^l + 1.
- **Files modified:** pir/primitives/gadget.py
- **Verification:** All 28 tests pass, manual verification for all q=17 values shows max error = 1
- **Committed in:** c785373 (GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug fix)
**Impact on plan:** Essential correction. The plan's research noted the VIA vs GSW convention difference but the pseudocode in the research section for per-coefficient decomposition described standard base-B extraction without the scaling step. The VIA C++ reference implementation confirmed the correct algorithm.

## Issues Encountered
None beyond the deviation noted above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- gadget_vector, gadget_decompose, and reconstruct ready for Phase 3 RLev/RGSW construction
- Phase 2 Plan 02 (ring embedding/projection) can proceed independently

---
*Phase: 02-gadget-decomposition-and-ring-geometry*
*Completed: 2026-03-09*
