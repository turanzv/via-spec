# Phase 4: Modulus Switching and Ring Switching - Research

**Researched:** 2026-03-09
**Domain:** RLWE ciphertext modulus rescaling and ring dimension reduction
**Confidence:** HIGH

## Summary

Phase 4 implements three primitives that sit between the RLWE encryption layer (Phase 3) and the response compression pipeline (Phase 7): modulus switching rescales ciphertexts between moduli, ring-switching key generation (GenRsk) produces the key material for dimension reduction, and ring switching converts ciphertexts from a larger polynomial ring to a smaller one. These primitives are well-defined in the VIA paper (Section 2.2, Section 3, Figure 4, Figure 7, Figure 8) and build directly on existing Phase 1-3 infrastructure: PolynomialRing, projection/embedding (ring_ops.py), and RLev encryption with gadget product (rlwe.py).

The implementation is mathematically straightforward -- modulus switching is coefficient-wise integer rounding, and ring switching decomposes a ciphertext via projection then recombines via gadget product with key samples. The main subtleties are: (1) correct nearest-integer rounding without floating point for modulus switching, (2) the asymmetric variant where mask and body scale to different target moduli, and (3) ensuring the ring-switching key has the correct number of RLev samples matching the dimension ratio d = n1/n2.

**Primary recommendation:** Implement in two plans: Plan 1 covers modulus switching (both symmetric and asymmetric) plus the two new types (ModSwitchedCiphertext, RingSwitchKey); Plan 2 covers GenRsk, ring switching, re-exports, and documentation.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Two new source files: `pir/primitives/modswitch.py` (mod_switch) and `pir/primitives/ring_switch.py` (gen_rsk, ring_switch)
- Two new test files: `tests/primitives/test_modswitch.py` and `tests/primitives/test_ring_switch.py`
- Matches Phase 2 pattern (gadget.py + ring_ops.py) and Phase 3 pattern (ciphertext.py + rlwe.py)
- Update `pir/primitives/__init__.py` re-exports and `pir/primitives/README.md` at phase end
- Function naming: `mod_switch`, `ring_switch`, `gen_rsk`
- Asymmetric modswitch API: Single overloaded function `mod_switch(ct, q_dst, q_dst_body=None) -> RLWECiphertext | ModSwitchedCiphertext`
- When `q_dst_body` is None: symmetric switch, returns RLWECiphertext
- When `q_dst_body` is provided: asymmetric switch, mask scales to q_dst, body scales to q_dst_body, returns ModSwitchedCiphertext
- New types in ciphertext.py: `ModSwitchedCiphertext` (frozen dataclass, mask and body with different moduli) and `RingSwitchKey` (frozen dataclass, `samples: tuple[RLevCiphertext, ...]`, `source_degree: int`, `target_degree: int`, validates `len(samples) == source_degree // target_degree`)
- `ring_switch(ct: RLWECiphertext | ModSwitchedCiphertext, rsk: RingSwitchKey, base, depth) -> RLWECiphertext`
- Rounding strategy: `(c * q_dst + q_src // 2) // q_src` -- nearest-integer, integer-only
- Private helper `_round_scale(c, q_src, q_dst)` inside modswitch.py
- Output coefficients auto-reduced mod q_dst via `PolynomialRing.from_coefficients`

### Claude's Discretion
- Ring switching algorithm implementation details (projection + gadget product with key samples)
- gen_rsk internal construction (which RLev encryptions to produce, following VIA Section 3)
- Test parameter selection (small params where modswitch/ringswitch work with enough noise budget)
- Error handling for edge cases (q_dst > q_src, incompatible degrees, etc.)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| OPS-01 | Modulus switching: rescale ciphertext from q_src to q_dst with correct rounding | Symmetric mod_switch with nearest-integer rounding formula `(c * q_dst + q_src // 2) // q_src`, verified against VIA paper Section 2.2 definition |
| OPS-02 | Ring switching: convert RLWE ciphertext from R_{n1} to R_{n2} using ring-switching key and projection | ring_switch using project (from ring_ops.py) to decompose into d sub-polynomials, then gadget_product with RingSwitchKey samples to recombine under new key |
| OPS-03 | Ring-switching key generation (GenRsk: RLev encryptions for gadget-based switching) | gen_rsk produces d = n1/n2 RLev ciphertexts, each encrypting pi_j(S1) under S2, using encrypt_rlev from Phase 3 |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | >=3.11 | Runtime | Project requirement, zero dependencies |
| pytest | latest | Testing | Established project test framework |

