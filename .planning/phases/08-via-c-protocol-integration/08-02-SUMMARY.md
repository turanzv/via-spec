---
phase: 08-via-c-protocol-integration
plan: 02
subsystem: pir-protocol
tags: [protocol, client, server, pipeline, crot, roundtrip, via-c, e2e]

# Dependency graph
requires:
  - phase: 08-via-c-protocol-integration
    provides: "PublicParams, CompressedQuery, CompressedAnswer, TOY_PARAMS, setup_db, PIR Protocol interfaces"
  - phase: 07-query-resp-compression
    provides: "query_comp, query_decomp, resp_comp, resp_comp_recover"
  - phase: 05-homomorphic-gates
    provides: "dmux_tree, cmux_tree, crot, cmux, rotate, rlwe_to_rgsw"
  - phase: 04-modswitch-ringswitch
    provides: "mod_switch, ring_switch, gen_rsk"
  - phase: 03-rlwe-encryption
    provides: "keygen, encrypt, decrypt, encode, decode, external_product, gadget_product"
provides:
  - "Client class with setup (keygen + key material), query (index compression), recover (answer decryption)"
  - "Server class with __init__ (database encoding via setup_db) and answer (7-step pipeline)"
  - "Working end-to-end VIA-C PIR roundtrip: Setup -> Query -> Answer -> Recover returns correct record"
  - "RGSW mod-switch helper for sel/rot bits (q1 -> q2)"
  - "Negative CRot rotation for correct slot extraction from interleaved embedding"
  - "Tuned TOY_PARAMS with q1=2^40, q2=2^32 for sufficient noise budget"
affects: [09-test-vectors-and-demo]

# Tech tracking
tech-stack:
  added: []
  patterns: [negative-crot-rotation, rgsw-modswitch-helper, trivial-ciphertext-dmux-root, inline-firstdim]

key-files:
  created:
    - pir/via_c/client.py
    - pir/via_c/server.py
    - tests/via_c/test_e2e.py
  modified:
    - pir/via_c/__init__.py
    - pir/via_c/params.py

key-decisions:
  - "Negative CRot rotation: X^{-2^i} = -X^{n1-2^i} for correct slot extraction from interleaved embedding"
  - "Increased toy moduli: q1=2^40, q2=2^32 with depth_1=20, depth_2=16 for full pipeline noise budget"
  - "Inline CRot in server (not using gates.crot) to implement negative rotation with negate-after-rotate"
  - "Trivial RLWE ciphertext (0, Delta) as DMux root: zero noise, valid under any key"
  - "RGSW mod-switch helper _mod_switch_rgsw for sel/rot bits per VIA Figure 6"

patterns-established:
  - "Negative CRot: X^{-gamma} via negate(rotate(ct, n1-2^i)) for each active bit in negacyclic ring"
  - "Trivial ciphertext pattern: RLWE(0, M) encrypts known plaintext M with zero noise under any key"
  - "RGSW mod-switch: iterate over both RLev components and all samples, apply mod_switch to each RLWE"
  - "FirstDim inline: plaintext-ciphertext multiply by lifting db from R_{n1,p} to R_{n1,q2}"

requirements-completed: [PROT-03, PROT-04, PROT-05, PROT-06, TEST-07, DIAG-04]

# Metrics
duration: 20min
completed: 2026-03-10
---

# Phase 8 Plan 02: VIA-C Protocol Implementation Summary

**Client/Server classes with full 7-step Answer pipeline (QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) and end-to-end roundtrip correctness verified across all 16 toy database records**

## Performance

- **Duration:** 20 min
- **Started:** 2026-03-10T22:05:19Z
- **Completed:** 2026-03-10T22:25:59Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- Implemented Client class (setup/query/recover) and Server class (__init__/answer) completing the VIA-C PIR protocol
- Implemented the full 7-step Answer pipeline composing all Phase 1-7 primitives correctly
- Discovered and fixed CRot rotation direction: negacyclic ring requires X^{-gamma} = -X^{n1-gamma} for correct slot extraction from interleaved embedding
- Tuned TOY_PARAMS noise budget: increased q1 from 2^32 to 2^40 with full gadget coverage (B^l >= q) to survive all pipeline stages
- All 7 new e2e tests pass including roundtrip correctness for first/middle/last indices, multiple queries, and zero-padded slots
- Full suite green: 337 tests (330 existing + 7 new)

## Task Commits

Each task was committed atomically:

1. **Task 1: Client and Server implementation with 7-step pipeline** - `6bb47fe` (feat)
2. **Task 2: End-to-end correctness tests (TDD RED)** - `7dcbc71` (test)
3. **Task 2: End-to-end correctness tests (TDD GREEN)** - `8ff98e7` (feat)

