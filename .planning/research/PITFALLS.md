# Domain Pitfalls

**Domain:** Lattice-based PIR reference specification (VIA-C scheme) in Python
**Researched:** 2026-03-08
**Confidence:** HIGH -- pitfalls verified against VIA paper, VIA C++ reference, Respire Rust reference, and `galois` library documentation

---

## Critical Pitfalls

Mistakes that cause silent incorrectness, decryption failures, or fundamental design problems. These are the hardest to debug because tests may appear to pass at small parameters but fail at production parameters.

---

### Pitfall 1: The `galois` Library Cannot Represent Z_q[X]/(X^n+1) for Composite q

**What goes wrong:** The PROJECT.md lists `galois` as the planned library for polynomial ring arithmetic. However, the `galois` library only supports Galois fields GF(p^m) -- it operates over *fields*, not arbitrary *rings*. VIA-C requires polynomial arithmetic over Z_q[X]/(X^n+1) where q is frequently composite. The VIA-C reference uses q1 = q1,1 * q1,2 as a product of two NTT-friendly primes -- a 75-bit composite modulus. The `galois` library fundamentally cannot represent this. Even for prime q, `galois` does not provide a built-in quotient ring by (X^n+1) -- its `Poly` class does polynomial arithmetic over GF(p) but does not automatically reduce modulo a cyclotomic polynomial.

**Why it happens:** The name "galois" suggests general finite-field/ring support, but the library is narrowly scoped to Galois fields. The PROJECT.md tentatively selected it ("galois library for ring arithmetic -- Pending") without verifying it can represent the specific algebraic structures VIA-C needs.

**Consequences:** If the project proceeds with `galois`, either (a) it cannot represent composite moduli at all, requiring a complete rewrite, or (b) it requires awkward workarounds like CRT splitting into two prime fields, manually implementing negacyclic reduction on top, and reassembling -- which defeats the purpose of using a library.

**Prevention:** Implement polynomial ring arithmetic from scratch in pure Python. This is a reference implementation prioritizing clarity; the arithmetic is straightforward:
- Represent polynomials as Python lists of Python ints (arbitrary precision, no overflow)
- Implement `poly_add`, `poly_mul_negacyclic`, `poly_mod_q` as explicit functions
- Negacyclic reduction via schoolbook multiplication with the rule x^n = -1
- For CRT-based moduli (q = q1 * q2), note CRT as an optimization but do NOT use it in the reference -- Python's arbitrary-precision integers handle 75-bit moduli natively

This aligns with the "correctness over performance" constraint and makes the reference implementation self-contained without fragile library dependencies.

**Detection:** Any attempt to construct GF(q) for composite q will raise a ValueError in `galois`. The issue surfaces immediately during prototyping, but only if someone actually tries composite moduli. Testing with small prime q alone would mask this.

**Confidence:** HIGH -- verified via official `galois` documentation at mhostetter.github.io/galois/latest/. The library explicitly states "all Galois fields GF(p^m)" with no ring support.

**Phase impact:** Phase 1 (Polynomial Ring Abstraction). This must be resolved before any other component can be built. The Protocol interface design is unaffected, but the reference implementation backing it needs to be pure Python, not `galois`-backed. Update KEY DECISIONS in PROJECT.md.

---

### Pitfall 2: Negacyclic Reduction Sign Errors

**What goes wrong:** When multiplying polynomials in R_{n,q} = Z_q[X]/(X^n+1), the reduction rule is x^n = -1. Coefficients that "wrap around" past degree n-1 must be *negated* before being added to lower-degree positions. Forgetting the negation, or applying it inconsistently, produces a polynomial ring isomorphic to Z_q[X]/(X^n - 1) (cyclic convolution) instead of Z_q[X]/(X^n + 1) (negacyclic convolution). The results look structurally plausible -- they are polynomials of the right degree with coefficients in the right range -- but they are algebraically wrong.

**Why it happens:** Schoolbook polynomial multiplication produces a polynomial of degree up to 2n-2. The reduction step must fold coefficients at positions n through 2n-2 back to positions 0 through n-2 with sign flips. The sign flip is easy to omit, especially when porting from a reference that uses NTT (where negacyclic semantics are implicit in the transform roots of unity). Standard polynomial libraries (numpy.polynomial, sympy) perform standard multiplication mod (X^n - 1) or no reduction at all.

**Consequences:** Every downstream operation is corrupted: encryption produces ciphertexts that cannot be decrypted, gadget products are wrong, CMux/DMux gates produce wrong selections. Crucially, this bug is *not* caught by basic polynomial arithmetic tests unless those tests specifically verify negacyclic behavior.

**Prevention:**
```python
def poly_mul_negacyclic(a: list[int], b: list[int], n: int, q: int) -> list[int]:
    """Multiply a, b in Z_q[X]/(X^n+1) via schoolbook with negacyclic reduction."""
    result = [0] * n
    for i in range(n):
        for j in range(n):
            idx = i + j
            if idx < n:
                result[idx] = (result[idx] + a[i] * b[j]) % q
            else:
                # x^n = -1, so x^(n+k) = -x^k
                result[idx - n] = (result[idx - n] - a[i] * b[j]) % q
    return result
```
Include a mandatory unit test: assert that multiplying [0, 1, 0, ...] (representing X) by itself n times yields [q-1, 0, 0, ...] (representing -1) in the ring.

