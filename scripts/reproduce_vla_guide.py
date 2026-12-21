#!/usr/bin/env python3
"""Reproducible synthetic teaching simulations for
notes/vla/vla-foundation-guide.html.

Note: All quantitative experiments in this script are controlled 2D/1D synthetic
teaching simulations designed to isolate mathematical mechanisms (bimodal MSE
collapse, analytical CFM velocity field ODE integration, DCT-II spectral
energy concentration, and 50 Hz chunk-switching latency/jerk). They are NOT
real-robot hardware benchmarks.

Usage:
  python3 scripts/reproduce_vla_guide.py
"""

from __future__ import annotations

import math
import numpy as np
from scipy.fft import dct, idct

SEED = 42


# =============================================================================
# 1. Bimodal 2D Obstacle-Avoidance: MSE Collapse vs. Analytical CFM (K=1,2,4,10)
# =============================================================================
def run_bimodal_cfm_simulation() -> dict:
    rng = np.random.default_rng(SEED)
    H = 20
    s_grid = np.linspace(0.0, 1.0, H)
    # Two symmetric bypass modes around obstacle at (0.20, 0.0), r_obs = 0.070 m
    obs_c = np.array([0.20, 0.0])
    r_obs = 0.070
    x_nom = 0.40 * s_grid
    y_upper = 0.115 * np.sin(np.pi * s_grid)
    y_lower = -y_upper

    # Flatten each 20x2 trajectory into R^40; concentrate randomness on the y-profile
    # (x follows nominal forward progress; y has 2 modes with std sigma_m = 0.012 m)
    mu_pos = y_upper.copy()
    mu_neg = y_lower.copy()
    sigma_m = 0.012
    # Work in normalized coordinates for standard N(0, I) prior: scale = 0.10 m
    scale = 0.10
    m1 = mu_pos / scale
    m2 = mu_neg / scale
    sig = sigma_m / scale

    def exact_marginal_velocity(y_tau: np.ndarray, tau: float) -> np.ndarray:
        """Exact closed-form marginal velocity u_tau(y_tau) = E[y_1 - y_0 | y_tau]
        for p_0 = N(0, I), p_1 = 0.5 N(m1, sig^2 I) + 0.5 N(m2, sig^2 I) under
        linear interpolation y_tau = (1 - tau) y_0 + tau y_1.
        """
        one_m = 1.0 - tau
        var_tau = one_m**2 + (tau * sig) ** 2
        # Log-weights for modes m1, m2 (batch shape: (M, H))
        d1 = -0.5 * np.sum((y_tau - tau * m1) ** 2, axis=-1, keepdims=True) / var_tau
        d2 = -0.5 * np.sum((y_tau - tau * m2) ** 2, axis=-1, keepdims=True) / var_tau
        dmax = np.maximum(d1, d2)
        e1 = np.exp(d1 - dmax)
        e2 = np.exp(d2 - dmax)
        w1 = e1 / (e1 + e2)
        w2 = 1.0 - w1

        # Conditional posterior mean E[y_1 | y_tau, mode]
        # y_tau = tau y_1 + (1-tau) y_0 -> Cov(y_1, y_tau) = tau sig^2 I
        e_y1_m1 = m1 + (tau * sig**2 / var_tau) * (y_tau - tau * m1)
        e_y1_m2 = m2 + (tau * sig**2 / var_tau) * (y_tau - tau * m2)
        e_y1 = w1 * e_y1_m1 + w2 * e_y1_m2
        return (e_y1 - y_tau) / max(one_m, 1e-6)

    # Worked scalar 1D hand calculation at midpoint y_mid (single dim, m1=+1.15, m2=-1.15, sig=0.12)
    tau_ex = 0.5
    y_ex = 0.20  # +0.020 m in scaled coords
    var_ex = (1.0 - tau_ex) ** 2 + (tau_ex * sig) ** 2  # 0.25 + 0.0036 = 0.2536
    ll1 = -0.5 * ((y_ex - 0.5 * 1.15) ** 2) / var_ex
    ll2 = -0.5 * ((y_ex - 0.5 * (-1.15)) ** 2) / var_ex
    w1_ex = 1.0 / (1.0 + math.exp(ll2 - ll1))
    e_y1_m1_ex = 1.15 + (0.5 * sig**2 / var_ex) * (y_ex - 0.5 * 1.15)
    e_y1_m2_ex = -1.15 + (0.5 * sig**2 / var_ex) * (y_ex + 0.5 * 1.15)
    e_y1_ex = w1_ex * e_y1_m1_ex + (1.0 - w1_ex) * e_y1_m2_ex
    u_ex = (e_y1_ex - y_ex) / (1.0 - tau_ex)

    M = 400
    y0_samples = rng.standard_normal((M, H))
    results = []
    trajs_by_k = {}
    for K in (1, 2, 4, 10):
        y = y0_samples.copy()
        dt_ode = 1.0 / K
        for step in range(K):
            tau = step * dt_ode
            v = exact_marginal_velocity(y, tau)
            y = y + dt_ode * v
        y_phys = y * scale
        trajs_by_k[K] = y_phys
        # Compute minimum Euclidean clearance to obstacle circle over all 20 waypoints
        dx = x_nom[None, :] - obs_c[0]
        dy = y_phys - obs_c[1]
        min_dist = np.min(np.sqrt(dx**2 + dy**2), axis=1)
        clear_mm = (min_dist - r_obs) * 1000.0
        coll_rate = float(np.mean(clear_mm < 0.0) * 100.0)
        results.append({
            "K": K,
            "collision_pct": coll_rate,
            "mean_clear_mm": float(np.mean(clear_mm)),
            "min_clear_mm": float(np.min(clear_mm)),
        })

    return {
        "x_nom": x_nom,
        "obs_c": obs_c,
        "r_obs": r_obs,
        "y_upper": y_upper,
        "y_lower": y_lower,
        "trajs_by_k": trajs_by_k,
        "results": results,
        "hand_calc": {
            "tau": tau_ex,
            "y_phys_m": y_ex * scale,
            "var_tau": var_ex,
            "w_upper": w1_ex,
            "e_y1_phys_m": e_y1_ex * scale,
            "u_phys_per_tau": u_ex * scale,
        },
    }


