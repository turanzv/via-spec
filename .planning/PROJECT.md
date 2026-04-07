# VIA-C PIR Reference Specification

## What This Is

A Python reference specification for the VIA-C Private Information Retrieval scheme. It provides three things: clean Protocol-based abstractions that developers or AI agents can implement against, a comprehensive test suite that any implementation can use to verify correctness and adherence, and an unoptimized reference implementation that prioritizes clarity over performance. This follows the same pattern as the team's existing rms24-plinko-spec.

## Core Value

Any correct VIA-C implementation — regardless of language or optimization level — can verify its correctness by passing this spec's test suite.

## Requirements

### Validated

- ✓ Polynomial ring abstraction (Protocol interface for R_{n,q} arithmetic) — v1.0
- ✓ Polynomial ring reference implementation (pure Python, configurable degree and modulus) — v1.0
- ✓ RLWE encryption/decryption abstraction (Protocol interface for KeyGen, Ecd, Enc, Dec) — v1.0
- ✓ RLWE reference implementation (configurable key distribution, Delta scaling, encrypt/decrypt) — v1.0
- ✓ RLev ciphertext type and gadget product operation — v1.0
- ✓ RGSW ciphertext type and external product operation — v1.0
- ✓ Approximate gadget decomposition (configurable base B and depth l) — v1.0
- ✓ Modulus switching (rescale ciphertexts between moduli with rounding) — v1.0
- ✓ Ring embedding and projection functions (iota and pi) — v1.0
- ✓ Ring switching with key (RLWE over R_{n1} -> RLWE over R_{n2}) — v1.0
- ✓ CMux gate (homomorphic 1-out-of-2 multiplexer) — v1.0
- ✓ 1-out-of-2^m CMux (Algorithm 1: recursive binary tree selection) — v1.0
- ✓ DMux gate (homomorphic 1-to-2 demultiplexer) — v1.0
- ✓ 1-to-2^m DMux (Algorithm 2: recursive binary tree distribution) — v1.0
- ✓ LWE-to-RLWE conversion (iterative MLWE-to-MLWE cascade) — v1.0
- ✓ MLWE ciphertext type and operations — v1.0
- ✓ RLWE-to-RGSW conversion (gadget product with RLev(S^2)) — v1.0
- ✓ CRot — Controlled Rotation — v1.0
- ✓ Query compression (QueryCompSetup, QueryComp, QueryDecomp) — v1.0
- ✓ Response compression (RespCompSetup, RespComp, RespCompRecover) — v1.0
- ✓ Database encoding (SetupDB: I x J matrix over R_{n1,p}) — v1.0
- ✓ VIA-C PIR Protocol interfaces (PIRClient, PIRServer, PIRParams) — v1.0
- ✓ VIA-C Setup, Query, Answer, Recover — v1.0
- ✓ Parameterizable PIRParams with named presets (toy + realistic) — v1.0
- ✓ Unit tests for every module — v1.0
- ✓ End-to-end PIR correctness test — v1.0
- ✓ Cross-implementation test vectors (deterministic SHAKE-256 seeded) — v1.0
- ✓ Demo script with timing and communication sizes — v1.0
- ✓ Module-level documentation (README.md per package) — v1.0

### Active

#### Current Milestone: v1.1 VIA

**Goal:** Implement the standard VIA PIR protocol which eliminates offline communication, reusing v1.0's primitive building blocks and shared PIRClient/PIRServer interfaces.

**Target features:**
- ✓ VIA-specific parameter presets (toy + realistic) — Phase 11
- ✓ VIA Client class (setup, query, recover) with concrete VIAQuery/VIAAnswer types and decrypt_asymmetric primitive — Phase 12
- ✓ VIA Server implementation (answer method) — Phase 13
- ✓ End-to-end VIA protocol integration tests — Phase 13
- ✓ Cross-implementation test vectors (deterministic, SHAKE-256 seeded) — Phase 14
- ✓ Demo script with timing and communication sizes (0 B offline comm) — Phase 14

#### Current Milestone: v0.1 Lattice Security Helper (workstream: lattice-security-helper)

**Goal:** A two-layer parameter tool: a core RLWE security estimator (primal uSVP / BKZ sieve) and a PIR parameter helper that maps deployment constraints to validated RLWE parameters.

