"""VIA PIR server: database encoding and 6-step Answer pipeline.

Implements: VIA Figure 4, server-side protocol operations.

The server encodes the database during construction and executes the
6-step Answer pipeline to process direct RGSW queries. The pipeline
composes existing primitives:

    1. DMux -- distribute c_rot to I row positions
    2. ModSwitch -- rescale from q1 to q2
    3. FirstDim -- plaintext-ciphertext inner product
    4. RingSwitch -- project each column from R_{n1,q2} to R_{n2,q2}
    5. CMux -- select column from J candidates in R_{n2,q2}
    6. Final ModSwitch -- asymmetric modswitch to (q3, q4)

SEC: VIA Figure 4, Answer algorithm (6-step pipeline).
DEV: VIA drops QueryDecomp (step 1) and CRot (step 6) from VIA-C,
adds per-column ring switch before CMux (step 4), and uses c_rot
from query as DMux seed (not trivial_ct).

Functions and classes:
    Server: VIA PIR server with __init__ (setup_db) and answer.
"""

from __future__ import annotations

from pir.primitives.ciphertext import RGSWCiphertext, RingSwitchKey, RLWECiphertext
from pir.primitives.gates import cmux_tree, dmux_tree
from pir.primitives.modswitch import mod_switch
from pir.primitives.ring import PolynomialRing
from pir.primitives.ring_switch import ring_switch
from pir.via.params import VIAAnswer, VIAPublicParams, VIAQuery, setup_db


# ---------------------------------------------------------------------------
# Pipeline helper functions (module-level for independent unit testing)
# ---------------------------------------------------------------------------


def _dmux_step(
    c_ctrl: list[RGSWCiphertext],
    c_rot: RLWECiphertext,
    base: int,
    depth: int,
) -> list[RLWECiphertext]:
    """Step 1: DMux -- distribute c_rot to I row positions.

    SEC: VIA Figure 4, step 1 -- DMux(C_ctrl, c_rot).
    DEV: c_rot is the root value (not trivial_ct as in VIA-C). VIA bakes
    the rotation into c_rot = RLWE_{S1}(X^{-gamma}), eliminating the
    CRot step entirely.

    Args:
        c_ctrl: LOG_ROW RGSW-encrypted control bits for row selection.
        c_rot: RLWE ciphertext used as DMux root (the query's c_rot).
        base: Gadget base B1 for large-ring operations.
        depth: Gadget depth l1 for large-ring operations.

    Returns:
        List of I = 2^LOG_ROW RLWE ciphertexts at q1.
    """
    return dmux_tree(c_ctrl, c_rot, base, depth)


def _mod_switch_step(
    cts: list[RLWECiphertext],
    q_dst: int,
) -> list[RLWECiphertext]:
    """Step 2: ModSwitch -- rescale each ciphertext from q1 to q2.

    SEC: VIA Figure 4, step 2 -- ModSwitch_{q2,q2}.

    Applies symmetric modulus switching to each ciphertext in the list.
    Both mask and body are scaled to q_dst.

    Args:
        cts: List of RLWE ciphertexts at modulus q1.
        q_dst: Target modulus q2.

    Returns:
        List of RLWE ciphertexts at modulus q_dst.
    """
    return [mod_switch(ct, q_dst) for ct in cts]


