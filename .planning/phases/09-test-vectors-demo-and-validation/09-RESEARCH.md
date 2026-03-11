# Phase 9: Test Vectors, Demo, and Validation - Research

**Researched:** 2026-03-11
**Domain:** Cross-implementation test vectors, communication size computation, demo scripting
**Confidence:** HIGH

## Summary

Phase 9 builds four deliverables on the complete VIA-C protocol from Phase 8: (1) end-to-end roundtrip test vectors with deterministic seeding stored as JSON, (2) intermediate pipeline step vectors capturing decrypted plaintext at each of the 7 Answer pipeline stages, (3) a `pir/via_c/sizes.py` module computing formula-based communication sizes, and (4) a `demo.py` script at the project root following the rms24-plinko-spec pattern.

All four deliverables are self-contained -- they use the existing `Client`, `Server`, `DeterministicSampler`, `PIRParams`, and `TOY_PARAMS`/`REALISTIC_PARAMS` without modifying any existing code. The test vector JSON files need to be generated once with fixed seeds and committed, then test code loads and validates against them. The sizes module derives all values from `PIRParams` fields using integer arithmetic (matching project convention). The demo script follows the rms24-plinko-spec demo.py template closely: argparse, `time.perf_counter()`, formatted output with `format_bytes`/`format_time` utilities.

**Primary recommendation:** Structure as two plans -- Plan 1 creates sizes.py module and demo.py script (DIAG-02, DIAG-03), Plan 2 creates test vector JSON files and test_vectors.py (TEST-08, TEST-09). The sizes module feeds the demo, and both are independent of the test vectors.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- JSON files with integer arrays for coefficient representation (not hex-encoded strings)
- Each vector includes: params snapshot, seed string, database, query index, and expected output
- 3-5 e2e roundtrip pairs covering first/middle/last record and different row/column positions
- Files stored in `tests/vectors/` directory (separate from test code in `tests/via_c/`)
- Python tests in `tests/via_c/test_vectors.py` load and validate against the JSON files
- Decrypted plaintext snapshots (not raw ciphertext coefficients) for intermediate pipeline vectors
- Capture after all 7 Answer pipeline steps: QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp
- Stored in a separate file: `tests/vectors/pipeline_steps.json` (separate from `tests/vectors/e2e_roundtrip.json`)
- Toy params (n1=64, n2=16) by default for fast runs; `--realistic` flag for full-size params
- Default output shows 4 high-level timings: Setup, Query, Answer, Recover
- `--verbose` flag adds the 7-step Answer pipeline breakdown
- `--queries N` flag to configure number of queries (default 1)
- Follows rms24-plinko-spec demo.py pattern
- Formula-based computation from params (coefficients x ceil(log2(q)) bits) -- no serialization needed
- Report 3 totals (query_size, answer_size, public_param_size) plus component breakdown
- Component breakdown shows what contributes to each total
- Functions live in `pir/via_c/sizes.py`, importable by demo, tests, and external code
- `pir/via_c/__init__.py` needs to re-export size functions

### Claude's Discretion
- Exact JSON schema structure and field naming
- Which specific query indices to use for the 3-5 e2e test vectors
- How to generate and populate the JSON files (script or inline in tests)
- Demo script formatting details (column widths, separator styles, section headers)
- Size formula specifics (exact coefficient counts per component)
- Whether pipeline vectors use the same seed/params as e2e vectors or separate ones
- DIAG-05 module documentation placement and depth

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| TEST-08 | Cross-implementation test vectors with deterministic seeding (SHAKE-256 counter-mode PRG, fixed seeds, reproducible outputs) | DeterministicSampler already designed for cross-language reproducibility; JSON format with integer arrays decided; 3-5 e2e roundtrip pairs with fixed seeds |
| TEST-09 | Intermediate value test vectors at each Answer pipeline step (after QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) | Decrypted plaintext snapshots at each step; requires instrumented Server.answer or parallel decryption; stored in pipeline_steps.json |
| DIAG-02 | Communication size computation: query_size, answer_size, public_param_size for given PIRParams | Formula-based from PIRParams fields; coefficients x ceil(log2(q)) bits; component breakdown per total |
| DIAG-03 | Demo script with end-to-end usage example, timing, and communication size reporting | Follows rms24-plinko-spec demo.py pattern; argparse with --realistic, --verbose, --queries flags |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| json (stdlib) | 3.11+ | Read/write test vector JSON files | Zero dependencies, cross-language format |
| argparse (stdlib) | 3.11+ | Demo script CLI flags | Standard Python CLI pattern |
| time (stdlib) | 3.11+ | time.perf_counter() for timing | High-resolution monotonic timer |
| math (stdlib) | 3.11+ | math.ceil, math.log2 for size formulas | Integer-only arithmetic with bit_length() |
| pathlib (stdlib) | 3.11+ | Locate tests/vectors/ directory from test files | Cross-platform path handling |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | (already in dev deps) | Test vector validation tests | test_vectors.py loads JSON and asserts correctness |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| JSON test vectors | YAML/TOML | JSON is universal, zero dependencies, every language has a parser |
| math.ceil(math.log2(q)) | q.bit_length() | bit_length() is exact for integers and avoids float; USE bit_length() |