**Target features:**
- Layer 1 — RLWE Security Estimator: given (n, log q, σ, secret distribution), estimate security in bits via primal uSVP. Inverse queries: fix n → max log(q), or fix log(q) → min n
- Layer 2 — PIR Parameter Helper: given target security level and optional PIR constraints, generate valid parameter set or report infeasibility
- Documentation explains primal uSVP model, limitations, and references Albrecht's lattice-estimator
- Pure Python, zero runtime dependencies

### Out of Scope

- VIA (standard, no offline communication) — abstractions designed to support it later, but not implemented now
- VIA-B (batch query variant) — can be added as a future milestone
- Respire — abstractions are compatible, but not implemented now
- Performance optimization (NTT, AVX/SIMD, parallelism) — this is a reference implementation prioritizing clarity
- Keyword PIR wrapper — can be layered on later if needed
- Noise budget / error analysis testing — correctness tests are sufficient; noise analysis is in the paper

## Context

Shipped v1.0 with 10,804 LOC Python, 373 tests, mypy --strict clean.
Tech stack: Pure Python with zero runtime dependencies (galois dropped early — cannot handle composite moduli). pytest + mypy for testing.

The VIA-C protocol (Liu, Wang, Zhang 2025) is a communication-efficient lattice-based single-server PIR scheme with offline communication. It builds on VIA (which eliminates offline communication via DMux-CMux) by adding:
- **Query compression**: LWE-to-RLWE conversion reduces query to O(log N) LWE ciphertexts
- **Response compression**: Ring switching + modulus switching (from Respire) compresses the answer

The protocol operates over polynomial rings R_{n,q} = Z_q[X]/(X^n + 1) with a chain of moduli q1 > q2 > q3 > q4 > p. The database is arranged as an I x J matrix where each cell is a polynomial in R_{n1,p}. The query flow is:

1. **Setup**: Client generates keys (s, S1, S2), creates LWE-to-RLWE and RLWE-to-RGSW conversion keys, ring-switching key
2. **Query**: Client compresses index into LWE ciphertexts
3. **Answer**: Server decompresses query, runs DMux (row selection), modulus switches, first-dimension folding, CMux (column selection), CRot, and response compression
4. **Recover**: Client decrypts compressed answer

Reference materials:
- VIA paper: `refs/2025-2074-3.pdf`
- Respire paper: `refs/2024-1165-3.pdf`
- HE Standard: `refs/HomomorphicEncryptionStandardv1.1.pdf` (parameter tables, BKZ cost models)
- VIA C++ implementation: `refs/VIA/`
- Respire Rust implementation: `refs/respire/`
- Existing spec pattern: `refs/rms24-plinko-spec/`
- Lattice Estimator (external): https://github.com/malb/lattice-estimator

## Constraints

- **Language**: Python — matching rms24-plinko-spec convention
- **Dependencies**: Zero runtime dependencies; pytest + mypy for dev
- **Architecture**: Protocol-based (Python `typing.Protocol`) — all abstractions are structural, not nominal, enabling drop-in replacement
- **Correctness over performance**: No NTT. Pure polynomial multiplication. Reference implementation must be correct, readable, and match the paper's algorithms
- **Extensibility**: Ring and encryption abstractions do not assume VIA-C specifics, so VIA or Respire implementations can reuse them

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| VIA-C only scope | Focus on one scheme first; abstractions designed for extensibility | ✓ Good — clean Protocol interfaces ready for VIA/VIA-B |
| Protocol-based interfaces at every level | Matches rms24-plinko-spec pattern; enables drop-in optimized implementations | ✓ Good — PIRClient/PIRServer/RingElement all Protocol-typed |
| Pure Python, no galois | galois cannot handle composite moduli needed for modulus chains | ✓ Good — zero runtime deps, full control |
| Skip NTT in reference impl | NTT is a performance optimization; schoolbook multiplication is correct and clearer | ✓ Good — clarity preserved |
| Parameterizable with presets | Flexibility for testing at small parameters + real parameters for demo | ✓ Good — TOY_PARAMS for tests, REALISTIC_PARAMS for demo |
| Deterministic test vectors | Fixed seeds produce reproducible outputs any implementation can check against | ✓ Good — SHAKE-256 counter-mode PRG, JSON vectors |
| Per-component key-switching for LWE-to-RLWE | Simpler than Insert+KeySwitch+Extract; mathematically equivalent | ✓ Good — documented deviation |
| Integer-only arithmetic throughout | Avoids float precision loss with large moduli (2^75+) | ✓ Good — no precision issues |

---
## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd:transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd:complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-07 after Phase 14 (test-vectors-and-demo) complete — VIA test vectors, demo, and VIA-C artifact migration*
