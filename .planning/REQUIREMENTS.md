# Requirements: VIA-C PIR Reference Specification

**Defined:** 2026-03-08
**Core Value:** Any correct VIA-C implementation can verify its correctness by passing this spec's test suite.

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Ring Arithmetic

- [x] **RING-01**: Polynomial ring type R_{n,q} supports add, subtract, multiply with negacyclic reduction mod (X^n + 1)
- [x] **RING-02**: Ring type supports configurable degree n (power of 2) and modulus q (arbitrary size)
- [x] **RING-03**: Ring type supports scalar multiplication, negation, and equality comparison
- [x] **RING-04**: Ring type defined as Protocol interface enabling drop-in replacement (e.g., NTT-accelerated)
- [x] **RING-05**: Reference ring implementation uses schoolbook multiplication (clarity over performance)
- [x] **RING-06**: Ring embedding iota: R_{n2} -> R_{n1} (coefficients spread by factor d = n1/n2)
- [x] **RING-07**: Ring projection pi: R_{n1} -> R_{n2}^d (extract d sub-polynomials)

### Encryption

- [x] **ENC-01**: RLWE encryption Protocol interface (KeyGen, Ecd, Enc, Dec) over configurable R_{n,q}
- [x] **ENC-02**: Reference RLWE implementation with secret key generation (configurable distribution: ternary, discrete Gaussian, uniform bounded)
- [x] **ENC-03**: Encoding with Delta = ceil(q/p) scaling and decoding with rounding
- [x] **ENC-04**: Encrypt produces (A, AS + E + M) tuple; Decrypt computes floor((B - AS) / Delta)
- [x] **ENC-05**: RLev ciphertext type (tuple of l RLWE ciphertexts at gadget-scaled messages)
- [x] **ENC-06**: RGSW ciphertext type (pair of RLev: RLev(-SM) x RLev(M))
- [x] **ENC-07**: Approximate gadget decomposition with configurable base B and depth l (signed balanced representation)
- [x] **ENC-08**: Gadget product: plaintext x RLev -> RLWE via inner product with decomposition
- [x] **ENC-09**: External product: RGSW x RLWE -> RLWE (homomorphic multiplication)
- [x] **ENC-10**: RLWE key switching via gadget product with key-switching key (RLev)

### Modulus and Ring Operations

- [x] **OPS-01**: Modulus switching: rescale ciphertext from (q_src) to (q_dst) with correct rounding
- [x] **OPS-02**: Ring switching: convert RLWE ciphertext from R_{n1} to R_{n2} using ring-switching key and projection
- [x] **OPS-03**: Ring-switching key generation (GenRsk: RLev encryptions for gadget-based switching)

### Homomorphic Gates

- [x] **GATE-01**: CMux gate: homomorphic 1-out-of-2 selection via external product
- [x] **GATE-02**: 1-out-of-2^m CMux (Algorithm 1): recursive binary tree selection over m encrypted select bits
- [x] **GATE-03**: DMux gate: homomorphic 1-to-2 demultiplexer via external product
- [x] **GATE-04**: 1-to-2^m DMux (Algorithm 2): recursive binary tree distribution over m encrypted control bits
- [x] **GATE-05**: CRot (Controlled Rotation): homomorphic rotation using RGSW-encrypted rotation bits

### LWE-to-RLWE Conversion

- [x] **CONV-01**: MLWE ciphertext type ((m,n)-MLWE: key in R_{n,q}^m, ciphertext in R_{n,q}^{m+1})
- [x] **CONV-02**: MLWE embedding (embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding)
- [x] **CONV-03**: MLWE-to-MLWE conversion (Conv_d: (md,n)-MLWE -> (m,nd)-MLWE via embedding + key switching)
- [x] **CONV-04**: LWE-to-RLWE conversion (iterative MLWE-to-MLWE: rank-n dim-1 -> rank-1 dim-n in 2 log n steps)
- [x] **CONV-05**: RLWE-to-RGSW conversion (using gadget product with RLev(S^2))

### Query and Response Compression