**Installation:** No new dependencies needed. All stdlib + existing dev deps.

## Architecture Patterns

### Recommended Project Structure
```
pir/
  via_c/
    __init__.py         # Add sizes re-exports
    sizes.py            # NEW: communication size computation (DIAG-02)
tests/
  vectors/              # NEW directory
    e2e_roundtrip.json  # NEW: 3-5 e2e test vector pairs
    pipeline_steps.json # NEW: intermediate value vectors
  via_c/
    test_vectors.py     # NEW: load JSON and validate
demo.py                 # NEW: at project root (matching rms24-plinko-spec)
```

### Pattern 1: Test Vector JSON Schema (e2e_roundtrip.json)
**What:** JSON file containing deterministic e2e roundtrip vectors
**When to use:** Cross-implementation validation
**Example:**
```json
{
  "description": "VIA-C PIR end-to-end test vectors with deterministic seeding",
  "params": {
    "n1": 64, "n2": 16,
    "q1": 1099511627776, "q2": 4294967296, "q3": 65536, "q4": 4096, "p": 16,
    "gadget_base_1": 4, "gadget_depth_1": 20,
    "gadget_base_2": 4, "gadget_depth_2": 16,
    "gadget_base_rsk": 4, "gadget_depth_rsk": 8,
    "key_dist_1": "ternary", "key_dist_2": "ternary", "key_bound_2": 1,
    "security_param": 0
  },
  "layout": {"num_rows": 2, "num_cols": 2, "ck_base": 2, "ck_depth": 40},
  "vectors": [
    {
      "name": "first_record",
      "setup_seed": "tv-setup-seed",
      "query_seed": "tv-query-0",
      "database": [[0, 1, 2, ...], ...],
      "query_index": 0,
      "expected_output": [0, 1, 2, ...]
    }
  ]
}
```

### Pattern 2: Pipeline Step Vectors (pipeline_steps.json)
**What:** Decrypted plaintext at each of 7 Answer pipeline steps for a single query
**When to use:** Step-by-step debugging for implementers
**Key design choice:** Capture decrypted plaintexts (not raw ciphertext coefficients) so vectors are robust to noise differences across implementations. The same plaintext must be recovered regardless of the exact noise values.
**Example:**
```json
{
  "description": "VIA-C Answer pipeline intermediate value vectors",
  "params": { ... },
  "layout": { ... },
  "setup_seed": "pipeline-setup-seed",
  "query_seed": "pipeline-query-seed",
  "query_index": 0,
  "database": [[...], ...],
  "steps": {
    "after_query_decomp": {
      "description": "Decrypted RGSW bits (dmux, cmux, crot)",
      "dmux_bits": [1, 0],
      "cmux_bits": [0, 1],
      "crot_bits": [1, 0]
    },
    "after_dmux": {
      "description": "Decrypted DMux outputs (I RLWE plaintexts)",
      "plaintexts": [[0, 0, ...], [0, 0, ..., <delta>, 0, ...]]
    },
    "after_modswitch": {
      "description": "Decrypted post-modswitch plaintexts",
      "plaintexts": [[...], [...]]
    },
    "after_first_dim": {
      "description": "Decrypted FirstDim outputs (J RLWE plaintexts)",
      "plaintexts": [[...], [...]]
    },
    "after_cmux": {
      "description": "Decrypted CMux output (single RLWE plaintext)",
      "plaintext": [...]
    },
    "after_crot": {
      "description": "Decrypted CRot output",
      "plaintext": [...]
    },
    "after_resp_comp": {
      "description": "Decrypted RespComp output (final answer)",
      "plaintext": [...]
    }
  }
}
```

