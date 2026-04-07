---
phase: 14-test-vectors-and-demo
plan: 02
subsystem: testing
tags: [test-vectors, deterministic, shake-256, json, cross-implementation, via]

# Dependency graph
requires:
  - phase: 13-via-server-and-protocol-tests
    provides: VIA Server 6-step pipeline and e2e integration tests
provides:
  - VIA deterministic test vectors (e2e roundtrip + pipeline intermediates)
  - VIA test vector verification test suite
affects: [14-03-demo, future-cross-impl-validation]

# Tech tracking
tech-stack:
  added: []
  patterns: [deterministic-seeding-via-shake256, two-key-pipeline-instrumentation]

key-files:
  created:
    - tests/via/vectors/e2e_roundtrip.json
    - tests/via/vectors/pipeline_steps.json
    - tests/via/test_vectors.py
  modified: []

key-decisions:
  - "Two-key pipeline instrumentation: sk1 for steps 1-3 (DMux, ModSwitch, FirstDim), sk2 for steps 4-6 (RingSwitch, CMux, FinalModSwitch)"
  - "4 e2e vectors covering indices 0, 5, 10, 15 (first, N//3, 2N//3, last)"
  - "Pipeline vectors use single index 0 with all 6 step intermediates"

patterns-established:
  - "VIA test vector JSON structure mirrors VIA-C but with 6 steps and no ck_base/ck_depth"
  - "Pipeline instrumentation helper as module-level function for test reuse"

requirements-completed: [VEC-01]

# Metrics
duration: 2min
completed: 2026-04-07
---

# Phase 14 Plan 02: VIA Test Vectors Summary

**Deterministic VIA test vectors (4 e2e roundtrip + 6-step pipeline intermediates) with two-key decryption verification**

## Performance

- **Duration:** 2 min
- **Started:** 2026-04-07T22:01:29Z
- **Completed:** 2026-04-07T22:04:00Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Generated 4 deterministic e2e roundtrip vectors covering boundary and interior indices
- Generated 6-step pipeline intermediate vectors with decrypted plaintexts at every Answer stage
- Created test suite that reproduces and validates all vectors, confirming cross-implementation compatibility

## Task Commits

Each task was committed atomically:

1. **Task 1: Generate VIA test vector JSON files** - `ade5f2b` (feat)
2. **Task 2: Create VIA test vector verification tests** - `93a6bcb` (test)

## Files Created/Modified
- `tests/via/vectors/e2e_roundtrip.json` - 4 e2e roundtrip test vectors with TOY_PARAMS
- `tests/via/vectors/pipeline_steps.json` - 6-step pipeline intermediate decrypted plaintexts
- `tests/via/test_vectors.py` - 8 tests: vector existence, param matching, roundtrip, pipeline reproduction

## Decisions Made
- Two-key pipeline instrumentation: sk1 (rekeyed to q2) for steps 1-3, sk2 for steps 4-6
- Step 6 uses decrypt_asymmetric (q3/q4 split moduli) unlike VIA-C symmetric decrypt
- Generator script run once and deleted (not committed to repo)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Known Stubs

None - all vectors contain real data, all tests exercise the full protocol pipeline.

## Next Phase Readiness
- VIA test vectors complete, ready for demo script (14-03)
- All 8 tests pass, confirming deterministic reproducibility

## Self-Check: PASSED

---
*Phase: 14-test-vectors-and-demo*
*Completed: 2026-04-07*
