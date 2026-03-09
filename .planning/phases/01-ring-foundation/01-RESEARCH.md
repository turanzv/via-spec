# Phase 1: Ring Foundation - Research

**Researched:** 2026-03-08
**Domain:** Polynomial ring arithmetic over Z_q[X]/(X^n + 1), Python Protocol interfaces, deterministic sampling
**Confidence:** HIGH

## Summary

Phase 1 builds the mathematical foundation for the entire VIA-C PIR specification: a polynomial ring R_{n,q} = Z_q[X]/(X^n + 1) with negacyclic arithmetic, a Protocol interface enabling drop-in replacement, a PIRParams configuration dataclass, and a SHAKE-256 deterministic sampler. All user decisions are locked and well-defined. The implementation uses pure Python with zero runtime dependencies, schoolbook multiplication, and full operator overloading.

The mathematical domain is well-understood. Negacyclic polynomial arithmetic (where X^n = -1 rather than X^n = 1) is the standard ring structure in lattice-based cryptography. The VIA paper (Section 2.2) defines R_{n,q} = Z_q[X]/(X^n + 1) where n is a power of 2 and q is a modulus. All ring operations (add, subtract, multiply) are performed coefficient-wise modulo q with negacyclic reduction for multiplication. Python's arbitrary-precision integers handle large moduli (up to 75-bit composites in VIA-C) without overflow concerns.

