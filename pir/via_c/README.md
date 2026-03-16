# pir.via\_c -- VIA-C Protocol Implementation

VIA-C PIR protocol: client-side key generation, query compression, and record
recovery; server-side database encoding and 7-step answer pipeline. Includes
parameter presets and communication size computation functions.

## Client

```python
class Client:
    def __init__(self, params: PIRParams) -> None: ...
    def setup(self, sampler: DeterministicSampler, num_rows: int, num_cols: int,
              ck_base: int, ck_depth: int) -> PublicParams: ...
    def query(self, index: int, sampler: DeterministicSampler) -> CompressedQuery: ...
    def recover(self, answer: CompressedAnswer) -> list[int]: ...
```

- **`__init__`** -- Store scheme parameters. No keys are generated yet.
- **`setup`** -- Generate secret keys S1 (large ring) and S2 (small ring), build query compression and ring-switching keys. Returns `PublicParams` for the server.
- **`query`** -- Decompose a flat database index into (alpha, beta, gamma) bits and encrypt as compressed LWE ciphertexts.
- **`recover`** -- Decrypt the server's `CompressedAnswer` using S2 and extract the plaintext record coefficients mod p.

## Server

```python
class Server:
    def __init__(self, database: list[list[int]], public_params: PublicParams) -> None: ...
    def answer(self, query: CompressedQuery) -> CompressedAnswer: ...
```

- **`__init__`** -- Encode the database into an I x J matrix of ring elements via `setup_db`.
- **`answer`** -- Execute the 7-step pipeline: QueryDecomp, DMux, ModSwitch, FirstDim, CMux, CRot, RespComp.

## Parameter Presets

**Variable definitions:**

| Variable | Meaning |
|----------|---------|
| n1 | Large ring dimension (RLWE ring degree) |
| n2 | Small ring dimension (compressed answer ring degree) |
| q1..q4 | Moduli chain (strictly decreasing); each modulus switch reduces noise |
| p | Plaintext modulus |
| I, J | Database layout: I rows x J columns |
| CK\_BASE, CK\_DEPTH | Conversion key gadget parameters for RLWE-to-RGSW |
| security\_param | Security parameter in bits (0 = no security claim) |

**Preset values:**

| Parameter | `TOY_PARAMS` | `REALISTIC_PARAMS` |
|-----------|------------|-------------------|
| n1 | 64 | 2048 |
| n2 | 16 | 512 |
| q1 | 2^40 | ~2^75 (two NTT-friendly primes) |
| q2 | 2^32 | ~2^34 |
| q3 | 2^16 | ~2^23 |
| q4 | 2^12 | 2^12 |
| p | 16 | 16 |
| I | 2 | 2048 |
| J | 2 | 16384 |
| CK\_BASE | 2 | 18 |
| CK\_DEPTH | 40 | 18 |
| security\_param | 0 | 128 |

## Usage Example

```python
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client, Server,
    TOY_PARAMS, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH,
)

params = TOY_PARAMS
d = params.n1 // params.n2  # 4 records packed per cell
N = TOY_I * TOY_J * d       # 16 total records
database = [[i % params.p] * params.n2 for i in range(N)]

# Setup: client generates keys, server encodes database
client = Client(params)
pp = client.setup(DeterministicSampler(b"setup"), TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH)
server = Server(database, pp)

# Query -> Answer -> Recover
query = client.query(0, DeterministicSampler(b"query"))
answer = server.answer(query)
record = client.recover(answer)
# record == [0] * 16 (first database record, n2 coefficients mod p)
```

See `demo.py` at the project root for a runnable version with timing and sizes.

## Communication Sizes

Four functions compute wire sizes in bits with component breakdowns:

- **`query_size_bits(params, num_rows, num_cols)`** -- compressed query (PRG seed + body scalars)
- **`query_size_bits_uncompressed(params, num_rows, num_cols)`** -- server-side materialized query
- **`answer_size_bits(params)`** -- compressed answer (single RLWE in R\_{n2,q3})
- **`public_param_size_bits(params, ck_base, ck_depth)`** -- public parameters with key breakdown

```python
from pir.via_c import TOY_PARAMS, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH
from pir.via_c.sizes import query_size_bits, answer_size_bits

q = query_size_bits(TOY_PARAMS, TOY_I, TOY_J)
a = answer_size_bits(TOY_PARAMS)
print(f"Query: {q['total_bytes']} bytes, Answer: {a['total_bytes']} bytes")
```

## Supporting Types

- **`PublicParams`** -- frozen dataclass bundling query compression key, ring-switching key, scheme parameters, and database layout (I x J).
- **`CompressedQuery`** -- thin wrapper over a list of MLWE ciphertexts; satisfies `PIRQuery` via structural typing.
- **`CompressedAnswer`** -- thin wrapper over a single RLWE ciphertext; satisfies `PIRAnswer` via structural typing.
- **`setup_db(database, num_rows, num_cols, n1, n2, p)`** -- encode a flat record list into an I x J matrix of R\_{n1,p} ring elements.
- **`create_params(preset, **overrides)`** -- factory returning `PIRParams` from a named preset (`"toy"` or `"realistic"`) with optional field overrides.
