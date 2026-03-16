---
phase: 05-homomorphic-gates
verified: 2026-03-09T23:45:00Z
status: passed
score: 5/5 must-haves verified
---

# Phase 5: Homomorphic Gates Verification Report

**Phase Goal:** Homomorphic multiplexer and demultiplexer gates work correctly, enabling encrypted selection and distribution over binary trees of encrypted control bits
**Verified:** 2026-03-09T23:45:00Z
**Status:** passed
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | CMux gate selects the correct branch: given RGSW-encrypted bit b and two RLWE ciphertexts (c0, c1), output decrypts to c_b | VERIFIED | TestCMux: `test_cmux_selects_ct0_when_bit_zero` and `test_cmux_selects_ct1_when_bit_one` both pass. cmux() computes c0 + external_product(b, c1-c0) which is the correct formula per VIA Section 3. |
| 2 | 1-out-of-2^m CMux (Algorithm 1) selects the correct element from a vector of 2^m encrypted inputs using m encrypted select bits | VERIFIED | TestCMuxTree: `test_cmux_tree_selects_index_0` (bits [0,0] selects inputs[0]) and `test_cmux_tree_selects_index_3` (bits [1,1] selects inputs[3]) both pass. `test_cmux_tree_validates_input_size` confirms ValueError on mismatched sizes. Implementation is iterative bottom-up with LSB-first bit ordering. |
| 3 | DMux gate routes correctly: given RGSW-encrypted bit b and one RLWE ciphertext c, output is (c*(1-b), c*b) | VERIFIED | TestDMux: `test_dmux_routes_to_position_0_when_bit_zero` (b=0 gives (M, 0)) and `test_dmux_routes_to_position_1_when_bit_one` (b=1 gives (0, M)) both pass. dmux() computes product = external_product(b, ct); returns (ct - product, product). |
| 4 | 1-to-2^m DMux (Algorithm 2) distributes an input across 2^m positions using m encrypted control bits, with the input appearing at the position indexed by the control bits | VERIFIED | TestDMuxTree: `test_dmux_tree_distributes_to_index_0` (bits [0,0] puts message at position 0, zeros elsewhere) and `test_dmux_tree_distributes_to_index_2` (bits [1,0] puts message at position 2, zeros elsewhere) both pass. Implementation is iterative top-down with MSB-first bit ordering. |
| 5 | CRot (Controlled Rotation) homomorphically rotates a ciphertext by a number of positions determined by RGSW-encrypted rotation bits | VERIFIED | TestCRot: `test_crot_rotates_by_1` (bit [1] rotates by 1), `test_crot_rotates_by_2` (bits [0,1] rotates by 2), `test_crot_rotates_by_3` (bits [1,1] rotates by 3) all pass. crot() iterates over bits composing rotate(ct, 2^i) with cmux selection. |

