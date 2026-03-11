---
phase: 09-test-vectors-demo-and-validation
plan: 01
subsystem: testing
tags: [communication-sizes, demo, timing, argparse, integer-arithmetic]

# Dependency graph
requires:
  - phase: 08-via-c-protocol-integration
    provides: "Client, Server, PIRParams, TOY_PARAMS, REALISTIC_PARAMS"
provides:
  - "Communication size computation module (pir/via_c/sizes.py)"
  - "Demo script with timing and size reporting (demo.py)"
  - "Re-exports of size functions from pir.via_c"
affects: [09-test-vectors-demo-and-validation]

# Tech tracking
tech-stack:
  added: [math (stdlib), argparse (stdlib), time (stdlib)]
  patterns: [formula-based-size-computation, bit_length-for-modulus-bits]

key-files:
  created:
    - pir/via_c/sizes.py
    - demo.py
    - tests/via_c/test_sizes.py
  modified:
    - pir/via_c/__init__.py

key-decisions:
  - "int.bit_length() for modulus bit width instead of math.log2 (exact integer, no float precision issues)"
  - "Verbose mode re-implements Answer pipeline inline with per-step timing"

patterns-established:
  - "Size functions return dicts with total_bits, total_bytes, and component breakdowns"
  - "Demo follows rms24-plinko-spec format_bytes/format_time pattern"

requirements-completed: [DIAG-02, DIAG-03]

# Metrics
duration: 6min
completed: 2026-03-11
---

# Phase 9 Plan 1: Communication Sizes and Demo Summary

**Formula-based communication size module (query/answer/public-params) with integer-only arithmetic, plus end-to-end demo script with timing and 7-step pipeline breakdown**

## Performance

- **Duration:** 6 min
- **Started:** 2026-03-11T09:55:31Z
- **Completed:** 2026-03-11T10:01:34Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Created pir/via_c/sizes.py with 3 public functions for communication size computation using exact integer arithmetic
- Created demo.py following rms24-plinko-spec pattern with timing, size reporting, and --realistic/--verbose/--queries flags
- 18 unit tests covering both TOY_PARAMS and REALISTIC_PARAMS, including component breakdown validation
- All size functions re-exported from pir.via_c for convenient access

## Task Commits

Each task was committed atomically:

1. **Task 1: Create sizes.py communication size module** (TDD)
   - `23c1468` (test: add failing tests for communication size functions)
   - `581b17a` (feat: implement communication size module and re-exports)
2. **Task 2: Create demo.py script** - `36b1dac` (feat: create demo.py with timing and communication sizes)

_TDD task had RED and GREEN commits._

## Files Created/Modified
- `pir/via_c/sizes.py` - Communication size computation: query_size_bits, answer_size_bits, public_param_size_bits
- `demo.py` - End-to-end PIR demo with timing, size reporting, and CLI flags
- `tests/via_c/test_sizes.py` - 18 tests covering component breakdown, byte consistency, realistic params
- `pir/via_c/__init__.py` - Added re-exports for 3 size functions

## Decisions Made
- Used `int.bit_length()` instead of `math.ceil(math.log2(q))` for modulus bit width computation to avoid float precision issues with large moduli (e.g., q1 ~2^75 for realistic params)
- Verbose mode re-implements the 7-step Answer pipeline inline with per-step timing rather than modifying Server.answer, keeping production code clean
- `math.ceil(math.log2(x))` used only for small values (num_rows, num_cols, d) where float precision is not a concern

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Size functions available for test vector validation code (Plan 02)
- Demo script demonstrates end-to-end protocol correctness
- Ready for Plan 02: test vector JSON files and validation tests

## Self-Check: PASSED

- pir/via_c/sizes.py: FOUND
- demo.py: FOUND
- tests/via_c/test_sizes.py: FOUND
- pir/via_c/__init__.py: FOUND (modified)
- Commit 23c1468: FOUND
- Commit 581b17a: FOUND
- Commit 36b1dac: FOUND
- Tests: 18 passed, 0 failed
- Demo: runs successfully with --queries 1 and --queries 3

---
*Phase: 09-test-vectors-demo-and-validation*
*Completed: 2026-03-11*
