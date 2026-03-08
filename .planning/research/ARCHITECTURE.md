# Architecture Patterns

**Domain:** Lattice-based PIR reference specification (VIA-C protocol)
**Researched:** 2026-03-08
**Overall confidence:** HIGH (based on VIA paper, VIA C++ reference impl, Respire Rust impl, rms24-plinko-spec patterns)

## Recommended Architecture

The spec follows a strict five-layer hierarchy where each layer depends only on layers below it. This mirrors the mathematical dependency structure of the VIA-C protocol itself.

```
Layer 5: pir/protocols.py + pir/viac/          (PIR protocol + scheme)
Layer 4: pir/primitives/compression.py          (Query/Response compression)
Layer 3: pir/primitives/homomorphic.py          (CMux, DMux, CRot)
Layer 2: pir/primitives/encryption.py + types/  (RLWE, RLev, RGSW, gadget, modswitch, ring ops)
Layer 1: pir/primitives/ring.py                 (Polynomial ring R_{n,q})
```

### Module Hierarchy

```
pir/
  __init__.py
  protocols.py                    # Protocol interfaces (PIRClient, PIRServer, PIRParams)
  primitives/
    __init__.py
    ring.py                       # R_{n,q} polynomial ring: add, mul, mod reduce, negacyclic
    gadget.py                     # Approximate gadget decomposition: Decomp(M) for base B, depth l
    encryption.py                 # RLWE KeyGen/Ecd/Enc/Dec, LWE encrypt
    ciphertext_types.py           # RLev, RGSW, MLWE, RingSwitchingKey dataclasses
    ciphertext_ops.py             # Gadget product, external product, key switching, sample extraction
    modswitch.py                  # Modulus switching between q1 -> q2
    ring_ops.py                   # Ring embedding (iota), projection (pi), ring switching
    mlwe.py                       # MLWE encryption, MLWE-to-MLWE conv, LWE-to-RLWE conversion
    homomorphic.py                # CMux, DMux, 1-of-2^m CMux (Alg 1), 1-to-2^m DMux (Alg 2)
    crot.py                       # CRot (controlled rotation), RLWE-to-RGSW conversion
    compression.py                # QueryCompSetup/Comp/Decomp, RespCompSetup/Comp/Recover
  viac/
    __init__.py                   # PIRModule: Client, Server, create_params
    params.py                     # PIRParams: n1, n2, moduli chain, gadget bases, I, J
    messages.py                   # Query (LWE ciphertexts), Answer (compressed RLWE), PublicParams
    client.py                     # Setup, Query, Recover
    server.py                     # SetupDB, Answer (the 7-step pipeline)
tests/
  test_ring.py
  test_gadget.py
  test_encryption.py
  test_ciphertext_ops.py
  test_modswitch.py
  test_ring_ops.py
  test_mlwe.py
  test_homomorphic.py
  test_crot.py
  test_compression.py
  test_viac_correctness.py        # End-to-end roundtrip
  test_vectors.py                 # Deterministic test vectors with fixed seeds
  helpers.py                      # Shared test utilities
demo.py                           # End-to-end usage example
```

### Why This Structure (Not Alternatives)

**Alternative considered: flat modules (one file per concept, like the C++ ref).** The VIA C++ implementation puts everything in `functions.cpp`/`functions.hpp` with `FHE_LWE` as a monolithic class. This works for a performance implementation but fails for a reference spec because: (a) you cannot test gadget decomposition independently from encryption, (b) there is no separation between what is VIA-specific and what is reusable lattice cryptography, (c) the C++ code duplicates functions for every modulus (`CMuxQ1`, `CMuxQ2`, `CMuxQ2Deg1` -- three copies of the same algorithm). The Python spec must be parameterized.

**Alternative considered: Respire-style deep type hierarchy.** Respire has 12 math modules (`int_mod`, `int_mod_crt`, `int_mod_cyclo`, `int_mod_cyclo_crt`, `int_mod_cyclo_crt_eval`, `int_mod_cyclo_eval`, `int_mod_poly`...) because Rust needs distinct types for each representation (coefficient vs NTT vs CRT). Python does not need this -- a single `PolynomialRing` class with a modulus parameter suffices because we skip NTT and CRT (reference implementation uses schoolbook multiplication).

