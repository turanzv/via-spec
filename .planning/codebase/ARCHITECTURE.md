# Architecture

**Analysis Date:** 2026-03-08

## Pattern Overview

**Overall:** Specification-first research project with reference implementations informing a new C implementation (VIA-C)

This repository is a **specification workspace** for building communication-efficient single-server Private Information Retrieval (PIR) schemes. The project's own code (in `pir/via-c/`) is an empty scaffold. The primary content is three reference implementations under `refs/` and two academic papers that define the target protocols.

**Key Characteristics:**
- The project's deliverable (`pir/via-c/`) is not yet implemented
- Three reference implementations provide architectural templates and algorithmic guidance
- Two academic papers (`refs/2025-2074-3.pdf` for VIA/VIA-C, `refs/2024-1165-3.pdf` for Respire) define the protocols
- The rms24-plinko-spec reference is explicitly designed as an "anchor for AI-assisted development" -- a readable Python spec for porting to C
- The VIA C++ reference provides the target protocol's FHE-based implementation
- The Respire Rust reference provides a lattice-based PIR implementation with ring operations

## Reference Implementations

### 1. rms24-plinko-spec (Python) -- Primary Architectural Reference

**Purpose:** Readable, executable specification of Piano-like PIR schemes (client-dependent preprocessing model). Explicitly designed for AI-assisted porting.

**Location:** `refs/rms24-plinko-spec/`

**Architecture Pattern:** Protocol-oriented design with pluggable PIR backends

**Layers:**

**Protocol Layer:**
- Purpose: Define abstract interfaces (PIRClient, PIRServer, PIRParams, PIRModule)
- Location: `refs/rms24-plinko-spec/pir/protocols.py`
- Contains: Python Protocol classes (structural typing)
- Used by: All PIR scheme implementations and the keyword PIR layer

**Primitives Layer:**
- Purpose: Cryptographic primitive interfaces (PRP, PMNS, InvertiblePRF)
- Location: `refs/rms24-plinko-spec/pir/primitives/`
- Contains: Protocol interfaces only; concrete implementations live in `pir/plinko/`
- Key files: `refs/rms24-plinko-spec/pir/primitives/prp.py`, `refs/rms24-plinko-spec/pir/primitives/pmns.py`, `refs/rms24-plinko-spec/pir/primitives/iprf.py`

**Scheme Layer (RMS24):**
- Purpose: Simpler PIR scheme with linear hint search/update
- Location: `refs/rms24-plinko-spec/pir/rms24/`
- Contains: Params, Client, Server, Query/Response/EntryUpdate messages, utils (PRF, xor_bytes)
- Key files:
  - `refs/rms24-plinko-spec/pir/rms24/params.py`: Parameter configuration with validation
  - `refs/rms24-plinko-spec/pir/rms24/client.py`: Client with hint generation, query, extract, replenish, update
  - `refs/rms24-plinko-spec/pir/rms24/server.py`: Server with database storage, streaming, answer, update
  - `refs/rms24-plinko-spec/pir/rms24/messages.py`: Query (mask + offsets), Response (parity_0 + parity_1), EntryUpdate (index + delta)
  - `refs/rms24-plinko-spec/pir/rms24/utils.py`: PRF (SHAKE-256), find_cutoff, xor_bytes, entries_to_blocks

**Scheme Layer (Plinko):**
- Purpose: PIR scheme with invertible PRF for O-tilde(1) hint operations
- Location: `refs/rms24-plinko-spec/pir/plinko/`
- Contains: Same structure as RMS24 plus iPRF components (PRP, PMNS, InvertiblePRF)
- Key files:
  - `refs/rms24-plinko-spec/pir/plinko/client.py`: Client with iPRF-based hint search and query cache for decoy queries
  - `refs/rms24-plinko-spec/pir/plinko/server.py`: Server (identical interface to RMS24)
  - `refs/rms24-plinko-spec/pir/plinko/iprf.py`: Invertible PRF = PRP composed with PMNS
  - `refs/rms24-plinko-spec/pir/plinko/prp.py`: Small-domain pseudorandom permutation (Sometimes-Recurse Shuffle)
  - `refs/rms24-plinko-spec/pir/plinko/pmns.py`: Pseudorandom multinomial sampler

**Keyword PIR Layer:**
- Purpose: Convert sparse keyword lookups to dense index PIR via cuckoo hashing
- Location: `refs/rms24-plinko-spec/pir/keyword_pir/`
- Contains: KPIRClient, KPIRServer, KPIRParams, CuckooHash, CuckooTable
- Depends on: Any PIR scheme module (rms24 or plinko) -- accepts a `pir_module` argument
- Key files:
  - `refs/rms24-plinko-spec/pir/keyword_pir/client.py`: Wraps PIR client with keyword-to-index translation
  - `refs/rms24-plinko-spec/pir/keyword_pir/server.py`: Wraps PIR server with cuckoo hash table
  - `refs/rms24-plinko-spec/pir/keyword_pir/cuckoo.py`: Cuckoo hashing implementation
  - `refs/rms24-plinko-spec/pir/keyword_pir/params.py`: KPIR parameter configuration