### Pattern 3: Communication Size Module
**What:** Pure formula-based functions deriving sizes from PIRParams
**Key principle:** Each ring element contributes `n * ceil(log2(q))` bits. Use `q.bit_length()` for exact integer computation (avoids float issues with large moduli, consistent with project convention of integer-only arithmetic).

**Size formulas (from protocol structure analysis):**

**Query size:** The compressed query consists of `total_bits * depth` LWE ciphertexts, where each LWE is `(n1 + 1)` degree-1 ring elements at modulus `q1`.
- `total_bits = ceil(log2(I)) + ceil(log2(J)) + ceil(log2(n1/n2))`
- `num_lwe = total_bits * gadget_depth_1`
- Each LWE ciphertext has `(n1 + 1)` scalars mod q1 (n1 mask scalars + 1 body scalar)
- `query_bits = num_lwe * (n1 + 1) * q1.bit_length()`

**Answer size:** The compressed answer is a single RLWE ciphertext in R_{n2, q3}.
- 2 ring elements (mask + body), each with n2 coefficients mod q3
- `answer_bits = 2 * n2 * q3.bit_length()`

**Public parameter size:** Consists of:
1. LWE-to-RLWE key: `2 * (n1 - 1)` RLev ciphertexts, each with `gadget_depth_1` RLWE samples in R_{n1, q1}
   - `lwe_rlwe_bits = 2 * (n1 - 1) * gadget_depth_1 * 2 * n1 * q1.bit_length()`
2. RLWE-to-RGSW key (RLev(S^2)): `ck_depth` RLWE samples in R_{n1, q1}
   - `rlwe_rgsw_bits = ck_depth * 2 * n1 * q1.bit_length()`
3. Ring-switching key: `d = n1/n2` RLev ciphertexts, each with `gadget_depth_rsk` RLWE samples in R_{n2, q3}
   - `rsk_bits = d * gadget_depth_rsk * 2 * n2 * q3.bit_length()`

### Pattern 4: Demo Script Structure
**What:** argparse-based CLI following rms24-plinko-spec demo.py
**Template from reference:**
```python
#!/usr/bin/env python3
"""VIA-C PIR demo: end-to-end usage with timing and communication sizes."""

import argparse
import time

from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client, Server,
    TOY_PARAMS, REALISTIC_PARAMS,
    TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH,
    REALISTIC_I, REALISTIC_J, REALISTIC_CK_BASE, REALISTIC_CK_DEPTH,
)
from pir.via_c.sizes import query_size, answer_size, public_param_size


def format_bytes(n: int) -> str: ...
def format_time(seconds: float) -> str: ...

def run_demo(realistic: bool, verbose: bool, num_queries: int) -> None:
    # Select params
    # Create database
    # Time: Setup, Query, Answer, Recover
    # If verbose: 7-step Answer pipeline breakdown
    # Print communication sizes via sizes module
    ...
```

### Anti-Patterns to Avoid
- **Serializing to compute sizes:** Size formulas come from parameter counts, NOT from actually serializing ciphertext objects. The CONTEXT.md explicitly states "formula-based computation, no serialization needed."
- **Floating-point in size formulas:** Use `q.bit_length()` (exact integer) instead of `math.ceil(math.log2(q))` (float, may have precision issues with large moduli like q1 = 137438822401 * 274810798081).
- **Non-deterministic test vectors:** Every vector must use a fixed seed string. Do NOT use `random` or os.urandom. The entire point is cross-language reproducibility.
- **Modifying Server.answer for pipeline vectors:** Do NOT change the existing Server class. Instead, write a standalone function that re-executes the pipeline steps with intermediate decryption using the secret key (only test code has the secret key, by design). This keeps the production code clean.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JSON serialization | Custom binary format | `json` stdlib | Cross-language compatibility, human-readable |
| CLI argument parsing | Manual sys.argv parsing | `argparse` stdlib | Standard, handles help text and types |
| High-resolution timing | `time.time()` | `time.perf_counter()` | Monotonic, sub-microsecond resolution |
| Bit length of integer | `math.ceil(math.log2(q))` | `int.bit_length()` | Exact for integers, no float precision issues |

