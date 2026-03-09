# Testing Patterns

**Analysis Date:** 2026-03-08

## Test Framework

**Runner:**
- pytest >= 7.0.0
- Config: No `pytest.ini` or `pyproject.toml`. Run from `refs/rms24-plinko-spec/` with `PYTHONPATH` set.
- Dependency: `refs/rms24-plinko-spec/requirements.txt` (only `pytest>=7.0.0`)

**Assertion Library:**
- Built-in `assert` statements (pytest rewrites for detailed diffs)
- `pytest.raises(ExceptionType, match="pattern")` for error testing

**Run Commands:**
```bash
cd refs/rms24-plinko-spec
PYTHONPATH=. pytest tests/ -v              # Run all tests
PYTHONPATH=. pytest tests/ -v -x           # Stop on first failure
PYTHONPATH=. pytest tests/test_correctness.py -v  # Single file
PYTHONPATH=. pytest tests/ -k "TestEndToEnd"      # Run specific class
```

## Test File Organization

**Location:**
- Separate `tests/` directory (not co-located with source)
- Source: `refs/rms24-plinko-spec/pir/`
- Tests: `refs/rms24-plinko-spec/tests/`

**Naming:**
- Test files: `test_{module_or_feature}.py`
- Test classes: `Test{Component}` (e.g., `TestParams`, `TestEndToEnd`, `TestCuckooTable`)
- Test methods: `test_{behavior}` (e.g., `test_single_query`, `test_forward_inverse_consistency`)

**Structure:**
```
refs/rms24-plinko-spec/tests/
    helpers.py              # Shared test helpers (no test_ prefix)
    test_correctness.py     # RMS24 PIR end-to-end tests
    test_cuckoo.py          # Cuckoo hashing unit tests
    test_iprf.py            # Invertible PRF unit tests
    test_keyword_pir.py     # Keyword PIR end-to-end tests
    test_plinko_pir.py      # Plinko PIR end-to-end tests
    test_plinko_utils.py    # Plinko utility unit tests
    test_pmns.py            # PMNS unit tests
    test_prp.py             # PRP unit tests
```

## Test Structure

**Suite Organization:**
```python
"""Tests for {component}."""

import pytest
import secrets

from pir.rms24 import Params, Client, Server
from helpers import create_sequential_database, create_random_database


class TestParams:
    """Test parameter computation."""

    def test_basic_params(self):
        params = Params(num_entries=1024, entry_size=32)
        assert params.num_entries == 1024
        assert params.block_size == 32

    def test_validation(self):
        with pytest.raises(ValueError, match="must be at least 1"):
            Params(num_entries=0, entry_size=32)


class TestEndToEnd:
    """End-to-end correctness tests."""

    @pytest.fixture
    def small_setup(self):
        """Small setup for fast tests."""
        params = Params(num_entries=256, entry_size=16, security_param=40)
        db = create_sequential_database(params.num_entries, params.entry_size)
        server = Server(db, params)
        client = Client(params)
        return params, db, server, client

    def test_single_query(self, small_setup):
        params, db, server, client = small_setup
        client.generate_hints(server.stream_database())
        queries = client.query([0])
        responses = server.answer(queries)
        [result] = client.extract(responses)
        client.replenish_hints()
        assert result == db[0]
```

**Patterns:**
- Group tests by component or concern into classes
- Each test class has a descriptive docstring
- Use `@pytest.fixture` for shared setup within a class
- Fixture returns tuple: `(params, db, server, client)` or `(params, kv_pairs, server, client)`

## Test Helpers

**Location:** `refs/rms24-plinko-spec/tests/helpers.py`

**Database Factories:**
```python
def create_random_database(n: int, entry_size: int = 32) -> list[bytes]:
    """Create a database with random entries."""
    return [secrets.token_bytes(entry_size) for _ in range(n)]

def create_sequential_database(n: int, entry_size: int = 32) -> list[bytes]:
    """Create a database with sequential values (for testing)."""
    return [
        i.to_bytes(min(entry_size, 8), "little").ljust(entry_size, b"\x00")
        for i in range(n)
    ]
```

**Setup Helpers (inline in test files):**
```python
# From tests/test_keyword_pir.py
def create_keyword_setup(
    num_items: int,
    key_size: int = 16,
    value_size: int = 32,
    security_param: int = 40,
    expansion_factor: int = 3,
    pir_module=rms24,
):
    """Helper to create keyword PIR setup with configurable PIR backend."""
    ...
```

