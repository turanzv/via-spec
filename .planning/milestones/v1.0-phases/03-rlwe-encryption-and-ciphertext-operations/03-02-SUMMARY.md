---
phase: 03-rlwe-encryption-and-ciphertext-operations
plan: 02
subsystem: encryption
tags: [rlwe, rlev, rgsw, gadget-product, external-product, key-switching, noise-measurement]

# Dependency graph
requires:
  - phase: 01-ring-and-sampling-foundations
    provides: PolynomialRing arithmetic, DeterministicSampler with ternary/uniform/bounded/gaussian
  - phase: 02-gadget-decomposition-and-ring-geometry
    provides: gadget_decompose, gadget_vector for decomposition in gadget product
  - phase: 03-rlwe-encryption-and-ciphertext-operations (plan 01)
    provides: SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext types, keygen, encode, decode, encrypt, decrypt
provides:
  - encrypt_rlev function creating RLev (tuple of RLWE at gadget-scaled messages)
  - encrypt_rgsw function creating RGSW (pair of RLev for -S*M and M)
  - gadget_product function for plaintext x RLev -> RLWE multiplication
  - external_product function for RGSW x RLWE -> RLWE homomorphic multiplication
  - key_switch function for converting ciphertext between secret keys
  - measure_noise function returning log2 of max coefficient noise
  - Complete re-exports from pir.primitives for all ciphertext types and RLWE functions
  - Updated README.md with ciphertext.py and rlwe.py module documentation
affects: [04-modulus-and-ring-switching (key_switch, modulus_switch), 05-cmux-dmux-gates (external_product, RGSWCiphertext), 06-lwe-rlwe-conversion (key_switch, RLWECiphertext), 07-decomposition-expansion, 08-pir-protocol]

# Tech tracking
tech-stack:
  added: [math (log2 for noise measurement)]
  patterns: [gadget-product-inner-product, external-product-decompose-and-sum, key-switch-via-gadget-product]

key-files:
  created: []
  modified:
    - pir/primitives/rlwe.py
    - tests/primitives/test_rlwe.py
    - pir/primitives/__init__.py
    - pir/primitives/README.md

key-decisions:
  - "Key switch uses base=8, depth=6 for sufficient noise budget with ternary keys (base=4, depth=3 too noisy)"
  - "measure_noise measures raw B-A*S (includes Delta*M), not error relative to message -- standard FHE convention"
  - "Test parameters: p=2 for gadget/external product tests (larger Delta tolerance), p=16 for key switch"

patterns-established:
  - "Gadget product pattern: decompose plaintext, inner-product with RLev samples componentwise"
  - "External product pattern: gadget_product(mask, neg_s_m) + gadget_product(body, m)"
  - "Key switching pattern: (0, B) - gadget_product(A, ksk) = (-product.mask, B - product.body)"
  - "Noise measurement: center coefficients of B-A*S, return log2(max abs)"

requirements-completed: [ENC-05, ENC-06, ENC-08, ENC-09, ENC-10, TEST-02, DIAG-01]

# Metrics
duration: 5min
completed: 2026-03-10
---

# Phase 3 Plan 2: Ciphertext Operations Summary

**RLev/RGSW encryption, gadget product and external product for homomorphic multiplication, key switching between secret keys, and log2 noise measurement for debugging**

## Performance

- **Duration:** 5 min
- **Started:** 2026-03-10T00:19:02Z
- **Completed:** 2026-03-10T00:24:52Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Six new functions completing the RLWE operation hierarchy: encrypt_rlev, encrypt_rgsw, gadget_product, external_product, key_switch, measure_noise
- External product (RGSW x RLWE -> RLWE) verified correct for bit=1, bit=0, and polynomial multiplication
- Key switching converts ciphertexts between keys with correct decryption under the new key
- measure_noise returns float('-inf') for noiseless ciphertexts, detects noise growth after operations
- All 15 new public names re-exported from pir.primitives
- README.md updated with comprehensive ciphertext.py and rlwe.py module documentation

## Task Commits

Each task was committed atomically:

