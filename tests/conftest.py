"""Shared pytest fixtures for VIA-C PIR tests.

Provides parametrized ring parameters, a pre-seeded deterministic
sampler, and a small ring parameter set for hand-verifiable tests.
"""

from typing import Iterator

import pytest

from pir.primitives.sampling import DeterministicSampler


@pytest.fixture(params=[(4, 17), (8, 97), (16, 257), (64, 65537)])
def ring_params(request: pytest.FixtureRequest) -> tuple[int, int]:
    """Parametrized (n, q) ring parameters for testing.

    Yields (n, q) tuples at several sizes:
    - (4, 17): Tiny, hand-verifiable
    - (8, 97): Small prime
    - (16, 257): Fermat prime
    - (64, 65537): Larger Fermat prime

    All n values are powers of 2 and all q values are prime.
    """
    return request.param  # type: ignore[no-any-return]


@pytest.fixture()
def seeded_sampler() -> DeterministicSampler:
    """A DeterministicSampler with a fixed seed for reproducible tests."""
    return DeterministicSampler(b"test-seed-fixed-0")


@pytest.fixture()
def small_ring_params() -> tuple[int, int]:
    """Small (n=4, q=17) ring parameters for hand-verifiable tests."""
    return (4, 17)
