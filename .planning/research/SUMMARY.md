# Project Research Summary

**Project:** VIA-C PIR Reference Specification
**Domain:** Lattice-based Private Information Retrieval (homomorphic encryption)
**Researched:** 2026-03-08
**Confidence:** HIGH

## Executive Summary

VIA-C is a lattice-based Private Information Retrieval protocol built on Ring-LWE encryption with query and response compression. The specification's job is to be a readable, correct, pure-Python reference implementation that any language can validate against via deterministic test vectors. Experts build this kind of cryptographic reference spec bottom-up along the mathematical dependency chain: polynomial ring arithmetic first, then RLWE encryption, then homomorphic building blocks (CMux/DMux gates), then the novel VIA-C conversion and compression operations, and finally the full protocol pipeline. The existing rms24-plinko-spec provides an excellent structural template using `typing.Protocol` interfaces and `@dataclass` types with zero external math dependencies.

The recommended approach is a pure-Python implementation with no external dependencies beyond the standard library. This is a forced choice, not just a preference: the `galois` library cannot represent Z_q for composite moduli (VIA-C uses 75-bit composite q1), numpy's float64 has insufficient precision for 75-bit coefficients, and SageMath is not pip-installable. Python's arbitrary-precision integers handle all modulus sizes natively, and schoolbook polynomial multiplication -- while O(n^2) -- is perfectly readable and correct. The spec should use `typing.Protocol` at every abstraction boundary so that an optimized NTT-backed ring implementation can be swapped in without changing anything above it.

The primary risks are (1) subtle sign errors in negacyclic polynomial reduction that silently corrupt all downstream operations, (2) coefficient centering bugs where unsigned/signed representation confusion causes intermittent decryption failures, (3) noise budget exhaustion across the 7-step Answer pipeline where small per-step errors compound into total failure, and (4) the LWE-to-RLWE conversion cascade (22 key-switching steps for n=2048) where any key alignment error produces garbage. All four risks are mitigated by building bottom-up with rigorous algebraic property tests at each layer before proceeding to the next. An empirical `measure_noise()` diagnostic function is essential for debugging the pipeline even though formal noise analysis is out of scope.

## Key Findings

### Recommended Stack

The entire library has zero runtime dependencies -- pure Python stdlib only. Dev dependencies are pytest (test runner), hypothesis (property-based testing for algebraic invariants), and mypy (static type checking for Protocol conformance). This matches the rms24-plinko-spec pattern exactly.

**Core technologies:**
- **Pure Python ring arithmetic** -- R_{n,q} = Z_q[X]/(X^n+1) via schoolbook multiplication. Python's arbitrary-precision integers handle 75-bit moduli natively. No library can do this correctly (galois: fields only; numpy: 53-bit float precision; sympy: too slow; SageMath: not pip-installable).
- **typing.Protocol + @dataclass(frozen=True)** -- structural subtyping interfaces at every layer boundary, immutable ciphertext types. Direct match with rms24-plinko-spec.
- **SHAKE-256 counter-mode PRG** -- deterministic random number generation for cross-implementation test vectors. Standardized XOF (NIST SP 800-185), produces identical output in any language. Same pattern as rms24-plinko-spec.
- **hypothesis (property-based testing)** -- ring arithmetic has algebraic invariants (commutativity, associativity, distributivity, X^n = -1) that are ideal for property-based testing. Catches edge cases that hand-written tests miss.
- **Python >=3.12** -- minimum for PEP 695 type alias syntax and performance improvements. 3.13/3.14 also supported.

### Expected Features

