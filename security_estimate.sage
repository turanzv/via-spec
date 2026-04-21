import sys
import os

# Read .env file and extract the path to the lattice estimator
lattice_estimator_path = None
with open(".env", "r") as f:
    for line in f:
        if line.strip().startswith("LATTICE_ESTIMATOR_PATH="):
            lattice_estimator_path = line.strip().split("=", 1)[1]
            break

if not lattice_estimator_path:
    raise RuntimeError("LATTICE_ESTIMATOR_PATH not found in .env file.")

sys.path.append(lattice_estimator_path)

from estimator import *
from estimator.nd import NoiseDistribution as ND

# VIA-C big ring — paper parameters
viaC_paper_big = LWE.Parameters(
    n=2048,
    q=137438822401 * 274810798081,
    Xs=ND(stddev=32),
    Xe=ND(stddev=1024),
    tag="viaC_paper_big",
)

# VIA-C big ring — implementation parameters
viaC_impl_big = LWE.Parameters(
    n=2048,
    q=137438822401 * 274810798081,
    Xs=ND(stddev=0.816),   # Uniform[-1,1], variance 2/3
    Xe=ND(stddev=1),
    tag="viaC_impl_big",
)

# VIA-C small ring — paper parameters
viaC_paper_small = LWE.Parameters(
    n=512,
    q=8380417,
    Xs=ND(stddev=26),
    Xe=ND(stddev=26),
    tag="viaC_paper_small",
)

# VIA-C small ring — implementation parameters
viaC_impl_small = LWE.Parameters(
    n=512,
    q=8380417,
    Xs=ND(stddev=219.1),   # Uniform[-379,379], variance 759^2/12
    Xe=ND(stddev=1),
    tag="viaC_impl_small",
)

print("=== VIA-C big ring (paper) ===")
LWE.estimate(viaC_paper_big)

print("=== VIA-C big ring (implementation) ===")
LWE.estimate(viaC_impl_big)

print("=== VIA-C small ring (paper) ===")
LWE.estimate(viaC_paper_small)

print("=== VIA-C small ring (implementation) ===")
LWE.estimate(viaC_impl_small)