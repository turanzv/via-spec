# VIA-C PIR Reference Specification

## What This Is

A Python reference specification for the VIA-C Private Information Retrieval scheme. It provides three things: clean Protocol-based abstractions that developers or AI agents can implement against, a comprehensive test suite that any implementation can use to verify correctness and adherence, and an unoptimized reference implementation that prioritizes clarity over performance. This follows the same pattern as the team's existing rms24-plinko-spec.

## Core Value

Any correct VIA-C implementation — regardless of language or optimization level — can verify its correctness by passing this spec's test suite.

## Requirements

### Validated

(None yet — ship to validate)

### Active

- [ ] Polynomial ring abstraction (Protocol interface for R_{n,q} arithmetic: add, multiply, modular reduction, negacyclic semantics)
- [ ] Polynomial ring reference implementation (pure Python or galois-backed, supporting configurable degree n and modulus q)
- [ ] RLWE encryption/decryption abstraction (Protocol interface for KeyGen, Ecd, Enc, Dec over R_{n,q})
- [ ] RLWE reference implementation (secret key generation with configurable distribution, encoding with Delta scaling, encrypt/decrypt)
- [ ] RLev ciphertext type and gadget product operation (tuple of RLWE encryptions at gadget-scaled messages)
- [ ] RGSW ciphertext type and external product operation (pair of RLev samples enabling homomorphic multiplication)
- [ ] Approximate gadget decomposition (configurable base B and depth l, signed balanced representation)
- [ ] Modulus switching (rescale ciphertexts between moduli q1 -> q2 with rounding)
- [ ] Ring embedding and projection functions (iota: R_{n2} -> R_{n1} and pi: R_{n1} -> R_{n2}^d)
- [ ] Ring switching with key (RingSwitch: RLWE over R_{n1} -> RLWE over R_{n2} using ring-switching key)
- [ ] CMux gate (homomorphic 1-out-of-2 multiplexer via external product)
- [ ] 1-out-of-2^m CMux (Algorithm 1 from paper: recursive binary tree selection)
- [ ] DMux gate (homomorphic 1-to-2 demultiplexer via external product)
- [ ] 1-to-2^m DMux (Algorithm 2 from paper: recursive binary tree distribution)
- [ ] LWE-to-RLWE conversion (iterative MLWE-to-MLWE conversion with 2 log n key-switching steps)
- [ ] MLWE ciphertext type and operations (embedding, extraction, key switching)
- [ ] RLWE-to-RGSW conversion (using gadget product with RLev of S^2)
- [ ] CRot — Controlled Rotation (homomorphic rotation using RGSW-encrypted rotation bits)
- [ ] Query compression (QueryCompSetup, QueryComp, QueryDecomp — compress RGSW queries to LWE ciphertexts)
- [ ] Response compression (RespCompSetup, RespComp, RespCompRecover — ring switch + modulus switch for compact answers)
- [ ] Database encoding (SetupDB: lay out N records as I x J matrix over R_{n1,p} with ring embedding)
- [ ] VIA-C PIR Protocol interface (Protocol classes for PIRClient, PIRServer, PIRParams following rms24-plinko-spec pattern)
- [ ] VIA-C Setup (generate secret keys s, S1, S2; create query compression and response compression public parameters)
- [ ] VIA-C Query (index -> compressed LWE query via QueryComp)
- [ ] VIA-C Answer (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp)
- [ ] VIA-C Recover (RespCompRecover: decrypt answer to recover plaintext record)
- [ ] Parameterizable configuration (PIRParams with configurable n1, n2, moduli chain q1>q2>q3>q4>p, gadget bases, security parameter)
- [ ] Named parameter presets for demo (targeting <=1GB database, 32-byte records)
- [ ] Unit tests for every module (polynomial ring, encryption, gadget decomposition, each building block independently)
- [ ] End-to-end PIR correctness test (Setup -> Query -> Answer -> Recover roundtrip returns correct record)
- [ ] Cross-implementation test vectors (deterministic outputs with fixed seeds for external implementations to validate against)
- [ ] Demo script (end-to-end usage example, analogous to rms24-plinko-spec/demo.py)

### Out of Scope

- VIA (standard, no offline communication) — abstractions designed to support it later, but not implemented now
- VIA-B (batch query variant) — can be added as a future milestone
- Respire — abstractions are compatible, but not implemented now
- Performance optimization (NTT, AVX/SIMD, parallelism) — this is a reference implementation prioritizing clarity
- Keyword PIR wrapper — can be layered on later if needed
- Noise budget / error analysis testing — correctness tests are sufficient; noise analysis is in the paper

## Context

The VIA-C protocol (Liu, Wang, Zhang 2025) is a communication-efficient lattice-based single-server PIR scheme with offline communication. It builds on VIA (which eliminates offline communication via DMux-CMux) by adding:
- **Query compression**: LWE-to-RLWE conversion reduces query to O(log N) LWE ciphertexts
- **Response compression**: Ring switching + modulus switching (from Respire) compresses the answer

The protocol operates over polynomial rings R_{n,q} = Z_q[X]/(X^n + 1) with a chain of moduli q1 > q2 > q3 > q4 > p. The database is arranged as an I x J matrix where each cell is a polynomial in R_{n1,p}. The query flow is:

1. **Setup**: Client generates keys (s, S1, S2), creates LWE-to-RLWE and RLWE-to-RGSW conversion keys, ring-switching key
2. **Query**: Client compresses index into LWE ciphertexts
3. **Answer**: Server decompresses query, runs DMux (row selection), modulus switches, first-dimension folding, CMux (column selection), CRot, and response compression
4. **Recover**: Client decrypts compressed answer

The team's existing rms24-plinko-spec provides the architectural pattern: Protocol-based interfaces in `pir/protocols.py`, scheme implementations in `pir/scheme_name/`, primitives in `pir/primitives/`, tests in `tests/`.

Reference materials:
- VIA paper: `refs/2025-2074-3.pdf`
- Respire paper: `refs/2024-1165-3.pdf`
- VIA C++ implementation: `refs/VIA/`
- Respire Rust implementation: `refs/respire/`
- Existing spec pattern: `refs/rms24-plinko-spec/`

## Constraints

- **Language**: Python — matching rms24-plinko-spec convention
- **Dependencies**: Minimal — galois for polynomial ring arithmetic (behind a Protocol interface), pytest for tests, stdlib otherwise
- **Architecture**: Protocol-based (Python `typing.Protocol`) — all abstractions must be structural, not nominal, enabling drop-in replacement
- **Correctness over performance**: No NTT required. Pure polynomial multiplication is acceptable. The reference implementation must be correct, readable, and match the paper's algorithms
- **Extensibility**: Ring and encryption abstractions must not assume VIA-C specifics, so VIA or Respire implementations can reuse them later

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| VIA-C only scope | Focus on one scheme first; abstractions designed for extensibility | — Pending |
| Protocol-based interfaces at every level | Matches rms24-plinko-spec pattern; enables drop-in optimized implementations | — Pending |
| galois library for ring arithmetic | Supports polynomial rings over finite fields; avoids reimplementing modular arithmetic | — Pending |
| Skip NTT in reference impl | NTT is a performance optimization; schoolbook multiplication is correct and clearer | — Pending |
| Parameterizable with presets | Flexibility for testing at small parameters + real parameters for demo | — Pending |
| Deterministic test vectors | Fixed seeds produce reproducible outputs any implementation can check against | — Pending |

---
*Last updated: 2026-03-08 after initialization*
