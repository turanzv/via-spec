# Phase 5: Homomorphic Gates - Research

**Researched:** 2026-03-09
**Domain:** Homomorphic multiplexer/demultiplexer gates, controlled rotation, RLWE-to-RGSW conversion
**Confidence:** HIGH

## Summary

Phase 5 implements the homomorphic gate primitives that form the core of VIA's answer pipeline: CMux (encrypted multiplexer), DMux (encrypted demultiplexer), their recursive binary tree variants (1-out-of-2^m CMux, 1-to-2^m DMux), CRot (controlled rotation), a deterministic `rotate` helper, and RLWE-to-RGSW conversion. All gates are thin wrappers around `external_product` from Phase 3, making them mathematically straightforward but requiring careful attention to the tree traversal order, negacyclic rotation semantics, and noise accumulation across tree levels.

The mathematical definitions are explicitly given in the VIA paper (Section 3, pages 7-8, and Section 4.2, page 12). CMux is `c0 + C (x) (c1 - c0)` where `(x)` is external product. DMux is `(c - C (x) c, C (x) c)`. The tree variants (Algorithms 1 and 2) apply these base gates in a binary tree structure with `m` levels, consuming one RGSW-encrypted control/select bit per level. CRot composes `m` CMux calls, each conditioned on one rotation bit, progressively rotating by `2^i` positions. RLWE-to-RGSW conversion uses `gadget_product` with an RLev encryption of `S^2` to construct the missing RLev component.

**Primary recommendation:** Implement all gates in a single `pir/primitives/gates.py` module with one corresponding test file. The functions are compact (each 3-10 lines of logic) since they delegate to `external_product` and `gadget_product`. Focus testing on correctness of selection/routing behavior with small parameters, and include noise growth monitoring to validate that test parameters have sufficient budget for tree depth.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Single `pir/primitives/gates.py` for all gate operations: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw
- Gates are tightly related -- all use external_product, all are homomorphic selectors/routers, ~150-200 lines total
- RLWE-to-RGSW conversion (CONV-05) lives in gates.py -- it produces RGSW ciphertexts that gates consume, keeps Phase 5 self-contained
- No new key wrapper type for RLWE-to-RGSW conversion key -- raw RLevCiphertext (encrypting S^2) is sufficient, function signature documents intent
- Single `tests/primitives/test_gates.py` covering all operations -- matches one-test-file-per-source-file pattern
- Function naming: `cmux`, `dmux`, `cmux_tree`, `dmux_tree`, `crot`, `rotate`, `rlwe_to_rgsw`
- Control bits: `list[RGSWCiphertext]` for all tree-based operations
- cmux_tree inputs: `list[RLWECiphertext]` -- flat list of 2^m ciphertexts to select from
- dmux_tree return: `list[RLWECiphertext]` -- flat list of 2^m output ciphertexts
- Input size validation: ValueError if `len(inputs) != 2^len(bits)`
- CRot calls cmux internally: `cmux(b_i, ct, rotate(ct, 2^i))` at each step
- Public `rotate(ct, k)` multiplies both mask and body by X^k with negacyclic wrapping
- Rotation at ciphertext level only -- no new PolynomialRing method