**Lookup Helpers (testing only):**
```python
# From tests/test_cuckoo.py
def find_in_table(table: CuckooTable, key: bytes) -> bytes | None:
    """Helper to find a value in table (for testing only)."""
    ...
```

## Fixtures

**Standard Fixture Pattern:**
```python
@pytest.fixture
def small_setup(self):
    """Small setup for fast tests.

    Note: security_param=40 ensures negligible failure probability.
    """
    params = Params(num_entries=256, entry_size=16, security_param=40)
    db = create_sequential_database(params.num_entries, params.entry_size)
    server = Server(db, params)
    client = Client(params)
    return params, db, server, client
```

**Key Conventions:**
- Fixtures return tuples, destructured in test methods
- Use `security_param=40` for fast tests (not the default 128)
- Use small databases (64-256 entries) for unit tests
- Use `entry_size=8` or `entry_size=16` for faster tests

**Parameterized Fixtures:**
```python
# From tests/test_keyword_pir.py -- using pir_module parameter
@pytest.fixture
def plinko_setup(self):
    """Setup using Plinko as PIR backend."""
    return create_keyword_setup(num_items=50, security_param=40, pir_module=plinko)
```

## Mocking

**Framework:** No mocking framework used. Tests use real implementations throughout.

**Why:**
- This is a cryptographic system; correctness depends on real crypto operations
- All components are pure functions or deterministic given keys
- No external services, databases, or I/O to mock

**What NOT to Mock:**
- PRF, PRP, PMNS, iPRF -- always test with real cryptographic operations
- Server responses -- always compute real XOR parities
- Database -- always use real (sequential or random) data

## Test Types and Coverage

### Unit Tests

**Cryptographic Primitives:**
- `tests/test_prp.py`: PRP bijection, inverse correctness, edge cases, distribution, error handling
- `tests/test_pmns.py`: Forward/inverse consistency, distribution, edge cases, error handling
- `tests/test_iprf.py`: Forward/inverse consistency, distribution, different instances, error handling
- `tests/test_plinko_utils.py`: PRG determinism, binomial sampling, seed derivation

**Data Structures:**
- `tests/test_cuckoo.py`: Insert, lookup, delete, upsert, stash overflow, parameter validation
- `tests/test_correctness.py::TestParams`: Block/offset calculations, even block count enforcement
- `tests/test_correctness.py::TestPRF`: PRF determinism, distinct outputs, cutoff computation
- `tests/test_correctness.py::TestXOR`: XOR correctness, XOR inverse property

### Integration / End-to-End Tests

**Full PIR Workflow (RMS24):**
- `tests/test_correctness.py::TestEndToEnd`: Single query, multiple queries, random queries, repeated queries, batch queries, random databases
- `tests/test_correctness.py::TestHintReplenishment`: Hint exhaustion tracking, replenished hint reuse
- `tests/test_correctness.py::TestUpdates`: Query after update, multiple updates, batch updates, unrelated query preservation

**Full PIR Workflow (Plinko):**
- `tests/test_plinko_pir.py::TestPlinkoPIR`: Basic query, multiple queries, repeated queries, query all entries, database update, remaining queries tracking
- `tests/test_plinko_pir.py::TestPlinkoPIREdgeCases`: Query before hints, extract before query, replenish before extract, small database

**Keyword PIR:**
- `tests/test_keyword_pir.py::TestKeywordPIREndToEnd`: Single query, multiple queries, batch query, nonexistent key, mixed existing/nonexisting
- `tests/test_keyword_pir.py::TestKeywordUpdates`: Update, insert, delete, batch insert/update/delete
- `tests/test_keyword_pir.py::TestKeywordStashOperations`: Insert to stash, delete from stash
- `tests/test_keyword_pir.py::TestKeywordPIRLarger`: 500-item database test
- `tests/test_keyword_pir.py::TestKeywordPIRWithPlinko`: Full workflow with Plinko backend (query, update, insert, nonexistent)

### E2E Tests
- No separate E2E framework. The integration tests in `TestEndToEnd`, `TestPlinkoPIR`, and `TestKeywordPIREndToEnd` serve this purpose by running full offline/online/update cycles.

## Common Test Patterns

**Correctness via Round-Trip:**
```python
def test_single_query(self, small_setup):
    params, db, server, client = small_setup
    client.generate_hints(server.stream_database())

    queries = client.query([idx])
    responses = server.answer(queries)
    [result] = client.extract(responses)
    client.replenish_hints()
    assert result == db[idx]
```

