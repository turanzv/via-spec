---
phase: 1
slug: ring-foundation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-08
---

# Phase 1 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (latest) |
| **Config file** | none — Wave 0 creates pyproject.toml with `[tool.pytest.ini_options]` |
| **Quick run command** | `python -m pytest tests/primitives/ -x -q` |
| **Full suite command** | `python -m pytest tests/ -v` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python -m pytest tests/primitives/ -x -q`
- **After every plan wave:** Run `python -m pytest tests/ -v && python -m mypy pir/ --strict`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 01-01-01 | 01 | 0 | TEST-01 | infra | `python -m pytest --co -q` | ❌ W0 | ⬜ pending |
| 01-01-02 | 01 | 1 | RING-01 | unit | `python -m pytest tests/primitives/test_ring.py::TestRingArithmetic -x` | ❌ W0 | ⬜ pending |
| 01-01-03 | 01 | 1 | RING-02 | unit | `python -m pytest tests/primitives/test_ring.py::TestRingConstruction -x` | ❌ W0 | ⬜ pending |
| 01-01-04 | 01 | 1 | RING-03 | unit | `python -m pytest tests/primitives/test_ring.py::TestRingOperators -x` | ❌ W0 | ⬜ pending |
| 01-01-05 | 01 | 1 | RING-04 | unit + type | `python -m pytest tests/primitives/test_ring.py::TestProtocol -x && python -m mypy pir/primitives/ring.py --strict` | ❌ W0 | ⬜ pending |
| 01-01-06 | 01 | 1 | RING-05 | unit | `python -m pytest tests/primitives/test_ring.py::TestNegacyclic -x` | ❌ W0 | ⬜ pending |
| 01-02-01 | 02 | 1 | PARAM-01 | unit | `python -m pytest tests/primitives/test_params.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `pyproject.toml` — project configuration with pytest, mypy strict, ruff settings
- [ ] `pir/__init__.py` — package root with `__all__`
- [ ] `pir/protocols.py` — RingElement Protocol definition
- [ ] `pir/primitives/__init__.py` — primitives package with re-exports
- [ ] `pir/primitives/ring.py` — PolynomialRing implementation stub
- [ ] `pir/primitives/params.py` — PIRParams dataclass stub
- [ ] `pir/primitives/sampling.py` — DeterministicSampler stub
- [ ] `tests/__init__.py` — test package
- [ ] `tests/conftest.py` — shared fixtures
- [ ] `tests/primitives/__init__.py` — test primitives package
- [ ] `tests/primitives/test_ring.py` — ring arithmetic test stubs
- [ ] `tests/primitives/test_params.py` — params validation test stubs
- [ ] `tests/primitives/test_sampling.py` — sampler test stubs

*If none: "Existing infrastructure covers all phase requirements."*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| mypy Protocol verification | RING-04 | Requires mypy type-checker pass | Run `python -m mypy pir/ --strict` and verify zero errors |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 10s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