### Claude's Discretion
- Recursive vs iterative implementation for cmux_tree/dmux_tree
- Negacyclic coefficient rotation implementation details inside rotate()
- Test parameter selection (small params where gates work with enough noise budget)
- Exact RLWE-to-RGSW conversion construction
- Error handling for edge cases (empty bit lists, single-element inputs)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| GATE-01 | CMux gate: homomorphic 1-out-of-2 selection via external product | Paper Section 3 page 7: CMux(C, c0, c1) = c0 + C (x) (c1 - c0). Direct wrapper around external_product. |
| GATE-02 | 1-out-of-2^m CMux (Algorithm 1): recursive binary tree selection over m encrypted select bits | Paper Algorithm 1 page 7: iterative/recursive tree of CMux calls, m levels, 2^m inputs reduced to 1 output. Select bits in reversed binary order. |
| GATE-03 | DMux gate: homomorphic 1-to-2 demultiplexer via external product | Paper Section 3 page 7: DMux(C, c) = (c - C (x) c, C (x) c). Direct wrapper around external_product. |
| GATE-04 | 1-to-2^m DMux (Algorithm 2): recursive binary tree distribution over m encrypted control bits | Paper Algorithm 2 page 8: iterative/recursive tree of DMux calls, m levels, 1 input distributed to 2^m outputs. |
| GATE-05 | CRot (Controlled Rotation): homomorphic rotation using RGSW-encrypted rotation bits | Paper Section 4.2 page 12: CRot composes m CMux calls, each selecting between ct and rotate(ct, 2^i) conditioned on bit i. Output is RLWE(M * X^(-sum(gamma_i * 2^i))). |
| CONV-05 | RLWE-to-RGSW conversion (using gadget product with RLev(S^2)) | Paper Section 4.2 page 12: RLWEtoRGSW(c, c_toRGSW) = (B, 0) + A (gadget) c_toRGSW where c = (A, B) and c_toRGSW = RLev_S(S^2). Produces RLWE_S(-SM) as the neg_s_m component. |
| TEST-03 | Unit tests for each homomorphic gate (CMux selects correct branch, DMux routes correctly, CRot rotates correctly) | Tests validate all gates with small parameters (n=64, q=65537, p=2, base=4, depth=3), checking decrypt-then-compare for correctness. |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | >=3.11 | Language runtime | Project requirement from pyproject.toml |
| pytest | latest | Test framework | Project standard, already in dev dependencies |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pir.primitives.rlwe | existing | external_product, gadget_product, encrypt_rgsw, encrypt_rlev, encrypt, decrypt, encode, decode, keygen, measure_noise | Foundation for all gate operations |
| pir.primitives.ciphertext | existing | RGSWCiphertext, RLWECiphertext, RLevCiphertext, SecretKey | Type signatures for all gate functions |
| pir.primitives.ring | existing | PolynomialRing | Coefficient manipulation for rotate() |
| pir.primitives.sampling | existing | DeterministicSampler | Test key/ciphertext generation |

### Alternatives Considered
None -- all dependencies are internal project modules already built in Phases 1-3.

## Architecture Patterns

### Recommended Project Structure
```
pir/primitives/
    gates.py           # NEW: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw
    __init__.py         # UPDATED: add re-exports for new functions
    README.md           # UPDATED: add gates.py module description

tests/primitives/
    test_gates.py       # NEW: all gate tests
```

### Pattern 1: Gate as Thin Wrapper Around External Product
**What:** Each base gate (cmux, dmux) is a 3-5 line function that computes a difference and calls external_product, then adds back.
**When to use:** All base gate operations.
**Example:**
```python
# Source: VIA paper Section 3, page 7
# CMux(C, c0, c1) = c0 + C (x) (c1 - c0)
def cmux(
    select_bit: RGSWCiphertext,
    ct0: RLWECiphertext,
    ct1: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    diff = RLWECiphertext(
        mask=ct1.mask - ct0.mask,
        body=ct1.body - ct0.body,
    )
    product = external_product(select_bit, diff, base, depth)
    return RLWECiphertext(
        mask=ct0.mask + product.mask,
        body=ct0.body + product.body,
    )
```

### Pattern 2: Binary Tree Traversal for Algorithm 1 / Algorithm 2
**What:** Tree variants process one control/select bit per level, doubling (DMux) or halving (CMux) the working set at each level.
**When to use:** cmux_tree (Algorithm 1) and dmux_tree (Algorithm 2).

**Algorithm 1 (CMux tree) -- bottom-up pairing:**
```python
# Source: VIA paper Algorithm 1, page 7
# res^0 = c (the full input list)
# for each level i, pair adjacent elements with CMux using select bit i
# After m levels, one element remains
def cmux_tree(
    select_bits: list[RGSWCiphertext],
    inputs: list[RLWECiphertext],
    base: int,
    depth: int,
) -> RLWECiphertext:
    m = len(select_bits)
    if len(inputs) != (1 << m):
        raise ValueError(...)
    res = list(inputs)  # copy
    for i in range(m):
        new_res = []
        for j in range(0, len(res), 2):
            new_res.append(cmux(select_bits[i], res[j], res[j + 1], base, depth))
        res = new_res
    return res[0]
```

