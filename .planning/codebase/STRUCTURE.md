# Codebase Structure

**Analysis Date:** 2026-03-08

## Directory Layout

```
via-spec/
├── .gitignore              # Ignores .planning/, refs/*, __pycache__/, *.pyc, .pytest_cache/
├── .planning/              # GSD planning documents (gitignored)
│   └── codebase/           # Codebase analysis documents
├── pir/                    # PROJECT'S OWN PIR IMPLEMENTATION (scaffold only)
│   └── via-c/              # VIA-C specification implementation (EMPTY)
├── tests/                  # Project test suite (EMPTY)
└── refs/                   # Reference implementations and papers (gitignored)
    ├── 2024-1165-3.pdf     # Respire paper (Burton, Menon, Wu - ACM CCS 2024)
    ├── 2025-2074-3.pdf     # VIA paper (Liu, Wang, Zhang - 2025)
    ├── VIA/                # VIA/VIA-C C++ reference implementation
    ├── respire/            # Respire Rust reference implementation
    └── rms24-plinko-spec/  # RMS24/Plinko Python specification (primary reference)
```

## Directory Purposes

**`pir/`:**
- Purpose: The project's own PIR implementation code
- Contains: Currently only an empty `via-c/` subdirectory
- Status: Scaffold -- no files yet

**`pir/via-c/`:**
- Purpose: Target location for the VIA-C communication-efficient PIR specification
- Contains: Nothing yet (empty directory)
- This is the primary deliverable of the project

**`tests/`:**
- Purpose: Test suite for the project's own PIR implementation
- Contains: Nothing yet (empty directory)

**`refs/`:**
- Purpose: Reference implementations and academic papers used to inform the specification
- Contains: Three reference repos plus two PDF papers
- Gitignored: Yes (listed in `.gitignore` as `refs/*`)
- These are read-only references, not part of the project's deliverable

**`refs/VIA/`:**
- Purpose: C++ implementation of VIA and VIA-C protocols (the target protocols)
- Contains: Header-only C++ with Intel HEXL dependency
- Key files:
  - `refs/VIA/src/core.hpp`: All compile-time cryptographic parameters
  - `refs/VIA/src/FHE_LWE.hpp`: FHE engine interface
  - `refs/VIA/src/FHE_LWE.cpp`: FHE engine implementation
  - `refs/VIA/src/VIAClient.hpp`: VIA client (Query, Recover)
  - `refs/VIA/src/VIAServer.hpp`: VIA server (SetupDatabase, Answer with DMux/FirstDim/RingSwitch/CMux pipeline)
  - `refs/VIA/src/VIA_CClient.hpp`: VIA-C client (Setup, Query with LWE, Recover)
  - `refs/VIA/src/VIA_CServer.hpp`: VIA-C server (Answer with LWE-to-RLWE conversion)
  - `refs/VIA/src/test.cpp`: Test harness
  - `refs/VIA/src/RlweSample.hpp`: RLWE ciphertext type
  - `refs/VIA/src/RgswSample.hpp`: RGSW ciphertext type
  - `refs/VIA/src/LweSample.hpp`: LWE ciphertext type
  - `refs/VIA/src/RlevSample.hpp`: RLEV ciphertext type
  - `refs/VIA/src/MlweSample.hpp`: Module-LWE ciphertext type
  - `refs/VIA/src/MlevKSKSample.hpp`: Module-LEV key switching key type
  - `refs/VIA/src/functions.hpp` / `refs/VIA/src/functions.cpp`: Utility functions (CRT, modSwitch, ring_project, gadget decomposition)
  - `refs/VIA/include/hexl/`: Intel HEXL library headers
  - `refs/VIA/lib/libhexl.a`: Pre-built Intel HEXL static library
  - `refs/VIA/CMakeLists.txt`: Build configuration

**`refs/respire/`:**
- Purpose: Rust implementation of Respire (high-rate lattice PIR for small records)
- Contains: Rust library with math primitives and PIR protocol
- Key files:
  - `refs/respire/Cargo.toml`: Rust dependencies and build config
  - `refs/respire/src/lib.rs`: Library root
  - `refs/respire/src/math/mod.rs`: Math module (NTT, modular arithmetic, polynomials)
  - `refs/respire/src/math/ntt.rs`: Number Theoretic Transform
  - `refs/respire/src/math/int_mod.rs`: Modular integer arithmetic
  - `refs/respire/src/math/int_mod_cyclo.rs`: Cyclotomic polynomial operations
  - `refs/respire/src/math/int_mod_cyclo_crt.rs`: CRT representation of cyclotomic polynomials
  - `refs/respire/src/math/matrix.rs`: Matrix operations over rings
  - `refs/respire/src/math/gadget.rs`: Gadget decomposition
  - `refs/respire/src/math/discrete_gaussian.rs`: Discrete Gaussian sampling
  - `refs/respire/src/pir/mod.rs`: PIR module root
  - `refs/respire/src/pir/pir.rs`: Core PIR protocol traits
  - `refs/respire/src/pir/respire.rs`: Respire protocol implementation
  - `refs/respire/src/pir/noise.rs`: Noise/error analysis
  - `refs/respire/src/pir/cuckoo_respire.rs`: Cuckoo hashing for batch queries
  - `refs/respire/src/bin/*.rs`: Parameterized binary configurations

