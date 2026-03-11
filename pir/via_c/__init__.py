"""VIA-C PIR implementation.

Provides the VIA-C PIR protocol: Client, Server, and parameter utilities.

SEC: VIA-C Figure 8, full protocol implementation.
"""

from pir.via_c.client import Client
from pir.via_c.params import (
    CompressedAnswer,
    CompressedQuery,
    PublicParams,
    REALISTIC_CK_BASE,
    REALISTIC_CK_DEPTH,
    REALISTIC_I,
    REALISTIC_J,
    REALISTIC_PARAMS,
    TOY_CK_BASE,
    TOY_CK_DEPTH,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
    create_params,
    setup_db,
)
from pir.via_c.server import Server
from pir.via_c.sizes import (
    answer_size_bits,
    public_param_size_bits,
    query_size_bits,
    query_size_bits_uncompressed,
)

__all__ = [
    "Client",
    "Server",
    "PublicParams",
    "CompressedQuery",
    "CompressedAnswer",
    "TOY_PARAMS",
    "REALISTIC_PARAMS",
    "TOY_I",
    "TOY_J",
    "TOY_CK_BASE",
    "TOY_CK_DEPTH",
    "REALISTIC_I",
    "REALISTIC_J",
    "REALISTIC_CK_BASE",
    "REALISTIC_CK_DEPTH",
    "create_params",
    "setup_db",
    "query_size_bits",
    "query_size_bits_uncompressed",
    "answer_size_bits",
    "public_param_size_bits",
]
