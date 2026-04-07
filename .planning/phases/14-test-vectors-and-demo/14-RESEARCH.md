# Phase 14: Test Vectors and Demo - Research

**Researched:** 2026-04-07
**Domain:** Deterministic test vectors, demo scripting, communication size analysis for VIA PIR
**Confidence:** HIGH

## Summary

Phase 14 creates three deliverables for VIA (not VIA-C): deterministic JSON test vectors, a verification test file, and a demo script with timing and communication sizes. It also migrates existing VIA-C artifacts to consistent directory locations.

The codebase already contains a complete, working VIA-C implementation of all three deliverables. The VIA versions adapt these existing patterns to VIA's 6-step pipeline (vs VIA-C's 7 steps), two-secret-key architecture (sk1 for large ring, sk2 for small ring), and fundamentally different query structure (direct RGSW ciphertexts vs compressed LWE). The key structural differences are: VIA uses c_rot as DMux root (no QueryDecomp/CRot), ring-switches before CMux (step 4), and c_sel is already at q2 (no mod-switching of RGSW needed).

The migration (demo.py to pir/via_c/demo.py, tests/vectors/ to tests/via_c/vectors/) is straightforward. Only two README.md files reference the old paths, and no CI config or Makefile exists to update.

**Primary recommendation:** Mirror the VIA-C test vector/demo patterns exactly, adapting for VIA's 6-step pipeline with two secret keys. The VIA-C files in `tests/via_c/test_vectors.py`, `demo.py`, and `pir/via_c/sizes.py` are production-quality templates; adapt rather than reinvent.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Demo lives at `pir/via/demo.py` -- callable via `python -m pir.via.demo` or `python pir/via/demo.py`
- **D-02:** Root `demo.py` (VIA-C) moves to `pir/via_c/demo.py`. Root file deleted or replaced with redirect note
- **D-03:** Include VIA pipeline step intermediates in `tests/via/vectors/pipeline_steps.json` capturing decrypted plaintexts at each of the 6 Answer steps
- **D-04:** Step names (6 steps): `after_dmux`, `after_modswitch`, `after_first_dim`, `after_ring_switch`, `after_cmux`, `after_final_modswitch`
- **D-05:** `pir/via/sizes.py` provides formula-based `query_size_bits`, `answer_size_bits`, `public_param_size_bits` (returns 0)
- **D-06:** Demo prints "0 B" for offline communication (public params), contrasting with VIA-C
- **D-07:** VIA query size breakdown shows c_ctrl, c_sel, c_rot, ring_switch_key per-component
- **D-08:** VIA vectors go in `tests/via/vectors/`
- **D-09:** Existing `tests/vectors/` moves to `tests/via_c/vectors/`, VECTORS_DIR updated

### Claude's Discretion
- Exact filenames within `tests/via/vectors/` (e.g., `e2e_roundtrip.json` vs `via_e2e_roundtrip.json`)
- Number of e2e roundtrip vectors (follow v1.0 pattern: >= 3, covering first/middle/last indices)
- Whether `_run_pipeline_with_intermediates()` is module-level helper or method
- Exact demo output formatting -- follow `pir/via_c/demo.py` style
- Whether `pir/via_c/demo.py` gets a `--via` flag removed or stays VIA-C only

### Deferred Ideas (OUT OF SCOPE)
- Realistic-params vector generation (too slow for CI)
- Batched ring-switch optimization
- Shared `pir/demo_utils.py` for `format_bytes/format_time`
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| VEC-01 | Cross-implementation test vectors with deterministic SHAKE-256 seeds for VIA protocol | E2e roundtrip JSON + pipeline steps JSON using DeterministicSampler(seed.encode()), adapted from VIA-C vector structure with 6 steps instead of 7. Decryption uses sk1 for steps 1-3, sk2 for steps 4-6 via _rekey. |
| VEC-02 | Demo script with per-step timing and communication size reporting for VIA | `pir/via/demo.py` mirrors `demo.py` structure; `pir/via/sizes.py` computes RGSW-based query sizes. Public params = 0 bits is the key differentiator from VIA-C. |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | 9.0.2 | Test runner | Already in project dev deps |
| json (stdlib) | 3.13 | Vector file I/O | Standard, no deps needed |
| time (stdlib) | 3.13 | Per-step timing | Used by existing demo.py |
| math (stdlib) | 3.13 | bit_length, log2 | Used by existing sizes.py |
| pathlib (stdlib) | 3.13 | Vector file paths | Used by existing test_vectors.py |
| argparse (stdlib) | 3.13 | CLI for demo | Used by existing demo.py |

