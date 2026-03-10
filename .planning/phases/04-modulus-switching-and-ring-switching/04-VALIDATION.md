---
phase: 4
slug: modulus-switching-and-ring-switching
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-09
---

# Phase 4 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest) |
| **Config file** | pyproject.toml `[tool.pytest.ini_options]` |
| **Quick run command** | `python3 -m pytest tests/primitives/test_modswitch.py tests/primitives/test_ring_switch.py -x -q` |
| **Full suite command** | `python3 -m pytest tests/ -q` |
| **Estimated runtime** | ~10 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python3 -m pytest tests/primitives/test_modswitch.py tests/primitives/test_ring_switch.py -x -q`
- **After every plan wave:** Run `python3 -m pytest tests/ -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 04-01-01 | 01 | 1 | OPS-01 | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestRoundScale -x` | ❌ W0 | ⬜ pending |
| 04-01-02 | 01 | 1 | OPS-01 | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestModSwitch::test_symmetric_correctness -x` | ❌ W0 | ⬜ pending |
| 04-01-03 | 01 | 1 | OPS-01 | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestModSwitch::test_symmetric_zero -x` | ❌ W0 | ⬜ pending |
| 04-01-04 | 01 | 1 | OPS-01 | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestModSwitch::test_asymmetric_correctness -x` | ❌ W0 | ⬜ pending |
| 04-02-01 | 02 | 1 | OPS-03 | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestGenRsk::test_sample_count -x` | ❌ W0 | ⬜ pending |
| 04-02-02 | 02 | 1 | OPS-03 | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestGenRsk::test_deterministic -x` | ❌ W0 | ⬜ pending |
| 04-02-03 | 02 | 1 | OPS-02 | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestRingSwitch::test_correctness -x` | ❌ W0 | ⬜ pending |
| 04-02-04 | 02 | 1 | OPS-02 | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestRingSwitch::test_modswitched_input -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/primitives/test_modswitch.py` — stubs for OPS-01
- [ ] `tests/primitives/test_ring_switch.py` — stubs for OPS-02, OPS-03

*Existing infrastructure covers all framework requirements — pytest already configured and all 229 existing tests pass.*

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
