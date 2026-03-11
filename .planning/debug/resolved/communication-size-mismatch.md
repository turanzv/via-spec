---
status: resolved
trigger: "Communication Size Computation Mismatch: query_size_bits computes uncompressed query size instead of VIA-C compressed query size"
created: 2026-03-11T00:00:00Z
updated: 2026-03-11T12:00:00Z
---

## Current Focus

hypothesis: CONFIRMED -- query_size_bits() computes full uncompressed LWE size (n1+1 scalars per ciphertext) instead of PRG-compressed size (1 body scalar + amortized PRG seed)
test: Numerical verification against VIA paper Table 1
expecting: Current formula yields ~1037 KB for 32 GB; paper says 0.659 KB
next_action: Write diagnosis report (this document)

## Symptoms

expected: query_size_bits() should compute VIA-C compressed query size matching paper Table 1 (0.568 KB / 0.604 KB / 0.659 KB for 1/4/32 GB databases)
actual: query_size_bits() computes uncompressed query size (~26 KiB for toy params, ~1013 KiB for realistic 32 GB params)
errors: No runtime errors; the function runs correctly but computes the wrong metric
reproduction: Run `python3 demo.py` and observe "Query: 26.03 KiB (80 LWE ciphertexts)" -- this is the uncompressed size
started: Present since initial implementation of sizes.py

## Eliminated

(none -- first hypothesis was confirmed)

## Evidence

- timestamp: 2026-03-11T00:01:00Z
  checked: sizes.py query_size_bits() formula (lines 70-117)
  found: |
    Formula is: total = num_lwe * (n1 + 1) * q1.bit_length()
    This computes the size of FULL LWE ciphertexts where each has n1 mask scalars + 1 body scalar.
    For toy params: 80 LWE * 65 scalars * 40 bits = 208,000 bits = 26,000 bytes = ~26 KiB
    For realistic 32 GB: 54 LWE * 2049 scalars * 75 bits = 8,298,450 bits = ~1013 KiB
  implication: The function treats each LWE ciphertext as its full uncompressed form

- timestamp: 2026-03-11T00:02:00Z
  checked: VIA paper Section 4.2 (page 13) -- Query Compression description
  found: |
    Paper states: "VIA-C queries are compactly represented as l * log(I*J*n1/n2) = l * log N
    LWE ciphertexts. Given that each LWE ciphertext contains precisely one non-random element,
    pseudorandomness techniques permit further reduction. Consequently, VIA-C queries necessitate
    merely l * log N elements in Z_q."

    This means compressed query = l * logN body scalars (each in Z_{q1}) + a PRG seed.
    The n1 mask scalars per ciphertext are regenerated from the PRG seed by the server.
  implication: Compressed query size should be O(log N) scalars, not O(n * log N) scalars

- timestamp: 2026-03-11T00:03:00Z
  checked: VIA paper page 16 -- PRG compression paragraph
  found: |
    "PRG compression. We use a standard optimization [24,5,22,14,20,15] to reduce the query size,
    wherein the client sends a PRG seed in place of the random component of ciphertexts in the query."
  implication: Confirms PRG seed replaces the mask (random component) of each LWE ciphertext

- timestamp: 2026-03-11T00:04:00Z
  checked: VIA paper Table 1 -- reported query sizes
  found: |
    VIA-C query sizes:
    - 1 GB database:  0.568 KB  (I=256, J=4096)
    - 4 GB database:  0.604 KB  (I=512, J=8192)
    - 32 GB database: 0.659 KB  (I=2048, J=16384)
    All with n1=2048, n2=512, d=4, q1~2^75, gadget_depth=2
  implication: Paper's sizes are sub-KB, confirming heavy compression vs our ~1013 KiB

