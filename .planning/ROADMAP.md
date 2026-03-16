# Roadmap: VIA-C PIR Reference Specification

## Overview

This roadmap builds the VIA-C PIR reference specification bottom-up along the mathematical dependency chain. Each phase adds exactly one layer of abstraction on top of the previous, starting from polynomial ring arithmetic and ending with the full protocol pipeline and cross-implementation test vectors. The strict ordering ensures every module is independently testable before it becomes a dependency for the next phase.

**Cross-cutting requirement (DIAG-05):** Every phase must include module-level documentation — a README.md in each package directory describing the module's purpose, API surface, and usage examples, plus docstrings on all public classes and functions.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Ring Foundation** - Polynomial ring arithmetic, Protocol interface, project scaffolding, and core parameter type
- [x] **Phase 2: Gadget Decomposition and Ring Geometry** - Gadget decomposition, ring embedding, ring projection
- [x] **Phase 3: RLWE Encryption and Ciphertext Operations** - RLWE encrypt/decrypt, RLev/RGSW types, gadget product, external product, key switching
- [x] **Phase 4: Modulus Switching and Ring Switching** - Modulus switching, ring-switching key generation, ring switching
- [x] **Phase 5: Homomorphic Gates** - CMux, DMux, recursive tree variants, controlled rotation, RLWE-to-RGSW conversion
- [x] **Phase 6: LWE-to-RLWE Conversion** - MLWE ciphertext type, MLWE-to-MLWE conversion, full LWE-to-RLWE cascade (completed 2026-03-10)
- [x] **Phase 7: Query and Response Compression** - Query compression setup/compress/decompress, response compression setup/compress/recover (completed 2026-03-10)
- [x] **Phase 8: VIA-C Protocol Integration** - PIR Protocol interfaces, database encoding, Setup/Query/Answer/Recover, parameter presets (completed 2026-03-10)
- [x] **Phase 9: Test Vectors, Demo, and Validation** - Cross-implementation test vectors, intermediate value vectors, demo script, communication size reporting (completed 2026-03-11)
- [x] **Phase 10: Module-Level Documentation** - Package README.md files for pir/ and pir/via_c/, closing DIAG-05 gap (completed 2026-03-16)

## Phase Details

### Phase 1: Ring Foundation
**Goal**: Developers can construct polynomial rings R_{n,q} and perform correct negacyclic arithmetic, with a Protocol interface enabling drop-in replacement
**Depends on**: Nothing (first phase)
**Requirements**: RING-01, RING-02, RING-03, RING-04, RING-05, PARAM-01, TEST-01
**Success Criteria** (what must be TRUE):
  1. A polynomial ring R_{n,q} can be constructed with any power-of-2 degree n and arbitrary modulus q, and add/subtract/multiply operations produce correct results under negacyclic reduction mod (X^n + 1)
  2. X^n evaluates to -1 (mod X^n + 1), confirming negacyclic (not cyclic) semantics
  3. Algebraic properties hold: commutativity, associativity, distributivity over addition, scalar multiplication, negation, and equality comparison all behave correctly
  4. The ring type is defined as a typing.Protocol, and the reference implementation satisfies it (mypy-verifiable structural subtyping)
  5. A PIRParams dataclass exists with configurable n1, n2, moduli chain, gadget bases/depths, key distributions, and security parameter
**Plans**: 3 plans

Plans:
- [x] 01-01-PLAN.md — Project scaffolding, RingElement Protocol, PIRParams dataclass, DeterministicSampler
- [x] 01-02-PLAN.md — PolynomialRing implementation with TDD (negacyclic arithmetic, algebraic properties)
- [x] 01-03-PLAN.md — PIRParams/Sampler tests, module documentation

### Phase 2: Gadget Decomposition and Ring Geometry
**Goal**: Gadget decomposition breaks ring elements into low-norm components, and ring embedding/projection correctly maps between rings of different dimensions
**Depends on**: Phase 1
**Requirements**: ENC-07, RING-06, RING-07
**Success Criteria** (what must be TRUE):
  1. Approximate gadget decomposition with configurable base B and depth l produces signed balanced digits, and reconstructing from the decomposition recovers the original element (within the gadget approximation)
  2. Ring embedding iota: R_{n2} -> R_{n1} correctly spreads coefficients by factor d = n1/n2, and the result is a valid element of R_{n1}
  3. Ring projection pi: R_{n1} -> R_{n2}^d correctly extracts d sub-polynomials, and applying iota then pi (or pi then iota) satisfies the expected roundtrip properties
