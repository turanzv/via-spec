---
phase: 7
slug: query-and-response-compression
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-10
---

# Phase 7 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest) |
| **Config file** | none — uses default pytest discovery |
| **Quick run command** | `python3 -m pytest tests/primitives/test_query_comp.py tests/primitives/test_resp_comp.py -x -q` |
| **Full suite command** | `python3 -m pytest -x -q` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python3 -m pytest tests/primitives/test_query_comp.py tests/primitives/test_resp_comp.py -x -q`
- **After every plan wave:** Run `python3 -m pytest -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 07-01-01 | 01 | 1 | COMP-01 | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryCompSetup -x` | ❌ W0 | ⬜ pending |
| 07-01-02 | 01 | 1 | COMP-02 | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryComp -x` | ❌ W0 | ⬜ pending |
| 07-01-03 | 01 | 1 | COMP-03 | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryDecomp -x` | ❌ W0 | ⬜ pending |
| 07-01-04 | 01 | 1 | TEST-05 | integration | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryCompRoundtrip -x` | ❌ W0 | ⬜ pending |
| 07-02-01 | 02 | 1 | COMP-04 | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompSetup -x` | ❌ W0 | ⬜ pending |
| 07-02-02 | 02 | 1 | COMP-05 | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespComp -x` | ❌ W0 | ⬜ pending |
| 07-02-03 | 02 | 1 | COMP-06 | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompRecover -x` | ❌ W0 | ⬜ pending |
| 07-02-04 | 02 | 1 | TEST-06 | integration | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompRoundtrip -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/primitives/test_query_comp.py` — stubs for COMP-01, COMP-02, COMP-03, TEST-05
- [ ] `tests/primitives/test_resp_comp.py` — stubs for COMP-04, COMP-05, COMP-06, TEST-06

*Existing infrastructure covers framework needs — pytest already in use (300 tests passing).*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
