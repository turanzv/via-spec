---
phase: 3
slug: rlwe-encryption-and-ciphertext-operations
status: draft
nyquist_compliant: false
wave_0_complete: false
created: 2026-03-09
---

# Phase 3 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest (from pyproject.toml) |
| **Config file** | pyproject.toml [tool.pytest.ini_options] |
| **Quick run command** | `python3 -m pytest tests/primitives/test_rlwe.py -x -q` |
| **Full suite command** | `python3 -m pytest tests/ -x -q` |
| **Estimated runtime** | ~5 seconds |

---

## Sampling Rate

- **After every task commit:** Run `python3 -m pytest tests/primitives/test_rlwe.py -x -q`
- **After every plan wave:** Run `python3 -m pytest tests/ -x -q`
- **Before `/gsd:verify-work`:** Full suite must be green
- **Max feedback latency:** 10 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|-----------|-------------------|-------------|--------|
| 03-01-01 | 01 | 1 | ENC-01 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeygen -x` | ❌ W0 | ⬜ pending |
| 03-01-02 | 01 | 1 | ENC-02 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeygen -x` | ❌ W0 | ⬜ pending |
| 03-01-03 | 01 | 1 | ENC-03 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestEncodeDecode -x` | ❌ W0 | ⬜ pending |
| 03-01-04 | 01 | 1 | ENC-04 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestEncryptDecrypt -x` | ❌ W0 | ⬜ pending |
| 03-02-01 | 02 | 1 | ENC-05 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestRLevType -x` | ❌ W0 | ⬜ pending |
| 03-02-02 | 02 | 1 | ENC-06 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestRGSWType -x` | ❌ W0 | ⬜ pending |
| 03-02-03 | 02 | 1 | ENC-08 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestGadgetProduct -x` | ❌ W0 | ⬜ pending |
| 03-02-04 | 02 | 1 | ENC-09 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestExternalProduct -x` | ❌ W0 | ⬜ pending |
| 03-02-05 | 02 | 1 | ENC-10 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeySwitch -x` | ❌ W0 | ⬜ pending |
| 03-02-06 | 02 | 1 | DIAG-01 | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestMeasureNoise -x` | ❌ W0 | ⬜ pending |
| 03-02-07 | 02 | 1 | TEST-02 | unit | `python3 -m pytest tests/primitives/test_rlwe.py -x` | ❌ W0 | ⬜ pending |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/primitives/test_rlwe.py` — stubs for ENC-01 through ENC-10, TEST-02, DIAG-01
- [ ] `pir/primitives/ciphertext.py` — SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext
- [ ] `pir/primitives/rlwe.py` — all encryption operations
- [ ] `pir/primitives/sampling.py` — add discrete_gaussian_poly method

*All test files are new — Wave 0 creates stubs.*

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
