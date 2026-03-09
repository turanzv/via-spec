# Primitives

## Purpose

Foundational building blocks for the VIA-C PIR reference specification.
Contains polynomial ring arithmetic over R_{n,q} = Z_q[X]/(X^n + 1),
immutable protocol parameters, a deterministic SHAKE-256 sampler for
cross-language reproducible random generation, approximate gadget
decomposition for homomorphic multiplication, and ring embedding/projection
operations for mapping polynomials between rings of different dimensions.

## Modules

### ring.py - Polynomial Ring Arithmetic

**Purpose:** Reference implementation of R_{n,q} = Z_q[X]/(X^n + 1),
the negacyclic polynomial ring over Z_q with degree n.

**Key class:** `PolynomialRing`

**Public API:**
- `PolynomialRing.from_coefficients(coeffs, n, q)` -- Create from coefficient list
- `PolynomialRing.zero(n, q)` -- Additive identity (all-zero coefficients)
- `PolynomialRing.monomial(degree, n, q)` -- Create X^degree in R_{n,q}
- Arithmetic operators: `+`, `-`, `*`, `==`, `!=`, unary `-`, scalar `* int`
- Properties: `degree`, `modulus`, `coefficients`

**Usage example:**
```python
from pir.primitives.ring import PolynomialRing

# Create two elements of R_{4,17}
a = PolynomialRing.from_coefficients([1, 2, 3, 4], n=4, q=17)
b = PolynomialRing.from_coefficients([5, 0, 0, 0], n=4, q=17)

# Arithmetic in R_{4,17} = Z_17[X]/(X^4 + 1)
c = a * b  # Negacyclic multiplication
d = a + b  # Coefficient-wise addition mod 17
```

### params.py - PIR Parameters

**Purpose:** Immutable configuration for the VIA-C PIR scheme. Holds ring
dimensions, moduli chain, gadget decomposition parameters, key distributions,
and security parameter. Validates all invariants on construction.

**Key class:** `PIRParams`

**Public API:**
- Fields: `n1`, `n2`, `q1`, `q2`, `q3`, `q4`, `p`, `gadget_base_1`,
  `gadget_depth_1`, `gadget_base_2`, `gadget_depth_2`, `gadget_base_rsk`,
  `gadget_depth_rsk`, `key_dist_1`, `key_dist_2`, `key_bound_2`,
  `security_param`