### Supporting
No additional libraries needed. This phase uses only stdlib + project internals.

### Alternatives Considered
None. The stack is fully determined by existing project conventions.

**Installation:** No new packages needed. Existing `dev` extras cover all requirements.

## Architecture Patterns

### Recommended Project Structure
```
pir/via/
  __init__.py          # already exists, no changes needed
  client.py            # already exists
  server.py            # already exists
  params.py            # already exists
  sizes.py             # NEW: formula-based comm sizes
  demo.py              # NEW: demo with timing + sizes

pir/via_c/
  demo.py              # MOVED from root demo.py

tests/via/
  vectors/             # NEW directory
    e2e_roundtrip.json # NEW: VIA e2e test vectors
    pipeline_steps.json # NEW: VIA 6-step pipeline intermediates
  test_vectors.py      # NEW: test that loads/verifies vectors

tests/via_c/
  vectors/             # MOVED from tests/vectors/
    e2e_roundtrip.json # existing VIA-C vectors (moved)
    pipeline_steps.json # existing VIA-C vectors (moved)
  test_vectors.py      # existing, VECTORS_DIR path updated
```

### Pattern 1: VIA Client API (differs from VIA-C)
**What:** VIA Client takes layout params in constructor, not in setup().
**When to use:** All test vector and demo code that instantiates VIA Client.
**Critical difference:**
```python
# VIA-C pattern:
client = Client(params)
pp = client.setup(sampler, I, J, ck_base, ck_depth)

# VIA pattern:
client = Client(params, num_rows, num_cols)
pp = client.setup(sampler)
```
This affects both test_vectors.py and demo.py. VIA has no ck_base/ck_depth parameters since it eliminates offline communication.

### Pattern 2: Two-Secret-Key Decryption for Pipeline Instrumentation
**What:** VIA uses sk1 for large-ring ciphertexts and sk2 for small-ring ciphertexts. Pipeline intermediates must be decrypted with the correct key at the correct modulus.
**When to use:** `_run_pipeline_with_intermediates()` in test_vectors.py.
**Key mapping:**

| Step | Ciphertext Ring | Key | Modulus | Decrypt Function |
|------|----------------|-----|---------|-----------------|
| after_dmux | R_{n1,q1} | sk1 | q1 | `decrypt(ct, sk1, q1, p)` |
| after_modswitch | R_{n1,q2} | sk1 rekeyed to q2 | q2 | `decrypt(ct, _rekey(sk1, q2), q2, p)` |
| after_first_dim | R_{n1,q2} | sk1 rekeyed to q2 | q2 | `decrypt(ct, _rekey(sk1, q2), q2, p)` |
| after_ring_switch | R_{n2,q2} | sk2 | q2 | `decrypt(ct, sk2, q2, p)` |
| after_cmux | R_{n2,q2} | sk2 | q2 | `decrypt(ct, sk2, q2, p)` |
| after_final_modswitch | ModSwitchedCT (q3,q4) | sk2 | q3,q4 | `decrypt_asymmetric(ct, sk2, q3, q4, p)` |

**Critical:** sk2 is generated at q2 in VIA (not q3 as in VIA-C). For step 6 decryption, `decrypt_asymmetric` handles the q3/q4 asymmetric moduli internally -- sk2 at q2 is centered and reduced.

### Pattern 3: VIA Query Size Computation (differs fundamentally from VIA-C)
**What:** VIA sends direct RGSW ciphertexts (no LWE compression, no PRG seed). Size is sum of RGSW/RLWE/RLev components.
**When to use:** `pir/via/sizes.py`.
**Components:**
```
Query size = c_ctrl_size + c_sel_size + c_rot_size + rsk_size

c_ctrl: ceil(log2(I)) RGSW ciphertexts in R_{n1,q1} with gadget (B1, l1)
  Each RGSW = 2 RLev = 2 * l1 * 2 * n1 * bitlen(q1)

c_sel: ceil(log2(J)) RGSW ciphertexts in R_{n2,q2} with gadget (B2, l2)
  Each RGSW = 2 RLev = 2 * l2 * 2 * n2 * bitlen(q2)

c_rot: 1 RLWE ciphertext in R_{n1,q1}
  = 2 * n1 * bitlen(q1)

ring_switch_key: d = n1/n2 RLev ciphertexts in R_{n2,q2} with gadget (B_rsk, l_rsk)
  Each RLev = l_rsk * 2 * n2 * bitlen(q2)
```

