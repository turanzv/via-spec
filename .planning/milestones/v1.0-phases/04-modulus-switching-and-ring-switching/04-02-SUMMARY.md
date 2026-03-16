---
phase: 04-modulus-switching-and-ring-switching
plan: 02
subsystem: crypto
tags: [ring-switch, rlwe, negacyclic, gadget-product, projection, via-section-3]

# Dependency graph
requires:
  - phase: 04-modulus-switching-and-ring-switching
    provides: ModSwitchedCiphertext, RingSwitchKey, mod_switch
  - phase: 03-rlwe-encryption-and-ciphertext-operations
    provides: encrypt_rlev, gadget_product, keygen, encode, encrypt, decrypt
  - phase: 02-gadget-decomposition-and-ring-packing
    provides: project_at, project, embed_at, gadget_decompose
provides:
  - gen_rsk function for ring-switching key generation
  - ring_switch function for RLWE ciphertext dimension reduction
  - Phase 4 re-exports (5 new names in pir.primitives)
  - README documentation for modswitch.py and ring_switch.py
affects: [07-response-compression, 08-via-answer-pipeline]

# Tech tracking
tech-stack:
  added: []
  patterns: [negacyclic ring identity for homomorphic projection, X^{-j} = -X^{n1-j} monomial inverse in X^n+1]

key-files:
  created:
    - pir/primitives/ring_switch.py
    - tests/primitives/test_ring_switch.py
  modified:
    - pir/primitives/__init__.py
    - pir/primitives/README.md

key-decisions:
  - "Negacyclic projection identity: pi_0(A*S) = sum_j pi_0(X^j*A) * pi_0(X^{-j}*S) where X^{-j} = -X^{n1-j} in X^{n1}+1 ring"
  - "gen_rsk encrypts pi_0(X^{-j}*S1) not pi_j(S1): the naive pi_j decomposition does not yield a valid ring switching identity in negacyclic rings"
  - "Test parameters n1=64, n2=16, q=65537, p=16, base=8, depth=6: sufficient noise budget for d=4 gadget products"

patterns-established:
  - "Negacyclic monomial inverse: X^{-j} = -X^{n-j} in Z_q[X]/(X^n+1), verified by X^j * (-X^{n-j}) = 1"
  - "Ring switch key generation: encrypt shifted key projections pi_0(X^{-j}*S) not slot projections pi_j(S)"

requirements-completed: [OPS-02, OPS-03]

# Metrics
duration: 10min
completed: 2026-03-10
---

# Phase 4 Plan 2: Ring Switching Summary

**Ring switching via negacyclic homomorphic projection with gen_rsk key generation, plus Phase 4 re-exports and documentation**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-10T04:59:01Z
- **Completed:** 2026-03-10T05:09:47Z
- **Tasks:** 2 (Task 1: TDD RED + GREEN, Task 2: re-exports + docs)
- **Files modified:** 4

## Accomplishments
- Implemented gen_rsk producing d=n1/n2 RLev samples encrypting pi_0(X^{-j}*S1) under S2
- Implemented ring_switch converting RLWE ciphertexts from R_{n1,q} to R_{n2,q} via the negacyclic projection identity
- Discovered and corrected the ring switching algorithm: the naive pi_j(A)*pi_j(S) decomposition is invalid in negacyclic rings; the correct identity uses pi_0(X^j*A)*pi_0(X^{-j}*S)
- Added all 5 Phase 4 names to pir.primitives re-exports
- Documented modswitch.py and ring_switch.py in README.md
- 6 new tests (249 total), full suite green

## Task Commits

Each task was committed atomically (TDD):

1. **Task 1 RED: Failing tests for ring switching** - `e2b8edc` (test)
2. **Task 1 GREEN: Implement gen_rsk and ring_switch** - `dd8a3f7` (feat)
3. **Task 2: Re-exports and README documentation** - `a455a06` (feat)

_TDD task: RED committed failing tests, GREEN committed passing implementation._

## Files Created/Modified
- `pir/primitives/ring_switch.py` - gen_rsk and ring_switch functions (VIA Section 3)
- `tests/primitives/test_ring_switch.py` - 6 tests: GenRsk sample count/determinism/type, RingSwitch correctness/zero/modswitched input
- `pir/primitives/__init__.py` - Added re-exports for ModSwitchedCiphertext, RingSwitchKey, mod_switch, gen_rsk, ring_switch
- `pir/primitives/README.md` - Added modswitch.py and ring_switch.py module documentation sections

## Decisions Made
- **Negacyclic projection identity:** The plan's algorithm used pi_j(A)*pi_j(S) decomposition which is mathematically incorrect in negacyclic polynomial rings. The correct identity is pi_0(A*S) = sum_j pi_0(X^j*A) * pi_0(X^{-j}*S) where X^{-j} = -X^{n1-j}. This was discovered and verified numerically for multiple parameter sets before implementation.
- **gen_rsk key material:** Each sample j encrypts pi_0(X^{-j}*S1) under S2, not pi_j(S1). For j=0 this is pi_0(S1) (same as the naive version). For j>0, the shifted key polynomial -X^{n1-j}*S1 is projected at slot 0.
- **Test parameters:** n1=64, n2=16, q=65537, p=16, base=8, depth=6 provide sufficient noise budget for d=4 gadget products with ternary keys.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Corrected ring switching algorithm for negacyclic rings**
- **Found during:** Task 1 GREEN (correctness test failing)
- **Issue:** The plan specified gen_rsk should encrypt pi_j(S1) and ring_switch should use pi_j(A) as the mask decomposition. This assumes pi_0(A*S) = sum_j pi_j(A)*pi_j(S), which is false in the negacyclic ring Z_q[X]/(X^n+1). The approximation error was ~30000 vs a decryption budget of ~2048.
- **Fix:** Derived the correct negacyclic identity: pi_0(A*S) = sum_j pi_0(X^j*A) * pi_0(X^{-j}*S) where X^{-j} = -X^{n1-j}. Updated gen_rsk to encrypt pi_0(X^{-j}*S1) and ring_switch to use pi_0(X^j*A) as the mask decomposition. Verified the identity holds exactly (error=0) for all parameter sets tested.
- **Files modified:** pir/primitives/ring_switch.py
- **Verification:** All 6 tests pass, full suite (249 tests) green
- **Committed in:** dd8a3f7 (GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug in plan algorithm)
**Impact on plan:** Essential correctness fix. The plan's mathematical identity was invalid for negacyclic polynomial rings. The corrected algorithm follows the same structural pattern (gen_rsk produces d RLev samples, ring_switch uses gadget products) but with different key material and mask decomposition.

## Issues Encountered
None beyond the algorithm correction documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 4 complete: mod_switch, gen_rsk, ring_switch all implemented and tested
- All Phase 4 names re-exported from pir.primitives
- Ready for Phase 5 (query generation) and Phase 7 (response compression) which consume these primitives
- Key pattern for Phase 7: ring_switch accepts ModSwitchedCiphertext, enabling the modswitch-then-ringswitch pipeline

## Self-Check: PASSED

- [x] pir/primitives/ring_switch.py exists
- [x] tests/primitives/test_ring_switch.py exists
- [x] 04-02-SUMMARY.md exists
- [x] Commit e2b8edc (RED) exists
- [x] Commit dd8a3f7 (GREEN) exists
- [x] Commit a455a06 (Task 2) exists

---
*Phase: 04-modulus-switching-and-ring-switching*
*Completed: 2026-03-10*
