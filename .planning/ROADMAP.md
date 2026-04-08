# Roadmap: VIA-C PIR Reference Specification

## Milestones

- ✅ **v1.0 VIA-C PIR Reference Specification** — Phases 1-10 (shipped 2026-03-16)
- 🚧 **v1.1 VIA Standard Protocol** — Phases 11-15 (in progress)

## Phases

<details>
<summary>✅ v1.0 VIA-C PIR Reference Specification (Phases 1-10) — SHIPPED 2026-03-16</summary>

- [x] Phase 1: Ring Foundation (3/3 plans) — completed 2026-03-09
- [x] Phase 2: Gadget Decomposition and Ring Geometry (2/2 plans) — completed 2026-03-09
- [x] Phase 3: RLWE Encryption and Ciphertext Operations (2/2 plans) — completed 2026-03-09
- [x] Phase 4: Modulus Switching and Ring Switching (2/2 plans) — completed 2026-03-09
- [x] Phase 5: Homomorphic Gates (2/2 plans) — completed 2026-03-10
- [x] Phase 6: LWE-to-RLWE Conversion (2/2 plans) — completed 2026-03-10
- [x] Phase 7: Query and Response Compression (2/2 plans) — completed 2026-03-10
- [x] Phase 8: VIA-C Protocol Integration (2/2 plans) — completed 2026-03-10
- [x] Phase 8.1: Fix REALISTIC_PARAMS sigma KeyError (1/1 plan) — completed 2026-03-12
- [x] Phase 9: Test Vectors, Demo, and Validation (3/3 plans) — completed 2026-03-11
- [x] Phase 10: Module-Level Documentation (1/1 plan) — completed 2026-03-16

</details>

### 🚧 v1.1 VIA Standard Protocol (In Progress)

**Milestone Goal:** Implement the standard VIA PIR protocol which eliminates offline communication, reusing v1.0's primitive building blocks and shared PIRClient/PIRServer interfaces.

- [x] **Phase 11: VIA Parameters and Types** - Parameter presets, frozen dataclasses, and database encoding for the VIA protocol (completed 2026-04-02)
- [x] **Phase 12: VIA Client** - Per-query key generation, RGSW query construction, and asymmetric-moduli answer recovery (completed 2026-04-02)
- [x] **Phase 13: VIA Server and Protocol Tests** - 6-step answer pipeline (DMux, FirstDim, ModSwitch, RingSwitch x J, CMux, final ModSwitch) with unit and end-to-end tests (completed 2026-04-07)
- [x] **Phase 14: Test Vectors and Demo** - Deterministic cross-implementation vectors and demo script with per-step timing (completed 2026-04-07)
- [x] **Phase 15: Documentation** - Module-level README for pir/via/ package (completed 2026-04-08)

## Phase Details

### Phase 11: VIA Parameters and Types
**Goal**: Developers can import VIA-specific types and parameter presets that are structurally correct and distinct from VIA-C
**Depends on**: v1.0 (all primitives available)
**Requirements**: PARAM-01, PARAM-02, PARAM-03
**Success Criteria** (what must be TRUE):
  1. VIA TOY_PARAMS and REALISTIC_PARAMS presets can be imported and instantiated, with values matching paper Appendix B and C++ core.hpp
  2. VIAQuery, VIAAnswer, and VIAPublicParams frozen dataclasses exist and satisfy shared PIR protocol interfaces via structural typing
  3. setup_db encodes a database into an I x J matrix of R_{n1,p} polynomials for VIA's parameter regime (p=256)
  4. VIA parameters are independent from VIA-C parameters (different q1, p, gadget depths) with no cross-contamination
**Plans:** 1/1 plans complete
Plans:
- [x] 11-01-PLAN.md — VIA package: tests, params.py (types + presets + setup_db), __init__.py re-exports

### Phase 12: VIA Client
**Goal**: Users can generate VIA queries and recover plaintext answers using per-query key material
**Depends on**: Phase 11
**Requirements**: CLI-01, CLI-02, CLI-03
**Success Criteria** (what must be TRUE):
  1. Client generates fresh S1 (control key at n1/q1), S2 (select key at n2/q2), and ring-switching key per query -- no reused keys across queries
  2. Client produces a VIAQuery containing direct RGSW ciphertexts (C_ctrl under S1, C_sel under S2) and c_rot (RLWE) for a given database index
  3. Client recovers the correct plaintext polynomial from a VIAAnswer using asymmetric-moduli decryption (mask at q3, body at q4)
  4. Client satisfies the PIRClient protocol interface (setup, query, recover methods)
