"""Shared primitive building blocks for VIA-C PIR.

Re-exports core primitives for convenience.
"""

from pir.primitives.gadget import gadget_decompose, gadget_vector, reconstruct
from pir.primitives.params import PIRParams
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed, embed_at, project, project_at
from pir.primitives.sampling import DeterministicSampler

__all__ = [
    "PIRParams",
    "PolynomialRing",
    "DeterministicSampler",
    "gadget_decompose",
    "gadget_vector",
    "reconstruct",
    "embed",
    "embed_at",
    "project",
    "project_at",
]
