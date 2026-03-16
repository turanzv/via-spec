# Phase 6: LWE-to-RLWE Conversion - Research

**Researched:** 2026-03-09
**Domain:** MLWE ciphertext types, MLWE embedding, MLWE-to-MLWE conversion (Conv_d), LWE-to-RLWE iterative cascade
**Confidence:** HIGH

## Summary

Phase 6 implements the core LWE-to-RLWE conversion algorithm from VIA Section 4.1 (2025-2074-3.pdf). The conversion takes an LWE ciphertext (represented as an (n,1)-MLWE ciphertext, i.e., rank-n dim-1) and iteratively applies MLWE-to-MLWE conversions (Conv_d with d=2) to produce an RLWE ciphertext (rank-1 dim-n). Each Conv_d step halves the rank and doubles the dimension, requiring exactly 2 log_2(n) steps and 2 log_2(n) key-switching keys (RLev ciphertexts).

The algorithm decomposes naturally into four building blocks: (1) MLWECiphertext type representing (m,n)-MLWE, (2) MLWE embedding that applies the ring embedding iota_0 to each component of an MLWE ciphertext, (3) Conv_d which combines embedding with key switching to convert (md,n)-MLWE to (m,nd)-MLWE, and (4) the full LWE-to-RLWE cascade that iterates Conv_d. All building blocks exist as standalone public functions, directly paralleling the gen_rsk + ring_switch pattern from Phase 4.

**Primary recommendation:** Implement bottom-up: MLWECiphertext type, then embed_mlwe, then conv_d (with key_switch reuse), then lwe_to_rlwe cascade, then gen_lwe_to_rlwe_key. Test each independently with small parameters (n=8, q=65537, p=16).

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Frozen dataclass with `masks: tuple[PolynomialRing, ...]` and `body: PolynomialRing`
- Derived properties: `rank` (from `len(masks)`), `degree`, `modulus` -- no redundant stored fields
- Full `__post_init__` validation: all masks + body must share identical degree and modulus
- Separate types: MLWECiphertext and RLWECiphertext remain distinct; conversion helpers bridge them
- Explicit conversion helpers: `rlwe_to_mlwe(ct)` and `mlwe_to_rlwe(ct)` in mlwe.py
- `mlwe_to_rlwe` asserts rank == 1 before converting
- No type unification -- existing Phase 3-5 code using RLWECiphertext untouched
- New `LWEToRLWEKey` frozen dataclass holding `step_keys: tuple[RLevCiphertext, ...]` and `target_degree: int`
- Validates `len(step_keys) == 2 * log2(target_degree)` in `__post_init__`
- `gen_lwe_to_rlwe_key` lives in Phase 6 (mlwe.py), matching Phase 4's gen_rsk + ring_switch pattern
- LWE ciphertexts are MLWECiphertext with degree=1 (no separate LWE type)
- PolynomialRing(degree=1) holds a single scalar -- degree=1 is valid since 1 = 2^0
- Types in `pir/primitives/ciphertext.py`: MLWECiphertext, LWEToRLWEKey (alongside existing types)
- All operations in new `pir/primitives/mlwe.py`: embed_mlwe, conv_d, lwe_to_rlwe, gen_lwe_to_rlwe_key, encrypt_lwe, decrypt_lwe, rlwe_to_mlwe, mlwe_to_rlwe
- Tests in new `tests/primitives/test_mlwe.py`
- Update `pir/primitives/__init__.py` re-exports and `pir/primitives/README.md`
- All building blocks are public, independently testable functions

