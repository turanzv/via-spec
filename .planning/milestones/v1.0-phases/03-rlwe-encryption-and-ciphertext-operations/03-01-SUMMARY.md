---
phase: 03-rlwe-encryption-and-ciphertext-operations
plan: 01
subsystem: encryption
tags: [rlwe, ciphertext, gaussian-sampling, encode-decode, encrypt-decrypt, frozen-dataclass]

# Dependency graph
requires:
  - phase: 01-ring-and-sampling-foundations
    provides: PolynomialRing arithmetic, DeterministicSampler with ternary/uniform/bounded
  - phase: 02-gadget-decomposition-and-ring-geometry
    provides: gadget_decompose, gadget_vector for future RLev/RGSW operations
provides:
  - SecretKey frozen dataclass wrapping PolynomialRing
  - RLWECiphertext frozen dataclass with mask/body validation and degree/modulus properties
  - RLevCiphertext frozen dataclass with depth property
  - RGSWCiphertext frozen dataclass with neg_s_m/m RLev components
  - discrete_gaussian_poly method on DeterministicSampler via Box-Muller
  - keygen function supporting ternary/gaussian/uniform_bounded distributions
  - encode function with Delta=ceil(q/p) integer scaling
  - decode function with centered integer rounding
  - encrypt function producing (A, A*S+E+Delta*M) RLWE ciphertexts
  - decrypt function recovering plaintext via B-A*S then decode
affects: [03-02 (RLev/RGSW encryption, gadget product, external product, key switching), phase-04, phase-05, phase-06]

# Tech tracking
tech-stack:
  added: [dataclasses (frozen), math (log, sqrt, cos for Gaussian)]
  patterns: [frozen-dataclass-ciphertext-types, integer-only-encode-decode, standalone-encryption-functions]

key-files:
  created:
    - pir/primitives/ciphertext.py
    - pir/primitives/rlwe.py
  modified:
    - pir/primitives/sampling.py
    - tests/primitives/test_rlwe.py

key-decisions:
  - "Box-Muller transform for discrete Gaussian: deterministic float-based sampling rounded to integers"
  - "Ternary error distribution for encrypt: simplest, sufficient for correctness per research recommendations"
  - "Integer-only encode/decode: Delta=-(-q//p), decode via centered (p*c+q//2)//q rounding"

patterns-established:
  - "Frozen dataclass ciphertext hierarchy: SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext"
  - "Standalone encryption functions: keygen/encode/decode/encrypt/decrypt at module level"
  - "Distribution dispatch via string: keygen dispatches on 'ternary'/'gaussian'/'uniform_bounded'"

requirements-completed: [ENC-01, ENC-02, ENC-03, ENC-04]

# Metrics
duration: 3min
completed: 2026-03-10
---

# Phase 3 Plan 1: RLWE Encryption Primitives Summary

**Frozen dataclass ciphertext hierarchy (SecretKey/RLWE/RLev/RGSW), discrete Gaussian sampling via Box-Muller, and integer-only RLWE encode/decode/encrypt/decrypt with roundtrip correctness**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-10T00:12:00Z
- **Completed:** 2026-03-10T00:15:00Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- Four frozen dataclass ciphertext types with validation (__post_init__ checks degree/modulus match)
- Discrete Gaussian sampling added to DeterministicSampler via Box-Muller transform
- keygen supports all three distribution types: ternary, gaussian, uniform_bounded
- encode/decode roundtrip exact with zero noise (integer-only Delta scaling)
- encrypt/decrypt roundtrip correct with ternary noise for all key distributions
- 36 tests covering types, sampling, keygen, encode/decode, encrypt/decrypt

## Task Commits

Each task was committed atomically:

1. **Task 1: Ciphertext types, discrete Gaussian, and encode/decode** - `172414d` (test: RED), `a732930` (feat: GREEN)
2. **Task 2: RLWE encrypt and decrypt with roundtrip tests** - `e1c78f9` (test: encrypt/decrypt tests)

_TDD tasks have multiple commits (test -> feat)_

## Files Created/Modified
- `pir/primitives/ciphertext.py` - SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext frozen dataclasses
- `pir/primitives/rlwe.py` - keygen, encode, decode, encrypt, decrypt standalone functions
- `pir/primitives/sampling.py` - Added discrete_gaussian_poly method via Box-Muller transform
- `tests/primitives/test_rlwe.py` - 36 tests: TestCiphertextTypes, TestDiscreteGaussian, TestKeygen, TestEncodeDecode, TestEncryptDecrypt

## Decisions Made
- Box-Muller transform for discrete Gaussian: uses two uniform u32 values from deterministic sampler, applies sqrt(-2*log(u1))*cos(2*pi*u2), rounds to integer. Float is acceptable only here (transcendental functions inherent to algorithm).
- Ternary error distribution for encrypt: simplest option, sufficient noise budget for test parameters (n=64, q=65537, p=16 gives Delta=4097, tolerance~2048, ternary noise~65).
- encode creates PolynomialRing in R_{n,q} directly from scaled coefficients rather than using scalar multiply on the message polynomial (avoids needing the message in R_{n,q} first).

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- All four ciphertext types ready for Plan 02 (RLev/RGSW encryption, gadget product, external product, key switching)
- encrypt/decrypt foundation ready for building higher-level operations
- discrete_gaussian_poly available for Gaussian key generation in future phases

## Self-Check: PASSED

- All 4 files exist (ciphertext.py, rlwe.py, sampling.py modified, test_rlwe.py)
- All 3 commits verified (172414d, a732930, e1c78f9)
- 36 tests pass, 219 total suite green

---
*Phase: 03-rlwe-encryption-and-ciphertext-operations*
*Completed: 2026-03-10*
