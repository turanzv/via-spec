# Phase 8: VIA-C Protocol Integration - Context

**Gathered:** 2026-03-10 (updated 2026-03-10)
**Status:** Ready for planning

## Phase Boundary

Full end-to-end VIA-C PIR protocol: Setup generates keys, Query compresses an index, Answer runs the 7-step server pipeline (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp), and Recover returns the correct database record. Includes PIR Protocol interfaces, database encoding (SetupDB), parameter presets, and paper-to-code mapping annotations. Builds on all Phase 1-7 primitives.



## Implementation Decisions

### Protocol API shape

- Class-based: Client and Server classes, matching rms24-plinko-spec pattern
- Client(params: PIRParams) with .setup(sampler) -> PublicParams, .query(index) -> CompressedQuery, .recover(answer) -> list[int]
- Server(database: list[list[int]], public_params: PublicParams) with .answer(query) -> CompressedAnswer
- Server constructor encodes the database internally via SetupDB
- Client stores secret keys as internal state after setup()
- recover() returns list[int] coefficients (the plaintext polynomial's coefficients mod p)
- Database input is list[list[int]] — each record is a list of n2 int coefficients mod p, symmetric with recover() output

### Protocol interfaces

- Marker Protocol types in pir/protocols.py: PIRQuery, PIRAnswer as empty Protocol classes (no fields/methods)
- PIRClient, PIRServer use marker types in signatures — structural typing handles conformance
- No Generic[T] — follows rms24-plinko-spec pattern exactly
- Full PIRModule conformance: pir/via_c/**init**.py exports Client, Server, create_params
- Enables: `from pir import via_c; client = via_c.Client(params)`

### PublicParams

- New frozen dataclass bundling QueryCompressionKey + RingSwitchKey + PIRParams + num_rows + num_cols
- num_rows (I) and num_cols (J) live here at VIA-C level, NOT on PIRParams in primitives/params.py — I/J are protocol-level database layout concerns, not primitive parameters
- PIRParams stays unchanged — no new fields added to primitives/params.py
- Client.setup() returns PublicParams; Server constructor takes only (database, public_params)
- PIRParams included inside PublicParams — Server extracts params internally, no separate params argument
- Capacity validation (num_rows * num_cols * d >= N) at VIA-C level, not in PIRParams.__post_init__
- Lives in pir/via_c/params.py

### Database encoding (SetupDB)

- Database structured as I x J matrix over R_{n1,p}, matching paper's Figure 3 and Figure 4
- Each cell db[i,j] = iota^{n2->n1}((X_{kIJ+iJ+j})_{k in [n1/n2]}) — packs d = n1/n2 records per cell via ring embedding
- Encoded database type: list[list[PolynomialRing]] with dimensions I rows x J columns
- I and J come from PublicParams (num_rows, num_cols) at VIA-C level — not on PIRParams, because the I/J split is a protocol-level database layout concern (DMux tree depth vs CMux tree depth vs CRot depth), not a primitive parameter
- Capacity validation (num_rows * num_cols * d >= N) at VIA-C level (PublicParams or Server constructor)
- Zero-pad empty slots with zero polynomials when N < I*J*d — querying empty slots returns zeros

### Parameter presets

- TOY_PARAMS: PIRParams with n1=64, n2=16, d=4, small moduli, fast tests
- REALISTIC_PARAMS: PIRParams matching C++ reference (n1=2048, n2=512, moduli from core.hpp). 32 GB target
- Packaged as module-level constants in pir/via_c/params.py — importable directly
- I/J values for presets: Claude's discretion (may be separate constants, bundled with PIRParams in a preset tuple, or set via create_params)
- Realistic tests gated with @pytest.mark.slow so developers can skip: `pytest -m 'not slow'`
- Concrete moduli values for presets: Claude's discretion (toy needs noise budget analysis; realistic matches refs/VIA/src/core.hpp)

### Answer pipeline

- 7-step sequential composition of existing Phase 1-7 primitives in Server.answer():
  1. QueryDecomp (Phase 7: query_decomp)
  2. DMux (Phase 5: dmux_tree) — produces I ciphertexts
  3. ModSwitch (Phase 4: mod_switch) — rescale each from q1 to q2
  4. FirstDim — plaintext-ciphertext inner product, inline in server.py (~10 lines multiply-accumulate)
  5. CMux (Phase 5: cmux_tree) — select column from J ring-switched ciphertexts
  6. CRot (Phase 5: crot) — rotate to extract sub-record
  7. RespComp (Phase 7: resp_comp) — compress answer
- FirstDim is inline (not a separate primitive) — covered by end-to-end correctness test

### Plan split

- 08-01: Foundation — PIR Protocol interfaces in protocols.py, PublicParams dataclass (with num_rows, num_cols), TOY_PARAMS + REALISTIC_PARAMS presets, params.py + create_params, **init**.py re-exports
- 08-02: Implementation — Client (setup, query, recover), Server (**init**/setup_db, answer with full 7-step pipeline), end-to-end correctness test (TEST-07), paper-to-code SEC:/OPT: annotations (DIAG-04)