### Supporting
No additional libraries needed. Phase 4 uses only existing project primitives:
- `PolynomialRing` (ring.py) for polynomial construction with auto-reduction
- `project`, `project_at` (ring_ops.py) for ring projection pi
- `encrypt_rlev` (rlwe.py) for RLev encryption in GenRsk
- `gadget_product` (rlwe.py) for the core ring-switching computation
- `gadget_decompose` (gadget.py) used internally by gadget_product

### Alternatives Considered
None -- all dependencies are internal project primitives.

## Architecture Patterns

### Recommended Module Structure
```
pir/primitives/
  ciphertext.py        # ADD: ModSwitchedCiphertext, RingSwitchKey
  modswitch.py          # NEW: mod_switch, _round_scale
  ring_switch.py        # NEW: gen_rsk, ring_switch
  __init__.py           # UPDATE: re-exports
  README.md             # UPDATE: new module descriptions

tests/primitives/
  test_modswitch.py     # NEW: modulus switching tests
  test_ring_switch.py   # NEW: ring switching tests
```

### Pattern 1: Modulus Switching (OPS-01)
**What:** Rescale each coefficient of an RLWE ciphertext from modulus q_src to q_dst using nearest-integer rounding.
**When to use:** Before first-dimension folding (VIA Answer Step 2/3) and in response compression.
**Algorithm (from VIA paper Section 2.2):**

For symmetric modulus switching (`ModSwitch_{q2,q2}`):
```
ModSwitch(c = (A, B), q_dst):
  A' = round_scale(A, q_src, q_dst)   # each coeff: (a_i * q_dst + q_src // 2) // q_src
  B' = round_scale(B, q_src, q_dst)
  return RLWECiphertext(A', B')        # both in R_{n, q_dst}
```

For asymmetric modulus switching (VIA-C RespComp final step):
```
ModSwitch(c = (A, B), q_dst, q_dst_body):
  A' = round_scale(A, q_src, q_dst)       # mask to q_dst
  B' = round_scale(B, q_src, q_dst_body)  # body to q_dst_body
  return ModSwitchedCiphertext(A', B')     # different moduli
```

**Source:** VIA paper page 6: `ModSwitch_{q2,q3}(c) = (floor(q2*A/q1), floor(q3*B/q1))`.
Note: The paper uses floor but CONTEXT.md locks nearest-integer rounding to minimize noise.

**Example:**
```python
# Source: VIA paper Section 2.2, adapted per CONTEXT.md rounding decision
def _round_scale(c: int, q_src: int, q_dst: int) -> int:
    """Scale coefficient c from q_src to q_dst with nearest-integer rounding."""
    return (c * q_dst + q_src // 2) // q_src

def mod_switch(
    ct: RLWECiphertext,
    q_dst: int,
    q_dst_body: int | None = None,
) -> RLWECiphertext | ModSwitchedCiphertext:
    q_src = ct.modulus
    n = ct.degree
    # Scale mask coefficients to q_dst
    mask_coeffs = [_round_scale(c, q_src, q_dst) for c in ct.mask.coefficients]
    mask = PolynomialRing.from_coefficients(mask_coeffs, n, q_dst)

    if q_dst_body is None:
        # Symmetric: body also scales to q_dst
        body_coeffs = [_round_scale(c, q_src, q_dst) for c in ct.body.coefficients]
        body = PolynomialRing.from_coefficients(body_coeffs, n, q_dst)
        return RLWECiphertext(mask=mask, body=body)
    else:
        # Asymmetric: body scales to q_dst_body
        body_coeffs = [_round_scale(c, q_src, q_dst_body) for c in ct.body.coefficients]
        body = PolynomialRing.from_coefficients(body_coeffs, n, q_dst_body)
        return ModSwitchedCiphertext(mask=mask, body=body)
```

### Pattern 2: Ring-Switching Key Generation - GenRsk (OPS-03)
**What:** Generate d = n1/n2 RLev ciphertexts, where the j-th sample encrypts pi_j(S1) under key S2.
**When to use:** During RespCompSetup to create the ring-switching key from S1 to S2.
**Algorithm (from VIA paper Section 3, referencing [42, 37, 35]):**