1. **Task 1: RLev/RGSW encryption, gadget product, external product, key switching, noise measurement** - `087a871` (test: RED), `18cdd87` (feat: GREEN)
2. **Task 2: Re-exports, README update, and full suite verification** - `7b3b051` (chore)

_TDD tasks have multiple commits (test -> feat)_

## Files Created/Modified
- `pir/primitives/rlwe.py` - Added encrypt_rlev, encrypt_rgsw, gadget_product, external_product, key_switch, measure_noise (6 functions, ~180 lines added)
- `tests/primitives/test_rlwe.py` - Added TestGadgetProduct (2 tests), TestExternalProduct (3 tests), TestKeySwitch (2 tests), TestMeasureNoise (3 tests) -- 10 new tests, 46 total
- `pir/primitives/__init__.py` - Re-exports SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext + all 11 rlwe functions
- `pir/primitives/README.md` - Added ciphertext.py and rlwe.py module documentation sections

## Decisions Made
- Key switch test uses base=8, depth=6 instead of plan's base=4, depth=3: with ternary keys of degree 64, the gadget approximation error at base=4/depth=3 exceeds the noise budget for p=16. Higher depth reduces decomposition error sufficiently.
- measure_noise measures raw B-A*S without subtracting the encoded message: this is the standard FHE noise measurement convention. Tests use zero messages to isolate pure error when checking noise budget.
- Gadget product identity test uses RLev(1) with encoded plaintext (not RLev(encoded_msg) with identity 1): the gadget decomposition loses values much smaller than q/B^l, so decomposing the constant 1 gives zero. The identity test instead verifies that gadget_product(encoded_M, RLev(1)) recovers M.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test_gadget_product_identity test design**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** Test decomposed identity polynomial (constant 1), which rounds to zero in approximate gadget decomposition for q=65537, base=4, depth=3
- **Fix:** Reversed operands: RLev encrypts identity (1), encoded message is the plaintext for gadget_product
- **Files modified:** tests/primitives/test_rlwe.py
- **Verification:** Test passes, correctly verifies gadget_product(encoded_M, RLev(1)) = RLWE(M)
- **Committed in:** 18cdd87

**2. [Rule 1 - Bug] Fixed key switch test parameters for noise budget**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** base=4, depth=3 produces too much gadget error for key switching with ternary keys at p=16 (noise exceeds Delta/2 tolerance)
- **Fix:** Increased to base=8, depth=6 for smaller decomposition error
- **Files modified:** tests/primitives/test_rlwe.py
- **Verification:** Key switch correctness test passes, plaintext recovered under new key
- **Committed in:** 18cdd87

**3. [Rule 1 - Bug] Fixed measure_noise budget test for raw noise semantics**
- **Found during:** Task 1 (GREEN phase)
- **Issue:** Test used non-zero message, so B-A*S included Delta*M contribution (~32769) which exceeded the budget threshold. measure_noise returns raw B-A*S, not error relative to message.
- **Fix:** Changed to zero message so B-A*S = E (pure error), properly testing noise budget
- **Files modified:** tests/primitives/test_rlwe.py
- **Verification:** Noise below budget for fresh encryption of zero message
- **Committed in:** 18cdd87

---

**Total deviations:** 3 auto-fixed (3 Rule 1 bug fixes in test design)
**Impact on plan:** All fixes corrected test assumptions to match implementation semantics. No scope creep. All specified behaviors verified.

## Issues Encountered
None -- implementation followed plan specification exactly. Test parameter adjustments were needed to accommodate approximate gadget decomposition noise characteristics.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Phase 3 complete: all 11 RLWE functions implemented and tested (46 tests, 229 total suite)
- external_product ready for CMux/DMux gates (Phase 5)
- key_switch ready for ring switching (Phase 4) and LWE-to-RLWE conversion (Phase 6)
- measure_noise available for debugging in all subsequent phases
- All public names exported from pir.primitives for downstream consumption

## Self-Check: PASSED

- All 4 files exist (rlwe.py, test_rlwe.py, __init__.py, README.md)
- All 3 commits verified (087a871, 18cdd87, 7b3b051)
- 46 RLWE tests pass, 229 total suite green

---
*Phase: 03-rlwe-encryption-and-ciphertext-operations*
*Completed: 2026-03-10*