**`refs/rms24-plinko-spec/`:**
- Purpose: Primary architectural reference -- readable Python specification of Piano-like PIR
- Contains: Python package with PIR protocol interfaces, two scheme implementations, keyword PIR layer, tests
- Key files:
  - `refs/rms24-plinko-spec/demo.py`: CLI demo and benchmarks
  - `refs/rms24-plinko-spec/pir/__init__.py`: Package root exporting all modules
  - `refs/rms24-plinko-spec/pir/protocols.py`: Abstract protocol interfaces (PIRClient, PIRServer, PIRParams, PIRModule)
  - `refs/rms24-plinko-spec/pir/rms24/__init__.py`: RMS24 module exports
  - `refs/rms24-plinko-spec/pir/rms24/params.py`: RMS24 parameters
  - `refs/rms24-plinko-spec/pir/rms24/client.py`: RMS24 client
  - `refs/rms24-plinko-spec/pir/rms24/server.py`: RMS24 server
  - `refs/rms24-plinko-spec/pir/rms24/messages.py`: RMS24 message types
  - `refs/rms24-plinko-spec/pir/rms24/utils.py`: PRF (SHAKE-256), xor_bytes, find_cutoff
  - `refs/rms24-plinko-spec/pir/plinko/__init__.py`: Plinko module exports
  - `refs/rms24-plinko-spec/pir/plinko/client.py`: Plinko client (iPRF-based)
  - `refs/rms24-plinko-spec/pir/plinko/server.py`: Plinko server
  - `refs/rms24-plinko-spec/pir/plinko/iprf.py`: Invertible PRF (PRP + PMNS composition)
  - `refs/rms24-plinko-spec/pir/plinko/prp.py`: Small-domain PRP
  - `refs/rms24-plinko-spec/pir/plinko/pmns.py`: Pseudorandom multinomial sampler
  - `refs/rms24-plinko-spec/pir/primitives/__init__.py`: Primitive interfaces
  - `refs/rms24-plinko-spec/pir/primitives/prp.py`: PRP protocol interface
  - `refs/rms24-plinko-spec/pir/primitives/pmns.py`: PMNS protocol interface
  - `refs/rms24-plinko-spec/pir/primitives/iprf.py`: iPRF protocol interface
  - `refs/rms24-plinko-spec/pir/keyword_pir/__init__.py`: KPIR module exports
  - `refs/rms24-plinko-spec/pir/keyword_pir/client.py`: KPIR client (wraps any PIR client)
  - `refs/rms24-plinko-spec/pir/keyword_pir/server.py`: KPIR server (wraps any PIR server)
  - `refs/rms24-plinko-spec/pir/keyword_pir/cuckoo.py`: Cuckoo hash table
  - `refs/rms24-plinko-spec/pir/keyword_pir/params.py`: KPIR parameters
  - `refs/rms24-plinko-spec/tests/test_correctness.py`: Correctness tests
  - `refs/rms24-plinko-spec/tests/test_cuckoo.py`: Cuckoo hash tests
  - `refs/rms24-plinko-spec/tests/test_iprf.py`: iPRF tests
  - `refs/rms24-plinko-spec/tests/test_keyword_pir.py`: KPIR tests
  - `refs/rms24-plinko-spec/tests/test_plinko_pir.py`: Plinko PIR tests
  - `refs/rms24-plinko-spec/tests/test_plinko_utils.py`: Plinko utility tests
  - `refs/rms24-plinko-spec/tests/test_pmns.py`: PMNS tests
  - `refs/rms24-plinko-spec/tests/test_prp.py`: PRP tests

## Key File Locations

**Entry Points:**
- `refs/rms24-plinko-spec/demo.py`: Python demo/benchmark runner
- `refs/VIA/src/test.cpp`: C++ VIA/VIA-C test harness
- `refs/respire/src/bin/*.rs`: Rust parameterized binaries