- [x] **COMP-01**: QueryCompSetup: generate LWE-to-RLWE conversion keys and RLWE-to-RGSW key
- [x] **COMP-02**: QueryComp: compress index into O(log N) LWE ciphertexts (encrypt control/select/rotation bits at gadget-scaled levels)
- [x] **COMP-03**: QueryDecomp: server decompresses LWE query to RGSW ciphertexts via LWEtoRLWE + RLWEtoRGSW
- [x] **COMP-04**: RespCompSetup: generate ring-switching key from S1 to S2
- [x] **COMP-05**: RespComp: compress answer via ModSwitch + RingSwitch (R_{n1,q2} -> R_{n2,q3})
- [x] **COMP-06**: RespCompRecover: client decrypts compressed answer to recover plaintext record

### VIA-C Protocol

- [x] **PROT-01**: PIR Protocol interfaces (PIRClient, PIRServer, PIRParams, PIRModule) as typing.Protocol classes
- [x] **PROT-02**: Database encoding SetupDB: arrange N records as I x J matrix over R_{n1,p} using ring embedding
- [x] **PROT-03**: VIA-C Setup: generate keys (s, S1, S2), call QueryCompSetup + RespCompSetup, output (pp, qk)
- [x] **PROT-04**: VIA-C Query: decompose index into (alpha, beta, gamma), call QueryComp, output compressed LWE query
- [x] **PROT-05**: VIA-C Answer: 7-step pipeline (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp)
- [x] **PROT-06**: VIA-C Recover: call RespCompRecover to decrypt answer and extract plaintext record

### Bug Fixes

- [x] **BUGFIX-01**: Fix REALISTIC_PARAMS KeyError when using Gaussian key distributions -- add sigma fields to PIRParams, thread Gaussian error distribution through encrypt chain

### Parameters

