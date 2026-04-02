---
phase: 12-via-client
plan: 02
subsystem: crypto
tags: [rlwe, rgsw, pir, via, client, keygen, query, recover, ring-switch]

# Dependency graph
requires:
  - phase: 12-via-client
    plan: 01
    provides: VIAQuery/VIAAnswer concrete fields, decrypt_asymmetric primitive, test scaffolding
  - phase: 11-via-parameters-and-types
    provides: PIRParams presets (TOY_PARAMS, REALISTIC_PARAMS), VIAPublicParams
provides:
  - VIA Client class (pir.via.client.Client) with setup, query, recover
  - Fresh per-query key generation (S1 at n1/q1, S2 at n2/q2, RSK at q2)
  - VIAQuery construction (c_rot, C_ctrl, C_sel, ring_switch_key)
  - Plaintext recovery via decrypt_asymmetric
  - PIRClient protocol conformance
  - Client re-export from pir.via
affects: [13-via-server, 14-via-vectors-demo]

# Tech tracking
tech-stack:
  added: []
  patterns: [per-query-fresh-keygen, index-decomposition-alpha-beta-gamma, reversed-select-bits]

key-files:
  created:
    - pir/via/client.py
  modified:
    - pir/via/__init__.py
    - tests/via/test_client.py
    - tests/via/test_params.py

key-decisions:
  - "S2 generated at q2 (not q3) per VIA paper Figure 4, reduced to q3 at decode time"
  - "RSK generated at q2 (not q3) per VIA paper Figure 4"
  - "Select bits reversed (beta_bits[::-1]) for CMux tree Algorithm 1 compatibility"
  - "c_rot uses Delta encoding (encode before encrypt) for correct plaintext scaling"
  - "RGSW messages in R_{n,q} (not R_{n,p}) -- RGSW messages are NOT Delta-encoded"

patterns-established:
  - "Client orchestration pattern: thin class calling existing primitives (keygen, encrypt, encrypt_rgsw, gen_rsk, decrypt_asymmetric)"
  - "Index decomposition: idx = gamma*I*J + alpha*J + beta for intra-cell/row/column addressing"

requirements-completed: [CLI-01, CLI-02, CLI-03]

# Metrics
duration: 8min
completed: 2026-04-02
---

# Phase 12 Plan 02: VIA Client Implementation Summary

**VIA Client with fresh per-query keygen (S1/S2/RSK), query construction (c_rot/C_ctrl/C_sel), and recover via decrypt_asymmetric -- satisfies PIRClient protocol**

## Performance

- **Duration:** 8 min
- **Started:** 2026-04-02T21:21:45Z
- **Completed:** 2026-04-02T21:29:45Z
- **Tasks:** 2
- **Files modified:** 4

## Accomplishments
- VIA Client generates fresh S1 (n1/q1), S2 (n2/q2), RSK per query call -- no key reuse
- Query construction produces VIAQuery with c_rot (RLWE of Delta*X^{-gamma}), C_ctrl (LOG_ROW RGSW alpha bits under S1), C_sel (LOG_COL reversed beta bits under S2), and ring_switch_key
- Recover decrypts VIAAnswer via decrypt_asymmetric using stored S2
- Client satisfies PIRClient protocol interface (isinstance check passes)
- 9 new real tests replacing 4 placeholder stubs, all passing (12 total in test_client.py)
- Client importable from pir.via with module export test updated

## Task Commits

Each task was committed atomically:

1. **Task 1 RED: Failing tests for VIA Client** - `c639815` (test)
2. **Task 1 GREEN: Implement VIA Client class** - `31e4d08` (feat)
3. **Task 2: Add Client to pir.via re-exports** - `2c6f474` (feat)

## Files Created/Modified
- `pir/via/client.py` - VIA Client class with setup, query, recover methods (247 lines)
- `pir/via/__init__.py` - Added Client import and __all__ entry
- `tests/via/test_client.py` - 9 real tests: key gen, query structure, c_rot decryption, recover, protocol conformance
- `tests/via/test_params.py` - Updated TestModuleExports to include Client

## Decisions Made
- S2 at q2 (not q3) per VIA paper Figure 4 -- key difference from VIA-C client which uses q3
- RSK at q2 (not q3) per VIA paper Figure 4 -- S1 is rekeyed to q2 before gen_rsk
- Select bits reversed for CMux tree compatibility (Algorithm 1 requires reversed bit order)
- c_rot is Delta-encoded (encode before encrypt) for correct plaintext scaling
- RGSW control/select bit messages are in R_{n,q} (not Delta-encoded) since gadget entries serve as scaling

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- VIA Client complete: all 3 CLI requirements (CLI-01, CLI-02, CLI-03) satisfied
- Phase 12 (via-client) fully complete -- both plans executed
- Ready for Phase 13 (via-server): VIAQuery/VIAAnswer types locked, Client.query() produces correct query format for server Answer pipeline
- Ready for Phase 14 (vectors/demo): Client can be used in end-to-end tests once server is implemented

## Self-Check: PASSED

All 4 files verified present. All 3 commits verified in git log.

---
*Phase: 12-via-client*
*Completed: 2026-04-02*
