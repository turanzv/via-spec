# Feature Landscape

**Domain:** Lattice-based PIR reference specification (VIA-C scheme)
**Researched:** 2026-03-08

## Table Stakes

Features users expect. Missing = the spec is useless as a reference or test target.

### Cryptographic Primitive Abstractions

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Polynomial ring type (`R_{n,q}`) with add, multiply, mod reduction | Every operation in VIA-C is over `Z_q[X]/(X^n+1)`. Without this, nothing else works. | Med | Negacyclic semantics (X^n = -1). Must support configurable n (power of 2) and q. Schoolbook multiply is fine for reference impl. |
| RLWE encryption/decryption (KeyGen, Ecd, Enc, Dec) | The fundamental encryption primitive. Paper defines 5 operations (ParamGen, KGen, Ecd, Enc, Dec). Every ciphertext in VIA-C is built on this. | Med | Enc produces (A, AS+E+M) tuple. Dec computes floor((B-AS)/Delta). Delta = ceil(q/p) scaling. |
| RLev ciphertext type | Intermediate ciphertext between RLWE and RGSW. Used in gadget product, key-switching, RLWE-to-RGSW conversion. Paper Section 2.2. | Low | Tuple of l RLWE ciphertexts at gadget-scaled messages. |
| RGSW ciphertext type | Enables homomorphic multiplication via external product. Used for CMux/DMux control bits. Paper Section 2.2. | Low | Pair of RLev samples: RLev(-SM) x RLev(M). |
| Approximate gadget decomposition | Core operation for gadget product and external product. Paper Section 2.2 uses signed balanced representation. | Med | Configurable base B and depth l. Decomp(M) = (M_1, ..., M_l) where M ~ sum(M_i * q/B^i). |
| Gadget product | Maps plaintext * RLev -> RLWE. Building block for external product. | Low | M_1 odot c_hat = inner_product(Decomp(M_1), c_hat). |
| External product | Maps RGSW * RLWE -> RLWE. Core homomorphic multiplication primitive. Used in CMux, DMux. | Low | C boxdot c = A odot c_hat_1 + B odot c_hat_2. |
| Modulus switching | Rescales ciphertexts from q1 to q2 with rounding. Used twice in VIA-C Answer (steps 3 and 6). | Low | ModSwitch(c) = (round(q2*A/q1), round(q3*B/q1)). |

### Homomorphic Building Blocks

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| CMux gate (1-out-of-2 multiplexer) | Homomorphic conditional selection. Algorithm 1 in paper. Used for column selection in Answer step 5. | Low | CMux(C, c0, c1) = c0 + C boxdot (c1 - c0). |
| 1-out-of-2^m CMux (Algorithm 1) | Recursive binary tree selection over encrypted select bits. Core of column dimension processing. | Med | Loop: for each level, apply CMux pairwise. m levels, 2^(m-1) operations per level. |
| DMux gate (1-to-2 demultiplexer) | Homomorphic signal routing. Used for row selection in Answer step 2. | Low | DMux(C, c) = (c - C boxdot c, C boxdot c). |
| 1-to-2^m DMux (Algorithm 2) | Recursive binary tree distribution over encrypted control bits. Creates encrypted one-hot vector for row dimension. | Med | Loop: for each level, apply DMux. Produces 2^m outputs with exactly one non-zero. |
| Ring embedding (iota) and projection (pi) | Maps between R_{n2} and R_{n1} where n2 divides n1. Required for database encoding and ring switching. | Med | iota: coefficients spread by factor d=n1/n2. pi: extract d sub-polynomials. |
| Ring switching with key | Switches RLWE ciphertext from R_{n1} key to R_{n2} key using ring-switching key (RLev). Response compression depends on this. | Med | RingSwitch(c, rsk) via gadget product + projection. |
| CRot -- Controlled Rotation | Homomorphic rotation using RGSW-encrypted rotation bits. Selects specific coefficient from packed polynomial. | Med | CRot(C_rot, c) = RLWE(M * X^(-sum gamma_i * 2^i)). VIA-C uses this instead of direct rotation ciphertext. |

