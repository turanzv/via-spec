---
status: complete
phase: 09-test-vectors-demo-and-validation
source: [09-01-SUMMARY.md, 09-02-SUMMARY.md, 09-03-SUMMARY.md]
started: 2026-03-11T11:00:00Z
updated: 2026-03-11T11:02:00Z
---

## Current Test

[testing complete]

## Tests

### 1. Demo Default Run
expected: Run `python demo.py`. Script completes without errors, prints PIR parameters, runs a query, displays the correct retrieved record, shows timing info, and prints communication sizes (query compressed, query uncompressed, answer, public params) in human-readable format.
result: pass

### 2. Query Size PRG Compression
expected: In demo output, "Query (compressed)" size is dramatically smaller than "Query (uncompressed)" — compressed should be ~410 bits (51 bytes) for toy params vs ~26 KiB uncompressed. Both values are clearly labeled.
result: pass

### 3. Verbose Pipeline Breakdown
expected: Run `python demo.py --verbose`. Output includes the 7-step Answer pipeline breakdown (QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) with per-step timing for each step.
result: pass

### 4. Multiple Queries Flag
expected: Run `python demo.py --queries 3`. Three separate queries are executed and each returns the correct record for its queried index.
result: pass

### 5. E2E Roundtrip Test Vectors
expected: Run `pytest tests/via_c/test_vectors.py::TestE2ERoundtripVectors -v`. All 5 tests pass, validating 4 deterministic roundtrip vectors (indices 0, 3, 8, 15) against committed JSON.
result: pass

### 6. Pipeline Step Test Vectors
expected: Run `pytest tests/via_c/test_vectors.py::TestPipelineStepVectors -v`. All 4 tests pass, validating decrypted plaintext at each of the 7 Answer pipeline stages.
result: pass

### 7. Size Unit Tests
expected: Run `pytest tests/via_c/test_sizes.py -v`. All 24 tests pass, covering both TOY and REALISTIC parameter sets for compressed, uncompressed, answer, and public param sizes.
result: pass

## Notes

Pre-existing failure observed (not introduced in Phase 9):
- tests/via_c/test_e2e.py::TestRealisticParams::test_realistic_params_construction — KeyError: 'sigma'
- Already documented in 09-03-SUMMARY.md as known pre-existing issue

## Summary

total: 7
passed: 7
issues: 0
pending: 0
skipped: 0

## Gaps

[none]