**Chosen approach: layered primitives matching the paper's building blocks.** Each module in `primitives/` corresponds to a named concept in Sections 2-4 of the VIA paper. This makes it trivial to cross-reference the code against the paper.

### Component Boundaries

| Component | Responsibility | Depends On | Produces |
|-----------|---------------|------------|----------|
| `ring.py` | Polynomial arithmetic in R_{n,q} = Z_q[X]/(X^n+1) | None (or galois) | `Polynomial` values |
| `gadget.py` | Approximate gadget decomposition Decomp(M) | `ring.py` | Tuples of polynomials |
| `encryption.py` | RLWE KeyGen, Ecd (Delta scaling), Enc, Dec; LWE encrypt | `ring.py` | RLWE/LWE ciphertexts |
| `ciphertext_types.py` | Dataclasses: RLevCiphertext, RGSWCiphertext, MLWECiphertext, RingSwitchingKey | `ring.py` (for type hints) | Type definitions |
| `ciphertext_ops.py` | Gadget product, external product, key switching, sample extraction | `ring.py`, `gadget.py`, `ciphertext_types.py` | RLWE ciphertexts |
| `modswitch.py` | ModSwitch_{q2,q3}(c) = (round(q2*A/q1), round(q3*B/q1)) | `ring.py` | Rescaled ciphertexts |
| `ring_ops.py` | Ring embedding iota, projection pi, RingSwitch using RSK | `ring.py`, `gadget.py`, `ciphertext_types.py` | Smaller-ring RLWE |
| `mlwe.py` | MLWE encrypt, RLWE-to-MLWE extraction, MLWE-to-RLWE insertion, MLWE-to-MLWE conv, LWE-to-RLWE | `ring.py`, `ciphertext_types.py`, `ciphertext_ops.py` | MLWE/RLWE ciphertexts |
| `homomorphic.py` | CMux gate, DMux gate, 1-of-2^m CMux (Alg 1), 1-to-2^m DMux (Alg 2) | `ciphertext_ops.py` (external product) | RLWE ciphertexts |
| `crot.py` | CRot (controlled rotation), RLWE-to-RGSW conversion | `homomorphic.py` (CMux), `ciphertext_ops.py` (gadget product) | Rotated RLWE |
| `compression.py` | QueryCompSetup/Comp/Decomp (Fig 6), RespCompSetup/Comp/Recover (Fig 7) | `mlwe.py`, `ring_ops.py`, `modswitch.py`, `crot.py` | Compressed queries/answers |
| `viac/params.py` | Parameter configuration: n1, n2, q1-q4, p, gadget bases, I, J dimensions | None | PIRParams dataclass |
| `viac/client.py` | Setup (key generation), Query (QueryComp), Recover (RespCompRecover) | `encryption.py`, `compression.py`, `viac/params.py` | Keys, queries, plaintext |
| `viac/server.py` | SetupDB, Answer (7-step pipeline: QueryDecomp -> DMux -> ModSwitch -> FirstDim -> CMux -> CRot -> RespComp) | All primitives, `viac/params.py` | Encoded DB, compressed answer |

### Data Flow

The VIA-C protocol has two data flows: an offline setup flow and an online query flow. Both are depicted below with the exact ciphertext types at each stage.

**Offline Setup (Client -> Server):**

```
Client.Setup():
  s <- Z_{q1}^{n1}              # LWE secret key
  S1 <- chi_{S,1} in R_{n1,q1}  # RLWE secret key for large ring
  S2 <- chi_{S,2} in R_{n2,q3}  # RLWE secret key for small ring

  pp_qck = QueryCompSetup(s, S1):
    c_toRLWE = LWE-to-RLWE conversion key (2 log n1 MLWE key-switching keys)
    c_toRGSW = RLev_{S1}(S1^2)  # For RLWE-to-RGSW conversion

  pp_rck = RespCompSetup(S1, S2):
    rsk = RingSwitchingKey from S1 to S2 (RLev samples in R_{n1,q3})

  pp = (pp_qck, pp_rck)  -- sent to server offline
  qk = (s, S1, S2)       -- kept by client
```

