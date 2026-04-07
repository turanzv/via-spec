"""End-to-end VIA PIR correctness tests.

Tests the full PIR roundtrip: Setup -> Query -> Answer -> Recover.
Verifies that querying any valid index returns the exact database record.

SEC: VIA Figure 4, full protocol correctness.
"""

from __future__ import annotations

from pir.primitives.sampling import DeterministicSampler
from pir.protocols import PIRServer
from pir.via import Client, Server, TOY_I, TOY_J, TOY_PARAMS


def _create_e2e_setup() -> tuple:
    """Create a full PIR setup with toy params for testing.

    Returns:
        Tuple of (client, server, database, params).
    """
    params = TOY_PARAMS
    I, J = TOY_I, TOY_J
    d = params.d  # n1 // n2 = 128 // 32 = 4
    N = I * J * d  # 2 * 2 * 4 = 16

    # Create database: N records, each n2 coefficients mod p
    # Record i has coefficients [(i * n2 + c) % p for c in range(n2)]
    database = [
        [(rec_idx * params.n2 + c) % params.p for c in range(params.n2)]
        for rec_idx in range(N)
    ]

    # Client setup
    client = Client(params, I, J)
    setup_sampler = DeterministicSampler(b"e2e-setup-seed")
    public_params = client.setup(setup_sampler)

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
    query = client.query(idx, query_sampler)
    answer = server.answer(query)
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
        """Query 4 different indices, all return correct records.

        Each query generates fresh S1/S2/RSK keys, so this also
        verifies that per-query key generation works correctly.
        """
        client, server, database, params = _create_e2e_setup()
        N = TOY_I * TOY_J * params.d
        indices = [0, 3, 7, N - 1]
        for idx in indices:
            recovered = _roundtrip(client, server, idx)
            assert recovered == database[idx], (
                f"Index {idx}: expected {database[idx]}, got {recovered}"
            )

    def test_zero_padded_slot(self) -> None:
        """Query index beyond actual data (but within I*J*d capacity) returns zeros.

        When the database has fewer records than I*J*d capacity,
        the empty slots are zero-padded. Querying them should return
        all-zero records.
        """
        params = TOY_PARAMS
        I, J = TOY_I, TOY_J

        # Create a database with only 4 records (capacity is 16)
        small_db = [
            [(rec_idx * params.n2 + c) % params.p for c in range(params.n2)]
            for rec_idx in range(4)
        ]

        client = Client(params, I, J)
        setup_sampler = DeterministicSampler(b"e2e-zero-pad-seed")
        public_params = client.setup(setup_sampler)
        server = Server(small_db, public_params)

        # Query an index beyond the database (should be zero-padded)
        # Index 4 is the first empty slot
        recovered = _roundtrip(client, server, 4)
        expected_zeros = [0] * params.n2
        assert recovered == expected_zeros, (
            f"Index 4 (zero-padded): expected all zeros, got {recovered}"
        )


class TestProtocolConformance:
    """Verify Server conforms to PIRServer protocol interface."""

    def test_server_conforms_to_protocol(self) -> None:
        """isinstance(server, PIRServer) is True."""
        client, server, _, _ = _create_e2e_setup()
        assert isinstance(server, PIRServer), (
            "Server does not conform to PIRServer protocol"
        )