### Claude's Discretion
- Conv_d internal algorithm: how embedding + key switching compose within each step
- gen_lwe_to_rlwe_key internal construction: which key-switching keys to produce at each step
- encrypt_lwe / decrypt_lwe implementation details (how to map SecretKey coefficients to degree-1 polynomials)
- Test parameter selection (small params where the cascade works with enough noise budget)
- Error handling for edge cases (incompatible ranks, non-power-of-2 degrees)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| CONV-01 | MLWE ciphertext type ((m,n)-MLWE: key in R_{n,q}^m, ciphertext in R_{n,q}^{m+1}) | MLWECiphertext frozen dataclass with masks tuple + body; validated type with derived rank/degree/modulus |
| CONV-02 | MLWE embedding (embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding) | embed_mlwe applies iota_0 (embed_at slot=0) to each mask and body component; preserves message under embedded key |
| CONV-03 | MLWE-to-MLWE conversion (Conv_d: (md,n)-MLWE -> (m,nd)-MLWE via embedding + key switching) | Conv_d splits masks into d groups, embeds each group, key-switches from embedded source key chunks to target key, sums results with embedded body |
| CONV-04 | LWE-to-RLWE conversion (iterative MLWE-to-MLWE: rank-n dim-1 -> rank-1 dim-n in 2 log n steps) | Iterative loop: at each step, current (m,n)-MLWE -> (m/2,2n)-MLWE via Conv_2; starts at (n,1), ends at (1,n) = RLWE |
| TEST-04 | Unit tests for LWE-to-RLWE conversion (MLWE-to-MLWE correctness, full conversion roundtrip) | Test each building block independently plus full encrypt_lwe -> lwe_to_rlwe -> decrypt roundtrip |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python stdlib (dataclasses) | 3.11+ | MLWECiphertext, LWEToRLWEKey frozen types | Project convention: all types are frozen dataclasses |
| pir.primitives.ring | existing | PolynomialRing for degree-1 scalars and all ring ops | Project's ring arithmetic -- degree=1 is valid (1 = 2^0) |
| pir.primitives.ring_ops | existing | embed_at (iota_0) for MLWE embedding | Reuse Phase 2's ring embedding |
| pir.primitives.rlwe | existing | key_switch, encrypt_rlev, encode, decode, encrypt | Reuse Phase 3's key switching and RLev encryption |
| pir.primitives.sampling | existing | DeterministicSampler for key and error generation | Project convention: deterministic sampling throughout |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pir.primitives.ciphertext | existing (to extend) | Add MLWECiphertext and LWEToRLWEKey types | During type definition task |
| pir.primitives.gadget | existing | gadget_vector for gen_lwe_to_rlwe_key | Key generation needs gadget parameters |
| pytest | dev dependency | Test framework | All unit tests |

## Architecture Patterns

### Recommended Project Structure
```
pir/primitives/
    ciphertext.py          # ADD: MLWECiphertext, LWEToRLWEKey
    mlwe.py                # NEW: all MLWE/LWE-to-RLWE operations
    __init__.py            # UPDATE: re-export new symbols
    README.md              # UPDATE: add mlwe.py documentation

tests/primitives/
    test_mlwe.py           # NEW: all Phase 6 tests
```

### Pattern 1: MLWE-to-MLWE Conversion (Conv_d)

**What:** The fundamental building block. Given an (md,n)-MLWE ciphertext under key S in R_{n,q}^{md}, produce an (m,nd)-MLWE ciphertext under key S' in R_{nd,q}^m that encrypts iota_0(M) where M was the original message.

**When to use:** Called iteratively by lwe_to_rlwe. Each call with d=2 halves the rank and doubles the dimension.

**Algorithm (from VIA Section 4.1, paper 2025-2074-3.pdf, page 11-12):**

For an (md,n)-MLWE ciphertext c = (A, B) where A in R_{n,q}^{md} and B in R_{n,q}:

1. **Partition masks into d groups:** View A as d groups of m masks each:
   - Group i: c_{(i)} = (A_{mi}, A_{mi+1}, ..., A_{mi+m-1}, 0) -- an (m,n)-MLWE ciphertext under key S_{(i)} = (S_{mi}, ..., S_{mi+m-1})

2. **Embed each group:** c^{(i)} = Embed_d(c_{(i)}) -- an (m,nd)-MLWE ciphertext under embedded key S^{(i)} = (iota_0(S_{mi}), ..., iota_0(S_{mi+m-1}))