**Score:** 5/5 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pir/primitives/gates.py` | All 7 gate functions: cmux, dmux, cmux_tree, dmux_tree, crot, rotate, rlwe_to_rgsw | VERIFIED | 312 lines. All 7 public functions + _rotate_poly helper present with correct signatures, full docstrings with SEC: annotations, and substantive implementations (not stubs). Functions range from 19-55 lines each. |
| `tests/primitives/test_gates.py` | Complete test coverage for all gates | VERIFIED | 578 lines. 7 test classes: TestRotate (3 tests), TestCMux (2), TestDMux (2), TestRLWEToRGSW (1), TestCMuxTree (3), TestDMuxTree (2), TestCRot (3). All 16 tests pass. |
| `pir/primitives/__init__.py` | Re-exports for all 7 gate functions | VERIFIED | Contains `from pir.primitives.gates import cmux, cmux_tree, crot, dmux, dmux_tree, rlwe_to_rgsw, rotate`. All 7 names in `__all__`. Import from `pir.primitives` confirmed working. |
| `pir/primitives/README.md` | Documentation for gates.py module | VERIFIED | Contains `### gates.py - Homomorphic Gates` section with purpose, all 7 public API entries, and usage example showing cmux selecting between two ciphertexts. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `pir/primitives/gates.py` | `pir/primitives/rlwe.py` | `import external_product, gadget_product` | WIRED | Imported at line 29. external_product called in cmux (line 112), dmux (line 143). gadget_product called in rlwe_to_rgsw (line 304). |
| `pir/primitives/gates.py` | `pir/primitives/ciphertext.py` | `import RGSWCiphertext, RLWECiphertext, RLevCiphertext` | WIRED | Imported at lines 23-27. All three types used extensively in function signatures and return values throughout the module. |
| `pir/primitives/__init__.py` | `pir/primitives/gates.py` | `from pir.primitives.gates import` | WIRED | Import at line 20. All 7 function names re-exported and present in `__all__`. |
| `tests/primitives/test_gates.py` | `pir/primitives/gates.py` | `from pir.primitives.gates import` | WIRED | Import at line 31. All 7 public functions imported and exercised in 16 tests. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|------------|-------------|--------|----------|
| GATE-01 | 05-01 | CMux gate: homomorphic 1-out-of-2 selection via external product | SATISFIED | cmux() implemented per VIA Section 3. TestCMux (2 tests) verifies correct selection for both b=0 and b=1. |
| GATE-02 | 05-02 | 1-out-of-2^m CMux (Algorithm 1): recursive binary tree selection over m encrypted select bits | SATISFIED | cmux_tree() implemented with iterative bottom-up traversal. TestCMuxTree (3 tests) verifies index 0, index 3 selection and input size validation. |
| GATE-03 | 05-01 | DMux gate: homomorphic 1-to-2 demultiplexer via external product | SATISFIED | dmux() implemented per VIA Section 3. TestDMux (2 tests) verifies correct routing for both b=0 and b=1. |
| GATE-04 | 05-02 | 1-to-2^m DMux (Algorithm 2): recursive binary tree distribution over m encrypted control bits | SATISFIED | dmux_tree() implemented with iterative top-down traversal. TestDMuxTree (2 tests) verifies distribution to index 0 and index 2. |
| GATE-05 | 05-01, 05-02 | CRot (Controlled Rotation): homomorphic rotation using RGSW-encrypted rotation bits | SATISFIED | crot() implemented per VIA Section 4.2. TestCRot (3 tests) verifies rotation by 1, 2, and 3 positions via encrypted bit composition. |
| CONV-05 | 05-01 | RLWE-to-RGSW conversion (using gadget product with RLev(S^2)) | SATISFIED | rlwe_to_rgsw() implemented per VIA Section 4.2 with per-level RLWE inputs and separate conversion key decomposition parameters. TestRLWEToRGSW (1 test) verifies converted RGSW works in external_product. |
| TEST-03 | 05-02 | Unit tests for each homomorphic gate (CMux selects correct branch, DMux routes correctly, CRot rotates correctly) | SATISFIED | 16 tests across 7 test classes cover all gates: CMux (2), DMux (2), CMuxTree (3), DMuxTree (2), CRot (3), Rotate (3), RLWEToRGSW (1). All pass. |

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | - | - | No anti-patterns detected. No TODO/FIXME/HACK/placeholder comments. No empty implementations. No console.log-only handlers. |

### Human Verification Required

None. All gate operations are verified programmatically through encrypt-then-decrypt roundtrips. The correctness of the mathematical operations is confirmed by the test suite which checks that:
- CMux with RGSW(0) decrypts to ct0's message and RGSW(1) decrypts to ct1's message
- DMux correctly routes to position 0 or 1 based on control bit
- Tree variants handle multi-level selection/distribution correctly
- CRot composes bit-level rotations into the correct total rotation
- RLWE-to-RGSW conversion produces functional RGSW ciphertexts

### Regression Check

Full test suite: **265 tests pass** (16 gate tests + 249 existing tests from Phases 1-4). No regressions.

### Commit Verification

All 5 commits from summaries verified in git history:
- `a044f05` -- test(05-01): add failing tests for homomorphic gates
- `5bc6f1c` -- feat(05-01): implement homomorphic gates
- `2d6449d` -- chore(05-01): add gate function re-exports
- `7133e09` -- test(05-02): add tree variant and CRot gate tests
- `1dfa6e3` -- docs(05-02): add gates.py documentation to primitives README

### Gaps Summary

No gaps found. All 5 observable truths verified. All 7 required artifacts exist, are substantive, and are properly wired. All 7 requirement IDs are satisfied with test evidence. No anti-patterns detected. Full test suite passes with no regressions.

---

_Verified: 2026-03-09T23:45:00Z_
_Verifier: Claude (gsd-verifier)_
