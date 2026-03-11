---
phase: 09-test-vectors-demo-and-validation
verified: 2026-03-11T16:45:00Z
status: passed
score: 10/10 must-haves verified
re_verification:
  previous_status: passed
  previous_score: 8/8
  gaps_closed:
    - "query_size_bits now uses PRG seed compression formula (security_param + num_lwe * q1.bit_length())"
    - "query_size_bits_uncompressed added for server-side materialized size"
    - "Demo displays both compressed (wire) and uncompressed (server-side) query sizes"
  gaps_remaining: []
  regressions: []
---

# Phase 9: Test Vectors, Demo, and Validation -- Verification Report

**Phase Goal:** Cross-implementation test vectors with deterministic seeding enable any VIA-C implementation to validate correctness, and a demo script shows end-to-end usage
**Verified:** 2026-03-11T16:45:00Z
**Status:** passed
**Re-verification:** Yes -- after gap closure (Plan 09-03 fixed query size PRG compression)

## Goal Achievement

### Observable Truths

Truths 1-4 are the ROADMAP success criteria. Truths 5-10 are derived from plan must_haves.

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Cross-implementation test vectors with fixed SHAKE-256 seeds produce deterministic, reproducible outputs that any implementation can validate against | VERIFIED | `tests/vectors/e2e_roundtrip.json` has 4 vectors (indices 0, 3, 8, 15) with fixed seeds; `TestE2ERoundtripVectors::test_roundtrip_matches_vectors` re-runs roundtrip with same seeds and gets identical results; all 9 test_vectors.py tests pass (28.71s) |
| 2 | Intermediate value test vectors exist at each Answer pipeline step (all 7 steps), enabling step-by-step debugging | VERIFIED | `tests/vectors/pipeline_steps.json` has all 7 steps: after_query_decomp, after_dmux, after_modswitch, after_first_dim, after_cmux, after_crot, after_resp_comp; `test_pipeline_reproduces_intermediates` re-runs instrumented pipeline and all decrypted plaintexts match |
| 3 | Communication size computation functions report query_size, answer_size, and public_param_size for any PIRParams | VERIFIED | `pir/via_c/sizes.py` (263 lines) exports `query_size_bits`, `query_size_bits_uncompressed`, `answer_size_bits`, `public_param_size_bits`; all 24 tests pass; uses `int.bit_length()` for exact integer arithmetic |
| 4 | Demo script runs end-to-end PIR example with timing and communication size reporting | VERIFIED | `demo.py` (398 lines) runs successfully, prints timing (Setup/Server init/Query/Answer/Recover), communication sizes with component breakdown including both compressed and uncompressed query sizes, verifies correctness assertion |
| 5 | query_size_bits returns compressed query size matching VIA-C PRG seed compression formula | VERIFIED | `query_size_bits(TOY_PARAMS, 2, 2)` returns 3280 bits (410 B); `query_size_bits(REALISTIC_PARAMS, 2048, 16384)` returns 4178 bits (523 B) with prg_seed_bits=128; formula: security_param + num_lwe * q1.bit_length() |
| 6 | Both compressed (wire) and uncompressed (server-side) query sizes are available | VERIFIED | `query_size_bits` returns compressed; `query_size_bits_uncompressed` returns full LWE; TOY ratio 65x, REALISTIC ratio 1986x |
| 7 | Demo displays both compressed and uncompressed query sizes with clear labels | VERIFIED | Lines 342-347 of demo.py: "Query (compressed): 410 B (80 body scalars + PRG seed)" and "Query (uncompressed): 26.03 KiB (80 full LWE ciphertexts)" |
| 8 | Demo script supports --realistic, --verbose, and --queries N flags | VERIFIED | `--help` shows all 3 flags; argparse with `--realistic` (store_true), `--verbose`/`-v` (store_true), `--queries`/`-n` (int, default=1) |
| 9 | Size functions are importable from pir.via_c.sizes and re-exported from pir.via_c | VERIFIED | `from pir.via_c import query_size_bits, query_size_bits_uncompressed, answer_size_bits, public_param_size_bits` succeeds; `__init__.py` includes all 4 in `__all__` |
| 10 | Test suite loads JSON files and validates the reference implementation against them | VERIFIED | `test_vectors.py` (347 lines) has TestE2ERoundtripVectors (5 tests) and TestPipelineStepVectors (4 tests) loading JSON via `json.load` with pathlib; all 9 tests pass |