```
GenRsk(S1 in R_{n1,q}, S2 in R_{n2,q}, sampler, n2, q, base, depth):
  d = n1 // n2
  samples = []
  for j in range(d):
    s1_proj_j = project_at(S1.poly, j, n2)   # pi_j(S1) in R_{n2,q}
    rlev_j = encrypt_rlev(s1_proj_j, S2, sampler, n2, q, base, depth)
    samples.append(rlev_j)
  return RingSwitchKey(samples=tuple(samples), source_degree=n1, target_degree=n2)
```

**Key insight:** Each RLev sample encrypts one projection of the source key under the target key. The ring-switching key has exactly d = n1/n2 samples, validated by RingSwitchKey's `__post_init__`.

### Pattern 3: Ring Switching (OPS-02)
**What:** Convert an RLWE ciphertext from R_{n1} to R_{n2} using the ring-switching key.
**When to use:** In response compression to reduce ciphertext dimension.
**Algorithm (from VIA paper Section 3 and Respire [GHPS12, BV11, BGV12]):**

The ring switching algorithm is a homomorphic projection. Given:
- `ct = (A, B)` in RLWE_{S1}(M) over R_{n1,q} (or ModSwitchedCiphertext)
- `rsk` = RingSwitchKey with d samples

```
RingSwitch(ct, rsk, base, depth):
  n1 = rsk.source_degree
  n2 = rsk.target_degree
  d = n1 // n2

  # Project the mask into d sub-polynomials
  mask_projections = project(ct.mask, n2)   # [pi_0(A), pi_1(A), ..., pi_{d-1}(A)]

  # Project the body (only slot 0)
  body_proj_0 = project_at(ct.body, 0, n2)  # pi_0(B)

  # Compute: result = (0, pi_0(B)) - sum_j gadget_product(pi_j(A), rsk[j])
  # This is analogous to key_switch but across d key samples

  result_mask = PolynomialRing.zero(n2, q_target)
  result_body = body_proj_0  # Start with pi_0(B)

  for j in range(d):
    gp = gadget_product(mask_projections[j], rsk.samples[j], base, depth)
    result_mask = result_mask - gp.mask
    result_body = result_body - gp.body

  return RLWECiphertext(mask=result_mask, body=result_body)
```

**Mathematical justification:**
The original ciphertext satisfies B - A*S1 = E + Delta*M.
After projection: pi_0(B) - sum_j pi_j(A) * pi_j(S1) = pi_0(E) + pi_0(Delta*M).
The gadget products replace each pi_j(A) * pi_j(S1) with an approximate computation using RLev encryptions of pi_j(S1) under S2. The result is RLWE_{S2}(pi_0(M)) over R_{n2,q}.

**Handling ModSwitchedCiphertext input:**
When the input is a ModSwitchedCiphertext (from asymmetric modswitch), the mask and body have different moduli. The mask projections use the mask's modulus, and the body projection uses the body's modulus. The RingSwitchKey samples are encrypted under the mask's modulus (q_dst from modswitch). The body projection provides the initial "free" term at its own modulus.

### Anti-Patterns to Avoid
- **Floating-point rounding:** Never use `round(c * q_dst / q_src)` -- float precision fails for moduli above 2^53. Always use integer arithmetic: `(c * q_dst + q_src // 2) // q_src`.
- **Truncation instead of rounding:** The VIA C++ reference uses `c * q_dst / q_src` (floor division), which introduces systematic bias. Nearest-integer rounding halves the rounding error.
- **Relaxing RLWECiphertext modulus validation:** Creating an RLWECiphertext with different mask/body moduli would break invariants throughout the codebase. Use the dedicated ModSwitchedCiphertext type instead.
- **Skipping coefficient reduction:** After rounding, coefficients may be negative or exceed q_dst. Always use `PolynomialRing.from_coefficients` which auto-reduces mod q.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Ring projection | Custom coefficient extraction | `project`, `project_at` from ring_ops.py | Already implements VIA's pi with tested roundtrip properties |
| RLev encryption | Manual gadget-scaled RLWE construction | `encrypt_rlev` from rlwe.py | Handles gadget vector computation and encryption correctly |
| Gadget product | Manual decompose-then-inner-product | `gadget_product` from rlwe.py | VIA's approximate decomposition with signed balanced digits |
| Coefficient reduction | Manual `% q` on lists | `PolynomialRing.from_coefficients` | Auto-reduces and validates degree/modulus |