**Primary recommendation:** Use reduced [0, q) coefficient representation as canonical form. Implement schoolbook negacyclic multiplication as an O(n^2) double loop with sign-flip for indices >= n. Define Protocol with `@classmethod` factory methods using `Self` return type (Python 3.11+). Build SHAKE-256 sampler in counter mode with rejection sampling for uniform distribution.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Pythonic names throughout: `PolynomialRing` not `RingPoly`, `embed`/`project` not `iota`/`pi`, `encode`/`decode` not `Ecd`/`Dec`
- Paper references in docstrings only (not inline SEC:/OPT: comments): each function docstring includes `Implements: Section X.Y, Definition Z`
- Plain text math notation in docstrings: `R_{n,q}`, `X^n`, `Z_q` (no Unicode subscripts, no LaTeX)
- Adapt Protocol interfaces for VIA-C model (not copy plinko-spec's client-preprocessing model): PIRSetup, PIRQuery, PIRAnswer, PIRRecover
- Protocols grow phase-by-phase: Phase 1 adds RingElement only, Phase 3 adds RLWEScheme, Phase 8 adds PIR protocols
- Full operator overloading on ring elements: `+`, `-`, `*`, `==`, `!=`, unary `-`, scalar `* int` / `int *`
- RingElement Protocol surface: Properties `degree`, `modulus`, `coefficients` (list[int]); Factory classmethods `from_coefficients`, `zero`, `monomial`; `__repr__` required
- Protocol-level contract: arithmetic between elements with different (n, q) is undefined; implementations SHOULD raise ValueError
- Flat primitives: `pir/primitives/ring.py`, `pir/primitives/params.py`, `pir/primitives/sampling.py`
- Tests mirror source: `tests/primitives/test_ring.py`, `tests/primitives/test_params.py`
- Rename `pir/via-c/` to `pir/via_c/` for valid Python imports
- Explicit `__all__` in all `__init__.py` files with re-exports for convenience
- PIRParams: flat frozen dataclass with all fields (~15): n1, n2, q1-q4, p, gadget_base, gadget_depth, distributions, security_param
- Validation in `__post_init__`: n must be power-of-2, moduli chain decreasing, n1 > n2
- Derived `@property` methods for computed values: `d` (n1/n2), `delta` (ceil(q/p)), database dimensions
- Plain Python `%` operator everywhere -- no wrapper types, no galois dependency
- Schoolbook polynomial multiplication with negacyclic reduction
- Zero-pad short coefficient lists to length n; reject (ValueError) if more than n coefficients; auto-reduce coefficients mod q on construction
- SHAKE-256 deterministic sampler built in Phase 1 (`pir/primitives/sampling.py`)
- `DeterministicSampler` class with seed, providing `randbelow`, `random_ring`, `ternary` methods
- Cross-language reproducible from day one -- no stdlib random dependency
- Test at tiny + small parameters: n=4/q=17, n=8/q=97, n=16/q=257, n=64/q=65537
- Fixed examples + sampled property checks (100 random triples at tiny params) for algebraic properties
- Fixed seeds for all randomized tests (deterministic, reproducible)
- conftest.py with pytest fixtures: parametrized ring_params preset, pre-seeded DeterministicSampler
- Python 3.11+ minimum
- pyproject.toml with zero runtime dependencies, dev deps: pytest, mypy, ruff
- mypy strict mode -- all public functions fully typed, Protocol compliance verifiable
- Ruff for linting and formatting (line-length 88)
- Google-style docstrings with Args/Returns/Raises sections
- Package README.md per DIAG-05: purpose, public API listing, one usage example
- Plain text math notation in all documentation

### Claude's Discretion
- Coefficient representation (reduced [0, q) vs centered [-q/2, q/2)) -- choose whichever minimizes total conversion overhead across all phases
- Exact SHAKE-256 counter-mode implementation details
- conftest.py helper function design beyond the core fixtures
- Internal implementation choices for negacyclic reduction

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| RING-01 | Polynomial ring type R_{n,q} supports add, subtract, multiply with negacyclic reduction mod (X^n + 1) | Negacyclic multiplication algorithm verified; schoolbook O(n^2) with sign-flip for wraparound indices; all arithmetic mod q using Python `%` |
| RING-02 | Ring type supports configurable degree n (power of 2) and modulus q (arbitrary size) | Python arbitrary-precision ints handle all moduli up to VIA-C's 75-bit q1; power-of-2 validation via `n & (n-1) == 0` |
| RING-03 | Ring type supports scalar multiplication, negation, and equality comparison | `__mul__`/`__rmul__` for int scalars, `__neg__` for negation, `__eq__`/`__ne__` for comparison; all verified working |
| RING-04 | Ring type defined as Protocol interface enabling drop-in replacement | `typing.Protocol` with `@classmethod` factory methods using `Self` return type (Python 3.11+); `@runtime_checkable` for isinstance checks |
| RING-05 | Reference ring implementation uses schoolbook multiplication (clarity over performance) | Double-loop schoolbook with negacyclic reduction verified at n=4/q=17; X^n correctly evaluates to -1 |
| PARAM-01 | Parameterizable PIRParams dataclass | Frozen dataclass with `__post_init__` validation verified; `@property` for derived values verified; all VIA-C parameters from `core.hpp` documented |
| TEST-01 | Unit tests for polynomial ring arithmetic | Test parameters verified (all NTT-friendly primes); algebraic property tests (commutativity, associativity, distributivity) with 100 random triples at tiny params; hand-verifiable examples at n=4/q=17 |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.11+ | Runtime | Minimum for `Self` type in Protocol classmethods; already installed (3.13.2 on this system) |
| hashlib (stdlib) | builtin | SHAKE-256 XOF | Built into Python; `hashlib.shake_256` provides extendable output for deterministic sampling |
| dataclasses (stdlib) | builtin | PIRParams frozen dataclass | Standard Python dataclass with `frozen=True` and `__post_init__` validation |
| typing (stdlib) | builtin | Protocol, Self, runtime_checkable | Structural subtyping for drop-in replacement interfaces |
| struct (stdlib) | builtin | Counter-mode packing | `struct.pack('<Q', counter)` for deterministic SHAKE-256 counter-mode |
| math (stdlib) | builtin | ceil, log2 | `math.ceil(q/p)` for delta computation in PIRParams |

### Supporting (Dev Dependencies Only)
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | latest | Test runner | All unit tests in `tests/` |
| mypy | latest (strict) | Type checking | Verify Protocol compliance, catch type errors |
| ruff | latest | Linting + formatting | Line-length 88, consistent style |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Plain Python `%` | galois library | galois requires prime moduli and cannot handle VIA-C's composite q1; locked decision to avoid |
| hashlib SHAKE-256 | pycryptodome | Extra dependency for same functionality; SHAKE-256 is in stdlib since Python 3.6 |
| dataclasses | attrs | attrs adds a dependency; dataclasses are stdlib and sufficient |

**Installation:**
```bash
# No runtime dependencies. Dev dependencies only:
pip install pytest mypy ruff
```

## Architecture Patterns

### Recommended Project Structure
```
pir/
    __init__.py              # Package root, __all__ with re-exports
    protocols.py             # RingElement Protocol (Phase 1), grows per-phase
    primitives/
        __init__.py          # Re-exports from ring, params, sampling
        ring.py              # PolynomialRing class (reference implementation)
        params.py            # PIRParams frozen dataclass
        sampling.py          # DeterministicSampler (SHAKE-256 counter-mode)
    via_c/
        __init__.py          # Empty in Phase 1, grows later
tests/
    __init__.py
    conftest.py              # Shared fixtures: ring_params, seeded sampler
    primitives/
        __init__.py
        test_ring.py         # Ring arithmetic tests
        test_params.py       # PIRParams validation tests
        test_sampling.py     # Sampler determinism and distribution tests
pyproject.toml               # Zero runtime deps, dev deps, mypy strict, ruff config
```

### Pattern 1: Protocol-First Design
**What:** Define `RingElement` as a `typing.Protocol` in `pir/protocols.py`, then implement `PolynomialRing` in `pir/primitives/ring.py` that satisfies it structurally.
**When to use:** Every abstraction layer in VIA-C follows this pattern.
**Example:**
```python
# pir/protocols.py
from typing import Protocol, Self, runtime_checkable

@runtime_checkable
class RingElement(Protocol):
    """Protocol for elements of polynomial ring R_{n,q} = Z_q[X]/(X^n + 1).

    Implements: Section 2.2, RLWE definition.

    Ring elements support full arithmetic: add, subtract, multiply
    (negacyclic), scalar multiply, negate, and compare for equality.
    Arithmetic between elements with different (n, q) is undefined;
    implementations SHOULD raise ValueError.
    """

    @property
    def degree(self) -> int: ...

    @property
    def modulus(self) -> int: ...

    @property
    def coefficients(self) -> list[int]: ...

    @classmethod
    def from_coefficients(cls, coeffs: list[int], n: int, q: int) -> Self: ...

    @classmethod
    def zero(cls, n: int, q: int) -> Self: ...

    @classmethod
    def monomial(cls, degree: int, n: int, q: int) -> Self: ...

    def __add__(self, other: "RingElement") -> "RingElement": ...
    def __sub__(self, other: "RingElement") -> "RingElement": ...
    def __mul__(self, other: "RingElement | int") -> "RingElement": ...
    def __rmul__(self, other: int) -> "RingElement": ...
    def __neg__(self) -> "RingElement": ...
    def __eq__(self, other: object) -> bool: ...
    def __ne__(self, other: object) -> bool: ...
    def __repr__(self) -> str: ...
```

### Pattern 2: Schoolbook Negacyclic Multiplication
**What:** O(n^2) double loop where coefficient products at index >= n wrap around with sign flip.
**When to use:** All polynomial multiplication in the reference implementation.
**Example:**
```python
# Source: Verified against VIA paper Section 2.2 and C++ reference
def _negacyclic_mul(a: list[int], b: list[int], n: int, q: int) -> list[int]:
    """Schoolbook multiplication in R_{n,q} = Z_q[X]/(X^n + 1).

    For indices i+j >= n, X^(i+j) = X^(i+j-n) * X^n = -X^(i+j-n)
    because X^n = -1 mod (X^n + 1).
    """
    result = [0] * n
    for i in range(n):
        for j in range(n):
            idx = i + j
            if idx < n:
                result[idx] = (result[idx] + a[i] * b[j]) % q
            else:
                result[idx - n] = (result[idx - n] - a[i] * b[j]) % q
    return result
```

### Pattern 3: Frozen Dataclass with Validation
**What:** `@dataclass(frozen=True)` with `__post_init__` for invariant checking and `@property` for derived values.
**When to use:** PIRParams and any immutable configuration objects.
**Example:**
```python
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class PIRParams:
    """Parameters for VIA-C PIR scheme.

    Implements: Section 3.1, Database structure parameters.
    """
    n1: int
    n2: int
    q1: int
    # ... more fields

    def __post_init__(self) -> None:
        if self.n1 & (self.n1 - 1) != 0:
            raise ValueError(f"n1 must be power of 2, got {self.n1}")
        if self.n1 <= self.n2:
            raise ValueError(f"n1 must be > n2, got n1={self.n1}, n2={self.n2}")

    @property
    def d(self) -> int:
        """Dimension ratio d = n1/n2."""
        return self.n1 // self.n2

    @property
    def delta(self) -> int:
        """Encoding scale delta = ceil(q1/p)."""
        return math.ceil(self.q1 / self.p)
```

### Pattern 4: SHAKE-256 Counter-Mode Sampler
**What:** Deterministic PRG using SHAKE-256 with seed || counter, producing bytes on demand via rejection sampling.
**When to use:** All random sampling throughout all phases.
**Example:**
```python
import hashlib
import struct

class DeterministicSampler:
    """SHAKE-256 counter-mode deterministic sampler.

    Each call to the internal byte generator hashes seed || counter
    using SHAKE-256, increments the counter, and returns the digest.
    This ensures cross-language reproducibility: any implementation
    that follows the same seed || little-endian-uint64 counter
    pattern will produce identical outputs.
    """

    def __init__(self, seed: bytes) -> None:
        self._seed = seed
        self._counter = 0

    def _next_bytes(self, nbytes: int) -> bytes:
        """Generate nbytes of pseudorandom output."""
        result = b""
        while len(result) < nbytes:
            h = hashlib.shake_256(
                self._seed + struct.pack("<Q", self._counter)
            )
            result += h.digest(136)  # SHAKE-256 rate = 136 bytes
            self._counter += 1
        return result[:nbytes]

    def randbelow(self, bound: int) -> int:
        """Sample uniformly from [0, bound) using rejection sampling."""
        nbytes = (bound.bit_length() + 7) // 8
        mask = (1 << (bound.bit_length())) - 1
        while True:
            raw = self._next_bytes(nbytes)
            value = int.from_bytes(raw, "little") & mask
            if value < bound:
                return value
```

### Anti-Patterns to Avoid
- **Using `random` or `secrets` module for sampling:** All sampling MUST go through DeterministicSampler for cross-language reproducibility. The stdlib random module is forbidden.
- **Storing coefficients without mod-q reduction:** Every constructor must auto-reduce coefficients to [0, q). Unreduced coefficients can cause subtle equality failures and overflow in later phases.
- **Mixing (n, q) pairs silently:** Arithmetic on ring elements with different (n, q) must raise ValueError, not silently produce wrong results.
- **Using `galois` or other polynomial libraries:** Locked decision -- pure Python `%` arithmetic everywhere. galois cannot handle composite moduli that VIA-C requires.
- **Putting implementation in `protocols.py`:** Keep Protocol definitions separate from implementations. Protocols in `pir/protocols.py`, implementations in `pir/primitives/`.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Extendable-output hash | Custom PRNG | `hashlib.shake_256` | Stdlib, standardized, cross-language compatible |
| Dataclass validation | Manual `__init__` with checks | `@dataclass(frozen=True)` + `__post_init__` | Standard pattern, gets frozen immutability for free |
| Type checking | Manual isinstance checks | mypy strict mode + Protocol | Catches type errors at lint time, not runtime |
| Linting/formatting | Manual style enforcement | ruff | Fast, comprehensive, replaces black+isort+flake8 |

**Key insight:** This phase has zero runtime dependencies by design. Everything needed (SHAKE-256, dataclasses, Protocol, struct) is in the Python stdlib. The only "don't hand-roll" items are using stdlib correctly rather than reimplementing.

## Common Pitfalls

### Pitfall 1: Cyclic vs Negacyclic Confusion
**What goes wrong:** Implementing X^n = 1 (cyclic) instead of X^n = -1 (negacyclic). This produces completely wrong multiplication results.
**Why it happens:** Many polynomial multiplication tutorials use cyclic convolution. The negacyclic ring Z_q[X]/(X^n + 1) requires a sign flip.
**How to avoid:** The test `X^n evaluates to -1` (Success Criterion 2) catches this immediately. In multiplication, when `i + j >= n`, subtract the product instead of adding.
**Warning signs:** `X^n` evaluates to `1` instead of `-1`; multiplication tests fail at degree boundaries.

### Pitfall 2: Modular Reduction Sign Issues
**What goes wrong:** Python's `%` operator returns non-negative results for positive divisors (e.g., `-3 % 17 = 14`), but forgetting to reduce after subtraction can leave intermediate values negative if using a different language's semantics.
**Why it happens:** Cross-language portability concern. C/C++ `%` can return negative values.
**How to avoid:** Always apply `% q` after every arithmetic operation. Python's `%` naturally gives [0, q) for positive q, which is correct.
**Warning signs:** Coefficients outside [0, q) range after operations.

### Pitfall 3: Protocol classmethod Return Type
**What goes wrong:** Using `-> "RingElement"` as return type for classmethods in Protocol instead of `-> Self`. This makes mypy unable to verify that concrete implementations return their own type.
**Why it happens:** Pre-Python-3.11 pattern used string forward references.
**How to avoid:** Use `from typing import Self` and annotate classmethods as `-> Self`. Requires Python 3.11+ (already the minimum).
**Warning signs:** mypy errors about incompatible return types in concrete implementations.

### Pitfall 4: Frozen Dataclass with Mutable Defaults
**What goes wrong:** Using mutable default values (lists, dicts) in frozen dataclass fields.
**Why it happens:** Python dataclass gotcha -- mutable defaults are shared across instances.
**How to avoid:** Use `field(default_factory=...)` for any mutable defaults. For PIRParams, most fields are int/float (immutable), so this is unlikely but watch for any list-type fields.
**Warning signs:** `ValueError: mutable default is not allowed` at class definition time (Python catches this).

### Pitfall 5: SHAKE-256 Output Length Ambiguity
**What goes wrong:** Using `.digest()` (fixed output) instead of `.digest(length)` (XOF-style). SHAKE-256 is an XOF (extendable output function) unlike SHA-256.
**Why it happens:** Confusion between SHA-256 and SHAKE-256 API.
**How to avoid:** Always call `shake_256.digest(nbytes)` with explicit length. The rate of SHAKE-256 is 136 bytes; requesting 136 bytes per counter value is efficient.
**Warning signs:** `TypeError: digest() requires exactly 1 argument` or truncated output.

### Pitfall 6: Rejection Sampling Bias
**What goes wrong:** Using `int.from_bytes(raw, 'little') % bound` without rejection, which introduces bias when `2^(8*nbytes)` is not a multiple of `bound`.
**Why it happens:** Modulo bias is a subtle issue in random sampling.
**How to avoid:** Use rejection sampling: compute `mask = (1 << bound.bit_length()) - 1`, mask the raw value, and retry if `value >= bound`. This is unbiased and expected to take < 2 iterations on average.
**Warning signs:** Statistical tests showing non-uniform distribution (subtle -- may only show at scale).

## Code Examples

### Negacyclic Multiplication (Verified)
```python
# Verified: X^4 = -1 mod (X^4+1) in R_{4,17}
# X^3 * X = [16, 0, 0, 0] where 16 = -1 mod 17
# (1+X)*(1+X) = [1, 2, 1, 0] (correct)

def negacyclic_mul(a: list[int], b: list[int], n: int, q: int) -> list[int]:
    result = [0] * n
    for i in range(n):
        for j in range(n):
            idx = i + j
            if idx < n:
                result[idx] = (result[idx] + a[i] * b[j]) % q
            else:
                result[idx - n] = (result[idx - n] - a[i] * b[j]) % q
    return result
```

### Power-of-2 Validation (Verified)
```python
def _is_power_of_2(n: int) -> bool:
    """Check if n is a positive power of 2."""
    return n > 0 and (n & (n - 1)) == 0
```

### Coefficient Reduction on Construction (Verified)
```python
# Constructor pattern: pad, validate length, reduce mod q
def __init__(self, coefficients: list[int], n: int, q: int) -> None:
    if len(coefficients) > n:
        raise ValueError(
            f"Too many coefficients: got {len(coefficients)}, max {n}"
        )
    # Pad to length n and reduce mod q
    padded = coefficients + [0] * (n - len(coefficients))
    self._coefficients = [c % q for c in padded]
    self._n = n
    self._q = q
```

### Monomial Factory (Verified)
```python
@classmethod
def monomial(cls, degree: int, n: int, q: int) -> Self:
    """Create the monomial X^degree in R_{n,q}.

    Args:
        degree: Exponent of X (must be in [0, n)).
        n: Ring degree (power of 2).
        q: Ring modulus.

    Returns:
        Ring element X^degree.

    Raises:
        ValueError: If degree is not in [0, n).
    """
    if not (0 <= degree < n):
        raise ValueError(f"degree must be in [0, {n}), got {degree}")
    coeffs = [0] * n
    coeffs[degree] = 1
    return cls.from_coefficients(coeffs, n, q)
```

### PIRParams Fields (from VIA C++ core.hpp)
```python
# VIA-C concrete parameters from refs/VIA/src/core.hpp:
# DEGREE1 = 2048, DEGREE2 = 512
# MODULUS_Q1C = 137438822401 * 274810798081  (75-bit composite)
# MODULUS_Q2C = 17175674881 (34-bit)
# MODULUS_Q3C = 8380417 (23-bit)
# MODULUS_Q4C = 2^12 = 4096 (12-bit)
# MODULUS_PC = 2^8 = 256 (8-bit)
# GADGET1_LC = 2, GADGET2_LC = 2, GADGET_RSK_LC = 8
# MODULUS_KGEN1C = 3 (ternary distribution: {-1, 0, 1})
# MODULUS_KGEN2C = 759 (bounded uniform)
# All error distributions: stddev = 1.0 (discrete Gaussian)

@dataclass(frozen=True)
class PIRParams:
    # Ring dimensions
    n1: int                    # Large ring degree (e.g., 2048)
    n2: int                    # Small ring degree (e.g., 512)
    # Moduli chain (decreasing): q1 > q2 > q3 > q4 > p
    q1: int                    # Largest ciphertext modulus
    q2: int                    # After modulus switch
    q3: int                    # After ring switch
    q4: int                    # Final small modulus
    p: int                     # Plaintext modulus
    # Gadget parameters
    gadget_base_1: int         # Gadget base for large ring
    gadget_depth_1: int        # Gadget depth (l) for large ring
    gadget_base_2: int         # Gadget base for small ring
    gadget_depth_2: int        # Gadget depth for small ring
    gadget_base_rsk: int       # Gadget base for ring-switching key
    gadget_depth_rsk: int      # Gadget depth for ring-switching key
    # Key distributions
    key_dist_1: str            # Distribution for S1 (e.g., "ternary")
    key_dist_2: str            # Distribution for S2 (e.g., "bounded_uniform")
    key_bound_2: int           # Bound for S2 distribution
    # Security
    security_param: int = 128  # Security parameter in bits
```

## Discretion Decisions: Coefficient Representation

**Decision: Use reduced [0, q) as canonical representation.**

Rationale verified by investigation:
1. Python's `%` operator naturally produces [0, q) for positive q, so no conversion needed for basic arithmetic.
2. The VIA C++ reference uses [0, q) internally (unsigned uint64_t arrays), converting to centered only for gadget decomposition (Phase 2+) and key generation.
3. Centered [-q/2, q/2) is needed in two later operations: gadget decomposition (signed balanced representation) and modulus switching rounding. Both are localized operations where conversion can be done inline: `centered = x if x <= q//2 else x - q`.
4. Storing [0, q) avoids negative-number edge cases in multiplication and makes equality comparison trivial (`coeffs_a == coeffs_b`).
5. The conversion overhead for later phases is O(n) per operation -- negligible compared to the O(n^2) multiplication already being done.

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| `typing.Protocol` with string forward refs | `Self` type for classmethods | Python 3.11 (Oct 2022) | Cleaner Protocol classmethods, better mypy inference |
| `@dataclass` + manual `__eq__`/`__hash__` | `@dataclass(frozen=True)` with `__post_init__` | Python 3.7+ (established) | Immutability + validation in one decorator |
| galois library for polynomial rings | Pure Python `%` arithmetic | Project decision | galois cannot handle composite moduli; pure Python has no limitations |
| SHA-256 + counter for deterministic sampling | SHAKE-256 (XOF) + counter | Available since Python 3.6 | SHAKE-256 is purpose-built for arbitrary-length output; more efficient than hash-then-truncate |

**Deprecated/outdated:**
- `typing_extensions.Self`: No longer needed; `Self` is in `typing` since Python 3.11
- `galois` library for this project: Cannot handle composite moduli (VIA-C's q1 is a product of two primes)

## Open Questions

1. **SHAKE-256 digest size per counter tick**
   - What we know: SHAKE-256 rate is 136 bytes (1088 bits). Requesting up to 136 bytes per `shake_256(seed || counter).digest(136)` call is efficient (one squeeze).
   - What's unclear: Whether to always request 136 bytes and buffer, or request exact bytes needed per call. Both are deterministic given the same seed.
   - Recommendation: Use 136 bytes per counter tick with internal buffering. This matches the sponge construction's natural block size and is the most efficient pattern.

2. **PIRParams: key distribution representation**
   - What we know: VIA C++ uses integer bounds (MODULUS_KGEN1C = 3 for ternary, MODULUS_KGEN2C = 759 for bounded uniform). Error distribution uses float stddev = 1.0.
   - What's unclear: Whether to represent distributions as strings ("ternary", "bounded_uniform", "gaussian") or as structured types.
   - Recommendation: Use string identifiers for Phase 1 since PIRParams is a data holder. Phase 3 (encryption) will need the actual sampling logic and can interpret these strings.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest) |
| Config file | none -- Wave 0 creates pyproject.toml with `[tool.pytest.ini_options]` |
| Quick run command | `python -m pytest tests/primitives/ -x -q` |
| Full suite command | `python -m pytest tests/ -v` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| RING-01 | Add, subtract, multiply with negacyclic reduction | unit | `python -m pytest tests/primitives/test_ring.py::TestRingArithmetic -x` | Wave 0 |
| RING-02 | Configurable degree n and modulus q | unit | `python -m pytest tests/primitives/test_ring.py::TestRingConstruction -x` | Wave 0 |
| RING-03 | Scalar multiply, negation, equality | unit | `python -m pytest tests/primitives/test_ring.py::TestRingOperators -x` | Wave 0 |
| RING-04 | Protocol interface (structural subtyping) | unit + type | `python -m pytest tests/primitives/test_ring.py::TestProtocol -x && python -m mypy pir/primitives/ring.py --strict` | Wave 0 |
| RING-05 | Schoolbook multiplication correctness | unit | `python -m pytest tests/primitives/test_ring.py::TestNegacyclic -x` | Wave 0 |
| PARAM-01 | PIRParams dataclass with validation | unit | `python -m pytest tests/primitives/test_params.py -x` | Wave 0 |
| TEST-01 | Full ring arithmetic test suite | unit | `python -m pytest tests/primitives/test_ring.py -v` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/primitives/ -x -q`
- **Per wave merge:** `python -m pytest tests/ -v && python -m mypy pir/ --strict`
- **Phase gate:** Full suite green + mypy clean before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `pyproject.toml` -- project configuration with pytest, mypy strict, ruff settings
- [ ] `pir/__init__.py` -- package root with `__all__`
- [ ] `pir/protocols.py` -- RingElement Protocol definition
- [ ] `pir/primitives/__init__.py` -- primitives package with re-exports
- [ ] `pir/primitives/ring.py` -- PolynomialRing implementation
- [ ] `pir/primitives/params.py` -- PIRParams dataclass
- [ ] `pir/primitives/sampling.py` -- DeterministicSampler
- [ ] `pir/via_c/__init__.py` -- VIA-C package placeholder (rename from via-c)
- [ ] `tests/__init__.py` -- test package
- [ ] `tests/conftest.py` -- shared fixtures
- [ ] `tests/primitives/__init__.py` -- test primitives package
- [ ] `tests/primitives/test_ring.py` -- ring arithmetic tests
- [ ] `tests/primitives/test_params.py` -- params validation tests
- [ ] `tests/primitives/test_sampling.py` -- sampler tests

## Sources

### Primary (HIGH confidence)
- VIA paper `refs/2025-2074-3.pdf` - Section 2.2 (RLWE definition, R_{n,q}), Section 3.1 (database structure, parameters), Section 4.1 (LWE-to-RLWE conversion)
- VIA C++ reference `refs/VIA/src/core.hpp` - Concrete parameter values for VIA-C (moduli, degrees, gadget params, key distributions)
- VIA C++ reference `refs/VIA/src/functions.cpp` - Ring embedding/projection implementation, gadget decomposition algorithm
- plinko-spec reference `refs/rms24-plinko-spec/pir/protocols.py` - Protocol-based interface design pattern
- Python 3.13.2 stdlib verification - SHAKE-256 (`hashlib.shake_256`), Protocol (`typing.Protocol`), Self (`typing.Self`), frozen dataclass - all verified working

### Secondary (MEDIUM confidence)
- plinko-spec test patterns `refs/rms24-plinko-spec/tests/` - Test organization (class-based, pytest, helpers module)

### Tertiary (LOW confidence)
- None -- all findings verified against primary sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All stdlib, verified on target Python version (3.13.2)
- Architecture: HIGH - Follows established plinko-spec pattern, all patterns verified with working code
- Pitfalls: HIGH - Negacyclic correctness verified empirically, modular arithmetic behavior verified, Protocol patterns verified
- Code examples: HIGH - All examples tested and produce expected output

**Research date:** 2026-03-08
**Valid until:** Indefinite (stdlib-only, mathematical domain, no external dependencies to go stale)
