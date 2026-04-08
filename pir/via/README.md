# pir.via -- VIA Protocol Implementation

VIA PIR protocol: per-query key generation, direct RGSW query construction, and
asymmetric-moduli answer recovery; server-side database encoding and 6-step answer
pipeline. Includes parameter presets and communication size computation functions.

## Key Differences from VIA-C

1. **No offline communication** -- `setup()` returns `VIAPublicParams` with no key material; public params size = 0 B. All cryptographic keys are generated fresh per-query and sent as part of the query itself.
2. **Direct RGSW queries** -- query carries full RGSW ciphertexts (`c_ctrl`, `c_sel`) and an RLWE `c_rot`, not compressed LWE ciphertexts. No query decompression needed on the server.
3. **6-step pipeline vs 7-step** -- eliminates query decompression and controlled rotation steps; adds per-column `RingSwitch` before `CMux`.
4. **Ring switch before CMux** -- `RingSwitch` applied to all J columns before `CMux`, so `CMux` operates in the small ring R\_{n2,q2} directly (SEC: VIA Figure 4).

## Client

```python
class Client:
    def __init__(self, params: PIRParams, num_rows: int, num_cols: int) -> None: ...
    def setup(self, sampler: DeterministicSampler) -> VIAPublicParams: ...
    def query(self, index: int, sampler: DeterministicSampler) -> VIAQuery: ...
    def recover(self, answer: VIAAnswer) -> list[int]: ...
```

- **`__init__`** -- Store scheme parameters and database layout. No keys are generated yet.
- **`setup`** -- Package parameters and layout as `VIAPublicParams`. No keys generated, no offline communication (SEC: VIA Figure 4).
- **`query`** -- Generate fresh S1 and S2 secret keys, build ring-switching key, encrypt index as direct RGSW ciphertexts.
- **`recover`** -- Decrypt the server's `VIAAnswer` using asymmetric-moduli decryption (mask at q3, body at q4) and extract the plaintext record coefficients mod p.

## Server

```python
class Server:
    def __init__(self, database: list[list[int]], public_params: VIAPublicParams) -> None: ...
    def answer(self, query: VIAQuery) -> VIAAnswer: ...
```

- **`__init__`** -- Encode the database into an I x J matrix of ring elements via `setup_db`.
- **`answer`** -- Execute the 6-step pipeline: DMux, FirstDim, ModSwitch, RingSwitch x J, CMux, FinalModSwitch (SEC: VIA Figure 4).

## Parameter Presets

**Variable definitions:**

| Variable | Meaning |
|----------|---------|
| n1 | Large ring dimension (RLWE ring degree) |
| n2 | Small ring dimension (compressed answer ring degree) |
| q1..q4 | Moduli chain (strictly decreasing); each modulus switch reduces noise |
| p | Plaintext modulus |
| I, J | Database layout: I rows x J columns |
| gadget\_base\_rsk, gadget\_depth\_rsk | Ring-switching key gadget parameters |
| security\_param | Security parameter in bits (0 = no security claim) |

**Preset values:**

| Parameter | `TOY_PARAMS` | `REALISTIC_PARAMS` |
|-----------|------------|-------------------|
| n1 | 128 | 2048 |
| n2 | 32 | 512 |
| q1 | 2^40 | ~2^57 (268369921 * 536608769) |
| q2 | 2^32 | ~2^35 (34359214081) |
| q3 | 2^24 | ~2^31 (2147352577) |
| q4 | 2^16 | 2^15 (32768) |
| p | 256 | 256 |
| I | 2 | 256 |
| J | 2 | 8192 |
| gadget\_base\_rsk | 4 | 24 |
| gadget\_depth\_rsk | 16 | 4 |
| security\_param | 0 | 128 |

Values from `pir/via/params.py` (SEC: VIA Appendix B, C++ core.hpp non-C-suffixed constants).

## Usage Example

```python
from pir.primitives.sampling import DeterministicSampler
from pir.via import (
    Client, Server,
    TOY_PARAMS, TOY_I, TOY_J,
)

params = TOY_PARAMS
d = params.n1 // params.n2  # 4 records packed per cell
N = TOY_I * TOY_J * d       # 16 total records
database = [[i % params.p] * params.n2 for i in range(N)]

# Setup: client packages params (no keys -- zero offline communication)
client = Client(params, TOY_I, TOY_J)
pp = client.setup(DeterministicSampler(b"setup"))  # pp carries 0 B of key material
server = Server(database, pp)

# Query -> Answer -> Recover
query = client.query(0, DeterministicSampler(b"query"))
answer = server.answer(query)
record = client.recover(answer)
# record == [0] * 32 (first database record, n2 coefficients mod p)
```

See `pir/via/demo.py` for a runnable version with timing and sizes.

## Communication Sizes

Three functions compute wire sizes in bits with component breakdowns:

- **`query_size_bits(params, num_rows, num_cols)`** -- direct RGSW query (c\_ctrl, c\_sel, c\_rot, ring\_switch\_key)
- **`answer_size_bits(params)`** -- asymmetric answer (mask at q3, body at q4)
- **`public_param_size_bits(params)`** -- always 0; VIA eliminates offline communication

```python
from pir.via import TOY_PARAMS, TOY_I, TOY_J
from pir.via.sizes import query_size_bits, answer_size_bits, public_param_size_bits

q = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
a = answer_size_bits(TOY_PARAMS)
pp = public_param_size_bits(TOY_PARAMS)
print(f"Query: {q['total_bytes']} bytes, Answer: {a['total_bytes']} bytes")
print(f"Offline comm: {pp['total_bytes']} bytes")  # 0 -- VIA eliminates offline setup
```

## Supporting Types

- **`Client`** -- VIA PIR client; generates per-query keys, constructs RGSW queries, recovers plaintext. Satisfies `PIRClient` via structural typing.
- **`Server`** -- VIA PIR server; encodes database and runs 6-step answer pipeline. Satisfies `PIRServer` via structural typing.
- **`VIAPublicParams`** -- frozen dataclass bundling scheme parameters and database layout (I x J). Contains no key material.
- **`VIAQuery`** -- frozen dataclass holding `c_rot` (RLWE), `c_ctrl` (list of RGSW), `c_sel` (list of RGSW), and `ring_switch_key` (list of RLev). Satisfies `PIRQuery` via structural typing.
- **`VIAAnswer`** -- frozen dataclass wrapping a `ModSwitchedCiphertext` (mask at q3, body at q4). Satisfies `PIRAnswer` via structural typing.
- **`TOY_PARAMS`** -- `PIRParams` preset for fast tests (n1=128, n2=32, p=256, security\_param=0).
- **`REALISTIC_PARAMS`** -- `PIRParams` preset from paper Appendix B (n1=2048, n2=512, p=256, security\_param=128).
- **`TOY_I`**, **`TOY_J`** -- database layout for toy preset (2 x 2).
- **`REALISTIC_I`**, **`REALISTIC_J`** -- database layout for realistic preset (256 x 8192).
- **`create_params(preset, **overrides)`** -- factory returning `PIRParams` from a named preset (`"toy"` or `"realistic"`) with optional field overrides.
- **`setup_db(database, num_rows, num_cols, n1, n2, p)`** -- encode a flat record list into an I x J matrix of R\_{n1,p} ring elements.