**Online Query (Client -> Server -> Client):**

```
Client.Query(idx):
  Decompose idx -> (alpha, beta, gamma) in [I] x [J] x [n1/n2]
  qu = QueryComp(s, b_ctrl=bits(alpha), b_sel=bits(beta), b_rot=bits(gamma))
     = O(log N) LWE ciphertexts in Z_{q1}  -- SENT TO SERVER

Server.Answer(pp, db, qu):
  Step 1 - QueryDecomp(pp_qck, qu):
    For each LWE ciphertext in qu:
      c' = LWEtoRLWE(c, c_toRLWE)         # LWE -> RLWE_{S1} over R_{n1,q1}
      c'' = RLWEtoRGSW(c', c_toRGSW)      # RLWE -> RGSW_{S1} over R_{n1,q1}
    Produces: C_ctrl (log I RGSW), C_sel (log J RGSW), C_rot (log(n1/n2) RGSW)
    ModSwitch C_sel, C_rot from q1 to q2   # Needed for steps 5-6

  Step 2 - DMux(C_ctrl, Enc(floor(q1/p))):
    1-to-2^(log I) DMux using C_ctrl bits
    Produces: I RLWE ciphertexts c_i^(0) over R_{n1,q1}
    c_i^(0) encrypts floor(q1/p) at position alpha, 0 elsewhere

  Step 3 - ModSwitch(c_i^(0)):
    For each i in [I]: c_i^(1) = ModSwitch_{q2,q2}(c_i^(0))
    Ciphertexts now over R_{n1,q2}

  Step 4 - FirstDim:
    For each j in [J]: c_j^(2) = sum_{i in [I]} c_i^(1) * db[i,j]
    Plaintext-ciphertext multiplication + summation
    Produces: J RLWE ciphertexts over R_{n1,q2}

  Step 5 - CMux(C_sel, {c_j^(2)}):
    1-of-2^(log J) CMux using C_sel bits
    Selects column beta
    Produces: 1 RLWE ciphertext c^(3) over R_{n1,q2}

  Step 6 - CRot(C_rot, c^(3)):
    Controlled rotation by gamma using log(n1/n2) RGSW rotation bits
    Produces: 1 RLWE ciphertext c^(4) over R_{n1,q2}

  Step 7 - RespComp(pp_rck, c^(4)):
    c' = ModSwitch_{q3,q3}(c^(4))          # R_{n1,q2} -> R_{n1,q3}
    (A,B) = RingSwitch(c', rsk)            # R_{n1,q3} -> R_{n2,q3}
    ans = (A, floor(q4*B/q3))              # Final modulus switch for small answer
    -- SENT TO CLIENT (2 polynomials in R_{n2,q3}/R_{n2,q4})

Client.Recover(qk, ans):
  d = RespCompRecover(S2, ans)
    = floor(p * (B' - floor(q4*A'*S2/q3)) / q4)
  -- Returns plaintext polynomial in R_{n2,p}
```

### Ciphertext Type Transitions Through the Pipeline

This is critical for getting the implementation right. Each step changes the ring, modulus, or ciphertext type.

```
LWE_{s}(mu) over Z_{q1}^{n1}
  |-- LWEtoRLWE -->  RLWE_{S1}(mu) over R_{n1,q1}
  |-- RLWEtoRGSW --> RGSW_{S1}(mu) over R_{n1,q1}   [for ctrl bits]
  |-- ModSwitch -->  RGSW_{S1}(mu) over R_{n1,q2}   [for sel/rot bits]

DMux input:   RGSW_{S1}(b) over R_{n1,q1},  RLWE_{S1}(M) over R_{n1,q1}
DMux output:  RLWE_{S1}(M) over R_{n1,q1}   [I copies]

ModSwitch:    RLWE_{S1} over R_{n1,q1} --> RLWE_{S1} over R_{n1,q2}

FirstDim:     RLWE_{S1} over R_{n1,q2} (plaintext-ciphertext multiply with db in R_{n1,p})

CMux input:   RGSW_{S1}(b) over R_{n1,q2},  RLWE_{S1}(M) over R_{n1,q2}
CMux output:  RLWE_{S1}(M) over R_{n1,q2}

CRot input:   RGSW_{S1}(gamma_i) over R_{n1,q2},  RLWE_{S1}(M) over R_{n1,q2}
CRot output:  RLWE_{S1}(M * X^{-gamma}) over R_{n1,q2}

RespComp:     RLWE_{S1} over R_{n1,q2}
  --> ModSwitch --> RLWE_{S1} over R_{n1,q3}
  --> RingSwitch --> RLWE_{S2} over R_{n2,q3}
  --> ModSwitch --> (A in R_{n2,q3}, B' in R_{n2,q4})
```

