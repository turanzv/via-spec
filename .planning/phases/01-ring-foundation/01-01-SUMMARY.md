---
phase: 01-ring-foundation
plan: 01
subsystem: primitives
tags: [protocol, dataclass, shake256, sampling, typing]

# Dependency graph
requires:
  - phase: none
    provides: "First plan in the project"
provides:
  - "RingElement Protocol defining the arithmetic contract for polynomial ring elements"
  - "PIRParams frozen dataclass with full validation and derived properties"
  - "DeterministicSampler using SHAKE-256 counter mode for cross-language reproducible sampling"
  - "Project scaffolding: pyproject.toml, package structure, test fixtures"
affects: [01-ring-foundation, 02-gadget-decomposition, 03-rlwe-encryption]

# Tech tracking
tech-stack:
  added: [pytest, mypy, ruff]
  patterns: [protocol-first-design, frozen-dataclass-validation, shake256-counter-mode, rejection-sampling]

key-files:
  created:
    - pyproject.toml
    - pir/__init__.py
    - pir/protocols.py
    - pir/primitives/__init__.py
    - pir/primitives/params.py
    - pir/primitives/sampling.py
    - pir/via_c/__init__.py
    - tests/__init__.py
    - tests/conftest.py
    - tests/primitives/__init__.py
  modified: []

key-decisions:
  - "Reduced [0, q) coefficient representation as canonical form"
  - "SHAKE-256 with 136-byte blocks and internal buffering for efficient byte generation"
  - "Rejection sampling with bit masking for unbiased uniform distribution"

patterns-established:
  - "Protocol-first: define typing.Protocol in protocols.py, implement in primitives/"
  - "Frozen dataclass with __post_init__ validation for immutable config objects"
  - "Explicit __all__ re-exports in all __init__.py files"
  - "Google-style docstrings with Implements: section references"

requirements-completed: [RING-04, PARAM-01]

# Metrics
duration: 4min
completed: 2026-03-09
---

# Phase 1 Plan 01: Project Scaffolding Summary

**RingElement Protocol with full operator surface, PIRParams frozen dataclass with moduli chain validation, and SHAKE-256 deterministic sampler with rejection sampling**

## Performance

- **Duration:** 4 min
- **Started:** 2026-03-09T01:07:09Z
- **Completed:** 2026-03-09T01:10:52Z
- **Tasks:** 3
- **Files modified:** 10

## Accomplishments
- Project scaffolding with pyproject.toml (zero runtime deps, mypy strict, ruff, pytest)
- RingElement Protocol with properties, factory classmethods (Self return type), and full operator overloading
- PIRParams frozen dataclass validating power-of-2 degrees, strictly decreasing moduli chain, valid key distributions, with derived properties (d, delta, log_n1, log_n2)
- DeterministicSampler with SHAKE-256 counter mode, internal 136-byte buffering, rejection sampling, and uniform/ternary/bounded_uniform polynomial sampling
- Test fixtures in conftest.py with parametrized ring sizes and pre-seeded sampler

## Task Commits

Each task was committed atomically:

1. **Task 1: Project scaffolding and RingElement Protocol** - `730cf5d` (feat)
2. **Task 2: PIRParams frozen dataclass** - `44ed108` (feat)
3. **Task 3: DeterministicSampler and test fixtures** - `3d0ea37` (feat)

## Files Created/Modified
- `pyproject.toml` - Project config with zero runtime deps, dev deps (pytest, mypy, ruff)
- `pir/__init__.py` - Package root re-exporting RingElement, PIRParams, DeterministicSampler
- `pir/protocols.py` - RingElement Protocol with full operator overloading surface
- `pir/primitives/__init__.py` - Primitives package re-exporting PIRParams, DeterministicSampler
- `pir/primitives/params.py` - PIRParams frozen dataclass with 17 fields and validation
- `pir/primitives/sampling.py` - SHAKE-256 counter-mode deterministic sampler
- `pir/via_c/__init__.py` - VIA-C package placeholder (renamed from via-c to via_c)
- `tests/__init__.py` - Test package marker
- `tests/conftest.py` - Shared fixtures: ring_params, seeded_sampler, small_ring_params
- `tests/primitives/__init__.py` - Test primitives package marker

## Decisions Made
- Used reduced [0, q) coefficient representation as canonical form (minimizes conversion overhead; centered form only needed locally in gadget decomposition)
- SHAKE-256 digest size of 136 bytes per counter tick with internal buffering (matches sponge construction rate)
- Rejection sampling with bit masking for randbelow (unbiased, expected < 2 iterations)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Installed missing dev dependencies**
- **Found during:** Task 1 (verification step)
- **Issue:** pytest, mypy, ruff not installed on system
- **Fix:** Ran pip3 install --break-system-packages pytest mypy ruff
- **Files modified:** None (system packages)
- **Verification:** mypy and pytest commands succeed
- **Committed in:** N/A (no file changes)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Dev dependency installation was necessary to run verification. No scope creep.

## Issues Encountered
None beyond the dev dependency installation.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- RingElement Protocol defined and ready for PolynomialRing implementation in Plan 01-02
- PIRParams available for all subsequent plans needing scheme configuration
- DeterministicSampler ready for deterministic test vector generation
- Test fixtures available for Plan 01-02's TDD ring arithmetic tests
- All 6 source files pass mypy --strict

## Self-Check: PASSED

All 10 created files verified on disk. All 3 task commits (730cf5d, 44ed108, 3d0ea37) verified in git log.

---
*Phase: 01-ring-foundation*
*Completed: 2026-03-09*
