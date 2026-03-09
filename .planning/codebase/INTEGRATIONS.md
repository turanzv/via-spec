# External Integrations

**Analysis Date:** 2026-03-08

## Overview

This is a self-contained cryptographic research project with **no external API calls, databases, cloud services, or network integrations**. All computation is local. The project implements Private Information Retrieval (PIR) protocols that are inherently offline/computational -- they process in-memory databases without network I/O in their current form.

## APIs & External Services

**None.** This project has zero external API dependencies. All three reference implementations are standalone computational libraries/executables.

## Data Storage

**Databases:**
- No external databases. PIR databases are generated and held in-memory:
  - VIA (`refs/VIA/src/VIAServer.hpp`): `std::vector<uint64_t*> database` -- in-memory array of NTT-transformed polynomial vectors
  - Respire (`refs/respire/src/pir/respire.rs`): Encoded database via `encode_db()` -- in-memory matrix of ring elements
  - RMS24-Plinko (`refs/rms24-plinko-spec/pir/rms24/server.py`): `list[bytes]` -- in-memory list of byte entries

**File Storage:**
- Local filesystem only
- Intel HEXL static library: `refs/VIA/lib/libhexl.a`
- No file I/O in any reference implementation (all data generated at runtime)

**Caching:**
- None. All state is ephemeral, held in process memory.

## Authentication & Identity

**Not applicable.** PIR schemes provide cryptographic privacy guarantees at the protocol level:
- Client privacy is ensured by encryption (VIA/Respire) or information-theoretic techniques (RMS24-Plinko)
- No user authentication, no identity providers, no sessions
- Secret keys are generated locally and never transmitted

## Monitoring & Observability

**Error Tracking:**
- None (research code)

**Logs:**
- VIA: `std::cout` timing output with formatted box-drawing characters
- Respire: `log` crate with `env_logger` (`RUST_LOG=info` for detailed output)
- RMS24-Plinko: `print()` statements in `demo.py`

**Benchmarking:**
- VIA: `std::chrono::high_resolution_clock` for microsecond-level timing per operation phase
- Respire: Criterion benchmarks (`refs/respire/benches/math.rs`, `refs/respire/benches/pir.rs`)
- RMS24-Plinko: `time.time()` in `refs/rms24-plinko-spec/demo.py`

## CI/CD & Deployment

**Hosting:**
- Not deployed. Research/academic code run locally.

**CI Pipeline:**
- None detected. No GitHub Actions, no CI configuration files.

## Environment Configuration

**Required env vars:**
- None required for any reference implementation

**Optional env vars:**
- `RUST_LOG=info` - Enable verbose logging in Respire
- `RUSTFLAGS="-C target-cpu=native"` - Enable AVX2 optimization in Respire

**Secrets:**
- No `.env` files present
- No API keys, tokens, or credentials
- Cryptographic keys are generated at runtime in-memory:
  - VIA: Secret keys via `KGen_1()`, `KGen_2()` in `refs/VIA/src/functions.hpp`
  - Respire: Keys via `ChaCha20Rng` seeded RNG
  - RMS24-Plinko: PRF keys via `secrets.token_bytes(32)` in `refs/rms24-plinko-spec/pir/rms24/utils.py`

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

## Third-Party Libraries

**Intel HEXL (Hardware-Accelerated Encryption Library):**
- Role: Core cryptographic acceleration for VIA reference
- Integration: Static library linkage (`libhexl.a`)
- Header location: `refs/VIA/include/hexl/`
- Key APIs used:
  - `intel::hexl::NTT` - Number Theoretic Transform (forward/inverse)
  - `intel::hexl::EltwiseMultMod` - Element-wise modular multiplication
  - `intel::hexl::EltwiseAddMod` - Element-wise modular addition
  - `intel::hexl::EltwiseSubMod` - Element-wise modular subtraction
  - `intel::hexl::EltwiseReduceMod` - Element-wise modular reduction
  - `intel::hexl::EltwiseFMAMod` - Fused multiply-add modular
  - `intel::hexl::EltwiseCmpAdd` / `EltwiseCmpSubMod` - Conditional operations
- Source: [github.com/IntelLabs/hexl](https://github.com/IntelLabs/hexl)
- Must be built separately and placed in `lib/` directory
- Requires AVX-512 capable CPU

**No other external integrations.** The codebase is entirely self-contained. Future implementations in `pir/via-c/` will likely depend on Intel HEXL or an equivalent NTT/modular arithmetic library.

## Network Protocol Considerations

While the current implementations are non-networked, the PIR protocol itself defines a client-server communication model:

**VIA Protocol Messages (from `refs/VIA/src/`):**
- Client -> Server: RLWE ciphertexts (`RlweSampleQ1 c_rot[8]`), RGSW ciphertexts (`RgswSampleQ1`, `RgswSampleQ2`), ring switching key (`RingSwitchingKey`)
- Server -> Client: RLWE or LWE ciphertexts (`RlweSampleQ2 result[8]` or `LweSampleQ2 result[8]`)
- Communication size: ~690 KB online for 32 GB database (VIA), ~2.1 KB for VIA-C

**RMS24/Plinko Protocol Messages (from `refs/rms24-plinko-spec/pir/protocols.py`):**
- Offline: Server streams database to client (`Iterator[bytes]`)
- Client -> Server: Query (offsets for block subsets)
- Server -> Client: Response (XOR of selected entries)
- Client -> Server: (none for updates; server pushes `EntryUpdate`)
- Communication: O(sqrt(num_entries)) online

---

*Integration audit: 2026-03-08*