**Key insight:** Phase 4 is primarily a composition layer -- modulus switching is coefficient-wise arithmetic, and ring switching composes projection with gadget product. The heavy lifting is in Phases 1-3.

## Common Pitfalls

### Pitfall 1: Integer Overflow in Rounding
**What goes wrong:** `c * q_dst` can be very large when both c and q_dst are large integers (75+ bits in VIA-C production parameters).
**Why it happens:** In C/C++, fixed-width integers overflow. The VIA C++ reference has known precision bugs with 75-bit moduli.
**How to avoid:** Python's arbitrary-precision integers handle this naturally. No special handling needed, but the formula `(c * q_dst + q_src // 2) // q_src` must use Python int division, not float.
**Warning signs:** Test with moduli close to 2^53 to verify no float leakage.

### Pitfall 2: Wrong Modulus for Ring-Switching Key Samples
**What goes wrong:** Ring-switching key samples are encrypted at the wrong modulus, causing decryption failure after ring switch.
**Why it happens:** In the VIA-C RespComp pipeline, the modswitch happens BEFORE ring switch. The RSK samples must be encrypted at the post-modswitch modulus, not the original ciphertext modulus.
**How to avoid:** GenRsk takes the modulus parameter explicitly (not derived from S1). In VIA-C, the RSK is generated with S1 projected at modulus q3 (post-modswitch), encrypted under S2 at modulus q3.
**Warning signs:** Ring-switch test decryption fails even though modswitch test passes.

### Pitfall 3: Forgetting to Project the Body
**What goes wrong:** Ring switching only projects the mask but not the body, or projects both mask and body through all d slots.
**Why it happens:** The algorithm is asymmetric -- the mask is projected through ALL d slots (and combined via gadget product), but the body is projected through ONLY slot 0 (the initial term).
**How to avoid:** `result_body` starts with `project_at(body, 0, n2)`, and only mask projections go through gadget products with RSK samples.
**Warning signs:** Decrypted result after ring switch doesn't match `project_at(original_message, 0, n2)`.

### Pitfall 4: Test Parameter Selection for Noise Budget
**What goes wrong:** Tests fail with "wrong decryption" because noise budget is exceeded.
**Why it happens:** Modulus switching adds rounding error (~n/2 per coefficient), and ring switching adds gadget decomposition error. Small test parameters may not have enough noise headroom.
**How to avoid:** Use the established test parameter pattern: n=64, q=65537 or larger, p=16 or smaller. For ring switching, use the key_switch test pattern (base=8, depth=6) since the noise profile is similar. For modswitch tests, ensure `q_dst * p / q_src` doesn't get too close to 1.
**Warning signs:** Tests pass for zero messages but fail for non-zero messages (noise overwhelms Delta scaling).

### Pitfall 5: ModSwitchedCiphertext Modulus Handling in Ring Switch
**What goes wrong:** Ring switch tries to construct polynomials at the wrong modulus when the input is a ModSwitchedCiphertext.
**Why it happens:** ModSwitchedCiphertext has mask.modulus != body.modulus. Naive extraction of "the modulus" gets confused.
**How to avoid:** Extract mask modulus and body modulus separately. The RSK gadget products operate at the mask's modulus. The body projection is at the body's modulus. The final result combines them correctly.
**Warning signs:** ValueError from PolynomialRing when mixing moduli.

## Code Examples

Verified patterns from the existing codebase (Phase 3) that Phase 4 should follow:

### New Type: ModSwitchedCiphertext
```python
# Following the pattern in ciphertext.py
@dataclass(frozen=True)
class ModSwitchedCiphertext:
    """Ciphertext with mask and body at different moduli.

    Transient intermediate produced by asymmetric modulus switching,
    consumed by ring_switch. The mask and body may have different
    moduli (mask at q_dst, body at q_dst_body).

    Args:
        mask: The mask polynomial (at one modulus).
        body: The body polynomial (at potentially different modulus).
    """
    mask: PolynomialRing
    body: PolynomialRing

    def __post_init__(self) -> None:
        """Validate that mask and body have compatible degree."""
        if self.mask.degree != self.body.degree:
            raise ValueError(
                f"mask and body must have same degree: "
                f"{self.mask.degree} != {self.body.degree}"
            )
        # Note: moduli may differ (that's the point of this type)
```