**Score:** 10/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pir/via_c/sizes.py` | Communication size computation with PRG compression | VERIFIED | 263 lines, 4 public functions (query compressed + uncompressed, answer, public_param) + 4 helpers, uses `int.bit_length()`, `params.security_param` for PRG seed, docstrings present |
| `demo.py` | End-to-end PIR demo with timing and sizes | VERIFIED | 398 lines (min 80 required), timing + sizes (compressed/uncompressed) + verbose 7-step pipeline + argparse CLI |
| `pir/via_c/__init__.py` | Re-exports for all size functions | VERIFIED | Lines 27-32: `from pir.via_c.sizes import` all 4 functions; all 4 in `__all__` (lines 52-55) |
| `tests/vectors/e2e_roundtrip.json` | 3-5 e2e roundtrip test vectors | VERIFIED | 4 vectors (indices 0, 3, 8, 15), params snapshot, database, seeds, expected outputs |
| `tests/vectors/pipeline_steps.json` | Intermediate decrypted plaintext at 7 steps | VERIFIED | All 7 steps present with decrypted plaintexts, query_index=0, final_output matches database[0] |
| `tests/via_c/test_vectors.py` | Test classes loading and validating JSON vectors | VERIFIED | 347 lines, TestE2ERoundtripVectors (5 tests) + TestPipelineStepVectors (4 tests), `_run_pipeline_with_intermediates` helper (119 lines) |
| `tests/via_c/test_sizes.py` | Communication size unit tests including compressed/uncompressed | VERIFIED | 247 lines, 24 tests across 5 test classes (TestQuerySizeBits, TestQuerySizeBitsUncompressed, TestAnswerSizeBits, TestPublicParamSizeBits, TestRealisticParams) |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `demo.py` | `pir/via_c/sizes.py` | `from pir.via_c.sizes import query_size_bits, query_size_bits_uncompressed, answer_size_bits, public_param_size_bits` | WIRED | Line 45-50: imports all 4 size functions; Lines 335-338: calls them; Lines 342-356: prints results |
| `demo.py` | `pir/via_c` | `from pir.via_c import Client, Server, TOY_PARAMS, ...` | WIRED | Lines 31-44: imports Client, Server, all param presets; Lines 258-267: uses Client/Server for demo |
| `pir/via_c/sizes.py` | `pir/primitives/params.py` | PIRParams fields including security_param | WIRED | Line 22: `from pir.primitives.params import PIRParams`; Line 129: `params.security_param` for PRG seed |
| `tests/via_c/test_vectors.py` | `tests/vectors/e2e_roundtrip.json` | `json.load` | WIRED | Line 50-51: opens and loads `e2e_roundtrip.json` via VECTORS_DIR pathlib |
| `tests/via_c/test_vectors.py` | `tests/vectors/pipeline_steps.json` | `json.load` | WIRED | Line 246-247: opens and loads `pipeline_steps.json` via VECTORS_DIR pathlib |
| `tests/via_c/test_vectors.py` | `pir/via_c` | Client, Server, TOY_PARAMS imports | WIRED | Lines 30-38: imports Client, Server, TOY_PARAMS, layout constants; Lines 94-111: full roundtrip execution |
| `pir/via_c/sizes.py` | `pir/primitives/params.py` | `params.security_param` in compressed formula | WIRED | Line 129: `prg_seed_bits = params.security_param` |
| `demo.py` | `pir/via_c/sizes.py` | Calls `query_size_bits_uncompressed` | WIRED | Line 49: imports; Line 336: `q_size_raw = query_size_bits_uncompressed(params, I, J)` |
| `tests/via_c/test_sizes.py` | `pir/via_c/sizes.py` | Imports and tests both compressed and uncompressed | WIRED | Line 30: imports `query_size_bits_uncompressed`; Lines 105-139: TestQuerySizeBitsUncompressed class with 4 tests |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| TEST-08 | 09-02-PLAN | Cross-implementation test vectors with deterministic seeding (SHAKE-256 counter-mode PRG, fixed seeds, reproducible outputs) | SATISFIED | `e2e_roundtrip.json` with 4 vectors, `TestE2ERoundtripVectors` validates roundtrip with fixed SHAKE-256 seeds, all 5 tests pass |
| TEST-09 | 09-02-PLAN | Intermediate value test vectors at each Answer pipeline step (after DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) | SATISFIED | `pipeline_steps.json` with all 7 steps (including QueryDecomp), `TestPipelineStepVectors` reproduces intermediates and matches, all 4 tests pass |
| DIAG-02 | 09-01-PLAN, 09-03-PLAN | Communication size computation: query_size, answer_size, public_param_size for given PIRParams | SATISFIED | `pir/via_c/sizes.py` with 4 public functions (compressed + uncompressed query, answer, public_param), 24 unit tests, works with both TOY and REALISTIC params, uses PRG seed compression formula |
| DIAG-03 | 09-01-PLAN, 09-03-PLAN | Demo script with end-to-end usage example, timing, and communication size reporting | SATISFIED | `demo.py` (398 lines) with timing, both compressed/uncompressed sizes, CLI flags, 7-step verbose pipeline breakdown, follows rms24-plinko-spec pattern |

No orphaned requirements. REQUIREMENTS.md maps TEST-08, TEST-09, DIAG-02, DIAG-03 to Phase 9, and all 4 are claimed by plans and satisfied in the codebase.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | - | - | No anti-patterns detected |

No TODO/FIXME/PLACEHOLDER comments, no empty implementations, no stub returns found in any phase 9 artifact.

### Human Verification Required

### 1. Demo Output Readability

**Test:** Run `python3 demo.py --queries 1` and inspect the formatted output.
**Expected:** Timing and communication size sections render with aligned columns, human-readable byte sizes (B/KiB/MiB), correct time units. Both "Query (compressed)" and "Query (uncompressed)" lines appear with clear labels.
**Why human:** Visual formatting quality and alignment cannot be assessed programmatically.

### 2. Verbose Pipeline Breakdown

**Test:** Run `python3 demo.py --queries 1 --verbose` and inspect the pipeline timing.
**Expected:** 7-step Answer pipeline breakdown (QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) appears below the main timing section with step names and durations.
**Why human:** Layout and readability of the nested pipeline section is a visual concern.

### Gaps Summary

No gaps found. All 10 observable truths verified, all 7 artifacts exist and are substantive and wired, all 9 key links are connected, all 4 requirements (TEST-08, TEST-09, DIAG-02, DIAG-03) are satisfied, and no anti-patterns detected.

Test results:
- 24 size tests pass (test_sizes.py, 0.01s)
- 9 vector tests pass (test_vectors.py, 28.71s)
- demo.py runs end-to-end with correct output (toy mode, 410 B compressed query, all queries correct)

The gap closure (Plan 09-03) successfully fixed the query size computation to use the VIA-C PRG seed compression formula. Compressed query for realistic params is 523 bytes, consistent with VIA-C paper Table 1 (0.659 KB for 32 GB database).

Note: ROADMAP.md shows plan 09-03 as `[ ]` (unchecked) and phase progress as "2/3 | Gap closure" in the progress table, despite all code changes being committed and verified. This is a documentation inconsistency only -- does not affect the codebase.

---

_Verified: 2026-03-11T16:45:00Z_
_Verifier: Claude (gsd-verifier)_