**Must have (table stakes):**
- Polynomial ring type R_{n,q} with add, multiply, negacyclic reduction
- RLWE encryption/decryption (KeyGen, Ecd, Enc, Dec)
- RLev, RGSW ciphertext types with gadget/external product
- CMux gate and 1-out-of-2^m CMux (Algorithm 1)
- DMux gate and 1-to-2^m DMux (Algorithm 2)
- Modulus switching (asymmetric: different target moduli for mask/body)
- Ring embedding/projection and ring switching
- LWE-to-RLWE and RLWE-to-RGSW conversion (VIA-C core innovation)
- Query compression (QueryCompSetup/Comp/Decomp) and Response compression
- Full VIA-C protocol: SetupDB, Setup, Query, Answer (7-step pipeline), Recover
- End-to-end PIR correctness tests and cross-implementation test vectors
- PIR Protocol interfaces (PIRClient, PIRServer, PIRParams) following rms24-plinko-spec pattern
- Named parameter presets (toy for fast tests, realistic matching paper Section 5.1)
- Paper-to-code mapping comments and OPT/SEC annotations

**Should have (differentiators):**
- Protocol-based interfaces at every abstraction level (not just PIR-level)
- Intermediate value test vectors at each Answer pipeline step
- Noise growth observability via `measure_noise()` helper
- Small-parameter fast test mode (n1=64, n2=16 for rapid TDD)
- Gadget parameter sensitivity tests showing correctness boundaries
- Communication size computation functions matching paper's tables

**Defer (v2+):**
- VIA (no offline communication) variant -- different protocol flow
- VIA-B (batch query) variant -- requires homomorphic repacking
- Blinded extraction variant -- additional complexity, not core VIA-C
- NTT-accelerated multiplication (mark with OPT comments instead)
- CRT representation (Python ints make it unnecessary)
- Constant-time implementation (production concern, not reference spec concern)
- Comprehensive benchmarking (pure Python numbers are meaningless for real assessment)

### Architecture Approach

The architecture follows a strict five-layer hierarchy mirroring the mathematical dependency structure: (1) polynomial ring, (2) encryption and ciphertext operations, (3) ring/modulus operations, (4) homomorphic gates, (5) conversion and compression, with the VIA-C protocol layer on top. Shared lattice primitives live in `pir/primitives/` while VIA-C protocol logic lives in `pir/viac/`. This separation means VIA (without compression) could later reuse everything in `primitives/` except `compression.py` and `mlwe.py`. Every operation is parameterized over its ring/modulus rather than duplicated per modulus (the C++ reference has 3 copies of CMux -- the Python spec has one).

