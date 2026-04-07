---
phase: 13-via-server-and-protocol-tests
plan: 01
subsystem: server
tags: [via, pir, server, dmux, cmux, ring-switch, modswitch, pipeline]

# Dependency graph
requires:
  - phase: 12-via-client
    provides: VIAQuery, VIAAnswer types, Client class, decrypt_asymmetric
provides:
  - VIA Server class with 6-step Answer pipeline (pir/via/server.py)
  - 6 module-level helper functions for pipeline steps
  - 12 unit tests covering all pipeline helpers and constructor
  - Server added to pir/via/__init__.py re-exports
affects: [13-via-server-and-protocol-tests, 14-test-vectors-and-demo]

# Tech tracking
tech-stack:
  added: []
  patterns: [module-level helper functions with SEC/DEV comments, TDD red-green]

key-files:
  created:
    - pir/via/server.py
    - tests/via/test_server.py
  modified:
    - pir/via/__init__.py

key-decisions:
  - "Ring switch before CMux (step 4 before step 5) per VIA Figure 4 -- key SRV-02 structural difference from VIA-C"
  - "6 module-level _helper functions extracted for independent unit testing per D-06"
  - "FirstDim extracted as standalone _first_dim helper (not inlined in answer()) for unit testability"

patterns-established:
  - "VIA server pipeline follows same SEC/DEV comment convention as VIA-C server"
  - "Each pipeline step is a module-level function prefixed with _ for testability"

requirements-completed: [SRV-01, SRV-02, TST-01]

# Metrics
duration: 3min
completed: 2026-04-07
---

# Phase 13 Plan 01: VIA Server Summary

**VIA Server with 6-step Answer pipeline: DMux, ModSwitch, FirstDim, RingSwitch (per-column before CMux), CMux in R_{n2,q2}, final asymmetric ModSwitch**

## Performance

- **Duration:** 3 min
- **Started:** 2026-04-07T20:31:02Z
- **Completed:** 2026-04-07T20:34:53Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- VIA Server class implementing the complete 6-step Answer pipeline from Figure 4
- Ring switch happens before CMux (step 4 before step 5), so CMux operates in small ring R_{n2,q2} -- satisfying SRV-02
- 12 unit tests covering all 6 pipeline helpers plus constructor and PIRServer protocol conformance
- 43 total VIA tests pass (params + client + server), mypy --strict clean

## Task Commits

Each task was committed atomically:

1. **Task 1: Write failing tests for VIA Server** - `5e9cafc` (test)
2. **Task 2: Implement VIA Server to pass all unit tests** - `fc2ecec` (feat)

_TDD approach: RED phase (failing imports) then GREEN phase (all 12 tests pass)_

## Files Created/Modified
- `pir/via/server.py` - VIA Server class with 6-step Answer pipeline and 6 module-level helper functions
- `tests/via/test_server.py` - 12 unit tests across 7 test classes for server helpers
- `pir/via/__init__.py` - Added Server to re-exports

## Decisions Made
- Ring switch before CMux per VIA Figure 4 (SRV-02) -- confirmed structural difference from VIA-C
- FirstDim extracted as standalone `_first_dim` function for unit testability
- c_sel not mod-switched (already at q2 per D-04) -- unlike VIA-C
- c_rot used as DMux seed (per D-01) -- no trivial_ct, no CRot step

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Server implementation complete, ready for end-to-end tests (13-02-PLAN.md)
- All 6 pipeline helpers independently testable
- VIA module exports: Client, Server, TOY_PARAMS, REALISTIC_PARAMS, all types

## Self-Check: PASSED

- FOUND: pir/via/server.py
- FOUND: tests/via/test_server.py
- FOUND: 13-01-SUMMARY.md
- FOUND: commit 5e9cafc (Task 1)
- FOUND: commit fc2ecec (Task 2)

---
*Phase: 13-via-server-and-protocol-tests*
*Completed: 2026-04-07*
