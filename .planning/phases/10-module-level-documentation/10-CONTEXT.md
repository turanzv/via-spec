# Phase 10: Module-Level Documentation - Context

**Gathered:** 2026-03-16
**Status:** Ready for planning

<domain>
## Phase Boundary

Create package README.md files for `pir/` and `pir/via_c/`, closing the DIAG-05 gap. `pir/primitives/README.md` already exists (540 lines, per-module API reference). This phase adds the two missing READMEs.

</domain>

<decisions>
## Implementation Decisions

### README depth/style
- `pir/README.md`: High-level overview (~50-80 lines) — purpose, package structure map, brief glossary, architecture note, quick-start example, paper mapping table, testing section, pointers to subpackage READMEs
- `pir/via_c/README.md`: Moderate detail (~80-120 lines) — purpose, Client/Server class summaries with key method signatures, parameter presets table with variable definitions (n1 = large ring dimension, n2 = small ring dimension, etc.), usage example, sizes API section
- Do NOT mirror the exhaustive per-module style of primitives/README.md — these packages have fewer moving parts

### Architecture mention
- Brief paragraph in pir/README.md about typing.Protocol structural subtyping for drop-in replacement
- Mention RingElement in protocols.py as the key example

### Key concepts glossary
- Brief table in pir/README.md defining: R_{n,q}, RLWE, RGSW, n1/n2, q1..q4/p, Delta
- 1-2 sentences per term, not exhaustive

### Audience & tone
- Primary audience: implementers building VIA-C in other languages, validating against this spec's test suite
- Technical, precise, code-focused tone
- Brief contextual opening (what VIA-C is, what this spec provides), then straight to technical content
- Standalone — no reference to rms24-plinko-spec sister project

### Testing section
- Include "Testing Against This Spec" section in pir/README.md
- Point to: pytest command, test vector JSON files from Phase 9, test_vectors.py for expected format
- Directly serves the implementer audience

### Quick-start example
- Minimal PIR roundtrip (Setup→Query→Answer→Recover) using TOY_PARAMS, ~15-20 lines
- pir/via_c/README.md gets its own usage example (not just a pointer to pir/README.md)
- End quick-start with pointer to demo.py for runnable version with timing and sizes

### Sizes API
- Brief section in via_c/README.md documenting the 4 size functions (query_size_bits, answer_size_bits, public_param_size_bits, query_size_bits_uncompressed) with a short code example

### Paper cross-references
- Section-level mapping table in pir/README.md only (not via_c/)
- Maps modules/features to paper sections: ring arithmetic → 2.1, gadget decomposition → 2.2, gates → Section 3 Alg 1-2, LWE-to-RLWE → 4.1, query comp → 4.2 Fig 6, resp comp → 4.3 Fig 7, full protocol → Fig 8
- Include one-liner crediting Respire (Burton et al. 2024) for response compression technique

### Claude's Discretion
- Exact section ordering within each README
- Exact wording of glossary definitions
- Whether quick-start example uses inline comments or separate explanation
- Formatting choices (heading levels, table vs list for presets)

</decisions>

<specifics>
## Specific Ideas

- Parameter presets table should define variable meanings (n1 = large ring dimension, n2 = small ring dimension) — not assume readers know the notation
- Paper mapping table style from the preview: Module | Paper Reference columns
- Key concepts glossary as a table: Term | Meaning columns
- Architecture paragraph should mention "structural subtyping" and "drop-in replacement" explicitly

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `pir/primitives/README.md`: Existing 540-line README as style reference (per-module breakdown, public API listings, usage examples)
- `pir/__init__.py`: Re-exports RingElement, PolynomialRing, PIRParams, DeterministicSampler
- `pir/via_c/__init__.py`: Re-exports Client, Server, PublicParams, CompressedQuery, CompressedAnswer, TOY_*/REALISTIC_* presets, create_params, setup_db, size functions
- `pir/protocols.py`: RingElement Protocol definition

### Established Patterns
- Module docstrings already exist on all `__init__.py` files and source modules
- SEC:/OPT: annotations present throughout codebase (DIAG-04 complete)
- primitives/README.md uses: Purpose → Modules → per-module (Purpose, Key class, Public API, Usage example) → Protocol Interface

### Integration Points
- Test vectors in `tests/vectors/` (e2e_vectors.json, pipeline_vectors.json) — referenced by testing section
- `demo.py` at project root — referenced by quick-start pointer
- `pir/protocols.py` — referenced by architecture section

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 10-module-level-documentation*
*Context gathered: 2026-03-16*
