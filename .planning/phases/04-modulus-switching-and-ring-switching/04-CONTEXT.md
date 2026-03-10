# Phase 4: Modulus Switching and Ring Switching - Context

**Gathered:** 2026-03-09
**Status:** Ready for planning

<domain>
## Phase Boundary

Modulus switching rescales RLWE ciphertexts between moduli (q_src -> q_dst) with correct integer rounding. Ring switching converts RLWE ciphertexts between polynomial rings of different dimensions (R_{n1} -> R_{n2}) using a ring-switching key. Includes asymmetric modulus switching where mask and body scale to different target moduli (required by VIA-C response compression). These are standalone primitives consumed by Phase 7 (response compression) and Phase 8 (full protocol pipeline).

</domain>

<decisions>
## Implementation Decisions

### Module layout
- Two new source files: `pir/primitives/modswitch.py` (mod_switch) and `pir/primitives/ring_switch.py` (gen_rsk, ring_switch)
- Two new test files: `tests/primitives/test_modswitch.py` and `tests/primitives/test_ring_switch.py`
- Matches Phase 2 pattern (gadget.py + ring_ops.py) and Phase 3 pattern (ciphertext.py + rlwe.py)
- Update `pir/primitives/__init__.py` re-exports and `pir/primitives/README.md` at phase end

### Function naming
- `mod_switch` — short, Pythonic, matches existing convention (key_switch, gadget_product)
- `ring_switch` — parallel naming with mod_switch
- `gen_rsk` — follows VIA paper's GenRsk naming

### Asymmetric modswitch API
- Single overloaded function: `mod_switch(ct, q_dst, q_dst_body=None) -> RLWECiphertext | ModSwitchedCiphertext`
- When `q_dst_body` is None: symmetric switch, both components scale to q_dst, returns RLWECiphertext
- When `q_dst_body` is provided: asymmetric switch, mask scales to q_dst, body scales to q_dst_body, returns ModSwitchedCiphertext
- Tests remain clean — each test case calls one path, no ambiguity at test site
- Cross-implementation test vectors specify inputs/outputs, not return types

### New types in ciphertext.py
- `ModSwitchedCiphertext`: frozen dataclass with mask and body (different moduli). Transient intermediate consumed only by ring_switch. Preserves RLWECiphertext's modulus equality validation for all other operations.
- `RingSwitchKey`: frozen dataclass with `samples: tuple[RLevCiphertext, ...]`, `source_degree: int`, `target_degree: int`. Validates `len(samples) == source_degree // target_degree` in `__post_init__`.
- Both live in `pir/primitives/ciphertext.py` alongside existing types (SecretKey, RLWECiphertext, RLevCiphertext, RGSWCiphertext)

### ring_switch input type
- `ring_switch(ct: RLWECiphertext | ModSwitchedCiphertext, rsk: RingSwitchKey, base, depth) -> RLWECiphertext`
- Accepts both types: works standalone (success criterion) and in response compression pipeline (after asymmetric modswitch)
- Internally extracts mask/body from either type (both have the same field names)

### Rounding strategy
- Nearest-integer rounding: `(c * q_dst + q_src // 2) // q_src`
- Integer-only arithmetic — no floating point, leveraging Python's arbitrary-precision ints
- Corrects the VIA C++ reference bug (integer division truncation + float precision loss with 75-bit moduli)
- Private helper `_round_scale(c, q_src, q_dst)` inside modswitch.py — promote to public if needed later
- Output coefficients auto-reduced mod q_dst via `PolynomialRing.from_coefficients` constructor (maintains [0, q) invariant)

### Claude's Discretion
- Ring switching algorithm implementation details (projection + gadget product with key samples)
- gen_rsk internal construction (which RLev encryptions to produce, following VIA Section 3)
- Test parameter selection (small params where modswitch/ringswitch work with enough noise budget)
- Error handling for edge cases (q_dst > q_src, incompatible degrees, etc.)

</decisions>

<specifics>
## Specific Ideas

- Asymmetric modswitch returns a new type (ModSwitchedCiphertext) rather than relaxing RLWECiphertext's modulus equality check — preserves the invariant that protects 95% of ciphertext operations
- RingSwitchKey follows the SecretKey pattern from Phase 3: wrapping for type safety, preventing accidental misuse of raw tuples
- Nearest-integer rounding chosen over floor rounding to minimize noise accumulation — VIA C++ uses floor but with known precision bugs

</specifics>

<code_context>
## Existing Code Insights

### Reusable Assets
- `PolynomialRing` (`pir/primitives/ring.py`): Foundation type, `from_coefficients` factory auto-reduces mod q — used for constructing modulus-switched outputs
- `project`, `project_at` (`pir/primitives/ring_ops.py`): Ring projection pi: R_{n1} -> R_{n2}^d — used by ring_switch to decompose ciphertext into sub-ring components
- `encrypt_rlev` (`pir/primitives/rlwe.py`): Creates RLev ciphertexts — used by gen_rsk to produce ring-switching key samples
- `gadget_product` (`pir/primitives/rlwe.py`): Plaintext x RLev -> RLWE — used internally by ring_switch for key-based conversion
- `key_switch` (`pir/primitives/rlwe.py`): Existing key switching via gadget product — ring switching uses a similar pattern
- `RLWECiphertext`, `RLevCiphertext`, `SecretKey` (`pir/primitives/ciphertext.py`): Frozen dataclass types consumed and produced by Phase 4 operations

### Established Patterns
- [0, q) coefficient invariant — all results auto-reduce via PolynomialRing constructor
- Standalone module-level functions for all operations (not methods on types)
- Integer-only arithmetic throughout (Phase 1: -(-q // p) for ceiling, Phase 2: integer scaling for gadget)
- Raw parameter passing decoupled from PIRParams (Phases 2-3)
- Frozen dataclasses for all types with __post_init__ validation

### Integration Points
- `pir/primitives/ciphertext.py` needs ModSwitchedCiphertext and RingSwitchKey added
- `pir/primitives/__init__.py` needs updated `__all__` with all new public names
- `pir/primitives/README.md` needs new module descriptions
- Phase 7 will import mod_switch and ring_switch for response compression pipeline
- Phase 8 will use mod_switch in the Answer pipeline's ModSwitch step

</code_context>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope

</deferred>

---

*Phase: 04-modulus-switching-and-ring-switching*
*Context gathered: 2026-03-09*