### VIA-C Protocol Operations

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Database encoding (SetupDB) | Arranges N records as I x J matrix over R_{n1,p} using ring embedding. Without this, nothing to query. | Med | db[i,j] = iota((X_{kIJ+iJ+j})_{k in [n1/n2]}). Maps flat records into ring elements. |
| VIA-C Setup | Generates secret keys (s, S1, S2), query compression keys, response compression key. | Med | Calls QueryCompSetup + RespCompSetup. Outputs (pp_qck, pp_rck) as public params. |
| VIA-C Query | Converts index -> compressed LWE ciphertexts via QueryComp. | Med | Decomposes index into (alpha, beta, gamma) for row/col/rotation, encrypts as LWE samples. |
| VIA-C Answer (7-step pipeline) | The full server-side computation: QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp. | High | This is the heart of the protocol. Each step must match paper's Figure 8 exactly. |
| VIA-C Recover | Client decrypts compressed answer to get plaintext record. | Low | RespCompRecover: decrypt and round to get record in R_{n2,p}. |
| PIR Protocol interfaces (PIRClient, PIRServer, PIRParams) | Follows rms24-plinko-spec pattern. Enables interchangeable implementations. | Low | typing.Protocol classes. Must have Setup, Query, Answer, Recover. PIRModule with create_params factory. |

### LWE-to-RLWE Conversion (VIA-C specific)

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| MLWE ciphertext type | VIA-C's LWE-to-RLWE conversion goes through MLWE intermediaries. Needed for query decompression. | Med | (m,n)-MLWE: key is m polynomials in R_{n,q}^m, ciphertext is (A, B) in R_{n,q}^{m+1}. |
| MLWE-to-MLWE conversion (Conv_d) | Fundamental building block of LWE-to-RLWE. Converts (md,n)-MLWE to (m,nd)-MLWE via embedding + key switching. | High | Requires d key-switching keys. Paper Section 4.1, Lemma 4.1. |
| LWE-to-RLWE conversion | Iterative application of MLWE-to-MLWE to go from LWE (rank-n, dim-1) to RLWE (rank-1, dim-n). Needs 2 log n key-switching operations. | High | Paper Section 4.1. Core innovation of VIA-C. This is the most complex single operation. |
| RLWE-to-RGSW conversion | Converts RLWE ciphertext to RGSW using gadget product with RLev(S^2). Needed in QueryDecomp. | Med | RLWEtoRGSW(c, c_hat) = (B,0) + A odot c_hat where c_hat = RLev(S^2). From Spiral [14]. |

### Query and Response Compression

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| QueryCompSetup | Generates LWE-to-RLWE conversion keys and RLWE-to-RGSW key. Offline phase. | Med | Produces c_hat_toRLWE (key-switching keys for 2 log n steps) and c_hat_toRGSW (RLev of S^2). |
| QueryComp | Compresses query bits into O(log N) LWE ciphertexts. Each LWE sample is a single element in Z_q. | Med | Encrypts control/select/rotation bits at gadget-scaled levels. |
| QueryDecomp | Server decompresses LWE query back to RGSW ciphertexts via LWE-to-RLWE + RLWE-to-RGSW. | High | Most complex server-side step. Applies LWEtoRLWE to each LWE sample, then RLWEtoRGSW. |
| RespCompSetup | Generates ring-switching key from S1 to S2. | Low | Single call to GenRsk. |
| RespComp | Compresses answer via ModSwitch + RingSwitch. Reduces ciphertext from R_{n1,q2} to R_{n2,q3}. | Med | ModSwitch_{q3,q3} then RingSwitch. |
| RespCompRecover | Client decrypts compressed answer. | Low | Floor(p * (B' - floor(q4*A'*S2/q3)) / q4). |

### Parameterization

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Configurable PIRParams dataclass | All parameters (n1, n2, q1-q4, p, gadget bases/depths, distributions) in one place. Implementers need to know what knobs exist. | Med | Must match paper's parameter structure. Key: moduli chain q1>q2>q3>q4>p, polynomial degrees n1>n2 with n2|n1. |
| Named parameter presets | Working parameter sets that pass correctness tests. Without these, implementers have no starting point. | Med | At minimum: a small/toy preset for fast tests and a realistic preset matching paper's Section 5.1 parameters. |
| Security parameter lambda | Drives modulus/dimension selection. Paper targets 110-bit classical security via lattice estimator. | Low | Not the spec's job to validate security -- just parameterize correctly. |

