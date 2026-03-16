# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v1.0 — VIA-C PIR Reference Specification

**Shipped:** 2026-03-16
**Phases:** 11 | **Plans:** 22 | **Total execution time:** 2.2 hours

### What Was Built
- Complete VIA-C PIR protocol: polynomial rings, RLWE encryption, homomorphic gates, query/response compression, 7-step Answer pipeline
- Protocol-based abstractions at every layer (RingElement, PIRClient, PIRServer) enabling drop-in replacement
- 373 tests with deterministic cross-implementation test vectors (SHAKE-256 seeded JSON)
- Demo script with timing and communication size reporting
- Module-level documentation (README.md per package)

### What Worked
- Bottom-up build order along the mathematical dependency chain — each phase was independently testable before becoming a dependency
- Fine-grained phases (one abstraction layer each) kept plans small and execution fast (avg 6 min/plan)
- Integer-only arithmetic throughout avoided float precision issues with large moduli (2^75+)
- SHAKE-256 deterministic sampler enabled reproducible test vectors from day one

### What Was Inefficient
- Phase 8.1 hotfix needed because REALISTIC_PARAMS Gaussian key distribution wasn't tested until integration — could have caught earlier with parameterized preset tests in Phase 3
- Phase 10 (documentation) was a separate phase rather than integrated into each phase — led to minor staleness in primitives/README.md

### Patterns Established
- Pure Python with zero runtime dependencies for reference specs
- Protocol-based interfaces (typing.Protocol) at every abstraction boundary
- Deterministic test vectors via SHAKE-256 counter-mode PRG with fixed seeds
- Integer-only rounding: `(c * q_dst + q_src // 2) // q_src` pattern for modulus switching
- MSB-first for DMux bits, LSB-first for CMux/CRot bits

### Key Lessons
1. Test all parameter presets in unit tests for each primitive, not just at integration — the REALISTIC_PARAMS sigma bug would have been caught in Phase 3
2. Documentation should be incremental per phase, not a final "docs phase" — prevents staleness
3. Per-component key-switching (simpler code) vs log-based (fewer keys) is a valid tradeoff for reference implementations — document the deviation clearly

### Cost Observations
- Model mix: 100% opus
- Plans: 22 total, avg 6 min each
- Notable: 177 commits in 8 days, 10,804 LOC — high velocity enabled by strict phase ordering eliminating integration surprises

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Exec Time | Phases | Key Change |
|-----------|-----------|--------|------------|
| v1.0 | 2.2 hours | 11 | Bottom-up mathematical dependency ordering |

### Cumulative Quality

| Milestone | Tests | LOC | Zero-Dep Additions |
|-----------|-------|-----|-------------------|
| v1.0 | 373 | 10,804 | 0 (pure Python from start) |

### Top Lessons (Verified Across Milestones)

1. Test all parameter presets at primitive level, not just integration
2. Incremental documentation prevents staleness
