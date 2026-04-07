# pir -- VIA-C PIR Reference Specification

Pure-Python reference implementation of the VIA-C single-server Private
Information Retrieval scheme (Liu, Wang, Zhang, 2025). Provides a cross-language
test suite so that any correct VIA-C implementation can validate itself
against deterministic test vectors.

## Package Structure

| Directory | Description |
|-----------|-------------|
| `pir/` | Top-level package; re-exports `RingElement`, `PolynomialRing`, `PIRParams`, `DeterministicSampler` |
| `pir/primitives/` | Foundational building blocks: ring arithmetic, encryption, homomorphic gates, compression |
| `pir/via_c/` | VIA-C protocol: `Client`, `Server`, parameter presets, communication size computation |
| `pir/protocols.py` | `typing.Protocol` interfaces for structural subtyping |

## Key Concepts

| Term | Meaning |
|------|---------|
| R\_{n,q} | Polynomial ring Z\_q[X]/(X^n + 1); all arithmetic is negacyclic (X^n = -1) |
| RLWE | Ring Learning With Errors -- ciphertext format `(A, B = A*S + e + Delta*M)` over R\_{n,q} |
| RGSW | Ring variant of GSW encryption; pairs two RLev ciphertexts for homomorphic multiplexing |
| n1 / n2 | Large and small ring degrees (e.g., 2048 / 512); n1 carries queries, n2 carries compressed answers |
| q1..q4, p | Strictly decreasing moduli chain q1 > q2 > q3 > q4 > p; each modulus switch reduces noise |
| Delta | Encoding scale ceil(q1/p); maps plaintext space Z\_p into ciphertext space Z\_{q1} |

## Architecture

This spec uses `typing.Protocol` for structural subtyping: any class that
implements the required methods and properties satisfies the protocol without
inheriting from it. `RingElement` in `protocols.py` is the key example --
`PolynomialRing` is a drop-in replacement for any conforming ring type.
This enables implementers to swap in optimized backends (e.g., NTT-based)
while keeping the same test suite.

## Quick Start

```python
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client, Server,
    TOY_PARAMS, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH,
)

params = TOY_PARAMS
d = params.n1 // params.n2  # records packed per cell
N = TOY_I * TOY_J * d       # total database records
database = [[i % params.p] * params.n2 for i in range(N)]

client = Client(params)
pp = client.setup(DeterministicSampler(b"setup"), TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH)
server = Server(database, pp)

query = client.query(0, DeterministicSampler(b"query"))
answer = server.answer(query)
record = client.recover(answer)
# record == [0] * 16 (first database record)
```

See `pir/via_c/demo.py` for a runnable version with timing output and communication sizes.

## Paper Cross-References

| Module | Paper Reference |
|--------|-----------------|
| Ring arithmetic | Section 2.1 |
| Gadget decomposition | Section 2.2 |
| Homomorphic gates (CMux, DMux) | Section 3, Algorithms 1-2 |
| LWE-to-RLWE conversion | Section 4.1 |
| Query compression | Section 4.2, Figure 6 |
| Response compression | Section 4.3, Figure 7 (adapted from Respire, Burton et al. 2024) |
| Full VIA-C protocol | Figure 8 |

## Testing Against This Spec

```bash
pytest                # run the full suite (~373 tests)
pytest -x --tb=short  # stop on first failure with short tracebacks
```

Deterministic test vectors for cross-language validation:

- `tests/via_c/vectors/e2e_roundtrip.json` -- end-to-end PIR roundtrip vectors
- `tests/via_c/vectors/pipeline_steps.json` -- per-step intermediate values for the 7-step Answer pipeline
- `tests/via_c/test_vectors.py` -- test runner showing the expected vector format

## Subpackage Documentation

- [primitives/README.md](primitives/README.md) -- per-module API reference for ring arithmetic, encryption, gates, and compression
- [via_c/README.md](via_c/README.md) -- VIA-C protocol Client/Server, parameter presets, and size computation
