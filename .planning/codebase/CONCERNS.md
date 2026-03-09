# Codebase Concerns

**Analysis Date:** 2026-03-08

## Project State: Empty Primary Codebase

The `pir/via-c/` and `tests/` directories are empty. The project consists entirely of reference implementations under `refs/` that inform a new specification. The concerns below address both issues in the reference code (which affect specification accuracy) and structural gaps in the project itself.

---

## Tech Debt

**Empty project skeleton with no build system or configuration:**
- Issue: `pir/via-c/` and `tests/` are empty directories with no source files, no build configuration, no `pyproject.toml`, `Cargo.toml`, or `CMakeLists.txt`
- Files: `pir/via-c/` (empty), `tests/` (empty)
- Impact: No executable code exists in the primary project. The entire project is reference material with no implementation path started.
- Fix approach: Define the target language/framework for the specification, add a build system, and scaffold the initial module structure.

**Massive code duplication in VIA reference (VIA vs VIA-C):**
- Issue: `VIAServer.hpp` / `VIA_CServer.hpp` and `VIAClient.hpp` / `VIA_CClient.hpp` duplicate nearly all cryptographic operations (halfExternalProd, externalProd, DMux, CMux) with only parameter differences. The `FHE_LWE` class duplicates Q1 and Q2 operations with near-identical implementations.
- Files: `refs/VIA/src/VIAServer.hpp`, `refs/VIA/src/VIA_CServer.hpp`, `refs/VIA/src/VIAClient.hpp`, `refs/VIA/src/VIA_CClient.hpp`, `refs/VIA/src/FHE_LWE.hpp`, `refs/VIA/src/FHE_LWE.cpp`
- Impact: Any specification derived from this reference must carefully reconcile divergences. Copy-paste bugs (see Known Bugs below) are present.
- Fix approach: When building the specification, extract shared operations into parameterized abstractions (e.g., a single `ExternalProduct(params, ...)` rather than `externalProdQ1()` and `externalProdQ2()`).

**Hard-coded constants with no validation or derivation:**
- Issue: `core.hpp` defines ~80+ compile-time constants (moduli, gadget parameters, CRT coefficients) with no documentation on how they were derived or why they are correct. Relationships between constants (e.g., `GADGET1_BASE = 370758` for `LOG_GADGET1_BASE = 19`) are not verified at compile time.
- Files: `refs/VIA/src/core.hpp`
- Impact: Incorrect parameter values would silently produce wrong results. No tests verify parameter consistency.
- Fix approach: Add `static_assert` or equivalent compile-time checks for derived relationships (e.g., `static_assert(GADGET1_BASE == (1 << LOG_GADGET1_BASE) - some_offset)`). In the specification, document parameter derivation explicitly.

**AVX512 functions duplicated three times per operation (Deg1, Deg2, DegAll):**
- Issue: Every AVX512 operation (`mulC`, `add`, `sub`, `rshiftC`, `lshiftC`, `andC`, `copy`, `negative`, `addC`) exists in three variants: `_Deg1`, `_Deg2`, `_DegAll`. They are identical except for loop count.
- Files: `refs/VIA/src/functions.hpp` (declarations, 260+ lines), `refs/VIA/src/functions.cpp` (implementations)
- Impact: Maintenance burden; bugs fixed in one variant may not be fixed in others.
- Fix approach: Use a single parameterized function or template. The `_DegAll` variants already take a `size` parameter and could replace all three.

---

## Known Bugs

**CRT function uses wrong degree for second operand:**
- Symptoms: `CRT()` in `functions.cpp` line 158 processes `op2` with `DEGREE2` (512) instead of the `size` parameter or `DEGREE1` (2048), while `op1` uses `DEGREE1`. This means only 512 of 2048 elements in `op2` are multiplied by the CRT coefficient.
- Files: `refs/VIA/src/functions.cpp` line 158
- Trigger: Every call to `CRT(result, op1, op2, DEGREE1)` for polynomials of degree 2048.
- Workaround: The same bug exists in `CRT_C()` at line 171. May be masked by NTT domain properties in specific use cases.

**encryptRlweQ1 uses wrong input for second CRT component NTT:**
- Symptoms: At line 117 in `FHE_LWE.cpp`, `nttQ1_2.ComputeForward(error1_2, error1_1, 1, 1)` passes `error1_1` as the source instead of `error1_2`. The error for the second CRT modulus uses the wrong reduced error value.
- Files: `refs/VIA/src/FHE_LWE.cpp` line 117
- Trigger: Every RLWE encryption under Q1.
- Workaround: May be partially masked since errors are small relative to moduli; could manifest as higher decryption noise.

