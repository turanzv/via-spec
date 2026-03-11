---
status: resolved
phase: 09-test-vectors-demo-and-validation
source: 09-01-SUMMARY.md, 09-02-SUMMARY.md
started: 2026-03-11T10:15:00Z
updated: 2026-03-11T12:00:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Communication Size Functions
expected: Run size functions with TOY_PARAMS (plus required layout args). Each returns a dict with `total_bits`, `total_bytes`, and component breakdown. All values are positive integers.
result: pass

### 2. Demo Script Basic Run
expected: Run `python demo.py`. Script completes without errors, prints PIR query/answer roundtrip results showing correct record retrieval, communication sizes (query, answer, public params in human-readable format), and total elapsed time.
result: issue
reported: "Query size of 26 KiB for toy instance doesn't match VIA-C paper Table 1 which shows 0.659 KB for a 32 GB database. sizes.py computes uncompressed query size (full LWE ciphertexts) instead of VIA-C compressed query size (PRG seed + body scalars). Demo presents these as VIA-C communication metrics which is misleading."
severity: major

### 3. Demo Script Verbose Mode
expected: Run `python demo.py --verbose`. Shows the 7-step Answer pipeline breakdown (QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) with per-step timing.
result: skipped
reason: Blocked by Test 2 communication size issue — verbose output also displays incorrect sizes

### 4. Demo Script Realistic Params
expected: Run `python demo.py --realistic --queries 1`. Script runs with realistic parameters (larger ring dimensions, bigger moduli) and completes successfully showing larger communication sizes than toy params.
result: skipped
reason: Blocked by Test 2 communication size issue

### 5. Demo Script Multiple Queries
expected: Run `python demo.py --queries 3`. Script runs 3 queries with different indices and all return correct records.
result: skipped
reason: Blocked by Test 2 communication size issue

### 6. E2E Roundtrip Test Vectors
expected: Run `python -m pytest tests/via_c/test_vectors.py::TestE2ERoundtripVectors -v`. All 5 tests pass, validating 4 deterministic roundtrip vectors (indices 0, 3, 8, 15) against committed JSON.
result: pass

### 7. Pipeline Step Test Vectors
expected: Run `python -m pytest tests/via_c/test_vectors.py::TestPipelineStepVectors -v`. All 4 tests pass, validating decrypted plaintext at each of the 7 Answer pipeline stages.
result: pass

## Summary

total: 7
passed: 3
issues: 1
pending: 0
skipped: 3

## Gaps

- truth: "Communication sizes reported by demo and sizes.py match VIA-C paper Table 1 figures"
  status: resolved
  reason: "User reported: Query size of 26 KiB for toy instance doesn't match VIA-C paper Table 1 (0.659 KB for 32 GB). sizes.py computes uncompressed query size (full LWE ciphertexts with n1 mask scalars) instead of VIA-C compressed query size (PRG seed + body scalars only). Paper uses PRG seed compression (Section 5.1) to replace random mask components. User suggests showing both compressed and uncompressed sizes for verbosity."
  severity: major
  test: 2
  root_cause: "query_size_bits() line 105 uses (n1+1)*q1.bit_length() per LWE ciphertext (full uncompressed size). VIA-C PRG compression replaces all n1 mask scalars with a single PRG seed, so correct formula is: security_param + num_lwe * q1.bit_length(). Overestimates by factor of ~(n1+1). query_comp() already uses DeterministicSampler (SHAKE-256 PRG) for masks, confirming PRG compression is architecturally supported."
  artifacts:
    - path: "pir/via_c/sizes.py"
      issue: "Line 105: bits_per_lwe = (params.n1 + 1) * params.q1.bit_length() includes mask scalars that are PRG-compressed away"
    - path: "tests/via_c/test_sizes.py"
      issue: "Lines 86-89: Tests encode the wrong (uncompressed) formula"
    - path: "demo.py"
      issue: "Lines 334-341: Should show both compressed and uncompressed sizes"
  missing:
    - "Add compressed query size computation: prg_seed_bits + num_lwe * q1.bit_length()"
    - "Provide both compressed and uncompressed size functions"
    - "Update demo to display both compressed (wire) and uncompressed (server-side) sizes"
  debug_session: ".planning/debug/communication-size-mismatch.md"