### Test Suite

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Unit tests for every primitive | Ring arithmetic, encryption roundtrip, gadget decomposition, each building block independently. Without these, debugging is impossible. | Med | Each primitive needs at least: basic correctness, edge cases, algebraic properties (commutativity, associativity for ring ops). |
| Component integration tests | Tests that verify pairs of operations work together: encrypt->decrypt roundtrip, CMux selects correct branch, DMux routes correctly. | Med | Critical: these catch interface mismatches between components. |
| End-to-end PIR correctness test | Setup -> Query -> Answer -> Recover returns correct record. The ultimate smoke test. | Med | Must work with both toy and realistic parameters. Random index selection. |
| Cross-implementation test vectors | Deterministic outputs with fixed seeds. Any implementation in any language can validate against these. | High | Requires deterministic RNG seeding throughout. Must cover: ring ops, encryption, each building block, full protocol roundtrip. This is the spec's highest-value deliverable. |

### Documentation and Examples

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Demo script | End-to-end usage example showing Setup -> Query -> Answer -> Recover. Analogous to rms24-plinko-spec/demo.py. | Low | Include timing, communication size reporting. |
| Paper-to-code mapping comments | Comments linking each function/class to the paper's definition, algorithm number, or equation. | Low | E.g., "# Algorithm 1: 1-out-of-2^m CMux (Section 3, Figure 2)". Critical for reviewers. |
| OPT/SEC annotations | rms24-plinko-spec convention: `# OPT:` marks optimization opportunities, `# SEC:` marks security notes. | Low | Helps implementers understand what to change vs. what to preserve. |

## Differentiators

Features that set this spec apart from ad-hoc implementations. Not expected, but significantly increase value.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Protocol-based interfaces at every abstraction level | `typing.Protocol` for Ring, RLWE, RLev, RGSW, CMux, DMux, etc. Enables drop-in replacement of any layer with an optimized version. No other lattice PIR implementation does this. | Med | Key insight from rms24-plinko-spec pattern. Structural typing means no inheritance required. An NTT-accelerated ring impl just needs to satisfy the same Protocol. |
| Layered Protocol hierarchy | Separate Protocol definitions for: (1) Ring operations, (2) RLWE encryption, (3) Homomorphic ops (CMux/DMux), (4) Conversion ops (LWE-to-RLWE), (5) Compression, (6) PIR protocol. Each layer testable independently. | Med | Enables incremental optimization: replace ring layer with NTT without touching anything above. |
| Gadget parameter sensitivity tests | Tests showing how gadget base B and depth l affect correctness (noise growth). Helps implementers choose parameters. | Med | Run encrypt-decrypt roundtrip with varying B, l. Show where correctness breaks. Demonstrates noise budget empirically without formal analysis. |
| Intermediate value test vectors | Not just input/output KATs, but vectors capturing intermediate state at each step of the Answer pipeline. | High | E.g., after DMux: expected ciphertext values. After ModSwitch: expected values. After FirstDim: expected values. Enormously helpful for debugging partial implementations. |
| Noise growth observability | Helper functions that compute actual noise in a ciphertext given the secret key. Not part of the protocol, but invaluable for debugging. | Med | `measure_noise(ciphertext, secret_key) -> float`. Only possible because we have the secret key in test context. |
| Algorithm-to-test traceability | Each test explicitly references which paper algorithm/theorem it validates. | Low | Test docstrings like "Validates Algorithm 2 (1-to-2^m DMux) from Section 3". |
| Small-parameter fast test mode | Parameter presets with tiny n (e.g., 16 or 32) and small q that run in seconds, enabling rapid TDD during implementation. | Med | VIA C++ uses n1=2048, n2=512. A test preset with n1=64, n2=16 would run 1000x faster. Must still be mathematically correct (just not secure). |
| Configurable error distributions | Protocol interface for sampling (discrete Gaussian, uniform bounded, ternary). Reference impl provides all three. | Med | Paper uses different distributions for different keys/errors. Making this swappable helps implementers experiment. |
| Communication size computation | Functions that calculate query size, answer size, public parameter size for given params. Matches paper's Table 1-4. | Low | Helps implementers verify their wire format matches expectations. |