## Patterns to Follow

### Pattern 1: Protocol Interfaces at Every Abstraction Level

**What:** Use `typing.Protocol` for structural subtyping at every layer boundary -- not just PIR-level but also ring, encryption, and ciphertext operations.

**When:** Every component that could have alternative implementations (e.g., galois-backed ring vs pure-Python ring, or schoolbook multiplication vs NTT).

**Why:** This is the rms24-plinko-spec pattern. It enables drop-in replacement of any layer without changing code above it.

**Example:**
```python
from typing import Protocol

class Ring(Protocol):
    """Polynomial ring R_{n,q} = Z_q[X]/(X^n + 1)."""

    @property
    def degree(self) -> int: ...

    @property
    def modulus(self) -> int: ...

    def zero(self) -> "RingElement": ...
    def one(self) -> "RingElement": ...
    def from_coeffs(self, coeffs: list[int]) -> "RingElement": ...
    def random(self) -> "RingElement": ...

class RingElement(Protocol):
    """Element of a polynomial ring."""

    def __add__(self, other: "RingElement") -> "RingElement": ...
    def __sub__(self, other: "RingElement") -> "RingElement": ...
    def __mul__(self, other: "RingElement") -> "RingElement": ...
    def __neg__(self) -> "RingElement": ...
    def coeffs(self) -> list[int]: ...
    def scalar_mul(self, scalar: int) -> "RingElement": ...
```

### Pattern 2: Parameterized Operations Over Any Ring/Modulus

**What:** Every cryptographic operation takes its ring parameters explicitly rather than using module-level globals.

**When:** Always. The C++ reference uses compile-time constants (`MODULUS_Q1`, `DEGREE1`) and duplicates every function for each modulus (`CMuxQ1`, `CMuxQ2`, `CMuxQ2Deg1`). The Python spec must avoid this.

**Why:** VIA-C uses 5+ different moduli and 2 ring degrees. A single `cmux(C, c0, c1, ring)` function works for all of them.

**Example:**
```python
def cmux(
    C: RGSWCiphertext,    # RGSW(b) for b in {0,1}
    c0: RLWECiphertext,   # RLWE(M0)
    c1: RLWECiphertext,   # RLWE(M1)
) -> RLWECiphertext:
    """CMux(C, c0, c1) = c0 + C boxproduct (c1 - c0) = RLWE(M_b)."""
    diff = c1 - c0
    return c0 + external_product(C, diff)
```

### Pattern 3: Immutable Ciphertext Types as Dataclasses

**What:** Ciphertexts are frozen dataclasses carrying their ring metadata. Operations return new instances.

**When:** All ciphertext types (RLWE, RLev, RGSW, LWE, MLWE).

**Why:** Reference implementation prioritizes clarity over performance. Immutable types prevent mutation bugs that plagued the C++ implementation (which reuses buffer allocations extensively). Carrying ring metadata prevents mismatched-ring bugs.

**Example:**
```python
from dataclasses import dataclass

@dataclass(frozen=True)
class RLWECiphertext:
    """RLWE ciphertext (A, B) where B = A*S + E + M."""
    a: RingElement    # mask polynomial
    b: RingElement    # value polynomial
    # Ring info carried implicitly via RingElement
```

### Pattern 4: Composition Over Method Accumulation

**What:** Complex operations (like the 7-step Answer pipeline) are composed from named primitive calls, not built as monolithic methods.

**When:** Server.Answer, Client.Setup, QueryDecomp.

