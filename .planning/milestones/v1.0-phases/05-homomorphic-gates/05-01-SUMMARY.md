---
phase: 05-homomorphic-gates
plan: 01
subsystem: crypto
tags: [cmux, dmux, crot, rlwe-to-rgsw, homomorphic-gates, external-product]

# Dependency graph
requires:
  - phase: 03-rlwe-encryption
    provides: external_product, gadget_product, encrypt_rgsw, encrypt_rlev
provides:
  - cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw gate functions
  - TestCMux, TestDMux, TestRotate, TestRLWEToRGSW test classes
affects: [07-query-decomp, 08-protocol-integration]

# Tech tracking
tech-stack:
  added: []
  patterns: [thin-gate-wrappers-around-external-product, per-level-rlwe-conversion, negacyclic-coefficient-rotation]

key-files:
  created: [pir/primitives/gates.py, tests/primitives/test_gates.py]
  modified: [pir/primitives/__init__.py]

key-decisions:
  - "rlwe_to_rgsw accepts per-level RLWE inputs instead of single ct: plan's simplified replicated-sample construction was mathematically unsound"
  - "Conversion key uses separate ck_base/ck_depth params: finer decomposition (base=2, depth=16) needed to keep noise within decryption budget"
  - "Paper formula for neg_s_m: (B_i, 0) + gadget_product(A_i, RLev(S^2)) produces RLWE(-S*M*g[i])"

patterns-established:
  - "Gate as thin wrapper: cmux/dmux are 5-line functions around external_product"
  - "Binary tree traversal: iterative bottom-up (cmux_tree) and top-down (dmux_tree)"
  - "Negacyclic rotation: O(n) coefficient shift with negate-on-wrap, avoids O(n^2) multiplication"

requirements-completed: [GATE-01, GATE-03, GATE-05, CONV-05]

# Metrics
duration: 10min
completed: 2026-03-10
---

# Phase 5 Plan 01: Homomorphic Gates Summary

**All 7 homomorphic gate functions (cmux, dmux, trees, crot, rotate, rlwe_to_rgsw) with per-level conversion and 8 passing correctness tests**

## Performance

- **Duration:** 10 min
- **Started:** 2026-03-10T06:05:55Z
- **Completed:** 2026-03-10T06:16:11Z
- **Tasks:** 1
- **Files modified:** 3

## Accomplishments
- All 7 public gate functions implemented in a single gates.py module
- CMux/DMux correctly select and route encrypted data verified by decryption
- Negacyclic rotation verified: identity (k=0), single step (k=1), full wrap (k=n)
- RLWE-to-RGSW conversion with per-level inputs produces usable RGSW ciphertexts

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): Failing tests for gates** - `a044f05` (test)
2. **Task 1 (GREEN): Implement gates + pass tests** - `5bc6f1c` (feat)
3. **Task 1 (REFACTOR): Re-exports in __init__** - `2d6449d` (chore)

_TDD task: test -> feat -> chore commits_

## Files Created/Modified
- `pir/primitives/gates.py` - All 7 gate functions: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw, plus _rotate_poly helper
- `tests/primitives/test_gates.py` - 8 tests: TestRotate (3), TestCMux (2), TestDMux (2), TestRLWEToRGSW (1)
- `pir/primitives/__init__.py` - Added re-exports and __all__ entries for all 7 gate functions

## Decisions Made
- **rlwe_to_rgsw takes per-level RLWE inputs:** The plan specified a single RLWE ciphertext with replicated samples for the neg_s_m component. This is mathematically unsound: replicating an un-scaled sample means gadget_product computes `sample * sum(digits)` instead of `sample * polynomial`, producing zero output. Changed to accept `ct_levels: list[RLWECiphertext]` matching the actual VIA pipeline where LWE-to-RLWE conversion produces per-gadget-level ciphertexts.
- **Separate conversion key decomposition parameters:** The conversion key needs finer gadget decomposition (ck_base=2, ck_depth=16) than the gate operations (base=4, depth=3) because the gadget approximation error from decomposing the mask polynomial, when multiplied by S^2 through polynomial multiplication, would exceed the decryption noise budget with coarse decomposition.
- **Paper formula (B,0) + product:** The neg_s_m sample has mask=B+product.mask, body=product.body. This correctly produces RLWE(-S*M*g[i]) with noise E'-E_i*S.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed rlwe_to_rgsw construction from single-ct to per-level**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** Plan specified "Build neg_s_m_rlev by replicating this single sample depth times". This is mathematically wrong: gadget_product with a replicated RLev computes `msg * sum(digits)` instead of `msg * polynomial`, because all samples encrypt the same unscaled message. The sum of gadget digits without gadget weighting equals zero for typical inputs.
- **Fix:** Changed function signature to accept `ct_levels: list[RLWECiphertext]` (per-gadget-level inputs) and separate `ck_base, ck_depth` for the conversion key decomposition. Each neg_s_m sample is computed from the corresponding per-level RLWE ciphertext.
- **Files modified:** pir/primitives/gates.py, tests/primitives/test_gates.py
- **Verification:** TestRLWEToRGSW.test_rlwe_to_rgsw_produces_usable_rgsw passes -- converted RGSW(1) * RLWE(M') decrypts to M'.
- **Committed in:** 5bc6f1c (part of GREEN commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Essential fix -- without it, rlwe_to_rgsw would produce non-functional RGSW ciphertexts. The per-level interface matches what Phase 7 QueryDecomp will actually provide.

## Issues Encountered
None beyond the deviation documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All 7 gate functions ready for Phase 7 (QueryDecomp) and Phase 8 (protocol integration)
- Phase 5 Plan 02 can test tree operations (cmux_tree, dmux_tree, crot) and integration patterns
- rlwe_to_rgsw interface is designed for Phase 7's per-level LWE-to-RLWE output

## Self-Check: PASSED

- All 3 files exist (gates.py, test_gates.py, __init__.py)
- All 3 commits verified (a044f05, 5bc6f1c, 2d6449d)
- All 7 public functions importable
- All 8 tests pass

---
*Phase: 05-homomorphic-gates*
*Completed: 2026-03-10*
