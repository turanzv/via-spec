# Phase 13: VIA Server and Protocol Tests - Context

**Gathered:** 2026-04-07
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement `pir/via/server.py` — VIA 6-step Answer pipeline using direct RGSW ciphertexts from VIAQuery (no query decompression). Extract each pipeline step as a module-level helper for testability. Add `Server` to `pir/via/__init__.py` exports. Write `tests/via/test_server.py` (step-by-step unit tests on helpers) and `tests/via/test_e2e.py` (end-to-end roundtrip). This completes SRV-01, SRV-02, TST-01, TST-02.

**Not in scope:** Test vectors (Phase 14), documentation (Phase 15), Section 3.2 optimizations (out of scope for reference spec).

</domain>

<decisions>
## Implementation Decisions

### DMux seed
- **D-01:** `c_rot` (from `VIAQuery.c_rot`) is the root value fed into `dmux_tree` — confirmed from Figure 4, Answer step 1: `DMux(C_ctrl, c_rot)`. Algorithm 2 defines the second argument as the root RLWE ciphertext that propagates to the target leaf.
- **D-02:** There is no CRot step in the VIA server. VIA-C needed CRot (step 6) because it used a trivial ciphertext `(0, Δ)` as the DMux seed and applied rotation after CMux. VIA bakes the rotation into `c_rot = RLWE_{S1}(X^{-γ})` upfront, so the rotation is implicit in the DMux output.

### Pipeline structure (6 steps, Figure 4)
- **D-03:** The 6 Answer steps, verbatim from Figure 4:
  1. `DMux(C_ctrl, c_rot)` → I RLWE ciphertexts at q1 (c_i^(0))
  2. `ModSwitch_{q2,q2}` on each → I ciphertexts at q2 (c_i^(1)) — standard symmetric modswitch q1→q2
  3. First dimension: `c_j^(2) = Σ_{i∈[I]} c_i^(1) · db[i,j]` for each j∈J — plaintext-ciphertext multiply
  4. Ring switching: `RingSwitch(rsk, c_j^(2))` for each j∈J → J ciphertexts in R_{n2,q2} (c_j^(3))
  5. CMux column selection: `CMux(C_sel, (c_j^(3))_{j∈J})` → single RLWE in R_{n2,q2}
  6. Final modswitch: `ModSwitch_{q3,q4}(ans')` → asymmetric `ModSwitchedCiphertext` → return as `VIAAnswer`
- **D-04:** `c_sel` is already at q2 (client generates S2 at q2, encrypts C_sel at q2). No mod-switching of C_sel is needed — unlike VIA-C where sel bits were decompressed from LWE at q1 and needed mod-switching to q2.
- **D-05:** RSK is in `VIAQuery.ring_switch_key`. Server calls `ring_switch(rsk, ct)` on each of J columns in step 4.

### Module-level helpers
- **D-06:** Pipeline steps are extracted as module-level helper functions in `server.py` (e.g. `_dmux_step`, `_mod_switch_step`, `_first_dim`, `_ring_switch_cols`, `_cmux_step`, `_final_mod_switch`) so each can be unit-tested independently with synthetic inputs. The `Server.answer()` method composes them.

### Test file structure
- **D-07:** Two test files in `tests/via/`, mirroring the `tests/via_c/` pattern:
  - `test_server.py` — unit tests for server constructor, `PIRServer` protocol conformance, and each pipeline helper in isolation
  - `test_e2e.py` — end-to-end roundtrip: setup → query → answer → recover returns correct record

### Unit test depth
- **D-08:** `test_server.py` tests each pipeline helper with synthetic inputs (known plaintexts, noiseless constructions) to verify: DMux output count (= I), modswitch output modulus (= q2), first-dim output count (= J), ring-switch output ring (n2, q2), CMux output type and modulus, final modswitch output splits (mask at q3, body at q4). `test_e2e.py` validates full correctness.

### Claude's Discretion
- Exact helper function names and signatures — follow `via_c/server.py` naming convention where applicable
- Whether `_first_dim` is a standalone function or an inline loop in `answer()` — prefer extractable if it aids unit testing
- Number of parametrized e2e test cases (indices to test) — follow `via_c/test_e2e.py` pattern

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### VIA protocol — primary
- `refs/2025-2074-3.pdf` §Figure 4 — Authoritative VIA Answer algorithm (6 steps). The exact source for step ordering, modulus subscripts (ModSwitch_{q2,q2} vs ModSwitch_{q3,q4}), and DMux call signature.
- `refs/2025-2074-3.pdf` §Algorithm 2 — 1-to-2^m DMux: defines root value c as the second argument (the DMux seed). Confirms c_rot is the seed.
- `refs/2025-2074-3.pdf` §Algorithm 1 — 1-out-of-2^m CMux: confirms reversed select bits for step 5.