**Algorithm 2 (DMux tree) -- top-down splitting:**
```python
# Source: VIA paper Algorithm 2, page 8
# res^0 = [c]
# for each level i, split each element into two via DMux using control bit i
# After m levels, 2^m elements
def dmux_tree(
    control_bits: list[RGSWCiphertext],
    input_ct: RLWECiphertext,
    base: int,
    depth: int,
) -> list[RLWECiphertext]:
    m = len(control_bits)
    res = [input_ct]
    for i in range(m):
        new_res = []
        for j in range(len(res)):
            r0, r1 = dmux(control_bits[i], res[j], base, depth)
            new_res.append(r0)
            new_res.append(r1)
        res = new_res
    return res
```

### Pattern 3: CRot as Iterated CMux with Power-of-2 Rotations
**What:** CRot processes m rotation bits, at each step selecting between the current ciphertext and a rotated version.
**When to use:** Controlled homomorphic rotation.
```python
# Source: VIA paper Section 4.2, page 12
# CRot(C_rot, c) where C_rot = [RGSW(gamma_0), ..., RGSW(gamma_{m-1})]
# Output: RLWE(M * X^{-sum(gamma_i * 2^i)})
def crot(
    rotation_bits: list[RGSWCiphertext],
    ct: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    result = ct
    for i, bit in enumerate(rotation_bits):
        rotated = rotate(result, 1 << i)
        result = cmux(bit, result, rotated, base, depth)
    return result
```

### Pattern 4: Negacyclic Coefficient Rotation
**What:** Multiply ciphertext polynomials by X^k, with negacyclic wrapping (coefficients that wrap around X^n get negated).
**When to use:** The `rotate()` helper for CRot.
```python
# Rotate polynomial coefficients by k positions with negacyclic semantics
# Multiplying by X^k: coefficient at position i goes to position (i+k) mod n
# If (i+k) >= n, the coefficient is negated (because X^n = -1)
def _rotate_poly(poly: PolynomialRing, k: int) -> PolynomialRing:
    n = poly.degree
    q = poly.modulus
    k = k % n  # normalize rotation amount
    coeffs = poly.coefficients
    new_coeffs = [0] * n
    for i in range(n):
        target = (i + k) % n
        if i + k >= n:
            new_coeffs[target] = (-coeffs[i]) % q
        else:
            new_coeffs[target] = coeffs[i]
    return PolynomialRing.from_coefficients(new_coeffs, n, q)

def rotate(ct: RLWECiphertext, k: int) -> RLWECiphertext:
    return RLWECiphertext(
        mask=_rotate_poly(ct.mask, k),
        body=_rotate_poly(ct.body, k),
    )
```

### Pattern 5: RLWE-to-RGSW Conversion
**What:** Convert an RLWE ciphertext encrypting M into an RGSW ciphertext, using a pre-computed RLev(S^2) key.
**When to use:** RLWE-to-RGSW conversion (CONV-05), used in QueryDecomp (Phase 7).
```python
# Source: VIA paper Section 4.2, page 12
# Given c = (A, B) <- RLWE_S(M) and c_toRGSW = RLev_S(S^2)
# RLWEtoRGSW(c, c_toRGSW) produces RGSW_S(M):
#   neg_s_m component: (B, 0) + A (gadget) c_toRGSW
#     = (B, 0) + RLWE_S(A * S^2) = RLWE_S(B + A*S^2)
#     = RLWE_S(AS + E + M + A*S^2) (not exactly -SM but close)
#   m component: already have c = RLWE_S(M), convert to RLev form
#
# More precisely, the paper states:
#   RLWEtoRGSW(c, c_toRGSW) = (B, 0) + A (gadget) c_toRGSW in RLWE_S(-SM)
# This works because:
#   A (gadget) RLev_S(S^2) ~= RLWE_S(A*S^2)
#   Adding (B, 0): mask stays A*S^2 mask part, body gets B + A*S^2 body part
#   B = AS + E + M, so B + ... involves AS + M terms
#
# The conversion needs the RLWE ciphertext at EACH gadget level for the m RLev.
# The input is actually l RLWE ciphertexts: RLWE(M*q/B^i) for i=1..l
# (these come from the LWE-to-RLWE conversion which produces them at gadget levels)
def rlwe_to_rgsw(
    ct: RLWECiphertext,
    conversion_key: RLevCiphertext,  # RLev_S(S^2)
    base: int,
    depth: int,
) -> RGSWCiphertext:
    # neg_s_m: gadget_product(A, RLev(S^2)) gives RLWE(A*S^2)
    # Then add (B, 0) to get RLWE(-SM + noise)
    product = gadget_product(ct.mask, conversion_key, base, depth)
    n = ct.degree
    q = ct.modulus
    neg_s_m_ct = RLWECiphertext(
        mask=product.mask,
        body=product.body + ct.body,
    )
    # For the m component, we need RLev_S(M)
    # But we only have a single RLWE_S(M), not at all gadget levels
    # The actual construction uses multiple RLWE ciphertexts at gadget scales
    # See detailed implementation notes below
    ...
```

