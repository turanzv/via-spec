# Coding Conventions

**Analysis Date:** 2026-03-08

## Languages

This is a multi-language project. The primary implementation (and the canonical spec) is **Python**. Reference implementations also exist in **C++** and **Rust**. All new code should follow the Python conventions below.

## Naming Patterns

**Files:**
- Use `snake_case.py` for all Python files: `client.py`, `server.py`, `params.py`, `messages.py`, `utils.py`
- Use lowercase short names; no abbreviations except well-known domain terms (e.g., `iprf.py`, `pmns.py`, `prp.py`)
- Test files use `test_` prefix: `test_correctness.py`, `test_cuckoo.py`, `test_iprf.py`
- Each module has an `__init__.py` that re-exports public API

**Classes:**
- Use `PascalCase`: `Client`, `Server`, `Params`, `InvertiblePRF`, `CuckooTable`, `KPIRClient`
- Internal/private state dataclasses use underscore prefix: `_QueryState`, `_KPIRQueryState`
- Protocol interfaces (abstract types) use `PascalCase` and inherit from `typing.Protocol`: `PIRClient`, `PIRServer`, `PIRParams`, `PIRModule`

**Functions/Methods:**
- Use `snake_case` for all functions and methods: `generate_hints()`, `stream_database()`, `update_entries()`
- Private methods use underscore prefix: `_hint_contains()`, `_block_selected()`, `_build_query()`, `_init_hint_arrays()`
- Factory methods use `create` prefix: `create_params()`, `KPIRClient.create()`, `KPIRServer.create()`

**Variables:**
- Use `snake_case` for all variables: `num_entries`, `entry_size`, `block_size`, `security_param`
- Private instance attributes use underscore prefix: `self._database`, `self._key`, `self._domain_size`
- Computed properties backed by private attributes: `self._num_blocks` exposed via `@property num_blocks`
- Short variable names are acceptable in tight mathematical loops: `p` for params, `h` for hints, `u` for update

**Constants:**
- Python: `UPPER_SNAKE_CASE` -- used in `refs/rms24-plinko-spec/demo.py`: `DEFAULT_NUM_ENTRIES`, `DEFAULT_ENTRY_SIZE`
- C++ reference: `UPPER_SNAKE_CASE` with `constexpr static const`: `MODULUS_Q1`, `DEGREE1`, `LOG_ROW`

**Type Aliases:**
- No type aliases are used. Prefer explicit types everywhere.

## Code Style

**Formatting:**
- No formatter config (no `.prettierrc`, no `black.toml`, no `pyproject.toml`)
- De facto style: 4-space indentation, ~100-char line length, PEP 8 compliant
- Use double quotes for docstrings, either single or double quotes for strings (double quotes preferred)

**Linting:**
- No linter config detected (no `.flake8`, no `ruff.toml`)
- Follow PEP 8 conventions: snake_case functions, PascalCase classes, UPPER_SNAKE_CASE constants

**Type Annotations:**
- Use modern Python type hints throughout (Python 3.10+ syntax)
- Use `list[int]` not `List[int]`, `dict[int, bytes]` not `Dict[int, bytes]`
- Use `X | None` not `Optional[X]`
- Use `set[int]`, `tuple[int, bytes]` for collections
- Annotate all public method parameters and return types
- Use `typing.Protocol` for interfaces (see `refs/rms24-plinko-spec/pir/protocols.py`)

## Import Organization

**Order:**
1. Standard library: `import secrets`, `import hashlib`, `import math`, `import struct`
2. Third-party: (minimal -- only `pytest` in tests)
3. Internal relative imports: `from .params import Params`, `from .utils import PRF, xor_bytes`
4. Internal package imports: `from ..protocols import PIRClient, Query, Response`

**Path Aliases:**
- No path aliases. Use relative imports within packages.

**Import Style:**
- Prefer `from X import Y` over `import X` for specific names
- Use `from collections.abc import Iterator, Generator` (not `typing`)
- Use `from typing import Protocol, Any` only for typing constructs
- Use `from types import ModuleType` for module type hints

## Data Structures

**Dataclasses for Value Types:**
- Use `@dataclass` for all message types, parameters, and state objects
- Examples: `Query`, `Response`, `EntryUpdate`, `Params`, `HintState`, `_QueryState`, `PMNSNode`
- Files: `refs/rms24-plinko-spec/pir/rms24/messages.py`, `refs/rms24-plinko-spec/pir/rms24/params.py`

**Validation in `__post_init__`:**
- Validate constructor arguments in `__post_init__` for dataclasses
- Raise `ValueError` with descriptive message for invalid parameters
- Compute derived fields in `__post_init__`, store as private attributes (`self._num_blocks`)
- Expose derived values via `@property`

