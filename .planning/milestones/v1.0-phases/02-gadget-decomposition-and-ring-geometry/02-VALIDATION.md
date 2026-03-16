---
phase: 2
slug: gadget-decomposition-and-ring-geometry
status: draft
nyquist_compliant: true
wave_0_complete: true
created: 2026-03-09
---

# Phase 2 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest, from pyproject.toml dev deps) |
| **Config file** | `pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `python -m pytest tests/primitives/test_gadget.py tests/primitives/test_ring_ops.py -x -q` |
| **Full suite command** | `python -m pytest tests/ -x -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/primitives/test_gadget.py tests/primitives/test_ring_ops.py -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 5 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 02-01-01 | 01 | 1 | ENC-07 | unit | `python -m pytest tests/primitives/test_gadget.py::TestGadgetVector -x` | TDD-created | ⬜ pending |
| 02-01-02 | 01 | 1 | ENC-07 | unit | `python -m pytest tests/primitives/test_gadget.py::TestGadgetDecompose -x` | TDD-created | ⬜ pending |
| 02-01-03 | 01 | 1 | ENC-07 | unit | `python -m pytest tests/primitives/test_gadget.py::TestReconstruct -x` | TDD-created | ⬜ pending |
| 02-01-04 | 01 | 1 | ENC-07 | unit | `python -m pytest tests/primitives/test_gadget.py::TestParameterVariations -x` | TDD-created | ⬜ pending |
| 02-02-01 | 02 | 2 | RING-06 | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestEmbedAt -x` | TDD-created | ⬜ pending |
| 02-02-02 | 02 | 2 | RING-06 | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestEmbed -x` | TDD-created | ⬜ pending |
| 02-02-03 | 02 | 2 | RING-07 | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestProjectAt -x` | TDD-created | ⬜ pending |
| 02-02-04 | 02 | 2 | RING-07 | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestProject -x` | TDD-created | ⬜ pending |
| 02-02-05 | 02 | 2 | RING-06+07 | unit | `python -m pytest tests/primitives/test_ring_ops.py::TestRoundtrip -x` | TDD-created | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Both plans are `type: tdd`. TDD plans self-create test files during the RED step of the RED-GREEN-REFACTOR cycle. No separate Wave 0 stubs are needed -- the test file is the first artifact created by TDD execution.

- No framework install needed -- pytest already in dev dependencies
- No new conftest fixtures needed -- existing `ring_params`, `small_ring_params` from `tests/conftest.py` are sufficient

*Wave 0 is satisfied by TDD workflow: test files are created before production code.*

---

## Manual-Only Verifications

*All phase behaviors have automated verification.*

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (N/A -- TDD plans self-create test files)
- [x] No watch-mode flags
- [x] Feedback latency < 5s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** approved
