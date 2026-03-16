---
phase: 10
slug: module-level-documentation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-16
---

# Phase 10 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (via pyproject.toml) |
| **Config file** | `pyproject.toml` [tool.pytest.ini_options] |
| **Quick run command** | `pytest -x --tb=no -q` |
| **Full suite command** | `pytest` |
| **Estimated runtime** | ~30 seconds |

---

## Sampling Rate

- **After every task commit:** Run `test -f pir/README.md && test -f pir/via_c/README.md && pytest -x --tb=no -q`
- **After every plan wave:** Run `pytest`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 10-01-01 | 01 | 1 | DIAG-05 | smoke | `test -f pir/README.md && echo PASS` | N/A (creates file) | ⬜ pending |
| 10-01-02 | 01 | 1 | DIAG-05 | regression | `pytest -x --tb=no -q` | ✅ (373 tests) | ⬜ pending |
| 10-02-01 | 02 | 1 | DIAG-05 | smoke | `test -f pir/via_c/README.md && echo PASS` | N/A (creates file) | ⬜ pending |
| 10-02-02 | 02 | 1 | DIAG-05 | regression | `pytest -x --tb=no -q` | ✅ (373 tests) | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Existing infrastructure covers all phase requirements. No test infrastructure changes needed — this phase creates documentation only. Existing test suite provides regression coverage.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| README content accuracy | DIAG-05 | Content quality requires human review | Review each README for: correct API signatures, accurate subpackage descriptions, working usage examples |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
