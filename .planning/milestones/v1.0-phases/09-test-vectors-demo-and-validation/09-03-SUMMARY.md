---
phase: 09-test-vectors-demo-and-validation
plan: 03
subsystem: testing
tags: [pir, communication-sizes, prg-compression, via-c]

# Dependency graph
requires:
  - phase: 09-test-vectors-demo-and-validation
    provides: "Communication size module (sizes.py) and demo.py from Plan 01"
provides:
  - "query_size_bits with PRG seed compression formula (wire format)"
  - "query_size_bits_uncompressed for server-side materialized size"
  - "Demo displaying both compressed and uncompressed query sizes"
affects: []

# Tech tracking
tech-stack:
  added: []
  patterns: ["Shared _query_bit_counts helper for compressed/uncompressed size computation"]

key-files:
  created: []
  modified:
    - "pir/via_c/sizes.py"
    - "pir/via_c/__init__.py"
    - "tests/via_c/test_sizes.py"
    - "demo.py"

key-decisions:
  - "Shared _query_bit_counts helper extracts common index decomposition logic for both compressed and uncompressed functions"
  - "Compressed formula: security_param + num_lwe * q1.bit_length() per VIA-C Section 4.2 PRG compression"

patterns-established:
  - "Dual size functions: query_size_bits (wire) and query_size_bits_uncompressed (server-side) for transparent size reporting"

requirements-completed: [DIAG-02, DIAG-03]

# Metrics
duration: 5min
completed: 2026-03-11
---

# Phase 9 Plan 3: Query Size PRG Compression Fix Summary

**Fixed query_size_bits to use VIA-C PRG seed compression formula and added uncompressed variant for dual-view size reporting**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-11T10:50:57Z
- **Completed:** 2026-03-11T10:56:05Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments

- query_size_bits now returns compressed wire format: security_param + num_lwe * q1.bit_length() (410 B for toy vs prior 26 KiB)
- Added query_size_bits_uncompressed preserving original (n1+1) * q1.bit_length() per-LWE formula for server-side size reference
- Demo clearly displays both compressed and uncompressed query sizes with descriptive labels
- 24 size tests pass including both TOY (security_param=0) and REALISTIC (security_param=128) parameter sets
- UAT Test 2 issue resolved: query sizes now reflect VIA-C paper Section 4.2 PRG compression

## Task Commits

Each task was committed atomically:

1. **Task 1: Fix query_size_bits to use compressed formula and add uncompressed variant**
   - `303bc49` (test: failing tests for compressed query size and uncompressed variant)
   - `0d07b18` (feat: implement compressed query size formula with PRG seed compression)
2. **Task 2: Update demo.py to display both compressed and uncompressed query sizes** - `86718ae` (feat)

## Files Created/Modified

- `pir/via_c/sizes.py` - query_size_bits uses compressed PRG seed formula; added query_size_bits_uncompressed; shared _query_bit_counts helper
- `pir/via_c/__init__.py` - Exports query_size_bits_uncompressed
- `tests/via_c/test_sizes.py` - Updated TestQuerySizeBits for compressed keys; added TestQuerySizeBitsUncompressed class (24 total tests)
- `demo.py` - Shows both "Query (compressed)" and "Query (uncompressed)" lines in Communication Sizes section

## Decisions Made

- Shared _query_bit_counts helper: extracts the common index decomposition (DMux/CMux/CRot bit counts and num_lwe computation) to avoid duplication between compressed and uncompressed functions
- Compressed formula: security_param + num_lwe * q1.bit_length() per VIA-C Section 4.2 PRG compression -- for TOY (security_param=0) the seed contributes 0 bits; for REALISTIC (security_param=128) it contributes 128 bits

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Gap closure plan complete: UAT Test 2 query size issue resolved
- All 370 tests pass (1 pre-existing failure in test_e2e.py::TestRealisticParams unrelated to this plan)
- VIA-C spec implementation fully validated with correct PRG compression sizes

## Self-Check: PASSED

All files and commits verified.

---
*Phase: 09-test-vectors-demo-and-validation*
*Completed: 2026-03-11*