- [x] **PARAM-01**: Parameterizable PIRParams dataclass (n1, n2, moduli chain q1>q2>q3>q4>p, gadget bases/depths, key distributions, security parameter)
- [x] **PARAM-02**: Small/toy parameter preset for fast testing (e.g., n1=64, n2=16, small moduli — mathematically correct but not secure)
- [x] **PARAM-03**: Realistic parameter preset targeting <=1GB database with 32-byte records (matching paper's concrete parameters)

### Test Suite

- [x] **TEST-01**: Unit tests for polynomial ring arithmetic (add, multiply, negacyclic reduction, embedding, projection, algebraic properties)
- [x] **TEST-02**: Unit tests for RLWE encryption (encrypt-decrypt roundtrip, gadget decomposition correctness, external product correctness)
- [x] **TEST-03**: Unit tests for each homomorphic gate (CMux selects correct branch, DMux routes correctly, CRot rotates correctly)
- [x] **TEST-04**: Unit tests for LWE-to-RLWE conversion (MLWE-to-MLWE correctness, full conversion roundtrip)
- [x] **TEST-05**: Unit tests for query compression (QueryComp -> QueryDecomp recovers RGSW ciphertexts)
- [x] **TEST-06**: Unit tests for response compression (RespComp -> RespCompRecover recovers plaintext)
- [x] **TEST-07**: End-to-end PIR correctness test (Setup -> Query -> Answer -> Recover returns correct record)
- [x] **TEST-08**: Cross-implementation test vectors with deterministic seeding (SHAKE-256 counter-mode PRG, fixed seeds, reproducible outputs)
- [x] **TEST-09**: Intermediate value test vectors at each Answer pipeline step (after DMux, ModSwitch, FirstDim, CMux, CRot, RespComp)

### Diagnostics and Documentation

- [x] **DIAG-01**: Noise observability helper: measure_noise(ciphertext, secret_key) -> float for debugging
- [x] **DIAG-02**: Communication size computation: query_size, answer_size, public_param_size for given PIRParams
- [x] **DIAG-03**: Demo script with end-to-end usage example, timing, and communication size reporting
- [x] **DIAG-04**: Paper-to-code mapping comments (SEC:/OPT: annotations, algorithm/equation references)
- [ ] **DIAG-05**: Module-level documentation: every package directory has a README.md describing the module's purpose, API surface, and usage examples; all public classes and functions have docstrings

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Protocol Variants

- **VAR-01**: VIA (standard, no offline communication) — Setup/Query/Answer/Recover using direct RGSW queries
- **VAR-02**: VIA-B (batch query variant) — homomorphic repacking via MLWEs-to-RLWE conversion
- **VAR-03**: Blinded extraction — sample extraction variant for variable-sized records

### Enhanced Testing

- **ETEST-01**: Property-based tests via hypothesis for ring algebraic invariants
- **ETEST-02**: Gadget parameter sensitivity tests (varying B, l to show where correctness breaks)

## Out of Scope

| Feature | Reason |
|---------|--------|
| NTT-accelerated polynomial multiplication | Performance optimization; obscures the math. Implementers can swap via Protocol interface. |
| SIMD/AVX/parallelism | Reference spec must be readable line-by-line. VIA C++ handles this. |
| CRT representation for composite moduli | Performance technique that hides the math. Work with full modulus directly. |
| Formal noise budget analysis | Belongs in the paper (Appendix B). Spec validates correctness empirically. |
| Constant-time implementation | Side-channel resistance irrelevant for reference spec. |
| Key serialization / wire format | Implementation-specific. Spec defines semantics, not encoding. |
| Comprehensive benchmarking | Pure Python perf numbers are meaningless for real-world assessment. |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| RING-01 | Phase 1 | Complete |
| RING-02 | Phase 1 | Complete |
| RING-03 | Phase 1 | Complete |
| RING-04 | Phase 1 | Complete |
| RING-05 | Phase 1 | Complete |
| RING-06 | Phase 2 | Complete |
| RING-07 | Phase 2 | Complete |
| ENC-01 | Phase 3 | Complete |
| ENC-02 | Phase 3 | Complete |
| ENC-03 | Phase 3 | Complete |
| ENC-04 | Phase 3 | Complete |
| ENC-05 | Phase 3 | Complete |
| ENC-06 | Phase 3 | Complete |
| ENC-07 | Phase 2 | Complete |
| ENC-08 | Phase 3 | Complete |
| ENC-09 | Phase 3 | Complete |
| ENC-10 | Phase 3 | Complete |
| OPS-01 | Phase 4 | Complete |
| OPS-02 | Phase 4 | Complete |
| OPS-03 | Phase 4 | Complete |
| GATE-01 | Phase 5 | Complete |
| GATE-02 | Phase 5 | Complete |
| GATE-03 | Phase 5 | Complete |
| GATE-04 | Phase 5 | Complete |
| GATE-05 | Phase 5 | Complete |
| CONV-01 | Phase 6 | Complete |
| CONV-02 | Phase 6 | Complete |
| CONV-03 | Phase 6 | Complete |
| CONV-04 | Phase 6 | Complete |
| CONV-05 | Phase 5 | Complete |
| COMP-01 | Phase 7 | Complete |
| COMP-02 | Phase 7 | Complete |
| COMP-03 | Phase 7 | Complete |
| COMP-04 | Phase 7 | Complete |
| COMP-05 | Phase 7 | Complete |
| COMP-06 | Phase 7 | Complete |
| PROT-01 | Phase 8 | Complete |
| PROT-02 | Phase 8 | Complete |
| PROT-03 | Phase 8 | Complete |
| PROT-04 | Phase 8 | Complete |
| PROT-05 | Phase 8 | Complete |
| PROT-06 | Phase 8 | Complete |
| PARAM-01 | Phase 1 | Complete |
| PARAM-02 | Phase 8 | Complete |
| PARAM-03 | Phase 8 | Complete |
| TEST-01 | Phase 1 | Complete |
| TEST-02 | Phase 3 | Complete |
| TEST-03 | Phase 5 | Complete |
| TEST-04 | Phase 6 | Complete |
| TEST-05 | Phase 7 | Complete |
| TEST-06 | Phase 7 | Complete |
| TEST-07 | Phase 8 | Complete |
| TEST-08 | Phase 9 | Complete |
| TEST-09 | Phase 9 | Complete |
| DIAG-01 | Phase 3 | Complete |
| DIAG-02 | Phase 9 | Complete |
| DIAG-03 | Phase 9 | Complete |
| DIAG-04 | Phase 8 | Complete |
| DIAG-05 | All Phases | Pending |
| BUGFIX-01 | Phase 08.1 | Complete |

**Coverage:**
- v1 requirements: 55 total
- Mapped to phases: 55
- Unmapped: 0

---
*Requirements defined: 2026-03-08*
*Last updated: 2026-03-08 after roadmap creation*
