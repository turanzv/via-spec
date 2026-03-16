# Phase 9: Test Vectors, Demo, and Validation - Context

**Gathered:** 2026-03-11
**Status:** Ready for planning

<domain>
## Phase Boundary

Cross-implementation test vectors with deterministic seeding enable any VIA-C implementation to validate correctness. Intermediate value vectors at each Answer pipeline step enable step-by-step debugging. Communication size computation functions report query, answer, and public param sizes. A demo script shows end-to-end usage with timing and communication size reporting. Builds on the complete VIA-C protocol from Phase 8.

</domain>

<decisions>
## Implementation Decisions

### Test vector format
- JSON files with integer arrays for coefficient representation (not hex-encoded strings)
- Each vector includes: params snapshot, seed string, database, query index, and expected output
- 3-5 e2e roundtrip pairs covering first/middle/last record and different row/column positions
- Files stored in `tests/vectors/` directory (separate from test code in `tests/via_c/`)
- Python tests in `tests/via_c/test_vectors.py` load and validate against the JSON files

### Intermediate pipeline vectors
- Decrypted plaintext snapshots (not raw ciphertext coefficients) — robust to noise differences between implementations
- Capture after all 7 Answer pipeline steps: QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp
- Stored in a separate file: `tests/vectors/pipeline_steps.json` (separate from `tests/vectors/e2e_roundtrip.json`)
- Implementers can start with e2e vectors and dig into pipeline steps only when debugging

### Demo script
- Toy params (n1=64, n2=16) by default for fast runs (seconds); `--realistic` flag for full-size params (n1=2048, n2=512)
- Default output shows 4 high-level timings: Setup, Query, Answer, Recover
- `--verbose` flag adds the 7-step Answer pipeline breakdown underneath
- `--queries N` flag to configure number of queries (default 1)
- Follows rms24-plinko-spec demo.py pattern: formatted output with timing and communication size sections

### Communication sizes
- Formula-based computation from params (coefficients x ceil(log2(q)) bits) — no serialization needed
- Report 3 totals (query_size, answer_size, public_param_size) plus component breakdown for each
- Component breakdown shows what contributes to each total (e.g., LWE-to-RLWE keys, RLWE-to-RGSW key, ring-switch key)
- Functions live in a reusable module `pir/via_c/sizes.py`, importable by demo, tests, and external code

### Claude's Discretion
- Exact JSON schema structure and field naming
- Which specific query indices to use for the 3-5 e2e test vectors
- How to generate and populate the JSON files (script or inline in tests)
- Demo script formatting details (column widths, separator styles, section headers)
- Size formula specifics (exact coefficient counts per component)
- Whether pipeline vectors use the same seed/params as e2e vectors or separate ones
- DIAG-05 module documentation placement and depth

</decisions>

<specifics>
## Specific Ideas

- Formula-based sizes are sufficient for the reference implementation — "good enough for actual implementations to use as a reference"
- rms24-plinko-spec demo.py is the direct template for the demo script pattern
- DeterministicSampler (SHAKE-256 counter-mode) already designed for cross-language reproducibility since Phase 1

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `DeterministicSampler` (`pir/primitives/sampling.py`): SHAKE-256 counter-mode PRG with cross-language reproducible output — the foundation for deterministic test vectors
- `Client` / `Server` (`pir/via_c/client.py`, `pir/via_c/server.py`): Complete VIA-C protocol implementation — demo and vectors call these directly
- `TOY_PARAMS` / `REALISTIC_PARAMS` (`pir/via_c/params.py`): Parameter presets already defined
- `TOY_I`, `TOY_J`, `TOY_CK_BASE`, `TOY_CK_DEPTH` (`pir/via_c/__init__.py`): Toy configuration constants
- `test_e2e.py` (`tests/via_c/test_e2e.py`): Existing e2e tests with `_create_e2e_setup()` and `_roundtrip()` patterns — vector tests follow the same structure
- `PIRParams` (`pir/primitives/params.py`): Has all fields needed for size formulas (n1, n2, q1-q4, p, gadget bases/depths)

### Established Patterns
- One test file per concern (test_e2e.py, test_params.py → test_vectors.py)
- DeterministicSampler with fixed seed strings for reproducible test setups
- `@pytest.mark.slow` for realistic-param tests
- Integer-only arithmetic throughout — no floating point in size formulas

### Integration Points
- `tests/vectors/` new directory for JSON test vector files
- `tests/via_c/test_vectors.py` new test file loading and validating JSON vectors
- `pir/via_c/sizes.py` new module for communication size computation
- `pir/via_c/__init__.py` needs to re-export size functions
- `demo.py` at project root (matching rms24-plinko-spec placement)

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 09-test-vectors-demo-and-validation*
*Context gathered: 2026-03-11*
