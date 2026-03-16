---
phase: 02-gadget-decomposition-and-ring-geometry
plan: 02
subsystem: crypto-primitives
tags: [ring-embedding, ring-projection, iota, pi, via-section-3, polynomial-mapping]

# Dependency graph
requires:
  - phase: 01-ring-foundation
    provides: PolynomialRing with from_coefficients, coefficients, zero, arithmetic operators
  - phase: 02-gadget-decomposition-and-ring-geometry
    plan: 01
    provides: gadget_vector, gadget_decompose, reconstruct in pir/primitives/gadget.py
provides:
  - embed_at function for slot-indexed ring embedding (iota_j)
  - project_at function for slot-indexed ring projection (pi_j)
  - embed function for full ring packing (d elements into one)
  - project function for full ring extraction (one element into d)
  - Updated pir.primitives re-exports with all Phase 2 public API
  - Module documentation for gadget.py and ring_ops.py
affects: [04-ring-switching, 08-setup-db]

# Tech tracking
tech-stack:
  added: []
  patterns: [coefficient-stride embedding, coefficient-extraction projection, slot-indexed ring maps]

key-files:
  created:
    - pir/primitives/ring_ops.py
    - tests/primitives/test_ring_ops.py
  modified:
    - pir/primitives/__init__.py
    - pir/primitives/README.md

key-decisions:
  - "Direct coefficient placement for embedding: zero-initialize target array, place source coefficients at stride*i+slot positions"
  - "Embed as sum of embed_at: full packing uses PolynomialRing addition of per-slot embeddings"
  - "pir/__init__.py unchanged: utility functions exposed at pir.primitives level only, matching established pattern"

patterns-established:
  - "Ring embedding: iota_j places coefficients at stride d positions with offset j in larger ring"
  - "Ring projection: pi_j extracts coefficients at stride d positions with offset j from larger ring"
  - "Roundtrip invariant: project(embed(elems)) == elems exactly (no approximation error unlike gadget)"

requirements-completed: [RING-06, RING-07]

# Metrics
duration: 5min
completed: 2026-03-09
---

# Phase 2 Plan 02: Ring Embedding and Projection Summary

**Ring embedding (iota) and projection (pi) between R_{n2,q} and R_{n1,q} with TDD, plus Phase 2 finalization with updated re-exports and documentation for all 5 primitive modules**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-09T22:20:39Z
- **Completed:** 2026-03-09T22:26:31Z
- **Tasks:** 3 (TDD red/green + 1 auto)
- **Files modified:** 4

## Accomplishments
- Implemented embed_at (iota_j) and project_at (pi_j) for slot-indexed ring maps per VIA Section 3
- Implemented embed (full packing) and project (full extraction) as compositions of slot operations
- Verified exact roundtrip property: project(embed(elems)) recovers original elements for all test parameters
- Verified cross-slot isolation: projecting from wrong slot yields zero
- Updated pir.primitives __init__.py with all 7 new Phase 2 public names
- Updated README.md with documentation for gadget.py and ring_ops.py modules
- 44 new ring_ops tests, 183 total tests green, mypy --strict clean across all 9 source files

## Task Commits

Each task was committed atomically:

1. **TDD RED: Failing tests** - `e868466` (test)
2. **TDD GREEN: Implementation** - `b230fe7` (feat)
3. **Task 1: Re-exports and documentation** - `73d44d6` (chore)

## Files Created/Modified
- `pir/primitives/ring_ops.py` - embed_at, project_at, embed, project functions
- `tests/primitives/test_ring_ops.py` - 44 tests across 7 test classes
- `pir/primitives/__init__.py` - Added ring_ops re-exports, 7 new names in __all__
- `pir/primitives/README.md` - Added gadget.py and ring_ops.py module documentation

## Decisions Made
- **Direct coefficient placement:** embed_at uses zero-initialized array with direct placement at stride*i+slot positions, matching VIA C++ ring_embed implementation exactly.
- **Embed via PolynomialRing addition:** Full embed() sums embed_at results using PolynomialRing's __add__, leveraging existing mod-q reduction. Clean and correct though higher-level code could optimize with direct array manipulation if needed.
- **pir/__init__.py unchanged:** The existing pattern only re-exports core types (PolynomialRing, PIRParams, DeterministicSampler, RingElement) at package level. Utility functions are accessed from pir.primitives, following the established convention.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All Phase 2 primitives complete: gadget_vector, gadget_decompose, reconstruct, embed_at, project_at, embed, project
- Phase 3 (encryption primitives) can proceed: gadget functions ready for RLev/RGSW construction
- Phase 4 (ring switching) can proceed: embedding/projection functions ready for dimension reduction
- Phase 8 (SetupDB) can proceed: embed_at ready for record packing at specific slots

## Self-Check: PASSED

All 5 files verified present. All 3 commits verified in git log.

---
*Phase: 02-gadget-decomposition-and-ring-geometry*
*Completed: 2026-03-09*
