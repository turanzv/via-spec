"""Shared primitive building blocks for VIA-C PIR.

Re-exports core primitives for convenience.
"""

from pir.primitives.params import PIRParams
from pir.primitives.sampling import DeterministicSampler

__all__ = ["PIRParams", "DeterministicSampler"]
