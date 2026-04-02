"""VIA PIR client: Setup, Query, and Recover operations.

Implements: VIA Figure 4, client-side protocol operations.

The client generates fresh per-query key material (S1, S2, RSK),
constructs a VIAQuery with direct RGSW ciphertexts, and recovers
plaintext from VIAAnswer using asymmetric-moduli decryption.

SEC: VIA Figure 4, Client operations (Setup, Query, Recover).

Functions and classes:
    Client: VIA PIR client with setup, query, recover methods.
"""

from __future__ import annotations

import math

from pir.primitives.ciphertext import SecretKey
from pir.primitives.params import PIRParams
from pir.primitives.resp_comp import _rekey
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_switch import gen_rsk
from pir.primitives.rlwe import (
    decrypt_asymmetric,
    encode,
    encrypt,
    encrypt_rgsw,
    keygen,
)
from pir.primitives.sampling import DeterministicSampler
from pir.via.params import VIAAnswer, VIAPublicParams, VIAQuery


class Client:
    """VIA PIR client.

    SEC: VIA Figure 4, client-side operations.

    The client generates fresh key material per query:
    - S1: key for large ring R_{n1,q1} (control bits, c_rot)
    - S2: key for small ring R_{n2,q2} (select bits, recovery)
    - RSK: ring-switching key from S1 to S2 at q2

    VIA eliminates offline communication: setup() returns inert
    VIAPublicParams (params + layout dimensions only, no key material).

    Usage:
        client = Client(params, num_rows, num_cols)
        pp = client.setup(sampler)
        query = client.query(index, sampler)
        # ... send query to server, receive answer ...
        record = client.recover(answer)

    Args:
        params: PIR scheme parameters (ring dimensions, moduli, etc.).
        num_rows: Number of rows I in the database matrix.
        num_cols: Number of columns J in the database matrix.
    """

    def __init__(self, params: PIRParams, num_rows: int, num_cols: int) -> None:
        self._params = params
        self._num_rows = num_rows
        self._num_cols = num_cols
        self._sk1: SecretKey | None = None
        self._sk2: SecretKey | None = None
        self._setup_done: bool = False
        self._error_dist: str = "ternary"
        self._error_sigma: float | None = None

    def setup(self, sampler: DeterministicSampler) -> VIAPublicParams:
        """Package parameters and layout as VIAPublicParams.

        SEC: VIA Figure 4, Setup -- no crypto, just package params.

        VIA eliminates offline communication: no keys are generated
        during setup. Keys are generated fresh per-query in query().

        Args:
            sampler: Deterministic sampler (accepted for PIRClient
                protocol conformance; not consumed).

        Returns:
            VIAPublicParams with params, num_rows, num_cols.
        """
        # Determine error distribution from params
        p = self._params
        self._error_dist = "gaussian" if p.error_sigma is not None else "ternary"
        self._error_sigma = p.error_sigma
        self._setup_done = True
        return VIAPublicParams(
            params=p,
            num_rows=self._num_rows,
            num_cols=self._num_cols,
        )

    def query(self, index: int, sampler: DeterministicSampler) -> VIAQuery:
        """Generate fresh keys and construct VIA query for database index.

        SEC: VIA Figure 4, Query.

        Generates fresh S1, S2, RSK per query (no key reuse).
        Decomposes index into (alpha, beta, gamma) and encrypts:
        - c_rot: RLWE_{S1}(Delta * X^{-gamma}) in R_{n1,q1}
        - C_ctrl: LOG_ROW RGSW ciphertexts of alpha bits under S1/q1
        - C_sel: LOG_COL RGSW ciphertexts of rev(beta) bits under S2/q2

        Args:
            index: Flat database index to query.
            sampler: Deterministic sampler for reproducible key generation
                and encryption.

        Returns:
            VIAQuery with c_rot, c_ctrl, c_sel, ring_switch_key.

        Raises:
            RuntimeError: If setup() has not been called.
        """
        if not self._setup_done:
            raise RuntimeError("Client.setup() must be called before query()")

        p = self._params
        d = p.d  # n1 // n2, intra-cell record count

        # --- Index decomposition ---
        # SEC: VIA Figure 4, idx = gamma * I * J + alpha * J + beta
        alpha = (index % (self._num_rows * self._num_cols)) // self._num_cols
        beta = index % self._num_cols
        gamma = index // (self._num_rows * self._num_cols)

        # --- Key generation (fresh per query) ---
        # Step 1: Generate S1 -- key for large ring R_{n1,q1}
        # SEC: VIA Figure 4, S1 <- KeyGen(n1, q1)
        s1_kwargs: dict[str, float | int] = {}
        if p.key_dist_1 == "gaussian":
            assert p.key_sigma_1 is not None
            s1_kwargs["sigma"] = p.key_sigma_1
        sk1 = keygen(sampler, p.n1, p.q1, p.key_dist_1, **s1_kwargs)
        self._sk1 = sk1

        # Step 2: Generate S2 -- key for small ring R_{n2,q2}
        # SEC: VIA Figure 4, S2 <- KeyGen(n2, q2)
        # DEV: VIA uses q2 (not q3 as in VIA-C). S2 reduced to q3 at decode time.
        s2_kwargs: dict[str, float | int] = {"bound": p.key_bound_2}
        if p.key_dist_2 == "gaussian":
            assert p.key_sigma_2 is not None
            s2_kwargs["sigma"] = p.key_sigma_2
        sk2 = keygen(sampler, p.n2, p.q2, p.key_dist_2, **s2_kwargs)
        self._sk2 = sk2

        # Step 3: Generate ring-switching key from S1 to S2 at q2
        # SEC: VIA Figure 4, rsk <- GenRSK(S1, S2, q2)
        # DEV: VIA uses q2 for RSK (not q3 as in VIA-C)
        sk1_q2 = _rekey(sk1, p.q2)
        rsk = gen_rsk(
            sk1_q2, sk2, sampler,
            p.n2, p.q2,
            p.gadget_base_rsk, p.gadget_depth_rsk,
            self._error_dist, self._error_sigma,
        )

        # --- c_rot construction ---
        # SEC: VIA Figure 4, c_rot <- RLWE_{S1}(Delta * X^{-gamma})
        # X^{-gamma} = -X^{n1 - gamma} in negacyclic ring (X^{n1} = -1)
        if gamma == 0:
            # X^0 = 1, the constant polynomial
            msg = PolynomialRing.from_coefficients([1], p.n1, p.p)
        else:
            # X^{-gamma} = -X^{n1 - gamma}
            coeffs = [0] * p.n1
            coeffs[p.n1 - gamma] = p.p - 1  # -1 mod p
            msg = PolynomialRing.from_coefficients(coeffs, p.n1, p.p)
        encoded_crot = encode(msg, p.q1, p.p)
        c_rot = encrypt(
            encoded_crot, sk1, sampler, p.n1, p.q1,
            self._error_dist, self._error_sigma,
        )

        # --- C_ctrl construction ---
        # SEC: VIA Figure 4, C_ctrl <- RGSW_{S1}(alpha_bits)
        # alpha_bits: MSB-first binary decomposition of row index alpha
        log_row = int(math.log2(self._num_rows))
        alpha_bits = [(alpha >> (log_row - 1 - i)) & 1 for i in range(log_row)]

        c_ctrl = []
        for bit_val in alpha_bits:
            bit_msg = PolynomialRing.from_coefficients([bit_val], p.n1, p.q1)
            rgsw = encrypt_rgsw(
                bit_msg, sk1, sampler, p.n1, p.q1,
                p.gadget_base_1, p.gadget_depth_1,
                self._error_dist, self._error_sigma,
            )
            c_ctrl.append(rgsw)

        # --- C_sel construction ---
        # SEC: VIA Figure 4, C_sel <- RGSW_{S2}(rev(beta))
        # beta_bits: MSB-first, then REVERSED for CMux tree Algorithm 1
        log_col = int(math.log2(self._num_cols))
        beta_bits = [(beta >> (log_col - 1 - i)) & 1 for i in range(log_col)]
        beta_bits_rev = beta_bits[::-1]

        c_sel = []
        for bit_val in beta_bits_rev:
            bit_msg = PolynomialRing.from_coefficients([bit_val], p.n2, p.q2)
            rgsw = encrypt_rgsw(
                bit_msg, sk2, sampler, p.n2, p.q2,
                p.gadget_base_2, p.gadget_depth_2,
                self._error_dist, self._error_sigma,
            )
            c_sel.append(rgsw)

        return VIAQuery(
            c_rot=c_rot,
            c_ctrl=c_ctrl,
            c_sel=c_sel,
            ring_switch_key=rsk,
        )

    def recover(self, answer: VIAAnswer) -> list[int]:
        """Decrypt VIA answer to recover plaintext record.

        SEC: VIA Figure 4, Recover.

        Uses the stored S2 (from most recent query() call) to decrypt
        the asymmetric-moduli answer ciphertext.

        DEV: recover() corresponds to the MOST RECENT query() call.
        Calling query() again before recover() overwrites S2.

        Args:
            answer: VIAAnswer from the server.

        Returns:
            Plaintext record as list[int] coefficients mod p.

        Raises:
            RuntimeError: If query() has not been called.
        """
        if self._sk2 is None:
            raise RuntimeError("Client.query() must be called before recover()")

        p = self._params
        # SEC: VIA Figure 7, RespCompRecover with asymmetric moduli
        plaintext_poly = decrypt_asymmetric(
            answer.answer, self._sk2, p.q3, p.q4, p.p,
        )
        return plaintext_poly.coefficients