### Pattern 4: VIA Answer Size (asymmetric moduli)
**What:** VIA answer is a ModSwitchedCiphertext with mask at q3, body at q4 -- both in R_{n2}.
**Differs from VIA-C:** VIA-C answer is a standard RLWE in R_{n2,q3} (symmetric q3).
**Computation:**
```
Answer size = n2 * bitlen(q3) + n2 * bitlen(q4)  # mask + body at different moduli
```

### Pattern 5: Deterministic Seeding Convention
**What:** All randomness flows through DeterministicSampler with string seeds.
**Convention (from existing VIA-C vectors):**
```python
# E2e roundtrip: shared setup seed, per-index query seed
setup_sampler = DeterministicSampler(vec["setup_seed"].encode())  # "tv-setup-seed"
query_sampler = DeterministicSampler(vec["query_seed"].encode())  # "tv-query-0"

# Pipeline steps: separate seeds
setup_sampler = DeterministicSampler(data["setup_seed"].encode())  # "pipeline-setup-seed"
query_sampler = DeterministicSampler(data["query_seed"].encode())  # "pipeline-query-0"
```

### Anti-Patterns to Avoid
- **Importing VIA-C types in VIA code:** VIA and VIA-C are sibling packages. Never `from pir.via_c import ...` in VIA code.
- **Using trivial_ct for DMux seed:** VIA uses `c_rot` from query as DMux root, not a trivial ciphertext.
- **Mod-switching c_sel RGSW:** VIA's c_sel is already at q2 (generated under sk2 at q2). No `_mod_switch_rgsw` needed.
- **Serializing objects for size computation:** Use formula-based bit counting only. No pickle/JSON serialization of ciphertext objects.
- **Accessing _sk1/_sk2 before query():** These are None until `client.query()` is called. The test must call `query()` before attempting pipeline instrumentation.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Ring element bit sizes | Custom bit counting | `_bits_per_ring_element`, `_bits_per_rlwe`, `_bits_per_rlev` from via_c/sizes.py | Formulas are identical between VIA and VIA-C; only composition differs |
| Pipeline step execution | Re-implementing primitives | Call `pir.via.server._dmux_step`, `_mod_switch_step`, etc. directly | Helpers already extracted as module-level functions in Phase 13 |
| Decryption at different moduli | Custom mod-switch + decrypt | `_rekey(sk, q_new)` from `pir.primitives.resp_comp` | Handles centering and reduction correctly |
| RGSW size formula | Counting RLWE samples manually | `_bits_per_rgsw = 2 * _bits_per_rlev(n, q, depth)` | Standard formula: RGSW = 2 RLev = 2 * depth RLWE |
| Byte formatting | Custom formatting | Copy `format_bytes()` and `format_time()` from existing demo.py | Battle-tested, handles B/KiB/MiB/GiB |

**Key insight:** VIA-C already has every building block. The VIA versions compose the same primitives differently (6 steps instead of 7, two keys instead of one, RGSW queries instead of LWE, ring-switch before CMux). Adapting existing code is the right approach.

## Common Pitfalls

### Pitfall 1: Wrong Secret Key for Decryption
**What goes wrong:** Using sk1 to decrypt a post-ring-switch ciphertext (which is now under sk2 in R_{n2,q2}) produces garbage.
**Why it happens:** VIA has two keys; the key boundary is at ring switch (step 4). Steps 1-3 are under sk1 in R_{n1}, steps 4-6 are under sk2 in R_{n2}.
**How to avoid:** Map each step to its (key, modulus, ring degree) triple explicitly. The table in Pattern 2 above is the definitive reference.
**Warning signs:** Decrypted intermediates that look like random noise instead of recognizable patterns (e.g., selection indicators for DMux).