**Key insight:** This phase is glue code -- connecting existing protocol implementation to test infrastructure and user-facing tools. Zero new cryptographic primitives are needed.

## Common Pitfalls

### Pitfall 1: Float precision in size formulas with large moduli
**What goes wrong:** Using `math.ceil(math.log2(q1))` where q1 = 137438822401 * 274810798081 (~2^75) can give wrong results due to float precision.
**Why it happens:** Python floats are 64-bit IEEE 754, with 53-bit mantissa. `math.log2` of very large integers may round incorrectly.
**How to avoid:** Use `q.bit_length()` which is exact for integers. For q1, `bit_length()` returns 75 (or similar), which is the number of bits needed.
**Warning signs:** Size numbers that look off by 1 bit per coefficient.

### Pitfall 2: Pipeline vectors with wrong secret key
**What goes wrong:** Trying to decrypt intermediate ciphertexts with the wrong key at the wrong modulus.
**Why it happens:** The pipeline has modulus switches (q1 -> q2, q2 -> q3). After Step 3 (ModSwitch), ciphertexts are at q2, not q1. The secret key S1 is generated at q1 and must be re-keyed to q2 for decryption. After Step 7 (RespComp), the ciphertext is at q3 under key S2.
**How to avoid:** Track which modulus and key each step produces. Use `_rekey(sk, q_new)` pattern (already exists in resp_comp.py) to create the right key for each decryption.
**Warning signs:** Decrypted plaintexts are garbage (noise-dominated).

### Pitfall 3: JSON integer overflow in other languages
**What goes wrong:** JSON vectors with integer values > 2^53 cannot be exactly represented in JavaScript/JSON parsers that use IEEE 754 doubles.
**Why it happens:** q1 for realistic params is ~2^75 which exceeds JavaScript's Number.MAX_SAFE_INTEGER.
**How to avoid:** Test vectors should use TOY_PARAMS only (q1 = 2^40, well within 2^53). Document this limitation. If realistic-param vectors are ever needed, use string representation for large integers.
**Warning signs:** Validator in another language gets slightly wrong coefficient values.

### Pitfall 4: Seed ordering sensitivity
**What goes wrong:** Using the same seed for setup and query produces correct results in one implementation but different results in another.
**Why it happens:** The DeterministicSampler is stateful (counter-mode). The sequence of randbelow/uniform_poly calls must be identical. If an implementation calls sampler functions in a different order, the output diverges.
**How to avoid:** Use separate seed strings for setup and each query (e.g., "tv-setup-seed", "tv-query-0"). This isolates each phase's random state. Document the exact call sequence.
**Warning signs:** Two implementations agree on setup but diverge on query.

### Pitfall 5: DMux/CMux/CRot decryption for pipeline vectors
**What goes wrong:** Decrypting RGSW ciphertexts after QueryDecomp to extract bit values is non-trivial because RGSW is two RLev components, not a simple RLWE.
**Why it happens:** RGSW encrypts both -S*M and M at gadget-scaled levels. To verify "the bit is 1", you need to decrypt one of the m-RLev RLWE samples and check the decoded plaintext.
**How to avoid:** For pipeline step 1 (QueryDecomp), verify the decomposed bits indirectly by checking their effect on subsequent steps, OR decrypt the constant-coefficient of the first RLWE sample in the m-RLev component and divide by the corresponding gadget entry. Simpler: just record the known input bits (from the query index) as "expected" rather than trying to decrypt RGSW.
**Warning signs:** Complex decryption logic for a verification step.

## Code Examples

