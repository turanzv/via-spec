---
phase: 14-test-vectors-and-demo
verified: 2026-04-07T22:30:00Z
status: passed
score: 3/3 must-haves verified
re_verification: false
gaps: []
human_verification: []
---

# Phase 14: Test Vectors and Demo Verification Report

**Phase Goal:** Other implementations can verify VIA correctness against deterministic test vectors, and users can see VIA performance characteristics
**Verified:** 2026-04-07
**Status:** passed
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths (from ROADMAP.md Success Criteria)

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Deterministic SHAKE-256-seeded test vectors exist in JSON format for VIA, following established v1.0 vector structure | VERIFIED | `tests/via/vectors/e2e_roundtrip.json` (4 vectors, SHAKE-256 via DeterministicSampler), `tests/via/vectors/pipeline_steps.json` (6 steps) |
| 2 | A test loads and verifies VIA vectors, confirming reproducible protocol execution | VERIFIED | `tests/via/test_vectors.py` — 8 tests, all pass in 1.15s; `test_roundtrip_matches_vectors` and `test_pipeline_reproduces_intermediates` confirm deterministic reproducibility |
| 3 | Demo script reports per-step timing and communication sizes (query, answer, public params = 0) for VIA | VERIFIED | `pir/via/demo.py` runs end-to-end; outputs 6-step pipeline breakdown (DMux through FinalModSwitch), query size (77.28 KiB), answer (168 B), offline comm (0 B) |

**Score:** 3/3 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `tests/via/vectors/e2e_roundtrip.json` | 4 deterministic VIA roundtrip vectors with SHAKE-256 seeds | VERIFIED | 735 lines; 4 vectors (index_0, index_5, index_10, index_15); full TOY_PARAMS block; real expected_output arrays |
| `tests/via/vectors/pipeline_steps.json` | 6-step pipeline intermediate vectors | VERIFIED | 1554 lines; all 6 steps: after_dmux, after_modswitch, after_first_dim, after_ring_switch, after_cmux, after_final_modswitch; real decrypted plaintexts at each stage |
| `tests/via/test_vectors.py` | Test suite that loads and verifies VIA vectors | VERIFIED | 301 lines; 8 tests in TestE2ERoundtripVectors and TestPipelineStepVectors; full pipeline instrumented helper; all 8 pass |
| `pir/via/sizes.py` | Formula-based communication size module | VERIFIED | 187 lines; query_size_bits, answer_size_bits, public_param_size_bits with component breakdowns; VIA-specific asymmetric answer (q3/q4) and RGSW query sizing |
| `pir/via/demo.py` | Demo script with per-step timing and communication breakdown | VERIFIED | 328 lines; 6-step verbose timing, query/answer/offline sizes, correctness assertion; `--verbose`, `--realistic`, `--queries` CLI flags |
| `pir/via_c/demo.py` | VIA-C demo migrated from root | VERIFIED | Exists at `pir/via_c/demo.py`; previously at root `demo.py` |
| `tests/via_c/vectors/e2e_roundtrip.json` | VIA-C vectors migrated from tests/vectors/ | VERIFIED | Exists; VIA-C test_vectors.py reads from `Path(__file__).parent / "vectors"` |
| `tests/via_c/vectors/pipeline_steps.json` | VIA-C vectors migrated from tests/vectors/ | VERIFIED | Exists; 9 VIA-C vector tests all pass (29.48s) |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `tests/via/test_vectors.py` | `tests/via/vectors/e2e_roundtrip.json` | `VECTORS_DIR / "e2e_roundtrip.json"` | WIRED | Opened and parsed in `e2e_data` fixture; 5 test methods exercise it |
| `tests/via/test_vectors.py` | `tests/via/vectors/pipeline_steps.json` | `VECTORS_DIR / "pipeline_steps.json"` | WIRED | Opened and parsed in `pipeline_data` fixture; 3 test methods exercise it |
| `pir/via/demo.py` | `pir/via/sizes.py` | `from pir.via.sizes import answer_size_bits, public_param_size_bits, query_size_bits` | WIRED | All three functions called in `run_demo()` and rendered to stdout |
| `pir/via/demo.py` | `pir/via/server.py` | `from pir.via.server import _dmux_step, _mod_switch_step, _first_dim, _ring_switch_cols, _cmux_step, _final_mod_switch` | WIRED | All 6 steps invoked in `_answer_verbose()` with timing |
| `tests/via/test_vectors.py` | `pir/via/` | `from pir.via import Client, Server, TOY_I, TOY_J, TOY_PARAMS` | WIRED | Client and Server instantiated; query/answer/recover cycle exercised |
| `tests/via_c/test_vectors.py` | `tests/via_c/vectors/` | `VECTORS_DIR = Path(__file__).parent / "vectors"` | WIRED | Updated path post-migration; 9 tests pass at new location |

