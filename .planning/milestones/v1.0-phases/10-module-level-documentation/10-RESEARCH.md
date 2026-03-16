# Phase 10: Module-Level Documentation - Research

**Researched:** 2026-03-16
**Domain:** Technical documentation (Python package README files)
**Confidence:** HIGH

## Summary

Phase 10 creates two missing README.md files (`pir/README.md` and `pir/via_c/README.md`) to close the sole remaining v1.0 gap: requirement DIAG-05. The existing `pir/primitives/README.md` (544 lines) provides a comprehensive style reference, but the CONTEXT.md decisions explicitly call for SHORTER documents -- `pir/README.md` at ~50-80 lines and `pir/via_c/README.md` at ~80-120 lines -- because these packages have fewer internal modules than primitives/.

This is a pure documentation phase. No code changes are needed. No tests will break or need updating. The work is constrained by detailed CONTEXT.md decisions covering content structure, audience, tone, and specific sections for each README. All source files have been reviewed: docstrings exist on all public classes and functions, SEC:/OPT: annotations are in place (DIAG-04 complete), and the codebase is stable at 373 passing tests with clean mypy --strict.

**Primary recommendation:** Write both READMEs in a single plan with two tasks (one per file), using the existing primitives/README.md as a style reference but at much lower verbosity. Verify by confirming files exist and content matches the CONTEXT.md structural requirements.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- `pir/README.md`: High-level overview (~50-80 lines) -- purpose, package structure map, brief glossary, architecture note, quick-start example, paper mapping table, testing section, pointers to subpackage READMEs
- `pir/via_c/README.md`: Moderate detail (~80-120 lines) -- purpose, Client/Server class summaries with key method signatures, parameter presets table with variable definitions (n1 = large ring dimension, n2 = small ring dimension, etc.), usage example, sizes API section
- Do NOT mirror the exhaustive per-module style of primitives/README.md -- these packages have fewer moving parts
- Brief paragraph in pir/README.md about typing.Protocol structural subtyping for drop-in replacement, mentioning RingElement in protocols.py
- Brief table in pir/README.md defining: R_{n,q}, RLWE, RGSW, n1/n2, q1..q4/p, Delta (1-2 sentences per term)
- Primary audience: implementers building VIA-C in other languages, validating against this spec's test suite
- Technical, precise, code-focused tone
- Brief contextual opening (what VIA-C is, what this spec provides), then straight to technical content
- Standalone -- no reference to rms24-plinko-spec sister project
- Include "Testing Against This Spec" section in pir/README.md pointing to pytest command, test vector JSON files from Phase 9, test_vectors.py for expected format
- Minimal PIR roundtrip (Setup -> Query -> Answer -> Recover) using TOY_PARAMS, ~15-20 lines
- pir/via_c/README.md gets its own usage example (not just a pointer to pir/README.md)
- End quick-start with pointer to demo.py for runnable version with timing and sizes
- Brief section in via_c/README.md documenting the 4 size functions with a short code example
- Section-level mapping table in pir/README.md only (not via_c/)
- Module/feature to paper section mapping: ring arithmetic -> 2.1, gadget decomposition -> 2.2, gates -> Section 3 Alg 1-2, LWE-to-RLWE -> 4.1, query comp -> 4.2 Fig 6, resp comp -> 4.3 Fig 7, full protocol -> Fig 8
- Include one-liner crediting Respire (Burton et al. 2024) for response compression technique
- Parameter presets table should define variable meanings (n1 = large ring dimension, n2 = small ring dimension)
- Paper mapping table style: Module | Paper Reference columns
- Key concepts glossary as a table: Term | Meaning columns
- Architecture paragraph should mention "structural subtyping" and "drop-in replacement" explicitly

### Claude's Discretion
- Exact section ordering within each README
- Exact wording of glossary definitions
- Whether quick-start example uses inline comments or separate explanation
- Formatting choices (heading levels, table vs list for presets)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DIAG-05 | Module-level documentation: every package directory has a README.md describing the module's purpose, API surface, and usage examples; all public classes and functions have docstrings | Two READMEs needed: `pir/README.md` and `pir/via_c/README.md`. `pir/primitives/README.md` already exists (544 lines). All public classes/functions already have docstrings (verified across codebase). |
</phase_requirements>

## Standard Stack

Not applicable -- this phase creates Markdown documentation files only. No libraries, dependencies, or code changes.

## Architecture Patterns

### File Locations

```
pir/
  README.md              # NEW: Top-level package overview (~50-80 lines)
  __init__.py            # Exists: re-exports RingElement, PolynomialRing, PIRParams, DeterministicSampler
  protocols.py           # Exists: RingElement, PIRClient, PIRServer, PIRModule Protocols
  primitives/
    README.md            # Exists: 544-line comprehensive per-module reference
    __init__.py          # Exists: exports all primitive types and functions
    [12 modules]         # ring.py, params.py, sampling.py, gadget.py, ring_ops.py, etc.
  via_c/
    README.md            # NEW: VIA-C protocol module documentation (~80-120 lines)
    __init__.py          # Exists: re-exports Client, Server, PublicParams, presets, size functions
    client.py            # Exists: Client class (setup, query, recover)
    server.py            # Exists: Server class (__init__, answer)
    params.py            # Exists: PublicParams, CompressedQuery, CompressedAnswer, presets, setup_db
    sizes.py             # Exists: 4 size computation functions
```

