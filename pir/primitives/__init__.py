"""Shared primitive building blocks for VIA-C PIR.

Re-exports core primitives for convenience.
"""

from pir.primitives.ciphertext import (
    ModSwitchedCiphertext,
    RGSWCiphertext,
    RingSwitchKey,
    RLevCiphertext,
    RLWECiphertext,
    SecretKey,
)
from pir.primitives.gadget import gadget_decompose, gadget_vector, reconstruct
from pir.primitives.modswitch import mod_switch
from pir.primitives.params import PIRParams
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_ops import embed, embed_at, project, project_at
from pir.primitives.ring_switch import gen_rsk, ring_switch
from pir.primitives.gates import (
    cmux,
    cmux_tree,
    crot,
    dmux,
    dmux_tree,
    rlwe_to_rgsw,
    rotate,
)
from pir.primitives.rlwe import (
    decode,
    decrypt,
    encode,
    encrypt,
    encrypt_rlev,
    encrypt_rgsw,
    external_product,
    gadget_product,
    key_switch,
    keygen,
    measure_noise,
)
from pir.primitives.sampling import DeterministicSampler

__all__ = [
    "PIRParams",
    "PolynomialRing",
    "DeterministicSampler",
    "SecretKey",
    "RLWECiphertext",
    "RLevCiphertext",
    "RGSWCiphertext",
    "ModSwitchedCiphertext",
    "RingSwitchKey",
    "gadget_decompose",
    "gadget_vector",
    "reconstruct",
    "embed",
    "embed_at",
    "project",
    "project_at",
    "keygen",
    "encode",
    "decode",
    "encrypt",
    "decrypt",
    "encrypt_rlev",
    "encrypt_rgsw",
    "gadget_product",
    "external_product",
    "key_switch",
    "measure_noise",
    "mod_switch",
    "gen_rsk",
    "ring_switch",
    "cmux",
    "cmux_tree",
    "crot",
    "dmux",
    "dmux_tree",
    "rlwe_to_rgsw",
    "rotate",
]