- Derived properties: `d` (n1 // n2), `delta` (ceil(q1 / p)),
  `log_n1` (log2(n1)), `log_n2` (log2(n2))

**Validation rules:**
- `n1` and `n2` must be powers of 2 with `n1 > n2`
- Moduli chain must be strictly decreasing: `q1 > q2 > q3 > q4 > p`
- All moduli must be positive
- Gadget depths must be positive
- Key distributions must be one of: `"ternary"`, `"bounded_uniform"`, `"gaussian"`

**Usage example:**
```python
from pir.primitives.params import PIRParams

params = PIRParams(
    n1=64, n2=16,
    q1=65537, q2=8192, q3=4096, q4=256, p=16,
    gadget_base_1=4, gadget_depth_1=3,
    gadget_base_2=4, gadget_depth_2=2,
    gadget_base_rsk=4, gadget_depth_rsk=2,
    key_dist_1="ternary", key_dist_2="bounded_uniform", key_bound_2=1,
)

print(params.d)       # 4 (dimension ratio n1/n2)
print(params.delta)   # 4097 (encoding scale ceil(q1/p))
print(params.log_n1)  # 6 (log2(64))
```

### sampling.py - Deterministic Sampling

**Purpose:** SHAKE-256 counter-mode pseudorandom generator for cross-language
reproducible sampling. Any implementation that hashes `seed || little-endian
uint64 counter` using SHAKE-256 and reads 136 bytes per block will produce
identical output, enabling cross-implementation test vector validation.

**Key class:** `DeterministicSampler`

**Public API:**
- `DeterministicSampler(seed: bytes)` -- Initialize with a seed
- `randbelow(bound)` -- Uniformly random integer in [0, bound) via rejection sampling
- `uniform_poly(n, q)` -- Sample n coefficients uniformly from [0, q)
- `ternary_poly(n)` -- Sample n values from {-1, 0, 1}
- `bounded_uniform_poly(n, bound)` -- Sample n values from [-bound, bound]

**Usage example:**
```python
from pir.primitives.sampling import DeterministicSampler

sampler = DeterministicSampler(b"my-fixed-seed")

# Random polynomial coefficients in [0, 17)
poly = sampler.uniform_poly(n=4, q=17)

# Ternary polynomial for key generation
key = sampler.ternary_poly(n=64)

# Deterministic: same seed always produces the same output
s2 = DeterministicSampler(b"my-fixed-seed")
assert sampler.uniform_poly(4, 17) != s2.uniform_poly(4, 17)  # Already consumed
```

### gadget.py - Approximate Gadget Decomposition

**Purpose:** VIA approximate gadget decomposition (Section 2.2) for breaking ring
elements into low-norm components used in homomorphic multiplication. Uses VIA's
convention where the gadget vector is g = [q/B, q/B^2, ..., q/B^l], not the
standard GSW convention [1, B, B^2, ...].

**Public API:**
- `gadget_vector(q, base, depth)` -- Compute gadget vector [round(q/B), ..., round(q/B^l)]
- `gadget_decompose(elem, base, depth)` -- Decompose ring element into signed balanced digits in (-B/2, B/2]
- `reconstruct(digits, q, base)` -- Reconstruct from digits: sum(digits[i] * round(q/B^{i+1}))

**Usage example:**
```python
from pir.primitives.gadget import gadget_decompose, gadget_vector, reconstruct
from pir.primitives.ring import PolynomialRing

# Gadget vector for q=97, base=4, depth=2
gv = gadget_vector(97, 4, 2)  # [24, 6]

# Decompose a ring element
elem = PolynomialRing.from_coefficients([50, 23, 77, 11], n=4, q=97)
digits = gadget_decompose(elem, base=4, depth=2)

# Reconstruct (approximate): recovered ~ elem
recovered = reconstruct(digits, q=97, base=4)
```

### ring_ops.py - Ring Embedding and Projection

**Purpose:** Ring embedding (iota) and projection (pi) operations from VIA
Section 3, page 7. Maps polynomials between rings of different dimensions
R_{n2,q} and R_{n1,q} where d = n1/n2. Used for record packing in SetupDB
(Phase 8) and dimension reduction in ring switching (Phase 4).

**Public API:**
- `embed_at(elem, slot, d, target_n)` -- Embed element at slot j: iota_j maps f_i x^i -> f_i x^{d*i+j}
- `project_at(elem, slot, target_n)` -- Project to extract slot j: pi_j maps f_i x^i -> f_{d*i+j} x^i
- `embed(elems, target_n)` -- Pack d elements into one: sum of embed_at for each slot
- `project(elem, target_n)` -- Extract all d sub-polynomials: list of project_at for each slot

**Roundtrip property:** `project(embed([f0, ..., f_{d-1}], n1), n2) == [f0, ..., f_{d-1}]`

**Usage example:**
```python
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed, project

# Pack 4 elements of R_{4,17} into one element of R_{16,17}
f0 = PolynomialRing.from_coefficients([1, 2, 3, 4], n=4, q=17)
f1 = PolynomialRing.from_coefficients([5, 6, 7, 8], n=4, q=17)
f2 = PolynomialRing.from_coefficients([9, 10, 11, 12], n=4, q=17)
f3 = PolynomialRing.from_coefficients([13, 14, 15, 16], n=4, q=17)

packed = embed([f0, f1, f2, f3], target_n=16)

# Extract back: roundtrip recovers original elements
recovered = project(packed, target_n=4)
assert recovered == [f0, f1, f2, f3]
```

## Protocol Interface

`PolynomialRing` satisfies the `RingElement` Protocol defined in
`pir/protocols.py`. The Protocol uses `typing.Protocol` for structural
subtyping (duck typing) -- any alternative implementation (e.g.,
NTT-accelerated) can be swapped in by satisfying the same Protocol without
inheriting from any base class.

The `RingElement` Protocol specifies:
- Properties: `degree`, `modulus`, `coefficients`
- Factory class methods: `from_coefficients()`, `zero()`, `monomial()`
- Full operator overloading: `+`, `-`, `*`, `==`, `!=`, unary `-`, `int *`
- `__repr__` for consistent debugging output

See `pir/protocols.py` for the complete Protocol definition.