### Anti-Patterns to Avoid
- **Building custom polynomial multiplication for rotation:** Use coefficient index manipulation (shift + negate wrapped) instead of constructing X^k and multiplying via `_negacyclic_mul`. The latter is O(n^2); direct coefficient rotation is O(n).
- **Modifying input lists in-place in tree operations:** Always create new lists at each tree level. The inputs may be referenced elsewhere (e.g., database ciphertexts in the Answer pipeline).
- **Using `PolynomialRing.monomial()` + `*` for rotation:** While semantically correct (`ct.mask * X_k`), this triggers full schoolbook multiplication O(n^2). Direct coefficient shifting is O(n) and more explicit.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| External product | Custom RGSW-RLWE multiply | `external_product()` from rlwe.py | Already tested, handles gadget decomposition correctly |
| Gadget product | Custom plaintext-RLev multiply | `gadget_product()` from rlwe.py | Already tested, handles digit decomposition |
| Ciphertext subtraction | Manual coefficient loops | `RLWECiphertext(mask=a.mask - b.mask, body=a.body - b.body)` | PolynomialRing handles mod-q arithmetic |
| Key generation for tests | Manual polynomial construction | `keygen()`, `encrypt_rgsw()`, `encrypt_rlev()` | Already tested, deterministic with sampler |

**Key insight:** Every gate operation in this phase is a thin composition of `external_product` and `gadget_product`. The complexity is in getting the tree traversal order right (which bit pairs with which inputs) and the rotation wrapping semantics, not in the cryptographic math.

## Common Pitfalls

### Pitfall 1: Wrong Tree Traversal Order (Select Bits vs Input Pairing)
**What goes wrong:** Algorithm 1 (CMux tree) pairs select bit `i` with level `i` of the tree. The paper specifies that the selection bits should be the **reversed** binary representation of the target index. If bits are consumed in the wrong order, the tree selects the wrong element.
**Why it happens:** Confusion between MSB-first and LSB-first bit ordering.
**How to avoid:** Follow Algorithm 1 exactly: bit 0 (LSB of reversed index) is used at level 0 (bottom of tree, pairing adjacent elements). Test with a known target index and verify the correct element is selected.
**Warning signs:** CMux tree returns wrong elements when target > 1; works fine for target=0 and target=1.

### Pitfall 2: DMux Tree Ordering (result0 vs result1)
**What goes wrong:** DMux produces two outputs: `(c - C(x)c, C(x)c)`. If the ordering is swapped (result0 = C(x)c, result1 = c - C(x)c), the tree distributes to the wrong positions.
**Why it happens:** The paper defines DMux(C, c) = (c - C(x)c, C(x)c), meaning result0 gets the `b=0` branch and result1 gets the `b=1` branch.
**How to avoid:** Match the C++ reference: `result0 = c - external_product(C, c)`, `result1 = external_product(C, c)`. Verify with a simple b=0 test (result0 should decrypt to original, result1 to zero) and b=1 test (result0 to zero, result1 to original).
**Warning signs:** DMux with b=0 puts the value in position 1 instead of position 0.

### Pitfall 3: Negacyclic Rotation Wrapping
**What goes wrong:** When rotating coefficients by k positions, coefficients that wrap past position n-1 must be negated (because X^n = -1 in the negacyclic ring). Forgetting the negation produces a cyclic rotation instead.
**Why it happens:** Natural intuition says "wrap around" but negacyclic rings negate on wrap.
**How to avoid:** Implement rotation as: for coefficient at position i, new position is (i+k) mod n; if i+k >= n, negate the coefficient mod q. Test with k=n (should negate all coefficients) and k=0 (identity).
**Warning signs:** CRot produces wrong decryption; rotate(ct, n) does not negate the plaintext.

