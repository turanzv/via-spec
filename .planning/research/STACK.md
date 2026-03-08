# Technology Stack

**Project:** VIA-C PIR Reference Specification
**Researched:** 2026-03-08

## Recommended Stack

### Language Runtime
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Python | >=3.12, <3.15 | Runtime | 3.12 introduced significant performance improvements and is the minimum for modern typing features (PEP 695 type aliases). 3.13 is well-supported. 3.14 stable since Oct 2025. Avoid 3.15 (alpha). The existing rms24-plinko-spec is pure Python so we match convention. |

### Polynomial Ring Arithmetic
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| Pure Python (custom) | N/A | R_{n,q} = Z_q[X]/(X^n+1) arithmetic | **This is the critical decision.** See detailed analysis below. |

**Why NOT galois (mhostetter/galois v0.4.10):**
- galois operates over Galois fields GF(p^m) where p is prime. It does NOT support composite moduli.
- VIA-C uses composite moduli: Q1 = Q1_1 * Q1_2 (two primes multiplied), up to 75 bits. The CRT decomposition in the C++ reference handles this by working in two separate prime fields, but galois cannot represent the composite ring Z_{Q1}[X]/(X^n+1) directly.
- galois represents polynomials over finite fields, not polynomial quotient rings Z_q[X]/(X^n+1). It has no built-in negacyclic reduction.
- galois depends on NumPy and Numba (JIT compiler). Numba is a heavy dependency for a reference spec that prioritizes clarity.
- galois's own docs warn: "not intended for production security" due to non-constant-time operations. Fine for a reference spec, but the library's design goals don't align with our needs.
- **Confidence: HIGH** - Verified via official galois docs that it only supports prime-power fields.

**Why NOT numpy.polynomial:**
- numpy uses float64 internally for polynomial operations. VIA-C moduli are up to 75 bits. Float64 has 53 bits of mantissa precision. Coefficients would silently lose precision during multiplication.
- The Bitdefender and OpenMined toy HE implementations use numpy.polynomial for small parameters but acknowledge this limitation.
- Python's native arbitrary-precision integers avoid this entirely.
- **Confidence: HIGH** - numpy float64 precision is a hard mathematical limit.

**Why NOT sympy:**
- SymPy can represent polynomial rings and quotient rings. It has `Poly` and `GF` and `QQ`.
- However, SymPy polynomial arithmetic is extremely slow (symbolic CAS overhead) and would make even small-parameter tests painfully slow.
- SymPy's API is designed for symbolic mathematics, not the coefficient-vector operations needed for RLWE.
- **Confidence: MEDIUM** - SymPy could technically work but would be impractical.

**Why NOT SageMath:**
- SageMath has excellent support for cyclotomic polynomial rings and lattice cryptography.
- However, SageMath is not a pip-installable library. It's a full mathematical software system (~8GB install).
- Cannot be listed as a dependency in requirements.txt. Not viable for a lightweight reference spec.
- **Confidence: HIGH** - SageMath installation model is incompatible with pip-based projects.

**Why custom pure Python:**
- Python has arbitrary-precision integers natively. No overflow for any modulus size.
- Negacyclic polynomial multiplication in Z_q[X]/(X^n+1) is straightforward: schoolbook multiply, then reduce coefficients with index >= n by subtracting from index-n (negacyclic wrap), then mod q.
- This is exactly what the Respire Rust reference does in `int_mod_poly.rs` (schoolbook O(n^2) multiply).
- The existing rms24-plinko-spec uses zero external math libraries (only hashlib, struct, secrets).
- A `Poly` dataclass with `list[int]` coefficients behind a Protocol interface is ~100 lines of code.
- Clarity is the primary goal. Anyone reading the code can understand schoolbook multiplication.
- An optimized implementation can swap in NTT-backed ring arithmetic via the Protocol interface later.
- **Confidence: HIGH** - This matches the project's stated constraints and the pattern from both reference implementations.

### Testing
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| pytest | >=8.0 | Test runner | Matches rms24-plinko-spec. Mature, well-documented, fixture support. Current stable ~8.3.4 as of early 2026. |
| hypothesis | >=6.100 | Property-based testing | Polynomial ring properties (commutativity, associativity, distributivity, negacyclic semantics) are ideal for property-based testing. Custom strategies for ring elements. Current stable ~6.151. |

