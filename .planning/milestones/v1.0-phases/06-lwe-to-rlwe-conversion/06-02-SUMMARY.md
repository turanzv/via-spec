---
phase: 06-lwe-to-rlwe-conversion
plan: 02
subsystem: crypto
tags: [mlwe, lwe-to-rlwe, conv-d, key-switching, cascade, per-component]

# Dependency graph
requires:
  - phase: 06-lwe-to-rlwe-conversion
    plan: 01
    provides: "MLWECiphertext, LWEToRLWEKey types, embed_mlwe, encrypt_lwe/decrypt_lwe"
  - phase: 03-rlwe-encryption
    provides: "key_switch, encrypt_rlev, SecretKey, RLevCiphertext"
  - phase: 02-gadget-ring-ops
    provides: "embed_at, project_at, embed for ring embedding/projection"
provides:
  - "conv_d: single Conv_2 step (2m,n)-MLWE to (m,2n)-MLWE via per-component key-switching"
  - "lwe_to_rlwe: full cascade (n,1)-MLWE to (1,n)-MLWE through log2(n) Conv_2 steps"
  - "gen_lwe_to_rlwe_key: generates 2*(n-1) RLev step keys for the cascade"
  - "Complete Phase 6 re-exports from pir.primitives"
  - "mlwe.py module documentation in README.md"
affects: [07-query-decomp]

# Tech tracking
tech-stack:
  added: []
  patterns: ["Per-component MLWE key-switching via individual RLWE key_switch per mask", "Intermediate MLWE key derivation from RLWE key via project_at"]

key-files:
  created: []
  modified:
    - pir/primitives/mlwe.py
    - pir/primitives/ciphertext.py
    - pir/primitives/__init__.py
    - pir/primitives/README.md
    - tests/primitives/test_mlwe.py

key-decisions:
  - "Per-component key-switching instead of Insert+KeySwitch+Extract: VIA paper's monomial twist formula for Insert underspecified for reference spec"
  - "LWEToRLWEKey validation changed from 2*log2(n) to 2*(n-1) to match per-component key count"
  - "Intermediate MLWE keys derived from RLWE key: component j at step k = project_at(S, j, 2^k)"

patterns-established:
  - "Per-component Conv_2: each mask embedded and key-switched independently in R_{2^{k+1},q}"
  - "Key generation parallels gen_rsk pattern: encrypt source key components under target key components as RLev"

requirements-completed: [CONV-03, CONV-04, TEST-04]

# Metrics
duration: 12min
completed: 2026-03-10
---

# Phase 6 Plan 02: Conv_d Cascade Summary

**Per-component Conv_2 cascade with 2*(n-1) key-switches converting LWE to RLWE through iterative rank-halving steps**

## Performance

- **Duration:** 12 min
- **Started:** 2026-03-10T07:07:02Z
- **Completed:** 2026-03-10T07:19:37Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- conv_d correctly halves rank and doubles degree via per-component key-switching: each mask is independently embedded and key-switched in R_{2^{k+1},q}
- gen_lwe_to_rlwe_key produces 2*(n-1) RLev step keys; each encrypts an embedded source key component under the corresponding target key component
- lwe_to_rlwe full cascade converts (n,1)-MLWE to (1,n)-MLWE through log2(n) Conv_2 steps; verified for all plaintext values in [0,p)
- Full roundtrip: encrypt_lwe(scalar) -> lwe_to_rlwe -> mlwe_to_rlwe -> decrypt recovers original message correctly
- All 10 Phase 6 public names re-exported from pir.primitives with module documentation

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests** - `b5cd7c4` (test)
2. **Task 1 GREEN: Implementation** - `fd05610` (feat)
3. **Task 2: Re-exports and documentation** - `a6849af` (feat)

## Files Created/Modified
- `pir/primitives/mlwe.py` - Added conv_d, gen_lwe_to_rlwe_key, lwe_to_rlwe with per-component approach
- `pir/primitives/ciphertext.py` - Updated LWEToRLWEKey validation from 2*log2(n) to 2*(n-1)
- `pir/primitives/__init__.py` - Re-exported conv_d, lwe_to_rlwe, gen_lwe_to_rlwe_key
- `pir/primitives/README.md` - Added MLWECiphertext/LWEToRLWEKey to ciphertext section, new mlwe.py module section
- `tests/primitives/test_mlwe.py` - Added TestConvD, TestGenLWEToRLWEKey, TestLWEToRLWE (10 new tests, 35 total)

## Decisions Made
- **Per-component key-switching over Insert+KeySwitch+Extract:** The VIA paper's Insert operation uses monomial twists (X^{-j} factors) that create specific slot interactions in the negacyclic ring. The exact twist formula is underspecified for a reference implementation. The per-component approach is provably correct (each mask independently key-switched) at the cost of more keys: 2*(n-1) instead of 2*log2(n). For the reference spec prioritizing correctness over efficiency, this is the right tradeoff.
- **LWEToRLWEKey validation adjustment:** Changed from 2*log2(target_degree) to 2*(target_degree-1) to match the per-component key count. This is a necessary consequence of the per-component approach.
- **Intermediate key derivation:** At cascade step k, the MLWE key with rank n/2^k and degree 2^k has component j = project_at(S, j, 2^k) where S is the RLWE key. This ensures the cascade terminates with a ciphertext decryptable under S.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Switched from Insert+KeySwitch+Extract to per-component key-switching**
- **Found during:** Task 1 GREEN (conv_d implementation)
- **Issue:** The Insert+KeySwitch+Extract approach requires the VIA paper's monomial twist formula for the Insert operation. Naive embedding (without twists) produces incorrect cross-terms in the negacyclic ring product, causing decryption failure. The paper's formula involves X^{-j} factors that create non-trivial slot interactions.
- **Fix:** Implemented per-component approach where each mask is independently embedded and key-switched. Updated LWEToRLWEKey validation from 2*log2(n) to 2*(n-1) keys. Updated all related tests.
- **Files modified:** pir/primitives/mlwe.py, pir/primitives/ciphertext.py, tests/primitives/test_mlwe.py
- **Verification:** Full test suite green (300 tests), all plaintext values roundtrip correctly
- **Committed in:** fd05610

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** The per-component approach is mathematically equivalent but uses more keys (O(n) vs O(log n)). For the reference specification targeting correctness, this is acceptable. The VIA paper's optimized Insert approach can be added later if efficiency becomes important.

## Issues Encountered
None beyond the deviation documented above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Complete LWE-to-RLWE conversion pipeline ready for Phase 7 (QueryDecomp)
- Phase 7 can call gen_lwe_to_rlwe_key for QueryCompSetup and lwe_to_rlwe for QueryDecomp
- All Phase 6 types and functions re-exported from pir.primitives
- Full test suite green: 300 tests, 0 failures

## Self-Check: PASSED

All 5 modified files verified present. All 3 task commits (b5cd7c4, fd05610, a6849af) verified in git log.

---
*Phase: 06-lwe-to-rlwe-conversion*
*Completed: 2026-03-10*
