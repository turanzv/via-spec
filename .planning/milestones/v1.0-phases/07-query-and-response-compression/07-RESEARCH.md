# Phase 7: Query and Response Compression - Research

**Researched:** 2026-03-10
**Domain:** VIA-C query compression (LWE-based) and response compression (ModSwitch + RingSwitch)
**Confidence:** HIGH

## Summary

Phase 7 implements the VIA-C query compression and response compression algorithms (VIA paper Figures 6-8, Sections 4.2-4.4). Query compression converts a database index into O(log N) LWE ciphertexts on the client side, and query decompression on the server recovers RGSW ciphertexts via the LWE-to-RLWE and RLWE-to-RGSW cascades from Phases 5-6. Response compression reduces the server's answer ciphertext via asymmetric modulus switching followed by ring switching, and the client recovers the plaintext from the compressed answer.

All building blocks are already implemented and tested: `encrypt_lwe` (Phase 6), `lwe_to_rlwe` + `gen_lwe_to_rlwe_key` (Phase 6), `rlwe_to_rgsw` (Phase 5), `mod_switch` (Phase 4), `ring_switch` + `gen_rsk` (Phase 4), and `decrypt` (Phase 3). Phase 7's functions are composition layers -- they orchestrate existing primitives into the paper's named algorithms for traceability. The two new frozen dataclasses (`QueryCompressionKey`, `DecompressedQuery`) provide clean API boundaries for Phase 8.

**Primary recommendation:** Implement query compression first (types + query_comp.py + tests) as it is more algorithmically involved, then response compression (resp_comp.py + tests + re-exports) as thin wrappers. Use small test parameters (n=8, q=65537) where the full LWE-to-RLWE-to-RGSW cascade works within noise budget.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Two source files: `pir/primitives/query_comp.py` (query_comp_setup, query_comp, query_decomp, decompose_index) and `pir/primitives/resp_comp.py` (resp_comp_setup, resp_comp, resp_comp_recover)
- Two test files: `tests/primitives/test_query_comp.py` and `tests/primitives/test_resp_comp.py`
- Two plans: 07-01 for query compression (types + query_comp.py + tests), 07-02 for response compression (resp_comp.py + tests + re-exports + README)
- New types in `pir/primitives/ciphertext.py` alongside existing types
- Snake case throughout: `query_comp_setup`, `query_comp`, `query_decomp`, `decompose_index`, `resp_comp_setup`, `resp_comp`, `resp_comp_recover`
- `QueryCompressionKey`: frozen dataclass bundling `lwe_to_rlwe_key: LWEToRLWEKey` + `rlwe_to_rgsw_key: RLevCiphertext` (encrypting S^2)
- `DecompressedQuery`: frozen dataclass with `dmux_bits: tuple[RGSWCiphertext, ...]`, `cmux_bits: tuple[RGSWCiphertext, ...]`, `crot_bits: tuple[RGSWCiphertext, ...]`
- No new type for resp_comp_setup -- returns existing `RingSwitchKey` from Phase 4
- `decompose_index(index, I, J, n1) -> tuple[int, int, int]` as a public function returning (alpha, beta, gamma)
- `query_comp` takes raw integer index + SecretKey + database dimensions (I, J, n1) and handles decomposition + encryption internally, uses SecretKey type, returns `list[MLWECiphertext]`
- `resp_comp_setup` is a thin wrapper around `gen_rsk(S1, S2, ...)`, returns `RingSwitchKey`
- `resp_comp` calls `mod_switch(ct, q3, q4)` (asymmetric) then `ring_switch(switched, rsk, base, depth)`
- `resp_comp_recover` calls `decrypt(ct, s2, p)` and returns plaintext `PolynomialRing`
- Response compression tests match Phase 4's ring_switch test parameter sizes (n1=8, n2=4, q large enough for noise)