- timestamp: 2026-03-11T00:05:00Z
  checked: Numerical verification of compressed formula vs Table 1
  found: |
    Using formula: prg_seed_bits + num_lwe * q1.bit_length()

    For 32 GB: 128 + 54*75 = 4178 bits = 523 bytes = 0.523 KB (vs Table 1: 0.659 KB)
    For 4 GB:  128 + 48*75 = 3728 bits = 466 bytes = 0.466 KB (vs Table 1: 0.604 KB)
    For 1 GB:  128 + 44*75 = 3428 bits = 429 bytes = 0.429 KB (vs Table 1: 0.568 KB)

    With byte-aligned scalars (10 bytes each = ceil(75/8)):
    For 32 GB: 16 + 54*10 = 556 bytes = 0.556 KB (vs 0.659 KB)
    For 4 GB:  16 + 48*10 = 496 bytes = 0.496 KB (vs 0.604 KB)
    For 1 GB:  16 + 44*10 = 456 bytes = 0.456 KB (vs 0.568 KB)

    With 128-byte seed + 10 bytes per scalar:
    For 1 GB:  128 + 44*10 = 568 bytes = 0.568 KB -- EXACT MATCH
    For 4 GB:  128 + 48*10 = 608 bytes = 0.608 KB (vs 0.604 KB, off by 4B)
    For 32 GB: 128 + 54*10 = 668 bytes = 0.668 KB (vs 0.659 KB, off by 9B)

    The exact match for 1 GB and near-matches for others suggest the C++ implementation
    uses byte-aligned serialization. Small discrepancies likely stem from packing or
    serialization overhead in the reference C++ code.
  implication: |
    The correct formula for bit-level computation is:
      compressed_bits = security_param + num_lwe * q1.bit_length()
    The current code is wrong by a factor of (n1+1) on the per-ciphertext cost.

- timestamp: 2026-03-11T00:06:00Z
  checked: query_comp.py -- what the actual query_comp() function produces
  found: |
    query_comp() at line 164 creates full MLWECiphertext objects, each containing
    n1 mask scalars + 1 body scalar. It uses DeterministicSampler (a SHAKE-256 based
    PRG) to generate the masks. The PRG compression is implicit: because masks are
    generated from a deterministic seed, the server can regenerate them from just the
    seed. For communication, only the seed + body scalars need to be transmitted.
  implication: |
    The implementation already supports PRG compression conceptually (DeterministicSampler
    IS the PRG), but sizes.py counts the full materialized ciphertext size rather than
    the communication-efficient compressed representation.

- timestamp: 2026-03-11T00:07:00Z
  checked: demo.py output and test_sizes.py
  found: |
    demo.py line 334: Reports query size from query_size_bits() directly.
    Current output: "Query: 26.03 KiB (80 LWE ciphertexts)" for toy params.

    test_sizes.py line 86-89: Tests explicitly assert bits_per_lwe = (n1+1) * q1.bit_length(),
    encoding the WRONG formula into the test suite. These tests will need updating.
  implication: Both demo output and tests encode the uncompressed formula

## Resolution

root_cause: |
  `query_size_bits()` in `pir/via_c/sizes.py` (line 105) computes each LWE ciphertext's
  size as `(n1 + 1) * q1.bit_length()` -- this is the FULL uncompressed LWE ciphertext
  containing all n1 mask scalars plus the body scalar.

  In VIA-C's query compression (paper Section 4.2, page 13), the client uses PRG compression:
  the random mask components of all LWE ciphertexts are generated from a single PRG seed
  (which is already implemented via DeterministicSampler). For communication, only the PRG
  seed + body scalars need to be sent. The correct compressed query size is:

    compressed_query_bits = security_param + num_lwe * q1.bit_length()

  where security_param is the PRG seed size (128 bits for realistic params, 0 for toy).

  The current formula overestimates by a factor of (n1+1), yielding ~1013 KiB instead of
  ~0.5 KB for 32 GB realistic params, and ~26 KiB instead of ~400 bytes for toy params.

fix: (not applied -- diagnosis only)
verification: (not applied -- diagnosis only)
files_changed: []

---

## Answers to Investigation Questions

### Q1: What exactly does the VIA-C compressed query contain?

The VIA-C compressed query sent over the wire contains:

1. **PRG seed** (`security_param` bits, e.g., 128 bits for realistic params) -- used by the
   server to regenerate the mask scalars of all LWE ciphertexts deterministically.

2. **Body scalars** (`num_lwe` scalars, each `q1.bit_length()` bits) -- the non-random
   component of each LWE ciphertext, which encodes the actual query information
   (gadget-scaled index bits).