**secretKey1_2 reduced modulo wrong modulus:**
- Symptoms: At line 40 in `FHE_LWE.cpp`, `secretKey1_2` is reduced modulo `MODULUS_Q1_1` instead of `MODULUS_Q1_2`. Since `secretKey1_2` is meant for the second CRT component, this silently corrupts it.
- Files: `refs/VIA/src/FHE_LWE.cpp` line 40
- Trigger: FHE_LWE construction (one-time at initialization).
- Workaround: None. This affects all Q1-domain operations.

**Query_Extraction writes past SelectBits array bounds:**
- Symptoms: In `VIAClient.hpp` line 78, `SelectBits` is declared as `uint8_t SelectBits[LOG_COL-3]` but the loop iterates `for (int i = 0; i < LOG_COL; i++)`, writing 3 elements past the array end.
- Files: `refs/VIA/src/VIAClient.hpp` lines 31, 78-81
- Trigger: Every call to `Query_Extraction()`.
- Workaround: Stack corruption; may not crash if adjacent stack memory is unused.

**VIA_CClient::Recover_Extraction writes to pass-by-value parameter:**
- Symptoms: `Recover_Extraction(LweSampleQ2 ans, int64_t result)` takes `result` by value, so the computed result is discarded and never returned to the caller.
- Files: `refs/VIA/src/VIA_CClient.hpp` line 178
- Trigger: Every VIA-C blinded extraction recovery call.
- Workaround: The caller never sees the result.

**halfExternalProdQ1 uses MODULUS_Q1_1 for Q1_2 modular operations:**
- Symptoms: In both `FHE_LWE.cpp` (lines 167-168) and `VIAServer.hpp` (lines 377-378), `EltwiseMultMod` for `rlweMask2`/`rlweVal2` (the Q1_2 components) uses `MODULUS_Q1_1` as the modulus parameter instead of `MODULUS_Q1_2`.
- Files: `refs/VIA/src/FHE_LWE.cpp` lines 167-168, `refs/VIA/src/VIAServer.hpp` lines 377-378
- Trigger: Every half external product computation on Q1 ciphertexts.
- Workaround: The `input_mod_factor` parameter (value 2) may provide partial correction, but the modulus is still wrong.

**Commented-out destructors cause memory leaks in LweSample classes:**
- Symptoms: `LweSampleQ1` and `LweSampleQ2` destructors have `std::free()` calls commented out, leaking aligned memory on destruction.
- Files: `refs/VIA/src/LweSample.hpp` lines 16-18 (Q1), lines 39-41 (Q2)
- Trigger: Any scope exit or destruction of LWE sample objects.
- Workaround: Only matters for long-running or repeated-allocation scenarios.

**Hardcoded seed for random number generator:**
- Symptoms: `functions.hpp` line 7-8 uses a fixed seed sequence `{142, 258, 1598, 0711, 0212, 2016, 1536}` for the Mersenne Twister PRNG. All runs produce identical random values.
- Files: `refs/VIA/src/functions.hpp` lines 7-8
- Trigger: Every execution.
- Workaround: Acceptable for benchmarking (as stated in README: "academic research purposes only"), but any specification must require cryptographically secure randomness.

**UniformModP uses HALF_MODULUS_P instead of MODULUS_P for negative fixup:**
- Symptoms: `UniformModP()` in `functions.cpp` line 101 converts negative values with `temp_int + HALF_MODULUS_P` instead of `temp_int + MODULUS_P`. This maps negative values to incorrect residues.
- Files: `refs/VIA/src/functions.cpp` line 101
- Trigger: Every call to `UniformModP()`.
- Workaround: May only be used for database generation, limiting impact on correctness.

**VIAServer::Answer uses wrong database/vector indices in First Dimension loop:**
- Symptoms: The First Dimension inner loop at lines 148-151 always references `FirstDimVec[0]` and `database[0]` regardless of the loop variable `i`, computing the same product `ROW` times instead of the actual matrix-vector product.
- Files: `refs/VIA/src/VIAServer.hpp` lines 142-153 (Answer), lines 277-288 (Answer_Extraction)
- Trigger: Every server answer computation.
- Workaround: The outer `j` loop over COL also writes only to index 0 (`FirstDimResMasks[0]`, `FirstDimResVals[0]`). This appears to be a simplification for benchmarking purposes (README notes "simulate memory usage for the full database"), but produces incorrect PIR results.

**encryptRlweQ2 generates mask with wrong distribution:**
- Symptoms: `encryptRlweQ2()` in `FHE_LWE.cpp` line 252 calls `UniformModQ1_1()` to generate the RLWE mask, but Q2-domain operations should use `UniformModQ2()`.
- Files: `refs/VIA/src/FHE_LWE.cpp` line 252
- Trigger: Every RLWE encryption under Q2.
- Workaround: Since `MODULUS_Q1_1 < MODULUS_Q2`, the mask is a subset of valid values. This reduces the effective randomness but doesn't cause overflow.