# =============================================================================
# 2. DCT-II Spectral Compression on 50 Hz Action Chunk (H = 50)
# =============================================================================
def run_dct_compression() -> dict:
    H = 50
    t = np.arange(H) * 0.02
    q_chunk = 0.35 * np.sin(2.0 * np.pi * 0.8 * t) + 0.08 * np.sin(2.0 * np.pi * 2.1 * t)
    coeff = dct(q_chunk, type=2, norm="ortho")
    total_energy = float(np.sum(coeff**2))
    rows = []
    for k_keep in (4, 6, 8, 12):
        c_trunc = np.zeros_like(coeff)
        c_trunc[:k_keep] = coeff[:k_keep]
        q_rec = idct(c_trunc, type=2, norm="ortho")
        energy_pct = float(np.sum(c_trunc**2) / total_energy * 100.0)
        max_err = float(np.max(np.abs(q_rec - q_chunk)))
        rows.append({"k_keep": k_keep, "ratio": H / k_keep, "energy_pct": energy_pct, "max_err_rad": max_err})
    return {"H": H, "rows": rows}


# =============================================================================
# 3. Online 50 Hz Chunk Execution Under d = 9 (180 ms) Inference Latency
# =============================================================================
def run_rtc_latency_simulation() -> dict:
    dt = 0.02  # 50 Hz
    d = 9      # 180 ms inference latency
    s_exec = 16  # execution stride = 320 ms
    H = 25     # chunk length = 500 ms
    T = 65     # 1.30 s total
    t = np.arange(T) * dt

    # Reference smooth 1D end-effector position (m)
    def ref_pos(tv: np.ndarray) -> np.ndarray:
        return 0.25 * (1.0 - np.cos(2.0 * np.pi * 0.55 * tv))

    p_true = ref_pos(t)

    # Simulate consecutive chunks with a +0.028 m target drift at the second chunk (t >= 0.32 s)
    # Chunk 1 generated at t=0: follows ref_pos(t)
    # Chunk 2 requested at t=0.14s (k=7), arrives at t=0.32s (k=16): shifted by +0.028 m
    p_chunk1 = ref_pos(t)
    p_chunk2 = ref_pos(t) + 0.028

    # Strategy 1: Synchronous blocking (halts for d=9 ticks from k=16..24 while waiting for inference)
    p_sync = np.zeros(T)
    p_sync[:16] = p_chunk1[:16]
    p_sync[16 : 16 + d] = p_chunk1[15]  # frozen during 180 ms inference
    p_sync[16 + d :] = p_chunk2[16 : T - d]

    # Strategy 2: Naive Async Hard-Switch at k=16
    p_hard = np.zeros(T)
    p_hard[:16] = p_chunk1[:16]
    p_hard[16:] = p_chunk2[16:]

    # Strategy 3: Illustrative output-space soft-mask Prefix Blending over overlap window k = 16..24 (length d_blend = 9)
    # Exponentially decaying prefix weight W_j from 1 -> 0 over overlap [16, 25)
    p_rtc = np.zeros(T)
    p_rtc[:16] = p_chunk1[:16]
    blend_len = H - s_exec  # 9 steps
    for j in range(blend_len):
        c = (blend_len - j) / blend_len
        w_j = c * (math.exp(c) - 1.0) / (math.e - 1.0)
        p_rtc[16 + j] = w_j * p_chunk1[16 + j] + (1.0 - w_j) * p_chunk2[16 + j]
    p_rtc[16 + blend_len :] = p_chunk2[16 + blend_len :]

    def metrics(p: np.ndarray) -> dict:
        dp_mm = float(np.max(np.abs(np.diff(p))) * 1000.0)
        jerk = np.diff(p, n=3) / (dt**3)
        peak_jerk = float(np.max(np.abs(jerk)))
        return {"max_step_mm": dp_mm, "peak_jerk_mps3": peak_jerk}

    return {
        "t": t,
        "p_sync": p_sync,
        "p_hard": p_hard,
        "p_rtc": p_rtc,
        "sync": {**metrics(p_sync), "duty_pct": (1.0 - d / (s_exec + d)) * 100.0},
        "hard": metrics(p_hard),
        "rtc": metrics(p_rtc),
    }


