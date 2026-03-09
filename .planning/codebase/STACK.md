# Technology Stack

**Analysis Date:** 2026-03-08

## Project Overview

This is a Private Information Retrieval (PIR) research project. The primary implementation target is **VIA-C** (a communication-efficient single-server PIR scheme), to be built in `pir/via-c/`. The codebase currently contains three reference implementations in `refs/` and empty scaffolding for the main project. No primary source code exists yet -- the project is in the specification/design phase.

## Languages

**Primary (Target):**
- C++ (C++17) - The VIA reference implementation uses C++17, and the target directory `pir/via-c/` indicates C++ is the intended language for the main implementation

**Reference Implementations:**
- C++ (C++17) - `refs/VIA/` - VIA and VIA-C PIR schemes (the primary reference to port/re-implement)
- Rust (2021 edition) - `refs/respire/` - Respire PIR protocol (lattice-based, high-rate PIR for small records)
- Python 3 (3.10+) - `refs/rms24-plinko-spec/` - RMS24 and Plinko PIR runnable specification

## Runtime

**VIA Reference (C++):**
- Compiler: Clang 19.1.7 (tested), GCC also supported
- Standard: C++17 (`CMAKE_CXX_STANDARD 17`)
- Build system: CMake >= 3.13
- CPU requirements: AVX-512DQ, AVX-512IFMA52 instruction sets
- Tested platform: Ubuntu 22.04.5, AMD Ryzen 9 9950X, 128GB RAM

**Respire Reference (Rust):**
- Rust >= 1.76.0
- Cargo package manager
- Lockfile: present (`refs/respire/Cargo.lock`)
- CPU optimization: AVX2 recommended (`RUSTFLAGS="-C target-cpu=native"`)

**RMS24-Plinko Reference (Python):**
- Python 3.10+ (uses `int | None` union syntax)
- No virtual environment configuration
- Standard library only (no external deps beyond pytest)

## Frameworks

**Build (VIA Reference):**
- CMake >= 3.13 - Build system for C++ code
- Config: `refs/VIA/CMakeLists.txt`
- Optimization flags: `-O3 -DNDEBUG -march=native`
- AVX-512 flags: `-mavx512dq -mavx512ifma`

**Build (Respire Reference):**
- Cargo - Rust build system
- Config: `refs/respire/Cargo.toml`
- Profile: `release` and custom `release-with-debug`
- Benchmarks via Criterion

**Testing:**
- pytest >= 7.0.0 - Python test runner for rms24-plinko-spec (`refs/rms24-plinko-spec/requirements.txt`)
- Criterion 0.5.1 - Rust benchmarking for Respire (`refs/respire/Cargo.toml`)

## Key Dependencies