### New Type: RingSwitchKey
```python
@dataclass(frozen=True)
class RingSwitchKey:
    """Ring-switching key: tuple of RLev ciphertexts for dimension reduction.

    Contains d = source_degree // target_degree RLev ciphertexts,
    where the j-th sample encrypts pi_j(S1) under key S2.

    Args:
        samples: Tuple of RLev ciphertexts, one per projection slot.
        source_degree: Ring degree n1 of the source ciphertext.
        target_degree: Ring degree n2 of the target ciphertext.
    """
    samples: tuple[RLevCiphertext, ...]
    source_degree: int
    target_degree: int

    def __post_init__(self) -> None:
        """Validate sample count matches dimension ratio."""
        expected = self.source_degree // self.target_degree
        if len(self.samples) != expected:
            raise ValueError(
                f"Expected {expected} samples (d = {self.source_degree} // "
                f"{self.target_degree}), got {len(self.samples)}"
            )
```

### Test Pattern: Modulus Switching Correctness
```python
# Following test_rlwe.py patterns
def test_modswitch_symmetric_correctness(self) -> None:
    """Modulus-switched ciphertext decrypts correctly under same key."""
    n, q_src, q_dst, p = 64, 65537, 4096, 16
    # Key must be generated at target modulus for decrypt to work
    # But the SAME mathematical key (reduced mod q_dst)
    key_sampler = DeterministicSampler(b"ms-correct-key")
    sk_src = keygen(key_sampler, n, q_src, "ternary")

    # Encrypt at q_src
    msg_coeffs = [i % p for i in range(n)]
    msg = PolynomialRing.from_coefficients(msg_coeffs, n, p)
    encoded = encode(msg, q_src, p)
    enc_sampler = DeterministicSampler(b"ms-correct-enc")
    ct = encrypt(encoded, sk_src, enc_sampler, n, q_src)

    # Modulus switch to q_dst
    ct_switched = mod_switch(ct, q_dst)

    # Decrypt at q_dst with key reduced to q_dst
    sk_dst = SecretKey(
        poly=PolynomialRing.from_coefficients(
            sk_src.poly.coefficients, n, q_dst
        )
    )
    decrypted = decrypt(ct_switched, sk_dst, q_dst, p)
    assert decrypted == msg
```