**Plans**: 2 plans

Plans:
- [x] 02-01-PLAN.md — Gadget decomposition with TDD (gadget_vector, gadget_decompose, reconstruct)
- [x] 02-02-PLAN.md — Ring embedding/projection with TDD (embed_at, project_at, embed, project), re-exports, module docs

### Phase 3: RLWE Encryption and Ciphertext Operations
**Goal**: RLWE encryption and decryption work correctly, and the full ciphertext type hierarchy (RLev, RGSW) supports homomorphic multiplication via external product
**Depends on**: Phase 1, Phase 2
**Requirements**: ENC-01, ENC-02, ENC-03, ENC-04, ENC-05, ENC-06, ENC-08, ENC-09, ENC-10, TEST-02, DIAG-01
**Success Criteria** (what must be TRUE):
  1. RLWE encrypt-then-decrypt roundtrip recovers the original plaintext polynomial for all supported key distributions (ternary, discrete Gaussian, uniform bounded)
  2. Encoding uses Delta = ceil(q/p) scaling and decoding with rounding; plaintext space is R_{n,p}
  3. Gadget product (plaintext x RLev -> RLWE) produces a ciphertext that decrypts to the product of the plaintext and the RLev's encrypted message
  4. External product (RGSW x RLWE -> RLWE) produces a ciphertext that decrypts to the product of the two encrypted messages
  5. Key switching via gadget product converts a ciphertext under one key to a valid ciphertext under another key, decrypting to the same plaintext
**Plans**: 2 plans

Plans:
- [x] 03-01-PLAN.md — Ciphertext types, discrete Gaussian sampling, encode/decode, encrypt/decrypt
- [x] 03-02-PLAN.md — RLev/RGSW encryption, gadget product, external product, key switching, noise measurement, re-exports, docs

### Phase 4: Modulus Switching and Ring Switching
**Goal**: Ciphertexts can be rescaled between moduli and converted between polynomial rings of different dimensions while preserving the encrypted message
**Depends on**: Phase 1, Phase 2, Phase 3
**Requirements**: OPS-01, OPS-02, OPS-03
**Success Criteria** (what must be TRUE):
  1. Modulus switching rescales a ciphertext from q_src to q_dst using integer rounding (no floating point), and the result decrypts correctly under the same key with the new modulus
  2. Asymmetric modulus switching (mask and body scale to different target moduli) works correctly, matching VIA-C's specific requirement for the Answer pipeline
  3. Ring switching converts an RLWE ciphertext over R_{n1} to an RLWE ciphertext over R_{n2} using a ring-switching key (GenRsk-generated RLev encryptions), and the result decrypts to the projected message
**Plans**: 2 plans

Plans:
- [x] 04-01-PLAN.md — New ciphertext types (ModSwitchedCiphertext, RingSwitchKey), modulus switching (symmetric + asymmetric)
- [x] 04-02-PLAN.md — Ring-switching key generation (GenRsk), ring switching, re-exports, module documentation

### Phase 5: Homomorphic Gates
**Goal**: Homomorphic multiplexer and demultiplexer gates work correctly, enabling encrypted selection and distribution over binary trees of encrypted control bits
**Depends on**: Phase 3
**Requirements**: GATE-01, GATE-02, GATE-03, GATE-04, GATE-05, CONV-05, TEST-03
**Success Criteria** (what must be TRUE):
  1. CMux gate selects the correct branch: given RGSW-encrypted bit b and two RLWE ciphertexts (c0, c1), output decrypts to c_b
  2. 1-out-of-2^m CMux (Algorithm 1) selects the correct element from a vector of 2^m encrypted inputs using m encrypted select bits
  3. DMux gate routes correctly: given RGSW-encrypted bit b and one RLWE ciphertext c, output is (c*(1-b), c*b)
  4. 1-to-2^m DMux (Algorithm 2) distributes an input across 2^m positions using m encrypted control bits, with the input appearing at the position indexed by the control bits
  5. CRot (Controlled Rotation) homomorphically rotates a ciphertext by a number of positions determined by RGSW-encrypted rotation bits