### Pitfall 2: Forgetting to Rekey sk1 to q2
**What goes wrong:** Using sk1 (at q1) to decrypt a ciphertext at q2 produces wrong results due to modulus mismatch.
**Why it happens:** sk1 is generated at q1, but after ModSwitch (step 2), ciphertexts are at q2. Must use `_rekey(sk1, q2)`.
**How to avoid:** Always use `_rekey(sk1, q2)` for steps 2 and 3. Do NOT rekey sk2 -- it's already at q2.
**Warning signs:** Assertion failures on steps after_modswitch and after_first_dim.

### Pitfall 3: Confusing VIA and VIA-C Client APIs
**What goes wrong:** Passing `(params)` to VIA Client constructor (like VIA-C) omits the required `num_rows` and `num_cols` arguments, causing TypeError.
**Why it happens:** VIA Client takes `(params, num_rows, num_cols)` in `__init__`, while VIA-C takes just `(params)`.
**How to avoid:** Use `Client(params, I, J)` for VIA, `Client(params)` for VIA-C. In VIA, `setup(sampler)` takes no layout args; in VIA-C, `setup(sampler, I, J, ck_base, ck_depth)` takes all layout args.
**Warning signs:** TypeError at Client instantiation.

### Pitfall 4: Breaking CI with Partial Migration
**What goes wrong:** Moving `tests/vectors/` to `tests/via_c/vectors/` without simultaneously updating `VECTORS_DIR` in `tests/via_c/test_vectors.py` causes test failures.
**Why it happens:** The path change and the code change must be atomic -- committed together so no intermediate state breaks.
**How to avoid:** Do the migration (git mv + code edit) in one commit. Verify `tests/via_c/test_vectors.py` still passes after the move.
**Warning signs:** FileNotFoundError in pytest output.

### Pitfall 5: VIA Answer Size Uses Asymmetric Moduli
**What goes wrong:** Computing answer size as `2 * n2 * bitlen(q3)` (like VIA-C) is wrong. VIA uses ModSwitchedCiphertext with mask at q3 and body at q4.
**Why it happens:** VIA-C's answer is symmetric RLWE at q3 (both mask and body at q3). VIA's final mod-switch produces asymmetric (q3, q4).
**How to avoid:** Answer size = `n2 * bitlen(q3) + n2 * bitlen(q4)`.
**Warning signs:** Answer size doesn't match expected formula from paper.

### Pitfall 6: Pipeline Steps Must Use Server Helpers, Not Server.answer()
**What goes wrong:** Calling `server.answer(query)` returns only the final VIAAnswer -- no intermediates are captured.
**Why it happens:** The server's `answer()` method is a black box. Pipeline instrumentation requires calling the individual `_dmux_step`, `_mod_switch_step`, etc. helpers directly.
**How to avoid:** `_run_pipeline_with_intermediates()` must import and call the 6 helpers from `pir.via.server` and decrypt after each step.
**Warning signs:** `_run_pipeline_with_intermediates()` produces no intermediate data.

## Code Examples

### E2e Roundtrip JSON Structure (VIA adaptation)
```json
{
  "description": "VIA PIR end-to-end test vectors with deterministic seeding (TOY_PARAMS)",
  "generator": "via-spec reference implementation",
  "params": {
    "n1": 128, "n2": 32,
    "q1": 1099511627776, "q2": 4294967296, "q3": 16777216, "q4": 65536,
    "p": 256,
    "gadget_base_1": 4, "gadget_depth_1": 20,
    "gadget_base_2": 4, "gadget_depth_2": 16,
    "gadget_base_rsk": 4, "gadget_depth_rsk": 16,
    "key_dist_1": "ternary", "key_dist_2": "ternary",
    "key_bound_2": 1, "security_param": 0
  },
  "layout": {
    "num_rows": 2,
    "num_cols": 2
  },
  "database": [...],
  "vectors": [
    {
      "name": "index_0",
      "setup_seed": "tv-setup-seed",
      "query_seed": "tv-query-0",
      "query_index": 0,
      "expected_output": [...]
    }
  ]
}
```
Note: VIA layout has NO `ck_base`/`ck_depth` fields (VIA eliminates offline setup).

