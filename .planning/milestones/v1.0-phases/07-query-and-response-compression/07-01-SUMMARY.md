---
phase: 07-query-and-response-compression
plan: 01
subsystem: crypto
tags: [query-compression, lwe, rlwe, rgsw, pir, gadget-decomposition]

# Dependency graph
requires:
  - phase: 05-rlwe-to-rgsw-conversion
    provides: rlwe_to_rgsw conversion function and conversion key pattern
  - phase: 06-lwe-to-rlwe-conversion
    provides: gen_lwe_to_rlwe_key, lwe_to_rlwe cascade, encrypt_lwe, MLWECiphertext LWE representation
provides:
  - QueryCompressionKey frozen dataclass bundling LWE-to-RLWE and RLWE-to-RGSW keys
  - DecompressedQuery frozen dataclass with grouped RGSW ciphertexts (dmux, cmux, crot)
  - decompose_index for flat index to (alpha, beta, gamma) decomposition
  - query_comp_setup for server-side key generation
  - query_comp for client-side query compression to LWE ciphertexts
  - query_decomp for server-side decompression to RGSW ciphertexts
affects: [08-protocol-integration, 07-02-response-compression]

# Tech tracking
tech-stack:
  added: []
  patterns: [raw-lwe-encryption-without-delta, gadget-scaled-bit-encryption, msb-first-dmux-lsb-first-cmux-crot]

key-files:
  created:
    - pir/primitives/query_comp.py
    - tests/primitives/test_query_comp.py
  modified:
    - pir/primitives/ciphertext.py

key-decisions:
  - "Raw LWE encryption (_encrypt_lwe_raw) without Delta scaling for gadget-level bit values"
  - "DMux bits MSB-first, CMux/CRot bits LSB-first matching Phase 5 tree conventions"
  - "n2 parameter added to query_comp/query_decomp signatures for rotation bit count computation"

patterns-established:
  - "Gadget-scaled bit encryption: encrypt b*g[i] directly as raw LWE (no Delta)"
  - "Query decomp pipeline: LWE -> RLWE (cascade) -> RGSW (conversion key)"

requirements-completed: [COMP-01, COMP-02, COMP-03, TEST-05]

# Metrics
duration: 4min
completed: 2026-03-10
---

# Phase 7 Plan 1: Query Compression Summary

**Query compression with index decomposition, gadget-scaled LWE bit encryption, and LWE-to-RLWE-to-RGSW decompression pipeline verified via full roundtrip cmux test**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-10T18:46:46Z
- **Completed:** 2026-03-10T18:51:06Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- QueryCompressionKey and DecompressedQuery frozen dataclasses added to ciphertext.py
- Full query compression module (query_comp.py) with 4 public functions and 1 internal helper
- Complete TDD test suite with 9 tests including roundtrip cmux verification of decompressed RGSW bits
- All 309 tests pass (300 existing + 9 new)

## Task Commits

Each task was committed atomically:

1. **Task 1: Add QueryCompressionKey and DecompressedQuery types** - `2dadc09` (feat)
2. **Task 2 RED: Failing tests for query compression** - `d241388` (test)
3. **Task 2 GREEN: Implement query_comp.py** - `ffa3d50` (feat)
4. **Task 2 REFACTOR: Remove unused import** - `ede67a1` (refactor)

## Files Created/Modified
- `pir/primitives/ciphertext.py` - Added QueryCompressionKey and DecompressedQuery frozen dataclasses
- `pir/primitives/query_comp.py` - Query compression module with decompose_index, query_comp_setup, query_comp, query_decomp
- `tests/primitives/test_query_comp.py` - 9 tests covering decomposition, setup, compression, decompression, and full roundtrip

## Decisions Made
- Added _encrypt_lwe_raw helper that encrypts raw integer values without Delta scaling, needed because query compression encrypts gadget-scaled bit values (b * g[i]) directly
- DMux bits extracted MSB-first (bits[0] = MSB) matching Phase 5's dmux_tree convention; CMux and CRot bits extracted LSB-first matching cmux_tree and crot conventions
- Added n2 parameter to query_comp and query_decomp signatures (not in original CONTEXT.md) to compute rotation bit count from n1/n2 ratio

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Query compression pipeline complete and verified
- DecompressedQuery type ready for Phase 8's Answer pipeline consumption
- Ready for Plan 07-02: Response compression (resp_comp_setup, resp_comp, resp_comp_recover)

## Self-Check: PASSED

All files exist, all commits verified.

---
*Phase: 07-query-and-response-compression*
*Completed: 2026-03-10*
