---
phase: 04-modulus-switching-and-ring-switching
plan: 01
subsystem: crypto
tags: [modswitch, rlwe, ciphertext, integer-rounding, via-section-2.2]

# Dependency graph
requires:
  - phase: 03-rlwe-encryption-and-ciphertext-operations
    provides: RLWECiphertext, RLevCiphertext, encrypt/decrypt, keygen, encode
provides:
  - ModSwitchedCiphertext frozen dataclass for asymmetric modulus switching
  - RingSwitchKey frozen dataclass for ring dimension reduction
  - mod_switch function (symmetric and asymmetric modes)
  - _round_scale integer-only rounding helper
affects: [04-02-ring-switching, 07-response-compression, 08-via-answer-pipeline]

# Tech tracking
tech-stack:
  added: []
  patterns: [coefficient centering for modulus reduction, overloaded return types via optional parameter]

key-files:
  created:
    - pir/primitives/modswitch.py
    - tests/primitives/test_modswitch.py
  modified:
    - pir/primitives/ciphertext.py

key-decisions:
  - "Center key coefficients before modulus reduction: [0,q) representation must be centered to (-q/2,q/2] before reducing mod new modulus to preserve signed values"
  - "q_dst=4096 with p=16 provides sufficient noise budget for modswitch correctness test (Delta=256, rounding error bounded)"

patterns-established:
  - "Coefficient centering pattern: when reducing a polynomial from q_src to q_dst, center coefficients first to preserve signed representation"
  - "Overloaded function via optional parameter: mod_switch returns different types based on q_dst_body presence"

requirements-completed: [OPS-01]

# Metrics
duration: 4min
completed: 2026-03-10
---

# Phase 4 Plan 1: Modulus Switching Summary

**Symmetric and asymmetric modulus switching with integer-only nearest-integer rounding, plus ModSwitchedCiphertext and RingSwitchKey frozen dataclasses**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-10T04:51:09Z
- **Completed:** 2026-03-10T04:56:02Z
- **Tasks:** 1 (TDD: RED + GREEN)
- **Files modified:** 3

## Accomplishments
- Implemented mod_switch with symmetric (returns RLWECiphertext) and asymmetric (returns ModSwitchedCiphertext) paths
- Added ModSwitchedCiphertext (validates degree equality, allows modulus inequality) and RingSwitchKey (validates sample count == source//target degree) to ciphertext.py
- Integer-only rounding via (c * q_dst + q_src // 2) // q_src -- no floating point, works with arbitrary-precision moduli
- 14 tests covering _round_scale, symmetric/asymmetric mod_switch, type validation, and frozen constraints

## Task Commits

Each task was committed atomically (TDD):

1. **Task 1 RED: Failing tests for modulus switching** - `dc7a7b8` (test)
2. **Task 1 GREEN: Implement modswitch and new types** - `5c488c3` (feat)

_TDD task: RED committed failing tests, GREEN committed passing implementation._

## Files Created/Modified
- `pir/primitives/modswitch.py` - mod_switch function and _round_scale helper (VIA Section 2.2)
- `pir/primitives/ciphertext.py` - Added ModSwitchedCiphertext and RingSwitchKey frozen dataclasses
- `tests/primitives/test_modswitch.py` - 14 tests: round_scale, symmetric/asymmetric modswitch, type validation

## Decisions Made
- **Center key coefficients before modulus reduction:** When reducing a secret key from q_src to q_dst, coefficients stored in [0, q_src) must be centered to (-q_src/2, q_src/2] first. Without centering, a ternary -1 stored as q_src-1 would reduce to (q_src-1) % q_dst which is incorrect for non-divisor moduli. This is a general requirement for any modulus reduction of signed-valued polynomials.
- **Test parameters q_src=65537, q_dst=4096, p=16:** Provides sufficient noise budget (Delta=256) for modswitch correctness while keeping tests fast.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed key coefficient centering in modswitch tests**
- **Found during:** Task 1 GREEN (symmetric correctness test failing)
- **Issue:** Test reduced secret key from q_src=65537 to q_dst=4096 via PolynomialRing.from_coefficients(sk.coefficients, n, q_dst). Ternary coefficient -1 stored as 65536 reduced to 65536%4096=0 instead of -1%4096=4095. This broke B'-A'*S' computation, causing incorrect decryption.
- **Fix:** Center coefficients before reduction: c if c <= q_src//2 else c - q_src, then pass to from_coefficients which auto-reduces mod q_dst.
- **Files modified:** tests/primitives/test_modswitch.py
- **Verification:** All 14 tests pass, full suite (243 tests) green
- **Committed in:** 5c488c3 (GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Essential correctness fix for test setup. The modswitch implementation itself was correct; the test's key reduction needed coefficient centering. This pattern will be reused by ring_switch tests in Plan 02.

## Issues Encountered
None beyond the coefficient centering fix documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- ModSwitchedCiphertext and RingSwitchKey types ready for Plan 02 (ring switching)
- mod_switch function ready for use by ring_switch (after asymmetric modswitch, ring_switch consumes ModSwitchedCiphertext)
- Coefficient centering pattern documented for Plan 02 test setup

## Self-Check: PASSED

- [x] pir/primitives/modswitch.py exists
- [x] tests/primitives/test_modswitch.py exists
- [x] 04-01-SUMMARY.md exists
- [x] Commit dc7a7b8 (RED) exists
- [x] Commit 5c488c3 (GREEN) exists

---
*Phase: 04-modulus-switching-and-ring-switching*
*Completed: 2026-03-10*