def main() -> None:
    cfm = run_bimodal_cfm_simulation()
    dct_res = run_dct_compression()
    rtc = run_rtc_latency_simulation()

    print("=== 1. 2D Bimodal Obstacle-Avoidance (M=400 samples, 20-waypoint check, Analytical CFM) ===")
    hc = cfm["hand_calc"]
    print(
        f"1D single-point hand calc (tau={hc['tau']}, y={hc['y_phys_m']*1000:.1f}mm): "
        f"var_tau={hc['var_tau']:.4f}, w_upper={hc['w_upper']:.4f}, "
        f"E[y1|y_tau]={hc['e_y1_phys_m']*1000:.1f}mm, u_tau={hc['u_phys_per_tau']:.3f} m/unit_tau"
    )
    for r in cfm["results"]:
        print(f"  K={r['K']:2d} Euler steps | collision={r['collision_pct']:6.2f}% | mean_clear={r['mean_clear_mm']:+6.2f} mm | min_clear={r['min_clear_mm']:+6.2f} mm")

    print("\n=== 2. DCT-II Compression (H=50, 50 Hz) ===")
    for r in dct_res["rows"]:
        print(f"  keep k={r['k_keep']:2d} ({r['ratio']:.2f}x) | energy={r['energy_pct']:.3f}% | max_err={r['max_err_rad']:.5f} rad")

    print("\n=== 3. 50 Hz Chunk Execution Under d=9 (180 ms) Latency ===")
    print(f"  Sync blocking : periodic_duty={rtc['sync']['duty_pct']:.1f}%, max_step={rtc['sync']['max_step_mm']:.2f} mm, peak_jerk={rtc['sync']['peak_jerk_mps3']:.1f} m/s^3")
    print(f"  Naive hard-cut: max_step={rtc['hard']['max_step_mm']:.2f} mm, peak_jerk={rtc['hard']['peak_jerk_mps3']:.1f} m/s^3")
    print(f"  Output blend  : max_step={rtc['rtc']['max_step_mm']:.2f} mm, peak_jerk={rtc['rtc']['peak_jerk_mps3']:.1f} m/s^3")


if __name__ == "__main__":
    main()
