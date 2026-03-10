---
phase: 05-homomorphic-gates
plan: 02
subsystem: crypto
tags: [cmux-tree, dmux-tree, crot, homomorphic-gates, test-coverage, documentation]

# Dependency graph
requires:
  - phase: 05-homomorphic-gates
    plan: 01
    provides: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw gate functions
provides:
  - Complete test coverage for all 7 gate functions (16 tests total)
  - TestCMuxTree, TestDMuxTree, TestCRot test classes
  - gates.py documentation in primitives README
affects: [07-query-decomp, 08-protocol-integration]

# Tech tracking
tech-stack:
  added: []
  patterns: [msb-first-dmux-tree-bit-ordering, bottom-up-cmux-tree-lsb-first]

key-files:
  created: []
  modified: [tests/primitives/test_gates.py, pir/primitives/README.md]

key-decisions:
  - "DMux tree uses MSB-first bit ordering: bits[0] is the MSB controlling the first split, not LSB"
  - "CMux tree uses LSB-first bit ordering: bits[0] pairs adjacent elements at the bottom level"

patterns-established:
  - "Tree bit ordering asymmetry: cmux_tree (bottom-up) has LSB-first, dmux_tree (top-down) has MSB-first"

requirements-completed: [GATE-02, GATE-04, GATE-05, TEST-03]

# Metrics
duration: 3min
completed: 2026-03-10
---

# Phase 5 Plan 02: Gate Tests and Documentation Summary

**Complete test coverage for cmux_tree, dmux_tree, and crot with 8 new tests verifying tree selection, distribution, and controlled rotation correctness**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-10T06:19:55Z
- **Completed:** 2026-03-10T06:23:31Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments
- cmux_tree correctly selects from 4 inputs (index 0 and index 3) with 2 encrypted select bits
- dmux_tree correctly distributes to 4 positions (index 0 and index 2) with MSB-first bit ordering
- crot correctly composes CMux calls to rotate by 1, 2, and 3 positions using encrypted rotation bits
- All 265 tests pass (16 gate tests + 249 existing) with no regressions

## Task Commits

Each task was committed atomically:

1. **Task 1: Add tree variant and CRot tests** - `7133e09` (test)
2. **Task 2: Update re-exports and README documentation** - `1dfa6e3` (docs)

## Files Created/Modified
- `tests/primitives/test_gates.py` - Added TestCMuxTree (3 tests), TestDMuxTree (2 tests), TestCRot (3 tests), updated imports
- `pir/primitives/README.md` - Added gates.py section with purpose, public API list, and CMux usage example

## Decisions Made
- **DMux tree MSB-first bit ordering:** The dmux_tree processes bits top-down, meaning bits[0] controls the first split and is the MSB of the output index. For index 2 (0b10), the control bits are [1, 0] not [0, 1]. This is the natural consequence of the top-down tree structure where the first bit creates the first level of branching.
- **CMux tree LSB-first bit ordering:** The cmux_tree processes bits bottom-up, meaning bits[0] pairs adjacent elements at the leaf level and is the LSB of the selected index. This asymmetry between cmux_tree and dmux_tree comes from their opposite traversal directions.
- **Re-exports already complete:** The __init__.py re-exports were already set up correctly in 05-01, so no changes needed to __init__.py in this plan.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed dmux_tree index-2 test bit ordering**
- **Found during:** Task 1 (test writing)
- **Issue:** Plan specified index 2 = 0b10 with bit 0 (LSB) = 0, bit 1 = 1, but dmux_tree uses MSB-first ordering where bits[0] is the MSB. With [0, 1] the message goes to position 1, not position 2.
- **Fix:** Changed control bits for index 2 from [0, 1] to [1, 0] (MSB-first: bit 0 = 1, bit 1 = 0)
- **Files modified:** tests/primitives/test_gates.py
- **Verification:** test_dmux_tree_distributes_to_index_2 passes with corrected bit ordering
- **Committed in:** 7133e09

---

**Total deviations:** 1 auto-fixed (1 bug in test specification)
**Impact on plan:** Corrected the bit ordering convention in the test. The implementation was already correct; only the test's bit assignment needed fixing.

## Issues Encountered
None beyond the deviation documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 5 complete: all 7 gate functions implemented with full test coverage (16 tests)
- Ready for Phase 6 (if exists) or Phase 7 (QueryDecomp) which will import rlwe_to_rgsw
- Ready for Phase 8 (protocol integration) which will import cmux_tree, dmux_tree, crot

## Self-Check: PASSED

- All 2 modified files exist (test_gates.py, README.md)
- Both commits verified (7133e09, 1dfa6e3)
- All 16 gate tests pass
- All 265 total tests pass
- All 7 gate functions importable from pir.primitives

---
*Phase: 05-homomorphic-gates*
*Completed: 2026-03-10*