### Pipeline Steps JSON Structure (VIA adaptation -- 6 steps)
```json
{
  "description": "VIA Answer pipeline intermediate value vectors (decrypted plaintexts)",
  "steps": {
    "after_dmux": {
      "description": "Decrypted DMux outputs (I RLWE plaintexts at q1, decrypt with sk1)",
      "plaintexts": [[...], [...]]
    },
    "after_modswitch": {
      "description": "Decrypted post-modswitch plaintexts (I RLWE at q2, decrypt with sk1@q2)",
      "plaintexts": [[...], [...]]
    },
    "after_first_dim": {
      "description": "Decrypted FirstDim outputs (J RLWE at q2, decrypt with sk1@q2)",
      "plaintexts": [[...], [...]]
    },
    "after_ring_switch": {
      "description": "Decrypted RingSwitch outputs (J RLWE at n2,q2, decrypt with sk2)",
      "plaintexts": [[...], [...]]
    },
    "after_cmux": {
      "description": "Decrypted CMux output (1 RLWE at n2,q2, decrypt with sk2)",
      "plaintext": [...]
    },
    "after_final_modswitch": {
      "description": "Decrypted final output (ModSwitchedCT at q3,q4, decrypt_asymmetric with sk2)",
      "plaintext": [...]
    }
  }
}
```

### VIA _run_pipeline_with_intermediates() skeleton
```python
# Source: adapted from tests/via_c/test_vectors.py::_run_pipeline_with_intermediates
from pir.via.server import (
    _dmux_step, _mod_switch_step, _first_dim,
    _ring_switch_cols, _cmux_step, _final_mod_switch,
)
from pir.primitives.rlwe import decrypt, decrypt_asymmetric
from pir.primitives.resp_comp import _rekey

def _run_pipeline_with_intermediates(client, server, query):
    pp = server._public_params
    params = pp.params
    sk1, sk2 = client._sk1, client._sk2
    sk1_q2 = _rekey(sk1, params.q2)

    steps = {}

    # Step 1: DMux
    dmux_results = _dmux_step(query.c_ctrl, query.c_rot,
                               params.gadget_base_1, params.gadget_depth_1)
    steps["after_dmux"] = {
        "plaintexts": [decrypt(ct, sk1, params.q1, params.p).coefficients
                       for ct in dmux_results]
    }

    # Step 2: ModSwitch
    c_switched = _mod_switch_step(dmux_results, params.q2)
    steps["after_modswitch"] = {
        "plaintexts": [decrypt(ct, sk1_q2, params.q2, params.p).coefficients
                       for ct in c_switched]
    }

    # Step 3: FirstDim
    first_dim = _first_dim(c_switched, server._encoded_db,
                           pp.num_rows, pp.num_cols, params.n1, params.q2)
    steps["after_first_dim"] = {
        "plaintexts": [decrypt(ct, sk1_q2, params.q2, params.p).coefficients
                       for ct in first_dim]
    }

    # Step 4: RingSwitch -- NOW UNDER sk2
    ring_switched = _ring_switch_cols(first_dim, query.ring_switch_key,
                                      params.gadget_base_rsk, params.gadget_depth_rsk)
    steps["after_ring_switch"] = {
        "plaintexts": [decrypt(ct, sk2, params.q2, params.p).coefficients
                       for ct in ring_switched]
    }

    # Step 5: CMux
    selected = _cmux_step(query.c_sel, ring_switched,
                          params.gadget_base_2, params.gadget_depth_2)
    steps["after_cmux"] = {
        "plaintext": decrypt(selected, sk2, params.q2, params.p).coefficients
    }

    # Step 6: Final ModSwitch (asymmetric)
    answer = _final_mod_switch(selected, params.q3, params.q4)
    steps["after_final_modswitch"] = {
        "plaintext": decrypt_asymmetric(
            answer.answer, sk2, params.q3, params.q4, params.p
        ).coefficients
    }

    return steps
```

