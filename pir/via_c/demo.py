#!/usr/bin/env python3
"""VIA-C PIR demo: end-to-end usage with timing and communication sizes.

Demonstrates the VIA-C PIR protocol with toy or realistic parameters,
reports timing for each protocol phase, and computes communication sizes
using formula-based size computation.

Usage:
    python3 demo.py                   # Toy params, 1 query
    python3 demo.py --queries 3       # Toy params, 3 queries
    python3 demo.py --realistic       # Realistic params (slow)
    python3 demo.py --verbose         # Show 7-step Answer pipeline timing
"""

from __future__ import annotations

import argparse
import time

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
from pir.primitives.sampling import DeterministicSampler
from pir.via_c import (
    Client,
    Server,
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
)
from pir.via_c.sizes import (
    answer_size_bits,
    public_param_size_bits,
    query_size_bits,
    query_size_bits_uncompressed,
)


# =============================================================================
# Formatting Utilities
# =============================================================================


def format_bytes(bits: int) -> str:
    """Format bit count as human-readable byte size.

    Args:
        bits: Size in bits.

    Returns:
        Formatted string with B/KiB/MiB/GiB suffix.
    """
    n = (bits + 7) // 8  # convert to bytes
    if n >= 1024 * 1024 * 1024:
        return f"{n / (1024**3):.2f} GiB"
    if n >= 1024 * 1024:
        return f"{n / (1024**2):.2f} MiB"
    if n >= 1024:
        return f"{n / 1024:.2f} KiB"
    return f"{n} B"


def format_time(seconds: float) -> str:
    """Format duration with appropriate unit.

    Args:
        seconds: Duration in seconds.

    Returns:
        Formatted string with s/ms/us suffix.
    """
    if seconds >= 1:
        return f"{seconds:.2f}s"
    if seconds >= 0.001:
        return f"{seconds * 1000:.2f}ms"
    return f"{seconds * 1_000_000:.1f}us"


# =============================================================================
# Pipeline helpers for verbose mode
# =============================================================================


def _mod_switch_rgsw(rgsw: RGSWCiphertext, q_dst: int) -> RGSWCiphertext:
    """Mod-switch all RLWE ciphertexts within an RGSW to q_dst."""
    def _switch_rlev(rlev: RLevCiphertext) -> RLevCiphertext:
        switched = [mod_switch(ct, q_dst) for ct in rlev.samples]
        return RLevCiphertext(samples=tuple(switched))  # type: ignore[arg-type]
    return RGSWCiphertext(
        neg_s_m=_switch_rlev(rgsw.neg_s_m),
        m=_switch_rlev(rgsw.m),
    )