### Pattern: README Content Structure (from primitives/README.md)

The existing primitives/README.md follows this pattern:
- **Purpose** section (1 paragraph describing the subpackage)
- **Modules** section with per-module entries, each containing: Purpose, Key class, Public API (bullet list), Usage example (code block)
- **Protocol Interface** section at the end

For `pir/README.md` and `pir/via_c/README.md`, the CONTEXT.md decisions call for a LIGHTER structure -- overview-level, not per-module breakdowns.

### Pattern: pir/README.md Structure (recommended ordering)

1. **Title + opening** -- What VIA-C is, what this spec provides (~3-4 lines)
2. **Package Structure** -- Map of pir/, primitives/, via_c/ with one-line descriptions
3. **Key Concepts** -- Glossary table (R_{n,q}, RLWE, RGSW, n1/n2, q1..q4/p, Delta)
4. **Architecture** -- Protocol-based structural subtyping paragraph (RingElement, drop-in replacement)
5. **Quick Start** -- Minimal PIR roundtrip ~15-20 lines using TOY_PARAMS, pointer to demo.py
6. **Paper Cross-References** -- Module | Paper Reference table + Respire credit
7. **Testing Against This Spec** -- pytest command, test vector files, test_vectors.py format
8. **Subpackage Documentation** -- Pointers to primitives/README.md and via_c/README.md

### Pattern: pir/via_c/README.md Structure (recommended ordering)

1. **Title + opening** -- What the via_c module provides (~2-3 lines)
2. **Client** -- Class summary with key method signatures (setup, query, recover)
3. **Server** -- Class summary with key method signatures (__init__, answer)
4. **Parameter Presets** -- Table with TOY_PARAMS and REALISTIC_PARAMS values, variable definitions
5. **Usage Example** -- VIA-C protocol usage with Client/Server, ~15-20 lines
6. **Communication Sizes** -- 4 size functions with a short code example
7. **Supporting Types** -- PublicParams, CompressedQuery, CompressedAnswer, setup_db (brief)

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| API signature extraction | Manual typing of signatures | Read actual source files for accurate signatures | Docstrings and source are authoritative; copying prevents drift |
| Parameter preset values | Typing values from memory | Read `pir/via_c/params.py` for exact constants | TOY_PARAMS and REALISTIC_PARAMS have specific numeric values that must be exact |
| Paper section references | Guessing section numbers | Use the mapping from CONTEXT.md decisions | Paper references are specified in the discussion |

## Common Pitfalls

### Pitfall 1: Over-documenting (Scope Creep to primitives/ Style)
**What goes wrong:** Writing 200+ lines per README, duplicating primitives/README.md's per-module exhaustive style
**Why it happens:** The existing primitives/README.md is 544 lines, and the natural tendency is to match that depth
**How to avoid:** Strictly follow CONTEXT.md line targets: pir/README.md ~50-80 lines, pir/via_c/README.md ~80-120 lines
**Warning signs:** Per-module breakdowns appearing; listing every function parameter

### Pitfall 2: Inaccurate Code Examples
**What goes wrong:** Code examples that don't actually work with the current API
**Why it happens:** Writing examples from memory rather than checking actual function signatures
**How to avoid:** Verify every import path and function signature against the actual source files. Key details: `Client.__init__` takes `params` only; `Client.setup` takes `sampler, num_rows, num_cols, ck_base, ck_depth`; `Server.__init__` takes `database, public_params`
**Warning signs:** Import paths that don't match `__init__.py` re-exports; wrong parameter names

### Pitfall 3: Wrong Parameter Preset Values
**What goes wrong:** Listing incorrect values in the presets table
**Why it happens:** Transcription errors from source code
**How to avoid:** Copy exact values from `pir/via_c/params.py`. Key values:
- TOY_PARAMS: n1=64, n2=16, q1=2^40, q2=2^32, q3=2^16, q4=2^12, p=16, security_param=0
- REALISTIC_PARAMS: n1=2048, n2=512, q1=~2^75, q2=~2^34, q3=~2^23, q4=2^12, p=16, security_param=128
- TOY layout: I=2, J=2; REALISTIC layout: I=2048, J=16384

### Pitfall 4: Referencing Nonexistent Files
**What goes wrong:** Pointing to test files or vector files that don't exist or have wrong names
**Why it happens:** Guessing filenames
**How to avoid:** Actual paths verified:
- Test vectors: `tests/vectors/e2e_roundtrip.json`, `tests/vectors/pipeline_steps.json`
- Test vector test: `tests/via_c/test_vectors.py`
- Demo script: `demo.py` (project root)
- Pytest command: `pytest` (default runs 373 tests, skips slow)

