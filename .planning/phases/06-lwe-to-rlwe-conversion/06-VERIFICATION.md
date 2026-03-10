---
phase: 06-lwe-to-rlwe-conversion
verified: 2026-03-10T12:00:00Z
status: passed
score: 10/10 must-haves verified
---

# Phase 6: LWE-to-RLWE Conversion Verification Report

**Phase Goal:** LWE ciphertexts can be converted to RLWE ciphertexts through an iterative MLWE-to-MLWE cascade, enabling query decompression on the server
**Verified:** 2026-03-10
**Status:** passed
**Re-verification:** No -- initial verification

## Goal Achievement

### Observable Truths

Truths are drawn from the must_haves in both Plan 01 and Plan 02 frontmatter, plus the Success Criteria from ROADMAP.md.

#### Plan 01 Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | MLWECiphertext can be constructed with any rank m and degree n, with validated mask/body consistency | VERIFIED | `MLWECiphertext` frozen dataclass at ciphertext.py:184-238 with `__post_init__` validating non-empty masks, degree equality, modulus equality. 8 tests in `TestMLWECiphertextType` cover construction, rank/degree/modulus properties, empty masks error, degree mismatch, modulus mismatch, inter-mask mismatch, frozen immutability. All pass. |
| 2 | LWEToRLWEKey validates step_keys length matches expected count | VERIFIED | `LWEToRLWEKey` at ciphertext.py:241-271 validates `len(step_keys) == 2*(target_degree-1)`. Note: original Plan 01 truth said `2*log2(target_degree)` but Plan 02 documented a deviation to `2*(target_degree-1)` for the per-component key-switching approach. Implementation is self-consistent: `gen_lwe_to_rlwe_key` produces exactly `2*(n-1)` keys and `LWEToRLWEKey` validates this. 4 tests in `TestLWEToRLWEKeyType` including wrong-count error and frozen immutability. All pass. |
| 3 | embed_mlwe embeds (m,n)-MLWE into (m,nd)-MLWE preserving the encrypted message under the embedded key | VERIFIED | `embed_mlwe` at mlwe.py:41-62 applies `embed_at(slot=0, d, nd)` to each mask and body. `TestEmbedMLWE` has 3 tests including `test_embed_correctness_decrypt` which encrypts RLWE, converts to MLWE, embeds with d=2, converts back, and decrypts under embedded key recovering `iota_0(message)`. All pass. |
| 4 | rlwe_to_mlwe and mlwe_to_rlwe convert between RLWE and rank-1 MLWE correctly | VERIFIED | `rlwe_to_mlwe` (mlwe.py:65-77) and `mlwe_to_rlwe` (mlwe.py:80-99) with rank-1 assertion. `TestTypeConversions` has 4 tests covering rank-1 production, original recovery, rank>1 error, full roundtrip. All pass. |
| 5 | encrypt_lwe produces an (n,1)-MLWE that decrypt_lwe recovers the original scalar from | VERIFIED | `encrypt_lwe` (mlwe.py:102-147) and `decrypt_lwe` (mlwe.py:150-183). `TestLWEEncryptDecrypt` has 5 tests including `test_decrypt_lwe_roundtrip` testing all 16 plaintext values in [0, p). All pass. |

#### Plan 02 Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 6 | conv_d converts (2m,n)-MLWE to (m,2n)-MLWE and the result decrypts correctly under the target key | VERIFIED | `conv_d` at mlwe.py:186-259 implements per-component key-switching. `TestConvD` has 2 tests: `test_conv_d_halves_rank_doubles_degree` (verifies (8,1)->(4,2) shape) and `test_conv_d_decryption_correctness` (manual decrypt of result under derived target key recovers message). All pass. |
| 7 | lwe_to_rlwe converts an (n,1)-MLWE (LWE) to a (1,n)-MLWE (RLWE) that decrypts to the original message | VERIFIED | `lwe_to_rlwe` at mlwe.py:332-368 iterates log2(n) Conv_2 steps. `TestLWEToRLWE` has 4 tests including `test_full_roundtrip` (messages 0,1,7,15) and `test_all_plaintext_values` (all 16 values in [0,p)). All pass. |
| 8 | gen_lwe_to_rlwe_key produces exactly 2*(n-1) RLev step keys | VERIFIED | `gen_lwe_to_rlwe_key` at mlwe.py:262-329 generates keys via per-component approach. `TestGenLWEToRLWEKey` has 4 tests: key count for n=8 (14 keys), key count for n=4 (6 keys), determinism, and RLev type verification. All pass. |
| 9 | Full roundtrip: encrypt_lwe(m) -> lwe_to_rlwe -> mlwe_to_rlwe -> decrypt recovers the original message | VERIFIED | `TestLWEToRLWE.test_full_roundtrip` and `test_all_plaintext_values` both verify the complete pipeline for all p=16 plaintext values. Coefficient 0 of decrypted polynomial equals original scalar. All pass. |
| 10 | All Phase 6 public names are re-exported from pir.primitives | VERIFIED | `pir/primitives/__init__.py` imports all 10 Phase 6 names (MLWECiphertext, LWEToRLWEKey, embed_mlwe, conv_d, lwe_to_rlwe, gen_lwe_to_rlwe_key, encrypt_lwe, decrypt_lwe, rlwe_to_mlwe, mlwe_to_rlwe) and includes all in `__all__`. Import verification confirmed all 10 importable. |

**Score:** 10/10 truths verified

### Required Artifacts