**Plans:** 2/2 plans complete
Plans:
- [x] 12-01-PLAN.md — Type contracts (VIAQuery/VIAAnswer fields), decrypt_asymmetric primitive, test scaffolding
- [x] 12-02-PLAN.md — VIA Client class (setup, query, recover), re-exports, full client tests

### Phase 13: VIA Server and Protocol Tests
**Goal**: The complete VIA PIR protocol works end-to-end -- server answers queries correctly and all modules have unit test coverage
**Depends on**: Phase 12
**Requirements**: SRV-01, SRV-02, TST-01, TST-02
**Success Criteria** (what must be TRUE):
  1. Server executes the 6-step Answer pipeline (DMux row selection, first-dimension folding, modulus switch, ring switch applied to all J columns, CMux column selection in small ring R_{n2,q2}, final asymmetric modulus switch) matching paper Figure 4
  2. CMux operates in the small ring R_{n2,q2} -- ring switching occurs before CMux, not after
  3. End-to-end test passes: query any valid index, server answers, client recovers the exact database element
  4. Unit tests exist for VIA params, client, and server modules; all pass with mypy --strict clean
**Plans**: 2/2 plans complete
Plans:
- [x] 13-01-PLAN.md -- VIA Server class with 6-step Answer pipeline and unit tests
- [x] 13-02-PLAN.md -- End-to-end VIA protocol roundtrip tests

### Phase 14: Test Vectors and Demo
**Goal**: Other implementations can verify VIA correctness against deterministic test vectors, and users can see VIA performance characteristics
**Depends on**: Phase 13
**Requirements**: VEC-01, VEC-02
**Success Criteria** (what must be TRUE):
  1. Deterministic SHAKE-256-seeded test vectors exist in JSON format for the VIA protocol, following the established vector structure from v1.0
  2. A test loads and verifies VIA vectors, confirming reproducible protocol execution
  3. Demo script reports per-step timing and communication sizes (query, answer, public params = 0) for VIA
**Plans**: 2/2 plans complete
Plans:
- [x] 14-01-PLAN.md -- Migrate VIA-C artifacts to package-scoped locations, create VIA sizes.py and demo.py
- [x] 14-02-PLAN.md -- VIA deterministic test vectors and validation

### Phase 15: Documentation
**Goal**: Developers unfamiliar with VIA can understand the pir/via/ package structure, API, and relationship to the paper
**Depends on**: Phase 14
**Requirements**: DOC-01
**Success Criteria** (what must be TRUE):
  1. pir/via/README.md exists with API reference, module descriptions, and cross-references to paper Figure 4
  2. README documents the key differences between VIA and VIA-C (no offline communication, direct RGSW queries, ring switch before CMux)
**Plans**: 1/1 plans complete
Plans:
- [x] 15-01-PLAN.md -- VIA module README.md with API docs, parameter presets, key differences from VIA-C

## Progress

**Execution Order:**
Phases execute in numeric order: 11 -> 12 -> 13 -> 14 -> 15

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Ring Foundation | v1.0 | 3/3 | Complete | 2026-03-09 |
| 2. Gadget Decomposition | v1.0 | 2/2 | Complete | 2026-03-09 |
| 3. RLWE Encryption | v1.0 | 2/2 | Complete | 2026-03-09 |
| 4. Modulus/Ring Switching | v1.0 | 2/2 | Complete | 2026-03-09 |
| 5. Homomorphic Gates | v1.0 | 2/2 | Complete | 2026-03-10 |
| 6. LWE-to-RLWE Conversion | v1.0 | 2/2 | Complete | 2026-03-10 |
| 7. Query/Response Compression | v1.0 | 2/2 | Complete | 2026-03-10 |
| 8. VIA-C Protocol Integration | v1.0 | 2/2 | Complete | 2026-03-10 |
| 8.1 REALISTIC_PARAMS Fix | v1.0 | 1/1 | Complete | 2026-03-12 |
| 9. Test Vectors/Demo | v1.0 | 3/3 | Complete | 2026-03-11 |
| 10. Module Documentation | v1.0 | 1/1 | Complete | 2026-03-16 |
| 11. VIA Parameters and Types | v1.1 | 1/1 | Complete    | 2026-04-02 |
| 12. VIA Client | v1.1 | 2/2 | Complete    | 2026-04-02 |
| 13. VIA Server and Protocol Tests | v1.1 | 2/2 | Complete    | 2026-04-07 |
| 14. Test Vectors and Demo | v1.1 | 2/2 | Complete    | 2026-04-07 |
| 15. Documentation | v1.1 | 1/1 | Complete    | 2026-04-08 |
