"""VIA-C PIR server: database encoding and 7-step Answer pipeline.

Implements: VIA-C Figure 8, server-side protocol operations.

The server encodes the database during construction and executes the
7-step Answer pipeline to process compressed queries. The pipeline
composes all Phase 1-7 primitives:

    1. QueryDecomp -- decompress LWE query to RGSW bits
    2. DMux -- distribute Delta to I row positions
    3. ModSwitch -- rescale from q1 to q2
    4. FirstDim -- plaintext-ciphertext inner product
    5. CMux -- select column from J candidates
    6. CRot -- controlled rotation for sub-record extraction
    7. RespComp -- compress answer via modswitch + ring switch

SEC: VIA-C Figure 8, Answer algorithm (7-step pipeline).

Functions and classes:
    Server: VIA-C PIR server with __init__ (setup_db) and answer.
"""

from __future__ import annotations

from pir.primitives.ciphertext import (
    RGSWCiphertext,
    RLevCiphertext,
    RLWECiphertext,
)
from pir.primitives.gates import cmux, cmux_tree, dmux_tree, rotate
from pir.primitives.modswitch import mod_switch
from pir.primitives.query_comp import query_decomp
from pir.primitives.resp_comp import resp_comp
from pir.primitives.ring import PolynomialRing
from pir.via_c.params import CompressedAnswer, CompressedQuery, PublicParams, setup_db


def _mod_switch_rgsw(rgsw: RGSWCiphertext, q_dst: int) -> RGSWCiphertext:
    """Mod-switch all RLWE ciphertexts within an RGSW from current modulus to q_dst.

    Each RGSW contains two RLev components (neg_s_m and m), each containing
    multiple RLWE samples. All RLWE ciphertexts are mod-switched individually.

    SEC: VIA Figure 6, QueryDecomp specifies sel/rot bits mod-switched to q2.

    Args:
        rgsw: RGSW ciphertext at some modulus q_src.
        q_dst: Target modulus.

    Returns:
        RGSW ciphertext with all components mod-switched to q_dst.
    """
    def _switch_rlev(rlev: RLevCiphertext) -> RLevCiphertext:
        switched = [mod_switch(ct, q_dst) for ct in rlev.samples]
        return RLevCiphertext(samples=tuple(switched))

    return RGSWCiphertext(
        neg_s_m=_switch_rlev(rgsw.neg_s_m),
        m=_switch_rlev(rgsw.m),
    )