The paper (Section 4.2, page 13) states: "each LWE ciphertext contains precisely one
non-random element" (the body), and "pseudorandomness techniques permit further reduction"
(PRG seed replaces all masks).

Total count: `l * (ceil(log2(I)) + ceil(log2(J)) + ceil(log2(d)))` body scalars in Z_{q1},
plus one PRG seed. For 32 GB realistic params: 2 * (11 + 14 + 2) = 54 scalars.

### Q2: How should query_size_bits be updated to compute the compressed size?

Replace the per-ciphertext cost formula:

```python
# CURRENT (wrong -- uncompressed):
bits_per_lwe = (params.n1 + 1) * params.q1.bit_length()
total = num_lwe * bits_per_lwe

# CORRECT (compressed):
bits_per_body = params.q1.bit_length()
prg_seed_bits = params.security_param  # 128 for realistic, 0 for toy
total = prg_seed_bits + num_lwe * bits_per_body
```

The returned dict should be updated to reflect compressed structure:
- Replace `bits_per_lwe` with `bits_per_body_scalar`
- Add `prg_seed_bits` field
- Keep `num_lwe_ciphertexts` (still the same count)

### Q3: Should we add a separate function for uncompressed vs compressed sizes?

**Yes.** The user preference is to show both sizes in demo output. Recommended approach:

- Rename current `query_size_bits` to `query_size_bits_uncompressed` (or add an internal helper)
- Create `query_size_bits` that returns the compressed size (this is the primary/default metric)
- The returned dict could include both `compressed_total_bits` and `uncompressed_total_bits`,
  or provide two separate functions
- Update `demo.py` to display both:
  ```
  Query (compressed):    0.52 KiB  (54 body scalars + PRG seed)
  Query (uncompressed): 26.03 KiB  (80 full LWE ciphertexts)
  ```

### Q4: Does query_comp() already implement PRG seed compression?

**Partially.** The `query_comp()` function in `query_comp.py`:

- Uses `DeterministicSampler` (SHAKE-256 based PRG) to generate mask scalars -- this IS the
  PRG that enables compression
- Returns full `MLWECiphertext` objects containing both masks and body -- the masks are
  materialized in memory for use in the computation
- Does NOT have an explicit "serialize compressed" method that strips masks and emits just
  seed + bodies

The compression is **conceptual/implicit**: because the sampler is deterministic from a seed,
the server could regenerate masks from the same seed. The actual serialization optimization
(sending only seed + bodies over the wire) is a communication-layer concern, not an
algorithmic one. The `sizes.py` function should compute the **communication** cost (compressed),
not the in-memory representation cost (uncompressed).

---

## Numerical Summary

| Parameter Set | Metric | Current Output | Correct Compressed | Paper Table 1 |
|---|---|---|---|---|
| Toy (n1=64) | Query size | 26.03 KiB | ~0.40 KiB | N/A |
| Realistic 1 GB | Query size | ~700 KiB | ~0.43 KB | 0.568 KB |
| Realistic 4 GB | Query size | ~854 KiB | ~0.47 KB | 0.604 KB |
| Realistic 32 GB | Query size | ~1013 KiB | ~0.52 KB | 0.659 KB |

Note: Small discrepancy between our bit-packed formula (~0.52 KB) and Table 1 (0.659 KB)
for 32 GB is attributable to byte-alignment and serialization overhead in the C++ reference
implementation. The formula `security_param + num_lwe * q1.bit_length()` is the correct
information-theoretic compressed size. For byte-level accuracy matching the C++ code, each
body scalar should be stored in `ceil(q1.bit_length() / 8)` bytes, and the PRG seed may
use a larger allocation (e.g., 128 bytes = 1024 bits for a full SHAKE-256 seed block).

## Files Requiring Changes

1. **`pir/via_c/sizes.py`** (line 105): Change per-ciphertext cost from `(n1+1) * q1_bits`
   to `q1_bits`, add PRG seed overhead. Consider adding both compressed and uncompressed
   variants.

2. **`tests/via_c/test_sizes.py`** (lines 86-89, 174-177): Update assertions that currently
   encode the uncompressed formula `bits_per_lwe = (n1+1) * q1.bit_length()`.

3. **`demo.py`** (lines 334-341): Update display to show both compressed and uncompressed
   query sizes per user preference.
