---
phase: 14-test-vectors-and-demo
plan: 01
subsystem: testing
tags: [pir, via, demo, communication-sizes, test-vectors, migration]

# Dependency graph
requires:
  - phase: 13-via-server-and-protocol-tests
    provides: VIA Server implementation and e2e tests
provides:
  - VIA-C artifacts migrated to package-scoped locations
  - VIA communication size computation module (pir/via/sizes.py)
  - VIA demo script with timing and communication breakdown (pir/via/demo.py)
affects: [14-02, via-documentation]

# Tech tracking
tech-stack:
  added: []
  patterns: [formula-based size computation, per-step pipeline timing]

key-files:
  created:
    - pir/via/sizes.py
    - pir/via/demo.py
  modified:
    - pir/via_c/demo.py (moved from root demo.py)
    - tests/via_c/vectors/e2e_roundtrip.json (moved from tests/vectors/)
    - tests/via_c/vectors/pipeline_steps.json (moved from tests/vectors/)
    - tests/via_c/test_vectors.py
    - pir/README.md
    - pir/via_c/README.md

key-decisions:
  - "VIA sizes uses _bits_per_rgsw (2 * RLev) since VIA queries are direct RGSW ciphertexts, not compressed LWE"
  - "VIA answer_size_bits uses asymmetric q3/q4 moduli (mask at q3, body at q4), distinct from VIA-C symmetric RLWE"
  - "VIA demo uses Client(params, I, J) constructor and client.setup(sampler) without key material args"

patterns-established:
  - "Package-scoped demos: protocol demos live in their package directory (pir/via/demo.py, pir/via_c/demo.py)"
  - "Package-scoped vectors: test vectors live under their protocol test directory (tests/via_c/vectors/)"

requirements-completed: [VEC-02]

# Metrics
duration: 5min
completed: 2026-04-07
---

# Phase 14 Plan 01: VIA-C Migration and VIA Demo Summary

**VIA-C artifacts migrated to package-scoped locations, VIA sizes module computes formula-based communication sizes with 0 B offline communication, VIA demo runs end-to-end with 6-step pipeline timing and query component breakdown**

## Performance

- **Duration:** 5 min
- **Started:** 2026-04-07T22:00:47Z
- **Completed:** 2026-04-07T22:05:38Z
- **Tasks:** 2
- **Files modified:** 9

## Accomplishments
- Migrated VIA-C demo and test vectors to package-scoped locations with all references updated
- Created pir/via/sizes.py with formula-based VIA communication size computation (public_param = 0 bits)
- Created pir/via/demo.py with per-step timing, query component breakdown, and 0 B offline communication display

## Task Commits

Each task was committed atomically:

1. **Task 1: Migrate VIA-C artifacts and create VIA sizes module** - `a237aeb` (feat)
2. **Task 2: Create VIA demo script** - `562fb82` (feat)

## Files Created/Modified
- `pir/via/sizes.py` - Formula-based VIA communication size computation (query, answer, public_param)
- `pir/via/demo.py` - VIA PIR demo with timing, 6-step pipeline breakdown, communication sizes
- `pir/via_c/demo.py` - Moved from root demo.py (no content changes)
- `tests/via_c/vectors/e2e_roundtrip.json` - Moved from tests/vectors/
- `tests/via_c/vectors/pipeline_steps.json` - Moved from tests/vectors/
- `tests/via_c/test_vectors.py` - Updated VECTORS_DIR path for new vector location
- `pir/README.md` - Updated demo and vector file references
- `pir/via_c/README.md` - Updated demo file reference

## Decisions Made
- VIA sizes uses `_bits_per_rgsw` helper since VIA sends direct RGSW ciphertexts (no LWE compression)
- VIA `answer_size_bits` computes asymmetric sizes (mask at q3, body at q4) unlike VIA-C's symmetric RLWE at q3
- Demo uses VIA Client constructor `Client(params, I, J)` and `setup(sampler)` without key material arguments

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
- Worktree was on an older branch without VIA module files; resolved by merging main before running verifications

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- VIA demo and sizes module ready for phase 14-02 (VIA test vectors)
- All VIA-C artifacts confirmed working at new locations (9 tests pass)

## Self-Check: PASSED

All created files verified present. All commit hashes verified in git log.

---
*Phase: 14-test-vectors-and-demo*
*Completed: 2026-04-07*