## Anti-Features

Features to explicitly NOT build. Including any of these would harm the spec's value.

| Anti-Feature | Why Avoid | What to Do Instead |
|--------------|-----------|-------------------|
| NTT-accelerated polynomial multiplication | Performance optimization that obscures the mathematical operations. Schoolbook multiply is O(n^2) but crystal clear. An NTT ring impl can be swapped in via Protocol interface. | Use schoolbook multiplication in reference impl. Mark with `# OPT: NTT would reduce this from O(n^2) to O(n log n)`. |
| SIMD/AVX intrinsics or parallelism | Reference spec must be readable line-by-line. VIA C++ uses Intel HEXL for AVX512 -- that's the optimized impl's job. | Sequential pure Python. Mark hot loops with `# OPT: parallelize`. |
| CRT (Chinese Remainder Theorem) representation | VIA C++ splits q1 into q1_1 * q1_2 and works in CRT domain for efficiency. This is a performance technique that hides the math. | Work with full modulus q directly. Note CRT as optimization opportunity. |
| Noise budget formal analysis | Noise analysis belongs in the paper (Appendix B). The spec validates correctness empirically. Reimplementing noise tracking adds complexity without helping implementers. | Provide `measure_noise()` helper for empirical observation. Link to paper's Appendix B for formal analysis. |
| Constant-time implementation | Side-channel resistance is critical for production but irrelevant for a reference spec. It makes code harder to read. | Note in documentation that production implementations must be constant-time. |
| Key serialization / wire format | Serialization is implementation-specific. The spec defines semantics, not encoding. | Define what the data structures contain. Leave serialization to implementations. |
| Comprehensive benchmarking framework | Performance numbers from pure Python are meaningless for real-world assessment. | Include basic timing in demo.py for rough orientation. Paper's Section 5 has real benchmarks. |
| VIA (no offline communication variant) | Scope creep. VIA uses RGSW queries directly (no compression). Different protocol flow. | Design abstractions to support VIA later (ring ops, CMux/DMux, etc. are shared). Do not implement VIA Setup/Query/Answer/Recover. |
| VIA-B (batch query variant) | Scope creep. VIA-B adds homomorphic repacking (MLWEs-to-RLWE conversion). Different Answer pipeline. | Note that LWE-to-RLWE conversion generalizes to MLWEs-to-RLWE. Leave extensibility hooks but do not implement. |
| Blinded extraction variant | Additional complexity (sample extraction, LWE answer format). Paper Section 3.2. Not needed for core VIA-C correctness. | Design Answer pipeline to be extensible. Note blinded extraction as future work. |

## Feature Dependencies

```
Polynomial Ring (R_{n,q})
  |
  +---> RLWE Encryption (KeyGen, Ecd, Enc, Dec)
  |       |
  |       +---> Gadget Decomposition
  |       |       |
  |       |       +---> RLev Ciphertext
  |       |       |       |
  |       |       |       +---> Gadget Product
  |       |       |       |       |
  |       |       |       |       +---> External Product
  |       |       |       |       |       |
  |       |       |       |       |       +---> CMux Gate
  |       |       |       |       |       |       |
  |       |       |       |       |       |       +---> 1-out-of-2^m CMux
  |       |       |       |       |       |
  |       |       |       |       |       +---> DMux Gate
  |       |       |       |       |       |       |
  |       |       |       |       |       |       +---> 1-to-2^m DMux
  |       |       |       |       |       |
  |       |       |       |       |       +---> RLWE Key Switching
  |       |       |       |       |
  |       |       |       |       +---> RLWE-to-RGSW Conversion
  |       |       |       |
  |       |       |       +---> RGSW Ciphertext
  |       |       |
  |       |       +---> Ring Switching (via gadget product + projection)
  |       |
  |       +---> Modulus Switching
  |       |
  |       +---> MLWE Ciphertext Type
  |               |
  |               +---> MLWE Embedding
  |               +---> MLWE-to-MLWE Conversion
  |                       |
  |                       +---> LWE-to-RLWE Conversion
  |
  +---> Ring Embedding (iota) / Projection (pi)
          |
          +---> Database Encoding (SetupDB)

--- Query Compression (depends on: LWE-to-RLWE, RLWE-to-RGSW, RLWE Enc) ---
QueryCompSetup -> QueryComp -> QueryDecomp

--- Response Compression (depends on: Ring Switching, Modulus Switching) ---
RespCompSetup -> RespComp -> RespCompRecover

--- CRot (depends on: External Product, RGSW) ---
CRot

--- VIA-C Protocol (depends on: ALL above) ---
SetupDB
Setup (QueryCompSetup + RespCompSetup)
Query (QueryComp)
Answer (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp)
Recover (RespCompRecover)

--- Test Infrastructure (depends on: primitives first, protocol last) ---
Ring Tests -> RLWE Tests -> Building Block Tests -> Conversion Tests -> Protocol Tests -> E2E Tests -> Test Vectors
```