### Pitfall 5: Missing Variable Definitions in Presets Table
**What goes wrong:** Listing n1, n2, q1, etc. without explaining what they mean
**Why it happens:** Assuming readers know the notation
**How to avoid:** CONTEXT.md explicitly requires defining: n1 = large ring dimension, n2 = small ring dimension, etc.

## Code Examples

### Verified: pir/via_c Quick-Start Pattern
```python
# Source: pir/via_c/client.py, pir/via_c/server.py, pir/via_c/params.py
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client, Server,
    TOY_PARAMS, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH,
)

# Create database: N = I * J * d records of n2 coefficients each
params = TOY_PARAMS
d = params.n1 // params.n2  # 4
N = TOY_I * TOY_J * d       # 16 records
database = [[i % params.p] * params.n2 for i in range(N)]

# Setup
client = Client(params)
pp = client.setup(DeterministicSampler(b"setup"), TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH)
server = Server(database, pp)

# Query -> Answer -> Recover
query = client.query(0, DeterministicSampler(b"query"))
answer = server.answer(query)
record = client.recover(answer)
# record == [0] * 16 (first record)
```

### Verified: Size Functions Pattern
```python
# Source: pir/via_c/sizes.py
from pir.via_c import TOY_PARAMS, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH
from pir.via_c.sizes import query_size_bits, answer_size_bits

q = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
a = answer_size_bits(TOY_PARAMS)
print(f"Query: {q['total_bytes']} bytes, Answer: {a['total_bytes']} bytes")
```

### Verified: pir/__init__.py Re-exports
```python
# Source: pir/__init__.py
from pir import RingElement, PolynomialRing, PIRParams, DeterministicSampler
```

### Verified: via_c/__init__.py Re-exports (All 25 Symbols)
```python
# Source: pir/via_c/__init__.py
from pir.via_c import (
    Client, Server, PublicParams, CompressedQuery, CompressedAnswer,
    TOY_PARAMS, REALISTIC_PARAMS,
    TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH,
    REALISTIC_I, REALISTIC_J, REALISTIC_CK_BASE, REALISTIC_CK_DEPTH,
    create_params, setup_db,
    query_size_bits, query_size_bits_uncompressed,
    answer_size_bits, public_param_size_bits,
)
```

## State of the Art

Not applicable -- Markdown documentation. No version-sensitive libraries or APIs.

## Open Questions

None. The CONTEXT.md decisions are comprehensive and the codebase is fully stable. All source files have been reviewed for accurate API surfaces.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (via pyproject.toml) |
| Config file | `pyproject.toml` [tool.pytest.ini_options] |
| Quick run command | `pytest -x` |
| Full suite command | `pytest` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| DIAG-05 | pir/README.md exists with required sections | smoke | `test -f pir/README.md && echo PASS` | N/A (file existence check) |
| DIAG-05 | pir/via_c/README.md exists with required sections | smoke | `test -f pir/via_c/README.md && echo PASS` | N/A (file existence check) |
| DIAG-05 | Existing test suite still passes (no regressions) | regression | `pytest -x` | Yes (373 tests) |

### Sampling Rate
- **Per task commit:** `test -f pir/README.md && test -f pir/via_c/README.md && pytest -x --tb=no -q`
- **Per wave merge:** `pytest`
- **Phase gate:** Both files exist, content reviewed, full suite green

### Wave 0 Gaps
None -- this phase creates documentation only. No test infrastructure changes needed. Existing test suite provides regression coverage.

## Sources

### Primary (HIGH confidence)
- `pir/__init__.py` -- verified 4 re-exported symbols
- `pir/via_c/__init__.py` -- verified 25 re-exported symbols (Client, Server, presets, sizes)
- `pir/via_c/client.py` -- verified Client class API (setup, query, recover signatures)
- `pir/via_c/server.py` -- verified Server class API (__init__, answer signatures)
- `pir/via_c/params.py` -- verified TOY_PARAMS, REALISTIC_PARAMS exact values, PublicParams, CompressedQuery, CompressedAnswer, setup_db, create_params
- `pir/via_c/sizes.py` -- verified 4 size functions (query_size_bits, query_size_bits_uncompressed, answer_size_bits, public_param_size_bits)
- `pir/protocols.py` -- verified RingElement Protocol definition and PIR protocol interfaces
- `pir/primitives/README.md` -- verified 544-line style reference
- `tests/vectors/` -- verified e2e_roundtrip.json, pipeline_steps.json exist
- `.planning/v1.0-MILESTONE-AUDIT.md` -- verified DIAG-05 is sole remaining gap

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- no libraries involved, pure documentation
- Architecture: HIGH -- all source files read, API surfaces verified against actual code
- Pitfalls: HIGH -- based on concrete analysis of existing code and CONTEXT.md requirements

**Research date:** 2026-03-16
**Valid until:** indefinite (documentation phase for stable codebase)