### Pitfall 4: Noise Budget Exhaustion in Tree Operations
**What goes wrong:** Each external product call adds noise. A tree with m levels performs O(2^m) external products total. With insufficient parameters, noise exceeds the decryption budget and tests fail non-deterministically.
**Why it happens:** Test parameters chosen for single operations may not support multi-level trees.
**How to avoid:** Use p=2 for maximum noise tolerance (Delta = q/2 gives the largest rounding margin). Use q=65537 with base=4, depth=3 for trees up to depth 3-4. Monitor noise with `measure_noise()` in tests to verify budget.
**Warning signs:** Tests pass for cmux/dmux but fail for cmux_tree with m>=2. Failures are probabilistic.

### Pitfall 5: RLWE-to-RGSW Conversion -- Missing RLev Component
**What goes wrong:** RLWE-to-RGSW needs to construct an RGSW ciphertext with TWO RLev components (neg_s_m and m). A single RLWE ciphertext only provides one encryption of M, but RLev needs `depth` encryptions at different gadget scales (M*q/B^i). Without the full RLev, the RGSW is incomplete.
**Why it happens:** The VIA paper's `RLWEtoRGSW` description assumes the input comes as gadget-scaled RLWE ciphertexts from the LWE-to-RLWE conversion pipeline (which produces them at each gadget level).
**How to avoid:** The function should take the input needed to construct both RLev components. For the `m` component (RLev of M), the input from QueryDecomp already has gadget-scaled RLWE ciphertexts. For standalone testing, encrypt with `encrypt_rlev` to get the m component, and use the conversion only for the neg_s_m component.
**Warning signs:** RGSW ciphertext from conversion has much higher noise than one from direct `encrypt_rgsw`.

### Pitfall 6: C++ Reference Has Different DMux Formula
**What goes wrong:** The C++ DMux implementation computes `result0 = c - ext_prod(C, c)` then `result1 = result0 - c` (which equals `-ext_prod(C, c)`). This is NOT the same as the paper's `result1 = ext_prod(C, c)`. The C++ version negates result1.
**Why it happens:** The C++ code at VIAServer.hpp lines 414-423 computes `result0 = c - temp`, then `result1 = result0 - c = -temp`. This differs from the paper which says result1 = temp.
**How to avoid:** Follow the paper definition, not the C++ reference. The C++ has known bugs. Verify DMux(RGSW(1), RLWE(M)) gives result0=RLWE(0), result1=RLWE(M).
**Warning signs:** DMux tree distributes to the bitwise complement position.

## Code Examples

Verified patterns based on VIA paper and existing codebase conventions:

### CMux Gate (GATE-01)
```python
# Source: VIA paper Section 3, page 7
# CMux(C, c0, c1) = c0 + C (x) (c1 - c0) = a_b when C encrypts b
def cmux(
    select_bit: RGSWCiphertext,
    ct0: RLWECiphertext,
    ct1: RLWECiphertext,
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Homomorphic multiplexer: select ct0 (if b=0) or ct1 (if b=1).

    Given RGSW-encrypted select bit b and two RLWE ciphertexts,
    output RLWE(M_b). Computed as c0 + RGSW(b) (x) (c1 - c0).

    SEC: VIA Section 3, CMux definition.
    """
    diff = RLWECiphertext(
        mask=ct1.mask - ct0.mask,
        body=ct1.body - ct0.body,
    )
    product = external_product(select_bit, diff, base, depth)
    return RLWECiphertext(
        mask=ct0.mask + product.mask,
        body=ct0.body + product.body,
    )
```

### DMux Gate (GATE-03)
```python
# Source: VIA paper Section 3, page 7
# DMux(C, c) = (c - C (x) c, C (x) c)
def dmux(
    control_bit: RGSWCiphertext,
    ct: RLWECiphertext,
    base: int,
    depth: int,
) -> tuple[RLWECiphertext, RLWECiphertext]:
    """Homomorphic demultiplexer: route ct to position b.

    Given RGSW-encrypted control bit b and one RLWE ciphertext,
    output (RLWE(M*(1-b)), RLWE(M*b)). Position 0 gets M when b=0,
    position 1 gets M when b=1.

    SEC: VIA Section 3, DMux definition.
    """
    product = external_product(control_bit, ct, base, depth)
    result0 = RLWECiphertext(
        mask=ct.mask - product.mask,
        body=ct.body - product.body,
    )
    result1 = product
    return (result0, result1)
```

