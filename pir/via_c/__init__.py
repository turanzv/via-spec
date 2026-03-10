"""VIA-C PIR implementation.

Provides the VIA-C PIR protocol: Client, Server, and parameter utilities.
Client and Server are implemented in Phase 8, Plan 02.
"""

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

# Client and Server stubs -- implemented in Phase 8, Plan 02
# These are needed for PIRModule conformance
Client = None  # type: ignore[assignment]
Server = None  # type: ignore[assignment]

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
]