| Artifact | Expected | Status | Details |
|----------|----------|--------|---------|
| `pir/primitives/ciphertext.py` | MLWECiphertext and LWEToRLWEKey frozen dataclasses | VERIFIED | MLWECiphertext at line 184, LWEToRLWEKey at line 241. Both frozen with full `__post_init__` validation. 272 lines total. |
| `pir/primitives/mlwe.py` | embed_mlwe, rlwe_to_mlwe, mlwe_to_rlwe, encrypt_lwe, decrypt_lwe, conv_d, lwe_to_rlwe, gen_lwe_to_rlwe_key | VERIFIED | All 8 public functions implemented. 369 lines. No stubs, no TODOs, no empty returns. |
| `tests/primitives/test_mlwe.py` | Tests for CONV-01 through CONV-04 and TEST-04 | VERIFIED | 35 tests across 7 test classes. All pass. 657 lines. |
| `pir/primitives/__init__.py` | Re-exports for all Phase 6 public names | VERIFIED | 10 names imported from mlwe.py and ciphertext.py, all in `__all__`. |
| `pir/primitives/README.md` | mlwe.py module documentation | VERIFIED | mlwe.py section at line 391 with purpose, 8-function public API, and usage example showing full roundtrip. |

### Key Link Verification

| From | To | Via | Status | Details |
|------|----|-----|--------|---------|
| `pir/primitives/mlwe.py` | `pir/primitives/ring_ops.py` | `embed_at` import for MLWE embedding | WIRED | `embed_at` imported and used at 5 call sites (embed_mlwe, conv_d, gen_lwe_to_rlwe_key). `project_at` imported and used in gen_lwe_to_rlwe_key at 2 call sites. |
| `pir/primitives/mlwe.py` | `pir/primitives/ciphertext.py` | MLWECiphertext and RLWECiphertext imports | WIRED | Both types imported and used throughout (MLWECiphertext constructed in embed_mlwe, rlwe_to_mlwe, encrypt_lwe, conv_d; RLWECiphertext in mlwe_to_rlwe, conv_d). |
| `pir/primitives/mlwe.py` | `pir/primitives/rlwe.py` | key_switch and encrypt_rlev imports | WIRED | `key_switch` called in conv_d (line 252); `encrypt_rlev` called in gen_lwe_to_rlwe_key (line 323). |
| `pir/primitives/__init__.py` | `pir/primitives/mlwe.py` | Re-export of all Phase 6 public functions | WIRED | 8 functions imported (line 31-40), all present in `__all__`. |

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
|-------------|-----------|-------------|--------|----------|
| CONV-01 | 06-01 | MLWE ciphertext type ((m,n)-MLWE) | SATISFIED | `MLWECiphertext` frozen dataclass with rank/degree/modulus properties and full validation. `TestMLWECiphertextType` (8 tests) and `TestLWEToRLWEKeyType` (4 tests). |
| CONV-02 | 06-01 | MLWE embedding (embed (m,n)-MLWE into (m,nd)-MLWE) | SATISFIED | `embed_mlwe` function with `TestEmbedMLWE` (3 tests) including encrypt-embed-decrypt correctness. |
| CONV-03 | 06-02 | MLWE-to-MLWE conversion (Conv_d) | SATISFIED | `conv_d` function with `TestConvD` (2 tests) verifying shape transformation and decryption correctness. |
| CONV-04 | 06-02 | LWE-to-RLWE conversion (iterative cascade) | SATISFIED | `lwe_to_rlwe` function with `TestLWEToRLWE` (4 tests) verifying full cascade shape, roundtrip for all plaintext values. |
| TEST-04 | 06-02 | Unit tests for LWE-to-RLWE conversion | SATISFIED | 35 tests total across 7 test classes covering types, embedding, conversions, conv_d, key generation, full cascade. All pass. |

No orphaned requirements found. All 5 requirement IDs from PLAN frontmatter (CONV-01, CONV-02, CONV-03, CONV-04, TEST-04) are accounted for. REQUIREMENTS.md maps these same 5 IDs to Phase 6, all marked as Complete.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
|------|------|---------|----------|--------|
| (none) | - | - | - | No anti-patterns detected |

No TODOs, FIXMEs, placeholders, empty returns, or debug prints found in any Phase 6 file.

### Human Verification Required

None required. All phase 6 artifacts are pure computation functions with deterministic behavior verifiable through tests. There are no UI components, external services, or visual elements requiring human inspection.

### Documented Deviation

The implementation adopted a per-component key-switching approach instead of the Insert+KeySwitch+Extract approach described in the VIA paper. This changed the key count from `2*log2(n)` to `2*(n-1)`. The deviation is:

- Documented in 06-02-SUMMARY.md as a Rule 3 blocking auto-fix
- Mathematically equivalent (same correctness, different performance tradeoff)
- Self-consistent: `LWEToRLWEKey.__post_init__` validates `2*(n-1)`, and `gen_lwe_to_rlwe_key` produces exactly that many keys
- Acceptable for a reference specification prioritizing correctness over efficiency

### Test Results

- `python3 -m pytest tests/primitives/test_mlwe.py -x -q`: **35 passed in 0.04s**
- `python3 -m pytest tests/ -x -q`: **300 passed in 0.33s** (no regressions)
- Re-export verification: All 10 Phase 6 names importable from `pir.primitives`
- All 5 git commits verified: da43c89, e29edd8, b5cd7c4, fd05610, a6849af

### Gaps Summary

No gaps found. All 10 observable truths verified. All 5 artifacts substantive and wired. All 4 key links connected. All 5 requirements satisfied. No anti-patterns detected. Full test suite green with 300 tests.

---

_Verified: 2026-03-10_
_Verifier: Claude (gsd-verifier)_