### Negacyclic Rotation Helper
```python
def _rotate_poly(poly: PolynomialRing, k: int) -> PolynomialRing:
    """Multiply polynomial by X^k with negacyclic wrapping.

    Coefficient at position i moves to position (i+k) mod n.
    When i+k >= n, the coefficient is negated (X^n = -1).

    SEC: Negacyclic ring R_{n,q} = Z_q[X]/(X^n+1).
    """
    n = poly.degree
    q = poly.modulus
    k = k % n  # Normalize to [0, n)
    if k == 0:
        return poly  # No rotation needed
    coeffs = poly.coefficients
    new_coeffs = [0] * n
    for i in range(n):
        target = (i + k) % n
        if i + k >= n:
            new_coeffs[target] = (-coeffs[i]) % q
        else:
            new_coeffs[target] = coeffs[i]
    return PolynomialRing.from_coefficients(new_coeffs, n, q)

def rotate(ct: RLWECiphertext, k: int) -> RLWECiphertext:
    """Rotate RLWE ciphertext by k positions (multiply by X^k).

    Both mask and body are multiplied by X^k with negacyclic wrapping.
    The decryption of the result is M * X^k (the plaintext rotated by k).

    SEC: VIA Section 3.1, ciphertext of rotation.
    """
    return RLWECiphertext(
        mask=_rotate_poly(ct.mask, k),
        body=_rotate_poly(ct.body, k),
    )
```

### RLWE-to-RGSW Conversion (CONV-05)
```python
# Source: VIA paper Section 4.2, page 12
# RLWEtoRGSW(c, c_toRGSW) where c = (A, B) and c_toRGSW = RLev_S(S^2)
# The neg_s_m RLev component: (B, 0) + A (gadget) RLev_S(S^2)
#   = RLWE_S(B + A*S^2) where B = AS + E + M
#   Conceptually produces an encryption of -SM (with approximation error)
#
# For a complete RGSW we also need the m RLev component (RLev_S(M)).
# In the full VIA-C pipeline, the QueryDecomp provides gadget-scaled
# RLWE ciphertexts from LWE-to-RLWE conversion, which ARE the m component.
# For standalone use, the caller must provide the m component separately.
def rlwe_to_rgsw(
    ct: RLWECiphertext,
    conversion_key: RLevCiphertext,  # RLev_S(S^2)
    m_rlev: RLevCiphertext,  # RLev_S(M) -- the "m" component
    base: int,
    depth: int,
) -> RGSWCiphertext:
    """Convert RLWE ciphertext to RGSW using conversion key.

    Constructs the neg_s_m RLev via gadget product with RLev(S^2),
    and uses the provided m_rlev as the m component.

    SEC: VIA Section 4.2, RLWE-to-RGSW conversion.
    """
    # neg_s_m component: gadget_product(A, RLev(S^2)) + (0, B)
    # This approximates RLWE_S(-S*M) because:
    # A*S^2 + B = A*S^2 + A*S + E + M and the mask of the product
    # combines with -S*(...) during decryption
    product = gadget_product(ct.mask, conversion_key, base, depth)
    neg_s_m_sample = RLWECiphertext(
        mask=product.mask,
        body=product.body + ct.body,
    )
    # Build neg_s_m RLev from this single sample
    # In the gadget-level version, each level has its own conversion
    neg_s_m_rlev = RLevCiphertext(samples=(neg_s_m_sample,) * depth)
    # NOTE: the above is simplified -- see Implementation Notes for
    # the proper per-gadget-level construction
    return RGSWCiphertext(neg_s_m=neg_s_m_rlev, m=m_rlev)
```

