"""Shared primitive building blocks for VIA-C PIR.

Re-exports core primitives for convenience.
"""

from pir.primitives.ciphertext import (
    DecompressedQuery,
    LWEToRLWEKey,
    MLWECiphertext,
    ModSwitchedCiphertext,
    QueryCompressionKey,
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
from pir.primitives.mlwe import (
    conv_d,
    decrypt_lwe,
    embed_mlwe,
    encrypt_lwe,
    gen_lwe_to_rlwe_key,
    lwe_to_rlwe,
    mlwe_to_rlwe,
    rlwe_to_mlwe,
)
from pir.primitives.query_comp import (
    decompose_index,
    query_comp,
    query_comp_setup,
    query_decomp,
)
from pir.primitives.resp_comp import (
    resp_comp,
    resp_comp_recover,
    resp_comp_setup,
)
from pir.primitives.rlwe import (
    decode,
    decrypt,
    decrypt_asymmetric,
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
    "MLWECiphertext",
    "LWEToRLWEKey",
    "ModSwitchedCiphertext",
    "RingSwitchKey",
    "DecompressedQuery",
    "QueryCompressionKey",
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
    "decrypt_asymmetric",
    "encrypt_rlev",
    "encrypt_rgsw",
    "gadget_product",
    "external_product",
    "key_switch",
    "measure_noise",
    "embed_mlwe",
    "conv_d",
    "lwe_to_rlwe",
    "gen_lwe_to_rlwe_key",
    "rlwe_to_mlwe",
    "mlwe_to_rlwe",
    "encrypt_lwe",
    "decrypt_lwe",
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
    "decompose_index",
    "query_comp",
    "query_comp_setup",
    "query_decomp",
    "resp_comp",
    "resp_comp_recover",
    "resp_comp_setup",
]