**VIA Reference - Critical:**
- Intel HEXL (libhexl.a) - Homomorphic Encryption Acceleration Library
  - Provides: NTT (Number Theoretic Transform), element-wise modular arithmetic (add, sub, mult, reduce)
  - Used via: `intel::hexl::NTT`, `intel::hexl::EltwiseMultMod`, `intel::hexl::EltwiseAddMod`, `intel::hexl::EltwiseSubMod`
  - Statically linked: `refs/VIA/lib/libhexl.a`
  - Headers: `refs/VIA/include/hexl/`
  - Source: [github.com/IntelLabs/hexl](https://github.com/IntelLabs/hexl)
- `<immintrin.h>` - Intel intrinsics for AVX-512 SIMD operations (used in `refs/VIA/src/functions.hpp`)

**Respire Reference - Critical:**
- `rand` 0.8.5 + `rand_chacha` 0.3.1 - Cryptographic RNG (ChaCha20)
- `bitvec` 1.0.1 - Bit-level data structures
- `itertools` 0.12.1 - Iterator combinators
- `clap` 4.5.4 - CLI argument parsing
- `log` 0.4.21 + `env_logger` 0.11.3 - Logging
- `once_cell` 1.17.1 - Lazy statics
- `rand_distr` 0.4.3 - Probability distributions (discrete Gaussian)

**RMS24-Plinko Reference - Critical:**
- Python standard library only:
  - `hashlib` (SHAKE-256 for PRF)
  - `secrets` (cryptographic random generation)
  - `struct` (binary packing)
  - `dataclasses` (data modeling)
  - `collections.abc` (protocol types)
  - `typing` (Protocol for interfaces)

## Configuration

**VIA Reference Build:**
- Parameters configured via compile-time constants in `refs/VIA/src/core.hpp`
  - Database dimensions: `LOG_ROW`, `LOG_COL`
  - Moduli: `MODULUS_Q1`, `MODULUS_Q2`, `MODULUS_Q3`, `MODULUS_Q4` (VIA), plus `*C` variants (VIA-C)
  - LWE degrees: `DEGREE1` (2048), `DEGREE2` (512)
  - Gadget parameters: `GADGET1_L`, `GADGET2_L`, bases
  - Error distribution: `STDDEV*` (all 1.0)
  - CRT coefficients: precomputed inverses
- No runtime configuration files or environment variables

**Respire Reference:**
- Parameters configured via const generics in `refs/respire/src/pir/respire.rs`
- Binary configurations: `refs/respire/src/bin/*.rs` (predefined parameter sets like `1g256`, `256m256_4`)
- Runtime: `RUST_LOG=info` for verbose output, `RUSTFLAGS="-C target-cpu=native"` for performance

**RMS24-Plinko Reference:**
- Parameters configured at runtime via `Params` dataclass (`refs/rms24-plinko-spec/pir/rms24/params.py`)
- CLI args via `argparse` in `refs/rms24-plinko-spec/demo.py`
- Key params: `num_entries`, `entry_size`, `security_param` (default 128), `block_size`

## Platform Requirements

**Development:**
- CPU with AVX-512DQ and AVX-512IFMA52 support (for VIA reference)
  - AMD Ryzen 9 9950X (tested)
  - Intel Ice Lake or newer
- CPU with AVX2 support (for Respire reference, performance-critical)
- CMake >= 3.13, Clang or GCC with C++17 support
- Rust >= 1.76.0 (for Respire reference)
- Python >= 3.10 (for rms24-plinko-spec reference)
- Significant RAM: VIA needs up to 128GB for large databases; Respire needs 17x-57x database size

**Production/Target:**
- Linux (Ubuntu 22.04 tested)
- macOS (current development machine is Darwin, but AVX-512 support limited on Apple Silicon)

## Cryptographic Primitives Used

**Lattice-Based (VIA, Respire):**
- Ring-LWE (RLWE) encryption
- RGSW (Ring-GSW) encryption
- NTT (Number Theoretic Transform) for polynomial multiplication
- CRT (Chinese Remainder Theorem) for modulus representation
- Gadget decomposition
- Modulus switching
- Ring switching (dimension reduction)
- DMux/CMux (binary tree selection via homomorphic operations)

**Information-Theoretic (RMS24-Plinko):**
- PRF via SHAKE-256 (pseudorandom function for block selection)
- XOR-based parity computation
- Cuckoo hashing (for keyword PIR)
- PRP (Pseudorandom Permutation) - small-domain, Sometimes-Recurse Shuffle
- PMNS (Pseudorandom Multinomial Sampler)
- iPRF (Invertible PRF) - composition of PRP and PMNS

## Research Papers

- `refs/2025-2074-3.pdf` - VIA paper: "VIA: Communication-Efficient Single Server Private Information Retrieval" (Liu, Wang, Zhang - AMSS, Chinese Academy of Sciences)
- `refs/2024-1165-3.pdf` - Respire paper: "Respire: High-Rate PIR for Databases with Small Records" (Burton, Menon, Wu - UT Austin / Blyss, ACM CCS 2024)
- RMS24 paper (referenced): "Simple and Practical Amortized Sublinear PIR" (Ren, Mughees, Sun, CCS 2024)
- Plinko paper (referenced): "Plinko: Single-Server PIR with Efficient Updates via Invertible PRFs" (Hoover et al., Eurocrypt 2025)

---

*Stack analysis: 2026-03-08*
