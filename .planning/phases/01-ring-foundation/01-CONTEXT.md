# Phase 1: Ring Foundation - Context

**Gathered:** 2026-03-08
**Status:** Ready for planning

<domain>
## Phase Boundary

Polynomial ring R_{n,q} with negacyclic arithmetic, a Protocol interface (RingElement) enabling drop-in replacement, a PIRParams dataclass, a SHAKE-256 deterministic sampler, and unit tests. This is the mathematical foundation that all subsequent phases build on.

</domain>

<decisions>
## Implementation Decisions

### Paper-to-code naming
- Pythonic names throughout: `PolynomialRing` not `RingPoly`, `embed`/`project` not `iota`/`pi`, `encode`/`decode` not `Ecd`/`Dec`
- Paper references in docstrings only (not inline SEC:/OPT: comments): each function docstring includes `Implements: Section X.Y, Definition Z`
- Plain text math notation in docstrings: `R_{n,q}`, `X^n`, `Z_q` (no Unicode subscripts, no LaTeX)

### Protocol conventions
- Adapt Protocol interfaces for VIA-C model (not copy plinko-spec's client-preprocessing model): PIRSetup, PIRQuery, PIRAnswer, PIRRecover
- Protocols grow phase-by-phase: Phase 1 adds RingElement only, Phase 3 adds RLWEScheme, Phase 8 adds PIR protocols
- Full operator overloading on ring elements: `+`, `-`, `*`, `==`, `!=`, unary `-`, scalar `* int` / `int *`

### RingElement Protocol surface
- Properties: `degree`, `modulus`, `coefficients` (list[int])
- Factory class methods: `from_coefficients`, `zero`, `monomial`
- `__repr__` required in Protocol for consistent debugging
- Protocol-level contract: arithmetic between elements with different (n, q) is undefined; implementations SHOULD raise ValueError

### Package layout
- Flat primitives: `pir/primitives/ring.py`, `pir/primitives/params.py`, `pir/primitives/sampling.py`
- Tests mirror source: `tests/primitives/test_ring.py`, `tests/primitives/test_params.py`
- Rename `pir/via-c/` to `pir/via_c/` for valid Python imports
- Explicit `__all__` in all `__init__.py` files with re-exports for convenience

### PIRParams design
- Flat frozen dataclass with all fields (~15): n1, n2, q1-q4, p, gadget_base, gadget_depth, distributions, security_param
- Validation in `__post_init__`: n must be power-of-2, moduli chain decreasing, n1 > n2
- Derived `@property` methods for computed values: `d` (n1/n2), `delta` (ceil(q/p)), database dimensions

### Modular arithmetic
- Plain Python `%` operator everywhere — no wrapper types, no galois dependency
- Python arbitrary-precision ints handle large moduli naturally
- Schoolbook polynomial multiplication with negacyclic reduction

### Constructor behavior
- Zero-pad short coefficient lists to length n
- Reject (ValueError) if more than n coefficients given
- Auto-reduce coefficients mod q on construction

### Random sampling
- SHAKE-256 deterministic sampler built in Phase 1 (`pir/primitives/sampling.py`)
- `DeterministicSampler` class with seed, providing `randbelow`, `random_ring`, `ternary` methods
- Cross-language reproducible from day one — no stdlib random dependency

### Test design
- Test at tiny + small parameters: n=4/q=17, n=8/q=97, n=16/q=257, n=64/q=65537
- Fixed examples + sampled property checks (100 random triples at tiny params) for algebraic properties
- Fixed seeds for all randomized tests (deterministic, reproducible)
- conftest.py with pytest fixtures: parametrized ring_params preset, pre-seeded DeterministicSampler

### Python tooling
- Python 3.11+ minimum
- pyproject.toml with zero runtime dependencies, dev deps: pytest, mypy, ruff
- mypy strict mode — all public functions fully typed, Protocol compliance verifiable
- Ruff for linting and formatting (line-length 88)

### Documentation
- Google-style docstrings with Args/Returns/Raises sections
- Package README.md per DIAG-05: purpose, public API listing, one usage example
- Plain text math notation in all documentation

### Claude's Discretion
- Coefficient representation (reduced [0, q) vs centered [-q/2, q/2)) — choose whichever minimizes total conversion overhead across all phases
- Exact SHAKE-256 counter-mode implementation details
- conftest.py helper function design beyond the core fixtures
- Internal implementation choices for negacyclic reduction

</decisions>

<specifics>
## Specific Ideas

- User wants code readable by Python developers who haven't read the paper — Pythonic naming over paper notation
- Protocol interfaces should feel natural for VIA-C's 4-phase model (Setup/Query/Answer/Recover), not forced into plinko-spec's preprocessing model
- Tests should be hand-verifiable at tiny parameters (n=4, q=17) — a developer should be able to check results with pen and paper
- SHAKE-256 sampler built early so every subsequent phase has deterministic cross-language reproducible sampling from the start

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `refs/rms24-plinko-spec/pir/protocols.py`: Reference for Protocol-based interface design (adapt, don't copy — VIA-C has a different model)
- `refs/rms24-plinko-spec/` directory structure: Reference for flat primitives + scheme organization pattern

### Established Patterns
- plinko-spec uses `typing.Protocol` for all interfaces with structural subtyping
- plinko-spec has `pir/primitives/` for shared building blocks, `pir/scheme_name/` for implementations
- Test structure in plinko-spec: `tests/test_*.py` with helpers in `tests/helpers.py`

### Integration Points
- `pir/protocols.py` will hold RingElement Protocol (Phase 1), extended in later phases
- `pir/primitives/ring.py` is the foundation imported by every subsequent phase
- `pir/primitives/sampling.py` used by all phases needing random elements

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 01-ring-foundation*
*Context gathered: 2026-03-08*