### VIA sizes.py query_size_bits skeleton
```python
# Source: adapted from pir/via_c/sizes.py
import math
from pir.primitives.params import PIRParams

def _bits_per_ring_element(n: int, q: int) -> int:
    return n * q.bit_length()

def _bits_per_rlwe(n: int, q: int) -> int:
    return 2 * _bits_per_ring_element(n, q)

def _bits_per_rlev(n: int, q: int, depth: int) -> int:
    return depth * _bits_per_rlwe(n, q)

def _bits_per_rgsw(n: int, q: int, depth: int) -> int:
    return 2 * _bits_per_rlev(n, q, depth)

def query_size_bits(params: PIRParams, num_rows: int, num_cols: int) -> dict:
    log_row = int(math.ceil(math.log2(num_rows))) if num_rows > 1 else 0
    log_col = int(math.ceil(math.log2(num_cols))) if num_cols > 1 else 0
    d = params.d  # n1 // n2

    c_ctrl_bits = log_row * _bits_per_rgsw(params.n1, params.q1, params.gadget_depth_1)
    c_sel_bits = log_col * _bits_per_rgsw(params.n2, params.q2, params.gadget_depth_2)
    c_rot_bits = _bits_per_rlwe(params.n1, params.q1)
    rsk_bits = d * _bits_per_rlev(params.n2, params.q2, params.gadget_depth_rsk)

    total = c_ctrl_bits + c_sel_bits + c_rot_bits + rsk_bits
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "c_ctrl_bits": c_ctrl_bits,
        "c_sel_bits": c_sel_bits,
        "c_rot_bits": c_rot_bits,
        "ring_switch_key_bits": rsk_bits,
        "num_ctrl_rgsw": log_row,
        "num_sel_rgsw": log_col,
    }

def answer_size_bits(params: PIRParams) -> dict:
    # Asymmetric: mask at q3, body at q4, both in R_{n2}
    mask_bits = _bits_per_ring_element(params.n2, params.q3)
    body_bits = _bits_per_ring_element(params.n2, params.q4)
    total = mask_bits + body_bits
    return {
        "total_bits": total,
        "total_bytes": (total + 7) // 8,
        "mask_bits": mask_bits,
        "body_bits": body_bits,
        "ring_degree": params.n2,
    }

def public_param_size_bits(params: PIRParams) -> dict:
    # VIA eliminates offline communication
    return {"total_bits": 0, "total_bytes": 0}
```

### VIA Demo verbose pipeline timing (6 steps)
```python
# Source: adapted from demo.py::_answer_verbose
def _answer_verbose(server, query):
    pp = server._public_params
    params = pp.params
    timings = []

    t0 = time.perf_counter()
    dmux_results = _dmux_step(query.c_ctrl, query.c_rot,
                               params.gadget_base_1, params.gadget_depth_1)
    timings.append(("DMux", time.perf_counter() - t0))

    t0 = time.perf_counter()
    c_switched = _mod_switch_step(dmux_results, params.q2)
    timings.append(("ModSwitch", time.perf_counter() - t0))

    t0 = time.perf_counter()
    first_dim = _first_dim(c_switched, server._encoded_db,
                           pp.num_rows, pp.num_cols, params.n1, params.q2)
    timings.append(("FirstDim", time.perf_counter() - t0))

    t0 = time.perf_counter()
    ring_switched = _ring_switch_cols(first_dim, query.ring_switch_key,
                                      params.gadget_base_rsk, params.gadget_depth_rsk)
    timings.append(("RingSwitch", time.perf_counter() - t0))

    t0 = time.perf_counter()
    selected = _cmux_step(query.c_sel, ring_switched,
                          params.gadget_base_2, params.gadget_depth_2)
    timings.append(("CMux", time.perf_counter() - t0))

    t0 = time.perf_counter()
    answer = _final_mod_switch(selected, params.q3, params.q4)
    timings.append(("FinalModSwitch", time.perf_counter() - t0))

    return answer, timings
```

## State of the Art

