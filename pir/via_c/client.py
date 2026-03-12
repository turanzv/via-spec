"""VIA-C PIR client: Setup, Query, and Recover operations.

Implements: VIA-C Figure 8, client-side protocol operations.

The client generates cryptographic keys (Setup), compresses a database
index into LWE ciphertexts (Query), and decrypts the server's compressed
answer to recover the plaintext record (Recover).

SEC: VIA-C Figure 8, Client operations (Setup, Query, Recover).

Functions and classes:
    Client: VIA-C PIR client with setup, query, recover methods.
"""

from __future__ import annotations

from pir.primitives.ciphertext import SecretKey
from pir.primitives.params import PIRParams
from pir.primitives.query_comp import query_comp, query_comp_setup
from pir.primitives.resp_comp import resp_comp_recover, resp_comp_setup
from pir.primitives.rlwe import keygen
from pir.primitives.sampling import DeterministicSampler
from pir.via_c.params import CompressedAnswer, CompressedQuery, PublicParams


class Client:
    """VIA-C PIR client.

    SEC: VIA-C Figure 8, Client operations (Setup, Query, Recover).

    The client holds two secret keys:
    - S1: key for the large ring R_{n1,q1}, used in query compression
      and response decompression.
    - S2: key for the small ring R_{n2,q3}, used to decrypt the
      compressed answer after response compression.

    Usage:
        client = Client(params)
        pp = client.setup(sampler, num_rows, num_cols, ck_base, ck_depth)
        # ... send pp to server ...
        query = client.query(index, sampler)
        # ... send query to server, receive answer ...
        record = client.recover(answer)

    Args:
        params: PIR scheme parameters (ring dimensions, moduli, etc.).
    """

    def __init__(self, params: PIRParams) -> None:
        self._params = params
        self._sk1: SecretKey | None = None
        self._sk2: SecretKey | None = None
        self._num_rows: int = 0
        self._num_cols: int = 0
        self._error_dist: str = "ternary"
        self._error_sigma: float | None = None

    def setup(
        self,
        sampler: DeterministicSampler,
        num_rows: int,
        num_cols: int,
        ck_base: int,
        ck_depth: int,
    ) -> PublicParams:
        """Generate keys and public parameters.

        SEC: VIA-C Figure 8, Setup.

        Generates S1 (key for large ring R_{n1,q1}) and S2 (key for
        small ring R_{n2,q3}), then builds query compression and
        response compression keys.

        OPT: S2 generated at q3 modulus directly -- avoids cross-modulus
        key reduction during response decompression.

        Args:
            sampler: Deterministic sampler for reproducible key generation.
            num_rows: Number of rows I in the database matrix (DMux dimension).
            num_cols: Number of columns J in the database matrix (CMux dimension).
            ck_base: Conversion key gadget base for RLWE-to-RGSW conversion.
            ck_depth: Conversion key gadget depth for RLWE-to-RGSW conversion.

        Returns:
            PublicParams bundling all server-side key material and layout.
        """
        p = self._params

        # Step 1: Generate S1 -- key for large ring R_{n1,q1}
        # SEC: VIA-C Figure 8, Setup -- s, S1 <- KeyGen
        s1_kwargs: dict[str, float | int] = {}
        if p.key_dist_1 == "gaussian":
            assert p.key_sigma_1 is not None
            s1_kwargs["sigma"] = p.key_sigma_1
        self._sk1 = keygen(sampler, p.n1, p.q1, p.key_dist_1, **s1_kwargs)

        # Step 2: Generate S2 -- key for small ring R_{n2,q3}
        # SEC: VIA-C Figure 8, Setup -- S2 <- KeyGen
        s2_kwargs: dict[str, float | int] = {"bound": p.key_bound_2}
        if p.key_dist_2 == "gaussian":
            assert p.key_sigma_2 is not None
            s2_kwargs["sigma"] = p.key_sigma_2
        self._sk2 = keygen(
            sampler, p.n2, p.q3, p.key_dist_2, **s2_kwargs
        )

        # Determine error distribution from params
        error_dist = "gaussian" if p.error_sigma is not None else "ternary"
        error_sigma = p.error_sigma
        self._error_dist = error_dist
        self._error_sigma = error_sigma

        # Step 3: Query compression key material
        # SEC: VIA-C Figure 8, Setup -- pp_qck <- QueryCompSetup(S1)
        qck = query_comp_setup(
            self._sk1, sampler, p.n1, p.q1,
            p.gadget_base_1, p.gadget_depth_1,
            ck_base, ck_depth,
            error_dist, error_sigma,
        )

        # Step 4: Response compression key material (ring-switching key)
        # SEC: VIA-C Figure 8, Setup -- pp_rck <- RespCompSetup(S1, S2)
        # The RSK is generated at q3 modulus for ring switching
        rsk = resp_comp_setup(
            self._sk1, self._sk2, sampler,
            p.n2, p.q3,
            p.gadget_base_rsk, p.gadget_depth_rsk,
            error_dist, error_sigma,
        )

        # Store layout for query
        self._num_rows = num_rows
        self._num_cols = num_cols

        return PublicParams(
            query_comp_key=qck,
            ring_switch_key=rsk,
            params=p,
            num_rows=num_rows,
            num_cols=num_cols,
            ck_base=ck_base,
            ck_depth=ck_depth,
        )

    def query(self, index: int, sampler: DeterministicSampler) -> CompressedQuery:
        """Compress database index into LWE ciphertexts.

        SEC: VIA-C Figure 8, Query.

        Decomposes index into (alpha, beta, gamma) and encrypts as
        gadget-scaled LWE ciphertexts via query compression.

        Args:
            index: Flat database index to query.
            sampler: Deterministic sampler for reproducible encryption.

        Returns:
            CompressedQuery wrapping the list of LWE ciphertexts.

        Raises:
            RuntimeError: If setup() has not been called.
        """
        if self._sk1 is None:
            raise RuntimeError("Client.setup() must be called before query()")

        p = self._params
        # SEC: VIA-C Figure 8, Query -- qu <- QueryComp(index, S1, ...)
        ciphertexts = query_comp(
            index, self._sk1, sampler,
            self._num_rows, self._num_cols,
            p.n1, p.n2, p.q1,
            p.gadget_base_1, p.gadget_depth_1,
            self._error_dist, self._error_sigma,
        )
        return CompressedQuery(ciphertexts=ciphertexts)

    def recover(self, answer: CompressedAnswer) -> list[int]:
        """Decrypt compressed answer to recover plaintext record.

        SEC: VIA-C Figure 8, Recover.

        Uses the small secret key S2 to decrypt the compressed answer
        ciphertext (in R_{n2,q3}) and extract the plaintext coefficients.

        Args:
            answer: CompressedAnswer from the server.

        Returns:
            Plaintext record as list[int] coefficients mod p.

        Raises:
            RuntimeError: If setup() has not been called.
        """
        if self._sk2 is None:
            raise RuntimeError("Client.setup() must be called before recover()")

        p = self._params
        # SEC: VIA-C Figure 8, Recover -- d <- RespCompRecover(S2, ans)
        plaintext_poly = resp_comp_recover(
            answer.ciphertext, self._sk2, p.q3, p.p
        )
        return plaintext_poly.coefficients