### Claude's Discretion
- QueryComp internal bit encryption: how bits are encrypted at gadget levels, LWE ciphertext organization
- QueryDecomp algorithm: how LWE-to-RLWE-to-RGSW pipeline processes gadget-level ciphertexts into RLev then RGSW
- Query compression test parameter selection (small params where LWE-to-RLWE-to-RGSW cascade works with enough noise budget)
- Error handling for edge cases (invalid index, incompatible dimensions)
- Internal helper functions within query_comp.py and resp_comp.py

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| COMP-01 | QueryCompSetup: generate LWE-to-RLWE conversion keys and RLWE-to-RGSW key | Calls gen_lwe_to_rlwe_key + encrypt_rlev(S^2), bundles into QueryCompressionKey |
| COMP-02 | QueryComp: compress index into O(log N) LWE ciphertexts | Decomposes index, encrypts each bit at each gadget level as LWE via encrypt_lwe |
| COMP-03 | QueryDecomp: server decompresses LWE query to RGSW ciphertexts | For each bit: per-level LWE -> lwe_to_rlwe -> rlwe_to_rgsw; groups into DecompressedQuery |
| COMP-04 | RespCompSetup: generate ring-switching key from S1 to S2 | Thin wrapper: gen_rsk(S1, S2, ...) returning RingSwitchKey |
| COMP-05 | RespComp: compress answer via ModSwitch + RingSwitch | Calls mod_switch(ct, q3, q4) asymmetric, then ring_switch(switched, rsk, ...) |
| COMP-06 | RespCompRecover: client decrypts compressed answer to recover plaintext | Calls decrypt(ct, s2, p), returns PolynomialRing |
| TEST-05 | Unit tests for query compression (QueryComp -> QueryDecomp roundtrip) | Full roundtrip: encrypt index -> decompress -> verify RGSW bits decrypt to correct values |
| TEST-06 | Unit tests for response compression (RespComp -> RespCompRecover roundtrip) | Encrypt -> mod_switch -> ring_switch -> decrypt roundtrip recovery |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.11+ | Runtime | Project standard, zero dependencies |
| pytest | latest | Testing | Established project test framework |
| dataclasses | stdlib | Types | Frozen dataclasses for all ciphertext types |

### Supporting
All building blocks are internal project modules -- no new external libraries needed.

| Module | Purpose | Used By |
|--------|---------|---------|
| `pir.primitives.mlwe` | encrypt_lwe, gen_lwe_to_rlwe_key, lwe_to_rlwe, mlwe_to_rlwe | query_comp, query_decomp, query_comp_setup |
| `pir.primitives.gates` | rlwe_to_rgsw | query_decomp |
| `pir.primitives.rlwe` | encrypt_rlev, decrypt, encode | query_comp_setup, resp_comp_recover |
| `pir.primitives.modswitch` | mod_switch | resp_comp |
| `pir.primitives.ring_switch` | gen_rsk, ring_switch | resp_comp_setup, resp_comp |
| `pir.primitives.gadget` | gadget_vector | query_comp (gadget-level bit encryption) |
| `pir.primitives.ciphertext` | All existing types | Type imports throughout |
| `pir.primitives.sampling` | DeterministicSampler | Key gen and encryption |

**Installation:**
```bash
# No new dependencies -- pure Python project
```

## Architecture Patterns

### Recommended Project Structure
```
pir/primitives/
    ciphertext.py          # Add QueryCompressionKey, DecompressedQuery
    query_comp.py          # NEW: query_comp_setup, query_comp, query_decomp, decompose_index
    resp_comp.py           # NEW: resp_comp_setup, resp_comp, resp_comp_recover
    __init__.py            # Update re-exports and __all__
    README.md              # Update module descriptions
tests/primitives/
    test_query_comp.py     # NEW: COMP-01/02/03, TEST-05
    test_resp_comp.py      # NEW: COMP-04/05/06, TEST-06
```

### Pattern 1: QueryComp -- Gadget-Level Bit Encryption

**What:** The VIA-C query compression algorithm (paper Figure 6) encrypts each bit of the index decomposition at each gadget level as an LWE ciphertext. For a bit b in {0,1} and gadget vector g = [round(q/B), round(q/B^2), ...], the client produces l LWE ciphertexts: LWE(b * g[i]) for i in 1..l. These form an "LWE-level RLev" -- when converted to RLWE via lwe_to_rlwe, they become per-level RLWE ciphertexts that feed directly into rlwe_to_rgsw.

**When to use:** This is the core query compression technique. Each RGSW bit in the uncompressed VIA query requires 2*l RLWE ciphertexts (one full RGSW = 2 RLev * l levels each). The compressed version sends only l LWE ciphertexts per bit, reducing communication from O(n) ring elements per bit to O(1) scalars per bit (LWE ciphertexts have degree 1).

**Algorithm detail (from VIA paper Section 4.2, Figure 6):**