## MVP Recommendation

Prioritize building bottom-up along the dependency chain. The spec's value is only realized when the full roundtrip works.

**Phase 1 -- Foundation (build first):**
1. Polynomial ring type with full arithmetic
2. RLWE encryption/decryption with roundtrip tests
3. Gadget decomposition
4. RLev, RGSW ciphertext types
5. Gadget product, external product

**Phase 2 -- Homomorphic building blocks:**
1. CMux gate and 1-out-of-2^m CMux
2. DMux gate and 1-to-2^m DMux
3. Modulus switching
4. Ring embedding/projection
5. Ring switching

**Phase 3 -- VIA-C specific operations:**
1. MLWE types and LWE-to-RLWE conversion
2. RLWE-to-RGSW conversion
3. CRot (Controlled Rotation)
4. Query compression (Setup, Comp, Decomp)
5. Response compression (Setup, Comp, Recover)

**Phase 4 -- Protocol integration:**
1. Database encoding (SetupDB)
2. PIR Protocol interfaces
3. VIA-C Setup, Query, Answer, Recover
4. End-to-end correctness tests
5. Cross-implementation test vectors
6. Demo script

**Defer:**
- VIA (no offline) variant: Abstractions support it, but protocol not implemented
- VIA-B (batch) variant: Requires homomorphic repacking, separate milestone
- Blinded extraction: Optional VIA-C enhancement, not core protocol
- Noise analysis tooling: Nice to have, not required for correctness validation

## Sources

- VIA paper (Liu, Wang, Zhang 2025): `refs/2025-2074-3.pdf` -- PRIMARY source for all algorithm definitions, ciphertext types, protocol flow, parameter selection
- VIA C++ implementation: `refs/VIA/` -- Reference for concrete parameter values, ciphertext type structure (RlweSample, RgswSample, RlevSample, LweSample), and VIA-C client/server flow
- Respire Rust implementation: `refs/respire/` -- Reference for PIR trait design, parameter factory patterns, response compression architecture, and test harness structure
- rms24-plinko-spec: `refs/rms24-plinko-spec/` -- PRIMARY source for Protocol-based interface pattern, test structure, demo script conventions, OPT/SEC annotation convention
- [NIST PQC KAT specification](https://csrc.nist.gov/CSRC/media/Projects/Post-Quantum-Cryptography/documents/example-files/kat.pdf) -- KAT structure: fixed randomness, separate KATs per operation (keygen, encrypt, decrypt)
- [NIST PQC API notes](https://csrc.nist.gov/csrc/media/Projects/post-quantum-cryptography/documents/archive/api-notes-sept2017.pdf) -- Standardized API patterns for cryptographic primitives
- [TFHE Deep Dive - Ciphertext Types](https://www.zama.org/post/tfhe-deep-dive-part-1) -- GLWE/GGSW/GLev abstraction hierarchy for LWE/RLWE/RGSW ciphertexts
- [Hypothesis property-based testing](https://hypothesis.readthedocs.io/en/latest/) -- Property-based testing framework for algebraic property verification