### Existing template
- `pir/via_c/server.py` — 7-step VIA-C server template. VIA drops steps 1 (QueryDecomp) and 6 (CRot), replaces trivial_ct seed with c_rot, adds J ring-switch calls before CMux (step 4). Key differences documented in D-02 and D-04.
- `pir/via/client.py` — Shows VIAQuery field types (c_rot: RLWECiphertext, c_ctrl: list[RGSWCiphertext], c_sel: list[RGSWCiphertext], ring_switch_key: RingSwitchKey). Server receives these.

### Shared primitives
- `pir/primitives/gates.py` — `dmux_tree(ctrl_bits, root_ct, base, depth)`, `cmux_tree(sel_bits, candidates, base, depth)`. Verify exact signatures before calling.
- `pir/primitives/ring_switch.py` — `ring_switch(ct, rsk)` or equivalent. Researcher must confirm exact function name and signature for step 4.
- `pir/primitives/modswitch.py` — `mod_switch(ct, q_new)` for symmetric (step 2), `mod_switch(ct, q3, q4)` for asymmetric (step 6). Both forms confirmed used in test_client.py.
- `pir/via/params.py` — `VIAAnswer`, `VIAQuery`, `VIAPublicParams`, `setup_db` — server constructor uses setup_db to encode DB, answer() returns VIAAnswer.
- `pir/protocols.py` — `PIRServer` protocol: `answer(query) -> PIRAnswer`. Server must satisfy structurally.

### Test precedents
- `tests/via_c/test_e2e.py` — E2e test structure to mirror for `tests/via/test_e2e.py`
- `tests/via/test_client.py` — Existing VIA test patterns (DeterministicSampler usage, TOY_PARAMS, TOY_I/J)

### Prior phases
- `.planning/phases/12-via-client/12-CONTEXT.md` — VIAQuery/VIAAnswer field decisions (D-01 through D-08), RSK at q2, S2 at q2, c_sel reversed bits.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `pir/primitives/gates.py::dmux_tree()`: VIA step 1 — pass `c_rot` as root value, `c_ctrl` as control bits
- `pir/primitives/gates.py::cmux_tree()`: VIA step 5 — pass `c_sel` (already at q2) and J ring-switched candidates
- `pir/primitives/modswitch.py::mod_switch()`: step 2 (symmetric q1→q2) and step 6 (asymmetric q3,q4)
- `pir/via/params.py::setup_db()`: DB encoding for Server constructor — same function used in VIA-C
- `pir/via_c/server.py::_mod_switch_rgsw()`: Not needed for VIA (c_sel already at q2), but the helper pattern is useful reference

### Established Patterns
- `Server.__init__(database, public_params)` — encodes DB in constructor, stores `_encoded_db` and `_public_params`
- `SEC:` comments citing paper figure/step number for each operation
- `DEV:` comments for deviations from VIA-C pattern
- Module-level helper functions prefixed with `_` for pipeline steps
- `PIRServer` protocol conformance via structural typing (no explicit annotation)

### Integration Points
- `pir/via/__init__.py`: Add `Server` to re-exports alongside existing `Client`, `TOY_PARAMS`, etc.
- `tests/via/`: Add `test_server.py` and `test_e2e.py` alongside existing `test_params.py` and `test_client.py`

</code_context>

<specifics>
## Specific Ideas

- Figure 4 step 2 notation `ModSwitch_{q2,q2}` means both mask and body are scaled to q2 — standard symmetric modswitch from q1 to q2. The subscript pair (q_mask, q_body) is the paper's notation for ModSwitch.
- The ring-switch in step 4 happens on each of J columns individually (J calls to `ring_switch`), not once after CMux as in VIA-C's `resp_comp`. This is the key structural difference between VIA (ring-switch before CMux) and VIA-C (ring-switch inside RespComp after CRot).
- `c_sel` arrives already at q2 (S2 generated at q2 in client.py) — no `_mod_switch_rgsw` needed for select bits (contrast with VIA-C server step 5 which had to mod-switch sel bits from q1 to q2).

</specifics>

<deferred>
## Deferred Ideas

- Section 3.2 optimizations: pre-expanded c_rot, reduced control/select bit counts — explicitly out of scope for reference spec
- Blinded extraction (sample extraction from answer for variable-size records) — Section 3.2 variant, out of scope
- Batched ring-switch API — if J is large, batching ring-switch calls may help performance; deferred to Phase 14+ as a potential optimization

</deferred>

---

*Phase: 13-via-server-and-protocol-tests*
*Context gathered: 2026-04-07*