def _first_dim(
    c_switched: list[RLWECiphertext],
    encoded_db: list[list[PolynomialRing]],
    num_rows: int,
    num_cols: int,
    n1: int,
    q2: int,
) -> list[RLWECiphertext]:
    """Step 3: FirstDim -- plaintext-ciphertext inner product.

    SEC: VIA Figure 4, step 3 -- FirstDim.

    For each column j: c_j^(2) = sum_{i in [I]} c_i^(1) * db[i,j].
    Database polynomials are lifted from R_{n1,p} to R_{n1,q2} before
    multiplication to ensure compatible modulus arithmetic.

    Args:
        c_switched: I RLWE ciphertexts at modulus q2 (from _mod_switch_step).
        encoded_db: I x J matrix of PolynomialRing elements in R_{n1,p}.
        num_rows: Number of rows I.
        num_cols: Number of columns J.
        n1: Large ring degree.
        q2: Target modulus.

    Returns:
        J RLWE ciphertexts at modulus q2, one per column.
    """
    results: list[RLWECiphertext] = []
    for j in range(num_cols):
        acc_mask = PolynomialRing.zero(n1, q2)
        acc_body = PolynomialRing.zero(n1, q2)
        for i in range(num_rows):
            # Lift db[i,j] from R_{n1,p} to R_{n1,q2}
            db_q2 = PolynomialRing.from_coefficients(
                encoded_db[i][j].coefficients, n1, q2
            )
            acc_mask = acc_mask + c_switched[i].mask * db_q2
            acc_body = acc_body + c_switched[i].body * db_q2
        results.append(RLWECiphertext(mask=acc_mask, body=acc_body))
    return results


def _ring_switch_cols(
    cts: list[RLWECiphertext],
    rsk: RingSwitchKey,
    base: int,
    depth: int,
) -> list[RLWECiphertext]:
    """Step 4: RingSwitch -- project each column from R_{n1,q2} to R_{n2,q2}.

    SEC: VIA Figure 4, step 4 -- RingSwitch(rsk, c_j^(2)) for each j in [J].
    DEV: VIA ring-switches BEFORE CMux (unlike VIA-C which ring-switches
    inside RespComp AFTER CRot). This is the key structural difference.

    Args:
        cts: J RLWE ciphertexts in R_{n1,q2}.
        rsk: Ring-switching key from VIAQuery.ring_switch_key.
        base: Gadget base for ring switch (gadget_base_rsk).
        depth: Gadget depth for ring switch (gadget_depth_rsk).

    Returns:
        J RLWE ciphertexts in R_{n2,q2}.
    """
    return [ring_switch(ct, rsk, base, depth) for ct in cts]


def _cmux_step(
    c_sel: list[RGSWCiphertext],
    candidates: list[RLWECiphertext],
    base: int,
    depth: int,
) -> RLWECiphertext:
    """Step 5: CMux -- select column from J candidates in R_{n2,q2}.

    SEC: VIA Figure 4, step 5 -- CMux(C_sel, (c_j^(3))_{j in J}).
    DEV: c_sel already at q2 (S2 generated at q2 in client.py) -- no
    _mod_switch_rgsw needed (unlike VIA-C).

    CRITICAL: Uses base2/depth2 (small ring gadget params), NOT
    base1/depth1 (large ring gadget). CMux operates in R_{n2,q2}.

    Args:
        c_sel: LOG_COL RGSW-encrypted select bits at n2/q2.
        candidates: J RLWE ciphertexts in R_{n2,q2}.
        base: Gadget base B2 for small-ring operations.
        depth: Gadget depth l2 for small-ring operations.

    Returns:
        Single RLWE ciphertext in R_{n2,q2} (the selected column).
    """
    return cmux_tree(c_sel, candidates, base, depth)


def _final_mod_switch(
    ct: RLWECiphertext,
    q3: int,
    q4: int,
) -> VIAAnswer:
    """Step 6: Final ModSwitch -- asymmetric modswitch to (q3, q4).

    SEC: VIA Figure 4, step 6 -- ModSwitch_{q3,q4}(ans').

    Applies asymmetric modulus switching: mask scaled to q3, body scaled
    to q4. The result is wrapped in a VIAAnswer for return to the client.

    Args:
        ct: RLWE ciphertext in R_{n2,q2} (from _cmux_step).
        q3: Target modulus for the mask.
        q4: Target modulus for the body.

    Returns:
        VIAAnswer wrapping the asymmetric ModSwitchedCiphertext.
    """
    ms_ct = mod_switch(ct, q3, q4)
    return VIAAnswer(answer=ms_ct)


# ---------------------------------------------------------------------------
# Server class
# ---------------------------------------------------------------------------