### 2. VIA (C++) -- Target Protocol Reference

**Purpose:** Academic C++ implementation of the VIA and VIA-C protocols using FHE/lattice-based cryptography. This is the protocol that `pir/via-c/` aims to implement as a specification.

**Location:** `refs/VIA/`

**Architecture Pattern:** Monolithic C++ with compile-time parameters and Intel HEXL for NTT acceleration

**Key Components:**
- `refs/VIA/src/core.hpp`: Compile-time constants for all cryptographic parameters (moduli, degrees, gadget parameters). Database dimensions configured via `LOG_ROW` and `LOG_COL`.
- `refs/VIA/src/FHE_LWE.hpp` / `refs/VIA/src/FHE_LWE.cpp`: Core FHE engine -- LWE/RLWE/RGSW encryption, external products, CMux/DMux operations, ring switching key generation
- `refs/VIA/src/VIAClient.hpp`: VIA client -- Query (encrypt index bits as RLWE/RGSW ciphertexts), Recover (decrypt RLWE response)
- `refs/VIA/src/VIAServer.hpp`: VIA server -- SetupDatabase (NTT transform), Answer (DMux + FirstDim + RingSwitch + CMux + ModSwitch pipeline)
- `refs/VIA/src/VIA_CClient.hpp`: VIA-C client -- Setup (key switching keys), Query (encrypt as LWE ciphertexts), Recover
- `refs/VIA/src/VIA_CServer.hpp`: VIA-C server -- Answer pipeline using LWE-to-RLWE conversion
- `refs/VIA/src/test.cpp`: Test harness running VIA and VIA-C experiments
- Sample types: `refs/VIA/src/RlweSample.hpp`, `refs/VIA/src/RgswSample.hpp`, `refs/VIA/src/LweSample.hpp`, `refs/VIA/src/MlweSample.hpp`, `refs/VIA/src/MlevKSKSample.hpp`, `refs/VIA/src/RlevSample.hpp`

### 3. Respire (Rust) -- Lattice-Based PIR Reference

**Purpose:** High-rate lattice-based PIR for databases with small records, using ring switching for response compression.

**Location:** `refs/respire/`

**Architecture Pattern:** Rust library with const-generic parameters and SIMD optimization

**Key Components:**
- `refs/respire/src/lib.rs`: Library root
- `refs/respire/src/math/`: Math primitives (NTT, modular arithmetic, cyclotomic polynomials, matrices, discrete Gaussian sampling)
- `refs/respire/src/pir/`: PIR protocol (respire.rs, noise analysis, cuckoo hashing)
- `refs/respire/src/bin/`: Parameterized binary configurations (e.g., `1g256.rs` = 1GB database, 256-byte records)

## Data Flow

### Piano-like PIR (RMS24/Plinko) -- from rms24-plinko-spec

**Offline Phase:**
1. Client generates PRF key and initializes hint arrays
2. Client computes cutoffs for each hint (determines which blocks contribute to hint parity)
3. Server streams database to client entry-by-entry
4. Client accumulates XOR parities for each hint during stream

**Online Phase (Query):**
1. Client finds a hint covering the target index (linear scan in RMS24, iPRF inverse in Plinko)
2. Client builds query: bitmask splitting blocks into two subsets + per-block offsets
3. Server computes XOR parity of entries selected by each subset
4. Client extracts result by XORing server's parity with stored hint parity
5. Client replenishes consumed hint by promoting a backup hint

**Update Phase:**
1. Server computes delta (XOR of old and new value) for each updated entry
2. Client updates all affected hints by XORing delta into their parities

### VIA/VIA-C Protocol -- from VIA reference

**VIA Query Flow:**
1. Client encrypts index bits as RLWE ciphertexts (row bits) and RGSW ciphertexts (column bits)
2. Client generates ring switching key
3. Server performs DMux (demultiplexer) expansion using RGSW external products
4. Server computes First Dimension (inner product of encrypted selection vector with database)
5. Server performs Ring Switch (dimension reduction from degree-2048 to degree-512)
6. Server performs CMux (multiplexer) column selection using RGSW external products
7. Server modulus-switches result to smaller modulus
8. Client decrypts RLWE result

