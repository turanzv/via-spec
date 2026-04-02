---
phase: 12-via-client
plan: 01
subsystem: crypto
tags: [rlwe, decrypt-asymmetric, modswitch, via, pir, dataclass]

# Dependency graph
requires:
  - phase: 11-via-parameters-and-types
    provides: PIRParams presets (TOY_PARAMS, REALISTIC_PARAMS), VIAQuery/VIAAnswer placeholder types
provides:
  - VIAQuery with concrete fields (c_rot, c_ctrl, c_sel, ring_switch_key)
  - VIAAnswer with concrete field (answer: ModSwitchedCiphertext)
  - decrypt_asymmetric primitive in pir.primitives.rlwe
  - Test scaffolding for all Phase 12 client requirements (CLI-01, CLI-02, CLI-03)
affects: [12-via-client, 13-via-server]

# Tech tracking
tech-stack:
  added: []
  patterns: [asymmetric-moduli-decryption, centered-key-reduction]

key-files:
  created:
    - tests/via/test_client.py
  modified:
    - pir/via/params.py
    - pir/primitives/rlwe.py
    - pir/primitives/__init__.py
    - tests/via/test_params.py

key-decisions:
  - "list (not tuple) for VIAQuery c_ctrl/c_sel -- variable length driven by LOG_ROW/LOG_COL"
  - "decrypt_asymmetric centers S2 before reducing to q3, matching resp_comp.py _rekey pattern"

patterns-established:
  - "Asymmetric decryption pattern: center key -> reduce modulus -> multiply -> modswitch -> decode"

requirements-completed: [CLI-01, CLI-02, CLI-03]

# Metrics
duration: 6min
completed: 2026-04-02
---

# Phase 12 Plan 01: VIA Type Contracts and decrypt_asymmetric Summary

**Concrete VIAQuery/VIAAnswer dataclass fields with asymmetric-moduli decrypt_asymmetric primitive and full client test scaffolding**

## Performance

- **Duration:** 6 min
- **Started:** 2026-04-02T21:12:40Z
- **Completed:** 2026-04-02T21:18:46Z
- **Tasks:** 2
- **Files modified:** 5

## Accomplishments
- VIAQuery now has 4 concrete fields: c_rot (RLWECiphertext), c_ctrl/c_sel (list[RGSWCiphertext]), ring_switch_key (RingSwitchKey)
- VIAAnswer now has 1 concrete field: answer (ModSwitchedCiphertext)
- decrypt_asymmetric primitive implements VIA Figure 7 RespCompRecover decryption with asymmetric moduli (mask at q3, body at q4)
- Test scaffolding covers all Phase 12 requirements with 3 real decrypt tests and 4 placeholders for Plan 02

## Task Commits

Each task was committed atomically:

1. **Task 1: Update VIAQuery and VIAAnswer with concrete fields** - `f97318f` (feat)
2. **Task 2 RED: Failing tests for decrypt_asymmetric** - `7cd86cc` (test)
3. **Task 2 GREEN: Implement decrypt_asymmetric** - `39b646b` (feat)

## Files Created/Modified
- `pir/via/params.py` - VIAQuery/VIAAnswer concrete fields with ciphertext imports
- `pir/primitives/rlwe.py` - decrypt_asymmetric function with asymmetric moduli decryption
- `pir/primitives/__init__.py` - decrypt_asymmetric re-export and __all__ entry
- `tests/via/test_params.py` - Updated constructibility and frozen tests for concrete fields
- `tests/via/test_client.py` - TestDecryptAsymmetric (3 tests) + placeholder scaffolds for Plan 02

## Decisions Made
- Used list (not tuple) for VIAQuery c_ctrl and c_sel since their lengths are variable (driven by LOG_ROW, LOG_COL parameters)
- decrypt_asymmetric centers S2 coefficients before reducing to q3, matching the existing _rekey pattern from resp_comp.py

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness
- VIAQuery and VIAAnswer type contracts are fully defined for Plan 02 (VIA client class)
- decrypt_asymmetric is exported and tested, ready for use in VIAClient.recover()
- Test scaffolding stubs (TestKeyGeneration, TestQueryConstruction, TestRecover, TestProtocol) are in place for Plan 02 to fill in

## Self-Check: PASSED

All 5 files verified present. All 3 commits verified in git log.

---
*Phase: 12-via-client*
*Completed: 2026-04-02*