class Server:
    """VIA PIR server.

    SEC: VIA Figure 4, Server operations (Answer with 6-step pipeline).

    The server encodes the database during construction via setup_db and
    processes direct RGSW queries through the 6-step Answer pipeline.

    Args:
        database: List of N records, each a list of n2 int coefficients mod p.
        public_params: Public parameters from the client's setup phase.
    """

    def __init__(
        self,
        database: list[list[int]],
        public_params: VIAPublicParams,
    ) -> None:
        """Encode database and store public parameters.

        SEC: VIA Figure 3, database structure.

        Args:
            database: List of N records, each a list of n2 int coefficients mod p.
            public_params: Public parameters containing params and layout.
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

    def answer(self, query: VIAQuery) -> VIAAnswer:
        """Execute the 6-step VIA Answer pipeline.

        SEC: VIA Figure 4, Answer algorithm.

        Pipeline steps:
        1. DMux: Distribute c_rot to I row positions
        2. ModSwitch: Rescale each from q1 to q2
        3. FirstDim: Plaintext-ciphertext inner product (one result per column)
        4. RingSwitch: Project each column from R_{n1,q2} to R_{n2,q2}
        5. CMux: Select the target column from J candidates in R_{n2,q2}
        6. Final ModSwitch: Asymmetric modswitch to (q3, q4)

        Args:
            query: VIAQuery from the client with c_rot, c_ctrl, c_sel, RSK.

        Returns:
            VIAAnswer containing the asymmetric-moduli result ciphertext.
        """
        pp = self._public_params
        params = pp.params
        n1 = params.n1
        q1, q2, q3, q4 = params.q1, params.q2, params.q3, params.q4
        base1, depth1 = params.gadget_base_1, params.gadget_depth_1
        base2, depth2 = params.gadget_base_2, params.gadget_depth_2
        base_rsk, depth_rsk = params.gadget_base_rsk, params.gadget_depth_rsk
        I, J = pp.num_rows, pp.num_cols

        # ---------------------------------------------------------------
        # Step 1: DMux
        # SEC: VIA Figure 4, step 1 -- DMux(C_ctrl, c_rot)
        # ---------------------------------------------------------------
        dmux_results = _dmux_step(query.c_ctrl, query.c_rot, base1, depth1)

        # ---------------------------------------------------------------
        # Step 2: ModSwitch q1 -> q2 (symmetric)
        # SEC: VIA Figure 4, step 2 -- ModSwitch_{q2,q2}
        # ---------------------------------------------------------------
        c_switched = _mod_switch_step(dmux_results, q2)

        # ---------------------------------------------------------------
        # Step 3: FirstDim
        # SEC: VIA Figure 4, step 3 -- First Dimension inner product
        # ---------------------------------------------------------------
        first_dim_results = _first_dim(
            c_switched, self._encoded_db, I, J, n1, q2
        )

        # ---------------------------------------------------------------
        # Step 4: RingSwitch (before CMux -- SRV-02)
        # SEC: VIA Figure 4, step 4 -- RingSwitch(rsk, c_j^(2))
        # DEV: VIA ring-switches BEFORE CMux (unlike VIA-C)
        # ---------------------------------------------------------------
        ring_switched = _ring_switch_cols(
            first_dim_results, query.ring_switch_key, base_rsk, depth_rsk
        )

        # ---------------------------------------------------------------
        # Step 5: CMux column selection in R_{n2,q2}
        # SEC: VIA Figure 4, step 5 -- CMux(C_sel, (c_j^(3))_{j in J})
        # DEV: c_sel already at q2 -- no mod-switching needed
        # ---------------------------------------------------------------
        selected = _cmux_step(query.c_sel, ring_switched, base2, depth2)

        # ---------------------------------------------------------------
        # Step 6: Final asymmetric modswitch
        # SEC: VIA Figure 4, step 6 -- ModSwitch_{q3,q4}(ans')
        # ---------------------------------------------------------------
        return _final_mod_switch(selected, q3, q4)