**Plans**: 2 plans

Plans:
- [x] 05-01-PLAN.md — All gate functions (cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw) with base gate tests
- [x] 05-02-PLAN.md — Tree variant and CRot tests, re-exports, module documentation

### Phase 6: LWE-to-RLWE Conversion
**Goal**: LWE ciphertexts can be converted to RLWE ciphertexts through an iterative MLWE-to-MLWE cascade, enabling query decompression on the server
**Depends on**: Phase 3
**Requirements**: CONV-01, CONV-02, CONV-03, CONV-04, TEST-04
**Success Criteria** (what must be TRUE):
  1. MLWE ciphertext type correctly represents (m,n)-MLWE with key in R_{n,q}^m and ciphertext in R_{n,q}^{m+1}
  2. MLWE embedding (embed (m,n)-MLWE into (m,nd)-MLWE via ring embedding) preserves the encrypted message
  3. MLWE-to-MLWE conversion (Conv_d) correctly converts (md,n)-MLWE to (m,nd)-MLWE via embedding + key switching
  4. Full LWE-to-RLWE conversion (iterative: rank-n dim-1 -> rank-1 dim-n in 2 log n steps) produces an RLWE ciphertext that decrypts to the original LWE-encrypted message
**Plans**: 2 plans

Plans:
- [x] 06-01-PLAN.md — MLWECiphertext/LWEToRLWEKey types, MLWE embedding, type conversions, LWE encrypt/decrypt helpers
- [x] 06-02-PLAN.md — Conv_d, LWE-to-RLWE cascade, key generation, re-exports, module documentation

### Phase 7: Query and Response Compression
**Goal**: Query compression reduces client queries to O(log N) LWE ciphertexts, and response compression shrinks server answers via ring/modulus switching, with correct roundtrip recovery
**Depends on**: Phase 4, Phase 5, Phase 6
**Requirements**: COMP-01, COMP-02, COMP-03, COMP-04, COMP-05, COMP-06, TEST-05, TEST-06
**Success Criteria** (what must be TRUE):
  1. QueryCompSetup generates LWE-to-RLWE conversion keys and RLWE-to-RGSW key correctly
  2. QueryComp compresses an index into O(log N) LWE ciphertexts, and QueryDecomp on the server recovers RGSW ciphertexts that decrypt to the original control/select/rotation bits
  3. RespCompSetup generates a valid ring-switching key from S1 to S2
  4. RespComp compresses an answer ciphertext via ModSwitch + RingSwitch, and RespCompRecover on the client decrypts the compressed answer to recover the correct plaintext record
**Plans**: 2 plans

Plans:
- [x] 07-01-PLAN.md — QueryCompressionKey/DecompressedQuery types, query_comp_setup, query_comp, query_decomp, decompose_index with roundtrip tests
- [x] 07-02-PLAN.md — resp_comp_setup, resp_comp, resp_comp_recover with roundtrip tests, re-exports, module documentation

### Phase 8: VIA-C Protocol Integration
**Goal**: The full VIA-C PIR protocol works end-to-end: Setup generates keys, Query compresses an index, Answer runs the 7-step server pipeline, and Recover returns the correct database record
**Depends on**: Phase 7
**Requirements**: PROT-01, PROT-02, PROT-03, PROT-04, PROT-05, PROT-06, PARAM-02, PARAM-03, TEST-07, DIAG-04
**Success Criteria** (what must be TRUE):
  1. PIR Protocol interfaces (PIRClient, PIRServer, PIRParams, PIRModule) exist as typing.Protocol classes, and the VIA-C implementation satisfies them
  2. Database encoding (SetupDB) arranges N records as an I x J matrix over R_{n1,p} using ring embedding, and any record can be addressed by (row, column) index
  3. The full roundtrip (Setup -> Query -> Answer -> Recover) returns the exact plaintext record at the queried index, for both toy and realistic parameter presets
  4. The 7-step Answer pipeline (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp) executes correctly as a sequential composition of primitives from Phases 1-7
  5. Paper-to-code mapping comments (SEC:/OPT: annotations, algorithm/equation references) are present throughout the codebase
