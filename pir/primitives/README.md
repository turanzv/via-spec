# Primitives

## Purpose

Foundational building blocks for the VIA-C PIR reference specification.
Contains polynomial ring arithmetic over R_{n,q} = Z_q[X]/(X^n + 1),
immutable protocol parameters, a deterministic SHAKE-256 sampler for
cross-language reproducible random generation, approximate gadget
decomposition for homomorphic multiplication, ring embedding/projection
operations for mapping polynomials between rings of different dimensions,
immutable ciphertext types (RLWE, RLev, RGSW, ModSwitchedCiphertext,
RingSwitchKey, QueryCompressionKey, DecompressedQuery), RLWE encryption
operations including homomorphic multiplication via external product,
modulus switching for rescaling ciphertexts between moduli, ring switching
for converting ciphertexts between polynomial rings of different dimensions,
homomorphic gate primitives (CMux, DMux, CRot, RLWE-to-RGSW) for encrypted
selection and routing, query compression for reducing client queries to
O(log N) LWE ciphertexts, and response compression for shrinking server
answers via modulus switching and ring switching.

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
  `key_sigma_1`, `key_sigma_2`, `error_sigma`, `security_param`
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
- `discrete_gaussian_poly(n, sigma)` -- Sample n values from discrete Gaussian with standard deviation sigma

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

### ciphertext.py - Ciphertext Types

**Purpose:** Immutable ciphertext type hierarchy for RLWE-based FHE. All types
are frozen dataclasses (`@dataclass(frozen=True)`) to prevent accidental
mutation during homomorphic operations. Validation in `__post_init__` ensures
ring parameter consistency.

**Key classes:** `SecretKey`, `RLWECiphertext`, `RLevCiphertext`, `RGSWCiphertext`,
`ModSwitchedCiphertext`, `RingSwitchKey`, `MLWECiphertext`, `LWEToRLWEKey`