**Why:** The VIA C++ server's `Answer()` method is 250+ lines of interleaved NTT/CRT/modswitch operations that are impossible to unit test individually. The Python spec should read like the paper's Figure 8.

**Example:**
```python
def answer(self, pp, db, qu):
    C_ctrl, C_sel, C_rot = query_decomp(pp.pp_qck, qu)
    c_rows = dmux_1_to_2m(C_ctrl, self._enc_floor_q_p)
    c_rows = [mod_switch(c, self.q2, self.q2) for c in c_rows]
    c_cols = [first_dim(c_rows, db, j) for j in range(self.J)]
    c_sel = cmux_1_of_2m(C_sel, c_cols)
    c_rot = crot(C_rot, c_sel)
    ans = resp_comp(pp.pp_rck, c_rot)
    return ans
```

## Anti-Patterns to Avoid

### Anti-Pattern 1: Modulus-Specialized Function Copies

**What:** Creating separate functions for each modulus/degree combination (e.g., `encrypt_q1`, `encrypt_q2`, `cmux_q1`, `cmux_q2_deg1`).

**Why bad:** The C++ reference has 3 copies of CMux, 2 copies of DMux, 2 copies of external product. This triples the code surface and makes it impossible to verify that the algorithm is the same across variants.

**Instead:** One parameterized function. The ring/modulus is part of the ciphertext or passed as a parameter.

### Anti-Pattern 2: In-Place Mutation of Ciphertexts

**What:** Mutating ciphertext buffers to avoid allocation (e.g., `add_I_Deg1` for in-place addition).

**Why bad:** The C++ reference reuses `SecondDimVec[0]` as both input and output throughout the pipeline, making data flow extremely hard to follow. In a reference spec, correctness and clarity dominate.

**Instead:** Functional style -- every operation returns a new ciphertext. Memory is cheap for a reference implementation.

### Anti-Pattern 3: Coupling Ring Representation to Encryption

**What:** Baking NTT/CRT representation choices into the ciphertext types (e.g., `RlweSampleQ1` storing `rlweMask1`/`rlweMask2` for CRT residues).

**Why bad:** The C++ reference stores CRT components separately (`rlweMask1` for mod q1_1, `rlweMask2` for mod q1_2) which forces all downstream code to do CRT reconstruction. This is a performance optimization that obscures the mathematical structure.

**Instead:** Store single polynomial coefficients in Z_q. The ring element handles modular arithmetic internally. CRT is invisible to ciphertext consumers.

### Anti-Pattern 4: Global Mutable State for Random Number Generation

