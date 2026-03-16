---
phase: 5
slug: homomorphic-gates
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-09
---

# Phase 5 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest, in dev deps) |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` testpaths = ["tests"] |
| **Quick run command** | `python -m pytest tests/primitives/test_gates.py -x` |
| **Full suite command** | `python -m pytest tests/ -x` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/primitives/test_gates.py -x`
- **After every plan wave:** Run `python -m pytest tests/ -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 05-01-01 | 01 | 1 | GATE-01 | unit | `python -m pytest tests/primitives/test_gates.py::TestCMux -x` | ❌ W0 | ⬜ pending |
| 05-01-02 | 01 | 1 | GATE-03 | unit | `python -m pytest tests/primitives/test_gates.py::TestDMux -x` | ❌ W0 | ⬜ pending |
| 05-01-03 | 01 | 1 | GATE-02 | unit | `python -m pytest tests/primitives/test_gates.py::TestCMuxTree -x` | ❌ W0 | ⬜ pending |
| 05-01-04 | 01 | 1 | GATE-04 | unit | `python -m pytest tests/primitives/test_gates.py::TestDMuxTree -x` | ❌ W0 | ⬜ pending |
| 05-02-01 | 02 | 1 | GATE-05 | unit | `python -m pytest tests/primitives/test_gates.py::TestCRot -x` | ❌ W0 | ⬜ pending |
| 05-02-02 | 02 | 1 | CONV-05 | unit | `python -m pytest tests/primitives/test_gates.py::TestRLWEToRGSW -x` | ❌ W0 | ⬜ pending |
| 05-xx-xx | all | all | TEST-03 | unit | `python -m pytest tests/primitives/test_gates.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/primitives/test_gates.py` — stubs for GATE-01 through GATE-05, CONV-05, TEST-03
- [ ] `pir/primitives/gates.py` — source module (all 7 functions)

*Existing infrastructure covers framework needs — pytest already configured.*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