def _answer_verbose(
    server: Server,
    query: "CompressedQuery",  # noqa: F821
    pp: "PublicParams",  # noqa: F821
) -> tuple["CompressedAnswer", list[tuple[str, float]]]:  # noqa: F821
    """Execute the 7-step Answer pipeline with per-step timing.

    Re-implements server.answer() with timing around each step.
    Used only for --verbose mode demonstration.

    Args:
        server: Initialized Server (provides encoded database).
        query: Compressed query from the client.
        pp: Public parameters.

    Returns:
        Tuple of (CompressedAnswer, list of (step_name, duration) pairs).
    """
    from pir.via_c.params import CompressedAnswer

    params = pp.params
    n1, n2, p = params.n1, params.n2, params.p
    q1, q2, q3, q4 = params.q1, params.q2, params.q3, params.q4
    base1, depth1 = params.gadget_base_1, params.gadget_depth_1
    base2, depth2 = params.gadget_base_2, params.gadget_depth_2
    base_rsk, depth_rsk = params.gadget_base_rsk, params.gadget_depth_rsk
    I, J = pp.num_rows, pp.num_cols

    timings: list[tuple[str, float]] = []

    # Step 1: QueryDecomp
    t0 = time.perf_counter()
    decompressed = query_decomp(
        query.ciphertexts, pp.query_comp_key,
        I, J, n1, n2, q1,
        base1, depth1,
        base1, depth1,
        pp.ck_base, pp.ck_depth,
    )
    timings.append(("QueryDecomp", time.perf_counter() - t0))

    # Step 2: DMux
    t0 = time.perf_counter()
    delta = -(-q1 // p)
    trivial_ct = RLWECiphertext(
        mask=PolynomialRing.zero(n1, q1),
        body=PolynomialRing.from_coefficients([delta], n1, q1),
    )
    dmux_results = dmux_tree(
        list(decompressed.dmux_bits), trivial_ct, base1, depth1
    )
    timings.append(("DMux", time.perf_counter() - t0))

    # Step 3: ModSwitch
    t0 = time.perf_counter()
    c_switched = [mod_switch(ct, q2) for ct in dmux_results]
    timings.append(("ModSwitch", time.perf_counter() - t0))

    # Step 4: FirstDim
    t0 = time.perf_counter()
    first_dim_results: list[RLWECiphertext] = []
    for j in range(J):
        acc_mask = PolynomialRing.zero(n1, q2)
        acc_body = PolynomialRing.zero(n1, q2)
        for i in range(I):
            db_q2 = PolynomialRing.from_coefficients(
                server._encoded_db[i][j].coefficients, n1, q2  # noqa: SLF001
            )
            acc_mask = acc_mask + c_switched[i].mask * db_q2
            acc_body = acc_body + c_switched[i].body * db_q2
        first_dim_results.append(RLWECiphertext(mask=acc_mask, body=acc_body))
    timings.append(("FirstDim", time.perf_counter() - t0))

    # Step 5: CMux
    t0 = time.perf_counter()
    cmux_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.cmux_bits]
    selected = cmux_tree(cmux_bits_q2, first_dim_results, base2, depth2)
    timings.append(("CMux", time.perf_counter() - t0))

    # Step 6: CRot
    t0 = time.perf_counter()
    crot_bits_q2 = [_mod_switch_rgsw(b, q2) for b in decompressed.crot_bits]
    rotated = selected
    for i, bit in enumerate(crot_bits_q2):
        rot_ct = rotate(rotated, n1 - (1 << i))
        neg_rot_ct = RLWECiphertext(
            mask=-rot_ct.mask,
            body=-rot_ct.body,
        )
        rotated = cmux(bit, rotated, neg_rot_ct, base2, depth2)
    timings.append(("CRot", time.perf_counter() - t0))

    # Step 7: RespComp
    t0 = time.perf_counter()
    compressed = resp_comp(
        rotated, pp.ring_switch_key,
        q3, q4, base_rsk, depth_rsk,
    )
    timings.append(("RespComp", time.perf_counter() - t0))

    return CompressedAnswer(ciphertext=compressed), timings


# =============================================================================
# Demo
# =============================================================================