### Communication Size Functions (sizes.py)
```python
# Source: Derived from PIRParams fields and ciphertext structure analysis
import math
from pir.primitives.params import PIRParams


def _bits_per_ring_element(n: int, q: int) -> int:
    """Bits to represent one polynomial in R_{n,q}: n coefficients x bit_length(q)."""
    return n * q.bit_length()


def _bits_per_rlwe(n: int, q: int) -> int:
    """Bits for one RLWE ciphertext: 2 ring elements (mask + body)."""
    return 2 * _bits_per_ring_element(n, q)


def _bits_per_rlev(n: int, q: int, depth: int) -> int:
    """Bits for one RLev ciphertext: depth RLWE samples."""
    return depth * _bits_per_rlwe(n, q)


def query_size_bits(
    params: PIRParams, num_rows: int, num_cols: int,
) -> dict[str, int]:
    """Compute query size in bits with component breakdown."""
    d = params.d
    num_dmux = int(math.ceil(math.log2(num_rows))) if num_rows > 1 else 0
    num_cmux = int(math.ceil(math.log2(num_cols))) if num_cols > 1 else 0
    num_crot = int(math.ceil(math.log2(d))) if d > 1 else 0
    total_bits = num_dmux + num_cmux + num_crot
    depth = params.gadget_depth_1
    # Each LWE: (n1 + 1) scalars at q1 -- n1 mask scalars + 1 body
    lwe_size = (params.n1 + 1) * params.q1.bit_length()
    total = total_bits * depth * lwe_size
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "num_lwe_ciphertexts": total_bits * depth,
        "bits_per_lwe": lwe_size,
        "num_dmux_bits": num_dmux,
        "num_cmux_bits": num_cmux,
        "num_crot_bits": num_crot,
    }


def answer_size_bits(params: PIRParams) -> dict[str, int]:
    """Compute answer size in bits: single RLWE in R_{n2, q3}."""
    total = _bits_per_rlwe(params.n2, params.q3)
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "num_ring_elements": 2,
        "ring_degree": params.n2,
        "ring_modulus_bits": params.q3.bit_length(),
    }


def public_param_size_bits(
    params: PIRParams, ck_base: int, ck_depth: int,
) -> dict[str, int]:
    """Compute public parameter size in bits with component breakdown."""
    d = params.d
    # LWE-to-RLWE key: 2*(n1-1) RLev ciphertexts at (n1, q1, depth_1)
    lwe_rlwe = 2 * (params.n1 - 1) * _bits_per_rlev(
        params.n1, params.q1, params.gadget_depth_1
    )
    # RLWE-to-RGSW key: ck_depth RLWE samples at (n1, q1)
    rlwe_rgsw = ck_depth * _bits_per_rlwe(params.n1, params.q1)
    # Ring-switching key: d RLev ciphertexts at (n2, q3, depth_rsk)
    rsk = d * _bits_per_rlev(
        params.n2, params.q3, params.gadget_depth_rsk
    )
    total = lwe_rlwe + rlwe_rgsw + rsk
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "lwe_to_rlwe_key_bits": lwe_rlwe,
        "rlwe_to_rgsw_key_bits": rlwe_rgsw,
        "ring_switch_key_bits": rsk,
    }
```

### Test Vector Generation Approach
```python
# Source: Follows _create_e2e_setup and _roundtrip patterns from tests/via_c/test_e2e.py
import json
from pathlib import Path
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client, Server, TOY_PARAMS, TOY_I, TOY_J,
    TOY_CK_BASE, TOY_CK_DEPTH,
)

def generate_e2e_vectors() -> dict:
    """Generate deterministic e2e test vectors."""
    params = TOY_PARAMS
    I, J, d = TOY_I, TOY_J, params.d
    N = I * J * d  # 16

    database = [
        [(rec * params.n2 + c) % params.p for c in range(params.n2)]
        for rec in range(N)
    ]

    # Fixed seeds -- any implementation must use these exact strings
    setup_seed = b"tv-setup-seed"
    indices = [0, 3, 8, 15]  # first, early, middle, last

    vectors = []
    for idx in indices:
        client = Client(params)
        sampler = DeterministicSampler(setup_seed)
        pp = client.setup(sampler, I, J, TOY_CK_BASE, TOY_CK_DEPTH)
        server = Server(database, pp)

        query_seed = f"tv-query-{idx}".encode()
        q_sampler = DeterministicSampler(query_seed)
        query = client.query(idx, q_sampler)
        answer = server.answer(query)
        result = client.recover(answer)

        vectors.append({
            "name": f"index_{idx}",
            "setup_seed": setup_seed.decode(),
            "query_seed": query_seed.decode(),
            "query_index": idx,
            "expected_output": result,
        })

    return {
        "description": "VIA-C PIR e2e test vectors (TOY_PARAMS)",
        "params": { ... },  # serialize PIRParams fields
        "layout": {"num_rows": I, "num_cols": J,
                    "ck_base": TOY_CK_BASE, "ck_depth": TOY_CK_DEPTH},
        "database": database,
        "vectors": vectors,
    }
```

