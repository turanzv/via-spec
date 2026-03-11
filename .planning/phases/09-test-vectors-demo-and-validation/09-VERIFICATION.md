---
phase: 09-test-vectors-demo-and-validation
verified: 2026-03-11T10:30:00Z
status: passed
score: 8/8 must-haves verified
re_verification: false
---

# Phase 9: Test Vectors, Demo, and Validation -- Verification Report

**Phase Goal:** Cross-implementation test vectors with deterministic seeding enable any VIA-C implementation to validate correctness, and a demo script shows end-to-end usage
**Verified:** 2026-03-11T10:30:00Z
**Status:** passed
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Cross-implementation test vectors with fixed SHAKE-256 seeds produce deterministic, reproducible outputs | VERIFIED | `tests/vectors/e2e_roundtrip.json` has 4 vectors (indices 0, 3, 8, 15) with fixed seeds; `TestE2ERoundtripVectors::test_roundtrip_matches_vectors` re-runs with same seeds and gets identical results (9 tests pass) |
| 2 | Intermediate value test vectors exist at each Answer pipeline step | VERIFIED | `tests/vectors/pipeline_steps.json` has all 7 steps: after_query_decomp, after_dmux, after_modswitch, after_first_dim, after_cmux, after_crot, after_resp_comp; `test_pipeline_reproduces_intermediates` re-runs instrumented pipeline and matches all |
| 3 | Communication size computation functions report query_size, answer_size, public_param_size for any PIRParams | VERIFIED | `pir/via_c/sizes.py` exports 3 functions returning detailed dicts; 18 tests pass including both TOY_PARAMS and REALISTIC_PARAMS; uses `int.bit_length()` for exact integer arithmetic |
| 4 | Demo script runs end-to-end PIR example with timing and communication size reporting | VERIFIED | `demo.py` (392 lines) runs successfully, prints timing (Setup/Query/Answer/Recover), communication sizes with component breakdown, verifies correctness assertion |
| 5 | query_size, answer_size, and public_param_size return correct bit/byte counts for any PIRParams | VERIFIED | 18 unit tests validate formula correctness, component sums, byte consistency for both TOY and REALISTIC params |
| 6 | Demo script supports --realistic, --verbose, and --queries N flags | VERIFIED | `--help` shows all 3 flags; `--queries 2 --verbose` confirmed working with 7-step pipeline breakdown display |
| 7 | Size functions are importable from pir.via_c.sizes and re-exported from pir.via_c | VERIFIED | Both `from pir.via_c.sizes import query_size_bits` and `from pir.via_c import query_size_bits` succeed; `__init__.py` includes all 3 in `__all__` |
| 8 | Test suite loads JSON files and validates the reference implementation against them | VERIFIED | `test_vectors.py` (347 lines) has `TestE2ERoundtripVectors` (5 tests) and `TestPipelineStepVectors` (4 tests) loading JSON via `json.load` with `pathlib`; all 9 tests pass in 28.80s |