## Files Created/Modified
- `pir/via_c/client.py` - Client class with setup (keygen), query (compression), recover (decryption)
- `pir/via_c/server.py` - Server class with setup_db encoding, 7-step Answer pipeline, RGSW mod-switch helper
- `pir/via_c/__init__.py` - Updated to import real Client/Server classes (replacing None stubs)
- `pir/via_c/params.py` - Increased TOY_PARAMS moduli and gadget depths for noise budget
- `tests/via_c/test_e2e.py` - 7 tests: roundtrip (first/middle/last/multiple), zero-padded slot, protocol conformance (2), realistic params construction (1 slow)

## Decisions Made
- **Negative CRot rotation:** In the negacyclic ring Z[X]/(X^n+1), X^{-2^i} = -X^{n-2^i}. The CRot must negate after rotating to correctly extract slot gamma from the interleaved embedding. This is because pi_0(M * X^{-gamma}) = f_gamma (the embedded sub-record at slot gamma), but rotate(ct, n-k) computes ct * X^{n-k} = -ct * X^{-k}, requiring explicit negation. Implemented inline in server.py rather than modifying gates.crot (Phase 5).
- **Increased toy moduli:** Original q1=2^32 with depth_1=8 only covered B^8 = 4^8 = 2^16 of the 32-bit modulus, causing truncation noise of 2^16 per external product. Increased to q1=2^40 with depth_1=20 (fully covers 4^20 = 2^40). Similarly q2=2^32 with depth_2=16.
- **Trivial RLWE as DMux root:** Server creates (0, Delta) as the initial DMux input. This is a valid ciphertext under any key with zero noise, avoiding the need for the server to have the client's secret key.
- **RGSW mod-switch for sel/rot bits:** QueryDecomp returns all RGSW bits at q1. The sel and rot bits must be mod-switched to q2 for CMux/CRot (which operate on FirstDim output at q2). Implemented _mod_switch_rgsw helper.
- **Conversion key depth 40:** Increased ck_depth from 16 to 40 to fully cover q1=2^40 at base=2.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] CRot rotation direction**
- **Found during:** Task 2 (e2e roundtrip testing)
- **Issue:** CRot rotated by X^{+gamma} which moves slot 0 to slot gamma. For ring_switch to extract the target sub-record at slot gamma, CRot must rotate by X^{-gamma} to bring slot gamma to slot 0.
- **Fix:** Replaced `crot(bits, ct, base, depth)` call with inline loop using `rotate(ct, n1-2^i)` followed by negation, implementing X^{-2^i} = -X^{n1-2^i} correctly.
- **Files modified:** pir/via_c/server.py
- **Verification:** All roundtrip tests pass for indices with gamma > 0 (indices 4, 8, 15 etc.)
- **Committed in:** 8ff98e7

**2. [Rule 1 - Bug] Insufficient toy parameter noise budget**
- **Found during:** Task 2 (e2e roundtrip testing)
- **Issue:** Original TOY_PARAMS had q1=2^32 with gadget_depth_1=8, covering only B^8=2^16 of the modulus. Truncation noise of 2^16 per external product consumed the entire noise budget after DMux + FirstDim.
- **Fix:** Increased q1 to 2^40 with depth_1=20, q2 to 2^32 with depth_2=16, and ck_depth to 40. All gadget depths now fully cover their moduli (B^l >= q).
- **Files modified:** pir/via_c/params.py
- **Verification:** Noise at each pipeline step verified to be within budget; all roundtrip tests pass.
- **Committed in:** 8ff98e7

---

**Total deviations:** 2 auto-fixed (2 bugs)
**Impact on plan:** Both fixes were necessary for correctness. The plan anticipated toy parameter tuning ("toy values are estimates needing empirical validation"). The CRot rotation direction is a subtle property of the negacyclic ring embedding that the plan's pseudocode didn't account for.

## Issues Encountered

- Negacyclic ring rotation semantics: Monomial multiplication X^k in Z[X]/(X^n+1) negates coefficients that wrap past position n, making naive slot extraction impossible without accounting for the sign. Resolved by using the algebraic identity pi_0(M * X^{-gamma}) = f_gamma and implementing X^{-gamma} as negate(rotate(ct, n-gamma)).
- Gadget truncation noise: Gadget depth must satisfy B^l >= q (not just B^l > 0) to avoid catastrophic truncation noise in external products. This is a correctness requirement, not just an optimization.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- Complete VIA-C PIR protocol functional: Setup -> Query -> Answer -> Recover returns correct records
- All 337 tests passing (Phase 1-8 complete)
- Ready for Phase 9: test vectors, cross-implementation verification, and demo
- CRot negative rotation pattern documented for any future protocol variants

## Self-Check: PASSED

All created files verified present. All commit hashes (6bb47fe, 7dcbc71, 8ff98e7) verified in git log.

---
*Phase: 08-via-c-protocol-integration*
*Completed: 2026-03-10*