```python
# QueryComp encrypts bits at gadget-scaled levels as LWE ciphertexts
# For each bit b in {b_ctrl, b_sel, b_rot}:
#   For each gadget level i in [1, l]:
#     encrypt LWE(b * round(q1 / B^i)) under key s
#
# Total LWE ciphertexts = l * (log I + log J + log(n1/n2))
# = l * log(I * J * n1/n2) = l * log N

def query_comp(index, secret_key, sampler, I, J, n1, q, p, base, depth):
    alpha, beta, gamma = decompose_index(index, I, J, n1)

    # Binary representations
    alpha_bits = to_bits(alpha, ceil(log2(I)))   # DMux control bits
    beta_bits = to_bits(beta, ceil(log2(J)))     # CMux select bits
    gamma_bits = to_bits(gamma, ceil(log2(n1)))  # CRot rotation bits
    # NOTE: gamma is in [0, n1/n2], so log(n1/n2) bits

    all_bits = alpha_bits + beta_bits + gamma_bits

    gv = gadget_vector(q, base, depth)
    lwe_ciphertexts = []
    for bit in all_bits:
        for i in range(depth):
            # Encrypt bit * g[i] as LWE
            scaled_message = (bit * gv[i]) % q
            # encrypt_lwe expects plaintext in [0,p) with Delta encoding
            # But here we encrypt the raw gadget-scaled value directly
            # This needs a raw LWE encryption without Delta scaling
            ct = encrypt_lwe_raw(scaled_message, secret_key, sampler, q)
            lwe_ciphertexts.append(ct)

    return lwe_ciphertexts
```

**Critical implementation detail -- raw vs Delta-scaled LWE encryption:**

The existing `encrypt_lwe` function applies Delta = ceil(q/p) scaling to the message. However, for query compression, the bits must be encrypted at raw gadget-scaled levels: `LWE(b * round(q/B^i))` -- NOT `LWE(Delta * b * round(q/B^i))`. This means query_comp needs either:

(a) A raw LWE encryption helper that does NOT apply Delta scaling (encrypts message directly as body = sum(a_i * s_i) + e + message), or
(b) Careful use of p=q and the existing encrypt_lwe, though this would make Delta=1.