### Data-Flow Trace (Level 4)

Not applicable — all artifacts are Python scripts and JSON data files with no component rendering. Test files load JSON and run real protocol operations; demo script computes real sizes from formula-based functions with actual parameter values.

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
|----------|---------|--------|--------|
| 8 VIA vector tests pass (roundtrip + pipeline) | `python3 -m pytest tests/via/test_vectors.py -v` | 8 passed in 1.15s | PASS |
| VIA-C vector tests still pass at new location | `python3 -m pytest tests/via_c/test_vectors.py -v` | 9 passed in 29.48s | PASS |
| Full VIA test suite passes (57 tests) | `python3 -m pytest tests/via/ -v` | 57 passed in 4.05s | PASS |
| Demo reports per-step timing and 0 B offline | `python3 -m pir.via.demo --verbose` | Timing + sizes printed; Offline comm: 0 B; 1 query correct | PASS |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| VEC-01 | 14-02-PLAN.md | Cross-implementation test vectors with deterministic SHAKE-256 seeds for VIA protocol | SATISFIED | `tests/via/vectors/e2e_roundtrip.json` + `pipeline_steps.json` + `tests/via/test_vectors.py`; DeterministicSampler uses SHAKE-256; 8 tests pass |
| VEC-02 | 14-01-PLAN.md | Demo script with per-step timing and communication size reporting for VIA | SATISFIED | `pir/via/demo.py` outputs 6-step timing breakdown, query/answer sizes in bytes, 0 B offline comm; verified live |

Both phase-14 requirements verified. No orphaned requirements: REQUIREMENTS.md maps VEC-01 and VEC-02 exclusively to Phase 14, and both plans claim them.

### Anti-Patterns Found

None. No TODO/FIXME/PLACEHOLDER comments or stub return patterns found in any phase-14 files. `public_param_size_bits` returns `{"total_bits": 0, "total_bytes": 0}` — this is correct by design (VIA eliminates offline communication) and not a stub.

### Human Verification Required

None. All success criteria are programmatically verifiable and confirmed.

### Gaps Summary

No gaps. All three success criteria are fully achieved:

1. VIA deterministic test vectors exist in JSON with SHAKE-256 seeding, covering 4 e2e roundtrip cases (indices 0, 5, 10, 15) and 6 pipeline intermediate steps with real decrypted plaintexts.
2. The test suite (`test_vectors.py`) reproduces all vectors from seed, confirming any correct VIA implementation will produce identical outputs. 8/8 tests pass.
3. The demo script runs the full 6-step pipeline, reports per-step timing (DMux through FinalModSwitch), query component breakdown (c_ctrl, c_sel, c_rot, ring_switch_key), answer size, and explicitly shows 0 B offline communication — the distinguishing property of VIA vs VIA-C.

VIA-C migration (plan 14-01) is also complete: vectors and demo now live at package-scoped paths (`tests/via_c/vectors/`, `pir/via_c/demo.py`) and all 9 VIA-C vector tests pass at the new locations.

---

_Verified: 2026-04-07_
_Verifier: Claude (gsd-verifier)_