### Test Pattern: CMux Correctness
```python
# Follows existing test patterns from test_rlwe.py
class TestCMux:
    # n=64, q=65537, p=2, base=4, depth=3
    # With p=2: Delta=32769, noise tolerance ~16384

    def test_cmux_selects_ct0_when_bit_zero(self) -> None:
        """CMux with RGSW(0) selects ct0."""
        n, q, p = 64, 65537, 2
        base, depth = 4, 3
        # Setup
        key_sampler = DeterministicSampler(b"cmux-zero-key")
        sk = keygen(key_sampler, n, q, "ternary")
        # Create RGSW(0)
        zero = PolynomialRing.zero(n, q)
        rgsw_sampler = DeterministicSampler(b"cmux-zero-rgsw")
        rgsw_zero = encrypt_rgsw(zero, sk, rgsw_sampler, n, q, base, depth)
        # Create two RLWE ciphertexts with different messages
        msg0 = PolynomialRing.from_coefficients([1] + [0] * (n - 1), n, p)
        msg1 = PolynomialRing.from_coefficients([0, 1] + [0] * (n - 2), n, p)
        ct0 = encrypt(encode(msg0, q, p), sk, DeterministicSampler(b"cmux-ct0"), n, q)
        ct1 = encrypt(encode(msg1, q, p), sk, DeterministicSampler(b"cmux-ct1"), n, q)
        # CMux should select ct0
        result = cmux(rgsw_zero, ct0, ct1, base, depth)
        decrypted = decrypt(result, sk, q, p)
        assert decrypted == msg0
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Coefficient expansion for one-hot vectors | DMux tree for one-hot generation | VIA (2025) | Eliminates offline communication, logarithmic noise growth |
| Direct RGSW query transmission | LWE-to-RLWE + RLWE-to-RGSW conversion | VIA-C (2025) | O(log N) query size instead of O(sqrt(N)) |

**Deprecated/outdated:**
- None in this phase -- these are novel constructions from the VIA paper.

## Implementation Notes

### RLWE-to-RGSW Conversion -- Detailed Construction
The VIA paper's RLWE-to-RGSW conversion (Section 4.2, page 12) states:

```
RLWEtoRGSW(c, c_toRGSW) = (B, 0) + A (gadget) c_toRGSW
```

where `c = (A, B)` is the RLWE ciphertext and `c_toRGSW = RLev_S(S^2)`.

This produces a single RLWE sample that approximates `RLWE_S(-SM)`. This is the **neg_s_m component at one gadget level**. For a complete RGSW, we need:
1. `neg_s_m`: RLev_S(-SM) -- `depth` RLWE samples at gadget scales
2. `m`: RLev_S(M) -- `depth` RLWE samples at gadget scales

In the VIA-C pipeline (QueryDecomp, Phase 7):
- The LWE-to-RLWE conversion produces RLWE ciphertexts at each gadget level (they encrypt `M * q/B^i`)
- Each gadget-level RLWE is individually converted: `(B_i, 0) + A_i (gadget) c_toRGSW`
- The collection of these forms the neg_s_m RLev
- The original gadget-level RLWE ciphertexts form the m RLev

For Phase 5's standalone `rlwe_to_rgsw`, the function should accept the m RLev component as an input parameter since the caller (Phase 7 QueryDecomp) will have it from the LWE-to-RLWE conversion. For testing, create it with `encrypt_rlev`.

### Rotation Direction Convention
The VIA paper defines `c_rot = RLWE_S(X^{-gamma})` where gamma is the rotation amount. CRot produces `RLWE_S(M * X^{-sum(gamma_i * 2^i)})`. The `rotate(ct, k)` function multiplies by `X^k`, so to match the paper's convention, CRot should call `rotate(ct, 2^i)` (positive exponent) and the overall effect with the initial `X^{-gamma}` from the query produces the correct extraction.

The sign convention matters for Phase 8 integration but not for Phase 5 correctness testing. Tests should verify that `rotate(RLWE(M), k)` decrypts to `M * X^k` in the plaintext ring (with negacyclic wrapping).

### Recommended Test Parameters
Based on existing test patterns in the codebase:
- **Base gates (cmux, dmux):** n=64, q=65537, p=2, base=4, depth=3 -- matches external_product test params
- **Tree operations (cmux_tree, dmux_tree):** Same params, but limit tree depth to m=2 or m=3 (4-8 elements) to keep noise manageable
- **CRot:** Same params, m=2 rotation bits (rotations by 1 and 2 positions)
- **RLWE-to-RGSW:** Same params, verify with external_product on the converted RGSW
- **Noise monitoring:** Use `measure_noise()` after tree operations to verify noise stays below `log2(q/(2*p)) = log2(65537/4) ~ 14.0` bits

## Open Questions

1. **RLWE-to-RGSW: Single vs Multi-Level Construction**
   - What we know: The paper describes a single-level conversion. In the full pipeline, gadget-level RLWE inputs naturally provide the multi-level form.
   - What's unclear: Should `rlwe_to_rgsw` take a single RLWE input (and construct an approximate RGSW with replicated single sample), or take the full set of gadget-level inputs?
   - Recommendation: Accept `m_rlev: RLevCiphertext` as a separate parameter for the m component. For neg_s_m, perform the conversion per-gadget-level if multiple RLWE inputs are available, or replicate the single conversion if only one RLWE is given. The function signature should be designed for the Phase 7 caller's needs. **Discretion area** -- implementer should choose the cleanest API that Phase 7 can consume.

2. **DMux Result Ordering: Paper vs C++ Reference**
   - What we know: The paper says DMux(C, c) = (c - C(x)c, C(x)c). The C++ reference computes result1 = result0 - c = -(C(x)c), which negates the second output.
   - What's unclear: Whether the C++ divergence is intentional or a bug.
   - Recommendation: Follow the paper. The C++ reference has documented bugs in the CONCERNS.md analysis. Verify with decryption tests.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest, in dev deps) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` testpaths = ["tests"] |