**Pattern:**
```python
@dataclass
class Params:
    num_entries: int
    entry_size: int
    security_param: int = 128
    block_size: int | None = None

    def __post_init__(self):
        if self.num_entries < 1:
            raise ValueError("num_entries must be at least 1")
        if self.block_size is None:
            self.block_size = ...  # compute default
        self._num_blocks = ...  # derived

    @property
    def num_blocks(self) -> int:
        return self._num_blocks
```

## Protocol (Interface) Design

**Use `typing.Protocol` for abstract interfaces:**
- Define interfaces in a shared `protocols.py` module
- All protocol methods use `...` (ellipsis) as body
- Concrete implementations do NOT inherit from Protocol -- they conform structurally
- File: `refs/rms24-plinko-spec/pir/protocols.py`

## Module Design

**Module Structure:**
Each PIR scheme is a Python package with:
- `__init__.py`: Re-exports `Params`, `Client`, `Server`, `create_params`, message types
- `params.py`: Parameter dataclass with validation
- `client.py`: Client implementation
- `server.py`: Server implementation
- `messages.py`: Message dataclasses (`Query`, `Response`, `EntryUpdate`)
- `utils.py`: Shared utilities (PRF, XOR, etc.)

**`__all__` Exports:**
- Every `__init__.py` defines `__all__` listing public names
- Example from `refs/rms24-plinko-spec/pir/rms24/__init__.py`:
```python
__all__ = ["Params", "Client", "Server", "Query", "Response", "EntryUpdate", "create_params"]
```

**Barrel Exports:**
- Top-level `pir/__init__.py` re-exports all submodules
- Enables `from pir import rms24, plinko`

## Error Handling

**Patterns:**
- Raise `ValueError` for invalid arguments (wrong sizes, out of range, invalid parameters)
- Raise `RuntimeError` for protocol violations (wrong call order, missing prerequisites)
- Raise `KeyError` for missing keys in lookup operations
- Use `match` parameter in `pytest.raises` to validate error messages

**Call Order Enforcement:**
- Methods enforce call order via state checks:
  - `query()` checks `generate_hints()` was called
  - `extract()` checks `query()` was called
  - `replenish_hints()` checks `extract()` was called
- Pattern: check internal state (e.g., `if not self.hints.cutoffs:`) and raise `RuntimeError`

**Input Validation:**
- Validate all inputs at boundaries (constructor, public methods)
- Check ranges: `if x < 0 or x >= self._domain_size: raise ValueError(...)`
- Check sizes: `if len(key) != self.params.key_size: raise ValueError(...)`

## Comments and Documentation

**Comment Prefixes (Domain-Specific):**
- `SEC:` -- Security-relevant note explaining why a choice matters for privacy/correctness
- `OPT:` -- Optimization opportunity noting what could be faster
- These are used consistently in `refs/rms24-plinko-spec/pir/rms24/utils.py`, `refs/rms24-plinko-spec/pir/rms24/params.py`, `refs/rms24-plinko-spec/pir/rms24/client.py`, and Plinko equivalents

**Docstrings:**
- Every module has a top-level docstring explaining purpose
- Every public class and method has a docstring
- Use Google-style docstrings with `Args:`, `Returns:`, `Yields:`, `Raises:` sections
- Include mathematical notation where relevant (e.g., `F^{-1}(y)`, `[0, N)`)

**Section Separators:**
- Use comment blocks to separate logical sections within files:
```python
# =============================================================================
# Message Protocols
# =============================================================================
```
- Use lighter separators within classes:
```python
# -------------------------------------------------------------------------
# Online phase
# -------------------------------------------------------------------------
```

## Function Design

**Size:** Functions are typically 10-40 lines. The largest methods (`generate_hints`, `query`) are ~60 lines.

**Parameters:**
- Required parameters first, optional parameters with defaults after
- Use `**kwargs` for scheme-specific pass-through options in factory functions
- Use `list[X]` for batch operations (queries, responses, updates)

**Return Values:**
- Return `list[X]` for batch operations
- Return `tuple[X, Y]` for multi-value returns (e.g., `_build_query` returns `(Query, bool)`)
- Return `X | None` for optional results (e.g., `_find_value` returns `bytes | None`)
- Use `set[int]` for inverse operations returning multiple values

## Cryptographic Patterns

**Key Generation:**
- Use `secrets.token_bytes(32)` for cryptographic keys
- Use `secrets.randbelow(N)` for uniform random integers
- Use `secrets.choice(list)` for uniform random selection
- Never use `random` module for security-sensitive operations

**PRF Construction:**
- SHAKE-256 based with domain separation via string prefixes (`b"select"`, `b"offset"`)
- Key concatenated with domain-separated input: `shake_256(key + prefix + struct.pack(...))`
- Consistent across `refs/rms24-plinko-spec/pir/rms24/utils.py` and `refs/rms24-plinko-spec/pir/plinko/utils.py`

---

*Convention analysis: 2026-03-08*
