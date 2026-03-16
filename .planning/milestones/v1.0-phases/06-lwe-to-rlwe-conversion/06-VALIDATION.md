---
phase: 6
slug: lwe-to-rlwe-conversion
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-09
---

# Phase 6 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (configured in pyproject.toml) |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` |
| **Quick run command** | `python -m pytest tests/primitives/test_mlwe.py -x -q` |
| **Full suite command** | `python -m pytest tests/ -x -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/primitives/test_mlwe.py -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 06-01-01 | 01 | 1 | CONV-01 | unit | `python -m pytest tests/primitives/test_mlwe.py::TestMLWECiphertextType -x` | ❌ W0 | ⬜ pending |
| 06-01-02 | 01 | 1 | CONV-01 | unit | `python -m pytest tests/primitives/test_mlwe.py::TestLWEToRLWEKeyType -x` | ❌ W0 | ⬜ pending |
| 06-01-03 | 01 | 1 | CONV-02 | unit | `python -m pytest tests/primitives/test_mlwe.py::TestEmbedMLWE -x` | ❌ W0 | ⬜ pending |
| 06-02-01 | 02 | 2 | CONV-03 | unit | `python -m pytest tests/primitives/test_mlwe.py::TestConvD -x` | ❌ W0 | ⬜ pending |
| 06-02-02 | 02 | 2 | CONV-04 | unit | `python -m pytest tests/primitives/test_mlwe.py::TestLWEToRLWE -x` | ❌ W0 | ⬜ pending |
| 06-02-03 | 02 | 2 | TEST-04 | integration | `python -m pytest tests/primitives/test_mlwe.py -x -q` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/primitives/test_mlwe.py` — stubs for CONV-01 through CONV-04 and TEST-04
- [ ] No framework install needed — pytest already configured

*If none: "Existing infrastructure covers all phase requirements."*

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
