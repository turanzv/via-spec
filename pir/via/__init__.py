"""VIA PIR protocol types, presets, and client.

Provides the VIA PIR protocol: parameter presets, frozen dataclass
types, database encoding, factory function, and client class.

SEC: VIA Section 3, protocol configuration.
"""

from pir.via.client import Client
from pir.via.params import (
    REALISTIC_I,
    REALISTIC_J,
    REALISTIC_PARAMS,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
    VIAAnswer,
    VIAPublicParams,
    VIAQuery,
    create_params,
    setup_db,
)

__all__ = [
    "Client",
    "VIAPublicParams",
    "VIAQuery",
    "VIAAnswer",
    "TOY_PARAMS",
    "REALISTIC_PARAMS",
    "TOY_I",
    "TOY_J",
    "REALISTIC_I",
    "REALISTIC_J",
    "create_params",
    "setup_db",
]