def run_demo(realistic: bool, verbose: bool, num_queries: int) -> None:
    """Run the VIA-C PIR demo with timing and size reporting.

    Args:
        realistic: Use realistic params (n1=2048) instead of toy (n1=64).
        verbose: Show 7-step Answer pipeline timing breakdown.
        num_queries: Number of queries to execute.
    """
    # Select parameters
    if realistic:
        params = REALISTIC_PARAMS
        I, J = REALISTIC_I, REALISTIC_J
        ck_base, ck_depth = REALISTIC_CK_BASE, REALISTIC_CK_DEPTH
        mode = "realistic"
    else:
        params = TOY_PARAMS
        I, J = TOY_I, TOY_J
        ck_base, ck_depth = TOY_CK_BASE, TOY_CK_DEPTH
        mode = "toy"

    d = params.d
    N = I * J * d

    # Create database: N records, each n2 coefficients mod p
    database = [
        [(rec * params.n2 + c) % params.p for c in range(params.n2)]
        for rec in range(N)
    ]

    # Header
    print("=" * 60)
    print("VIA-C PIR Demo")
    print("=" * 60)
    print(f"Mode:            {mode}")
    print(f"Ring dimensions: n1={params.n1}, n2={params.n2}")
    print(f"Database:        {N} records ({I} rows x {J} cols x {d} slots)")
    print(f"Plaintext mod:   p={params.p}")
    print(f"Queries:         {num_queries}")
    print()

    # Setup
    client = Client(params)
    setup_sampler = DeterministicSampler(b"demo-setup")

    t0 = time.perf_counter()
    pp = client.setup(setup_sampler, I, J, ck_base, ck_depth)
    setup_time = time.perf_counter() - t0

    # Server init
    t0 = time.perf_counter()
    server = Server(database, pp)
    server_init_time = time.perf_counter() - t0

    # Queries
    query_indices = [0, N // 3, 2 * N // 3, N - 1]
    query_times: list[float] = []
    answer_times: list[float] = []
    recover_times: list[float] = []
    pipeline_timings: list[tuple[str, float]] | None = None

    for q_num in range(num_queries):
        idx = query_indices[q_num % len(query_indices)]
        q_sampler = DeterministicSampler(f"demo-query-{idx}".encode())

        # Query
        t0 = time.perf_counter()
        query = client.query(idx, q_sampler)
        query_times.append(time.perf_counter() - t0)

        # Answer
        if verbose:
            t0 = time.perf_counter()
            answer, step_timings = _answer_verbose(server, query, pp)
            answer_times.append(time.perf_counter() - t0)
            # Keep the last query's pipeline timing for display
            pipeline_timings = step_timings
        else:
            t0 = time.perf_counter()
            answer = server.answer(query)
            answer_times.append(time.perf_counter() - t0)

        # Recover
        t0 = time.perf_counter()
        recovered = client.recover(answer)
        recover_times.append(time.perf_counter() - t0)

        # Verify
        assert recovered == database[idx], (
            f"Query {q_num} (index {idx}): "
            f"expected {database[idx]}, got {recovered}"
        )

    # Timing section
    avg_query = sum(query_times) / len(query_times)
    avg_answer = sum(answer_times) / len(answer_times)
    avg_recover = sum(recover_times) / len(recover_times)

    print("Timing")
    print("-" * 40)
    print(f"  Setup:       {format_time(setup_time)}")
    print(f"  Server init: {format_time(server_init_time)}")
    print(f"  Query:       {format_time(avg_query)}"
          f"  (avg over {num_queries})")
    print(f"  Answer:      {format_time(avg_answer)}"
          f"  (avg over {num_queries})")
    print(f"  Recover:     {format_time(avg_recover)}"
          f"  (avg over {num_queries})")

    if verbose and pipeline_timings:
        print()
        print("  Answer Pipeline Breakdown (last query)")
        print("  " + "-" * 38)
        for step_name, step_time in pipeline_timings:
            print(f"    {step_name + ':':14s} {format_time(step_time)}")

    print()

    # Communication sizes section
    q_size = query_size_bits(params, I, J)
    q_size_raw = query_size_bits_uncompressed(params, I, J)
    a_size = answer_size_bits(params)
    pp_size = public_param_size_bits(params, ck_base, ck_depth)

    print("Communication Sizes")
    print("-" * 40)
    print(f"  Query (compressed):   {format_bytes(q_size['total_bits']):>10s}"
          f"  ({q_size['num_lwe_ciphertexts']}"
          f" body scalars + PRG seed)")
    print(f"  Query (uncompressed): {format_bytes(q_size_raw['total_bits']):>10s}"
          f"  ({q_size_raw['num_lwe_ciphertexts']}"
          f" full LWE ciphertexts)")
    print(f"  Answer:               {format_bytes(a_size['total_bits']):>10s}"
          f"  (1 RLWE in R_{{{params.n2},{params.q3}}})")
    print(f"  Public Params:        {format_bytes(pp_size['total_bits']):>10s}")
    print(f"    LWE-to-RLWE key:  "
          f"{format_bytes(pp_size['lwe_to_rlwe_key_bits']):>10s}")
    print(f"    RLWE-to-RGSW key: "
          f"{format_bytes(pp_size['rlwe_to_rgsw_key_bits']):>10s}")
    print(f"    Ring-switch key:  "
          f"{format_bytes(pp_size['ring_switch_key_bits']):>10s}")

    print()
    print(f"All {num_queries} quer{'y' if num_queries == 1 else 'ies'}"
          f" returned correct results.")


# =============================================================================
# CLI
# =============================================================================


def main() -> None:
    """Parse arguments and run the demo."""
    parser = argparse.ArgumentParser(
        description="VIA-C PIR demo: end-to-end usage with timing "
        "and communication sizes.",
    )
    parser.add_argument(
        "--realistic",
        action="store_true",
        default=False,
        help="Use realistic params (n1=2048, slow). Default: toy (n1=64).",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Show 7-step Answer pipeline timing breakdown.",
    )
    parser.add_argument(
        "--queries", "-n",
        type=int,
        default=1,
        help="Number of queries to run (default: 1).",
    )

    args = parser.parse_args()
    run_demo(args.realistic, args.verbose, args.queries)


if __name__ == "__main__":
    main()