**Score:** 8/8 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pir/via_c/sizes.py` | Communication size computation functions | VERIFIED | 195 lines, 3 public functions + 3 helpers, uses `int.bit_length()`, docstrings present |
| `demo.py` | End-to-end PIR demo with timing and sizes | VERIFIED | 392 lines (min 80 required), timing + sizes + verbose pipeline + argparse CLI |
| `pir/via_c/__init__.py` | Re-exports for size functions | VERIFIED | Contains `from pir.via_c.sizes import ...` and all 3 names in `__all__` |
| `tests/vectors/e2e_roundtrip.json` | 3-5 e2e roundtrip test vectors | VERIFIED | 4 vectors (indices 0, 3, 8, 15), params snapshot, database, seeds, expected outputs |
| `tests/vectors/pipeline_steps.json` | Intermediate decrypted plaintext at 7 steps | VERIFIED | All 7 steps present with decrypted plaintexts, separate seeds from e2e vectors |
| `tests/via_c/test_vectors.py` | Test classes loading and validating JSON vectors | VERIFIED | 347 lines, TestE2ERoundtripVectors + TestPipelineStepVectors, `_run_pipeline_with_intermediates` helper |
| `tests/via_c/test_sizes.py` | Communication size unit tests | VERIFIED | 199 lines, 18 tests across 4 test classes |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `demo.py` | `pir/via_c/sizes.py` | `from pir.via_c.sizes import query_size_bits, answer_size_bits, public_param_size_bits` | WIRED | Line 45-49: imports all 3 size functions; Lines 334-350: calls them and prints results |
| `demo.py` | `pir/via_c` | `from pir.via_c import Client, Server, TOY_PARAMS, ...` | WIRED | Lines 31-44: imports Client, Server, all params; Lines 257-266: uses Client/Server for demo |
| `pir/via_c/sizes.py` | `pir/primitives/params.py` | PIRParams fields | WIRED | Line 20: `from pir.primitives.params import PIRParams`; all functions use params.n1, params.q1, etc. |
| `tests/via_c/test_vectors.py` | `tests/vectors/e2e_roundtrip.json` | `json.load` | WIRED | Line 50-51: `json.load(open(VECTORS_DIR / "e2e_roundtrip.json"))` |
| `tests/via_c/test_vectors.py` | `tests/vectors/pipeline_steps.json` | `json.load` | WIRED | Line 246-247: `json.load(open(VECTORS_DIR / "pipeline_steps.json"))` |
| `tests/via_c/test_vectors.py` | `pir/via_c` | Client, Server imports | WIRED | Lines 30-38: imports Client, Server, TOY_PARAMS, etc.; Lines 94-111: full roundtrip execution |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| TEST-08 | 09-02-PLAN | Cross-implementation test vectors with deterministic seeding | SATISFIED | `e2e_roundtrip.json` with 4 vectors, `TestE2ERoundtripVectors` validates roundtrip with fixed SHAKE-256 seeds |
| TEST-09 | 09-02-PLAN | Intermediate value test vectors at each Answer pipeline step | SATISFIED | `pipeline_steps.json` with all 7 steps, `TestPipelineStepVectors` reproduces intermediates |
| DIAG-02 | 09-01-PLAN | Communication size computation: query_size, answer_size, public_param_size | SATISFIED | `pir/via_c/sizes.py` with 3 functions, 18 unit tests, works with both TOY and REALISTIC params |
| DIAG-03 | 09-01-PLAN | Demo script with end-to-end usage example, timing, and communication size reporting | SATISFIED | `demo.py` with timing, sizes, CLI flags, follows rms24-plinko-spec pattern |

No orphaned requirements detected. REQUIREMENTS.md maps TEST-08, TEST-09, DIAG-02, DIAG-03 to Phase 9, and all 4 are claimed and satisfied.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | - | - | No anti-patterns detected |

No TODO/FIXME/PLACEHOLDER comments, no empty implementations, no stub returns found in any phase 9 artifact.

### Human Verification Required

### 1. Demo Output Readability

**Test:** Run `python3 demo.py --queries 1` and inspect the formatted output.
**Expected:** Timing and communication size sections render with aligned columns, human-readable byte sizes (B/KiB/MiB), and correct time units.
**Why human:** Visual formatting quality cannot be assessed programmatically.

### 2. Verbose Pipeline Breakdown

**Test:** Run `python3 demo.py --queries 1 --verbose` and inspect the pipeline timing.
**Expected:** 7-step Answer pipeline breakdown appears below the main timing section with step names and durations.
**Why human:** Layout and readability of the nested section is a visual concern.

### Gaps Summary

No gaps found. All 8 observable truths verified, all 7 artifacts exist and are substantive and wired, all 6 key links are connected, all 4 requirements satisfied, and no anti-patterns detected. All 27 tests pass (18 size tests + 9 vector tests). The demo script runs end-to-end with all CLI flags functional.

---

_Verified: 2026-03-11T10:30:00Z_
_Verifier: Claude (gsd-verifier)_