class Server:
    """VIA-C PIR server.

    SEC: VIA-C Figure 8, Server operations (Answer with 7-step pipeline).

    The server encodes the database during construction via setup_db and
    processes compressed queries through the 7-step Answer pipeline.

    Args:
        database: List of N records, each a list of n2 int coefficients mod p.
        public_params: Public parameters from the client's setup phase.
    """

    def __init__(
        self,
        database: list[list[int]],
        public_params: PublicParams,
    ) -> None:
        """Encode database and store public parameters.

        SEC: VIA Figure 3, database structure.

        Args:
            database: List of N records, each a list of n2 int coefficients mod p.
            public_params: Public parameters containing keys, params, and layout.
        """
        self._public_params = public_params
        pp = public_params
        params = pp.params

        # SEC: VIA Figure 3, SetupDB -- encode database as I x J matrix
        self._encoded_db = setup_db(
            database,
            pp.num_rows,
            pp.num_cols,
            params.n1,
            params.n2,
            params.p,
        )

    def answer(self, query: CompressedQuery) -> CompressedAnswer:
        """Execute the 7-step VIA-C Answer pipeline.

        SEC: VIA-C Figure 8, Answer algorithm.

        Pipeline steps:
        1. QueryDecomp: Decompress LWE query to RGSW control/select/rotation bits
        2. DMux: Distribute trivial encryption of Delta to I row positions
        3. ModSwitch: Rescale each from q1 to q2
        4. FirstDim: Plaintext-ciphertext inner product (one result per column)
        5. CMux: Select the target column from J candidates
        6. CRot: Controlled rotation for sub-record extraction
        7. RespComp: Compress answer via modswitch + ring switch

        Args:
            query: Compressed query from the client.

        Returns:
            CompressedAnswer containing the compressed result ciphertext.
        """
        pp = self._public_params
        params = pp.params
        n1, n2, p = params.n1, params.n2, params.p
        q1, q2, q3, q4 = params.q1, params.q2, params.q3, params.q4
        base1, depth1 = params.gadget_base_1, params.gadget_depth_1
        base2, depth2 = params.gadget_base_2, params.gadget_depth_2
        base_rsk, depth_rsk = params.gadget_base_rsk, params.gadget_depth_rsk
        I, J = pp.num_rows, pp.num_cols

        # ---------------------------------------------------------------
        # Step 1: QueryDecomp
        # SEC: VIA-C Figure 8, step 1 -- decompress LWE query to RGSW bits
        # ---------------------------------------------------------------
        decompressed = query_decomp(
            query.ciphertexts, pp.query_comp_key,
            I, J, n1, n2, q1,
            base1, depth1,       # RGSW gadget params
            base1, depth1,       # conv params (same as RGSW for simplicity)
            pp.ck_base, pp.ck_depth,  # conversion key params
        )

        # ---------------------------------------------------------------
        # Step 2: DMux
        # SEC: VIA-C Figure 8, step 2 -- "DMux(C_ctrl, ceil(q1/p))"
        # OPT: Trivial ciphertext avoids server needing client secret key.
        # A trivial RLWE ciphertext (0, Delta) is valid under any key
        # with zero noise.
        # ---------------------------------------------------------------
        delta = -(-q1 // p)  # ceil(q1/p) -- project convention
        trivial_ct = RLWECiphertext(
            mask=PolynomialRing.zero(n1, q1),
            body=PolynomialRing.from_coefficients([delta], n1, q1),
        )
        dmux_results = dmux_tree(
            list(decompressed.dmux_bits), trivial_ct, base1, depth1
        )
        # dmux_results: list of I RLWE ciphertexts at q1

        # ---------------------------------------------------------------
        # Step 3: ModSwitch
        # SEC: VIA-C Figure 8, step 3 -- ModSwitch each from q1 to q2
        # ---------------------------------------------------------------
        c_switched = [mod_switch(ct, q2) for ct in dmux_results]

        # ---------------------------------------------------------------
        # Step 4: FirstDim (inline)
        # SEC: VIA-C Figure 4/8, step 4 -- First Dimension inner product
        # For each column j: c_j^(2) = sum_i c_i * db[i,j]
        # OPT: Plaintext-ciphertext multiply -- no homomorphic encryption
        # needed for db values. The db polynomial coefficients are in
        # [0, p) and lifted to R_{n1,q2} for compatible arithmetic.
        # ---------------------------------------------------------------
        first_dim_results: list[RLWECiphertext] = []
        for j in range(J):
            acc_mask = PolynomialRing.zero(n1, q2)
            acc_body = PolynomialRing.zero(n1, q2)
            for i in range(I):
                # Lift db[i,j] from R_{n1,p} to R_{n1,q2}
                db_q2 = PolynomialRing.from_coefficients(
                    self._encoded_db[i][j].coefficients, n1, q2
                )
                acc_mask = acc_mask + c_switched[i].mask * db_q2
                acc_body = acc_body + c_switched[i].body * db_q2
            first_dim_results.append(RLWECiphertext(mask=acc_mask, body=acc_body))

        # ---------------------------------------------------------------
        # Step 5: CMux
        # SEC: VIA-C Figure 8, step 5 -- CMux column selection
        # The sel RGSW bits must be mod-switched from q1 to q2 to match
        # the FirstDim ciphertexts.
        # SEC: VIA Figure 6, mod-switch sel and rot RGSW bits from q1 to q2
        # ---------------------------------------------------------------
        cmux_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.cmux_bits]
        selected = cmux_tree(cmux_bits_q2, first_dim_results, base2, depth2)

        # ---------------------------------------------------------------
        # Step 6: CRot (negative rotation for slot extraction)
        # SEC: VIA-C Figure 8, step 6 -- Controlled rotation
        # The rot RGSW bits must also be mod-switched from q1 to q2.
        #
        # The CRot multiplies the ciphertext by X^{-gamma} to bring
        # the target sub-record (at slot gamma) to slot 0 for
        # extraction by ring_switch (project_at slot 0).
        #
        # In the negacyclic ring R_{n1} = Z[X]/(X^{n1}+1):
        #   X^{-2^i} = -X^{n1-2^i}
        # So rotation by X^{-2^i} equals negation of rotate(ct, n1-2^i).
        # The CMux absorbs the negation: when bit=1, select the negated
        # rotated version.
        #
        # SEC: pi_0(M * X^{-gamma}) = f_gamma (algebraic identity for
        # interleaved embedding, no negacyclic wrapping on slot 0 extraction).
        # ---------------------------------------------------------------
        crot_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.crot_bits]
        rotated = selected
        for i, bit in enumerate(crot_bits_q2):
            # X^{-2^i} = -X^{n1-2^i}: rotate then negate
            rot_ct = rotate(rotated, n1 - (1 << i))
            neg_rot_ct = RLWECiphertext(
                mask=-rot_ct.mask,
                body=-rot_ct.body,
            )
            rotated = cmux(bit, rotated, neg_rot_ct, base2, depth2)

        # ---------------------------------------------------------------
        # Step 7: RespComp
        # SEC: VIA-C Figure 8, step 7 -- Response compression
        # Compress from R_{n1,q2} to R_{n2,q3} via modswitch + ring switch.
        # ---------------------------------------------------------------
        compressed = resp_comp(
            rotated, pp.ring_switch_key,
            q3, q4, base_rsk, depth_rsk,
        )
        return CompressedAnswer(ciphertext=compressed)