**Major components:**
1. **pir/primitives/ring.py** -- R_{n,q} polynomial arithmetic (add, multiply, negacyclic reduction). Foundation for everything.
2. **pir/primitives/encryption.py + ciphertext_types.py + ciphertext_ops.py** -- RLWE KeyGen/Enc/Dec, RLev/RGSW/MLWE dataclasses, gadget product, external product, key switching.
3. **pir/primitives/gadget.py + modswitch.py + ring_ops.py** -- Gadget decomposition, modulus switching, ring embedding/projection/switching.
4. **pir/primitives/homomorphic.py + crot.py** -- CMux, DMux, 1-of-2^m variants, controlled rotation, RLWE-to-RGSW conversion.
5. **pir/primitives/mlwe.py + compression.py** -- MLWE types, LWE-to-RLWE conversion cascade, query/response compression.
6. **pir/viac/** -- PIRParams, Client (Setup/Query/Recover), Server (SetupDB/Answer), message types.

### Critical Pitfalls

1. **galois library cannot represent composite Z_q** -- VIA-C uses composite 75-bit moduli. galois only supports GF(p^m) fields. Must use pure Python from the start. Update PROJECT.md to reflect this decision.
2. **Negacyclic reduction sign errors** -- The most common lattice crypto bug. Forgetting x^n = -1 (not +1) produces cyclic instead of negacyclic convolution. Test: verify X^n mod (X^n+1) = -1.
3. **Coefficient centering confusion** -- Python's `%` always returns non-negative. Decryption, gadget decomposition, and modulus switching require centered representation. Define an explicit `center()` function and use it at every boundary.
4. **Modulus switching precision and asymmetry** -- Must use pure integer rounding (no floating point). VIA-C uses asymmetric mod-switch where mask and body scale to different target moduli. The C++ reference has a visible precision bug here.
5. **Noise budget exhaustion across 7-step pipeline** -- Each step adds noise; the budget is tight at production parameters. Build each step as an independently testable module with empirical noise measurement.

## Implications for Roadmap

Based on the strict mathematical dependency chain and the feature dependency graph, the project breaks naturally into 7 implementation phases.

### Phase 1: Ring Foundation and Core Types
**Rationale:** Every single operation in VIA-C depends on polynomial ring arithmetic. Nothing else can be built or tested until this is correct. Gadget decomposition is the second fundamental operation and must be built alongside the ring.
**Delivers:** `ring.py` (R_{n,q} arithmetic), `gadget.py` (approximate gadget decomposition), `center()` utility, test parameter presets, property-based tests for algebraic invariants.
**Addresses:** Polynomial ring type, configurable n and q, PIRParams dataclass (started).
**Avoids:** galois library trap (Pitfall 1), negacyclic sign errors (Pitfall 2), centering confusion (Pitfall 3), unnecessary CRT (Pitfall 15).

### Phase 2: RLWE Encryption and Ciphertext Operations
**Rationale:** Encryption is the next dependency layer. External product (the core homomorphic multiplication primitive) requires RLWE + RLev + RGSW types and gadget product. All homomorphic gates depend on external product.
**Delivers:** `encryption.py` (KeyGen/Ecd/Enc/Dec), `ciphertext_types.py` (RLev, RGSW, MLWE dataclasses), `ciphertext_ops.py` (gadget product, external product, key switching), deterministic RNG for test vectors.
**Addresses:** RLWE encrypt/decrypt roundtrip, RLev/RGSW construction, gadget/external product, key switching.
**Avoids:** Gadget parameter mixing (Pitfall 12), signed balanced decomposition errors (Pitfall 5).

### Phase 3: Ring and Modulus Operations
**Rationale:** Modulus switching and ring embedding/projection are used by both the Answer pipeline (steps 3, 7) and response compression. They depend only on ring arithmetic and can be built and tested independently.
**Delivers:** `modswitch.py` (asymmetric modulus switching), `ring_ops.py` (ring embedding iota, projection pi, ring switching with RLev key).
**Addresses:** Modulus switching, ring embedding/projection, ring switching with key.
**Avoids:** Modulus switching precision errors and asymmetry bugs (Pitfall 4), ring embedding index arithmetic errors (Pitfall 6).

### Phase 4: Homomorphic Gates
**Rationale:** CMux and DMux are the core of VIA's query processing (Answer steps 2 and 5). CRot depends on CMux. These compose external product from Phase 2 and are needed before building the protocol pipeline.
**Delivers:** `homomorphic.py` (CMux, DMux, 1-of-2^m CMux, 1-to-2^m DMux), `crot.py` (CRot, RLWE-to-RGSW conversion).
**Addresses:** CMux/DMux gates and recursive tree variants (Algorithms 1-2), controlled rotation, RLWE-to-RGSW conversion.
**Avoids:** Bit reversal ordering errors (Pitfall 8), monomial multiplication period errors (Pitfall 16), S^2 = ring product not coefficient-wise (Pitfall 10).

### Phase 5: LWE-to-RLWE Conversion and Compression
**Rationale:** Query compression (VIA-C's core innovation over VIA) requires the LWE-to-RLWE conversion cascade, which is the most complex single primitive. Response compression requires ring switching from Phase 3. These are VIA-C-specific and sit at the top of the primitive hierarchy.
**Delivers:** `mlwe.py` (MLWE types, MLWE-to-MLWE conversion, LWE-to-RLWE cascade), `compression.py` (QueryCompSetup/Comp/Decomp, RespCompSetup/Comp/Recover).
**Addresses:** MLWE types, LWE-to-RLWE conversion, query compression, response compression.
**Avoids:** LWE-to-RLWE key alignment errors across 2 log n steps (Pitfall 9), sample extraction sign convention (Pitfall 13).

### Phase 6: VIA-C Protocol Integration
**Rationale:** The protocol layer composes all primitives. The 7-step Answer pipeline is a direct sequential composition of primitives from Phases 1-5. Must be built last because it depends on everything.
**Delivers:** `protocols.py` (PIRClient/PIRServer Protocol interfaces), `viac/params.py` (parameter presets), `viac/messages.py` (Query/Answer/PublicParams), `viac/client.py` (Setup/Query/Recover), `viac/server.py` (SetupDB/Answer 7-step pipeline), database encoding.
**Addresses:** Full VIA-C protocol, PIR interfaces, database encoding, named parameter presets, end-to-end correctness.
**Avoids:** Database encoding index arithmetic (Pitfall 11), noise budget exhaustion in pipeline (Pitfall 7).

### Phase 7: Test Vectors, Demo, and Validation
**Rationale:** Cross-implementation test vectors are the spec's highest-value deliverable. They require the full protocol to be working and deterministic RNG seeding throughout. This is also where intermediate value test vectors and the demo script are produced.
**Delivers:** Deterministic test vectors with fixed SHAKE-256 seeds, intermediate value vectors at each Answer pipeline step, demo.py (end-to-end usage example), communication size computation, paper-to-code mapping comments audit.
**Addresses:** Cross-implementation test vectors, intermediate value vectors, demo script, OPT/SEC annotations, algorithm-to-test traceability.
**Avoids:** RNG sampling order divergence (Pitfall 17).

### Phase Ordering Rationale

- **Strict bottom-up along mathematical dependencies:** The dependency graph is a DAG with ring arithmetic at the root. Each phase adds exactly one layer of abstraction.
- **Independently testable at every phase:** Each phase produces modules that can be fully tested before the next phase begins. This catches bugs early when they are cheapest to fix.
- **Matches the paper's structure:** Phases 1-4 correspond to the paper's Sections 2-3 (building blocks). Phase 5 corresponds to Section 4 (compression). Phase 6 corresponds to Section 5 (protocol). This makes code review against the paper straightforward.
- **Critical path is Phase 5:** LWE-to-RLWE conversion is the most complex primitive (22 key-switching steps for n=2048) and the most likely to require debugging. Reaching it by Phase 5 ensures maximum time for this challenging component.
- **Deferred variants:** VIA (no compression) and VIA-B (batch) are explicitly out of scope but the architecture supports adding them later since they share primitives from Phases 1-4.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 5 (LWE-to-RLWE Conversion):** The MLWE-to-MLWE conversion cascade (Lemma 4.1, 4.2) is the most novel part of VIA-C. The paper's description is dense and the C++ implementation uses CRT/NTT throughout, making it hard to cross-reference. Needs careful study of Figure 5 and the iterative key structure.
- **Phase 6 (VIA-C Protocol Integration):** Parameter selection for test presets requires understanding the noise budget across all 7 steps. Paper's Appendix B has the analysis but deriving concrete toy parameters that are both fast and correct needs experimentation.

Phases with standard patterns (skip research-phase):
- **Phase 1 (Ring Foundation):** Schoolbook polynomial multiplication in Z_q[X]/(X^n+1) is well-documented with multiple reference implementations.
- **Phase 2 (RLWE Encryption):** Standard RLWE encryption is textbook lattice cryptography. The rms24-plinko-spec provides the structural pattern.
- **Phase 3 (Ring/Modulus Ops):** Modulus switching and ring embedding are standard operations with clear formulas in the paper.
- **Phase 4 (Homomorphic Gates):** CMux and DMux are direct compositions of external product. Algorithms 1 and 2 in the paper are pseudocode-level clear.

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | Every library option was evaluated against VIA-C's specific requirements (composite moduli, 75-bit coefficients). Pure Python is the only viable option. Verified against galois docs, numpy precision limits, and SageMath installation model. |
| Features | HIGH | Feature list derived directly from VIA paper algorithms, VIA C++ reference types/functions, and rms24-plinko-spec conventions. Dependency graph maps cleanly to paper sections. |
| Architecture | HIGH | Five-layer hierarchy mirrors the mathematical dependency structure. Module boundaries verified against VIA C++, Respire Rust, and rms24-plinko-spec patterns. Three alternative architectures evaluated and rejected with clear rationale. |
| Pitfalls | HIGH | 18 pitfalls identified, 7 critical. All critical pitfalls verified against at least two reference implementations (VIA C++ and Respire Rust). Concrete prevention code provided for each. |

**Overall confidence:** HIGH

### Gaps to Address

- **Toy parameter selection:** The paper provides production parameters (n1=2048, n2=512, 75-bit q1) but not small test parameters. Deriving toy parameters (n1=64, n2=16) that are mathematically correct but run fast requires experimentation with noise budgets. Address during Phase 1 by profiling a single polynomial multiplication at various sizes.
- **Discrete Gaussian sampling in Python:** The paper uses discrete Gaussian error distribution. The exact sampling algorithm (rejection sampling vs. CDT vs. ziggurat) is not specified. For a reference spec, rejection sampling from a rounded continuous Gaussian is simplest but must match the rms24-plinko-spec pattern for deterministic seeding. Address during Phase 2.
- **VIA C++ test vector cross-validation:** The C++ reference uses mt19937_64 seeding, not SHAKE-256. Direct output comparison requires either (a) matching mt19937 in Python or (b) comparing algebraic properties rather than exact values. Address during Phase 7 by using independent SHAKE-256-based vectors rather than matching C++ outputs.
- **iota ring homomorphism verification:** The paper states iota is a ring homomorphism but the proof is in Respire, not in the VIA paper. The embedding formula is clear but its homomorphic property under negacyclic reduction needs explicit testing. Address during Phase 3.

## Sources

### Primary (HIGH confidence)
- VIA paper (Liu, Wang, Zhang 2025): `refs/2025-2074-3.pdf` -- All algorithm definitions, ciphertext types, protocol flow, parameter selection, noise analysis
- VIA C++ reference implementation: `refs/VIA/src/` -- Concrete parameter values, ciphertext structures, server Answer pipeline, ring operations, gadget decomposition, modSwitch implementation
- Respire Rust reference implementation: `refs/respire/src/` -- PIR trait design, parameter factory, ring hierarchy, gadget decomposition (negate_all approach), modulus scaling with u128
- rms24-plinko-spec: `refs/rms24-plinko-spec/` -- Protocol-based interface pattern, test structure, demo conventions, OPT/SEC annotations, SHAKE-256 PRG pattern

### Secondary (MEDIUM confidence)
- [galois library docs](https://mhostetter.github.io/galois/latest/) -- GF(p^m) only, no ring support confirmed
- [Jeremy Kun: Negacyclic Polynomial Multiplication](https://www.jeremykun.com/2022/12/09/negacyclic-polynomial-multiplication/) -- Three approaches, sign handling pitfalls
- [Jeremy Kun: Gadget Decomposition in FHE](https://www.jeremykun.com/2021/12/11/the-gadget-decomposition-in-fhe/) -- Carry propagation, range limitations
- [Jeremy Kun: Modulus Switching in LWE](https://www.jeremykun.com/2022/07/16/modulus-switching-in-lwe/) -- Rounding error analysis
- [NIST PQC KAT specification](https://csrc.nist.gov/CSRC/media/Projects/Post-Quantum-Cryptography/documents/example-files/kat.pdf) -- KAT structure conventions
- [Hypothesis docs](https://hypothesis.readthedocs.io/en/latest/) -- Property-based testing for algebraic properties
- [py-fhe (Erabelli)](https://github.com/sarojaerabelli/py-fhe) -- BFV ring structure patterns (read-only reference)
- [Bitdefender HE tutorial](https://bit-ml.github.io/blog/post/homomorphic-encryption-toy-implementation-in-python/) -- Negacyclic multiplication patterns
- [TFHE Deep Dive (Zama)](https://www.zama.org/post/tfhe-deep-dive-part-1) -- GLWE/GGSW/GLev abstraction hierarchy

### Tertiary (LOW confidence)
- [gmpy2 docs](https://gmpy2.readthedocs.io/en/latest/overview.html) -- Optional 2x speedup for large integers, not needed for reference spec
- [NumPy integer overflow issue](https://github.com/numpy/numpy/issues/5435) -- Confirms numpy not suitable for coefficient arithmetic

---
*Research completed: 2026-03-08*
*Ready for roadmap: yes*