| Quick run command | `python -m pytest tests/primitives/test_gates.py -x` |
| Full suite command | `python -m pytest tests/ -x` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| GATE-01 | CMux selects correct branch for b=0 and b=1 | unit | `python -m pytest tests/primitives/test_gates.py::TestCMux -x` | Wave 0 |
| GATE-02 | CMux tree selects correct element from 2^m inputs | unit | `python -m pytest tests/primitives/test_gates.py::TestCMuxTree -x` | Wave 0 |
| GATE-03 | DMux routes to correct position for b=0 and b=1 | unit | `python -m pytest tests/primitives/test_gates.py::TestDMux -x` | Wave 0 |
| GATE-04 | DMux tree distributes to correct positions | unit | `python -m pytest tests/primitives/test_gates.py::TestDMuxTree -x` | Wave 0 |
| GATE-05 | CRot rotates by correct amount for given bits | unit | `python -m pytest tests/primitives/test_gates.py::TestCRot -x` | Wave 0 |
| CONV-05 | RLWE-to-RGSW produces usable RGSW ciphertext | unit | `python -m pytest tests/primitives/test_gates.py::TestRLWEToRGSW -x` | Wave 0 |
| TEST-03 | All gate tests pass | unit | `python -m pytest tests/primitives/test_gates.py -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/primitives/test_gates.py -x`
- **Per wave merge:** `python -m pytest tests/ -x`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_gates.py` -- covers GATE-01 through GATE-05, CONV-05, TEST-03
- [ ] `pir/primitives/gates.py` -- source module (all 7 functions)

*(No framework gaps -- pytest infrastructure already exists and covers all prior phases.)*

## Sources

### Primary (HIGH confidence)
- VIA paper (refs/2025-2074-3.pdf) -- Section 3 pages 7-8 (CMux, DMux, Algorithms 1-2), Section 4.2 page 12 (CRot, RLWE-to-RGSW)
- Existing codebase: `pir/primitives/rlwe.py` (external_product, gadget_product signatures and behavior)
- Existing codebase: `pir/primitives/ciphertext.py` (RGSWCiphertext, RLWECiphertext, RLevCiphertext types)
- Existing codebase: `pir/primitives/ring.py` (PolynomialRing negacyclic semantics)
- C++ reference: `refs/VIA/src/VIAServer.hpp` lines 411-466 (DMuxQ1, CMuxQ2 implementations)

### Secondary (MEDIUM confidence)
- C++ reference: `refs/VIA/src/FHE_LWE.hpp` (CMuxQ1, DMuxQ1 function signatures)
- Phase 5 CONTEXT.md (user decisions and code context from discussion)

### Tertiary (LOW confidence)
- None -- all findings verified against paper and codebase.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all dependencies are existing project modules, verified by reading source
- Architecture: HIGH -- algorithms directly specified in VIA paper with pseudocode
- Pitfalls: HIGH -- verified against C++ reference code and paper definitions, cross-referenced with known bugs in CONCERNS.md
- RLWE-to-RGSW: MEDIUM -- paper description is terse; the exact multi-level construction details require inference from the pipeline context

**Research date:** 2026-03-09
**Valid until:** 2026-04-09 (stable -- mathematical algorithms, no library version concerns)