**Detection:** Test that `X^n mod (X^n+1) = -1`. Test that `X^{n-1} * X = -1`. Test random polynomial multiplications against a known-good implementation (e.g., numpy.polymul followed by manual negacyclic reduction).

**Confidence:** HIGH -- this is the single most commonly cited pitfall in lattice cryptography implementations, confirmed in the [Jeremy Kun negacyclic article](https://www.jeremykun.com/2022/12/09/negacyclic-polynomial-multiplication/).

**Phase impact:** Phase 1 (Polynomial Ring). Must be verified with explicit algebraic identity tests before moving to encryption.

---

### Pitfall 3: Coefficient Centering / Signed Representation Confusion

**What goes wrong:** Lattice cryptography constantly moves between two representations of Z_q:
- **Unsigned:** coefficients in {0, 1, ..., q-1}
- **Centered (signed):** coefficients in {-floor(q/2), ..., floor(q/2)}

Operations like decryption, gadget decomposition, rounding, and modulus switching require centered representation. Operations like modular arithmetic and storage use unsigned. Mixing them up -- or forgetting to center before a rounding operation -- produces silent errors. For example, decryption computes floor((B - A*S) / Delta), which requires interpreting (B - A*S) mod q as a signed value near 0 (the message times Delta plus small error). If the value is left unsigned and happens to be near q (representing a small negative number), the floor division gives a completely wrong result.

**Why it happens:** Python's `%` operator always returns non-negative values for positive moduli, so all modular arithmetic naturally produces unsigned results. There is no language-level reminder to center values before operations that require it. The VIA C++ reference uses `uint64_t` throughout and handles centering via explicit `(temp_int < 0) ? (temp_int + modulus) : temp_int` patterns -- this pattern appears dozens of times in `functions.cpp` (lines 8-12, 18-24, 31-36, 43-47, etc.), confirming its centrality and error-prone nature.

**Consequences:** Decryption produces garbage for roughly half of all ciphertexts (those where the error term happens to be negative). Gadget decomposition produces wrong signed digits. Modulus switching rounds in the wrong direction for values near q. These bugs are intermittent -- they depend on the sign of random noise -- making them extremely hard to diagnose.

**Prevention:** Define a canonical `center` function and use it explicitly at every boundary:
```python
def center(x: int, q: int) -> int:
    """Map x from {0, ..., q-1} to {-floor(q/2), ..., floor(q/2)}."""
    x = x % q
    if x > q // 2:
        return x - q
    return x
```
Establish a convention: all internal polynomial operations use unsigned {0, ..., q-1}. Centering is applied explicitly and only at the points where it matters (decryption rounding, gadget decomposition, modulus switching). Document the representation at each step.

**Detection:** Test decryption with both positive and negative plaintext values. Test with random seeds that produce negative noise. Specifically test boundary cases where the error is near +/- q/2.

**Confidence:** HIGH -- directly observed in the VIA C++ reference source code.

**Phase impact:** Phase 1 (Polynomial Ring) and Phase 2 (RLWE Encryption). The centering utility must be correct and used consistently from the start.

---

### Pitfall 4: Modulus Switching Precision Errors

**What goes wrong:** Modulus switching rescales a ciphertext from modulus q1 to modulus q2 via `a'_i = round(a_i * q2 / q1)`. There are two categories of implementation error:

**(a) Floating-point precision loss:** The VIA C++ reference `modSwitch` function (functions.cpp line 282) computes `double temp = static_cast<double>(modulus_dst / modulus_src)` followed by `Dst[i] = static_cast<uint64_t>(Src[i] * temp)`. This has TWO bugs: first, `modulus_dst / modulus_src` performs integer division (truncating the ratio), and second, `double` has only 53 bits of mantissa precision, which is insufficient for 75-bit moduli.

**(b) Floor vs round:** Using floor division `(a * q_to) // q_from` instead of rounding `(a * q_to + q_from // 2) // q_from`. Floor division introduces a systematic negative bias of ~0.5 per coefficient, which accumulates over n coefficients.

Additionally, VIA-C uses **asymmetric** modulus switching where the mask (A) and body (B) components are scaled to *different* target moduli: `ModSwitch_{q2,q3}(c) = (floor(q2*A/q1), floor(q3*B/q1))`. The paper's notation on page 6 makes this explicit. Using the same target modulus for both components produces an undecryptable ciphertext.

**Why it happens:** The ratio q2/q1 is typically not an integer. Python's arbitrary-precision integers avoid the C++ double-precision issue, but the rounding logic must be implemented correctly. The asymmetric modulus switching is specific to ring-switching-based response compression (borrowed from Respire) and differs from textbook presentations.

**Consequences:** Decryption failures that appear random and are parameter-dependent. The bug may not manifest at small test parameters (where noise budgets are generous) but appears at production parameters (where noise margins are tight, targeting correctness error <= 2^{-40}).

**Prevention:**
```python
def mod_switch_coefficient(a: int, q_from: int, q_to: int) -> int:
    """Rescale coefficient from Z_{q_from} to Z_{q_to} with rounding."""
    return (a * q_to + q_from // 2) // q_from

def mod_switch_ciphertext(ct: tuple, q_from: int, q_to_mask: int, q_to_body: int) -> tuple:
    """Asymmetric modulus switching -- different target moduli for mask and body."""
    a, b = ct
    a_new = [mod_switch_coefficient(ai, q_from, q_to_mask) for ai in a]
    b_new = [mod_switch_coefficient(bi, q_from, q_to_body) for bi in b]
    return (a_new, b_new)
```
Never use floating-point for modulus switching. Python's integer arithmetic is exact.

**Detection:** Test round-trip: encrypt, mod-switch, decrypt. Verify that the noise increase from mod-switching matches the theoretical bound (approximately n/2 in variance). Test with production-scale moduli (75-bit q1, 34-bit q2). Test the asymmetric case explicitly.

**Confidence:** HIGH -- the VIA C++ reference contains a visible precision issue in `modSwitch()` at functions.cpp line 282. The Respire Rust reference uses `u128` intermediate values (respire.rs lines 1073-1095) to avoid precision loss, confirming the importance of this issue.

**Phase impact:** Phase 3 (Modulus Switching) and Phase 6 (Response Compression). Must be implemented with pure integer arithmetic.

---

### Pitfall 5: Gadget Decomposition Signed Balanced Representation Errors

**What goes wrong:** The approximate gadget decomposition decomposes polynomial coefficients into base-B digits in signed balanced form {-B/2, ..., B/2-1}. The standard algorithm extracts the lowest digit, checks if it exceeds B/2, subtracts B, and carries 1 to the next position. Errors in carry propagation cause the decomposition to not reconstruct the original value when multiplied by the gadget vector.

The VIA C++ reference (functions.cpp lines 176-189) uses a different technique: it adds `HALF_BASE_Pow_LEV = B^l / 2` to shift into unsigned range, extracts digits with bitmasking, then sign-extends each digit using bit-shift tricks:
```cpp
lshiftC_I_Deg1(result[i], 64 - log_gadget_base);
rshiftC_Signed_I_Deg1(reinterpret_cast<int64_t*>(result[i]), 64 - log_gadget_base);
```
This relies on C++ signed right-shift behavior (arithmetic shift), which Python does not replicate with `>>` on arbitrary-precision integers. The Respire Rust reference (gadget.rs lines 89-124) uses yet another approach: a `negate_all` flag based on a `max_positive` threshold. These three approaches (paper formula, VIA C++, Respire Rust) must produce equivalent results but are implemented very differently.

**Why it happens:** Signed balanced decomposition has multiple valid implementations with different edge cases:
1. The carry chain can overflow if the highest digit needs adjustment but there is no higher digit
2. The threshold for "negate all" vs "carry per digit" varies by implementation
3. C++ bit manipulation tricks for sign extension do not translate directly to Python
4. The gadget decomposition is *approximate* -- it decomposes `M * q / B^l` (the upper portion), discarding the lower bits, so the reconstruction is `M approx= sum(d_i * q/B^i)`, not exact

**Consequences:** The gadget product `Decomp(M1) . c_hat` does not equal `M1 * M2`. Every external product, CMux, DMux, key switch, and RLWE-to-RGSW conversion produces wrong results. The error may be small enough that some tests pass but accumulates over the 7-step answer computation.

**Prevention:** Implement the decomposition with explicit carry handling and test reconstruction:
```python
def gadget_decompose(coeff: int, q: int, base: int, levels: int) -> list[int]:
    """Signed balanced base-B decomposition of a coefficient."""
    c = center(coeff, q)  # Center first
    digits = []
    for _ in range(levels):
        digit = c % base
        c = c // base
        if digit > base // 2:
            digit -= base
            c += 1  # carry
        digits.append(digit % q)  # Store unsigned for ring arithmetic
    return digits
```
Include a mandatory reconstruction test: for random M, verify `|sum(d_i * q/B^i) - M mod q|` is bounded by `q / (2 * B^l)` (for the approximate decomposition used in VIA).

**Detection:** For each decomposition, verify `sum(digit_i * B^i)` reconstructs the centered original value. Test with coefficients at boundaries: 0, 1, q-1, q//2, q//2+1, base//2, base//2-1.

**Confidence:** HIGH -- three different implementation approaches exist in the references, each with distinct edge cases.

**Phase impact:** Phase 3 (Gadget Decomposition). Must include algebraic reconstruction tests.

---

### Pitfall 6: Ring Embedding/Projection Index Arithmetic Errors

**What goes wrong:** VIA-C uses two ring dimensions: n1 (large, e.g., 2048) and n2 (small, e.g., 512) with d = n1/n2 (e.g., 4). The paper (page 7) defines:
- **Embedding:** `iota_j(sum f_i * x^i) = sum f_i * x^{d*i+j}` for j in {0, ..., d-1}
- **Projection:** `pi_j(sum F_i * x^i) = sum F_{d*i+j} * x^i` for j in {0, ..., d-1}

Errors in the index arithmetic produce polynomials with coefficients in wrong positions. The VIA C++ reference (functions.cpp lines 246-253) implements embedding as `dst[idx + i * temp] = src[i]` where `temp = deg_dst / deg_src`. The Respire Rust reference (int_mod_cyclo.rs lines 332-350) implements projection as `step_by(D / D_SMALL)` and embedding as interleaving with zeros. These are *different formulations of the same map* -- confusing which is which, or getting stride vs offset wrong, is easy.

**Why it happens:** The embedding/projection involves three indices: the source coefficient index i, the destination coefficient index (d*i+j for embedding), and the sub-ring index j. The paper uses j for the offset, but the C++ reference uses `idx` for the offset. These are the same thing with different names.

**Consequences:** Database encoding produces garbled records. Ring switching produces wrong ciphertexts. Response compression produces unrecoverable answers.

**Prevention:** Implement directly from the paper's formulas and verify the fundamental algebraic identity: `pi_j(iota_j(f)) = f` for all f in R_{n2} and all j in {0, ..., d-1}:
```python
def ring_embed(src: list[int], n_src: int, n_dst: int, j: int) -> list[int]:
    """iota_j: R_{n_src} -> R_{n_dst}. Maps f_i to x^{d*i+j} coefficient."""
    d = n_dst // n_src
    dst = [0] * n_dst
    for i in range(n_src):
        dst[d * i + j] = src[i]
    return dst

def ring_project(src: list[int], n_src: int, n_dst: int, j: int) -> list[int]:
    """pi_j: R_{n_src} -> R_{n_dst}. Extracts coefficient at positions d*i+j."""
    d = n_src // n_dst
    return [src[d * i + j] for i in range(n_dst)]
```
Also verify that iota is a ring homomorphism: `iota_j(f * g) = iota_j(f) * iota_j(g)` in R_{n1}.

**Detection:** Roundtrip test: `ring_project(ring_embed(f, n2, n1, j), n1, n2, j) == f` for all j. Homomorphism test: `ring_embed(poly_mul(f, g), ...) == poly_mul(ring_embed(f), ring_embed(g))`. Test with known database encoding from Figure 3 of the paper.

**Confidence:** HIGH -- index arithmetic is the direct translation of the paper's formulas, and the paper vs C++ vs Rust references all use slightly different notation.

**Phase impact:** Phase 4 (Ring Switching) and Phase 6 (Database Encoding).

---

### Pitfall 7: Noise Budget Exhaustion in the 7-Step Answer Pipeline

**What goes wrong:** The VIA-C Answer computation (Figure 8 of the paper) chains 7 sequential operations, each adding noise:
1. **Query Decompression** (LWE-to-RLWE + RLWE-to-RGSW) -- adds O(n log n) noise variance
2. **DMux** (log I external products) -- noise proportional to log I * decomposition noise
3. **Modulus Switching** (q1 to q2) -- rounding noise proportional to n
4. **First Dimension** (I plaintext-ciphertext mults + additions) -- multiplies noise by database coefficient magnitudes (up to p-1)
5. **CMux** (log J external products with different gadget params) -- noise proportional to log J
6. **CRot** (log(n1/n2) external products) -- adds noise
7. **Response Compression** (ring switch + mod switch) -- ring-switching noise + rounding noise

The paper's parameter selection (Section 5.1, Appendix B) targets correctness error <= 2^{-40} with 110 bits of classical security. The noise analysis derives parameters by bounding the accumulated noise across all 7 steps. Implementing even one step with slightly worse noise than expected (e.g., a different gadget base or decomposition depth) can exhaust the budget.

**Why it happens:** Each step's noise contribution depends on parameters (gadget bases, decomposition depths, moduli) that interact non-linearly. The reference implementation does not need to perform noise analysis (the paper handles that), but it must implement each step to match the paper's algorithm exactly.

**Consequences:** The end-to-end PIR test returns wrong records. Failure rate depends on random noise draws -- may succeed sometimes and fail others. At small test parameters the noise margins are typically generous, so bugs may only manifest at production parameters.

**Prevention:**
- Implement each of the 7 steps as isolated, independently testable modules
- Test each step in isolation: encrypt, apply step, decrypt, verify correctness
- Add empirical noise measurement as diagnostic tooling (the project scopes out formal noise analysis, but measuring noise is essential for debugging):
```python
def measure_noise(ct: tuple, secret_key: list, n: int, q: int) -> int:
    """Measure infinity norm of noise in RLWE ciphertext (diagnostic only)."""
    a, b = ct
    inner = poly_mul_negacyclic(a, secret_key, n, q)
    noise_poly = [(b[i] - inner[i]) % q for i in range(n)]
    centered = [center(c, q) for c in noise_poly]
    return max(abs(c) for c in centered)
```
- Start with generous parameters (large q, small B) and gradually tighten
- Use small test parameters (n=64, small q) for unit tests, larger parameters for integration tests

**Detection:** Noise measurement after each pipeline step. If measured noise exceeds `q / (2 * Delta)`, the ciphertext is corrupted. Log noise at each step to identify which operation exceeds its budget.

**Confidence:** HIGH -- this is the fundamental challenge of multi-step homomorphic computation.

**Phase impact:** All phases, especially Phase 6 (VIA-C Answer Pipeline) and Phase 7 (End-to-End Integration).

---

## Moderate Pitfalls

Issues that cause incorrect results or significant debugging effort but are more localized.

---

### Pitfall 8: DMux/CMux Tree Bit Ordering (Reversed vs. Natural)

**What goes wrong:** Algorithm 1 (CMux) and Algorithm 2 (DMux) in the VIA paper use the *reversed* binary representation of the target index. The paper (page 7) explicitly states: "the selection bits should be the reversed binary representation of x." The VIA-C Query function (page 14) computes `alpha, beta, gamma` from the index and encrypts `rev(alpha)` and `rev(beta)` as the RGSW bit ciphertexts. If natural (non-reversed) bit order is used, the tree selects element at index `reverse_bits(target)` instead of `target`.

**Why it happens:** The binary tree structure processes bits top-down (MSB to LSB from the tree perspective), but the paper indexes bits as b_0, b_1, ..., b_{m-1} where b_0 is the *least* significant bit. The reversal reconciles these orderings. Many binary tree algorithms use MSB-first ordering, so it is natural to assume no reversal is needed.

**Consequences:** The PIR returns the wrong record. The returned record is valid (a real database record), so the error is not immediately obvious -- you must compare against the expected record.

**Prevention:** Write explicit bit-reversal and use it in both Query and Answer:
```python
def reverse_bits(x: int, num_bits: int) -> int:
    result = 0
    for _ in range(num_bits):
        result = (result << 1) | (x & 1)
        x >>= 1
    return result
```

**Detection:** Test CMux and DMux with ALL possible target indices for a small tree (e.g., 2^3 = 8 elements). For each index, verify the correct element is selected/distributed.

**Confidence:** HIGH -- the paper is explicit, and the VIA-C Query specification on page 14 shows `rev()` applied to alpha, beta.

**Phase impact:** Phase 4 (CMux/DMux) and Phase 6 (VIA-C Query).

---

### Pitfall 9: LWE-to-RLWE Conversion Key Alignment Errors

**What goes wrong:** The VIA-C LWE-to-RLWE conversion (Section 4.1, Figure 5) iteratively applies MLWE-to-MLWE conversion with 2 log n key-switching steps. Each step transforms from one MLWE key to another. The keys must be generated and consumed in the correct order. Using a key-switching key in the wrong step (swapping step k and step k+1) produces a ciphertext encrypted under the wrong key.

The conversion cascade is: (n, 1)-MLWE -> (n/2, 2)-MLWE -> (n/4, 4)-MLWE -> ... -> (1, n)-MLWE (= RLWE). For n=2048, this involves 2 * log2(2048) = 22 key-switching keys. Lemma 4.2 states the noise variance is `theta_c + 2 * theta_ks * log n`, meaning each of the 2 log n steps contributes equally -- but only if the correct key is used.

**Why it happens:** The MLWE key at each level involves ring embeddings (iota) of the base secret key. The key-switching key for step k transforms from `iota^{n->n*2^k}(S)` sliced at rank n/2^k to `iota^{n->n*2^{k+1}}(S)` sliced at rank n/2^{k+1}`. Getting these embeddings wrong is easy.

**Consequences:** Query decompression produces RLWE ciphertexts under the wrong key. All subsequent operations produce garbage. The failure is total but hard to diagnose -- the output looks like a valid RLWE ciphertext.

**Prevention:** Label every key-switching key with its source and destination key metadata. Test each conversion step independently: encrypt under source key, convert, decrypt under destination key. Build bottom-up: first test a single MLWE-to-MLWE step, then two steps, then the full cascade.

**Detection:** After each conversion step, decrypt using the expected target key and verify the plaintext matches. After the full LWE-to-RLWE conversion, decrypt the RLWE result and verify it equals the original LWE plaintext.

**Confidence:** MEDIUM -- the algorithm is well-specified in the paper but requires careful bookkeeping of 2 log n keys. No implementation-level verification beyond reading the paper's description.

**Phase impact:** Phase 5 (LWE-to-RLWE Conversion, Query Compression).

---

### Pitfall 10: RLWE-to-RGSW Conversion Requires Polynomial S^2 (Not Coefficient-wise)

**What goes wrong:** The RLWE-to-RGSW conversion (page 12 of VIA paper) uses: `RLWEtoRGSW(c, c_toRGSW) = (B, 0) + A odot c_toRGSW` where `c_toRGSW = RLev_S(S^2)`. Here S^2 means the polynomial S multiplied by itself in R_{n,q} (with negacyclic reduction), NOT coefficient-wise squaring `[s_i^2 for s_i in S]`.

**Why it happens:** In mathematical notation, S^2 typically means the ring product. But when implementing, it is tempting to write `[s**2 for s in secret_key]` (coefficient-wise squaring) instead of `poly_mul_negacyclic(secret_key, secret_key, n, q)`. These are very different operations.

**Consequences:** The RGSW ciphertexts produced by query decompression are structurally invalid. Every CMux and DMux using these ciphertexts produces wrong selections. The end-to-end PIR returns wrong records.

**Prevention:** Compute S^2 using the same `poly_mul_negacyclic` used everywhere else. Add a regression test comparing RGSW produced by direct encryption vs RLWE-to-RGSW conversion -- the external product results should match (up to noise).

**Detection:** Direct comparison: encrypt a known bit b as RGSW using both methods, then compute an external product with a known RLWE ciphertext. If the results differ by more than noise, the S^2 computation is wrong.

**Confidence:** MEDIUM -- the formula is clear in the paper but the "S^2" notation is a known trap.

**Phase impact:** Phase 5 (Query Decompression).

---

### Pitfall 11: Database Encoding Index Arithmetic

**What goes wrong:** VIA-C encodes the database as an I x J matrix over R_{n1,p}. Each cell packs d = n1/n2 original records using ring embedding. The paper (pages 9 and 14) specifies:

`db[i,j] = iota^{n2->n1}((X_{kIJ+iJ+j})_{k in [n1/n2]})`

The record index `idx` decomposes as `idx = gamma * I * J + alpha * J + beta` where:
- alpha in [I] selects the row (used by DMux)
- beta in [J] selects the column (used by CMux)
- gamma in [n1/n2] selects the sub-ring slot (used by CRot)

Getting this decomposition wrong means records are stored in wrong cells. The cryptographic operations all succeed, but the plaintext is the wrong database record.

**Why it happens:** The packing order involves three levels of indexing. The records are interleaved: record 0 and record IJd go in the same cell but different sub-ring slots. The order must match between encoding (SetupDB) and query generation (Query's index decomposition).

**Consequences:** Wrong records are retrieved. The cryptographic operations succeed (decryption works, noise is within bounds), but the plaintext is the wrong record. This is a logic bug, not a crypto bug, and is especially tricky to debug.

**Prevention:** Derive the index decomposition directly from the paper and verify with the concrete example in Figure 3 (N=128, I=8, J=8, d=4):
```python
def decompose_index(idx: int, I: int, J: int, d: int) -> tuple[int, int, int]:
    """Decompose record index into (alpha, beta, gamma)."""
    gamma = idx // (I * J)
    alpha = (idx % (I * J)) // J
    beta = idx % J
    return alpha, beta, gamma
```

**Detection:** Create a small database (e.g., N=128) with records equal to their index. Encode, query each index, recover, and verify the correct index is returned for ALL indices.

**Confidence:** HIGH -- the index decomposition is specified in the paper but involves a non-obvious three-level packing.

**Phase impact:** Phase 6 (Database Encoding and VIA-C Setup/Query).

---

### Pitfall 12: Multiple Gadget Parameter Sets Must Not Be Mixed

**What goes wrong:** VIA-C uses DIFFERENT gadget parameters for different operations. The VIA paper (Section 5.1, Appendix B) and C++ reference define at minimum:
- GADGET1 (base B1, depth l1) -- for RGSW of DMux control bits
- GADGET2 (base B2_1/B2_2, depth l2_1/l2_2) -- for RGSW of CMux selection bits (different params for the two RLev components)
- GADGET_RSK (base B_rsk, depth l_rsk) -- for ring-switching key
- GADGET_CONV -- for LWE-to-RLWE conversion key-switching keys

Using the wrong gadget parameters for an operation (e.g., decomposing with GADGET1 params but reconstructing with GADGET2 params) produces wrong results.

**Why it happens:** The C++ reference defines 6+ gadget parameter sets as compile-time constants. Each is used in a specific context. The paper uses generic notation "B, l" in algorithm descriptions, relying on context to determine which specific parameters apply.

**Consequences:** External products produce incorrect results. CMux/DMux select wrong branches. The failure is not immediately obvious because the output is a valid-looking ciphertext -- just encrypting the wrong value.

**Prevention:** Attach gadget parameters to the ciphertext types that use them. An RLev ciphertext should carry its base B and depth l. Never pass gadget parameters separately when they can be inferred from the ciphertext. Enumerate all parameter sets in PIRParams with names matching the paper.

**Detection:** External product output decrypts to wrong value. Decompose-then-reconstruct test fails.

**Confidence:** HIGH -- directly observed in VIA C++ reference header files.

**Phase impact:** Phase 3 (Gadget Decomposition) and all phases using external products.

---

### Pitfall 13: Sample Extraction Sign Convention for Negacyclic Rings

**What goes wrong:** Sample extraction (page 6 of VIA paper) converts RLWE ciphertext (A, B) encrypting M = sum(m_i * X^i) into an LWE ciphertext of m_0. The extracted LWE ciphertext is:

`Extr(c) = (a_0, -a_{n-1}, -a_{n-2}, ..., -a_1, b_0)`

under key `(s_0, s_1, ..., s_{n-1})`. The negation of a_1 through a_{n-1} arises from the negacyclic structure. Forgetting these negations produces an LWE ciphertext under the wrong effective key.

**Why it happens:** The negation arises because expanding the ring inner product `<A, S>` in R_{n,q} = Z_q[X]/(X^n+1) gives: the constant term of A*S involves `a_0*s_0 + a_1*s_{n-1}*(-1) + a_2*s_{n-2}*(-1) + ...` due to negacyclic wrap-around. The standard LWE form requires positive dot product, so the A coefficients must be negated.

**Prevention:** Follow the paper's formula exactly. Test by extracting from a known RLWE ciphertext and decrypting the LWE result.

**Detection:** Extract LWE sample, decrypt using expanded key `(s_0, s_1, ..., s_{n-1})`, verify it equals the constant term of the RLWE plaintext.

**Confidence:** HIGH -- standard formula, but the negation pattern is a well-known trap.

**Phase impact:** Phase 5 (RLWE-to-MLWE Extraction).

---

## Minor Pitfalls

Issues that cause inconvenience, performance problems, or subtle bugs caught by reasonable testing.

---

### Pitfall 14: Python Performance Cliff with Large Polynomial Degrees

**What goes wrong:** Schoolbook polynomial multiplication in R_{n,q} requires O(n^2) coefficient multiplications. For production parameters (n1=2048, q1 is 75-bit), a single polynomial multiplication requires ~4 million big-integer multiplications. The VIA-C answer pipeline performs hundreds of polynomial multiplications. At production parameters, a single PIR query could take hours in pure Python, vs ~20 seconds in the VIA C++ reference with AVX-512.

**Why it happens:** Python's interpreter overhead is ~100ns per operation. With 4M operations per multiplication and hundreds of multiplications in the pipeline, the total is enormous. This is explicitly accepted as a tradeoff ("correctness over performance"), but the magnitude needs to be understood and planned for.

**Prevention:**
- Define small test parameters (n=64 or 128, small q) for development and CI
- Reserve production parameter tests for nightly/weekend runs
- Consider optional numpy vectorization of the inner multiplication loop
- Consider `gmpy2` for ~2x speedup on large integer arithmetic (integers > 20 digits)
- Profile early: time a single polynomial multiplication at target parameters on day one

**Detection:** Time a single multiplication at production parameters. If it exceeds 1 second, plan accordingly for the pipeline's ~100+ multiplications.

**Confidence:** HIGH -- well-understood Python limitation.

**Phase impact:** Phase 1 (Polynomial Ring). Must establish test parameter sets.

---

### Pitfall 15: CRT Representation Is Unnecessary in Python

**What goes wrong:** The VIA C++ reference MUST use CRT representation (q1 = q1,1 * q1,2 with separate arithmetic mod each prime) because C++ `uint64_t` cannot hold 75-bit values. It is tempting to replicate this CRT approach in Python. However, Python's arbitrary-precision integers handle 75-bit moduli natively -- CRT adds complexity without benefit for a reference implementation.

**Why it happens:** Direct porting from the C++ reference without considering that Python does not have the same hardware integer width constraints.

**Consequences:** Unnecessary complexity. CRT reconstruction bugs (wrong modular inverses, wrong intermediate products). CRT does not affect correctness of the abstraction, but it adds code that serves no purpose and introduces additional error surface.

**Prevention:** Work directly with Python integers mod q1. CRT is an optimization for fixed-width hardware integers. Document CRT as an optimization that optimized implementations would use, but keep it out of the reference.

**Detection:** N/A -- this is a design decision, not a bug.

**Confidence:** HIGH -- Python integer arbitrary precision is well-documented.

**Phase impact:** Phase 1 (Polynomial Ring) -- design decision.

---

### Pitfall 16: Controlled Rotation Monomial Multiplication Period

**What goes wrong:** CRot requires multiplication by X^{-gamma} in R_{n,q}. In the negacyclic ring, X^n = -1, so X^{2n} = 1 (the period is 2n, not n). Multiplication by X^k is a cyclic shift with sign flips for wrapped coefficients:
- X^k * f: shift coefficients right by k, negate the ones that wrap past degree n-1
- X^{-k}: equivalent to X^{2n-k}

Getting the period wrong (using n instead of 2n) or the sign pattern wrong for wrapped coefficients causes CRot to produce wrong rotations.

**Prevention:**
```python
def poly_mul_x_pow(f: list[int], k: int, n: int, q: int) -> list[int]:
    """Multiply f by X^k in Z_q[X]/(X^n+1). Period is 2n."""
    k = k % (2 * n)
    result = [0] * n
    for i in range(n):
        dest = i + k
        if dest < n:
            result[dest] = f[i]
        elif dest < 2 * n:
            result[dest - n] = (q - f[i]) % q  # negate
        else:
            result[dest - 2 * n] = f[i]  # double wrap, back to positive
    return result
```

**Detection:** Verify X^n * f = -f and X^{2n} * f = f for random f. Verify X^{-gamma} * X^gamma * f = f.

**Confidence:** MEDIUM -- standard but the period-2n behavior is a subtlety.

**Phase impact:** Phase 4 (CRot) and Phase 6 (VIA-C Answer step 6).

---

### Pitfall 17: Deterministic Test Vector Reproducibility

**What goes wrong:** The project requires deterministic test vectors with fixed seeds for cross-implementation validation. Python's `random` module and `numpy.random` may produce different sequences across versions. More critically, the ORDER of random number consumption must be specified exactly -- if two implementations sample A before E vs E before A in encryption, they produce different ciphertexts with the same seed.

**Why it happens:** Deterministic test vectors require that every random number is consumed in exactly the same order. The VIA C++ reference uses specific RNG distributions; reproducing them exactly in Python requires matching the algorithm.

**Consequences:** Test vectors from the Python reference cannot be validated by other implementations, defeating the core project goal.

**Prevention:** Use SHAKE-256 counter mode (following the rms24-plinko-spec PRG pattern) for ALL deterministic randomness in test vectors. SHAKE-256 is standardized (NIST FIPS 202) and produces identical output across any implementation. Specify the exact sampling order in Protocol interface documentation.

**Detection:** Generate test vectors on multiple platforms and Python versions; verify they match.

**Confidence:** MEDIUM -- the challenge is well-understood but requires careful specification.

**Phase impact:** Phase 7 (Test Vectors and Cross-Implementation Validation).

---

### Pitfall 18: Python `//` Floor Division vs C++ Truncation Division

**What goes wrong:** Python's `//` rounds toward negative infinity: `-7 // 2 == -4`. C++'s `/` truncates toward zero: `-7 / 2 == -3`. When porting formulas from the C++ reference that involve centered (negative) values, this difference causes off-by-one errors.

**Prevention:** When centered arithmetic requires truncation-toward-zero behavior, use `int(a / b)` or `math.trunc(a / b)` instead of `a // b`. Document which convention each function uses. In practice, most formulas in the VIA paper use rounding (which is neither floor nor truncation), so this mainly affects direct C++ ports.

**Detection:** Test with negative values near division boundaries.

**Confidence:** HIGH -- well-known Python/C++ difference.

**Phase impact:** All phases involving porting from C++ reference.

---

## Phase-Specific Warnings

| Phase Topic | Likely Pitfall | Mitigation |
|-------------|---------------|------------|
| Polynomial Ring (Phase 1) | `galois` library cannot represent Z_q[X]/(X^n+1) for composite q | Use pure Python implementation; abandon `galois` dependency (Pitfall 1) |
| Polynomial Ring (Phase 1) | Negacyclic sign error in multiplication | Test X^n = -1 algebraic identity (Pitfall 2) |
| Polynomial Ring (Phase 1) | Coefficient centering confusion | Define explicit `center()` function, use consistently (Pitfall 3) |
| Polynomial Ring (Phase 1) | CRT adds unnecessary complexity in Python | Work directly mod q, skip CRT (Pitfall 15) |
| RLWE Encryption (Phase 2) | Decryption fails for negative noise | Test with multiple random seeds (Pitfall 3) |
| RLWE Encryption (Phase 2) | Delta = floor(q/p) must track current modulus | Attach modulus to ciphertext type |
| Gadget Decomposition (Phase 3) | Signed balanced carry propagation errors | Test algebraic reconstruction (Pitfall 5) |
| Gadget Decomposition (Phase 3) | Multiple gadget parameter sets mixed up | Attach params to RLev type (Pitfall 12) |
| Modulus Switching (Phase 3) | Floating-point rounding or asymmetric moduli | Pure integer arithmetic; test asymmetric case (Pitfall 4) |
| CMux/DMux (Phase 4) | Bit reversal for tree selection | Test all indices for small trees (Pitfall 8) |
| Ring Switching (Phase 4) | Embedding/projection index errors | Test pi(iota(f)) = f identity (Pitfall 6) |
| CRot (Phase 4) | Monomial multiplication period is 2n not n | Test X^{2n} = 1 (Pitfall 16) |
| LWE-to-RLWE (Phase 5) | Key alignment across 2 log n steps | Test each step with encrypt/convert/decrypt (Pitfall 9) |
| RLWE-to-RGSW (Phase 5) | S^2 = ring product, not coefficient-wise | Compare with direct RGSW encryption (Pitfall 10) |
| Sample Extraction (Phase 5) | Negacyclic sign convention in extraction | Test extract then LWE decrypt (Pitfall 13) |
| Database Encoding (Phase 6) | Index decomposition (alpha, beta, gamma) | Test all indices for small DB (Pitfall 11) |
| VIA-C Answer (Phase 6) | Accumulated noise exceeds budget | Measure noise at each step (Pitfall 7) |
| Test Vectors (Phase 7) | RNG sampling order diverges | SHAKE-256 counter mode (Pitfall 17) |
| Performance (All phases) | Pure Python too slow for production params | Small test params for dev; production for CI (Pitfall 14) |
| Porting from C++ | Floor vs truncation division | Use rounding where paper specifies (Pitfall 18) |

---

## Sources

### Directly verified (HIGH confidence)
- VIA paper: `refs/2025-2074-3.pdf` (Liu, Wang, Zhang 2025) -- Algorithm definitions (pages 6-14), parameter choices (pages 16-17), noise analysis (Appendix B)
- VIA C++ reference: `refs/VIA/src/functions.cpp` -- modSwitch bug (line 282), gadget decomposition technique (lines 176-243), ring_embed/ring_project (lines 246-277), centering patterns (lines 8-136)
- VIA C++ reference: `refs/VIA/src/FHE_LWE.cpp` -- CRT decomposition, encryption, RLev/RGSW construction
- Respire Rust reference: `refs/respire/src/math/gadget.rs` -- IntModDecomposition with negate_all approach (lines 64-129)
- Respire Rust reference: `refs/respire/src/math/int_mod_cyclo.rs` -- project_dim/include_dim (lines 332-350), negacyclic reduction in From<IntModPoly> (lines 59-71)
- Respire Rust reference: `refs/respire/src/pir/respire.rs` -- modulus scaling with u128 intermediates (lines 1071-1098)
- `galois` library documentation: [mhostetter.github.io/galois/latest/](https://mhostetter.github.io/galois/latest/) -- GF(p^m) only, no ring support

### Literature references (MEDIUM confidence)
- [Negacyclic Polynomial Multiplication](https://www.jeremykun.com/2022/12/09/negacyclic-polynomial-multiplication/) -- Sign handling, FFT precision issues
- [The Gadget Decomposition in FHE](https://www.jeremykun.com/2021/12/11/the-gadget-decomposition-in-fhe/) -- Range limitations, carry propagation, max representable value
- [Modulus Switching in LWE](https://www.jeremykun.com/2022/07/16/modulus-switching-in-lwe/) -- Rounding error analysis, message representation loss, coordinate dependencies
- [Key Switching in LWE](https://www.jeremykun.com/2022/08/29/key-switching-in-lwe/) -- Gadget decomposition necessity, parameter tradeoffs, noise without decomposition
- [Efficient Homomorphic Conversion Between (Ring) LWE Ciphertexts](https://eprint.iacr.org/2020/015.pdf) -- LWE-to-RLWE noise variance bounds

### General references (LOW-MEDIUM confidence)
- [gmpy2 documentation](https://gmpy2.readthedocs.io/en/latest/overview.html) -- ~2x speedup for integers > 20 digits
- [NumPy integer overflow issue #5435](https://github.com/numpy/numpy/issues/5435) -- Fixed-width overflow risk if numpy used for coefficients