---

## Security Considerations

**Non-cryptographic PRNG (mt19937_64) used for all randomness:**
- Risk: The Mersenne Twister is not cryptographically secure. An adversary can recover the internal state from 624 outputs, compromising all secret keys and noise values.
- Files: `refs/VIA/src/functions.hpp` lines 8-11
- Current mitigation: README states "academic research purposes only."
- Recommendations: The specification must mandate a CSPRNG (e.g., `RAND_bytes` from OpenSSL, or `getrandom()` syscall). The Python reference (`refs/rms24-plinko-spec/`) correctly uses `secrets` module for all randomness.

**Secret key material stored in raw pointers without zeroization:**
- Risk: Secret keys (`secretKey_LWE1`, `secretKey1`, `secretKey2`, etc.) are allocated via `aligned_alloc` and freed via `std::free()` without explicit zeroization. Key material persists in freed memory.
- Files: `refs/VIA/src/FHE_LWE.cpp` (constructor/destructor), `refs/VIA/src/FHE_LWE.hpp` (member declarations)
- Current mitigation: None.
- Recommendations: Use `explicit_bzero()` or `SecureZeroMemory()` before freeing key material. Specify this requirement in the specification.

**Fixed discrete Gaussian implementation may leak timing information:**
- Risk: `DiscreteGuassian()` uses `std::round(normal_dist(gen) * stddev + mean)` which involves floating-point operations with data-dependent timing.
- Files: `refs/VIA/src/functions.cpp` lines 5-13
- Current mitigation: None.
- Recommendations: Consider constant-time discrete Gaussian sampling (e.g., CDT-based or rejection sampling with constant-time comparisons).

**No input validation on any public API:**
- Risk: No bounds checking on array indices, no parameter validation, no null pointer checks. Buffer overflows are possible with invalid inputs.
- Files: All source files in `refs/VIA/src/`
- Current mitigation: None.
- Recommendations: The specification should define valid parameter ranges and mandate input validation at API boundaries.

---

## Performance Bottlenecks

**Database First Dimension computation is O(ROW * COL * DEGREE1):**
- Problem: The server's first-dimension computation iterates over all rows for each column, performing element-wise multiply-add of degree-2048 polynomials. For a 4GB database, this dominates server computation time.
- Files: `refs/VIA/src/VIAServer.hpp` lines 142-156
- Cause: Full linear scan of database rows per column, inherent to the PIR protocol.
- Improvement path: Multi-threading (the README notes a 16-core CPU), SIMD optimization (already using AVX512), or batching multiple columns. The reference already simulates large databases rather than processing full data.

**VIA-C query decompression runs 10 key-switching operations per LWE ciphertext:**
- Problem: The `Answer()` method in `VIA_CServer.hpp` runs 10 iterations of key-switching (halfExternalProd) per query element, processing `LOG_ROW*GADGET1_LC + GADGET2_LC*(LOG_COL + 2)` elements total.
- Files: `refs/VIA/src/VIA_CServer.hpp` lines 100-200
- Cause: Conversion from LWE to RLWE ciphertexts requires iterative key switching.
- Improvement path: This is inherent to the VIA-C compressed query approach. The tradeoff (smaller upload, more server computation) is by design.

**Python reference (rms24-plinko-spec) has O(n * H) hint generation:**
- Problem: `generate_hints()` in `refs/rms24-plinko-spec/pir/rms24/client.py` iterates over all blocks for all hints, resulting in O(num_blocks * num_total_hints) work.
- Files: `refs/rms24-plinko-spec/pir/rms24/client.py` lines 114-179
- Cause: Each hint independently processes the database stream.
- Improvement path: Marked with `OPT` comment at line 151 suggesting concurrent processing. The specification should note this as an optimization opportunity.

---

## Fragile Areas

**core.hpp compile-time constant web:**
- Files: `refs/VIA/src/core.hpp`
- Why fragile: Changing any modulus requires updating multiple derived constants (CRT coefficients, half-modulus values, delta values, size calculations). No automated validation exists.
- Safe modification: Change one constant at a time, recompute all derived values, verify with a separate script/tool.
- Test coverage: Zero automated tests for parameter relationships.

**CRT and modulus switching operations:**
- Files: `refs/VIA/src/functions.cpp` (CRT, CRT_C, modSwitch), `refs/VIA/src/FHE_LWE.cpp` (all encryption functions)
- Why fragile: These functions mix moduli, degrees, and CRT representations with no type safety. Passing the wrong modulus or array length produces silently wrong results (as seen in the known bugs above).
- Safe modification: Wrap polynomial types in structs that carry their modulus and degree (the specification should define typed polynomial containers).
- Test coverage: No unit tests for any function in the VIA reference.