**Why hypothesis in addition to pytest:**
- Ring arithmetic has algebraic invariants that are perfect for property-based testing: `a * b == b * a`, `(a + b) * c == a*c + b*c`, `a * 1 == a`, degree-n reduction wraps correctly.
- Gadget decomposition has a reconstruction property: `sum(d_i * B^i) == original (mod q)`.
- Encrypt/decrypt roundtrip correctness should hold for ANY valid plaintext and secret key.
- Hypothesis generates edge cases (zero polynomial, max-coefficient polynomial, etc.) automatically.
- The existing rms24-plinko-spec uses only pytest with hand-written tests. Adding hypothesis for algebraic properties is a meaningful improvement for a lattice crypto spec where ring arithmetic bugs are subtle.
- **Confidence: HIGH** - hypothesis is the standard Python property-based testing library.

### Type System
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| typing.Protocol | stdlib | Structural subtyping interfaces | Matches rms24-plinko-spec pattern exactly. All abstractions (PolynomialRing, RLWEScheme, PIRClient, PIRServer) defined as Protocols enabling drop-in replacement. |
| dataclasses | stdlib | Concrete implementations | Lightweight, immutable-friendly (@dataclass(frozen=True) for ciphertexts), auto-generated __eq__ for testing. rms24-plinko-spec uses @dataclass throughout. |
| mypy | >=1.10 | Static type checking | Verifies Protocol conformance at development time. Pyright is faster but mypy has broader community adoption and better Protocol support for complex cases. |

**Pattern: Protocol + dataclass (same as rms24-plinko-spec)**
```python
# Protocol interface (in protocols.py)
class PolynomialRing(Protocol):
    @property
    def degree(self) -> int: ...
    @property
    def modulus(self) -> int: ...
    def add(self, other: Self) -> Self: ...
    def mul(self, other: Self) -> Self: ...

# Concrete implementation (in ring.py)
@dataclass(frozen=True)
class Rq:
    coeffs: tuple[int, ...]
    n: int
    q: int
```

### Deterministic Random Number Generation
| Technology | Version | Purpose | Why |
|------------|---------|---------|-----|
| hashlib.shake_256 | stdlib | Deterministic PRG for test vectors | SHAKE-256 in counter mode: seed + counter -> deterministic bytes. Same pattern used in rms24-plinko-spec's PRG class. Produces reproducible outputs any implementation can verify against. |
| secrets | stdlib | Key generation (non-test) | For actual secret key generation where non-determinism is required. |
| random.Random | stdlib | Seeded sampling (test only) | For discrete Gaussian and uniform sampling in test contexts. `random.Random(seed)` gives reproducible streams. NOT for production randomness. |

**Deterministic test vector approach:**
```python
class DeterministicRNG:
    """SHAKE-256 counter-mode PRG for reproducible test vectors."""
    def __init__(self, seed: bytes):
        self._seed = seed
        self._counter = 0

    def random_bytes(self, n: int) -> bytes:
        data = hashlib.shake_256(
            self._seed + self._counter.to_bytes(8, "little")
        ).digest(n)
        self._counter += 1
        return data

    def uniform_mod(self, q: int) -> int:
        """Sample uniform integer in [0, q)."""
        ...

    def discrete_gaussian(self, sigma: float, q: int) -> int:
        """Sample from discrete Gaussian mod q."""
        ...
```

This mirrors the VIA C++ reference which uses `std::mt19937_64` with fixed seeds, and the rms24-plinko-spec which uses SHAKE-256 PRG with counter mode. SHAKE-256 is preferable to mt19937 because it is a standardized XOF (NIST SP 800-185) and cross-language implementations produce identical output.

**Confidence: HIGH** - Direct pattern match with existing rms24-plinko-spec.

### Supporting Libraries
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| math (stdlib) | N/A | ceil, log2, gcd | Parameter computation, gadget base calculations |
| struct (stdlib) | N/A | Binary serialization | Domain separation labels for PRF/PRG |
| hashlib (stdlib) | N/A | SHAKE-256 XOF | PRG, seed derivation, domain separation |
| secrets (stdlib) | N/A | Cryptographic randomness | Key generation in non-test contexts |
| dataclasses (stdlib) | N/A | @dataclass decorator | All concrete types |
| typing (stdlib) | N/A | Protocol, Self, TypeVar | Interface definitions |
| abc (stdlib) | N/A | Not used | Protocol replaces ABC pattern |

## What NOT to Use

| Library | Why Not |
|---------|---------|
| galois | Only supports GF(p^m), not Z_q for composite q. Depends on numpy+numba. |
| numpy | Float64 precision insufficient for 75-bit moduli. Heavy dependency for reference spec. |
| numpy.polynomial | Same float64 problem. No negacyclic reduction. |
| sympy | Too slow for polynomial arithmetic. CAS overhead not appropriate. |
| SageMath | Not pip-installable. 8GB dependency. |
| pycryptodome | No polynomial ring support. Designed for symmetric/asymmetric crypto, not lattice primitives. |
| pyFHE (sarojaerabelli/py-fhe) | Unmaintained since 2020. Implements BFV/CKKS, not the primitives we need. Worth reading for educational patterns but not importing. |
| Pyfhel | C++ backend (SEAL). Black box, not a reference spec. |
| OpenFHE-python | C++ backend. Opaque library calls, defeats purpose of reference spec. |
| concrete-python | TFHE compiler. Different scheme, heavy dependency. |
| numba | JIT compilation is a performance optimization. Reference spec prioritizes clarity. |

