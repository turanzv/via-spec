# Phase 8: VIA-C Protocol Integration - Research

**Researched:** 2026-03-10
**Domain:** VIA-C PIR end-to-end protocol: Setup, Query, Answer (7-step pipeline), Recover
**Confidence:** HIGH

## Summary

Phase 8 is the capstone integration phase: it composes all primitives from Phases 1-7 into the full VIA-C PIR protocol. The protocol has four entry points -- Setup (key generation), Query (index compression), Answer (7-step server pipeline), and Recover (plaintext extraction) -- plus database encoding (SetupDB) and parameter presets. All cryptographic building blocks are already implemented and tested (318 tests passing); Phase 8 adds no new cryptographic primitives, only orchestration and API surface.

The key technical challenges are: (1) choosing toy parameter presets with sufficient noise budget for the full 7-step pipeline, (2) correctly implementing the FirstDim plaintext-ciphertext inner product inline in the server, (3) ensuring the modulus chain flows correctly through QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp, and (4) database encoding via ring embedding with correct record packing. The paper (eprint.iacr.org/2025/2074) provides exact algorithms in Figures 4 and 8, concrete realistic parameters in Appendix B (Tables 4-6), and noise analysis in Appendix C.

**Primary recommendation:** Split into 08-01 (foundation: Protocol interfaces, PublicParams, parameter presets, module skeleton) and 08-02 (implementation: Client, Server with full 7-step Answer pipeline, end-to-end test, paper-to-code annotations). Use n1=64, n2=16 for toy params with carefully chosen moduli to survive the full pipeline noise budget.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- Class-based API: Client(params) with .setup(sampler) -> PublicParams, .query(index) -> CompressedQuery, .recover(answer) -> list[int]; Server(database, public_params) with .answer(query) -> CompressedAnswer
- Server constructor encodes database internally via SetupDB
- Client stores secret keys as internal state after setup()
- recover() returns list[int] coefficients (plaintext polynomial's coefficients mod p)
- Database input is list[list[int]] -- each record is a list of n2 int coefficients mod p
- Marker Protocol types in pir/protocols.py: PIRQuery, PIRAnswer as empty Protocol classes
- PIRClient, PIRServer use marker types in signatures -- structural typing handles conformance
- No Generic[T] -- follows rms24-plinko-spec pattern exactly
- Full PIRModule conformance: pir/via_c/__init__.py exports Client, Server, create_params
- PublicParams: frozen dataclass bundling QueryCompressionKey + RingSwitchKey + PIRParams + num_rows + num_cols
- num_rows (I) and num_cols (J) live on PublicParams at VIA-C level, NOT on PIRParams
- PIRParams stays unchanged -- no new fields added to primitives/params.py
- Capacity validation (num_rows * num_cols * d >= N) at VIA-C level
- PublicParams lives in pir/via_c/params.py
- Database structured as I x J matrix over R_{n1,p} using ring embedding
- Each cell db[i,j] = iota^{n2->n1}((X_{kIJ+iJ+j})_{k in [n1/n2]}) -- packs d=n1/n2 records per cell
- Zero-pad empty slots with zero polynomials when N < I*J*d
- TOY_PARAMS: PIRParams with n1=64, n2=16, d=4, small moduli, fast tests
- REALISTIC_PARAMS: PIRParams matching C++ reference (n1=2048, n2=512, moduli from paper)
- Packaged as module-level constants in pir/via_c/params.py
- Realistic tests gated with @pytest.mark.slow
- 7-step sequential composition in Server.answer(): QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp
- FirstDim is inline in server.py (~10 lines multiply-accumulate), not a separate primitive
- Plan split: 08-01 foundation (interfaces, PublicParams, presets), 08-02 implementation (Client, Server, e2e test, annotations)

### Claude's Discretion
- Concrete moduli values for toy preset (must provide sufficient noise budget for full pipeline)
- Paper-to-code annotation placement (SEC:/OPT: comments throughout codebase)
- Internal helper functions within client.py and server.py
- CompressedQuery and CompressedAnswer type design (may be existing types or thin wrappers)
- Error handling for edge cases (invalid index, incompatible params)
- create_params implementation (may accept preset name, num_records, or raw params)
- How I/J flows into PublicParams (Client constructor args, create_params factory, or other mechanism)
- Preset structure for I/J (separate constants, bundled tuples, or factory-based)

### Deferred Ideas (OUT OF SCOPE)
None -- discussion stayed within phase scope
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| PROT-01 | PIR Protocol interfaces (PIRClient, PIRServer, PIRParams, PIRModule) as typing.Protocol classes | Add to pir/protocols.py alongside existing RingElement Protocol; marker types PIRQuery, PIRAnswer; structural typing conformance |
| PROT-02 | Database encoding SetupDB: arrange N records as I x J matrix over R_{n1,p} using ring embedding | Use embed() from ring_ops.py to pack d=n1/n2 records per cell; zero-pad when N < I*J*d |
| PROT-03 | VIA-C Setup: generate keys (s, S1, S2), call QueryCompSetup + RespCompSetup, output (pp, qk) | Client.setup() generates S1/S2 via keygen, calls query_comp_setup + resp_comp_setup, returns PublicParams |
| PROT-04 | VIA-C Query: decompose index into (alpha, beta, gamma), call QueryComp, output compressed LWE query | Client.query() calls query_comp with stored keys and params |
| PROT-05 | VIA-C Answer: 7-step pipeline (QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp) | Server.answer() composes existing primitives from Phases 1-7 sequentially |
| PROT-06 | VIA-C Recover: call RespCompRecover to decrypt answer and extract plaintext record | Client.recover() calls resp_comp_recover, extracts coefficients as list[int] |
| PARAM-02 | Small/toy parameter preset for fast testing | n1=64, n2=16, carefully chosen moduli chain; research provides concrete values |
| PARAM-03 | Realistic parameter preset targeting <=1GB database with 32-byte records | n1=2048, n2=512, moduli from paper Appendix B; I=2^8, J=2^12 |
| TEST-07 | End-to-end PIR correctness test (Setup -> Query -> Answer -> Recover returns correct record) | Full roundtrip test with toy params, multiple index queries, edge cases |
| DIAG-04 | Paper-to-code mapping comments (SEC:/OPT: annotations, algorithm/equation references) | SEC: annotations reference paper sections/figures; OPT: marks optimization decisions |
</phase_requirements>

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python | 3.11+ | Runtime | Project standard, zero dependencies |
| pytest | latest | Testing | Established project test framework (318 tests passing) |
| dataclasses | stdlib | Types | Frozen dataclasses for all types (established pattern) |
| typing | stdlib | Protocols | typing.Protocol for structural typing (existing pattern) |

### Supporting
All building blocks are internal project modules -- no new external libraries needed.

| Module | Purpose | Used By |
|--------|---------|---------|
| `pir.primitives.query_comp` | query_comp_setup, query_comp, query_decomp, decompose_index | Client.setup, Client.query, Server.answer step 1 |
| `pir.primitives.resp_comp` | resp_comp_setup, resp_comp, resp_comp_recover | Client.setup, Server.answer step 7, Client.recover |
| `pir.primitives.gates` | dmux_tree, cmux_tree, crot | Server.answer steps 2, 5, 6 |
| `pir.primitives.modswitch` | mod_switch | Server.answer step 3 |
| `pir.primitives.ring_ops` | embed, embed_at, project, project_at | SetupDB (database encoding) |
| `pir.primitives.rlwe` | keygen, encrypt, encode, decrypt, encrypt_rlev, measure_noise | Client.setup, debugging |
| `pir.primitives.ring_switch` | gen_rsk | Client.setup via resp_comp_setup |
| `pir.primitives.ring` | PolynomialRing | Database encoding, all operations |
| `pir.primitives.sampling` | DeterministicSampler | Key generation, encryption |
| `pir.primitives.params` | PIRParams | Parameter presets |
| `pir.primitives.ciphertext` | SecretKey, QueryCompressionKey, RingSwitchKey, RLWECiphertext, DecompressedQuery | All protocol operations |

**Installation:**
```bash
# No new dependencies -- pure Python project
```

## Architecture Patterns

### Recommended Project Structure
```
pir/
    protocols.py               # ADD: PIRClient, PIRServer, PIRModule, PIRQuery, PIRAnswer, PIRPublicParams
    via_c/
        __init__.py            # REWRITE: export Client, Server, create_params
        params.py              # NEW: PublicParams, TOY_PARAMS, REALISTIC_PARAMS, create_params
        client.py              # NEW: Client class (setup, query, recover)
        server.py              # NEW: Server class (__init__/setup_db, answer with 7-step pipeline)
tests/
    via_c/
        __init__.py            # NEW: empty
        test_e2e.py            # NEW: end-to-end correctness tests (TEST-07)
```

### Pattern 1: VIA-C Protocol Flow (Paper Figure 8)

**What:** The full VIA-C protocol follows this exact flow from the paper:

```
Setup(security_param):
    s <- sample secret key vector (n1 coefficients)
    S1 <- keygen(ternary, n1, q1)
    S2 <- keygen(bounded_uniform or ternary, n2, q3)
    pp_qck <- QueryCompSetup(S1)           # LWE-to-RLWE + RLWE-to-RGSW keys
    pp_rck <- RespCompSetup(S1, S2)        # Ring-switching key
    return PublicParams(pp_qck, pp_rck, params, I, J), QueryKey(s, S1, S2)

SetupDB(database, I, J, n1, n2, p):
    for i in [I], j in [J]:
        records = [database[k*I*J + i*J + j] for k in range(d)]
        db[i,j] = embed(records, n1)       # Pack d records into R_{n1,p}
    return db

Query(index, keys):
    (alpha, beta, gamma) = decompose_index(index, I, J, n1)
    qu = query_comp(index, ...)
    return CompressedQuery(qu)

Answer(pp, db, qu):                        # THE 7-STEP PIPELINE
    1. C_ctrl, C_sel, C_rot <- QueryDecomp(pp_qck, qu)
    2. (c_0, ..., c_{I-1}) <- DMux(C_ctrl, floor(q1/p))
    3. For each i: c_i <- ModSwitch_{q2}(c_i)
    4. For each j: c_j^(2) = sum_i c_i * db[i,j]     # FirstDim
    5. c^(3) <- CMux(C_sel, (c_j^(2))_{j in J})
    6. c^(4) <- CRot(C_rot, c^(3))
    7. ans <- RespComp(pp_rck, c^(4))
    return CompressedAnswer(ans)

Recover(keys, ans):
    d = RespCompRecover(S2, ans)
    return d.coefficients                   # list[int] mod p
```

**When to use:** This is the exact algorithm. Every step maps to an existing primitive.

### Pattern 2: Database Encoding (SetupDB)

**What:** Pack N plaintext records into an I x J matrix of R_{n1,p} ring elements.

```python
def setup_db(
    database: list[list[int]],
    num_rows: int,       # I
    num_cols: int,        # J
    n1: int,
    n2: int,
    p: int,
) -> list[list[PolynomialRing]]:
    """Encode database as I x J matrix over R_{n1,p}.

    SEC: VIA Figure 3, database structure.

    Each cell db[i,j] = iota^{n2->n1}((X_{kIJ+iJ+j})_{k in [d]})
    where d = n1/n2 records are packed per cell via ring embedding.
    """
    d = n1 // n2
    encoded: list[list[PolynomialRing]] = []

    for i in range(num_rows):
        row: list[PolynomialRing] = []
        for j in range(num_cols):
            # Collect d records for this cell
            records: list[PolynomialRing] = []
            for k in range(d):
                flat_idx = k * num_rows * num_cols + i * num_cols + j
                if flat_idx < len(database):
                    coeffs = database[flat_idx]
                    records.append(
                        PolynomialRing.from_coefficients(coeffs, n2, p)
                    )
                else:
                    # Zero-pad empty slots
                    records.append(PolynomialRing.zero(n2, p))

            # Pack d records into one R_{n1,p} element via embedding
            cell = embed(records, n1)
            row.append(cell)
        encoded.append(row)

    return encoded
```

**Critical detail:** The indexing is `flat_idx = k * I * J + i * J + j`, matching the paper's formula `db[i,j] = iota((X_{kIJ+iJ+j})_{k in [d]})`. This means the first I*J records go at k=0 (one per cell), the next I*J at k=1, etc.

### Pattern 3: FirstDim (Inline in Server)

**What:** Plaintext-ciphertext inner product: for each column j, compute `sum_{i in I} c_i * db[i,j]`.

```python
# Inside Server.answer(), after DMux and ModSwitch:
# c_switched is list of I RLWE ciphertexts at modulus q2
# self._encoded_db is I x J matrix of PolynomialRing over R_{n1,p}

# SEC: VIA Figure 4/8, step 3 -- First Dimension
first_dim_results: list[RLWECiphertext] = []
for j in range(self._num_cols):
    # Encode db column values into ciphertext ring
    acc_mask = PolynomialRing.zero(n1, q2)
    acc_body = PolynomialRing.zero(n1, q2)
    for i in range(self._num_rows):
        db_encoded = encode(self._encoded_db[i][j], q2, p)
        acc_mask = acc_mask + c_switched[i].mask * db_encoded
        acc_body = acc_body + c_switched[i].body * db_encoded
    first_dim_results.append(RLWECiphertext(mask=acc_mask, body=acc_body))
```

**CRITICAL ISSUE -- FirstDim multiplication semantics:** The first dimension computes `c_i * db[i,j]` where `c_i` is an RLWE ciphertext and `db[i,j]` is a plaintext polynomial. This is a plaintext-ciphertext multiplication (scalar multiply both mask and body by the plaintext). The db values are in R_{n1,p} but need to be in R_{n1,q2} for the multiplication to make sense in the ciphertext ring. However, we should NOT encode with Delta scaling here -- the DMux output already contains Delta-scaled plaintexts. The db polynomial should be multiplied directly (coefficients in [0,p) are valid in Z_{q2}).

**Corrected approach:** The FirstDim is simply:
```python
for j in range(num_cols):
    acc = RLWECiphertext(mask=zero, body=zero)  # at q2
    for i in range(num_rows):
        # Lift db[i,j] from R_{n1,p} to R_{n1,q2} (just change modulus)
        db_q2 = PolynomialRing.from_coefficients(
            self._encoded_db[i][j].coefficients, n1, q2
        )
        ct_times_db = RLWECiphertext(
            mask=c_switched[i].mask * db_q2,
            body=c_switched[i].body * db_q2,
        )
        acc = RLWECiphertext(
            mask=acc.mask + ct_times_db.mask,
            body=acc.body + ct_times_db.body,
        )
    first_dim_results.append(acc)
```

The DMux output `c_i` at row alpha encrypts `floor(q1/p)` (the initial RLWE encrypts Delta = floor(q1/p)), and after mod-switching to q2, it encrypts approximately `floor(q2/p)`. Multiplying by `db[i,j]` (which has coefficients in [0,p)) produces a ciphertext encrypting `floor(q2/p) * db[alpha,j]`. The subsequent CMux/CRot/RespComp pipeline eventually decrypts via `decode(noisy, q_final, p)` which divides out the Delta scaling.

### Pattern 4: DMux Initial Value

**What:** The DMux tree is initialized with an encryption of `floor(q1/p)` (not 1). This is because the paper's VIA protocol (Figure 4, step 1) specifies `DMux(C_ctrl, floor(q/p))`.

```python
# The DMux input is an RLWE encryption of Delta = floor(q1/p)
# This is a fresh encryption, not a raw value
delta_msg = PolynomialRing.from_coefficients(
    [params.q1 // params.p], n1, params.q1  # scalar polynomial = floor(q1/p)
)
# But actually, we need RLWE_S1(floor(q1/p))
# The client includes this in the query, OR the server creates it
# In VIA-C Figure 8: DMux(C_ctrl, floor(q1/p))
# This means the server encrypts floor(q1/p) itself? No --
# In VIA (Figure 4): c_rot <- RLWE_{S1}(X^{-gamma})
# The DMux root is c_rot in VIA. But in VIA-C (Figure 8):
# Step 1: "Compute (c_0, ..., c_{I-1}) <- DMux(C_ctrl, floor(q1/p))"
# This takes floor(q1/p) as a PLAINTEXT constant, not a ciphertext.
```

**CRITICAL CLARIFICATION from paper Figure 8:** Looking at VIA-C's answer algorithm (Figure 8, page 14):

1. Query decompression: `C_ctrl, C_sel, C_rot <- QueryDecomp(pp_qck, qu)`
2. Homomorphic demultiplexer: `(c_0, ..., c_{I-1}) <- DMux(C_ctrl, floor(q1/p))`

The `floor(q1/p)` here is the **initial RLWE ciphertext** fed into the DMux tree. It must be an RLWE encryption of the constant `floor(q1/p)`. Looking at Algorithm 2 (DMux), the input is `c <- RLWE_S(M)`. So the server needs an encryption of `floor(q1/p)` under S1.

But wait -- the server does not have S1. In VIA (not VIA-C), the query includes `c_rot <- RLWE_{S1}(X^{-gamma})` which serves as both the rotation ciphertext and the DMux root. In VIA-C, the client sends compressed LWE ciphertexts, which the server decompresses to RGSW bits. The DMux root `floor(q1/p)` must be a **trivial ciphertext** (mask=0, body=floor(q1/p)) since it is a known plaintext. This is a standard FHE technique: `RLWE(M) = (0, M)` is a valid ciphertext with zero noise under any key.

```python
# Trivial encryption of floor(q1/p): mask=0, body=Delta
delta = params.q1 // params.p
trivial_ct = RLWECiphertext(
    mask=PolynomialRing.zero(n1, params.q1),
    body=PolynomialRing.from_coefficients([delta], n1, params.q1),
)
dmux_results = dmux_tree(
    list(decompressed.dmux_bits), trivial_ct, base1, depth1
)
```

This is the correct approach: a trivial RLWE ciphertext with zero mask encrypts any known plaintext under any key without noise.

### Anti-Patterns to Avoid

- **Encrypting the DMux root with secret key:** The server does not have the client's secret key. Use a trivial ciphertext (0, Delta) instead. This is zero-noise and decryptable under any key.
- **Applying Delta encoding in FirstDim:** The DMux output already carries the Delta scaling from the trivial ciphertext root. Multiplying db values directly (as integers in [0,p)) is correct; applying encode() would double the Delta.
- **Using db values at modulus p in FirstDim:** The db polynomial's coefficients are in [0,p) but must be lifted to R_{n1,q2} before multiplying with RLWE ciphertexts at q2. Simply re-create with `PolynomialRing.from_coefficients(coeffs, n1, q2)`.
- **Forgetting to modswitch RGSW sel/rot bits:** Per VIA-C Figure 6/8, the QueryDecomp performs `C_sel <- ModSwitch_{q2,q2}(C'_sel)` and `C_rot <- ModSwitch_{q2,q2}(C'_rot)`. The sel and rot RGSW ciphertexts are mod-switched from q1 to q2 before being used in CMux/CRot. The ctrl bits stay at q1 for DMux. This modswitch must happen inside Server.answer() (or query_decomp if extended).
- **Wrong modulus for CMux/CRot:** After FirstDim, ciphertexts are at q2. The CMux/CRot RGSW bits must also be at q2 (after mod-switching from q1). If moduli don't match, polynomial arithmetic will produce wrong results.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Index decomposition | Custom index math | `decompose_index` from query_comp.py | Already tested, handles gamma correctly |
| Query compression | Custom LWE encryption | `query_comp` from query_comp.py | Handles bit orderings, gadget levels |
| Query decompression | Custom LWE-to-RGSW | `query_decomp` from query_comp.py | Full cascade already tested |
| Ring embedding | Custom coefficient spreading | `embed` / `embed_at` from ring_ops.py | Tested with roundtrip properties |
| DMux/CMux/CRot trees | Custom selection logic | `dmux_tree` / `cmux_tree` / `crot` from gates.py | Correct bit orderings established |
| Modulus switching | Custom rescaling | `mod_switch` from modswitch.py | Integer-only, handles symmetric/asymmetric |
| Response compression | Custom mod+ring switch | `resp_comp` from resp_comp.py | Tested pipeline |
| Key generation | Custom sampling | `keygen` from rlwe.py | Supports ternary/gaussian/bounded_uniform |

**Key insight:** Phase 8's value is in correct composition and API design. Every cryptographic operation is delegated to existing tested primitives.

## Common Pitfalls

### Pitfall 1: Toy Parameter Noise Budget
**What goes wrong:** Choosing toy moduli too small for the full 7-step pipeline. The noise accumulates through DMux (log I external products), ModSwitch, FirstDim (I plaintext-ciphertext products), CMux (log J external products), CRot (log d external products), and RespComp (modswitch + ring switch).
**Why it happens:** Each phase's tests used parameters tuned for that phase alone. The full pipeline chains all noise sources.
**How to avoid:** For toy params (n1=64, n2=16), use q1 large enough to survive DMux + FirstDim at full precision before modswitching. The paper uses 75-bit q1 for n1=2048; for n1=64, we can use smaller but still need headroom. Recommendation:
- n1=64, n2=16, d=4
- q1 = 2^40 or similar (40-bit, enough for DMux noise + FirstDim)
- q2 = 2^25 (after modswitch, before FirstDim)
- q3 = 2^16 (compression modulus)
- q4 = 2^12 (final modulus)
- p = 16
- gadget params: base=4, depth=8 (for DMux/CMux RGSW); ck_base=2, ck_depth=16 (conversion key); rsk_base=8, rsk_depth=6
- I=2, J=2 (tiny database: 2x2 matrix, 16 total records with d=4)

**Warning signs:** End-to-end test fails for some indices but not others; measure_noise shows values near q/2.

### Pitfall 2: RGSW Modulus Mismatch Between DMux and CMux/CRot
**What goes wrong:** DMux control bits operate at q1 (the original ciphertext modulus), but CMux select bits and CRot rotation bits need to operate at q2 (after modulus switching). Using all RGSW bits at the same modulus produces wrong results.
**Why it happens:** QueryDecomp returns all RGSW bits at q1. The paper's Figure 6 (QueryDecomp) specifies that sel and rot bits are mod-switched from q1 to q2 after RGSW conversion. This is easy to miss.
**How to avoid:** After query_decomp, mod-switch each RLWE ciphertext within the sel and rot RGSW ciphertexts from q1 to q2. Each RGSW contains two RLev, each RLev contains multiple RLWE -- all must be switched.
**Warning signs:** FirstDim produces correct results at q2, but CMux/CRot produce garbage because RGSW bits are at wrong modulus.

### Pitfall 3: FirstDim Modulus Mismatch with Database
**What goes wrong:** Database polynomials are in R_{n1,p} but FirstDim operates at q2. Attempting to multiply RLWECiphertext at q2 by PolynomialRing at modulus p will fail validation (different moduli in ring arithmetic).
**Why it happens:** The database is naturally stored at modulus p (plaintext modulus), but ciphertext arithmetic happens at q2.
**How to avoid:** Lift database polynomials from R_{n1,p} to R_{n1,q2} before multiplication: `PolynomialRing.from_coefficients(db_poly.coefficients, n1, q2)`. Since coefficients are in [0,p) and p < q2, this is a safe lift with no information loss.

### Pitfall 4: CompressedQuery Type Design
**What goes wrong:** Returning raw `list[MLWECiphertext]` from Client.query() loses type safety and makes the API unclear.
**Why it happens:** query_comp returns a flat list; the protocol layer should wrap it.
**How to avoid:** Create thin wrapper types (frozen dataclasses) for CompressedQuery and CompressedAnswer. CompressedQuery wraps `list[MLWECiphertext]`; CompressedAnswer wraps `RLWECiphertext`. These provide type safety and match the PIRQuery/PIRAnswer marker protocols.

### Pitfall 5: Modulus Switching RGSW Ciphertexts
**What goes wrong:** RGSW ciphertexts contain nested RLWE ciphertexts (2 RLev * depth RLWE each). Mod-switching an RGSW requires switching every nested RLWE individually.
**Why it happens:** `mod_switch` operates on a single RLWECiphertext. There's no built-in RGSW mod-switch.
**How to avoid:** Write a helper `_mod_switch_rgsw(rgsw, q_dst)` that iterates over both RLev components and all their samples, applying mod_switch to each.

```python
def _mod_switch_rgsw(rgsw: RGSWCiphertext, q_dst: int) -> RGSWCiphertext:
    """Mod-switch all RLWE ciphertexts within an RGSW from current modulus to q_dst."""
    def _switch_rlev(rlev: RLevCiphertext) -> RLevCiphertext:
        switched = [mod_switch(ct, q_dst) for ct in rlev.samples]
        return RLevCiphertext(samples=tuple(switched))
    return RGSWCiphertext(
        neg_s_m=_switch_rlev(rgsw.neg_s_m),
        m=_switch_rlev(rgsw.m),
    )
```

## Code Examples

### Example 1: PublicParams Dataclass

```python
# Source: CONTEXT.md locked decision + paper Figure 8
@dataclass(frozen=True)
class PublicParams:
    """Public parameters for VIA-C PIR protocol.

    Bundles all server-side key material and parameters needed to
    answer queries. Sent from client to server during setup.

    SEC: VIA-C Figure 8, Setup output pp = (pp_qck, pp_rck).
    """
    query_comp_key: QueryCompressionKey
    ring_switch_key: RingSwitchKey
    params: PIRParams
    num_rows: int   # I -- DMux dimension
    num_cols: int   # J -- CMux dimension

    def __post_init__(self) -> None:
        """Validate database capacity."""
        d = self.params.d
        if self.num_rows <= 0 or self.num_cols <= 0:
            raise ValueError("num_rows and num_cols must be positive")
```

### Example 2: Protocol Interfaces (Marker Types)

```python
# Source: CONTEXT.md locked decisions -- marker Protocols
from typing import Protocol, runtime_checkable

class PIRQuery(Protocol):
    """Marker protocol for PIR query types."""
    ...

class PIRAnswer(Protocol):
    """Marker protocol for PIR answer types."""
    ...

@runtime_checkable
class PIRClient(Protocol):
    """Protocol for PIR client implementations."""
    def setup(self, sampler: DeterministicSampler) -> "PIRPublicParams": ...
    def query(self, index: int) -> PIRQuery: ...
    def recover(self, answer: PIRAnswer) -> list[int]: ...

@runtime_checkable
class PIRServer(Protocol):
    """Protocol for PIR server implementations."""
    def answer(self, query: PIRQuery) -> PIRAnswer: ...
```

### Example 3: End-to-End Test Pattern

```python
# Source: established test patterns from test_query_comp.py, test_resp_comp.py
def test_e2e_roundtrip():
    """Full PIR roundtrip: Setup -> Query -> Answer -> Recover."""
    params = TOY_PARAMS
    I, J = 2, 2
    d = params.d  # 4
    N = I * J * d  # 16 records

    # Create database: N records, each n2 coefficients mod p
    database = [
        [(i * n2 + c) % params.p for c in range(params.n2)]
        for i in range(N)
    ]

    # Client setup
    client = Client(params)
    setup_sampler = DeterministicSampler(b"e2e-setup")
    public_params = client.setup(setup_sampler, num_rows=I, num_cols=J)

    # Server setup
    server = Server(database, public_params)

    # Query each index and verify
    for target_idx in [0, 5, 15]:  # first, middle, last
        query_sampler = DeterministicSampler(b"e2e-query-" + str(target_idx).encode())
        compressed_query = client.query(target_idx, query_sampler)
        answer = server.answer(compressed_query)
        recovered = client.recover(answer)

        assert recovered == database[target_idx], (
            f"Index {target_idx}: expected {database[target_idx]}, "
            f"got {recovered}"
        )
```

## Concrete Parameter Values

### Toy Preset (PARAM-02)

The toy preset must survive the full 7-step pipeline. Key noise considerations:

1. **DMux** adds `log(I)` external products of noise at q1
2. **ModSwitch** from q1 to q2 reduces noise proportionally
3. **FirstDim** multiplies by plaintexts with coefficients in [0,p), amplifying noise by ~p
4. **CMux** adds `log(J)` external products at q2
5. **CRot** adds `log(d)` external products at q2
6. **RespComp** modswitches to q3, ring-switches to n2

For I=2, J=2, d=4: DMux has 1 level, CMux has 1 level, CRot has 2 levels. This is the minimum viable configuration.

**Recommended toy values (Claude's discretion):**

```python
TOY_PARAMS = PIRParams(
    n1=64,
    n2=16,
    q1=2**32,           # 32-bit: sufficient for DMux + noise at small n
    q2=2**25,           # 25-bit: after modswitch, before FirstDim
    q3=2**16,           # 16-bit: compression modulus for ring switch
    q4=2**12,           # 12-bit: final small modulus
    p=16,               # 4-bit plaintext
    gadget_base_1=4,    # Base for DMux/CMux RGSW at q1
    gadget_depth_1=8,   # Depth for RGSW at q1 (need ceil(32/log2(4))=16, use 8 for balance)
    gadget_base_2=4,    # Base for operations at q2
    gadget_depth_2=6,   # Depth at q2
    gadget_base_rsk=8,  # RSK base
    gadget_depth_rsk=6, # RSK depth
    key_dist_1="ternary",
    key_dist_2="ternary",
    key_bound_2=1,
    security_param=0,   # Toy -- not secure
)
```

**IMPORTANT NOTE ON TOY MODULI:** The exact moduli may need tuning during implementation. The noise budget is tight for the full pipeline. Use `measure_noise` at each step to diagnose failures. If 32-bit q1 is insufficient, increase to 40-bit. The key constraint is that `q1 > q2 > q3 > q4 > p` strictly decreasing, and each must provide enough noise headroom for its pipeline stage.

**Toy I/J:** Recommend providing as separate constants or via create_params:
```python
TOY_I = 2   # 2 rows -> 1 DMux level
TOY_J = 2   # 2 columns -> 1 CMux level
# Total records: I * J * d = 2 * 2 * 4 = 16
```

### Realistic Preset (PARAM-03)

From the VIA paper Appendix B (Tables 4-6), Section 5.1:

```python
REALISTIC_PARAMS = PIRParams(
    n1=2048,
    n2=512,
    # q1 = 137438822401 * 274810798081 (75-bit, two NTT-friendly primes)
    q1=137438822401 * 274810798081,    # ~2^75
    q2=17175674881,                     # ~2^34, prime, 1 mod 2*n2
    q3=8380417,                         # ~2^23, prime, 1 mod 2*n2
    q4=4096,                            # 2^12
    p=16,
    gadget_base_1=55879,               # DMux/CMux RGSW base (from Table 6)
    gadget_depth_1=2,                   # DMux/CMux RGSW depth (from Table 6)
    gadget_base_2=81,                   # CMux at q2 base (from Table 6)
    gadget_depth_2=2,                   # CMux at q2 depth
    gadget_base_rsk=8,                  # Ring-switching key base (from Table 6)
    gadget_depth_rsk=8,                 # Ring-switching key depth
    key_dist_1="gaussian",             # S1 key: discrete Gaussian
    key_dist_2="gaussian",             # S2 key: discrete Gaussian
    key_bound_2=26,                     # sigma for S2 (used as bound proxy)
    security_param=128,
)

# Database dimensions for 32GB database (Table 4):
REALISTIC_I = 2**11   # 2048 rows
REALISTIC_J = 2**14   # 16384 columns
# Total records: I * J * d = 2048 * 16384 * 4 = 134,217,728
# Each record = n2 * log2(p) = 512 * 4 = 2048 bits = 256 bytes
# Total: 134M * 256 bytes = ~32 GB
```

**Note on realistic gadget parameters:** The paper uses different gadget parameters for different operations (Table 6):
- DMux RGSW: (length=2, base=55879) -- these are the neg_s_m and m RLev gadget params
- CMux RGSW: (length=2, base=81) -- at q2 after mod-switch
- Conversion key: (length=18, base=18) -- for LWE-to-RLWE/RLWE-to-RGSW
- Ring-switching key: (length=8, base=8)

The PIRParams dataclass only has one pair of gadget params per ring. For the realistic preset, additional gadget params for the conversion key (ck_base=18, ck_depth=18) would need to be passed separately or stored on PublicParams. This is a Claude's discretion area -- recommend storing conversion key params alongside PIRParams or as additional PublicParams fields.

### Handling Multiple Gadget Param Sets

The paper uses 4 different gadget parameter sets (DMux, CMux, ConversionKey, RSK). The existing PIRParams has 3 pairs (gadget_1, gadget_2, gadget_rsk). For VIA-C:
- `gadget_base_1 / gadget_depth_1` -> DMux/CMux RGSW at q1 (control bits)
- `gadget_base_2 / gadget_depth_2` -> CMux/CRot RGSW at q2 (sel/rot bits after modswitch)
- `gadget_base_rsk / gadget_depth_rsk` -> Ring-switching key

The conversion key params (ck_base, ck_depth) are not in PIRParams. They can be:
(a) Added as additional fields in PublicParams, or
(b) Passed to Client.setup() separately, or
(c) Derived from existing params (e.g., use gadget_base_1, gadget_depth_1 for conversion)

**Recommendation:** Add `ck_base` and `ck_depth` fields to PublicParams since they are protocol-level concerns (not primitive parameters).

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Coefficient expansion (Spiral, Respire) | DMux tree (VIA/VIA-C) | 2025 paper | Eliminates offline communication phase |
| Full RGSW queries | LWE-compressed queries (VIA-C) | 2025 paper | Query size reduced from O(sqrt(N)) to O(log N) |
| Per-client public parameters | No client-specific server state | 2025 paper | Server stores only database + universal params |
| Separate ring-switch after CMux (VIA) | Ring-switch after CRot (VIA-C) | 2025 paper | Avoids extra LWE-to-RLWE for CRot bits |

## Open Questions

1. **Toy preset moduli validation**
   - What we know: n1=64, n2=16 is established in CONTEXT.md. q1 must be large enough for DMux + FirstDim noise at n1=64.
   - What's unclear: Exact minimum q1 for the full pipeline. Phase 3 uses q=65537 (16-bit) for basic encrypt/decrypt; Phase 7 uses q=65537 for compression. The full pipeline may need 32-bit+ q1.
   - Recommendation: Start with q1=2^32, test, and adjust up if noise budget fails. Use measure_noise after each pipeline step during development.

2. **RGSW mod-switching for sel/rot bits**
   - What we know: Paper Figure 6 specifies mod-switching sel and rot RGSW bits from q1 to q2 after decompression. This is needed because CMux/CRot operate on ciphertexts at q2 (after FirstDim).
   - What's unclear: Whether to do this inside query_decomp (Phase 7 code) or inside Server.answer() (Phase 8 code). Phase 7's query_decomp currently returns all bits at q1.
   - Recommendation: Do it in Server.answer() since it is a protocol-level concern. Add a helper `_mod_switch_rgsw` in server.py. This avoids modifying Phase 7 code.

3. **Conversion key gadget parameters storage**
   - What we know: ck_base and ck_depth are needed by query_comp_setup and query_decomp but are not in PIRParams.
   - What's unclear: Best location to store them.
   - Recommendation: Add ck_base and ck_depth as fields on PublicParams. The client sets them during setup; the server reads them during answer (for query_decomp).

4. **DMux root value: trivial encryption of Delta vs floor(q1/p)**
   - What we know: Paper says `DMux(C_ctrl, floor(q1/p))`. In FHE, `(0, M)` is a valid trivial RLWE ciphertext encrypting M with zero noise.
   - What's unclear: Whether Delta = floor(q1/p) or ceil(q1/p). Project uses ceil via -(-q//p).
   - Recommendation: Use the project's convention: `delta = -(-q1 // p)` (ceiling division). The trivial ciphertext is `(0, delta)` as a constant polynomial in R_{n1,q1}.

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest (latest) |
| Config file | pyproject.toml [tool.pytest.ini_options] |
| Quick run command | `python3 -m pytest tests/via_c/ -x -q` |
| Full suite command | `python3 -m pytest -x -q` |

### Phase Requirements -> Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| PROT-01 | PIR Protocol interfaces exist and VIA-C satisfies them | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestProtocolConformance -x` | Wave 0 |
| PROT-02 | SetupDB encodes database correctly | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestSetupDB -x` | Wave 0 |
| PROT-03 | Setup generates valid keys and PublicParams | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestSetup -x` | Wave 0 |
| PROT-04 | Query produces valid CompressedQuery | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestQuery -x` | Wave 0 |
| PROT-05 | Answer 7-step pipeline executes correctly | integration | `python3 -m pytest tests/via_c/test_e2e.py::TestAnswer -x` | Wave 0 |
| PROT-06 | Recover returns correct plaintext record | integration | `python3 -m pytest tests/via_c/test_e2e.py::TestRecover -x` | Wave 0 |
| PARAM-02 | Toy params preset defined and valid | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestParams -x` | Wave 0 |
| PARAM-03 | Realistic params preset defined and valid | unit | `python3 -m pytest tests/via_c/test_e2e.py::TestParams -x` | Wave 0 |
| TEST-07 | Full e2e roundtrip (multiple indices) | e2e | `python3 -m pytest tests/via_c/test_e2e.py::TestE2ERoundtrip -x` | Wave 0 |
| DIAG-04 | SEC:/OPT: annotations present | manual-only | Manual code review | N/A |

### Sampling Rate
- **Per task commit:** `python3 -m pytest tests/via_c/ -x -q`
- **Per wave merge:** `python3 -m pytest -x -q`
- **Phase gate:** Full suite green (318 existing + new Phase 8 tests) before `/gsd:verify-work`

### Wave 0 Gaps
- [ ] `tests/via_c/__init__.py` -- empty init for test package
- [ ] `tests/via_c/test_e2e.py` -- covers PROT-01 through PROT-06, PARAM-02, PARAM-03, TEST-07
- [ ] Register `slow` marker in pytest config (pyproject.toml) for REALISTIC_PARAMS tests
- No framework install needed -- pytest already in use (318 tests passing)

## Sources

### Primary (HIGH confidence)
- VIA paper (eprint.iacr.org/2025/2074) -- Figures 3, 4, 6, 7, 8 for exact algorithms; Section 5.1 for parameter selection; Appendix B Tables 4-6 for concrete parameters and gadget configurations; Appendix C for noise analysis
- Existing codebase -- all primitive modules read: query_comp.py, resp_comp.py, gates.py, modswitch.py, ring_ops.py, ring_switch.py, rlwe.py, params.py, ciphertext.py, protocols.py, sampling.py, __init__.py
- Existing test suite -- 318 tests passing in 0.38s across all primitive modules
- Phase 8 CONTEXT.md -- locked decisions and discretion areas (updated 2026-03-10)
- Phase 7 RESEARCH.md -- prior research findings, validated patterns

### Secondary (MEDIUM confidence)
- VIA paper Section 5.1 parameter selection -- specific moduli values may need adjustment for toy preset (paper targets 110-bit security, toy targets correctness only)
- VIA paper Appendix C noise formulas -- noise budget estimates for pipeline stages

### Tertiary (LOW confidence)
- Toy parameter moduli values -- need empirical validation via measure_noise during implementation; the recommended values (q1=2^32 etc.) are educated estimates based on Phase 7 test parameters and noise analysis, but have not been tested through the full 7-step pipeline

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH -- all building blocks exist and are tested (318 tests, 0.38s)
- Architecture: HIGH -- paper Figures 4/8 are explicit, CONTEXT.md locks API shape and plan split
- Pitfalls: HIGH -- identified from reading paper noise analysis, existing code patterns, and Phase 7 research
- Parameter presets: MEDIUM (realistic) / LOW (toy) -- realistic values come directly from paper; toy values are estimates needing empirical validation
- Protocol flow: HIGH -- paper Figure 8 specifies exact 7-step VIA-C answer algorithm

**Research date:** 2026-03-10
**Valid until:** 2026-04-10 (stable -- paper algorithms don't change, primitive codebase frozen through Phases 1-7)
