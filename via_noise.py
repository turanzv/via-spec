"""
VIA-C Noise Budget Calculator
Follows the correctness proof in Appendix C.2 of the VIA paper,
step by step through the answer pipeline.

Uses exact integer arithmetic where possible, converts to float
only for log2/sqrt/erfc at the end.
"""

import math
from fractions import Fraction


def compute_noise_budget(label, n1, n2, q1, q2, q3, q4, p,
                         log_I, log_J,
                         theta_1E, theta_1S, theta_2E, theta_2S,
                         ell_conv, B_conv,
                         ell_dmux_1, B_dmux_1, ell_dmux_2, B_dmux_2,
                         ell_cmux_1, B_cmux_1, ell_cmux_2, B_cmux_2,
                         ell_rot_1, B_rot_1, ell_rot_2, B_rot_2,
                         ell_rs, B_rs,
                         theta_rsk_error):
    """
    Compute noise variance at each step of the VIA-C answer pipeline.
    All variances are computed as Python Fractions for exact arithmetic.
    """

    print(f"\n{'='*70}")
    print(f"  {label}")
    print(f"{'='*70}")

    I = 2 ** log_I
    J = 2 ** log_J
    log_n1 = int(math.log2(n1))
    log_d = int(math.log2(n1 // n2))  # for CRot: log2(n1/n2)

    # Convert all inputs to Fraction for exact arithmetic
    q1 = Fraction(q1)
    q2 = Fraction(q2)
    q3 = Fraction(q3)
    q4 = Fraction(q4)
    p = Fraction(p)
    n1 = Fraction(n1)
    n2 = Fraction(n2)
    theta_1E = Fraction(theta_1E)
    theta_1S = Fraction(theta_1S)
    theta_2E = Fraction(theta_2E)
    theta_2S = Fraction(theta_2S)
    theta_rsk_error = Fraction(theta_rsk_error)

    def log2f(x):
        """log2 of a Fraction"""
        return math.log2(float(x)) if x > 0 else float('-inf')

    # ================================================================
    # Step 1: Query Decompression (Lemma C.4)
    # ================================================================

    # Key-switching noise in LWE-to-RLWE conversion
    # θ_ks ≤ n₁·ℓ·B²·θ_{toRLWE}/12 + θ_S·q₁²/(12·B^{2ℓ})
    # where θ_{toRLWE} = θ_{1,E} and θ_S = θ_{1,S}
    theta_ks = (n1 * ell_conv * B_conv**2 * theta_1E / 12
                + theta_1S * q1**2 / (12 * Fraction(B_conv**(2*ell_conv))))

    print(f"\nStep 1: Query Decompression")
    print(f"  θ_ks            = {float(theta_ks):.6e}  (log2: {log2f(theta_ks):.1f})")

    # LWE-to-RLWE output noise (Lemma 4.2)
    # θ' = θ_c + 2·θ_ks·log(n₁)
    # where θ_c = θ_{1,E} (error in initial LWE ciphertext)
    theta_lwe2rlwe = theta_1E + 2 * theta_ks * log_n1

    print(f"  θ_lwe2rlwe      = {float(theta_lwe2rlwe):.6e}  (log2: {log2f(theta_lwe2rlwe):.1f})")

    # RLWE-to-RGSW conversion noise (Lemma C.3)
    # θ_ctrl = ℓ·B²·θ_{toRGSW}/12 + ||M||²_∞·q₁²/(12·B^{2ℓ}) + n₁·θ_S·θ'
    # where θ_{toRGSW} = θ_{1,E}, ||M||_∞ = 1 (M is 0 or 1)
    theta_ctrl = (ell_conv * B_conv**2 * theta_1E / 12
                  + q1**2 / (12 * Fraction(B_conv**(2*ell_conv)))
                  + n1 * theta_1S * theta_lwe2rlwe)

    print(f"  θ_ctrl          = {float(theta_ctrl):.6e}  (log2: {log2f(theta_ctrl):.1f})")

    # Select and rotation bits after modulus switching q₁ → q₂
    # θ_sel = θ_ctrl·q₂²/q₁² + (1 + n₁·θ_{1,S})/12
    theta_sel = theta_ctrl * q2**2 / q1**2 + (1 + n1 * theta_1S) / 12
    theta_rot = theta_sel

    print(f"  θ_sel = θ_rot   = {float(theta_sel):.6e}  (log2: {log2f(theta_sel):.1f})")

    # ================================================================
    # Step 2: DMux (Lemma C.2)
    # ================================================================

    # Per-level noise from external product with control bit
    # θ_DMux = n₁(ℓ₁B₁² + ℓ₂B₂²)θ_ctrl/12
    #        + n₁q₁²/(12·B₁^{2ℓ₁}) + q₁²/(12·B₂^{2ℓ₂})
    theta_DMux_per_level = (
        n1 * (ell_dmux_1 * B_dmux_1**2 + ell_dmux_2 * B_dmux_2**2)
        * theta_ctrl / 12
        + n1 * q1**2 / (12 * Fraction(B_dmux_1**(2*ell_dmux_1)))
        + q1**2 / (12 * Fraction(B_dmux_2**(2*ell_dmux_2)))
    )

    # Paper (p.26): θ_dmux = θ_ctrl + θ_DMux·log I
    # (root is trivially encrypted with 0 noise; θ_ctrl enters per the paper's bound)
    theta_dmux = theta_ctrl + theta_DMux_per_level * log_I

    print(f"\nStep 2: DMux ({log_I} levels)")
    print(f"  θ_DMux/level    = {float(theta_DMux_per_level):.6e}  (log2: {log2f(theta_DMux_per_level):.1f})")
    print(f"  θ_dmux          = {float(theta_dmux):.6e}  (log2: {log2f(theta_dmux):.1f})")

    # ================================================================
    # Step 3: Modulus Switching q₁ → q₂
    # ================================================================

    # θ_ms = θ_dmux·q₂²/q₁² + (1 + n₁·θ_{1,S})/12
    theta_ms = theta_dmux * q2**2 / q1**2 + (1 + n1 * theta_1S) / 12

    print(f"\nStep 3: Modulus Switching (q₁ → q₂)")
    print(f"  θ_ms            = {float(theta_ms):.6e}  (log2: {log2f(theta_ms):.1f})")

    # ================================================================
    # Step 4: First Dimension
    # ================================================================

    # θ_first = I · n₁ · θ_ms · p²/4
    theta_first = I * n1 * theta_ms * p**2 / 4

    print(f"\nStep 4: First Dimension (I={I} rows)")
    print(f"  θ_first         = {float(theta_first):.6e}  (log2: {log2f(theta_first):.1f})")

    # ================================================================
    # Step 5: CMux Folding (Lemma C.1)
    # ================================================================

    # Per-level noise: same structure as DMux but with select bits and q₂
    # θ_CMux = n₁(ℓ₁B₁² + ℓ₂B₂²)θ_sel/12
    #        + n₁q₂²/(12·B₁^{2ℓ₁}) + q₂²/(12·B₂^{2ℓ₂})
    theta_CMux_per_level = (
        n1 * (ell_cmux_1 * B_cmux_1**2 + ell_cmux_2 * B_cmux_2**2)
        * theta_sel / 12
        + n1 * q2**2 / (12 * Fraction(B_cmux_1**(2*ell_cmux_1)))
        + q2**2 / (12 * Fraction(B_cmux_2**(2*ell_cmux_2)))
    )

    theta_cmux = theta_first + theta_CMux_per_level * log_J

    print(f"\nStep 5: CMux Folding ({log_J} levels)")
    print(f"  θ_CMux/level    = {float(theta_CMux_per_level):.6e}  (log2: {log2f(theta_CMux_per_level):.1f})")
    print(f"  θ_cmux          = {float(theta_cmux):.6e}  (log2: {log2f(theta_cmux):.1f})")

    # ================================================================
    # Step 6: CRot
    # ================================================================

    # Same structure as CMux, using rotation bits
    # log₂(n₁/n₂) = 2 levels for single-query VIA-C
    theta_CRot_per_level = (
        n1 * (ell_rot_1 * B_rot_1**2 + ell_rot_2 * B_rot_2**2)
        * theta_rot / 12
        + n1 * q2**2 / (12 * Fraction(B_rot_1**(2*ell_rot_1)))
        + q2**2 / (12 * Fraction(B_rot_2**(2*ell_rot_2)))
    )

    theta_crot = theta_cmux + theta_CRot_per_level * log_d

    print(f"\nStep 6: CRot ({log_d} levels)")
    print(f"  θ_CRot/level    = {float(theta_CRot_per_level):.6e}  (log2: {log2f(theta_CRot_per_level):.1f})")
    print(f"  θ_crot          = {float(theta_crot):.6e}  (log2: {log2f(theta_crot):.1f})")

    # ================================================================
    # Step 7: No repacking for single-query VIA-C
    # ================================================================
    theta_rep = theta_crot

    # ================================================================
    # Step 8: Response Compression (Lemma C.5)
    # ================================================================

    # θ_ans = θ_rep·q₃²/q₂² + (1 + n₁·θ_{1,S})/12
    #       + ℓ_rs·B_rs²·θ_{rsk}/12 + θ_{1,S}·q₃²/(12·B_rs^{2ℓ})
    theta_ans = (
        theta_rep * q3**2 / q2**2
        + (1 + n1 * theta_1S) / 12
        + ell_rs * B_rs**2 * theta_rsk_error / 12
        + theta_1S * q3**2 / (12 * Fraction(B_rs**(2*ell_rs)))
    )

    print(f"\nStep 8: Response Compression")
    print(f"  θ_ans           = {float(theta_ans):.6e}  (log2: {log2f(theta_ans):.1f})")

    # ================================================================
    # Correctness Check
    # ================================================================

    sigma_final = math.sqrt(float(theta_ans))
    threshold = float((q3 - q4) / p) / 2 - 1
    ratio = threshold / sigma_final

    print(f"\n{'─'*50}")
    print(f"  CORRECTNESS CHECK")
    print(f"{'─'*50}")
    print(f"  Final noise σ     = {sigma_final:.2f}  (log2: {math.log2(sigma_final):.1f})")
    print(f"  Threshold         = {threshold:.2f}  (log2: {math.log2(threshold):.1f})")
    print(f"  Ratio (thresh/σ)  = {ratio:.2f} standard deviations")

    if ratio > 0:
        p_fail_coeff = math.erfc(ratio / math.sqrt(2))
        p_fail = float(n2) * p_fail_coeff
        if p_fail > 0:
            log2_p_fail = math.log2(p_fail)
        else:
            log2_p_fail = float('-inf')

        print(f"  P(fail/coeff)     = {p_fail_coeff:.6e}")
        print(f"  P(fail, {int(n2)} coeffs) = {p_fail:.6e}")
        print(f"  log₂(P(fail))     = {log2_p_fail:.1f}")
        print(f"  Target:             < -40")
        print(f"  {'PASS ✓' if log2_p_fail < -40 else 'FAIL ✗'}")
    else:
        print(f"  Noise EXCEEDS threshold — scheme is broken")
        print(f"  FAIL ✗")


# ====================================================================
# Common parameters
# ====================================================================

n1 = 2048
n2 = 512
q1 = 137438822401 * 274810798081   # ≈ 2^75
q2 = 17175674881                    # ≈ 2^34
q3 = 8380417                        # ≈ 2^23
q4 = 2**12
p_val = 16

log_I = 8    # I = 256 rows   (1 GB database, Table 4)
log_J = 12   # J = 4096 cols

# Gadget parameters (Table 6 — VIA-C)
ell_conv = 18; B_conv = 18
ell_dmux_1 = 2; B_dmux_1 = 55879; ell_dmux_2 = 2; B_dmux_2 = 55879
ell_cmux_1 = 2; B_cmux_1 = 81;    ell_cmux_2 = 2; B_cmux_2 = 81
ell_rot_1 = 2;  B_rot_1 = 81;     ell_rot_2 = 2;  B_rot_2 = 81
ell_rs = 8; B_rs = 8


# ====================================================================
# Run 1: Paper parameters
# ====================================================================

compute_noise_budget(
    label="VIA-C PAPER PARAMETERS (1 GB)",
    n1=n1, n2=n2, q1=q1, q2=q2, q3=q3, q4=q4, p=p_val,
    log_I=log_I, log_J=log_J,
    theta_1E=1024**2,        # σ_{1,E} = 1024
    theta_1S=32**2,          # σ_{1,S} = 32
    theta_2E=26**2,          # σ_{2,E} = 26
    theta_2S=26**2,          # σ_{2,S} = 26
    ell_conv=ell_conv, B_conv=B_conv,
    ell_dmux_1=ell_dmux_1, B_dmux_1=B_dmux_1,
    ell_dmux_2=ell_dmux_2, B_dmux_2=B_dmux_2,
    ell_cmux_1=ell_cmux_1, B_cmux_1=B_cmux_1,
    ell_cmux_2=ell_cmux_2, B_cmux_2=B_cmux_2,
    ell_rot_1=ell_rot_1, B_rot_1=B_rot_1,
    ell_rot_2=ell_rot_2, B_rot_2=B_rot_2,
    ell_rs=ell_rs, B_rs=B_rs,
    theta_rsk_error=1024**2,   # paper uses θ_{1,E} for ring-switching key
)


# ====================================================================
# Run 2: Implementation parameters
# ====================================================================

# Implementation secret key variances:
#   S1: Uniform[-1,1] → Var = k(k+1)/3 = 1*2/3 = 2/3
#   S2: Uniform[-379,379] → Var = 379*380/3 = 48006.67
# Implementation error variances: all σ = 1 → θ = 1

compute_noise_budget(
    label="VIA-C IMPLEMENTATION PARAMETERS (1 GB)",
    n1=n1, n2=n2, q1=q1, q2=q2, q3=q3, q4=q4, p=p_val,
    log_I=log_I, log_J=log_J,
    theta_1E=1,                          # σ_{1,E} = 1
    theta_1S=Fraction(2, 3),             # Uniform[-1,1]
    theta_2E=1,                          # σ_{2,E} = 1
    theta_2S=Fraction(379 * 380, 3),     # Uniform[-379,379]
    ell_conv=ell_conv, B_conv=B_conv,
    ell_dmux_1=ell_dmux_1, B_dmux_1=B_dmux_1,
    ell_dmux_2=ell_dmux_2, B_dmux_2=B_dmux_2,
    ell_cmux_1=ell_cmux_1, B_cmux_1=B_cmux_1,
    ell_cmux_2=ell_cmux_2, B_cmux_2=B_cmux_2,
    ell_rot_1=ell_rot_1, B_rot_1=B_rot_1,
    ell_rot_2=ell_rot_2, B_rot_2=B_rot_2,
    ell_rs=ell_rs, B_rs=B_rs,
    theta_rsk_error=1,                   # implementation uses σ = 1
)