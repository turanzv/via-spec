---
phase: 06-lwe-to-rlwe-conversion
plan: 01
subsystem: crypto
tags: [mlwe, lwe, rlwe, ciphertext, embedding, type-conversion]

# Dependency graph
requires:
  - phase: 03-rlwe-encryption
    provides: "RLWE encrypt/decrypt, key_switch, RLevCiphertext, SecretKey"
  - phase: 02-gadget-ring-ops
    provides: "embed_at ring embedding for MLWE dimension expansion"
provides:
  - "MLWECiphertext frozen dataclass with rank/degree/modulus validation"
  - "LWEToRLWEKey frozen dataclass for conversion cascade keys"
  - "embed_mlwe: (m,n)-MLWE to (m,nd)-MLWE embedding"
  - "rlwe_to_mlwe / mlwe_to_rlwe bidirectional type conversion"
  - "encrypt_lwe / decrypt_lwe testing helpers for (n,1)-MLWE"
affects: [06-02-conv-d-cascade, 07-query-decomp]

# Tech tracking
tech-stack:
  added: []
  patterns: ["MLWE as generalization of RLWE with rank parameter", "LWE as degree-1 MLWE with rank=n"]

key-files:
  created:
    - pir/primitives/mlwe.py
    - tests/primitives/test_mlwe.py
  modified:
    - pir/primitives/ciphertext.py
    - pir/primitives/__init__.py

key-decisions:
  - "LWE represented as MLWECiphertext(degree=1, rank=n) -- no separate LWE type"
  - "embed_mlwe uses slot=0 embedding only (iota_0) -- sufficient for conversion cascade"
  - "encrypt_lwe uses scalar arithmetic with degree-1 PolynomialRing wrappers"

patterns-established:
  - "MLWE ciphertext pattern: tuple of masks + body, validated in __post_init__"
  - "LWE as degree-1 MLWE: PolynomialRing(degree=1) wraps scalar values"

requirements-completed: [CONV-01, CONV-02]

# Metrics
duration: 3min
completed: 2026-03-10
---

# Phase 6 Plan 01: MLWE Types and Building Blocks Summary

**MLWECiphertext and LWEToRLWEKey types with embed_mlwe, RLWE/MLWE type conversions, and LWE encrypt/decrypt helpers**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-10T07:00:45Z
- **Completed:** 2026-03-10T07:04:15Z
- **Tasks:** 1
- **Files modified:** 4

## Accomplishments
- MLWECiphertext frozen dataclass with full __post_init__ validation (empty masks, degree/modulus mismatch between masks and body)
- LWEToRLWEKey frozen dataclass validating step_keys count equals 2*log2(target_degree)
- embed_mlwe preserves encrypted message under correspondingly embedded key (verified via encrypt-embed-decrypt roundtrip)
- Bidirectional rlwe_to_mlwe / mlwe_to_rlwe type conversion with rank-1 assertion
- encrypt_lwe / decrypt_lwe roundtrip correctly recovers all plaintext values in [0, p)

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests** - `da43c89` (test)
2. **Task 1 GREEN: Implementation** - `e29edd8` (feat)

## Files Created/Modified
- `pir/primitives/ciphertext.py` - Added MLWECiphertext and LWEToRLWEKey frozen dataclasses
- `pir/primitives/mlwe.py` - New module: embed_mlwe, rlwe_to_mlwe, mlwe_to_rlwe, encrypt_lwe, decrypt_lwe
- `pir/primitives/__init__.py` - Updated re-exports with all new types and functions
- `tests/primitives/test_mlwe.py` - 25 tests covering CONV-01 and CONV-02

## Decisions Made
- LWE represented as MLWECiphertext with degree=1 and rank=n: PolynomialRing(degree=1) is valid since 1=2^0, no separate LWE type needed
- embed_mlwe uses embed_at(slot=0) only: sufficient for conversion cascade where slot-0 embedding is the standard choice
- encrypt_lwe computes body = sum(a_i * s_i) + e + Delta*message using scalar arithmetic with degree-1 PolynomialRing wrappers for consistency
- decrypt_lwe inlines the decode logic for a single scalar instead of calling decode() on a degree-1 polynomial

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- MLWECiphertext and LWEToRLWEKey types ready for Plan 02 (conv_d cascade)
- embed_mlwe provides the first half of each conv_d step
- encrypt_lwe / decrypt_lwe provide testing helpers for end-to-end cascade tests
- Full test suite green: 290 tests, 0 failures

---
*Phase: 06-lwe-to-rlwe-conversion*
*Completed: 2026-03-10*
