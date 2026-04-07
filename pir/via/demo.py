#!/usr/bin/env python3
"""VIA PIR demo: end-to-end usage with timing and communication sizes.

Demonstrates the VIA PIR protocol with toy or realistic parameters,
reports timing for each protocol phase, and computes communication sizes
using formula-based size computation.

VIA eliminates offline communication (public params = 0 B), unlike VIA-C
which requires key material exchange during setup.

Usage:
    python3 -m pir.via.demo               # Toy params, 1 query
    python3 -m pir.via.demo --queries 3    # Toy params, 3 queries
    python3 -m pir.via.demo --realistic    # Realistic params (slow)
    python3 -m pir.via.demo --verbose      # Show 6-step Answer pipeline timing
"""

from __future__ import annotations

import argparse
import time

from pir.primitives.sampling import DeterministicSampler
from pir.via import (
    Client, Server,
    TOY_PARAMS, TOY_I, TOY_J,
    REALISTIC_PARAMS, REALISTIC_I, REALISTIC_J,
)
from pir.via.server import (
    _dmux_step, _mod_switch_step, _first_dim,
    _ring_switch_cols, _cmux_step, _final_mod_switch,
)
from pir.via.sizes import answer_size_bits, public_param_size_bits, query_size_bits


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


def _answer_verbose(
    server: Server,
    query: object,
) -> tuple[object, list[tuple[str, float]]]:
    """Execute the 6-step Answer pipeline with per-step timing.

    Re-implements server.answer() with timing around each step.
    Used only for --verbose mode demonstration.

    Args:
        server: Initialized Server (provides encoded database).
        query: VIAQuery from the client.

    Returns:
        Tuple of (VIAAnswer, list of (step_name, duration) pairs).
    """
    pp = server._public_params
    params = pp.params
    timings: list[tuple[str, float]] = []

    # Step 1: DMux
    t0 = time.perf_counter()
    dmux_results = _dmux_step(
        query.c_ctrl, query.c_rot,
        params.gadget_base_1, params.gadget_depth_1,
    )
    timings.append(("DMux", time.perf_counter() - t0))

    # Step 2: ModSwitch
    t0 = time.perf_counter()
    c_switched = _mod_switch_step(dmux_results, params.q2)
    timings.append(("ModSwitch", time.perf_counter() - t0))

    # Step 3: FirstDim
    t0 = time.perf_counter()
    first_dim_results = _first_dim(
        c_switched, server._encoded_db,
        pp.num_rows, pp.num_cols, params.n1, params.q2,
    )
    timings.append(("FirstDim", time.perf_counter() - t0))

    # Step 4: RingSwitch
    t0 = time.perf_counter()
    ring_switched = _ring_switch_cols(
        first_dim_results, query.ring_switch_key,
        params.gadget_base_rsk, params.gadget_depth_rsk,
    )
    timings.append(("RingSwitch", time.perf_counter() - t0))

    # Step 5: CMux
    t0 = time.perf_counter()
    selected = _cmux_step(
        query.c_sel, ring_switched,
        params.gadget_base_2, params.gadget_depth_2,
    )
    timings.append(("CMux", time.perf_counter() - t0))

    # Step 6: FinalModSwitch
    t0 = time.perf_counter()
    answer = _final_mod_switch(selected, params.q3, params.q4)
    timings.append(("FinalModSwitch", time.perf_counter() - t0))

    return answer, timings


# =============================================================================
# Demo
# =============================================================================


def run_demo(realistic: bool, verbose: bool, num_queries: int) -> None:
    """Run the VIA PIR demo with timing and size reporting.

    Args:
        realistic: Use realistic params (n1=2048) instead of toy (n1=128).
        verbose: Show 6-step Answer pipeline timing breakdown.
        num_queries: Number of queries to execute.
    """
    # Select parameters
    if realistic:
        params = REALISTIC_PARAMS
        I, J = REALISTIC_I, REALISTIC_J
        mode = "realistic"
    else:
        params = TOY_PARAMS
        I, J = TOY_I, TOY_J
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
    print("VIA PIR Demo")
    print("=" * 60)
    print(f"Mode:            {mode}")
    print(f"Ring dimensions: n1={params.n1}, n2={params.n2}")
    print(f"Database:        {N} records ({I} rows x {J} cols x {d} slots)")
    print(f"Plaintext mod:   p={params.p}")
    print(f"Queries:         {num_queries}")
    print()

    # Setup (VIA: no offline communication)
    client = Client(params, I, J)
    setup_sampler = DeterministicSampler(b"demo-setup")

    t0 = time.perf_counter()
    pp = client.setup(setup_sampler)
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
            answer, step_timings = _answer_verbose(server, query)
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
    a_size = answer_size_bits(params)
    pp_size = public_param_size_bits(params)

    print("Communication Sizes")
    print("-" * 40)
    print(f"  Query:              {format_bytes(q_size['total_bits']):>10s}")
    print(f"    c_ctrl:         {format_bytes(q_size['c_ctrl_bits']):>10s}"
          f"  ({q_size['num_ctrl_rgsw']} RGSW in R_{{{params.n1},{params.q1}}})")
    print(f"    c_sel:          {format_bytes(q_size['c_sel_bits']):>10s}"
          f"  ({q_size['num_sel_rgsw']} RGSW in R_{{{params.n2},{params.q2}}})")
    print(f"    c_rot:          {format_bytes(q_size['c_rot_bits']):>10s}"
          f"  (1 RLWE in R_{{{params.n1},{params.q1}}})")
    print(f"    ring_switch_key:{format_bytes(q_size['ring_switch_key_bits']):>10s}"
          f"  ({d} RLev in R_{{{params.n2},{params.q2}}})")
    print(f"  Answer:             {format_bytes(a_size['total_bits']):>10s}"
          f"  (1 ModSwitchedCT in R_{{{params.n2}}})")
    print(f"  Offline comm:           0 B"
          f"  (VIA eliminates offline setup)")

    print()
    print(f"All {num_queries} quer{'y' if num_queries == 1 else 'ies'}"
          f" returned correct results.")


# =============================================================================
# CLI
# =============================================================================


def main() -> None:
    """Parse arguments and run the demo."""
    parser = argparse.ArgumentParser(
        description="VIA PIR demo: end-to-end usage with timing "
        "and communication sizes.",
    )
    parser.add_argument(
        "--realistic",
        action="store_true",
        default=False,
        help="Use realistic params (n1=2048, slow). Default: toy (n1=128).",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        default=False,
        help="Show 6-step Answer pipeline timing breakdown.",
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