### Demo Script Timing Pattern
```python
# Source: Adapted from refs/rms24-plinko-spec/demo.py timing pattern
import time

# Setup timing
start = time.perf_counter()
pp = client.setup(sampler, I, J, ck_base, ck_depth)
setup_time = time.perf_counter() - start

# Query timing
start = time.perf_counter()
query = client.query(idx, q_sampler)
query_time = time.perf_counter() - start

# Answer timing
start = time.perf_counter()
answer = server.answer(query)
answer_time = time.perf_counter() - start

# Recover timing
start = time.perf_counter()
result = client.recover(answer)
recover_time = time.perf_counter() - start
```

### Pipeline Step Decryption Pattern
```python
# Source: Analysis of server.py Answer pipeline + rlwe.decrypt
from pir.primitives.rlwe import decrypt
from pir.primitives.resp_comp import _rekey

# After Step 2 (DMux): ciphertexts at q1 under S1
for ct in dmux_results:
    pt = decrypt(ct, sk1, q1, p)
    # pt.coefficients gives the decrypted plaintext

# After Step 3 (ModSwitch): ciphertexts at q2 under S1
# Need S1 re-keyed to q2
sk1_q2 = _rekey(sk1, q2)
for ct in c_switched:
    pt = decrypt(ct, sk1_q2, q2, p)

# After Step 4-6: ciphertexts at q2 under S1 (still)
# Use sk1_q2 for decryption

# After Step 7 (RespComp): ciphertext at q3 under S2
pt = decrypt(compressed_ct, sk2, q3, p)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hex-encoded test vectors | Integer array JSON | User decision | Simpler parsing, direct coefficient comparison |
| Raw ciphertext snapshots | Decrypted plaintext snapshots | User decision | Noise-robust, works across implementations with different noise profiles |
| Custom serialization for sizes | Formula-based from params | User decision | No serialization code needed, pure math |

**Deprecated/outdated:**
- None applicable -- this is the first implementation of these features.

## Open Questions

1. **Pipeline vector approach: instrumented server vs. standalone function**
   - What we know: CONTEXT.md says "capture after all 7 steps." The server.answer method does not expose intermediates. Two options: (a) add a `_answer_instrumented` method that returns intermediates, (b) write a standalone function in test code that re-implements the pipeline with intermediate capture.
   - What's unclear: Whether modifying Server to add a debug method is acceptable or whether all instrumentation must live in test code.
   - Recommendation: Write a standalone `_run_pipeline_with_intermediates()` function in the test/generation code that mirrors server.answer but captures intermediates. This keeps production code clean and follows the pattern of test-only helpers (like `_create_e2e_setup` in test_e2e.py). The function imports the same primitives as server.py and replays the steps.

2. **Vector generation: script vs. inline**
   - What we know: Vectors must be JSON files in tests/vectors/. They need to be generated somehow and committed.
   - What's unclear: Whether to have a generate_vectors.py script or generate inline within test_vectors.py with a "regenerate if missing" pattern.
   - Recommendation: Generate vectors inline within a helper function, and have the test file ONLY load and validate. A separate one-time generation script (or a pytest fixture with --generate flag) creates the JSON. The committed JSON files are the source of truth. Simplest approach: include generation as a `if __name__ == "__main__"` block in test_vectors.py or as a small script called once.

3. **What Delta values appear in pipeline step vectors**
   - What we know: After DMux, the selected row position gets a trivial encryption of Delta = ceil(q1/p). After ModSwitch to q2, this becomes approximately ceil(q2/p). The decoded plaintext should be 1 for the selected position and 0 elsewhere.
   - What's unclear: Exact plaintext values after decoding at each step, especially after FirstDim which does plaintext*ciphertext multiplication.
   - Recommendation: Generate the vectors empirically by running the pipeline and recording what comes out. The decrypted plaintext IS the expected value -- no need to predict it analytically.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (already configured) |
| Config file | pyproject.toml [tool.pytest.ini_options] |
| Quick run command | `python3 -m pytest tests/via_c/test_vectors.py -x` |
| Full suite command | `python3 -m pytest tests/ -m "not slow" -x` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TEST-08 | E2e roundtrip vectors match expected output | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestE2ERoundtripVectors -x` | Wave 0 |
| TEST-09 | Pipeline step vectors match expected intermediate values | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestPipelineStepVectors -x` | Wave 0 |
| DIAG-02 | Size functions return correct values for toy and realistic params | unit | `python3 -m pytest tests/via_c/test_vectors.py::TestCommunicationSizes -x` | Wave 0 |
| DIAG-03 | Demo script runs without error and produces output | smoke | `python3 demo.py --queries 1` (manual) | Wave 0 |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/via_c/ -x -m "not slow"`
- **Per wave merge:** `python3 -m pytest tests/ -m "not slow" -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/vectors/` -- new directory for JSON vector files
- [ ] `tests/vectors/e2e_roundtrip.json` -- e2e test vector data
- [ ] `tests/vectors/pipeline_steps.json` -- pipeline intermediate data
- [ ] `tests/via_c/test_vectors.py` -- test file loading and validating vectors
- [ ] `pir/via_c/sizes.py` -- communication size computation module
- [ ] `demo.py` -- demo script at project root