**Recommendation (Claude's discretion):** Create an internal helper `_encrypt_lwe_raw` in query_comp.py that encrypts without Delta scaling. This follows the pattern of keeping helpers module-local (like `_rotate_poly` in gates.py) and avoids polluting the public API. The function is identical to `encrypt_lwe` except it omits the `delta * message` and uses `message` directly:

```python
def _encrypt_lwe_raw(
    message: int,  # Raw value, NOT plaintext-modulus encoded
    secret_key: SecretKey,
    sampler: DeterministicSampler,
    q: int,
) -> MLWECiphertext:
    """Encrypt a raw integer as (n,1)-MLWE without Delta scaling."""
    n = secret_key.poly.degree
    sk_coeffs = secret_key.poly.coefficients
    masks = []
    for _ in range(n):
        a_val = sampler.randbelow(q)
        masks.append(PolynomialRing.from_coefficients([a_val], 1, q))
    e_val = sampler.ternary_poly(1)[0]
    body_val = (sum(masks[i].coefficients[0] * sk_coeffs[i] for i in range(n)) + e_val + message) % q
    body = PolynomialRing.from_coefficients([body_val], 1, q)
    return MLWECiphertext(masks=tuple(masks), body=body)
```

### Pattern 2: QueryDecomp -- LWE-to-RGSW Pipeline

**What:** The server decompresses each group of l LWE ciphertexts (one bit at l gadget levels) into an RGSW ciphertext using the conversion keys.

**Algorithm (from VIA paper Figure 6, QueryDecomp):**

For every LWE ciphertext c in the query:
1. `c_rlwe = lwe_to_rlwe(c, lwe_to_rlwe_key, base_conv, depth_conv)` -- converts LWE to RLWE
2. `c_rgsw = rlwe_to_rgsw(ct_levels, rlwe_to_rgsw_key, m_rlev, ck_base, ck_depth)` -- converts per-level RLWE ciphertexts to RGSW

The per-bit pipeline:
- Take l consecutive LWE ciphertexts (one per gadget level) for bit b
- Convert each to RLWE: produces l RLWE ciphertexts, each encrypting b * g[i]
- These l RLWE ciphertexts are exactly the `ct_levels` input to `rlwe_to_rgsw`
- Also need an RLev(M) for the m component -- this comes from converting the RLWE(b*g[i]) levels into an RLev(b) as well (these are already at gadget-scaled levels, so they form the m_rlev directly)

**Key insight:** The l LWE ciphertexts for one bit, after LWE-to-RLWE conversion, produce l RLWE ciphertexts that ARE the per-level inputs to rlwe_to_rgsw. The `ct_levels[i] = RLWE(b * g[i])` is exactly what rlwe_to_rgsw expects. The m_rlev is constructed from these same RLWE ciphertexts (they encrypt b * g[i], which is what an RLev of b contains).

```python
def query_decomp(
    lwe_query: list[MLWECiphertext],
    comp_key: QueryCompressionKey,
    I: int, J: int, n1: int, n2: int,
    q: int, base: int, depth: int,
    base_conv: int, depth_conv: int,
    ck_base: int, ck_depth: int,
) -> DecompressedQuery:
    # Number of bits
    num_dmux = ceil(log2(I))     # alpha bits for DMux
    num_cmux = ceil(log2(J))     # beta bits for CMux
    num_crot = ceil(log2(n1/n2)) # gamma bits for CRot
    total_bits = num_dmux + num_cmux + num_crot

    assert len(lwe_query) == total_bits * depth

    rgsw_bits = []
    for bit_idx in range(total_bits):
        # Extract the l LWE ciphertexts for this bit
        lwe_levels = lwe_query[bit_idx * depth : (bit_idx + 1) * depth]

        # Convert each LWE to RLWE
        rlwe_levels = []
        for lwe_ct in lwe_levels:
            rlwe_ct = lwe_to_rlwe(lwe_ct, comp_key.lwe_to_rlwe_key, base_conv, depth_conv)
            rlwe_ct_rank1 = mlwe_to_rlwe(rlwe_ct)
            rlwe_levels.append(rlwe_ct_rank1)

        # rlwe_levels[i] encrypts b * g[i] -- these are per-level RLWE ciphertexts
        # Build m_rlev from these same levels (they are already RLev(b))
        m_rlev = RLevCiphertext(samples=tuple(rlwe_levels))

        # Convert to RGSW using the conversion key
        rgsw = rlwe_to_rgsw(rlwe_levels, comp_key.rlwe_to_rgsw_key, m_rlev, ck_base, ck_depth)
        rgsw_bits.append(rgsw)

    # Split into groups by purpose
    dmux_bits = tuple(rgsw_bits[:num_dmux])
    cmux_bits = tuple(rgsw_bits[num_dmux:num_dmux + num_cmux])
    crot_bits = tuple(rgsw_bits[num_dmux + num_cmux:])

    return DecompressedQuery(dmux_bits=dmux_bits, cmux_bits=cmux_bits, crot_bits=crot_bits)
```

### Pattern 3: Index Decomposition

**What:** Maps a flat database index to (alpha, beta, gamma) for the DMux-CMux-CRot pipeline.

**From VIA paper (Figure 4/8):** The database has N = I * J * n1 records, structured as an I x J matrix over R_{n1,p}. Each entry holds n1/n2 records packed via ring embedding. Given `idx in [N]`:

```
idx = gamma * I * J + alpha * J + beta
```

where:
- `alpha in [I]`: row index (DMux control bits, MSB-first for dmux_tree)
- `beta in [J]`: column index (CMux select bits, LSB-first for cmux_tree)
- `gamma in [n1/n2]`: rotation amount (CRot rotation bits)

```python
def decompose_index(index: int, I: int, J: int, n1: int) -> tuple[int, int, int]:
    """Decompose flat database index into (alpha, beta, gamma).

    The database has N = I*J*n1 entries structured as I rows x J columns,
    each entry holding n1/n2 packed records. The index decomposes as:
        index = gamma * I * J + alpha * J + beta

    Returns:
        (alpha, beta, gamma): row index, column index, rotation amount.
    """
    IJ = I * J
    gamma = index // IJ
    remainder = index % IJ
    alpha = remainder // J
    beta = remainder % J
    return (alpha, beta, gamma)
```

### Pattern 4: Response Compression (thin wrapper)

**What:** The VIA-C response compression (paper Figure 7) is a straightforward composition of existing primitives.

```python
def resp_comp_setup(sk_source, sk_target, sampler, n2, q, base, depth):
    """Generate ring-switching key from S1 to S2."""
    return gen_rsk(sk_source, sk_target, sampler, n2, q, base, depth)

def resp_comp(ct, rsk, q3, q4, base, depth):
    """Compress answer ciphertext via ModSwitch + RingSwitch."""
    # Asymmetric modulus switch: mask to q3, body to q4
    switched = mod_switch(ct, q3, q4)
    # Ring switch: R_{n1} -> R_{n2}
    return ring_switch(switched, rsk, base, depth)

def resp_comp_recover(ct, secret_key, p):
    """Decrypt compressed answer to recover plaintext record."""
    q = ct.modulus
    return decrypt(ct, secret_key, q, p)
```

### Anti-Patterns to Avoid

- **Encrypting bits with Delta scaling for query compression:** The gadget-level LWE ciphertexts must encode `b * g[i]` directly, NOT `Delta * b * g[i]`. Using the standard `encrypt_lwe` with p parameter would introduce incorrect scaling. Use a raw encryption helper.
- **Symmetric modulus switch in resp_comp:** The paper specifies asymmetric switching with separate mask modulus q3 and body modulus q4. Using symmetric mod_switch(ct, q3) would lose the correct noise profile.
- **Confusing bit orderings between DMux and CMux:** DMux control bits are MSB-first (bits[0] controls first split), CMux select bits are LSB-first (bits[0] pairs adjacent leaves). The Phase 5 decision (STATE.md) locks this. decompose_index returns alpha/beta as integers; the binary decomposition with correct MSB/LSB ordering happens inside query_comp.
- **Using different keys for LWE encryption vs LWE-to-RLWE conversion:** The LWE key s used in encrypt_lwe must correspond to the RLWE key S used in gen_lwe_to_rlwe_key. In VIA-C, the secret key s is the coefficient vector of S1, so encrypt_lwe naturally uses SecretKey(S1).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| LWE-to-RLWE conversion | Custom conversion | `lwe_to_rlwe` from mlwe.py | Already tested (Phase 6), handles full cascade |
| RLWE-to-RGSW conversion | Custom conversion | `rlwe_to_rgsw` from gates.py | Already tested (Phase 5), handles noise correctly |
| Modulus switching | Custom rescaling | `mod_switch` from modswitch.py | Integer-only rounding, asymmetric support |
| Ring switching | Custom projection | `ring_switch` from ring_switch.py | Negacyclic identity, gadget product accumulation |
| Ring-switching key generation | Custom key gen | `gen_rsk` from ring_switch.py | Handles X^{-j} negation, projection encryption |
| Gadget vector computation | Custom computation | `gadget_vector` from gadget.py | Integer-only rounding, VIA convention |
| Bit-to-polynomial encoding | Custom encoder | `PolynomialRing.from_coefficients([bit]+[0]*(n-1), n, q)` | Standard constant polynomial encoding |

**Key insight:** Phase 7's value is in composition and API design, not in new cryptographic primitives. All heavy lifting is done by Phases 3-6.

## Common Pitfalls

### Pitfall 1: Raw vs Delta-Scaled LWE Encryption
**What goes wrong:** Using `encrypt_lwe` (which applies Delta = ceil(q/p) scaling) to encrypt gadget-scaled bits produces `LWE(Delta * b * g[i])` instead of `LWE(b * g[i])`. After LWE-to-RLWE conversion, the RLWE ciphertext encrypts `Delta * b * g[i]`, which is NOT the correct per-level input for rlwe_to_rgsw. The rlwe_to_rgsw expects RLWE(b * g[i]) where g is the output gadget vector.
**Why it happens:** The existing encrypt_lwe was designed for testing Phase 6 (encrypt then decrypt_lwe roundtrip), where Delta scaling and decoding are matched. Query compression uses LWE differently.
**How to avoid:** Create `_encrypt_lwe_raw` that encrypts the message value directly without Delta scaling. Verify by checking that decrypt of the converted RLWE recovers the expected gadget-scaled value.
**Warning signs:** RGSW ciphertexts from QueryDecomp fail in external_product or produce wrong results in CMux/DMux gates.

### Pitfall 2: Modulus Switch Asymmetry in Response Compression
**What goes wrong:** Using `mod_switch(ct, q3)` (symmetric, single target modulus) instead of `mod_switch(ct, q3, q4)` (asymmetric, separate mask and body moduli). The ring_switch function accepts both RLWECiphertext and ModSwitchedCiphertext, but the noise analysis requires the asymmetric path.
**Why it happens:** Forgetting that resp_comp uses asymmetric modulus switching per the paper (Figure 7: `ModSwitch_{q3,q3}(c)` means mask to q3 and body to q4... actually reviewing paper more carefully).
**How to avoid:** Check the paper formula: `c' <- ModSwitch_{q3,q3}(c)` in Figure 7. The notation `ModSwitch_{q3,q3}` actually means both components to q3. But then `ans <- (A, floor(q4*B/q3))`. Let me re-read: "computes c' <- ModSwitch_{q3,q3}(c), and computes (A,B) <- RingSwitch(c', pp_rsk), then output ans <- (A, floor(q4*B/q3))."

**Corrected understanding:** The paper's resp_comp does:
1. Symmetric mod_switch to q3: both mask and body go to q3
2. Ring switch in R_{n1,q3} to R_{n2,q3}
3. Then scale the body by q4/q3: ans = (A, floor(q4 * B / q3))

The body rescaling after ring switch is the final step. This is equivalent to asymmetric mod_switch if done in one pass, but the paper separates it. The existing `mod_switch` with asymmetric mode could handle this, OR we do symmetric mod_switch + ring_switch + body rescaling. Need to decide implementation approach.

**Recommendation:** Follow the paper literally: symmetric mod_switch to q3, ring_switch, then rescale the body. This matches the paper's algorithm and is clearest for traceability.

### Pitfall 3: Bit Ordering in Index Decomposition
**What goes wrong:** Extracting bits in wrong order for alpha (DMux, MSB-first) vs beta (CMux, LSB-first). If alpha's bits are LSB-first, the DMux tree routes to the wrong row.
**Why it happens:** Different gate trees use different bit conventions (established in Phase 5).
**How to avoid:** `decompose_index` returns raw integers (alpha, beta, gamma). Inside `query_comp`, convert alpha to bits MSB-first (for DMux) and beta to bits as reversed binary representation (for CMux, which uses `rev(beta)`). The paper says `alpha` and `beta` are the binary representations of alpha and beta respectively, and `C_sel <- RGSW_{S2}(rev(beta))`. So the select bits use the reversed binary representation of beta.
**Warning signs:** Query decompression produces correct individual RGSW bits but the DMux/CMux trees in Phase 8 select wrong rows/columns.

### Pitfall 4: Noise Budget in Query Compression Tests
**What goes wrong:** Test parameters too small to support the full cascade: encrypt_lwe -> lwe_to_rlwe -> rlwe_to_rgsw -> verify with external_product. Each step adds noise; if q is too small or gadget parameters too coarse, decryption fails.
**Why it happens:** The cascade through LWE-to-RLWE (log n key switches) and RLWE-to-RGSW (gadget product with conversion key) accumulates significant noise.
**How to avoid:** Use n=8, q=65537, p=2 for query compression tests. Use base=8, depth=6 for the LWE-to-RLWE cascade (matching Phase 6 tests that work). Use ck_base=2, ck_depth=16 for the RLWE-to-RGSW conversion key (matching Phase 5's rlwe_to_rgsw test). Use base=4, depth=3 for the output RGSW (matching Phase 5's gate tests). Verify with measure_noise at intermediate steps.
**Warning signs:** Tests pass for bit=0 but fail for bit=1 (0 has no signal, so noise doesn't matter as much).

### Pitfall 5: Conversion Key Gadget Parameters vs Output RGSW Parameters
**What goes wrong:** Using the same base/depth for the conversion key (ck_base, ck_depth) and the output RGSW (base, depth). The conversion key needs finer decomposition to keep conversion noise small.
**Why it happens:** Not distinguishing between the two sets of gadget parameters.
**How to avoid:** Phase 5's test_gates.py already established this: conversion key uses ck_base=2, ck_depth=16 while gate operations use base=4, depth=3. Follow the same pattern. The `rlwe_to_rgsw` function takes `ck_base, ck_depth` for the conversion key decomposition, and the output RGSW depth is determined by `len(ct_levels)`.

## Code Examples

### Example 1: QueryCompressionKey Type

```python
# Source: ciphertext.py pattern (frozen dataclass with validation)
@dataclass(frozen=True)
class QueryCompressionKey:
    """Key material for query decompression.

    Bundles the LWE-to-RLWE conversion key and the RLWE-to-RGSW
    conversion key (RLev encryption of S^2) needed by the server
    to decompress compressed LWE queries into RGSW ciphertexts.

    Args:
        lwe_to_rlwe_key: Step keys for the LWE-to-RLWE cascade.
        rlwe_to_rgsw_key: RLev_S(S^2) for RLWE-to-RGSW conversion.
    """
    lwe_to_rlwe_key: LWEToRLWEKey
    rlwe_to_rgsw_key: RLevCiphertext
```

### Example 2: DecompressedQuery Type

```python
# Source: ciphertext.py pattern (frozen dataclass with named fields)
@dataclass(frozen=True)
class DecompressedQuery:
    """Decompressed query: RGSW ciphertexts grouped by purpose.

    After server-side query decompression, the RGSW-encrypted bits
    are grouped by their role in the Answer pipeline:
    - dmux_bits: control bits for DMux tree (row selection)
    - cmux_bits: select bits for CMux tree (column selection)
    - crot_bits: rotation bits for CRot (slot extraction)

    Args:
        dmux_bits: RGSW ciphertexts for DMux control (log I bits).
        cmux_bits: RGSW ciphertexts for CMux selection (log J bits).
        crot_bits: RGSW ciphertexts for CRot rotation (log(n1/n2) bits).
    """
    dmux_bits: tuple[RGSWCiphertext, ...]
    cmux_bits: tuple[RGSWCiphertext, ...]
    crot_bits: tuple[RGSWCiphertext, ...]
```

### Example 3: decompose_index

```python
# Source: VIA paper Figure 4/8, index = gamma*I*J + alpha*J + beta
def decompose_index(index: int, I: int, J: int, n1: int) -> tuple[int, int, int]:
    """Decompose flat database index into (alpha, beta, gamma)."""
    IJ = I * J
    gamma = index // IJ
    remainder = index % IJ
    alpha = remainder // J
    beta = remainder % J
    return (alpha, beta, gamma)
```

### Example 4: Response Compression Round-trip (Test Pattern)

```python
# Source: Composition of Phase 4 test patterns
def test_resp_comp_roundtrip():
    n1, n2, q2, q3, q4, p = 8, 4, 65537, 4096, 2048, 16
    base, depth = 8, 6

    # Generate keys
    sk1 = keygen(DeterministicSampler(b"resp-key1"), n1, q2, "ternary")
    sk2 = keygen(DeterministicSampler(b"resp-key2"), n2, q3, "ternary")

    # Setup: generate ring-switching key
    rsk = resp_comp_setup(sk1, sk2, DeterministicSampler(b"resp-rsk"), n2, q3, base, depth)

    # Encrypt message under sk1 at q2
    msg = PolynomialRing.from_coefficients([i % p for i in range(n1)], n1, p)
    encoded = encode(msg, q2, p)
    ct = encrypt(encoded, sk1, DeterministicSampler(b"resp-enc"), n1, q2)

    # Response compression: mod_switch + ring_switch
    compressed = resp_comp(ct, rsk, q3, q4, base, depth)

    # Recovery: decrypt under sk2
    recovered = resp_comp_recover(compressed, sk2, p)

    # Expected: pi_0(msg) -- slot 0 projection
    expected = project_at(msg, 0, n2)
    assert recovered == expected
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Full RGSW queries (Spiral) | LWE-compressed queries (VIA-C) | 2025 paper | Query size O(log N) elements in Z_q instead of O(log N) RLWE ciphertexts |
| Coefficient expansion (Spiral, Respire) | DMux tree (VIA) | 2025 paper | Eliminates offline communication phase |
| Quadratic noise in LWE-to-RLWE | O(n log n) noise (VIA-C) | 2025 paper | Better noise budget, supports larger plaintext modulus |

## Open Questions

1. **Response compression modulus chain details**
   - What we know: Paper Figure 7 specifies `ModSwitch_{q3,q3}(c)` then `RingSwitch` then body rescaling `floor(q4*B/q3)`. Our existing mod_switch supports both symmetric and asymmetric.
   - What's unclear: Whether to implement as symmetric mod_switch(ct, q3) + ring_switch + body rescaling, or as a single asymmetric mod_switch(ct, q3, q4) + ring_switch. The CONTEXT.md says "calls mod_switch(ct, q3, q4) (asymmetric) then ring_switch" which differs slightly from the paper's three-step approach.
   - Recommendation: Follow the CONTEXT.md decision (asymmetric mod_switch then ring_switch). The CONTEXT.md represents the user's locked decision. The asymmetric path is mathematically equivalent -- mod_switch(ct, q3, q4) scales mask to q3 and body to q4, then ring_switch handles the mixed-modulus input via ModSwitchedCiphertext. The final body already at q4 after ring_switch produces the correct result.

2. **Query decompression: sel/rot bits get modulus-switched in VIA-C**
   - What we know: VIA-C paper Figure 6 says QueryDecomp also computes `C_sel <- ModSwitch_{q2,q2}(C'_sel)` and `C_rot <- ModSwitch_{q2,q2}(C'_rot)` after RGSW conversion. This modulus-switches the select and rotation RGSW ciphertexts from q1 to q2.
   - What's unclear: Whether this modulus switching of RGSW ciphertexts belongs in Phase 7's query_decomp or in Phase 8's Answer pipeline.
   - Recommendation: Include the modulus switching in query_decomp as an optional parameter. Phase 7 focuses on the compression/decompression roundtrip where all operations are at a single modulus q1 for test simplicity. Phase 8 will handle the multi-modulus chain. For TEST-05, test at a single modulus where roundtrip works.

3. **Test parameter sizing for full query compression roundtrip**
   - What we know: Phase 6 uses n=8, q=65537, p=16, base=8, depth=6 successfully. Phase 5 uses n=64, q=65537, p=2, base=4, depth=3 with ck_base=2, ck_depth=16 for rlwe_to_rgsw.
   - What's unclear: Whether n=8 is sufficient for the full cascade (encrypt_lwe -> lwe_to_rlwe -> rlwe_to_rgsw -> verify via external_product). The rlwe_to_rgsw test uses n=64.
   - Recommendation: Start with n=8, q=65537, p=2, base=4, depth=3, ck_base=2, ck_depth=16. If noise budget is insufficient, increase to n=16 or n=32. Use measure_noise at intermediate steps during development to diagnose failures. The query compression test doesn't need the full VIA-C parameter chain -- just enough headroom for the cascade.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest) |
| Config file | none -- uses default pytest discovery |
| Quick run command | `python3 -m pytest tests/primitives/test_query_comp.py tests/primitives/test_resp_comp.py -x -q` |
| Full suite command | `python3 -m pytest -x -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| COMP-01 | QueryCompSetup generates valid key | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryCompSetup -x` | Wave 0 |
| COMP-02 | QueryComp produces O(log N) LWE ciphertexts | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryComp -x` | Wave 0 |
| COMP-03 | QueryDecomp recovers RGSW from compressed query | unit | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryDecomp -x` | Wave 0 |
| COMP-04 | RespCompSetup generates valid ring-switching key | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompSetup -x` | Wave 0 |
| COMP-05 | RespComp compresses via ModSwitch+RingSwitch | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespComp -x` | Wave 0 |
| COMP-06 | RespCompRecover decrypts compressed answer | unit | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompRecover -x` | Wave 0 |
| TEST-05 | QueryComp->QueryDecomp roundtrip | integration | `python3 -m pytest tests/primitives/test_query_comp.py::TestQueryCompRoundtrip -x` | Wave 0 |
| TEST-06 | RespComp->RespCompRecover roundtrip | integration | `python3 -m pytest tests/primitives/test_resp_comp.py::TestRespCompRoundtrip -x` | Wave 0 |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/primitives/test_query_comp.py tests/primitives/test_resp_comp.py -x -q`
- **Per wave merge:** `python3 -m pytest -x -q`
- **Phase gate:** Full suite green before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/primitives/test_query_comp.py` -- covers COMP-01, COMP-02, COMP-03, TEST-05
- [ ] `tests/primitives/test_resp_comp.py` -- covers COMP-04, COMP-05, COMP-06, TEST-06
- No framework install needed -- pytest already in use (300 tests passing)

## Sources

### Primary (HIGH confidence)
- VIA paper (eprint.iacr.org/2025/2074) -- Figures 6, 7, 8 for exact algorithm specifications; Section 4.2 (Query Compression), Section 4.3 (Response Compression), Section 4.4 (VIA-C Protocol)
- Existing codebase -- all primitive modules read and verified: ciphertext.py, mlwe.py, gates.py, modswitch.py, ring_switch.py, rlwe.py, gadget.py, __init__.py, params.py
- Existing test suite -- all 300 tests passing: test_mlwe.py, test_gates.py, test_modswitch.py, test_ring_switch.py patterns verified
- Phase 7 CONTEXT.md -- locked decisions and discretion areas

### Secondary (MEDIUM confidence)
- VIA paper Section 5.1 (Parameter Selection) -- concrete parameters for production use (n1=2048, n2=512, etc.), informative but not needed for reference spec's toy parameters

### Tertiary (LOW confidence)
- None -- all findings verified against paper and existing code

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all building blocks exist and are tested
- Architecture: HIGH -- paper algorithms (Figures 6-8) are explicit, CONTEXT.md decisions lock module structure
- Pitfalls: HIGH -- identified from reading existing code patterns, paper formulas, and Phase 5/6 test parameter choices
- Test parameters: MEDIUM -- specific parameter choices for query compression cascade roundtrip need validation during implementation

**Research date:** 2026-03-10
**Valid until:** 2026-04-10 (stable -- paper algorithms don't change, codebase is frozen through Phases 1-6)
