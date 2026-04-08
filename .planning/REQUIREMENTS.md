# Requirements: VIA-C PIR Reference Specification

**Defined:** 2026-04-01
**Core Value:** Any correct VIA-C implementation — regardless of language or optimization level — can verify its correctness by passing this spec's test suite.

## v1.1 Requirements

Requirements for VIA standard protocol (eliminates offline communication). Each maps to roadmap phases.

### Parameters & Types

- [x] **PARAM-01**: VIA parameter presets defined (TOY_PARAMS for tests, REALISTIC_PARAMS from paper Appendix B)
- [x] **PARAM-02**: VIA-specific frozen dataclasses (VIAQuery, VIAAnswer, VIAPublicParams) with shared PIRClient/PIRServer protocols
- [x] **PARAM-03**: Database encoding (SetupDB) reused or adapted for VIA's I x J matrix over R_{n1,p}

### Client

- [x] **CLI-01**: User can generate VIA key material (S1 for control, S2 for select, ring-switching key)
- [x] **CLI-02**: User can construct VIA query as direct RGSW ciphertexts (C_ctrl under S1, C_sel under S2) for a given database index
- [x] **CLI-03**: User can recover plaintext from VIA answer using asymmetric-moduli decryption (mask at q3, body at q4)

### Server

- [x] **SRV-01**: Server can execute VIA 6-step Answer pipeline: DMux row selection, first-dimension folding, modulus switch, ring switch (J columns), CMux column selection, final modulus switch
- [x] **SRV-02**: Server pipeline operates CMux in small ring R_{n2,q2} (ring switch before CMux, per paper Figure 4)

### Testing

- [x] **TST-01**: Unit tests for VIA params, client, and server modules
- [x] **TST-02**: End-to-end VIA PIR correctness test (query index, recover correct database element)

### Vectors & Demo

- [x] **VEC-01**: Cross-implementation test vectors with deterministic SHAKE-256 seeds for VIA protocol
- [x] **VEC-02**: Demo script with per-step timing and communication size reporting for VIA

### Documentation

- [x] **DOC-01**: Module-level README.md for pir/via/ package

## Future Requirements

Deferred to future milestones. Tracked but not in current roadmap.

### VIA Variants

- **VAR-01**: VIA-B batch query variant
- **VAR-02**: Respire protocol implementation
- **VAR-03**: Section 3.2 optimizations (c_rot pre-expansion, asymmetric RGSW gadgets)

### Performance

- **PERF-01**: NTT-based polynomial multiplication
- **PERF-02**: Parallelized server pipeline

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| VIA-B batch queries | Separate protocol variant, defer to future milestone |
| Respire protocol | Compatible abstractions exist, but separate scope |
| NTT / performance optimization | Reference spec prioritizes clarity over speed |
| Section 3.2 optimizations | C++ optimization (pre-expanded c_rot[8]); implement base Figure 4 first for reference clarity |
| Keyword PIR wrapper | Can be layered on later |
| Noise budget / error analysis | Correctness tests sufficient; noise analysis in paper |
| Asymmetric RGSW gadget depths | C++ optimization; symmetric depths for reference spec simplicity |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| PARAM-01 | Phase 11 | Complete |
| PARAM-02 | Phase 11 | Complete |
| PARAM-03 | Phase 11 | Complete |
| CLI-01 | Phase 12 | Complete |
| CLI-02 | Phase 12 | Complete |
| CLI-03 | Phase 12 | Complete |
| SRV-01 | Phase 13 | Complete |
| SRV-02 | Phase 13 | Complete |
| TST-01 | Phase 13 | Complete |
| TST-02 | Phase 13 | Complete |
| VEC-01 | Phase 14 | Complete |
| VEC-02 | Phase 14 | Complete |
| DOC-01 | Phase 15 | Complete |

**Coverage:**
- v1.1 requirements: 13 total
- Mapped to phases: 13
- Unmapped: 0

---
*Requirements defined: 2026-04-01*
*Last updated: 2026-04-07 after Phase 14 Plan 01 (VIA demo + sizes) complete*
