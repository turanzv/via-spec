---
phase: 8
slug: via-c-protocol-integration
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-10
---

# Phase 8 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest) |
| **Config file** | pyproject.toml [tool.pytest.ini_options] |
| **Quick run command** | `python3 -m pytest tests/via_c/ -x -q` |
| **Full suite command** | `python3 -m pytest -x -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python3 -m pytest tests/via_c/ -x -q`
- **After every plan wave:** Run `python3 -m pytest -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 08-01-01 | 01 | 1 | PROT-01 | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestProtocolConformance -x` | ❌ W0 | ⬜ pending |
| 08-01-02 | 01 | 1 | PARAM-02, PARAM-03 | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestParams -x` | ❌ W0 | ⬜ pending |
| 08-02-01 | 02 | 2 | PROT-02 | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestSetupDB -x` | ❌ W0 | ⬜ pending |
| 08-02-02 | 02 | 2 | PROT-03 | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestSetup -x` | ❌ W0 | ⬜ pending |
| 08-02-03 | 02 | 2 | PROT-04 | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestQuery -x` | ❌ W0 | ⬜ pending |
| 08-02-04 | 02 | 2 | PROT-05 | integration | `python3 -m pytest tests/via_c/test_e2e.py::TestAnswer -x` | ❌ W0 | ⬜ pending |
| 08-02-05 | 02 | 2 | PROT-06 | integration | `python3 -m pytest tests/via_c/test_e2e.py::TestRecover -x` | ❌ W0 | ⬜ pending |
| 08-02-06 | 02 | 2 | TEST-07 | e2e | `python3 -m pytest tests/via_c/test_e2e.py::TestE2ERoundtrip -x` | ❌ W0 | ⬜ pending |
| 08-02-07 | 02 | 2 | DIAG-04 | manual | Manual code review | N/A | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/via_c/__init__.py` — empty init for test package
- [ ] `tests/via_c/test_e2e.py` — stubs for PROT-01 through PROT-06, PARAM-02, PARAM-03, TEST-07
- [ ] Register `slow` marker in pyproject.toml for REALISTIC_PARAMS tests

*No framework install needed — pytest already in use (318 tests passing).*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| SEC:/OPT: annotations present throughout codebase | DIAG-04 | Annotation placement is a code review concern | Review all new files in pir/via_c/ and pir/protocols.py for paper-to-code annotations |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