**Configuration:**
- `.gitignore`: Git ignore rules (ignores .planning/, refs/*, __pycache__/)
- `refs/VIA/CMakeLists.txt`: C++ build configuration
- `refs/respire/Cargo.toml`: Rust build configuration
- `refs/VIA/src/core.hpp`: Compile-time cryptographic parameters

**Core Logic:**
- `refs/rms24-plinko-spec/pir/protocols.py`: PIR protocol interfaces
- `refs/rms24-plinko-spec/pir/rms24/client.py`: RMS24 client algorithm
- `refs/rms24-plinko-spec/pir/plinko/client.py`: Plinko client algorithm
- `refs/VIA/src/VIAServer.hpp`: VIA server answer pipeline (DMux, FirstDim, RingSwitch, CMux)
- `refs/VIA/src/FHE_LWE.hpp`: FHE encryption primitives

**Testing:**
- `refs/rms24-plinko-spec/tests/`: Python test suite for rms24-plinko-spec
- `tests/`: Project's own test directory (empty)

**Academic Papers:**
- `refs/2025-2074-3.pdf`: VIA paper -- defines the target VIA and VIA-C protocols
- `refs/2024-1165-3.pdf`: Respire paper -- ring switching and response compression techniques

## Naming Conventions

**Files (rms24-plinko-spec):**
- `snake_case.py`: All Python files use snake_case
- Module structure: `__init__.py` in each package exports public API via `__all__`
- Separation: `params.py`, `client.py`, `server.py`, `messages.py`, `utils.py` per scheme

**Files (VIA C++):**
- `PascalCase.hpp`: Type definition headers (e.g., `RlweSample.hpp`, `RgswSample.hpp`, `LweSample.hpp`)
- `PascalCase.hpp`: Class headers (e.g., `VIAClient.hpp`, `VIAServer.hpp`, `VIA_CClient.hpp`)
- `lowercase.hpp`/`lowercase.cpp`: Utility files (e.g., `core.hpp`, `functions.hpp`, `functions.cpp`)

**Files (Respire Rust):**
- `snake_case.rs`: All Rust files use snake_case
- `mod.rs`: Module root files

**Directories:**
- `snake_case/`: Python packages (e.g., `keyword_pir/`, `rms24/`, `plinko/`)
- `PascalCase/`: C++ reference directory name (`VIA/`)
- `lowercase/`: Rust directories (e.g., `math/`, `pir/`, `bin/`)

## Where to Add New Code

**New VIA-C specification code:**
- Primary code: `pir/via-c/`
- Tests: `tests/`
- Follow the architectural pattern from `refs/rms24-plinko-spec/pir/` (protocol interfaces, scheme modules with params/client/server/messages/utils)
- The Python spec pattern (from rms24-plinko-spec) is the most relevant template: readable, well-documented, with `# OPT:` and `# SEC:` annotations

**New PIR scheme implementation:**
- Create new directory under `pir/` (e.g., `pir/via/`, `pir/via-c/`)
- Follow module pattern: `__init__.py` exporting Client, Server, create_params
- Include: `params.py`, `client.py`, `server.py`, `messages.py`, `utils.py`

**New cryptographic primitives:**
- If extending with FHE primitives (for VIA-C): create under `pir/via-c/` or a shared `pir/fhe/` directory
- Follow the primitives pattern from `refs/rms24-plinko-spec/pir/primitives/` for interfaces

**New tests:**
- Place in `tests/` at project root
- Follow naming pattern from `refs/rms24-plinko-spec/tests/` (e.g., `test_correctness.py`, `test_via_c.py`)

**Utilities:**
- Shared helpers: Within the relevant scheme directory (e.g., `pir/via-c/utils.py`)
- Cross-scheme utilities: At `pir/` level if needed

## Special Directories

**`.planning/`:**
- Purpose: GSD planning and analysis documents
- Generated: By GSD tooling
- Committed: No (gitignored)

**`refs/`:**
- Purpose: Read-only reference implementations and papers
- Generated: No (manually added git repos and PDFs)
- Committed: No (gitignored via `refs/*` in `.gitignore`)
- Note: Contains nested `.git/` directories for VIA, respire, and rms24-plinko-spec

**`pir/via-c/`:**
- Purpose: Project deliverable (currently empty scaffold)
- Generated: No (to be implemented)
- Committed: Yes (will be committed when code is written)

**`tests/`:**
- Purpose: Project test suite (currently empty)
- Generated: No (to be implemented)
- Committed: Yes (will be committed when tests are written)

---

*Structure analysis: 2026-03-08*
