# Phase 3: RLWE Encryption and Ciphertext Operations - Research

**Researched:** 2026-03-09
**Domain:** RLWE encryption, ciphertext type hierarchy (RLWE/RLev/RGSW), gadget product, external product, key switching
**Confidence:** HIGH

## Summary

Phase 3 implements the core encryption layer of the VIA-C PIR scheme: RLWE secret-key encryption with encode/decode, three ciphertext types (RLWE, RLev, RGSW), and three homomorphic operations (gadget product, external product, key switching). This phase builds directly on Phase 1 (PolynomialRing arithmetic) and Phase 2 (gadget decomposition), and its outputs are consumed by every subsequent phase in the project.

The mathematical definitions are well-specified across the VIA paper (2025-2074-3, Section 2.2) and the Respire paper (2024-1165-3, Section 2.1 and Appendix A). The key RLWE encryption scheme follows standard lattice-based FHE conventions: Enc_S(M) = (A, A*S + E + M) where A is uniform random, S is the secret key, and E is a small error. Decoding uses Delta = ceil(q/p) scaling with rounding. The ciphertext hierarchy (RLev = tuple of RLWE at gadget-scaled messages, RGSW = pair of RLev encrypting -S*M and M) enables homomorphic multiplication via the external product.

The existing codebase provides all necessary building blocks: PolynomialRing for ring arithmetic, gadget_decompose/reconstruct for decomposition, DeterministicSampler for ternary and bounded_uniform sampling. The main new work is: (1) discrete Gaussian sampling, (2) ciphertext dataclasses, (3) encryption/decryption functions, (4) RLev/RGSW encryption, (5) gadget product and external product, (6) key switching, (7) noise measurement, and (8) comprehensive tests.

**Primary recommendation:** Implement in two plans -- Plan 1 for types + basic encrypt/decrypt + discrete Gaussian, Plan 2 for RLev/RGSW encryption + gadget product + external product + key switching + noise measurement.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- All ciphertext types are frozen dataclasses (@dataclass(frozen=True)) -- immutable, validated, with convenience properties
- RLWECiphertext: fields `mask` (A) and `body` (B = A*S + E + Delta*M), with `degree` and `modulus` properties
- RLevCiphertext: field `samples` (tuple of RLWECiphertexts), with `depth` property
- RGSWCiphertext: fields `neg_s_m` (RLev(-S*M)) and `m` (RLev(M))
- SecretKey: frozen dataclass wrapping a PolynomialRing (field `poly`), providing type safety over raw polynomials
- Field names use descriptive Pythonic names (mask/body), not paper notation (a/b)
- All operations are standalone functions, consistent with Phase 2's pattern
- Functions: keygen, encode, decode, encrypt, decrypt, encrypt_rlev, encrypt_rgsw, gadget_product, external_product, key_switch
- Raw parameter passing (n, q, p, base, depth) decoupled from PIRParams
- Key distribution specified as string: "ternary", "gaussian", "uniform_bounded"
- protocols.py unchanged in Phase 3 -- no RLWEScheme Protocol added yet
- Two new source files: `pir/primitives/ciphertext.py` (all ciphertext dataclasses + SecretKey) and `pir/primitives/rlwe.py` (all operations)
- One test file: `tests/primitives/test_rlwe.py`
- All new public names re-exported from `pir/primitives/__init__.py`
- measure_noise lives in rlwe.py alongside decrypt
- measure_noise returns log2 of max coefficient error as float
- Tests use measure_noise to assert noise stays below modulus budget

