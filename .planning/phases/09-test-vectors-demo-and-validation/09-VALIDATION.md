---
phase: 9
slug: test-vectors-demo-and-validation
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-11
---

# Phase 9 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (already configured) |
| **Config file** | pyproject.toml [tool.pytest.ini_options] |
| **Quick run command** | `python3 -m pytest tests/via_c/test_vectors.py -x` |
| **Full suite command** | `python3 -m pytest tests/ -m "not slow" -x` |
| **Estimated runtime** | ~15 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python3 -m pytest tests/via_c/ -x -m "not slow"`
- **After every plan wave:** Run `python3 -m pytest tests/ -m "not slow" -x`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 30 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 09-01-01 | 01 | 1 | TEST-08 | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestE2ERoundtripVectors -x` | ❌ W0 | ⬜ pending |
| 09-01-02 | 01 | 1 | TEST-09 | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestPipelineStepVectors -x` | ❌ W0 | ⬜ pending |
| 09-02-01 | 02 | 1 | DIAG-02 | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestCommunicationSizes -x` | ❌ W0 | ⬜ pending |
| 09-02-02 | 02 | 1 | DIAG-03 | smoke | `python3 demo.py --queries 1` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/vectors/` — new directory for JSON vector files
- [ ] `tests/vectors/e2e_roundtrip.json` — e2e test vector data
- [ ] `tests/vectors/pipeline_steps.json` — pipeline intermediate data
- [ ] `tests/via_c/test_vectors.py` — test file loading and validating vectors
- [ ] `pir/via_c/sizes.py` — communication size computation module
- [ ] `demo.py` — demo script at project root

*No framework install needed — pytest already in dev deps.*

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Demo produces readable timing output | DIAG-03 | Visual output format | Run `python3 demo.py --queries 1` and verify timing table renders correctly |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 30s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