| Old Approach (VIA-C) | Current Approach (VIA) | When Changed | Impact |
|----------------------|----------------------|--------------|--------|
| LWE-compressed query with PRG seed | Direct RGSW ciphertexts | VIA paper (2025) | Query larger, but no offline setup |
| Public params contain keys (offline comm) | Public params = 0 bytes (no keys) | VIA paper (2025) | Key selling point of VIA |
| 7-step pipeline (QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp) | 6-step pipeline (DMux, ModSwitch, FirstDim, RingSwitch, CMux, FinalModSwitch) | VIA paper (2025) | Simpler pipeline, ring switch before CMux |
| Single secret key S1 + S2 generated during setup | Fresh S1, S2, RSK per query | VIA paper (2025) | Forward secrecy, no key material in pp |
| Symmetric answer at q3 | Asymmetric answer at (q3, q4) | VIA paper (2025) | Different answer size formula |

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 |
| Config file | `pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `python3 -m pytest tests/via/ -x -q` |
| Full suite command | `python3 -m pytest tests/ -x` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| VEC-01 | E2e roundtrip vectors load and reproduce | unit | `python3 -m pytest tests/via/test_vectors.py::TestE2ERoundtripVectors -x` | Wave 0 |
| VEC-01 | Pipeline step vectors load and reproduce | unit | `python3 -m pytest tests/via/test_vectors.py::TestPipelineStepVectors -x` | Wave 0 |
| VEC-01 | VIA-C vectors still pass after migration | regression | `python3 -m pytest tests/via_c/test_vectors.py -x` | Existing (path update needed) |
| VEC-02 | Demo runs without error (toy params) | smoke | `python3 -m pir.via.demo` | Wave 0 |
| VEC-02 | Demo --verbose shows pipeline timing | smoke | `python3 -m pir.via.demo --verbose` | Wave 0 |
| VEC-02 | Sizes module computes correct formulas | unit | `python3 -c "from pir.via.sizes import query_size_bits, answer_size_bits, public_param_size_bits; print('OK')"` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/via/ -x -q`
- **Per wave merge:** `python3 -m pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/via/vectors/e2e_roundtrip.json` -- VIA e2e vector file
- [ ] `tests/via/vectors/pipeline_steps.json` -- VIA pipeline step vector file
- [ ] `tests/via/test_vectors.py` -- VIA vector verification tests
- [ ] `pir/via/sizes.py` -- Communication size computation module
- [ ] `pir/via/demo.py` -- Demo script with timing and sizes
- [ ] `tests/via/vectors/` directory -- must be created

## Open Questions

1. **Ring switch plaintext shape after projection**
   - What we know: Ring switch projects R_{n1,q2} to R_{n2,q2}, extracting slot 0 (first n2 coefficients effectively). The decrypted plaintext after ring switch should have n2 coefficients.
   - What's unclear: Whether the ring-switched intermediate at step 4, when decrypted, will produce clean slot-0 values that match expectations. The VIA-C pipeline doesn't have this step, so there's no existing reference vector.
   - Recommendation: Generate vectors by running the pipeline, decrypt, and inspect the intermediates. The e2e test already passes (confirming the full pipeline works), so intermediates should be consistent. LOW risk.

2. **Exact plaintext values at after_ring_switch step**
   - What we know: After FirstDim, each column j holds the plaintext-ciphertext inner product at n1 degree. After ring switch, only the first n2 coefficients (slot 0 projection) survive.
   - What's unclear: The exact coefficient pattern -- for TOY_PARAMS with n1=128, n2=32, the ring switch extracts the first 32 coefficients of what was a 128-degree polynomial.
   - Recommendation: The vector generator script will determine these values empirically. The test then pins them. This is by design -- that's what test vectors are for.

## Sources

### Primary (HIGH confidence)
- `pir/via/server.py` -- 6-step pipeline helpers, confirmed by passing e2e tests (49 tests, 2.81s)
- `pir/via/client.py` -- Client API with (params, num_rows, num_cols) constructor
- `pir/via/params.py` -- TOY_PARAMS (n1=128, n2=32, p=256, q3=2^24, q4=2^16)
- `tests/via_c/test_vectors.py` -- Existing test vector verification pattern (9 tests, 28.57s)
- `pir/via_c/sizes.py` -- Existing size computation primitives
- `demo.py` -- Existing VIA-C demo pattern (root file, to be moved)
- `tests/vectors/e2e_roundtrip.json` -- VIA-C e2e vector JSON structure
- `tests/vectors/pipeline_steps.json` -- VIA-C pipeline step JSON structure

### Secondary (MEDIUM confidence)
- Step-by-step decryption key mapping derived from VIA client.py key generation (sk1 at q1, sk2 at q2) and server.py pipeline structure

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- stdlib only, no external deps
- Architecture: HIGH -- adapting from working VIA-C patterns with well-understood structural differences
- Pitfalls: HIGH -- derived from analyzing the two-key architecture and modulus chain in actual code
- Size formulas: HIGH -- derived from VIA-C sizes.py primitives and VIA query/answer structure in params.py

**Research date:** 2026-04-07
**Valid until:** 2026-05-07 (stable -- internal project, no external deps changing)
