"""Shared primitive building blocks for VIA-C PIR.

Re-exports core primitives for convenience.
"""

from pir.primitives.params import PIRParams
from pir.primitives.ring import PolynomialRing
from pir.primitives.sampling import DeterministicSampler

__all__ = ["PIRParams", "PolynomialRing", "DeterministicSampler"]