**What:** Module-level RNG state shared across all operations (as in the C++ ref's global `gen` and distribution objects).

**Why bad:** Makes deterministic testing impossible without global state manipulation. Makes it unclear what randomness each operation needs.

**Instead:** Pass an RNG or seed explicitly where randomness is needed (encryption, key generation). Use `secrets` module for cryptographic randomness by default, with a `seed` parameter for deterministic test vectors.

## Reusability Analysis: Shared vs Scheme-Specific

A key architectural decision is which components are reusable across VIA, VIA-C, and Respire versus VIA-C specific.

### Shared Across All Lattice PIR Schemes

These components are pure lattice cryptography with no PIR-specific logic:

| Component | Why Shared |
|-----------|-----------|
| `ring.py` | R_{n,q} arithmetic is universal |
| `gadget.py` | Gadget decomposition is used by all RLWE-based schemes |
| `encryption.py` | RLWE KeyGen/Enc/Dec is shared |
| `ciphertext_types.py` | RLev, RGSW, RLWE are shared types |
| `ciphertext_ops.py` | Gadget product, external product, key switching are shared |
| `modswitch.py` | Modulus switching is used by VIA, VIA-C, Respire |
| `ring_ops.py` | Ring embedding/projection/switching from Respire, used by VIA-C |

### Shared Between VIA and VIA-C (Not Respire)

| Component | Why Shared |
|-----------|-----------|
| `homomorphic.py` (CMux, DMux, 1-of-2^m, 1-to-2^m) | VIA's core DMux-CMux structure, also used by VIA-C |
| `crot.py` (CRot, RLWE-to-RGSW) | Used by both VIA and VIA-C for rotation |
| Database encoding (SetupDB with iota embedding) | Same I x J matrix structure |
| Answer steps 2-6 (DMux -> ModSwitch -> FirstDim -> CMux -> CRot) | Identical core pipeline |

### VIA-C Specific

| Component | Why VIA-C Only |
|-----------|---------------|
| `mlwe.py` (MLWE types, LWE-to-RLWE conversion) | VIA-C's query compression relies on this novel conversion |
| `compression.py` (QueryCompSetup/Comp/Decomp) | VIA-C adds query compression (VIA sends RGSW directly) |
| `compression.py` (RespCompSetup/Comp/Recover) | VIA-C adds response compression (VIA uses direct ring switch) |
| RLWE-to-RGSW via gadget product with RLev(S^2) | VIA-C's specific conversion technique |

### Implications for Module Placement

Place shared components in `pir/primitives/`. Place VIA-C protocol logic in `pir/viac/`. Query and response compression live in `primitives/compression.py` because their algorithms (LWE-to-RLWE, ring switching) are reusable building blocks, even though only VIA-C currently uses them. If VIA is added later, it would reuse everything in `primitives/` except `compression.py` and `mlwe.py`.

## Suggested Build Order

The dependency graph dictates build order. Each phase should result in a testable, self-contained layer.

### Phase 1: Ring Foundation
**Build:** `ring.py`, `gadget.py`
**Test:** Polynomial arithmetic (add, mul, negacyclic reduction), gadget decomposition roundtrip
**Rationale:** Everything depends on polynomial rings. Must be correct before anything above can work. Gadget decomposition is the second most fundamental operation.

### Phase 2: Basic Encryption
**Build:** `ciphertext_types.py`, `encryption.py`, `ciphertext_ops.py`
**Test:** RLWE encrypt/decrypt roundtrip, RLev/RGSW construction, gadget product correctness, external product correctness, key switching
**Rationale:** Encryption is the next dependency. External product is needed by CMux/DMux. All ciphertext types must exist before operations on them.

### Phase 3: Ring and Modulus Operations
**Build:** `modswitch.py`, `ring_ops.py`
**Test:** Modulus switching preserves message (with rounding noise), ring embedding/projection roundtrip, ring switching correctness
**Rationale:** These are needed by both the answer pipeline (modswitch between steps) and response compression (ring switching).

### Phase 4: Homomorphic Gates
**Build:** `homomorphic.py` (CMux, DMux, 1-of-2^m CMux, 1-to-2^m DMux)
**Test:** CMux selects correct input, DMux distributes correctly, multi-level CMux/DMux with binary tree
**Rationale:** The DMux-CMux structure is the core of VIA/VIA-C. Must work before building the protocol.

### Phase 5: Advanced Ciphertext Operations
**Build:** `mlwe.py` (MLWE types, MLWE-to-MLWE conversion, LWE-to-RLWE), `crot.py` (RLWE-to-RGSW, CRot)
**Test:** LWE-to-RLWE conversion correctness, RLWE-to-RGSW via gadget product with RLev(S^2), CRot rotates by correct amount
**Rationale:** These are the novel VIA-C building blocks. LWE-to-RLWE is the most complex primitive (iterative MLWE-to-MLWE with 2 log n key-switching steps). CRot depends on CMux.

### Phase 6: Compression
**Build:** `compression.py` (QueryCompSetup/Comp/Decomp, RespCompSetup/Comp/Recover)
**Test:** Query compression roundtrip (compress then decompress recovers RGSW), response compression roundtrip
**Rationale:** Compression is the outermost primitive layer. It composes LWE-to-RLWE, RLWE-to-RGSW, ring switching, and modulus switching.

### Phase 7: Protocol Integration
**Build:** `protocols.py`, `viac/params.py`, `viac/messages.py`, `viac/client.py`, `viac/server.py`
**Test:** End-to-end Setup -> Query -> Answer -> Recover returns correct record
**Rationale:** The protocol layer composes all primitives. Parameters must be chosen carefully for correctness (moduli chain, gadget bases). The server's Answer method is a direct composition of phases 2-6.

### Phase 8: Test Vectors and Demo
**Build:** Deterministic test vectors with fixed seeds, demo script, parameter presets
**Test:** Cross-check against C++ reference implementation outputs
**Rationale:** Final validation. Test vectors enable external implementations to verify correctness.

### Dependency Graph (Critical Path)

```
ring.py
  |
  +-- gadget.py
  |     |
  |     +-- ciphertext_ops.py --------+
  |           |                       |
  +-- encryption.py                   |
  |     |                             |
  +-- ciphertext_types.py             |
        |                             |
        +-- modswitch.py              |
        |                             |
        +-- ring_ops.py               |
        |     |                       |
        |     +-- mlwe.py <-----------+  (uses key switching from ciphertext_ops)
        |           |
        +-- homomorphic.py <----------+  (uses external product from ciphertext_ops)
              |           |
              +-- crot.py (uses CMux from homomorphic, gadget product from ciphertext_ops)
                    |
                    +-- compression.py (uses mlwe, crot, ring_ops, modswitch)
                          |
                          +-- viac/ (uses all primitives)
```

## Protocol Interface Design

Following the rms24-plinko-spec pattern, `protocols.py` defines the structural interfaces. However, VIA-C has a fundamentally different model than rms24 (no client-dependent preprocessing, no hints, no streaming). The protocol interfaces must reflect VIA-C's offline/online model.

```python
class PIRClient(Protocol):
    """VIA-C PIR client."""

    def setup(self) -> tuple["PublicParams", "QueryKey"]:
        """Generate keys and public parameters (offline)."""
        ...

    def query(self, qk: "QueryKey", idx: int) -> tuple["Query", "ClientState"]:
        """Compress index into LWE query (online)."""
        ...

    def recover(self, qk: "QueryKey", ans: "Answer", st: "ClientState") -> bytes:
        """Decrypt compressed answer to plaintext record (online)."""
        ...


class PIRServer(Protocol):
    """VIA-C PIR server."""

    def setup_db(self, data: list[bytes]) -> "Database":
        """Encode database as I x J matrix over R_{n1,p}."""
        ...

    def answer(self, pp: "PublicParams", db: "Database", qu: "Query") -> "Answer":
        """Process query through 7-step pipeline (online)."""
        ...
```

Note the differences from rms24's `PIRClient`:
- No `generate_hints` / `replenish_hints` / `update_hints` (VIA-C has no hints)
- `setup` returns `PublicParams` sent to server offline (VIA-C has offline communication)
- `query` returns `ClientState` needed for `recover` (stores secret key info)
- `recover` replaces `extract` (different name reflects different operation)

## Scalability Considerations

| Concern | Reference Spec (small params) | Real Parameters (paper's Table 5) | Notes |
|---------|-------------------------------|-----------------------------------|-------|
| Ring multiplication | O(n^2) schoolbook | O(n^2) -- intentionally slow | NTT would be O(n log n) but is out of scope |
| Modulus size | Python arbitrary precision int | Same -- no overflow concern | Python ints are unbounded; no CRT needed |
| Database encoding | Minutes for small DB | Hours for large DB | Reference spec targets small demos |
| Memory | Polynomial coefficients as Python lists | Same pattern, more elements | n1=2048 polynomials with 75-bit coefficients fit in memory |
| Gadget decomposition | Signed balanced, arbitrary base | Same | No SIMD, no bit-packing optimizations |

## Sources

- VIA paper (Liu, Wang, Zhang 2025): `refs/2025-2074-3.pdf` -- Sections 2-4, Figures 4, 6, 7, 8
- VIA C++ reference: `refs/VIA/src/` -- `core.hpp` (parameters), `FHE_LWE.hpp` (encryption), `VIA_CClient.hpp` (client), `VIA_CServer.hpp` (server answer pipeline), `functions.hpp` (ring operations)
- Respire Rust implementation: `refs/respire/src/` -- `math/` (ring hierarchy), `pir/pir.rs` (PIR trait), `pir/respire.rs` (implementation)
- rms24-plinko-spec: `refs/rms24-plinko-spec/pir/` -- `protocols.py` (Protocol pattern), `rms24/client.py` (implementation pattern), `rms24/params.py` (params pattern)