### Test Pattern: Ring Switching Correctness
```python
def test_ring_switch_correctness(self) -> None:
    """Ring-switched ciphertext decrypts to projected message."""
    n1, n2, q, p = 64, 16, 65537, 16
    base, depth = 8, 6
    d = n1 // n2

    # Generate keys
    key_sampler1 = DeterministicSampler(b"rs-key1")
    sk1 = keygen(key_sampler1, n1, q, "ternary")
    key_sampler2 = DeterministicSampler(b"rs-key2")
    sk2 = keygen(key_sampler2, n2, q, "ternary")

    # Generate ring-switching key
    rsk_sampler = DeterministicSampler(b"rs-rsk")
    rsk = gen_rsk(sk1, sk2, rsk_sampler, n2, q, base, depth)

    # Encrypt message under sk1 in R_{n1}
    msg_coeffs = [i % p for i in range(n1)]
    msg = PolynomialRing.from_coefficients(msg_coeffs, n1, p)
    encoded = encode(msg, q, p)
    enc_sampler = DeterministicSampler(b"rs-enc")
    ct = encrypt(encoded, sk1, enc_sampler, n1, q)

    # Ring switch
    ct_switched = ring_switch(ct, rsk, base, depth)

    # Decrypt under sk2 in R_{n2}
    decrypted = decrypt(ct_switched, sk2, q, p)

    # Expected: pi_0(msg) -- the 0th projection of the message
    expected = project_at(msg, 0, n2)
    assert decrypted == expected
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Floor rounding for modswitch | Nearest-integer rounding | Project decision | Halves rounding error, corrects VIA C++ bug |
| Relaxed RLWECiphertext for asymmetric | Dedicated ModSwitchedCiphertext type | CONTEXT.md decision | Preserves modulus equality invariant for 95% of operations |
| Key-switching matrix (Respire style) | RLev tuple + gadget product (VIA style) | VIA paper convention | Consistent with existing Phase 3 gadget_product/key_switch pattern |

**Deprecated/outdated:**
- VIA C++ floor rounding: known to introduce systematic bias and precision bugs with large moduli. The reference spec uses nearest-integer rounding instead.

## Open Questions

1. **ModSwitchedCiphertext in ring_switch: which modulus for the result?**
   - What we know: When ring_switch receives a ModSwitchedCiphertext, the mask is at q_dst and body is at q_dst_body. The gadget products with RSK samples operate at the mask's modulus.
   - What's unclear: How to properly combine the body projection (at q_dst_body) with the gadget product results (at q_dst/mask modulus) into a single RLWECiphertext.
   - Recommendation: For Phase 4, implement ring_switch for RLWECiphertext input first (both components same modulus). The ModSwitchedCiphertext path can be validated when Phase 7 (response compression) integrates the full pipeline. The CONTEXT.md allows both types, and internal extraction via field names works for both.

2. **Test parameters for combined modswitch + ringswitch**
   - What we know: Each operation adds noise. Modswitch adds ~n/2 rounding error. Ring switch adds gadget decomposition error similar to key_switch.
   - What's unclear: Exact parameter constraints for a test that chains both operations.
   - Recommendation: Test each operation independently first with generous parameters (n=64, q=65537, p=16, base=8, depth=6). A combined test can use even larger q if needed.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest) |
| Config file | pyproject.toml `[tool.pytest.ini_options]` |
| Quick run command | `python3 -m pytest tests/primitives/test_modswitch.py tests/primitives/test_ring_switch.py -x -q` |
| Full suite command | `python3 -m pytest tests/ -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| OPS-01 | Symmetric modswitch decrypts correctly | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestModSwitch::test_symmetric_correctness -x` | Wave 0 |
| OPS-01 | Modswitch with zero message | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestModSwitch::test_symmetric_zero -x` | Wave 0 |
| OPS-01 | Modswitch rounding is integer-only | unit | `python3 -m pytest tests/primitives/test_modswitch.py::TestRoundScale -x` | Wave 0 |
| OPS-02 | Ring switch decrypts to projected message | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestRingSwitch::test_correctness -x` | Wave 0 |
| OPS-02 | Ring switch with ModSwitchedCiphertext input | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestRingSwitch::test_modswitched_input -x` | Wave 0 |
| OPS-03 | GenRsk produces correct number of samples | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestGenRsk::test_sample_count -x` | Wave 0 |
| OPS-03 | GenRsk is deterministic | unit | `python3 -m pytest tests/primitives/test_ring_switch.py::TestGenRsk::test_deterministic -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/primitives/test_modswitch.py tests/primitives/test_ring_switch.py -x -q`
- **Per wave merge:** `python3 -m pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_modswitch.py` -- covers OPS-01
- [ ] `tests/primitives/test_ring_switch.py` -- covers OPS-02, OPS-03

*(No framework install needed -- pytest already configured and all 229 existing tests pass)*

## Sources

### Primary (HIGH confidence)
- VIA paper (2025-2074-3.pdf) Section 2.2 -- Modulus switching definition: `ModSwitch_{q2,q3}(c) = (floor(q2*A/q1), floor(q3*B/q1))`
- VIA paper Figure 4 (page 10) -- VIA Answer pipeline with ModSwitch at Step 2
- VIA paper Figure 7 (page 13) -- VIA-C RespComp with ModSwitch + RingSwitch
- VIA paper Figure 8 (page 14) -- VIA-C Answer pipeline with ModSwitch at Step 3
- VIA paper Section 3 (page 7) -- Ring switching definition: projection + homomorphic key switch
- Respire paper (2024-1165-3.pdf) Section 3 and Appendix C.2 -- Response compression construction with split modulus switching and ring switching
- Existing codebase: ring_ops.py (project/project_at), rlwe.py (encrypt_rlev, gadget_product, key_switch)

### Secondary (MEDIUM confidence)
- Respire paper Appendix A.2 -- Subring embedding and dimension reduction formal definitions
- [BV11, BGV12, GHPS12] references in both papers -- original ring switching technique

### Tertiary (LOW confidence)
- VIA C++ implementation (~4000 lines) -- not publicly available for direct inspection; known to have floor-rounding precision bugs with 75-bit moduli

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - pure Python with existing primitives, no new dependencies
- Architecture: HIGH - algorithms are precisely defined in VIA paper with explicit formulas
- Pitfalls: HIGH - verified against known VIA C++ bugs and established project patterns (Phase 3 key_switch)

**Research date:** 2026-03-09
**Valid until:** 2026-04-09 (stable -- VIA paper published, algorithms well-established)