3. **Key switch each embedded group:** Use ksk^{(i)} to switch from S^{(i)} to target key S' in R_{nd,q}^m

4. **Combine:** Conv_d(c, {ksk^{(i)}}) = (0, B') + sum_{i=0}^{d-1} KeySwitch(c^{(i)}, ksk^{(i)})
   where B' = iota_0^{n->nd}(B)

**Example (for reference spec, always d=2):**
```python
def conv_d(
    ct: MLWECiphertext,
    step_keys: tuple[RLevCiphertext, ...],
    base: int,
    depth: int,
) -> MLWECiphertext:
    """Convert (2m, n)-MLWE to (m, 2n)-MLWE via embedding + key switching.

    Args:
        ct: Input (2m, n)-MLWE ciphertext.
        step_keys: d key-switching keys, one per group.
        base: Gadget base B.
        depth: Gadget depth l.

    Returns:
        (m, 2n)-MLWE ciphertext under the target key.
    """
    d = 2  # Always 2 for the iterative LWE-to-RLWE cascade
    m = ct.rank // d
    n = ct.degree
    nd = n * d
    q = ct.modulus

    # Embed body: iota_0(B) into R_{nd,q}
    embedded_body = embed_at(ct.body, 0, d, nd)

    # Process each group of m masks
    # For each group i, embed its masks and body=0, then key-switch
    result_masks = tuple(PolynomialRing.zero(nd, q) for _ in range(m))
    result_body = embedded_body

    for i in range(d):
        # Extract group i: masks[m*i : m*i+m], body = 0
        group_masks = ct.masks[m * i : m * i + m]

        # Embed each mask in the group
        embedded_masks = tuple(embed_at(mask, 0, d, nd) for mask in group_masks)

        # Create embedded MLWE ciphertext for this group (body = 0)
        # Key-switch from embedded source key chunk to target key
        # This uses the MLWE key switching approach
        # ... (key switching step)

    return MLWECiphertext(masks=result_masks, body=result_body)
```

**Important simplification for this reference spec:** Since the iterative cascade always uses d=2, each Conv_2 step processes an even-ranked MLWE ciphertext. The key switching at each step converts from the embedded source key partition to the target key at the new dimension.

### Pattern 2: MLWE Key Switching via RLWE Key Switching

**What:** MLWE key switching is built from RLWE key switching by composing MLWE-to-RLWE insertion, RLWE key switching, and RLWE-to-MLWE extraction.

**From VIA paper (page 11):**
```
KeySwitch(c, ksk) = Extr_n(KeySwitch(Insert(c), ksk))
```

Where:
- Insert(c): converts (m,n)-MLWE to RLWE by embedding all masks and body into R_{nm,q}
- KeySwitch: standard RLWE key switch in R_{nm,q}
- Extr_n: extracts back to (m,n)-MLWE

**However**, for this reference spec, we can simplify. Since each Conv_2 step involves key switching from a specific key partition to a target key, and the existing `key_switch` function operates on RLWE ciphertexts, the implementation should compose:

1. For each group of masks, create an RLWE ciphertext in the larger ring via insertion
2. Key-switch in the larger ring
3. Extract back to MLWE

**Alternative simpler approach (recommended for clarity):** Since each embedded group c^{(i)} is an (m,nd)-MLWE ciphertext, and we want to key-switch all m mask components from embedded key S^{(i)} to target key S', we need m RLev key-switching keys per group -- each encrypting one component of the embedded source key under the target key relationship.

For rank-1 MLWE (which is RLWE), the standard key_switch suffices directly. For higher-rank MLWE, we decompose into per-component key switches. Since Conv_2 halves rank at each step:
- Step 1: rank n -> rank n/2 (n/2 components per group, 2 groups)
- Step 2: rank n/2 -> rank n/4
- ...
- Final step: rank 2 -> rank 1

At each step, the number of key switches per group equals m = current_rank / 2.

### Pattern 3: LWE-to-RLWE Full Cascade

**What:** Iteratively apply Conv_2 starting from (n,1)-MLWE (LWE) to reach (1,n)-MLWE (RLWE).

**Steps (for n=8 as shown in VIA Figure 5):**
```
(8, 1)-MLWE  -- Conv_2 -->  (4, 2)-MLWE
(4, 2)-MLWE  -- Conv_2 -->  (2, 4)-MLWE
(2, 4)-MLWE  -- Conv_2 -->  (1, 8)-MLWE = RLWE
```

Total steps: log_2(n) = 3 for n=8.

**Number of key-switching keys:** At step k (0-indexed), the current ciphertext is (n/2^k, 2^k)-MLWE. Conv_2 needs d=2 groups, each with m=n/2^{k+1} masks. Each mask needs one RLev key to switch. So step k needs 2 * (n/2^{k+1}) = n/2^k keys. Total across all steps: sum_{k=0}^{log n - 1} n/2^k = n * (2 - 2/n) = 2n - 2. But per the VIA paper, 2 log n key-switching operations are performed. The discrepancy is because at each step, the key-switching key count depends on the MLWE rank.

**For the reference spec:** The LWEToRLWEKey stores all step keys in order. The paper states "2 log n key-switching keys" -- this counts individual RLev ciphertexts across all steps. For the simplest correct implementation, we need to carefully track which keys correspond to which step.

**Key insight from CONTEXT.md:** `len(step_keys) == 2 * log2(target_degree)`. This means 2 * log_2(n) total RLev keys across all steps. This matches the VIA paper's claim of "2 log n key-switching operations." At each step of the cascade, there are exactly 2 key-switching operations (one per group in Conv_2 when m=current_rank/2... but only when we consider the per-step key count in the special case of the cascade where the group size varies).

**Reconciliation:** Looking at the cascade more carefully:
- Step 0: (n,1) -> (n/2,2): Conv_2 with d=2, m=n/2. But we have n masks grouped into 2 groups of n/2. Each group is embedded and key-switched. In the RLWE key-switch view: Insert creates an RLWE ciphertext of dimension n/2 * 2 = n (in R_{2,q}, but we need to think about this differently).

Actually, re-reading the VIA paper more carefully: The key point is that at each step of the cascade, exactly 2 key-switching operations are performed (one per group, regardless of group size). This is because the MLWE key switching via Insert + KeySwitch + Extract uses a single RLWE key-switch per group (in the appropriately enlarged ring).

So log_2(n) steps * 2 key-switches per step = 2 log_2(n) total key-switches, matching the CONTEXT.md validation.

### Pattern 4: Parallel to Phase 4's gen_rsk + ring_switch

**What:** Phase 4 established the pattern: generate key material (gen_rsk), then use it (ring_switch). Phase 6 follows the same pattern: gen_lwe_to_rlwe_key generates all step keys, lwe_to_rlwe consumes them.

```python
# Phase 4 pattern:
rsk = gen_rsk(sk1, sk2, sampler, n2, q, base, depth)
ct_switched = ring_switch(ct, rsk, base, depth)

# Phase 6 pattern (analogous):
lwe_key = gen_lwe_to_rlwe_key(sk_lwe, sk_rlwe, sampler, n, q, base, depth)
ct_rlwe = lwe_to_rlwe(ct_lwe, lwe_key, base, depth)
```

### Anti-Patterns to Avoid

- **Building a separate LWE type:** LWE ciphertexts ARE MLWECiphertext(degree=1). No separate type.
- **Modifying existing RLWECiphertext code:** Keep Phase 3-5 code untouched. Bridge via conversion helpers.
- **Using degree != power-of-2 anywhere:** Even degree=1 is valid (2^0). All intermediate dimensions are powers of 2.
- **Accumulating noise unnecessarily:** Each key-switch adds noise. Use appropriate gadget parameters (base=8, depth=6 works for n=64, q=65537 based on Phase 4 tests).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Ring embedding | Custom embedding for MLWE | `ring_ops.embed_at(elem, 0, d, target_n)` with slot=0 | Already correct, tested in Phase 2 |
| Key switching | Custom MLWE key switch | Compose `rlwe.key_switch` with Insert/Extract | Reuses verified Phase 3 code |
| RLev encryption | Custom gadget-scaled encryption | `rlwe.encrypt_rlev` | Already handles all gadget scaling |
| Gadget product | Custom decomposition product | `rlwe.gadget_product` | Verified in Phase 3 tests |
| Delta encoding/decoding | Custom scaling | `rlwe.encode` / `rlwe.decode` | Handles ceil(q/p) correctly |

**Key insight:** The MLWE operations are compositions of existing RLWE operations, not new cryptographic primitives. The challenge is correctly orchestrating the embedding + key-switch + extraction sequence at each cascade step.

## Common Pitfalls

### Pitfall 1: Wrong Embedding Slot
**What goes wrong:** Using embed_at with slot != 0 would embed into the wrong ring position.
**Why it happens:** The embed/embed_at API supports multiple slots, but MLWE embedding always uses slot 0 (iota_0).
**How to avoid:** Always call `embed_at(elem, slot=0, d=d, target_n=n*d)`.
**Warning signs:** Decrypt after embedding doesn't match iota_0(original_message).

### Pitfall 2: Mask Ordering in Conv_d Groups
**What goes wrong:** Masks split into wrong groups, causing key mismatch.
**Why it happens:** The masks of an (md,n)-MLWE must be partitioned into d consecutive groups of m.
**How to avoid:** Group i gets masks[m*i : m*(i+1)]. Verify group count matches key count.
**Warning signs:** Key-switch produces garbage because key encrypts wrong source key component.

### Pitfall 3: Noise Budget Exhaustion in Cascade
**What goes wrong:** After 2 log n key-switch operations, accumulated noise exceeds decryption budget.
**Why it happens:** Each key-switch adds gadget decomposition noise. With small q or aggressive gadget parameters, the budget runs out.
**How to avoid:** Use test parameters with sufficient budget: n=8 (only 6 key-switches), q=65537, p=16, base=8, depth=6. The VIA paper proves O(n log n) noise variance.
**Warning signs:** Final decrypt returns wrong plaintext; measure_noise shows high values.

### Pitfall 4: Key Generation Order Mismatch
**What goes wrong:** Step keys generated in wrong order relative to cascade consumption.
**Why it happens:** The cascade progresses (n,1) -> (n/2,2) -> ... -> (1,n), and each step needs keys for converting from the current step's embedded key to the next step's key.
**How to avoid:** Generate keys in cascade order. Step k converts from rank n/2^k to rank n/2^{k+1}, so the key at step k must encrypt the embedded components of the rank-n/2^k key under the rank-n/2^{k+1} key.
**Warning signs:** lwe_to_rlwe produces ciphertext that doesn't decrypt correctly.

### Pitfall 5: Degree-1 PolynomialRing Edge Cases
**What goes wrong:** PolynomialRing operations fail or produce unexpected results at degree=1.
**Why it happens:** Degree=1 means the polynomial has a single coefficient -- multiplication is just scalar multiplication in Z_q (since X^1 = -1 in R_{1,q}).
**How to avoid:** Verify PolynomialRing(degree=1) passes `_is_power_of_2(1)` check (it does: 1 & 0 == 0). Test scalar arithmetic at degree=1 explicitly.
**Warning signs:** encrypt_lwe fails at construction time.

### Pitfall 6: MLWE Key Switching Implementation
**What goes wrong:** The MLWE-to-MLWE conversion doesn't correctly key-switch between MLWE keys of different ranks.
**Why it happens:** MLWE key switching is more complex than RLWE key switching because it involves multiple key components.
**How to avoid:** Follow the VIA paper's decomposition: Insert (MLWE to RLWE) -> KeySwitch (RLWE to RLWE) -> Extract (RLWE to MLWE). This reduces MLWE key switching to a single RLWE key switch in a larger ring.
**Warning signs:** Intermediate ciphertexts after Conv_d don't decrypt correctly.

## Code Examples

### MLWECiphertext Type
```python
# Source: CONTEXT.md locked decisions
@dataclass(frozen=True)
class MLWECiphertext:
    """(m,n)-MLWE ciphertext: key in R_{n,q}^m, ciphertext in R_{n,q}^{m+1}.

    masks are (A_0, ..., A_{m-1}) and body is B = <A,S> + E + M.
    """
    masks: tuple[PolynomialRing, ...]
    body: PolynomialRing

    def __post_init__(self) -> None:
        if not self.masks:
            raise ValueError("masks must be non-empty")
        deg = self.body.degree
        mod = self.body.modulus
        for i, mask in enumerate(self.masks):
            if mask.degree != deg:
                raise ValueError(f"mask {i} degree {mask.degree} != body degree {deg}")
            if mask.modulus != mod:
                raise ValueError(f"mask {i} modulus {mask.modulus} != body modulus {mod}")

    @property
    def rank(self) -> int:
        return len(self.masks)

    @property
    def degree(self) -> int:
        return self.body.degree

    @property
    def modulus(self) -> int:
        return self.body.modulus
```

### LWEToRLWEKey Type
```python
# Source: CONTEXT.md locked decisions
import math

@dataclass(frozen=True)
class LWEToRLWEKey:
    """Key material for LWE-to-RLWE conversion.

    Contains 2 * log2(target_degree) RLev key-switching keys,
    consumed in order by the iterative cascade.
    """
    step_keys: tuple[RLevCiphertext, ...]
    target_degree: int

    def __post_init__(self) -> None:
        expected = 2 * int(math.log2(self.target_degree))
        if len(self.step_keys) != expected:
            raise ValueError(
                f"Expected {expected} step keys for target_degree={self.target_degree}, "
                f"got {len(self.step_keys)}"
            )
```

### MLWE Embedding
```python
# Source: VIA Section 4.1 (2025-2074-3.pdf, page 11)
def embed_mlwe(ct: MLWECiphertext, d: int) -> MLWECiphertext:
    """Embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding iota_0.

    Applies embed_at(slot=0) to each mask and the body,
    producing a ciphertext in R_{nd,q}^{m+1}.

    Args:
        ct: Input (m,n)-MLWE ciphertext.
        d: Embedding factor (dimension multiplier).

    Returns:
        (m,nd)-MLWE ciphertext with embedded components.
    """
    n = ct.degree
    nd = n * d
    embedded_masks = tuple(
        embed_at(mask, 0, d, nd) for mask in ct.masks
    )
    embedded_body = embed_at(ct.body, 0, d, nd)
    return MLWECiphertext(masks=embedded_masks, body=embedded_body)
```

### Type Conversion Helpers
```python
# Source: CONTEXT.md locked decisions
def rlwe_to_mlwe(ct: RLWECiphertext) -> MLWECiphertext:
    """Convert RLWE ciphertext to rank-1 MLWE."""
    return MLWECiphertext(masks=(ct.mask,), body=ct.body)

def mlwe_to_rlwe(ct: MLWECiphertext) -> RLWECiphertext:
    """Convert rank-1 MLWE to RLWE. Asserts rank == 1."""
    if ct.rank != 1:
        raise ValueError(f"Cannot convert rank-{ct.rank} MLWE to RLWE; rank must be 1")
    return RLWECiphertext(mask=ct.masks[0], body=ct.body)
```

### LWE Encrypt/Decrypt Helpers
```python
# Source: Claude's discretion -- map SecretKey coefficients to degree-1 polynomials
def encrypt_lwe(
    message: int,
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    q: int,
    p: int,
) -> MLWECiphertext:
    """Encrypt a scalar message as an (n,1)-MLWE (LWE) ciphertext.

    The secret key S in R_{n,q} has coefficients (s_0, ..., s_{n-1}).
    The LWE secret key is the vector of these coefficients, each
    wrapped as a degree-1 PolynomialRing.

    The LWE ciphertext is (a_0, ..., a_{n-1}, b) where:
    - a_i are uniform in R_{1,q} (degree-1 polynomials = scalars)
    - b = sum(a_i * s_i) + e + Delta * message

    Args:
        message: Plaintext scalar in [0, p).
        secret_key: RLWE secret key whose coefficients become LWE key.
        sampler: Deterministic sampler.
        q: Ciphertext modulus.
        p: Plaintext modulus.

    Returns:
        (n,1)-MLWE ciphertext encrypting message.
    """
    n = secret_key.poly.degree
    delta = -(-q // p)  # ceil(q/p)

    # Sample uniform masks (each degree-1)
    masks = []
    for _ in range(n):
        a_val = sampler.randbelow(q)
        masks.append(PolynomialRing.from_coefficients([a_val], 1, q))

    # Compute body = sum(a_i * s_i) + e + Delta*m
    # Each s_i is a coefficient of the secret key polynomial
    sk_coeffs = secret_key.poly.coefficients
    body_val = 0
    for i in range(n):
        body_val = (body_val + masks[i].coefficients[0] * sk_coeffs[i]) % q

    # Add error
    e = sampler.ternary_poly(1)[0]
    body_val = (body_val + e + delta * message) % q

    body = PolynomialRing.from_coefficients([body_val], 1, q)
    return MLWECiphertext(masks=tuple(masks), body=body)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Direct RLWE encryption of constants | LWE-to-RLWE conversion via MLWE cascade | VIA paper 2025 | Logarithmic public parameters, O(n log n) noise |
| Cubic noise growth LWE-to-RLWE [ref 28 in VIA] | Iterative Conv_2 cascade | VIA paper 2025 | O(n log n) vs O(n^3) noise variance |
| Single RLWE key-switch for dim conversion | MLWE key-switch via Insert+KeySwitch+Extract | VIA paper 2025 | Generalizes to MLWE of any rank |

**Key insight from VIA paper:** The conversion requires 2 log n key-switching keys (logarithmic in polynomial degree) and incurs O(n log n) noise variance. This is critical for PIR query compression in Phase 7.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (configured in pyproject.toml) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `python -m pytest tests/primitives/test_mlwe.py -x -q` |
| Full suite command | `python -m pytest tests/ -x -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CONV-01 | MLWECiphertext construction, validation, properties | unit | `python -m pytest tests/primitives/test_mlwe.py::TestMLWECiphertextType -x` | Wave 0 |
| CONV-01 | LWEToRLWEKey construction, validation | unit | `python -m pytest tests/primitives/test_mlwe.py::TestLWEToRLWEKeyType -x` | Wave 0 |
| CONV-02 | embed_mlwe preserves message under embedded key | unit | `python -m pytest tests/primitives/test_mlwe.py::TestEmbedMLWE -x` | Wave 0 |
| CONV-03 | conv_d converts (2m,n) to (m,2n) correctly | unit | `python -m pytest tests/primitives/test_mlwe.py::TestConvD -x` | Wave 0 |
| CONV-04 | lwe_to_rlwe full cascade encrypt-decrypt roundtrip | unit | `python -m pytest tests/primitives/test_mlwe.py::TestLWEToRLWE -x` | Wave 0 |
| TEST-04 | All conversion tests pass | integration | `python -m pytest tests/primitives/test_mlwe.py -x -q` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python -m pytest tests/primitives/test_mlwe.py -x -q`
- **Per wave merge:** `python -m pytest tests/ -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_mlwe.py` -- covers CONV-01 through CONV-04 and TEST-04
- [ ] No framework install needed -- pytest already configured

## Open Questions

1. **MLWE Key Switching Implementation Detail**
   - What we know: VIA paper describes Insert + KeySwitch + Extract composition. The existing `key_switch` function works for RLWE.
   - What's unclear: The exact implementation of Insert (MLWE-to-RLWE insertion) and Extract (RLWE-to-MLWE extraction) for the reference spec. The paper defines Insert(c) = (iota^{n->nm}(A_0, A_{m-1}X^{-1}, ..., A_1X^{-1}), iota_0^{n->nm}(B)) which involves negative-power monomials.
   - Recommendation: Implement Insert and Extract as helper functions. For Insert, the mask construction uses A_0 at slot 0, and A_i * X^{-1} (i.e., multiplied by the inverse monomial in the negacyclic ring) packed via embedding. The key-switch then operates in R_{nm,q}. Extract uses the projection (pi) operations from ring_ops. This is the approach the VIA paper prescribes and keeps the implementation clean. Alternatively, for the special case of Conv_2 in the cascade, the composition can be simplified since d is always 2.

2. **Test Parameter Selection for Full Cascade**
   - What we know: Phase 4 uses n=64, q=65537, p=16, base=8, depth=6 successfully for ring switching. The cascade has 2*log_2(n) key-switches, so n=8 gives 6 switches, n=16 gives 8 switches.
   - What's unclear: Whether n=8 with q=65537 provides enough noise budget for the full cascade.
   - Recommendation: Start with n=8 (small, fast, only 6 key-switches). If noise is tight, use n=4 (only 4 key-switches) or increase q. The VIA paper proves O(n log n) noise, so small n with large q/p ratio should work.

3. **gen_lwe_to_rlwe_key Secret Key Relationship**
   - What we know: At each cascade step, the key changes. The LWE key is (s_0, ..., s_{n-1}) as degree-1 polynomials. After the first Conv_2, the key becomes (iota_0(s_0, s_1), iota_0(s_2, s_3), ...) as degree-2 polynomials, grouped by the embedding.
   - What's unclear: Whether the target key at each intermediate step is deterministically derived from the original RLWE secret key, or if intermediate keys are independently sampled.
   - Recommendation: The target key at the final step is the RLWE key S. Intermediate keys are derived: the key at step k is pi^{n->n/2^k}(S), i.e., the projection of the RLWE key into the intermediate ring. This ensures the cascade terminates with a ciphertext decryptable under S. This is consistent with the VIA paper's remark that "if the secret key of the intermediate (k, n/k)-MLWE is selected as pi^{n->n/k}(S_1), the public parameter becomes part of the LWE-to-RLWE conversion's public parameters."

## Sources

### Primary (HIGH confidence)
- VIA paper (2025-2074-3.pdf) - Section 4.1: LWE-to-RLWE conversion algorithm, MLWE assumption, MLWE encryption, MLWE embedding, Conv_d, noise analysis (Lemmas 4.1, 4.2)
- VIA paper (2025-2074-3.pdf) - Section 4.1 Figure 5: Visual illustration of LWE-to-RLWE cascade for n=8
- Respire paper (2024-1165-3.pdf) - Section 3, Appendix A: Ring embedding/projection definitions and properties used by MLWE embedding
- Existing codebase: `pir/primitives/ciphertext.py`, `ring_ops.py`, `rlwe.py`, `ring_switch.py` - verified working implementations

### Secondary (MEDIUM confidence)
- VIA paper (2025-2074-3.pdf) - Section 4.4, Figures 6 and 8: VIA-C protocol construction showing how LWE-to-RLWE is consumed in QueryDecomp
- CONTEXT.md decisions - User-locked design choices for types and module layout

### Tertiary (LOW confidence)
- Intermediate key derivation strategy (pi^{n->n/k}(S)) -- inferred from VIA paper remark on page 15, needs validation during implementation

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - all dependencies are existing project modules, thoroughly tested
- Architecture: HIGH - algorithm directly from VIA paper with clear pseudocode and proofs
- Pitfalls: HIGH - identified from paper analysis and codebase knowledge
- Implementation details (key switching composition): MEDIUM - paper describes the approach but reference spec may need adaptation for clarity over efficiency
- Test parameters: MEDIUM - extrapolated from Phase 4 parameters, may need tuning

**Research date:** 2026-03-09
**Valid until:** 2026-04-09 (stable -- based on published cryptographic constructions)