**Plans**: 2 plans

Plans:
- [x] 08-01-PLAN.md — PIR Protocol interfaces, PublicParams dataclass, TOY_PARAMS/REALISTIC_PARAMS presets, setup_db, module skeleton
- [x] 08-02-PLAN.md — Client (setup, query, recover), Server (setup_db, 7-step answer pipeline), end-to-end correctness tests, paper-to-code annotations

### Phase 08.1: Fix REALISTIC_PARAMS sigma KeyError (INSERTED)

**Goal:** REALISTIC_PARAMS works end-to-end with Gaussian key generation and Gaussian error distributions, matching the C++ reference implementation
**Requirements**: BUGFIX-01
**Depends on:** Phase 8
**Plans:** 1/1 plans complete

Plans:
- [x] 08.1-01-PLAN.md — Add sigma fields to PIRParams, thread Gaussian error distribution through encrypt chain, fix client keygen plumbing, add validation and roundtrip tests

### Phase 9: Test Vectors, Demo, and Validation
**Goal**: Cross-implementation test vectors with deterministic seeding enable any VIA-C implementation to validate correctness, and a demo script shows end-to-end usage
**Depends on**: Phase 8
**Requirements**: TEST-08, TEST-09, DIAG-02, DIAG-03
**Success Criteria** (what must be TRUE):
  1. Cross-implementation test vectors with fixed SHAKE-256 seeds produce deterministic, reproducible outputs that any implementation in any language can validate against
  2. Intermediate value test vectors exist at each Answer pipeline step (after QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp), enabling step-by-step debugging for implementers
  3. Communication size computation functions report query_size, answer_size, and public_param_size for any given PIRParams configuration
  4. Demo script runs an end-to-end PIR example with timing and communication size reporting, analogous to rms24-plinko-spec/demo.py

**Plans**: 3 plans

Plans:
- [x] 09-01-PLAN.md — Communication size computation module (sizes.py), demo script with timing and sizes
- [x] 09-02-PLAN.md — E2e roundtrip test vectors (JSON), pipeline intermediate value vectors (JSON), validation tests
- [x] 09-03-PLAN.md — Fix query size to use PRG compression formula, show both compressed and uncompressed sizes (gap closure)

### Phase 10: Module-Level Documentation
**Goal**: Every package directory has a README.md describing the module's purpose, API surface, and usage examples
**Depends on**: Phase 9
**Requirements**: DIAG-05
**Gap Closure:** Closes gaps from v1.0 audit
**Success Criteria** (what must be TRUE):
  1. `pir/README.md` exists and describes the top-level package purpose, subpackage structure, and quick-start usage
  2. `pir/via_c/README.md` exists and describes the VIA-C protocol module's purpose, API surface (Client/Server classes, parameter presets), and usage examples
**Plans**: 1 plan

Plans:
- [ ] 10-01-PLAN.md — Create pir/README.md (top-level overview) and pir/via_c/README.md (VIA-C protocol docs), closing DIAG-05

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9 -> 10

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Ring Foundation | 3/3 | Complete | 2026-03-09 |
| 2. Gadget Decomposition and Ring Geometry | 2/2 | Complete | 2026-03-09 |
| 3. RLWE Encryption and Ciphertext Operations | 2/2 | Complete | 2026-03-09 |
| 4. Modulus Switching and Ring Switching | 2/2 | Complete | 2026-03-09 |
| 5. Homomorphic Gates | 2/2 | Complete | 2026-03-10 |
| 6. LWE-to-RLWE Conversion | 2/2 | Complete   | 2026-03-10 |
| 7. Query and Response Compression | 2/2 | Complete   | 2026-03-10 |
| 8. VIA-C Protocol Integration | 2/2 | Complete | 2026-03-10 |
| 8.1 Fix REALISTIC_PARAMS sigma KeyError | 1/1 | Complete | 2026-03-12 |
| 9. Test Vectors, Demo, and Validation | 2/3 | Gap closure | 2026-03-11 |
| 10. Module-Level Documentation | 1/1 | Complete    | 2026-03-16 |