**Public API:**
- `SecretKey(poly)` -- Wraps a PolynomialRing for type safety
- `RLWECiphertext(mask, body)` -- RLWE ciphertext (A, B=A*S+E+Delta*M) with degree/modulus properties
- `RLevCiphertext(samples)` -- Tuple of RLWE ciphertexts at gadget-scaled messages, with depth property
- `RGSWCiphertext(neg_s_m, m)` -- Pair of RLev encrypting -S*M and M
- `ModSwitchedCiphertext(mask, body)` -- Ciphertext with mask and body at potentially different moduli (validates degree equality only)
- `RingSwitchKey(samples, source_degree, target_degree)` -- Tuple of RLev ciphertexts for ring dimension reduction (validates len(samples) == source_degree // target_degree)
- `MLWECiphertext(masks, body)` -- Rank-m MLWE ciphertext with m mask polynomials and one body; rank/degree/modulus properties
- `LWEToRLWEKey(step_keys, target_degree)` -- Key material for LWE-to-RLWE cascade with 2*(n-1) RLev step keys

**Validation:**
- `RLWECiphertext` validates that mask and body share the same degree and modulus
- `ModSwitchedCiphertext` validates degree equality only (moduli may differ)
- `RingSwitchKey` validates sample count matches dimension ratio d = source_degree // target_degree
- `MLWECiphertext` validates non-empty masks and consistent degree/modulus across all masks and body
- `LWEToRLWEKey` validates len(step_keys) == 2 * (target_degree - 1)
- All types are frozen (immutable) -- assignment raises `FrozenInstanceError`
- `RLevCiphertext.samples` uses tuple (not list) for deep immutability

**Usage example:**
```python
from pir.primitives.ciphertext import SecretKey, RLWECiphertext
from pir.primitives.ring import PolynomialRing

# Wrap a polynomial as a secret key
poly = PolynomialRing.from_coefficients([1, 0, 1, 0], n=4, q=17)
sk = SecretKey(poly=poly)

# Create an RLWE ciphertext
mask = PolynomialRing.from_coefficients([3, 7, 2, 5], n=4, q=17)
body = PolynomialRing.from_coefficients([8, 1, 14, 9], n=4, q=17)
ct = RLWECiphertext(mask=mask, body=body)
print(ct.degree)   # 4
print(ct.modulus)   # 17
```

### rlwe.py - RLWE Encryption Operations

**Purpose:** Standalone functions for RLWE encryption, decryption, and
homomorphic operations. Implements VIA Section 2.2 RLWE encryption scheme
including RLev/RGSW encryption, gadget product, external product, key
switching, and noise measurement. All operations use integer-only arithmetic
except `measure_noise` (returns float) and discrete Gaussian sampling.

**Public API:**
- `keygen(sampler, n, q, distribution, **kwargs)` -- Generate secret key from ternary/gaussian/bounded_uniform distribution
- `encode(message, q, p)` -- Scale plaintext by Delta=ceil(q/p) into R_{n,q}
- `decode(noisy_message, q, p)` -- Recover plaintext in R_{n,p} from noisy encoded message
- `encrypt(encoded_message, secret_key, sampler, n, q)` -- Encrypt to RLWE ciphertext (A, A*S+E+M)
- `decrypt(ciphertext, secret_key, q, p)` -- Decrypt RLWE ciphertext to plaintext
- `encrypt_rlev(message, secret_key, sampler, n, q, base, depth)` -- Encrypt as RLev (tuple of RLWE at gadget-scaled messages)
- `encrypt_rgsw(message, secret_key, sampler, n, q, base, depth)` -- Encrypt as RGSW (pair of RLev: -S*M and M)
- `gadget_product(plaintext, rlev, base, depth)` -- Plaintext x RLev -> RLWE via gadget decomposition
- `external_product(rgsw, rlwe, base, depth)` -- RGSW x RLWE -> RLWE (homomorphic multiplication)
- `key_switch(ciphertext, ksk, base, depth)` -- Convert ciphertext from key S to key S'
- `measure_noise(ciphertext, secret_key)` -- Log2 of max coefficient noise for debugging

**Usage example:**
```python
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler
from pir.primitives.rlwe import keygen, encode, decode, encrypt, decrypt
from pir.primitives.rlwe import encrypt_rgsw, external_product, measure_noise

# Basic encrypt-decrypt roundtrip
n, q, p = 64, 65537, 16
sk = keygen(DeterministicSampler(b"key"), n, q, "ternary")
msg = PolynomialRing.from_coefficients([1, 2, 3] + [0] * 61, n, p)
ct = encrypt(encode(msg, q, p), sk, DeterministicSampler(b"enc"), n, q)
assert decrypt(ct, sk, q, p) == msg

# External product (homomorphic multiplication)
base, depth = 4, 3
bit = PolynomialRing.from_coefficients([1] + [0] * 63, n, q)
rgsw = encrypt_rgsw(bit, sk, DeterministicSampler(b"rgsw"), n, q, base, depth)
result = external_product(rgsw, ct, base, depth)  # RGSW(1) * RLWE(M) = RLWE(M)
assert decrypt(result, sk, q, p) == msg

# Noise measurement for debugging
print(f"Noise: {measure_noise(ct, sk):.1f} bits")  # Small for fresh ciphertext
```

### modswitch.py - Modulus Switching

**Purpose:** Rescale RLWE ciphertexts between moduli with nearest-integer
rounding. Supports both symmetric switching (both components to same modulus,
returns RLWECiphertext) and asymmetric switching (mask and body to different
moduli, returns ModSwitchedCiphertext). All arithmetic is integer-only --
no floating point. Corrects the precision bugs in the VIA C++ reference
implementation with 75-bit moduli.

**Public API:**
- `mod_switch(ct, q_dst, q_dst_body=None)` -- Rescale ciphertext from q_src to q_dst (symmetric) or q_dst/q_dst_body (asymmetric)

**Usage example:**
```python
from pir.primitives.modswitch import mod_switch
from pir.primitives.rlwe import keygen, encode, encrypt, decrypt
from pir.primitives.ciphertext import SecretKey
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler

# Symmetric modulus switch
n, q_src, q_dst, p = 64, 65537, 4096, 16
sk = keygen(DeterministicSampler(b"key"), n, q_src, "ternary")
msg = PolynomialRing.from_coefficients([1, 2, 3] + [0] * 61, n, p)
ct = encrypt(encode(msg, q_src, p), sk, DeterministicSampler(b"enc"), n, q_src)

ct_switched = mod_switch(ct, q_dst)  # Returns RLWECiphertext at q_dst

# Asymmetric modulus switch (for response compression)
ct_asym = mod_switch(ct, q_dst, q_dst_body=2048)  # Returns ModSwitchedCiphertext
```

### ring_switch.py - Ring Switching

**Purpose:** Convert RLWE ciphertexts between polynomial rings of different
dimensions via homomorphic projection. Uses the negacyclic ring identity
pi_0(A*S) = sum_j pi_0(X^j*A) * pi_0(X^{-j}*S) to decompose the ciphertext
mask and recombine via gadget products with ring-switching key samples.
The decrypted result is pi_0(original_message) in the smaller ring.

**Public API:**
- `gen_rsk(sk_source, sk_target, sampler, n2, q, base, depth)` -- Generate ring-switching key (d RLev samples)
- `ring_switch(ct, rsk, base, depth)` -- Convert ciphertext from R_{n1,q} to R_{n2,q}

**Usage example:**
```python
from pir.primitives.ring_switch import gen_rsk, ring_switch
from pir.primitives.ring_ops import project_at
from pir.primitives.rlwe import keygen, encode, encrypt, decrypt
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler

n1, n2, q, p = 64, 16, 65537, 16
base, depth = 8, 6

# Generate keys in different rings
sk1 = keygen(DeterministicSampler(b"key1"), n1, q, "ternary")
sk2 = keygen(DeterministicSampler(b"key2"), n2, q, "ternary")

# Generate ring-switching key
rsk = gen_rsk(sk1, sk2, DeterministicSampler(b"rsk"), n2, q, base, depth)

# Encrypt in R_{n1}, ring switch to R_{n2}
msg = PolynomialRing.from_coefficients([i % p for i in range(n1)], n1, p)
ct = encrypt(encode(msg, q, p), sk1, DeterministicSampler(b"enc"), n1, q)
ct_switched = ring_switch(ct, rsk, base, depth)

# Decrypt in R_{n2}: result is pi_0(original message)
decrypted = decrypt(ct_switched, sk2, q, p)
assert decrypted == project_at(msg, 0, n2)
```

### gates.py - Homomorphic Gates

**Purpose:** Homomorphic multiplexer (CMux), demultiplexer (DMux), their
recursive binary tree variants (1-out-of-2^m CMux, 1-to-2^m DMux),
controlled rotation (CRot), deterministic rotation helper, and RLWE-to-RGSW
conversion. Implements VIA Section 3 pages 7-8 and Section 4.2 page 12.
All gates are thin wrappers around external_product and gadget_product.

**Public API:**
- `cmux(select_bit, ct0, ct1, base, depth)` -- Homomorphic 1-out-of-2 multiplexer: selects ct0 or ct1 based on encrypted bit
- `dmux(control_bit, ct, base, depth)` -- Homomorphic 1-to-2 demultiplexer: routes ct to one of two output positions
- `cmux_tree(select_bits, inputs, base, depth)` -- Recursive 1-out-of-2^m selection via binary CMux tree (Algorithm 1)
- `dmux_tree(control_bits, input_ct, base, depth)` -- Recursive 1-to-2^m distribution via binary DMux tree (Algorithm 2)
- `crot(rotation_bits, ct, base, depth)` -- Controlled rotation: rotates by sum(bit_i * 2^i) positions using CMux chain
- `rotate(ct, k)` -- Deterministic ciphertext rotation by k positions (multiply by X^k with negacyclic wrapping)
- `rlwe_to_rgsw(ct_levels, conversion_key, m_rlev, ck_base, ck_depth)` -- Convert per-level RLWE ciphertexts to RGSW using RLev(S^2) conversion key

**Usage example:**
```python
from pir.primitives.rlwe import keygen, encode, encrypt, decrypt, encrypt_rgsw
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler
from pir.primitives.gates import cmux

n, q, p = 64, 65537, 2
base, depth = 4, 3

sk = keygen(DeterministicSampler(b"key"), n, q, "ternary")

# Encrypt select bit (0 or 1) as RGSW
bit = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, q)
rgsw_bit = encrypt_rgsw(bit, sk, DeterministicSampler(b"rgsw"), n, q, base, depth)

# Encrypt two candidate messages as RLWE
msg0 = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, p)
msg1 = PolynomialRing.from_coefficients([0, 1] + [0] * (n - 2), n, p)
ct0 = encrypt(encode(msg0, q, p), sk, DeterministicSampler(b"ct0"), n, q)
ct1 = encrypt(encode(msg1, q, p), sk, DeterministicSampler(b"ct1"), n, q)

# CMux selects ct1 (since bit=1)
result = cmux(rgsw_bit, ct0, ct1, base, depth)
assert decrypt(result, sk, q, p) == msg1
```

### mlwe.py - MLWE Operations and LWE-to-RLWE Conversion

**Purpose:** MLWE ciphertext operations and LWE-to-RLWE conversion cascade.
Implements VIA Section 4.1: MLWE embedding, single-step Conv_2 MLWE-to-MLWE
conversion, the full iterative cascade from (n,1)-MLWE (LWE) to (1,n)-MLWE
(RLWE), and the conversion key generation. Also provides type conversion
helpers (RLWE/MLWE) and LWE encrypt/decrypt testing helpers.

**Public API:**
- `embed_mlwe(ct, d)` -- Embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding iota_0
- `conv_d(ct, step_keys, base, depth)` -- Single Conv_2 step: convert (2m,n)-MLWE to (m,2n)-MLWE via per-component key switching
- `lwe_to_rlwe(ct, key, base, depth)` -- Full cascade: convert (n,1)-MLWE to (1,n)-MLWE through log2(n) Conv_2 steps
- `gen_lwe_to_rlwe_key(sk_lwe, sk_rlwe, sampler, n, q, base, depth)` -- Generate 2*(n-1) RLev step keys for the cascade
- `rlwe_to_mlwe(ct)` -- Convert RLWECiphertext to rank-1 MLWECiphertext
- `mlwe_to_rlwe(ct)` -- Convert rank-1 MLWECiphertext to RLWECiphertext (asserts rank == 1)
- `encrypt_lwe(message, secret_key, sampler, q, p)` -- Encrypt a scalar as (n,1)-MLWE (testing helper)
- `decrypt_lwe(ct, secret_key, q, p)` -- Decrypt (n,1)-MLWE to scalar (testing helper)

**Usage example:**
```python
from pir.primitives.rlwe import keygen, decrypt
from pir.primitives.sampling import DeterministicSampler
from pir.primitives.mlwe import (
    encrypt_lwe, gen_lwe_to_rlwe_key, lwe_to_rlwe, mlwe_to_rlwe,
)

n, q, p = 8, 65537, 16
base, depth = 8, 6

# Generate secret key
sk = keygen(DeterministicSampler(b"key"), n, q, "ternary")

# Encrypt a scalar message as LWE
ct_lwe = encrypt_lwe(7, sk, DeterministicSampler(b"enc"), q, p)

# Generate conversion key and convert to RLWE
lwe_key = gen_lwe_to_rlwe_key(sk, sk, DeterministicSampler(b"keygen"), n, q, base, depth)
ct_mlwe = lwe_to_rlwe(ct_lwe, lwe_key, base, depth)
ct_rlwe = mlwe_to_rlwe(ct_mlwe)

# Decrypt: coefficient 0 recovers the original scalar
decrypted = decrypt(ct_rlwe, sk, q, p)
assert decrypted.coefficients[0] == 7
```

### query_comp.py - Query Compression

**Purpose:** VIA-C query compression (Section 4.2, Figure 6). Compresses a
database index into O(log N) LWE ciphertexts on the client side, and
decompresses them into RGSW ciphertexts on the server side via the
LWE-to-RLWE and RLWE-to-RGSW cascades from Phases 5-6.

**Public API:**
- `decompose_index(index, I, J, n1) -> tuple[int, int, int]` -- Decompose flat index into (alpha, beta, gamma) for DMux/CMux/CRot
- `query_comp_setup(secret_key, sampler, n, q, base, depth, ck_base, ck_depth) -> QueryCompressionKey` -- Generate keys for query decompression (LWE-to-RLWE + RLWE-to-RGSW)
- `query_comp(index, secret_key, sampler, I, J, n1, n2, q, base, depth) -> list[MLWECiphertext]` -- Compress index into gadget-scaled LWE ciphertexts
- `query_decomp(lwe_query, comp_key, I, J, n1, n2, q, base, depth, base_conv, depth_conv, ck_base, ck_depth) -> DecompressedQuery` -- Server-side decompression to RGSW ciphertexts

**Usage example:**
```python
from pir.primitives.query_comp import (
    decompose_index, query_comp_setup, query_comp, query_decomp,
)
from pir.primitives.rlwe import keygen
from pir.primitives.sampling import DeterministicSampler

n, q, p = 8, 65537, 16
base, depth = 8, 6
ck_base, ck_depth = 2, 16
I, J = 2, 2

sk = keygen(DeterministicSampler(b"key"), n, q, "ternary")

# Decompose index into row/col/rotation components
alpha, beta, gamma = decompose_index(0, I, J, n)

# Generate compression key material
comp_key = query_comp_setup(
    sk, DeterministicSampler(b"setup"), n, q, base, depth, ck_base, ck_depth
)

# Client: compress query index into LWE ciphertexts
lwe_query = query_comp(
    0, sk, DeterministicSampler(b"query"), I, J, n, n // 2, q, base, depth
)

# Server: decompress LWE query into RGSW ciphertexts
decompressed = query_decomp(
    lwe_query, comp_key, I, J, n, n // 2, q, base, depth,
    base, depth, ck_base, ck_depth
)
# decompressed.dmux_bits, decompressed.cmux_bits, decompressed.crot_bits
```

### resp_comp.py - Response Compression

**Purpose:** VIA-C response compression (Section 4.3, Figure 7). Thin wrappers
around mod_switch and ring_switch that exist for paper-to-code traceability.
Compresses the server's answer ciphertext from R_{n1,q2} to R_{n2,q3} via
symmetric modulus switching followed by ring switching.

**Public API:**
- `resp_comp_setup(sk_source, sk_target, sampler, n2, q, base, depth) -> RingSwitchKey` -- Generate ring-switching key (centers source key to target modulus if needed)
- `resp_comp(ct, rsk, q3, q4, base, depth) -> RLWECiphertext` -- Compress answer via symmetric ModSwitch to q3 then RingSwitch to R_{n2,q3}
- `resp_comp_recover(ct, secret_key, q, p) -> PolynomialRing` -- Decrypt compressed answer under target key S2

**Usage example:**
```python
from pir.primitives.resp_comp import resp_comp_setup, resp_comp, resp_comp_recover
from pir.primitives.ring_ops import project_at
from pir.primitives.rlwe import keygen, encode, encrypt
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler

n1, n2 = 64, 16
q2, q3, p = 65537, 8192, 16
base, depth = 8, 6

# Generate keys
sk1 = keygen(DeterministicSampler(b"key1"), n1, q2, "ternary")
sk2 = keygen(DeterministicSampler(b"key2"), n2, q3, "ternary")

# Generate ring-switching key (auto-centers sk1 from q2 to q3)
rsk = resp_comp_setup(sk1, sk2, DeterministicSampler(b"rsk"), n2, q3, base, depth)

# Encrypt message under sk1 at q2
msg = PolynomialRing.from_coefficients([i % p for i in range(n1)], n1, p)
ct = encrypt(encode(msg, q2, p), sk1, DeterministicSampler(b"enc"), n1, q2)

# Compress: mod_switch to q3 then ring_switch to R_{n2,q3}
compressed = resp_comp(ct, rsk, q3, q3, base, depth)

# Recover: decrypt under sk2
recovered = resp_comp_recover(compressed, sk2, q3, p)
assert recovered == project_at(msg, 0, n2)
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