## Existing Python Lattice/HE Libraries Worth Studying

These should NOT be imported as dependencies, but their source code contains useful patterns:

| Library | What to Learn | URL |
|---------|---------------|-----|
| py-fhe (Erabelli, MIT) | BFV polynomial ring structure, encoder/decoder pattern | https://github.com/sarojaerabelli/py-fhe |
| Bitdefender HE toy impl | Negacyclic multiplication with numpy, RLWE encrypt/decrypt | https://bit-ml.github.io/blog/post/homomorphic-encryption-toy-implementation-in-python/ |
| OpenMined HE tutorial | Clean polyadd/polymul helper pattern | https://blog.openmined.org/build-an-homomorphic-encryption-scheme-from-scratch-with-python/ |
| Jeremy Kun's negacyclic | Three approaches to negacyclic convolution in Python | https://www.jeremykun.com/2022/12/09/negacyclic-polynomial-multiplication/ |
| Lowengrub FHE blog | Polynomial dataclass with numpy, TFHE implementation | https://www.daniellowengrub.com/blog/2024/01/03/fully-homomorphic-encryption |
| Respire (Rust) | int_mod_poly.rs: schoolbook multiply in quotient ring, ring_elem trait | refs/respire/src/math/ |
| VIA (C++) | core.hpp: parameter structure, functions.hpp: gadget decomposition, ring ops | refs/VIA/src/ |

## Installation

```bash
# No external dependencies for the library itself (pure Python stdlib)
# Dev dependencies only:
pip install pytest>=8.0 hypothesis>=6.100 mypy>=1.10
```

### requirements.txt
```
pytest>=8.0
```

### requirements-dev.txt
```
pytest>=8.0
hypothesis>=6.100
mypy>=1.10
```

## Confidence Assessment

| Decision | Confidence | Rationale |
|----------|------------|-----------|
| Pure Python ring arithmetic | HIGH | Matches project constraints (clarity over perf), handles arbitrary moduli, proven pattern in rms24-plinko-spec and Respire |
| galois rejection | HIGH | Verified: only supports GF(p^m), not composite Z_q |
| numpy rejection | HIGH | Float64 53-bit mantissa vs 75-bit moduli is a hard limit |
| pytest + hypothesis | HIGH | pytest matches existing spec; hypothesis is standard for algebraic property testing |
| Protocol + dataclass pattern | HIGH | Directly matches rms24-plinko-spec |
| SHAKE-256 deterministic RNG | HIGH | Same pattern as rms24-plinko-spec, cross-language reproducible |
| Python >=3.12 | MEDIUM | 3.12 works well; 3.13 and 3.14 also fine. Exact minimum depends on whether we use newer typing features |

## Sources

- [galois PyPI](https://pypi.org/project/galois/) - v0.4.10, Jan 2026
- [galois docs](https://mhostetter.github.io/galois/latest/) - GF(p^m) only, non-constant-time warning
- [pytest PyPI](https://pypi.org/project/pytest/) - v8.3.4+
- [hypothesis PyPI](https://pypi.org/project/hypothesis/) - v6.151.x
- [PEP 544 - Protocols](https://peps.python.org/pep-0544/) - Structural subtyping
- [py-fhe GitHub](https://github.com/sarojaerabelli/py-fhe) - MIT thesis, unmaintained since 2020
- [Bitdefender HE tutorial](https://bit-ml.github.io/blog/post/homomorphic-encryption-toy-implementation-in-python/)
- [Jeremy Kun negacyclic](https://www.jeremykun.com/2022/12/09/negacyclic-polynomial-multiplication/)
- [Python versions](https://devguide.python.org/versions/) - 3.14 stable Oct 2025
- [NumPy v2.4](https://numpy.org/doc/stable/reference/routines.polynomials.html) - Float64 polynomial ops
- VIA C++ reference: `refs/VIA/src/core.hpp` (75-bit composite moduli, CRT decomposition)
- Respire Rust reference: `refs/respire/src/math/int_mod_poly.rs` (schoolbook multiplication)
- rms24-plinko-spec: `refs/rms24-plinko-spec/pir/plinko/utils.py` (SHAKE-256 PRG pattern)