### Claude's Discretion
- Discrete Gaussian sampling implementation in sampling.py (simple integer-rounded approach)
- Error distribution for encryption (follow VIA paper convention)
- RLev/RGSW encryption construction details (encrypt each gadget-scaled message)
- Test parameter selection (small params where encryption works with enough noise budget)
- Exact validation logic in ciphertext __post_init__
- Internal implementation of encode/decode rounding

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| ENC-01 | RLWE encryption Protocol interface (KeyGen, Ecd, Enc, Dec) over configurable R_{n,q} | Standalone functions in rlwe.py serve as contract per CONTEXT.md; Protocol deferred to Phase 8 |
| ENC-02 | Reference RLWE implementation with secret key generation (configurable distribution: ternary, discrete Gaussian, uniform bounded) | keygen() function dispatching on distribution string; discrete Gaussian added to sampling.py |
| ENC-03 | Encoding with Delta = ceil(q/p) scaling and decoding with rounding | encode() scales by Delta = -(-q // p); decode() computes floor-round via centered representation |
| ENC-04 | Encrypt produces (A, AS + E + M) tuple; Decrypt computes floor((B - AS) / Delta) | encrypt() -> RLWECiphertext(mask=A, body=A*S+E+Delta*M); decrypt() recovers plaintext |
| ENC-05 | RLev ciphertext type (tuple of l RLWE ciphertexts at gadget-scaled messages) | RLevCiphertext frozen dataclass; encrypt_rlev() encrypts M*g[i] for each gadget level |
| ENC-06 | RGSW ciphertext type (pair of RLev: RLev(-SM) x RLev(M)) | RGSWCiphertext frozen dataclass; encrypt_rgsw() creates both RLev components |
| ENC-08 | Gadget product: plaintext x RLev -> RLWE via inner product with decomposition | gadget_product() decomposes plaintext, inner-products with RLev samples |
| ENC-09 | External product: RGSW x RLWE -> RLWE (homomorphic multiplication) | external_product() applies gadget_product to mask with neg_s_m RLev and body with m RLev, sums |
| ENC-10 | RLWE key switching via gadget product with key-switching key (RLev) | key_switch() uses gadget_product with ksk RLev to convert ciphertext between keys |
| TEST-02 | Unit tests for RLWE encryption (encrypt-decrypt roundtrip, gadget decomposition correctness, external product correctness) | tests/primitives/test_rlwe.py with comprehensive test classes |
| DIAG-01 | Noise observability helper: measure_noise(ciphertext, secret_key) -> float for debugging | measure_noise() in rlwe.py returns log2 of max centered coefficient error |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib `dataclasses` | 3.11+ | Frozen ciphertext types | Already used for PIRParams; provides immutability, validation, repr |
| Python stdlib `math` | 3.11+ | `math.log2` for noise measurement | Standard library, no dependencies |
| `pir.primitives.ring` | Phase 1 | PolynomialRing for all polynomial operations | Foundation type for mask, body, key polynomial fields |
| `pir.primitives.gadget` | Phase 2 | gadget_decompose, gadget_vector for products | Used by gadget_product and external_product |
| `pir.primitives.sampling` | Phase 1 | DeterministicSampler for key/error generation | Extended with discrete Gaussian in this phase |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `pytest` | dev dep | Test framework | All unit tests |
| `mypy` | dev dep | Type checking (strict mode) | Verify frozen dataclass + function signatures |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Frozen dataclasses | Named tuples | Dataclasses provide __post_init__ validation, cleaner API |
| Standalone functions | Methods on types | Standalone is locked decision, matches Phase 1-2 pattern |

**Installation:**
```bash
# No new dependencies -- pure Python, zero runtime dependencies
pip install -e ".[dev]"
```

## Architecture Patterns

### Recommended Project Structure
```
pir/primitives/
    ciphertext.py    # SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext
    rlwe.py          # keygen, encode, decode, encrypt, decrypt,
                     # encrypt_rlev, encrypt_rgsw, gadget_product,
                     # external_product, key_switch, measure_noise
    sampling.py      # (MODIFIED) add discrete_gaussian_poly method
    __init__.py      # (MODIFIED) re-export new public names
tests/primitives/
    test_rlwe.py     # Comprehensive tests for all Phase 3 functionality
```

### Pattern 1: Frozen Dataclass Ciphertext Types
**What:** Immutable ciphertext types using `@dataclass(frozen=True)` with `__post_init__` validation.
**When to use:** For all ciphertext types (RLWE, RLev, RGSW) and SecretKey.
**Why:** Prevents accidental mutation of ciphertexts during homomorphic operations; matches PIRParams pattern already in codebase. Tuple fields (not lists) ensure deep immutability.
**Example:**
```python
# Source: CONTEXT.md locked decisions + PIRParams pattern in params.py
from dataclasses import dataclass
from pir.primitives.ring import PolynomialRing

@dataclass(frozen=True)
class SecretKey:
    """Secret key wrapping a PolynomialRing for type safety."""
    poly: PolynomialRing

@dataclass(frozen=True)
class RLWECiphertext:
    """RLWE ciphertext (mask, body) where body = mask*S + E + Delta*M."""
    mask: PolynomialRing
    body: PolynomialRing

    def __post_init__(self) -> None:
        if self.mask.degree != self.body.degree:
            raise ValueError("mask and body must have same degree")
        if self.mask.modulus != self.body.modulus:
            raise ValueError("mask and body must have same modulus")

    @property
    def degree(self) -> int:
        return self.mask.degree

    @property
    def modulus(self) -> int:
        return self.mask.modulus
```

### Pattern 2: Encode/Decode with Integer-Only Delta Scaling
**What:** Encode scales plaintext by Delta = ceil(q/p), decode recovers via centered division with rounding.
**When to use:** Before encryption (encode) and after decryption (decode).
**Why:** This is the standard RLWE encoding from the VIA paper Section 2.2. The Delta scaling places the message in the high bits of the modulus space, so that small noise in the low bits can be rounded away during decoding.

**Mathematical specification (VIA paper):**
- Delta = ceil(q/p) = -(-q // p) (integer ceiling, already used in PIRParams.delta)
- Ecd(m): M = Delta * m, where m is in R_{n,p} (coefficients in [0, p))
- Dec_S(c): output floor_round((B - A*S) / Delta) mod p
- The rounding function floor_round(z, q, p): lift z to centered form in (-q/2, q/2], compute floor(p*z/q + 1/2), which in integer arithmetic is (p * z_centered + q // 2) // q, then reduce mod p

**Example:**
```python
# Source: VIA paper Section 2.2, Theorem 2.4
def encode(message: PolynomialRing, q: int, p: int) -> PolynomialRing:
    """Encode plaintext m in R_{n,p} to M = Delta*m in R_{n,q}."""
    delta = -(-q // p)  # ceil(q/p), integer only
    return message * delta  # scalar multiply reduces mod q automatically

def decode(noisy_message: PolynomialRing, q: int, p: int) -> PolynomialRing:
    """Decode noisy M back to plaintext m in R_{n,p}."""
    n = noisy_message.degree
    coeffs = noisy_message.coefficients
    result = []
    for c in coeffs:
        # Center: c_centered in (-q/2, q/2]
        c_centered = c if c <= q // 2 else c - q
        # Round: floor(p * c_centered / q + 1/2) = (p * c_centered + q // 2) // q
        # But careful with negative values for integer division
        val = (p * c_centered + q // 2) // q
        result.append(val % p)
    return PolynomialRing.from_coefficients(result, n, p)
```

### Pattern 3: Encrypt/Decrypt Standalone Functions
**What:** Module-level functions taking raw parameters, not methods on types.
**When to use:** All RLWE operations.
**Why:** Locked decision from CONTEXT.md. Consistent with gadget.py and ring_ops.py patterns.

**Mathematical specification:**
- Enc_S(M): sample A uniformly from R_{n,q}, sample E from error distribution, output (A, A*S + E + M)
- Dec_S(c = (A, B)): compute B - A*S, decode result

**Example:**
```python
# Source: VIA paper Section 2.2
def encrypt(
    encoded_message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int,
    q: int,
) -> RLWECiphertext:
    """Encrypt an encoded message M to RLWE ciphertext (A, A*S + E + M)."""
    a_coeffs = sampler.uniform_poly(n, q)
    mask = PolynomialRing.from_coefficients(a_coeffs, n, q)
    # E from error distribution (e.g., discrete Gaussian or ternary)
    e_coeffs = sampler.ternary_poly(n)  # or discrete_gaussian_poly
    error = PolynomialRing.from_coefficients(e_coeffs, n, q)
    body = mask * secret_key.poly + error + encoded_message
    return RLWECiphertext(mask=mask, body=body)

def decrypt(
    ciphertext: RLWECiphertext,
    secret_key: SecretKey,
    q: int,
    p: int,
) -> PolynomialRing:
    """Decrypt RLWE ciphertext to plaintext in R_{n,p}."""
    noisy = ciphertext.body - ciphertext.mask * secret_key.poly
    return decode(noisy, q, p)
```

### Pattern 4: RLev Encryption via Gadget-Scaled Messages
**What:** RLev encrypts a message M at each gadget level: RLWE(M * q/B^i) for i = 1..l.
**When to use:** Creating key-switching keys, building RGSW ciphertexts.
**Why:** This is the standard RLev construction from GSW-style FHE. Each sample in the RLev encrypts the message scaled by the corresponding gadget vector entry, so that when the gadget product decomposes a polynomial and inner-products with the RLev, the gadget entries cancel out, leaving an RLWE encryption of the product.

**Mathematical specification (VIA paper Section 2.2):**
- RLev_S(M) = (RLWE_S(M * g[0]), RLWE_S(M * g[1]), ..., RLWE_S(M * g[l-1]))
- where g[i] = round(q / B^(i+1)) is the gadget vector (MSB-first, matching Phase 2)

**Example:**
```python
# Source: VIA paper, VIA C++ encryptRlevQ1 (FHE_LWE.cpp lines 131-139)
def encrypt_rlev(
    message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int, q: int, base: int, depth: int,
) -> RLevCiphertext:
    """Encrypt message as RLev: tuple of RLWE at gadget-scaled messages."""
    gv = gadget_vector(q, base, depth)
    samples = []
    for i in range(depth):
        scaled = message * gv[i]
        ct = encrypt(scaled, secret_key, sampler, n, q)
        samples.append(ct)
    return RLevCiphertext(samples=tuple(samples))
```

### Pattern 5: RGSW Encryption
**What:** RGSW encrypts message M as a pair of RLev: (RLev(-S*M), RLev(M)).
**When to use:** Creating encrypted selection bits for CMux/DMux gates (Phase 5).
**Why:** The RGSW structure enables the external product: decomposing the RLWE mask and body separately, multiplying with the two RLev components, and summing gives an RLWE encryption of the product.

**Mathematical specification (VIA paper Section 2.2):**
- RGSW_S(M) = (RLev_S(-S*M), RLev_S(M))
- The neg_s_m component uses the *negated* key-message product

**Example:**
```python
# Source: VIA paper, VIA C++ encryptRgswQ1 (FHE_LWE.cpp lines 142-153)
def encrypt_rgsw(
    message: PolynomialRing,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    n: int, q: int, base: int, depth: int,
) -> RGSWCiphertext:
    """Encrypt message as RGSW: pair of RLev(-S*M) and RLev(M)."""
    neg_s_m = -(secret_key.poly * message)  # -S*M in R_{n,q}
    rlev_neg_s_m = encrypt_rlev(neg_s_m, secret_key, sampler, n, q, base, depth)
    rlev_m = encrypt_rlev(message, secret_key, sampler, n, q, base, depth)
    return RGSWCiphertext(neg_s_m=rlev_neg_s_m, m=rlev_m)
```

### Pattern 6: Gadget Product (Half External Product)
**What:** Inner product of gadget-decomposed plaintext with RLev samples.
**When to use:** Building block for external product and key switching.
**Why:** This is the core homomorphic multiplication primitive. Decomposing the plaintext into low-norm digits and multiplying each digit with the corresponding RLWE sample in the RLev produces an RLWE encryption of the product.

**Mathematical specification (VIA paper Section 2.2):**
- gadget_product(M1, RLev_S(M2)) = <Decomp(M1), RLev_S(M2)>
- = sum(d_i * RLWE_S(M2 * g[i])) where d_i are the decomposition digits
- Result: RLWE_S(M1 * M2) approximately (with gadget approximation error)

**Example:**
```python
# Source: VIA paper, VIA C++ halfExternalProdQ1 (FHE_LWE.cpp lines 156-182)
def gadget_product(
    plaintext: PolynomialRing,
    rlev: RLevCiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Compute plaintext x RLev -> RLWE via gadget decomposition."""
    digits = gadget_decompose(plaintext, base, depth)
    n = plaintext.degree
    q = plaintext.modulus
    # Inner product: sum(digits[i] * rlev.samples[i]) component-wise
    result_mask = PolynomialRing.zero(n, q)
    result_body = PolynomialRing.zero(n, q)
    for i in range(depth):
        result_mask = result_mask + digits[i] * rlev.samples[i].mask
        result_body = result_body + digits[i] * rlev.samples[i].body
    return RLWECiphertext(mask=result_mask, body=result_body)
```

### Pattern 7: External Product
**What:** RGSW x RLWE -> RLWE homomorphic multiplication.
**When to use:** CMux, DMux gates (Phase 5), RLWE-to-RGSW conversion (Phase 5).
**Why:** The external product is the fundamental homomorphic multiplication operation. It decomposes the RLWE ciphertext components (mask A and body B), applies gadget product with the corresponding RGSW RLev components, and sums.

**Mathematical specification (VIA paper Section 2.2):**
- external_product(RGSW_S(M1), RLWE_S(M2)) where RLWE = (A, B)
- = A * gadget_product(A, RLev(-S*M1)) + gadget_product(B, RLev(M1))
- = gadget_product(mask, rgsw.neg_s_m) + gadget_product(body, rgsw.m)
- Result: RLWE_S(M1 * M2)

**Example:**
```python
# Source: VIA paper, VIA C++ externalProdQ1 (FHE_LWE.cpp lines 185-199)
def external_product(
    rgsw: RGSWCiphertext,
    rlwe: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Compute RGSW x RLWE -> RLWE (homomorphic multiplication)."""
    # Gadget product of mask with neg_s_m RLev
    ct1 = gadget_product(rlwe.mask, rgsw.neg_s_m, base, depth)
    # Gadget product of body with m RLev
    ct2 = gadget_product(rlwe.body, rgsw.m, base, depth)
    # Sum the two RLWE ciphertexts
    return RLWECiphertext(
        mask=ct1.mask + ct2.mask,
        body=ct1.body + ct2.body,
    )
```

### Pattern 8: Key Switching
**What:** Convert RLWE ciphertext from key S to key S' using a key-switching key (RLev).
**When to use:** Ring switching (Phase 4), LWE-to-RLWE conversion (Phase 6).
**Why:** Key switching is essential for converting between different secret keys. The key-switching key is an RLev encryption of S under S', so applying gadget product to the mask removes S and introduces S'.

**Mathematical specification (VIA paper Section 2.2):**
- ksk = RLev_{S'}(S), the key-switching key
- key_switch(c = (A, B), ksk) = (0, B) - gadget_product(A, ksk)
- = (0, B) - (A_new, A_new*S' + noise + A*S)
- Result: (-A_new, B - A_new*S' - noise - A*S) which is RLWE_{S'}(M) with extra noise

**Example:**
```python
# Source: VIA paper Section 2.2
def key_switch(
    ciphertext: RLWECiphertext,
    ksk: RLevCiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Switch ciphertext from key S to key S' using ksk = RLev_{S'}(S)."""
    n = ciphertext.degree
    q = ciphertext.modulus
    product = gadget_product(ciphertext.mask, ksk, base, depth)
    zero = PolynomialRing.zero(n, q)
    new_mask = zero - product.mask
    new_body = ciphertext.body - product.body
    return RLWECiphertext(mask=new_mask, body=new_body)
```

### Anti-Patterns to Avoid
- **Mutable ciphertext fields:** Never use `list` for RLevCiphertext.samples -- use `tuple` for deep immutability with frozen dataclass
- **Float arithmetic in encode/decode:** All scaling and rounding must use integer arithmetic. Float precision fails with large moduli (already established in Phase 1/2)
- **Methods on ciphertext types:** Per locked decision, all operations are standalone functions. Types only have validation and convenience properties
- **Passing PIRParams to primitive functions:** Per locked decision, primitives take raw parameters (n, q, p, base, depth). Higher-level code extracts from PIRParams at call sites
- **Non-deterministic sampling in tests:** All tests must use DeterministicSampler with fixed seeds for reproducibility

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Polynomial arithmetic | Custom coefficient operations | PolynomialRing arithmetic operators | Negacyclic reduction, mod q are subtle; Phase 1 handles all edge cases |
| Gadget decomposition | Custom digit extraction | `gadget_decompose` from gadget.py | Signed balanced representation with MSB-first ordering already correct |
| Gadget vector computation | Custom scaling | `gadget_vector` from gadget.py | Integer rounding for non-power-of-2 moduli already handles edge cases |
| Random sampling | `random.randint` or custom PRG | DeterministicSampler methods | SHAKE-256 counter-mode ensures cross-language reproducibility |
| Ceiling division | `math.ceil(q/p)` with float | `-(-q // p)` integer ceiling | Float loses precision for large moduli (established Phase 1 decision) |

**Key insight:** The entire codebase avoids floating-point arithmetic. Phase 3 must continue this invariant for encode/decode rounding, noise measurement, and discrete Gaussian sampling (except for the final log2 return value of measure_noise).

## Common Pitfalls

### Pitfall 1: Insufficient Noise Budget in Test Parameters
**What goes wrong:** Tests use small q with high noise, causing decrypt to fail even on correctly implemented code.
**Why it happens:** With small test parameters (e.g., n=4, q=17, p=2), there is very little room for noise. If Delta = ceil(17/2) = 9, the decode tolerance is only 9/2 = 4 centered. With ternary error and ternary key, the noise A*S+E can easily exceed this.
**How to avoid:** Use test parameters with sufficient noise budget. Recommended: n=64, q=65537, p=16 gives Delta = 4097 and noise tolerance of ~2048 centered, which easily accommodates ternary keys and small errors. For smaller hand-verifiable tests, use n=16, q=257, p=4 (Delta=65, tolerance~32).
**Warning signs:** encrypt-then-decrypt roundtrip failures that are intermittent or depend on the random seed.

### Pitfall 2: Centered vs Reduced Representation in Decode
**What goes wrong:** Decode produces wrong results because coefficients are not centered before rounding.
**Why it happens:** PolynomialRing stores coefficients in [0, q). For decode, you need centered representation in (-q/2, q/2] to correctly round. A coefficient of q-1 represents -1, not q-1.
**How to avoid:** Always lift to centered form before dividing: `c_centered = c if c <= q // 2 else c - q`. Then compute `(p * c_centered + q // 2) // q` for positive, handle negative carefully.
**Warning signs:** Decode works for small messages but fails for messages with coefficients near p-1.

### Pitfall 3: RGSW neg_s_m Component Sign
**What goes wrong:** External product produces wrong result because the neg_s_m RLev encrypts S*M instead of -S*M.
**Why it happens:** Easy to forget the negation. The VIA paper defines RGSW as (RLev(-SM), RLev(M)).
**How to avoid:** Explicitly compute `neg_s_m = -(secret_key.poly * message)` using PolynomialRing negation, which correctly computes (-c) % q for each coefficient.
**Warning signs:** External product decrypts to wrong result. Gadget product works fine individually.

### Pitfall 4: Gadget Product Depth Mismatch
**What goes wrong:** gadget_product crashes or produces wrong result because decomposition depth doesn't match RLev depth.
**Why it happens:** gadget_decompose returns `depth` elements, but the RLev might have been created with a different depth.
**How to avoid:** Assert or validate that `len(gadget_decompose(plaintext, base, depth)) == len(rlev.samples)`. Consider using `rlev.depth` property to determine the depth automatically.
**Warning signs:** Index out of bounds in the inner product loop, or silent incorrect results.

### Pitfall 5: Discrete Gaussian Rounding Direction
**What goes wrong:** Discrete Gaussian samples are biased because rounding is incorrect.
**Why it happens:** Python's `round()` uses banker's rounding (round half to even), which is fine for symmetric distributions but the implementation might use `int()` truncation instead.
**How to avoid:** Use `round()` which provides unbiased rounding for the Gaussian. The VIA C++ uses `std::round` which rounds half away from zero. For the reference spec, `round()` is sufficient -- the slight difference in tie-breaking doesn't affect correctness.
**Warning signs:** Noise measurement shows slight bias in one direction.

### Pitfall 6: Key Switching Formula Off-By-Sign
**What goes wrong:** Key-switched ciphertext doesn't decrypt under the new key.
**Why it happens:** The key switching formula has a subtraction: c' = (0, B) - gadget_product(A, ksk). The mask of the result is -product.mask, the body is B - product.body. Getting the sign wrong on either component breaks decryption.
**How to avoid:** Follow the exact formula: `new_mask = -product.mask` (i.e., `zero - product.mask`), `new_body = ciphertext.body - product.body`. Verify with a simple test: key_switch then decrypt under the new key should recover the same plaintext.
**Warning signs:** Decryption under new key produces garbage; decryption under old key also produces garbage (because mask changed).

## Code Examples

### Discrete Gaussian Sampling (to add to sampling.py)
```python
# Source: VIA C++ DiscreteGuassian (functions.cpp lines 5-12)
# Simplified for reference spec: sample continuous Gaussian, round to integer
def discrete_gaussian_poly(self, n: int, sigma: float) -> list[int]:
    """Sample n values from discrete Gaussian with std dev sigma.

    Uses the simple approach: for each sample, draw from continuous
    N(0, sigma^2) and round to the nearest integer.

    Args:
        n: Number of values to sample.
        sigma: Standard deviation parameter.

    Returns:
        List of n integers sampled from discrete Gaussian.
    """
    result = []
    for _ in range(n):
        # Box-Muller or similar using deterministic bytes
        # Generate two uniform samples, apply Box-Muller transform
        u1 = (self.randbelow(2**32) + 1) / (2**32 + 1)  # (0, 1)
        u2 = self.randbelow(2**32) / 2**32               # [0, 1)
        import math
        z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
        result.append(round(z * sigma))
    return result
```

**Note:** This is the ONE place where floating point is acceptable -- the discrete Gaussian sampling uses float for the transcendental functions (log, sqrt, cos) that are inherent to the sampling algorithm. The sampled values are immediately rounded to integers. The VIA C++ reference does the same (`std::round(normal_dist(gen) * stddev + mean)`).

### Noise Measurement
```python
# Source: DIAG-01 requirement, CONTEXT.md locked decision
import math

def measure_noise(
    ciphertext: RLWECiphertext,
    secret_key: SecretKey,
) -> float:
    """Measure log2 of max coefficient noise in an RLWE ciphertext.

    Computes B - A*S (the noisy encoded message), then measures the
    error as the distance from the nearest Delta*m value.

    For raw noise measurement (without decode), this computes
    the centered form of each coefficient of B - A*S and returns
    log2 of the max absolute value.

    Returns:
        log2 of max coefficient of |B - A*S| in centered representation.
    """
    noisy = ciphertext.body - ciphertext.mask * secret_key.poly
    q = ciphertext.modulus
    max_noise = 0
    for c in noisy.coefficients:
        centered = c if c <= q // 2 else c - q
        max_noise = max(max_noise, abs(centered))
    if max_noise == 0:
        return float('-inf')
    return math.log2(max_noise)
```

**Important consideration:** The above measures the raw noise floor (B - A*S before decode). For measuring noise relative to the encoded message, you'd need to know Delta and the original message. The simpler version above is standard for FHE debugging -- it tells you how much noise budget remains. If log2(noise) < log2(q/2p), decryption will succeed.

### Test Parameter Selection
```python
# Recommended test parameters with sufficient noise budget
# Small but sufficient for encrypt-decrypt roundtrip
TEST_PARAMS_SMALL = {
    "n": 16, "q": 257, "p": 4,
    "base": 4, "depth": 2,
    # Delta = ceil(257/4) = 65
    # Noise tolerance: ~32 (centered)
    # Ternary key/error: max noise ~ n*1 + 1 = 17 << 32 OK
}

TEST_PARAMS_MEDIUM = {
    "n": 64, "q": 65537, "p": 16,
    "base": 4, "depth": 3,
    # Delta = ceil(65537/16) = 4097
    # Noise tolerance: ~2048
    # Ternary key/error: max noise ~ n + 1 = 65 << 2048 OK
}

# For gadget product and external product tests, need more headroom
# because each operation adds noise
TEST_PARAMS_PRODUCT = {
    "n": 64, "q": 65537, "p": 2,
    "base": 4, "depth": 3,
    # Delta = ceil(65537/2) = 32769
    # Noise tolerance: ~16384
    # After gadget product: noise grows by ~ n * B/2 * depth
    # ~ 64 * 2 * 3 = 384 << 16384 OK
}
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Exact gadget decomposition | Approximate gadget decomposition | VIA/Respire conventions | Simpler, sufficient for PIR correctness with noise budget analysis |
| Power-of-2 moduli only | Arbitrary composite moduli | Pure Python spec decision | Integer-only rounding handles non-power-of-2 correctly |
| Float-based encode/decode | Integer-only encode/decode | Phase 1 decision | Avoids precision loss with large moduli |

**Deprecated/outdated:**
- Using `galois` library: Cannot handle composite moduli needed by VIA-C
- Float-based ceiling division: Loses precision for q > 2^53

## Open Questions

1. **Discrete Gaussian determinism across languages**
   - What we know: The VIA C++ uses `std::round(normal_dist(gen) * stddev)` with a Mersenne Twister. Our spec uses SHAKE-256 with Box-Muller transform.
   - What's unclear: Whether the exact sampling distribution needs to be cross-language reproducible for Phase 9 test vectors, or just the deterministic sampler interface.
   - Recommendation: Implement a simple Box-Muller using deterministic bytes from SHAKE-256. Cross-language exact matching can be addressed in Phase 9 if needed. For Phase 3 tests, deterministic reproducibility within Python is sufficient.

2. **RGSW gadget parameter asymmetry**
   - What we know: The VIA C++ `encryptRgswQ1` uses different gadget depths for the two RLev components (gadget_l_1 for keyRlev, gadget_l_2 for msgRlev). The external product also takes two different depth/base pairs.
   - What's unclear: Whether Phase 3 should support asymmetric gadget parameters or use the same parameters for both RLev components.
   - Recommendation: For Phase 3, implement with a single (base, depth) pair for both RLev components in RGSW. The VIA C++ supports asymmetric parameters as an optimization; this can be added as an enhancement if Phase 8 integration requires it. The CONTEXT.md encrypt_rgsw signature only takes single base/depth.

3. **Error distribution choice for encryption**
   - What we know: VIA C++ uses discrete Gaussian for errors (STDDEV1 parameter). The CONTEXT.md lists "ternary", "gaussian", "uniform_bounded" as key distributions but leaves error distribution to Claude's discretion.
   - What's unclear: Whether the error distribution should be configurable or always ternary for simplicity.
   - Recommendation: Use ternary errors for the reference spec's encrypt function (simplest, sufficient for correctness). The discrete Gaussian method added to sampling.py is primarily for key generation (`key_distribution="gaussian"`). This matches the principle of clarity over performance.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (from pyproject.toml) |
| Config file | pyproject.toml [tool.pytest.ini_options] |
| Quick run command | `python3 -m pytest tests/primitives/test_rlwe.py -x -q` |
| Full suite command | `python3 -m pytest tests/ -x -q` |

### Phase Requirements to Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ENC-01 | RLWE interface functions exist and type-check | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeygen -x` | No -- Wave 0 |
| ENC-02 | Keygen with all 3 distributions | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeygen -x` | No -- Wave 0 |
| ENC-03 | Encode/decode roundtrip with Delta scaling | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestEncodeDecode -x` | No -- Wave 0 |
| ENC-04 | Encrypt/decrypt roundtrip | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestEncryptDecrypt -x` | No -- Wave 0 |
| ENC-05 | RLevCiphertext type construction + validation | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestRLevType -x` | No -- Wave 0 |
| ENC-06 | RGSWCiphertext type construction + validation | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestRGSWType -x` | No -- Wave 0 |
| ENC-08 | Gadget product correctness | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestGadgetProduct -x` | No -- Wave 0 |
| ENC-09 | External product correctness | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestExternalProduct -x` | No -- Wave 0 |
| ENC-10 | Key switching correctness | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestKeySwitch -x` | No -- Wave 0 |
| TEST-02 | Comprehensive encryption tests | unit | `python3 -m pytest tests/primitives/test_rlwe.py -x` | No -- Wave 0 |
| DIAG-01 | measure_noise returns log2 max error | unit | `python3 -m pytest tests/primitives/test_rlwe.py::TestMeasureNoise -x` | No -- Wave 0 |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/primitives/test_rlwe.py -x -q`
- **Per wave merge:** `python3 -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_rlwe.py` -- covers ENC-01 through ENC-10, TEST-02, DIAG-01
- [ ] `pir/primitives/ciphertext.py` -- SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext
- [ ] `pir/primitives/rlwe.py` -- all encryption operations
- [ ] `pir/primitives/sampling.py` -- add discrete_gaussian_poly method

## Sources

### Primary (HIGH confidence)
- VIA paper (2025-2074-3.pdf) Section 2.2 -- RLWE encryption scheme definition, RLev, RGSW, gadget product, external product, key switching, modulus switching formulas
- Respire paper (2024-1165-3.pdf) Section 2.1 and Appendix A -- RLWE encoding definition, Theorem 2.4 (decoding), gadget matrices, GSW encodings
- VIA C++ reference (refs/VIA/src/) -- FHE_LWE.cpp contains encryptRlweQ1, encryptRlevQ1, encryptRgswQ1, halfExternalProdQ1, externalProdQ1; RlweSample.hpp, RlevSample.hpp, RgswSample.hpp define type structures
- Existing codebase -- ring.py (PolynomialRing), gadget.py (decompose/reconstruct), sampling.py (DeterministicSampler), params.py (PIRParams with delta property)

### Secondary (MEDIUM confidence)
- CONTEXT.md locked decisions -- all API design, type design, module layout decisions verified against codebase patterns

### Tertiary (LOW confidence)
- Discrete Gaussian cross-language reproducibility -- needs Phase 9 validation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all dependencies are in-project, pure Python, already validated in Phase 1/2
- Architecture: HIGH -- locked decisions in CONTEXT.md fully specify type design and API; VIA paper and C++ reference provide unambiguous mathematical specs
- Pitfalls: HIGH -- verified against VIA C++ implementation; encode/decode rounding patterns well-understood from Phase 1/2 integer arithmetic convention
- Test parameters: MEDIUM -- noise budget calculations are correct in theory; may need empirical adjustment if edge cases arise

**Research date:** 2026-03-09
**Valid until:** 2026-04-09 (stable -- mathematical definitions don't change)
