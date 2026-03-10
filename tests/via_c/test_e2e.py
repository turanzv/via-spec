"""End-to-end VIA-C PIR correctness tests.

Tests the full PIR roundtrip: Setup -> Query -> Answer -> Recover.
Verifies that querying any valid index returns the exact database record.

SEC: VIA-C Figure 8, full protocol correctness.
"""

from __future__ import annotations

import pytest

from pir.primitives.sampling import DeterministicSampler
from pir.protocols import PIRClient, PIRServer
from pir.via_c import (
    Client,
    Server,
    TOY_CK_BASE,
    TOY_CK_DEPTH,
    TOY_I,
    TOY_J,
    TOY_PARAMS,
    REALISTIC_CK_BASE,
    REALISTIC_CK_DEPTH,
    REALISTIC_I,
    REALISTIC_J,
    REALISTIC_PARAMS,
    PublicParams,
)


def _create_e2e_setup() -> tuple:
    """Create a full PIR setup with toy params for testing.

    Returns:
        Tuple of (client, server, database, params).
    """
    params = TOY_PARAMS
    I, J = TOY_I, TOY_J
    d = params.d  # 4
    N = I * J * d  # 16

    # Create database: N records, each n2 coefficients mod p
    # Record i has coefficients [(i * n2 + c) % p for c in range(n2)]
    database = [
        [(rec_idx * params.n2 + c) % params.p for c in range(params.n2)]
        for rec_idx in range(N)
    ]

    # Client setup
    client = Client(params)
    setup_sampler = DeterministicSampler(b"e2e-setup-seed")
    public_params = client.setup(
        setup_sampler, I, J, TOY_CK_BASE, TOY_CK_DEPTH
    )

    # Server setup
    server = Server(database, public_params)

    return client, server, database, params


def _roundtrip(client: Client, server: Server, idx: int) -> list[int]:
    """Execute a single query roundtrip.

    Args:
        client: Initialized Client.
        server: Initialized Server.
        idx: Database index to query.

    Returns:
        Recovered plaintext record as list[int].
    """
    query_sampler = DeterministicSampler(b"query-" + str(idx).encode())
    compressed_query = client.query(idx, query_sampler)
    answer = server.answer(compressed_query)
    return client.recover(answer)


class TestE2ERoundtrip:
    """End-to-end roundtrip correctness tests."""

    def test_first_record(self) -> None:
        """Query index 0 returns database[0]."""
        client, server, database, _ = _create_e2e_setup()
        recovered = _roundtrip(client, server, 0)
        assert recovered == database[0], (
            f"Index 0: expected {database[0]}, got {recovered}"
        )

    def test_middle_record(self) -> None:
        """Query index in the middle returns correct record."""
        client, server, database, params = _create_e2e_setup()
        N = TOY_I * TOY_J * params.d
        mid = N // 2  # index 8
        recovered = _roundtrip(client, server, mid)
        assert recovered == database[mid], (
            f"Index {mid}: expected {database[mid]}, got {recovered}"
        )

    def test_last_record(self) -> None:
        """Query last valid index returns correct record."""
        client, server, database, params = _create_e2e_setup()
        N = TOY_I * TOY_J * params.d
        last = N - 1  # index 15
        recovered = _roundtrip(client, server, last)
        assert recovered == database[last], (
            f"Index {last}: expected {database[last]}, got {recovered}"
        )

    def test_multiple_queries(self) -> None:
        """Query 3+ different indices, all return correct records."""
        client, server, database, params = _create_e2e_setup()
        N = TOY_I * TOY_J * params.d
        indices = [0, 3, 7, N - 1]
        for idx in indices:
            recovered = _roundtrip(client, server, idx)
            assert recovered == database[idx], (
                f"Index {idx}: expected {database[idx]}, got {recovered}"
            )

    def test_zero_padded_slot(self) -> None:
        """Query index beyond N (but within I*J*d capacity) returns zeros.

        When the database has fewer records than I*J*d capacity,
        the empty slots are zero-padded. Querying them should return
        all-zero records.
        """
        params = TOY_PARAMS
        I, J = TOY_I, TOY_J
        d = params.d
        capacity = I * J * d  # 16

        # Create a database with only 4 records (less than capacity)
        small_db = [
            [(rec_idx * params.n2 + c) % params.p for c in range(params.n2)]
            for rec_idx in range(4)
        ]

        client = Client(params)
        setup_sampler = DeterministicSampler(b"e2e-zero-pad-seed")
        public_params = client.setup(
            setup_sampler, I, J, TOY_CK_BASE, TOY_CK_DEPTH
        )
        server = Server(small_db, public_params)

        # Query an index beyond the database (should be zero-padded)
        # Index 4 is the first empty slot
        recovered = _roundtrip(client, server, 4)
        expected_zeros = [0] * params.n2
        assert recovered == expected_zeros, (
            f"Index 4 (zero-padded): expected all zeros, got {recovered}"
        )


class TestProtocolConformance:
    """Verify Client and Server conform to PIR Protocol interfaces."""

    def test_client_conforms_to_protocol(self) -> None:
        """isinstance(Client(params), PIRClient) is True."""
        client = Client(TOY_PARAMS)
        assert isinstance(client, PIRClient), (
            "Client does not conform to PIRClient protocol"
        )

    def test_server_conforms_to_protocol(self) -> None:
        """isinstance(Server(db, pp), PIRServer) is True."""
        client = Client(TOY_PARAMS)
        sampler = DeterministicSampler(b"conformance-seed")
        pp = client.setup(sampler, TOY_I, TOY_J, TOY_CK_BASE, TOY_CK_DEPTH)
        db = [
            [(i * TOY_PARAMS.n2 + c) % TOY_PARAMS.p
             for c in range(TOY_PARAMS.n2)]
            for i in range(TOY_I * TOY_J * TOY_PARAMS.d)
        ]
        server = Server(db, pp)
        assert isinstance(server, PIRServer), (
            "Server does not conform to PIRServer protocol"
        )


class TestRealisticParams:
    """Tests for realistic parameter preset (construction only, no roundtrip)."""

    @pytest.mark.slow
    def test_realistic_params_construction(self) -> None:
        """REALISTIC_PARAMS constructs valid PublicParams (no roundtrip -- too slow).

        Verifies that the realistic parameter preset can be used to
        create a Client, generate keys, and produce valid PublicParams.
        Does NOT run a full roundtrip (would take minutes with n1=2048).
        """
        client = Client(REALISTIC_PARAMS)
        sampler = DeterministicSampler(b"realistic-setup-seed")
        pp = client.setup(
            sampler,
            REALISTIC_I,
            REALISTIC_J,
            REALISTIC_CK_BASE,
            REALISTIC_CK_DEPTH,
        )
        assert isinstance(pp, PublicParams)
        assert pp.num_rows == REALISTIC_I
        assert pp.num_cols == REALISTIC_J
        assert pp.params == REALISTIC_PARAMS