**VIA-C server Answer() method (500+ lines):**
- Files: `refs/VIA/src/VIA_CServer.hpp` lines 100-400+
- Why fragile: A single monolithic method handles query decompression, DMux, modulus switching, first dimension, ring switching, CMux, and final extraction. Deep nesting of loops with manual index calculations.
- Safe modification: Decompose into named sub-steps (each is already separated by timing blocks).
- Test coverage: Only end-to-end test via `test.cpp` which is interactive and produces no pass/fail result.

---

## Scaling Limits

**VIA database memory: 4GB limit per README:**
- Current capacity: 4GB for VIA, 2GB for VIA-C.
- Limit: Limited by available RAM for storing NTT-transformed database.
- Scaling path: The reference already simulates larger databases. A production implementation would need streaming or memory-mapped access.

**RMS24 hint storage grows linearly with security_param * block_size:**
- Current capacity: `num_reg_hints = security_param * block_size` (e.g., 128 * 32 = 4096 hints).
- Limit: Each hint stores a parity the size of one database entry. For large entries and high security, hint storage dominates client memory.
- Scaling path: The Plinko reference provides O-tilde(1) hint operations as an improvement.

---

## Dependencies at Risk

**Intel HEXL (VIA reference):**
- Risk: The VIA reference depends on a pre-built `libhexl.a` static library with AVX-512 support. The library must be manually built and placed in `refs/VIA/lib/`. The CMakeLists.txt directly links to this local file.
- Impact: Cannot build the VIA reference without this specific library and compatible hardware (AVX-512DQ, AVX-512IFMA52).
- Migration plan: If the specification targets a different platform, a pure-software NTT implementation is needed or a different library (e.g., SEAL, lattigo).

**Hardcoded AVX-512 intrinsics (VIA reference):**
- Risk: All polynomial arithmetic uses `_mm512_*` intrinsics directly, with no fallback. The code will not compile on ARM or non-AVX-512 x86 CPUs.
- Impact: The specification cannot directly reuse these implementations on most consumer hardware.
- Migration plan: Abstract polynomial operations behind a platform-independent interface; provide AVX-512 as an optional optimization backend.

---

## Missing Critical Features

**No test suite in the VIA reference:**
- Problem: `refs/VIA/src/test.cpp` is an interactive benchmark, not an automated test. It asks the user for input and prints timing results. There are no assertions, no correctness checks, and no pass/fail output.
- Blocks: Cannot verify that the reference implementation produces correct PIR results.

**No serialization/deserialization for network communication:**
- Problem: Neither VIA reference has any serialization code. Ciphertexts are raw pointers passed between client and server objects in-process.
- Blocks: Cannot deploy as a real client-server PIR system. The specification must define wire formats.

**No parameter selection guidance:**
- Problem: The VIA reference uses one fixed parameter set in `core.hpp`. There is no tool or documentation for selecting parameters for different database sizes or security levels.
- Blocks: Users cannot adapt the scheme to their needs without deep FHE expertise.

**Primary project has no code at all:**
- Problem: `pir/via-c/` and `tests/` are empty. No implementation work has begun.
- Blocks: Everything. The specification needs to be written before implementation can start.

---

## Test Coverage Gaps

**VIA reference: zero automated tests:**
- What's not tested: All cryptographic operations (encryption, external products, CMux, DMux, key generation, modulus switching, CRT, gadget decomposition, ring embedding/projection).
- Files: All files under `refs/VIA/src/`
- Risk: The known bugs listed above demonstrate that the code has silent correctness issues. Without tests, there is no way to catch regressions.
- Priority: High. Building a specification from untested reference code is risky. Cross-reference with the paper's expected outputs.

**Python reference: well-tested but only for rms24/plinko (not VIA):**
- What's not tested: The Python reference tests (`refs/rms24-plinko-spec/tests/`) cover the RMS24 and Plinko PIR schemes, which are different protocols from VIA. There are no tests for VIA-specific operations (FHE, NTT, ring operations).
- Files: `refs/rms24-plinko-spec/tests/test_correctness.py`, `refs/rms24-plinko-spec/tests/test_keyword_pir.py`, etc.
- Risk: Low for the rms24/plinko spec (well-tested). High for VIA specification (no test oracle).
- Priority: Medium. The RMS24/Plinko tests provide a model for how to test the VIA specification.

**No integration or end-to-end tests for the primary project:**
- What's not tested: There is no test infrastructure at all in the primary project's `tests/` directory.
- Files: `tests/` (empty)
- Risk: When implementation begins, there will be no regression safety net.
- Priority: High. Set up test infrastructure (test framework, fixtures, helpers) before writing any implementation code.

---

*Concerns audit: 2026-03-08*
