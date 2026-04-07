# Phase 13: VIA Server and Protocol Tests - Discussion Log

**Date:** 2026-04-07
**Phase:** 13 — VIA Server and Protocol Tests

---

## Areas Discussed

User selected all three presented gray areas: DMux seed, test file structure, server unit test depth.

---

### Area 1: DMux seed — c_rot vs trivial_ct

**Question:** In VIA, what feeds into dmux_tree as the starting ciphertext?

**Paper reference requested:** User asked to identify the specific paper location and define the DMux seed before answering.

**Finding:** Figure 4, Answer step 1: `DMux(C_ctrl, c_rot)` — c_rot is explicitly the second argument. Algorithm 2 (1-to-2^m DMux) defines the second argument as the "root value c ← RLWE_S(M)" that propagates to the target leaf.

**User's source-of-uncertainty question:** User asked what my source of uncertainty was. Answer: none — the paper is unambiguous. The confirmation question was unnecessary.

**Decision:** c_rot is the DMux seed. No CRot step. VIA-C used trivial_ct as seed + post-CMux CRot; VIA bakes the rotation into c_rot upfront.

---

### Area 2: Test file structure

**Question:** How should tests be organized in tests/via/?

**Options presented:**
- test_server.py + test_e2e.py (mirrors via_c pattern)
- Single test_server.py

**Selected:** test_server.py + test_e2e.py

---

### Area 3: Server unit test depth

**Question:** What should test_server.py cover?

**Options presented:**
- Constructor + protocol conformance + answer types
- Step-by-step pipeline verification
- E2e only

**Selected:** Step-by-step pipeline verification

**Follow-up — how to test steps in a monolithic answer():**

**Options presented:**
- Extract pipeline steps as module-level helper functions (testable in isolation)
- Test answer() with crafted inputs and verify output properties

**Selected:** Extract as module-level helpers (e.g. _dmux_step, _first_dim, _ring_switch_cols)

---

## Decisions Summary

| # | Decision |
|---|----------|
| D-01 | c_rot is the DMux seed (Figure 4, Algorithm 2) |
| D-02 | No CRot step in VIA server |
| D-03 | 6-step pipeline verbatim from Figure 4 |
| D-04 | c_sel already at q2 — no mod-switching needed |
| D-05 | RSK from VIAQuery.ring_switch_key |
| D-06 | Pipeline steps as module-level helpers |
| D-07 | test_server.py + test_e2e.py |
| D-08 | test_server.py tests each helper in isolation |