**VIA-C Query Flow (communication-efficient variant):**
1. Client encrypts index bits as LWE ciphertexts (much smaller than RLWE)
2. Server converts LWE ciphertexts to RLWE/RGSW using key switching
3. Server follows same pipeline (DMux + FirstDim + RingSwitch + CMux + ModSwitch)
4. Server optionally performs blinded extraction (RLWE to LWE) for smaller response

**State Management:**
- rms24-plinko-spec: Client-side hint state (cutoffs, extras, parities, flips, backup_parities_high), query_cache in Plinko
- VIA: No client-side state beyond secret keys (no offline preprocessing / hints)
- VIA-C: Client-side key switching keys (generated during setup phase)

## Key Abstractions

**PIR Protocol Interfaces (rms24-plinko-spec):**
- Purpose: Define pluggable client/server/params for any Piano-like PIR scheme
- Location: `refs/rms24-plinko-spec/pir/protocols.py`
- Pattern: Python Protocol classes (structural typing, duck typing)
- Key interfaces: `PIRClient` (generate_hints, query, extract, replenish_hints, update_hints, remaining_queries), `PIRServer` (stream_database, answer, update_entries), `PIRParams` (num_entries, entry_size)

**PIR Module (rms24-plinko-spec):**
- Purpose: Package a complete PIR scheme as a module with Client, Server, create_params
- Location: `refs/rms24-plinko-spec/pir/protocols.py` (PIRModule protocol)
- Pattern: Module-level exports enabling `pir_module.Client(params)` and `pir_module.Server(database, params)`
- Examples: `refs/rms24-plinko-spec/pir/rms24/__init__.py`, `refs/rms24-plinko-spec/pir/plinko/__init__.py`

**Hint State (rms24-plinko-spec):**
- Purpose: Client-side storage enabling sublinear online queries
- Pattern: Parallel arrays (cutoffs, extras, parities, flips) indexed by hint_id
- Regular hints (0..num_reg_hints-1) for queries; backup hints (num_reg_hints..num_total_hints-1) for replenishment

**FHE Sample Types (VIA):**
- Purpose: Represent encrypted data at various levels of the FHE hierarchy
- Location: `refs/VIA/src/RlweSample.hpp`, `refs/VIA/src/RgswSample.hpp`, `refs/VIA/src/LweSample.hpp`
- Pattern: Structs with aligned memory allocation for AVX-512 operations

**Invertible PRF (Plinko):**
- Purpose: Enable O-tilde(1) hint search and update (vs linear scan)
- Location: `refs/rms24-plinko-spec/pir/plinko/iprf.py`
- Pattern: Composition of PRP (permutation) and PMNS (multinomial sampler); `forward(x) = PMNS(PRP(x))`, `inverse(y) = {PRP^-1(z) : z in PMNS^-1(y)}`

## Entry Points

**rms24-plinko-spec:**
- Location: `refs/rms24-plinko-spec/demo.py`
- Triggers: `python3 demo.py --rms24|--plinko|--kpir-rms24|--kpir-plinko|--benchmark`
- Responsibilities: Creates database, instantiates Client/Server, runs offline/online/update phases with benchmarking

**VIA:**
- Location: `refs/VIA/src/test.cpp`
- Triggers: Compile with `CMakeLists.txt` and run
- Responsibilities: Runs VIA and VIA-C experiments with timing

**Respire:**
- Location: `refs/respire/src/bin/*.rs` (e.g., `refs/respire/src/bin/1g256.rs`)
- Triggers: `cargo run --release --bin <name> <trials>`
- Responsibilities: Runs PIR experiments for specific parameter configurations

## Error Handling

**Strategy (rms24-plinko-spec):** Fail-fast with RuntimeError for protocol violations

**Patterns:**
- State machine enforcement: `Must call generate_hints() before querying`, `Must call query() before extract()`, `Previous query batch not yet completed`
- Parameter validation in `__post_init__`: `num_entries must be at least 1`, `block_size must be a power of 2`
- Graceful degradation: `find_cutoff` returns 0 on boundary collisions; callers skip hints with cutoff == 0

**Strategy (VIA C++):** No explicit error handling; academic prototype assumes valid inputs

## Cross-Cutting Concerns

**Logging:** Console output with timing in VIA C++; `RUST_LOG=info` in Respire; `# OPT:` and `# SEC:` inline comments in rms24-plinko-spec
**Validation:** Parameter validation in dataclass `__post_init__` methods (rms24-plinko-spec); compile-time constants (VIA)
**Authentication:** Not applicable (PIR is a privacy primitive, not an auth system)
**Security annotations:** `# SEC:` comments in rms24-plinko-spec mark security-critical decisions (PRF key refresh, domain separation, random subset assignment, power-of-2 block sizes to avoid modular bias)

---

*Architecture analysis: 2026-03-08*