### Claude's Discretion

- Concrete moduli values for toy preset (must provide sufficient noise budget for full pipeline)
- Paper-to-code annotation placement (SEC:/OPT: comments throughout codebase)
- Internal helper functions within client.py and server.py
- CompressedQuery and CompressedAnswer type design (may be existing types or thin wrappers)
- Error handling for edge cases (invalid index, incompatible params)
- create_params implementation (may accept preset name, num_records, or raw params)
- How I/J flows into PublicParams (Client constructor args, create_params factory, or other mechanism)
- Preset structure for I/J (separate constants, bundled tuples, or factory-based)



## Specific Ideas

- PublicParams bundles everything the server needs in one object — no need to pass PIRParams separately
- Database input as list[list[int]] is symmetric with recover() output (list[int]) — what goes in comes back out
- I/J on PublicParams at VIA-C level (not PIRParams) — keeps primitives/params.py clean and extensible for other PIR schemes (VIA, Respire). C++ reference hardcodes LOG_ROW=8, LOG_COL=13 as protocol-level constants
- FirstDim inline in server.py — it's a simple sum(c_i * db[i,j]) loop, implicitly tested by the e2e roundtrip
- Marker Protocol types avoid Generic complexity while keeping PIRClient/PIRServer names honest and future-proof for VIA/Respire variants



## Existing Code Insights

### Reusable Assets

- `query_comp_setup` / `query_comp` / `query_decomp` (`pir/primitives/query_comp.py`): Query compression pipeline — called by Client.setup, Client.query, Server.answer step 1
- `resp_comp_setup` / `resp_comp` / `resp_comp_recover` (`pir/primitives/resp_comp.py`): Response compression — called by Client.setup, Server.answer step 7, Client.recover
- `dmux_tree` / `cmux_tree` / `crot` (`pir/primitives/gates.py`): Homomorphic gates — Server.answer steps 2, 5, 6
- `mod_switch` (`pir/primitives/modswitch.py`): Modulus switching — Server.answer step 3
- `embed_at` (`pir/primitives/ring_ops.py`): Ring embedding — used by SetupDB to pack records into R_{n1,p}
- `keygen` / `encrypt` / `decrypt` (`pir/primitives/rlwe.py`): Key generation and encryption — used by Client.setup
- `gen_rsk` (`pir/primitives/ring_switch.py`): Ring-switching key generation — called by Client.setup via resp_comp_setup
- `decompose_index` (`pir/primitives/query_comp.py`): Index -> (alpha, beta, gamma) decomposition — used by Client.query
- `PIRParams` (`pir/primitives/params.py`): Existing params dataclass — stays unchanged, no new fields
- `QueryCompressionKey`, `DecompressedQuery`, `RingSwitchKey`, `SecretKey` (`pir/primitives/ciphertext.py`): All existing types consumed by the protocol layer
- `DeterministicSampler` (`pir/primitives/sampling.py`): For key and error generation in Client.setup
- `RingElement` Protocol (`pir/protocols.py`): Existing protocol — PIRClient/PIRServer/PIRModule added alongside

### Established Patterns

- [0, q) coefficient invariant — all ring elements auto-reduce via PolynomialRing constructor
- Standalone module-level functions for primitives (not methods on types)
- Integer-only arithmetic throughout
- Frozen dataclasses for all types with **post_init** validation
- One test file per source file
- DMux bits MSB-first, CMux/CRot bits LSB-first (Phase 5/7 convention)
- Raw parameter passing in primitives, PIRParams at protocol layer

### Integration Points

- `pir/protocols.py` needs PIRClient, PIRServer, PIRModule, PIRQuery, PIRAnswer, PIRPublicParams Protocol additions
- `pir/primitives/params.py` stays unchanged — no modifications needed
- `pir/via_c/__init__.py` needs Client, Server, create_params exports
- `pir/via_c/params.py` (new) — PublicParams dataclass, TOY_PARAMS, REALISTIC_PARAMS, create_params
- `pir/via_c/client.py` (new) — Client class
- `pir/via_c/server.py` (new) — Server class with setup_db + answer
- `tests/via_c/test_client.py` and/or `tests/via_c/test_e2e.py` (new) — end-to-end correctness test



## Deferred Ideas

None — discussion stayed within phase scope



---

*Phase: 08-via-c-protocol-integration*
*Context gathered: 2026-03-10*