**Forward-Inverse Consistency (Crypto Primitives):**
```python
def test_forward_inverse_consistency(self):
    iprf = InvertiblePRF(domain_size=50, range_size=10)
    for x in range(50):
        y = iprf.forward(x)
        preimages = iprf.inverse(y)
        assert x in preimages
```

**Bijection Verification (PRP):**
```python
def test_basic_permutation(self):
    prp = PRP(domain_size=10)
    outputs = set()
    for x in range(10):
        y = prp.forward(x)
        assert 0 <= y < 10
        outputs.add(y)
    assert outputs == set(range(10))
```

**Distribution Testing:**
```python
def test_distribution(self):
    n, m = 1000, 10
    iprf = InvertiblePRF(domain_size=n, range_size=m)
    bin_counts = [0] * m
    for x in range(n):
        bin_counts[iprf.forward(x)] += 1
    expected = n / m
    for count in bin_counts:
        assert expected * 0.5 < count < expected * 1.5
```

**Error Path Testing:**
```python
def test_query_before_hints(self):
    params = Params(num_entries=100, entry_size=32, security_param=40)
    client = Client(params)
    with pytest.raises(RuntimeError):
        client.query([0])

def test_invalid_domain_size(self):
    with pytest.raises(ValueError):
        PRP(domain_size=0)
```

**Update Correctness:**
```python
def test_query_after_update(self, setup):
    params, db, server, client = setup
    idx = 42
    new_value = b"updated value!!!"
    updates = server.update_entries({idx: new_value})
    client.update_hints(updates)
    queries = client.query([idx])
    responses = server.answer(queries)
    [result] = client.extract(responses)
    client.replenish_hints()
    assert result == new_value
```

**Non-Interference After Update:**
```python
def test_update_doesnt_break_unrelated_queries(self, setup):
    params, db, server, client = setup
    updates = server.update_entries({10: b"new value!!!!!!!"})
    client.update_hints(updates)
    for idx in [0, 1, 20, 100]:
        queries = client.query([idx])
        responses = server.answer(queries)
        [result] = client.extract(responses)
        client.replenish_hints()
        assert result == db[idx]
```

**Conditional Skip:**
```python
def test_delete_from_stash_via_update(self):
    ...
    if len(stash) == 0:
        pytest.skip("No items in stash for this test")
    ...
```

## Test Data Conventions

**Database Sizes:**
- Unit tests: 4-100 entries
- Integration tests: 100-500 entries
- Always use `security_param=40` in tests (not default 128) for speed

**Entry Sizes:**
- 8 bytes for minimal tests
- 16 bytes for standard tests
- 32 bytes for realistic tests

**Key/Value Sizes (KPIR):**
- Keys: 16 bytes, formatted as `f"key_{i:012d}".encode()`
- Values: 32 bytes, formatted as `f"value_{i:026d}".encode()`
- Update values: fixed 16 or 32 byte strings, e.g., `b"updated value!!!!"`

## Coverage

**Requirements:** No coverage enforcement (no `--cov` in config, no coverage tool configured)

**Gaps:**
- No tests for `refs/rms24-plinko-spec/demo.py` (demo/benchmark script)
- No tests for the Rust reference (`refs/respire/`)
- No tests for the C++ reference (`refs/VIA/`)
- The main project `pir/` and `tests/` directories are empty (no implementation yet)

**View Coverage:**
```bash
cd refs/rms24-plinko-spec
PYTHONPATH=. pytest tests/ --cov=pir --cov-report=term-missing
```

## Adding New Tests

**For a new PIR scheme:**
1. Create `tests/test_{scheme_name}.py`
2. Add a `TestParams` class testing parameter validation and derived values
3. Add a `TestEndToEnd` class with fixtures using `security_param=40` and small databases
4. Test the full cycle: `generate_hints -> query -> answer -> extract -> replenish_hints`
5. Test updates: `update_entries -> update_hints -> query returns new value`
6. Test error paths: wrong call order, invalid parameters
7. Import helpers from `tests/helpers.py`

**For a new cryptographic primitive:**
1. Create `tests/test_{primitive}.py`
2. Test forward/inverse consistency for all domain elements (small domains)
3. Test distribution properties (large domains, check bin counts within 50% of expected)
4. Test edge cases (domain=1, domain=2, n<m, n>m, n==m)
5. Test error handling (out of range inputs, invalid construction parameters)

**For keyword PIR with a new backend:**
1. Add a new `TestKeywordPIRWith{Backend}` class in `tests/test_keyword_pir.py`
2. Create fixture using `create_keyword_setup(pir_module=new_module)`
3. Test single query, multiple queries, nonexistent key, update

---

*Testing analysis: 2026-03-08*