*(No framework install needed -- pytest already in dev deps)*

## Sources

### Primary (HIGH confidence)
- **Project codebase** -- direct reading of all source files in `pir/` and `tests/`
  - `pir/via_c/client.py` -- Client API surface (setup, query, recover)
  - `pir/via_c/server.py` -- Server.answer 7-step pipeline (the steps to instrument)
  - `pir/via_c/params.py` -- TOY_PARAMS, REALISTIC_PARAMS, PublicParams, setup_db
  - `pir/primitives/params.py` -- PIRParams dataclass fields (all size formula inputs)
  - `pir/primitives/ciphertext.py` -- All ciphertext types (size formula component counts)
  - `pir/primitives/sampling.py` -- DeterministicSampler (SHAKE-256 counter-mode)
  - `pir/primitives/query_comp.py` -- query_comp/query_decomp (query structure)
  - `pir/primitives/resp_comp.py` -- resp_comp/resp_comp_recover, _rekey helper
  - `tests/via_c/test_e2e.py` -- Existing e2e test patterns (_create_e2e_setup, _roundtrip)
  - `tests/conftest.py` -- Shared fixtures (seeded_sampler, ring_params)
- **refs/rms24-plinko-spec/demo.py** -- Reference demo.py template (990 lines, argparse+timing pattern)

### Secondary (MEDIUM confidence)
- **PIRParams field analysis** -- Size formulas derived from counting coefficients in each ciphertext type. Verified against ciphertext.py dataclass definitions and query_comp.py / resp_comp.py / ring_switch.py implementations.

### Tertiary (LOW confidence)
- None -- all findings based on direct codebase analysis.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all stdlib, no new dependencies
- Architecture: HIGH -- follows established project patterns (test_e2e.py, demo.py reference)
- Pitfalls: HIGH -- derived from direct codebase analysis of modulus chains and key structures
- Size formulas: MEDIUM -- coefficient counts derived from ciphertext types; exact formula for LWE-to-RLWE key count (2*(n1-1)) verified against LWEToRLWEKey.__post_init__ validation

**Research date:** 2026-03-11
**Valid until:** Stable -- no external dependencies that could change
