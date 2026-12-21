#!/usr/bin/env python3
"""Reproducible numerical verification and C++17 micro-benchmark for
notes/estimation/filtering-kalman-estimation-guide.html.

Covers: unified Q = G * sigma_a^2 * G^T parameters, cold-start 0..18 ms & steady-state
trace, Fig. 2(a) illustrative 1D Gaussian fusion parameters, independent clean vs.
contaminated 1 kHz simulations (k = 50..999), float32 Joseph eigenvalues, and the
21-batch C++17 double micro-benchmark.

Usage:
  python3 scripts/reproduce_kalman_guide.py
  python3 scripts/reproduce_kalman_guide.py --json-out /tmp/kalman_metrics.json
"""

from __future__ import annotations

import argparse
import json
import math
import os
import platform
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter, lfilter_zi

# =============================================================================
# 1. Unified Physical & Noise Parameters (Q = G * sigma_a^2 * G^T)
# =============================================================================
DT = 0.001
J_INERTIA = 0.045
B_DAMPING = 0.15
SIGMA_A = 35.0
DELTA_LSB = 2.0 * math.pi / 16384.0
SIGMA_ELEC = 7.5e-4
R_VAR = SIGMA_ELEC**2 + (DELTA_LSB**2) / 12.0

A_MAT = np.array([[1.0, DT], [0.0, 1.0 - B_DAMPING * DT / J_INERTIA]], dtype=np.float64)
B_VEC = np.array([0.5 * DT**2 / J_INERTIA, DT / J_INERTIA], dtype=np.float64)
G_VEC = np.array([[0.5 * DT**2], [DT]], dtype=np.float64)
Q_MAT = (SIGMA_A**2) * (G_VEC @ G_VEC.T)
H_MAT = np.array([[1.0, 0.0]], dtype=np.float64)
P0_MAT = np.diag([1.0e-5, 4.0])

SEED = 42
N_STEPS = 1000
EVAL_START = 50
SPIKE_IDX = 820
SPIKE_AMP = 0.28
PEAK_WIN_START = 818
PEAK_WIN_END = 839  # inclusive
CHI2_GATE = 25.0


def run_cold_start() -> dict:
    P = P0_MAT.copy()
    trace = []
    for k in range(1, 200):
        Pm = A_MAT @ P @ A_MAT.T + Q_MAT
        S = float(Pm[0, 0] + R_VAR)
        K = np.array([Pm[0, 0] / S, Pm[1, 0] / S])
        IKH = np.eye(2) - np.outer(K, H_MAT[0])
        P = IKH @ Pm @ IKH.T + R_VAR * np.outer(K, K)
        trace.append({
            "k": k,
            "pm00": float(Pm[0, 0]),
            "pm10": float(Pm[1, 0]),
            "pm11": float(Pm[1, 1]),
            "S": S,
            "k_th": float(K[0]),
            "k_om": float(K[1]),
            "std_th_m": math.sqrt(Pm[0, 0]),
            "std_om_m": math.sqrt(Pm[1, 1]),
            "std_th_p": math.sqrt(P[0, 0]),
            "std_om_p": math.sqrt(P[1, 1]),
        })
    return {
        "k1": trace[0],
        "k2": trace[1],
        "k15": trace[14],
        "steady": trace[-1],
        "trace_18": trace[:18],
    }


def estimate_lag_ms(y_ref: np.ndarray, y_est: np.ndarray, max_lag: int = 30) -> int:
    """Discrete cross-correlation lag (positive = y_est lags y_ref), resolution 1 ms."""
    a = y_ref - np.mean(y_ref)
    b = y_est - np.mean(y_est)
    best_lag = 0
    best_corr = -1e30
    for lag in range(-max_lag, max_lag + 1):
        if lag >= 0:
            c = float(np.dot(a[: len(a) - lag], b[lag:]))
        else:
            c = float(np.dot(a[-lag:], b[: len(b) + lag]))
        if c > best_corr:
            best_corr = c
            best_lag = lag
    return best_lag


def run_kf2d(z_arr: np.ndarray, tau_cmd: np.ndarray, Q_use: np.ndarray,
             use_gate: bool = True, gate: float = CHI2_GATE) -> tuple[np.ndarray, np.ndarray, int]:
    N = len(z_arr)
    x = np.array([z_arr[0], 0.0], dtype=np.float64)
    P = P0_MAT.copy()
    xs = np.zeros((N, 2), dtype=np.float64)
    nis_arr = np.zeros(N, dtype=np.float64)
    rejected = 0
    xs[0] = x
    for k in range(1, N):
        xm = A_MAT @ x + B_VEC * tau_cmd[k - 1]
        Pm = A_MAT @ P @ A_MAT.T + Q_use
        y = float(z_arr[k] - xm[0])
        S = float(Pm[0, 0] + R_VAR)
        nis = (y * y) / S
        nis_arr[k] = nis
        if use_gate and nis > gate:
            x, P = xm, Pm
            rejected += 1
        else:
            K = np.array([Pm[0, 0] / S, Pm[1, 0] / S])
            x = xm + K * y
            IKH = np.eye(2) - np.outer(K, H_MAT[0])
            P = IKH @ Pm @ IKH.T + R_VAR * np.outer(K, K)
        xs[k] = x
    return xs, nis_arr, rejected


def run_simulations() -> dict:
    rng = np.random.default_rng(SEED)
    t = np.arange(N_STEPS) * DT
    omega_ref = (
        0.42 * 2.0 * np.pi * 3.5 * np.sin(2.0 * np.pi * 3.5 * t)
        + 0.14 * 2.0 * np.pi * 9.0 * np.sin(2.0 * np.pi * 9.0 * t)
    )
    alpha_ref = (
        0.42 * (2.0 * np.pi * 3.5) ** 2 * np.cos(2.0 * np.pi * 3.5 * t)
        + 0.14 * (2.0 * np.pi * 9.0) ** 2 * np.cos(2.0 * np.pi * 9.0 * t)
    )

    theta_true = np.zeros(N_STEPS)
    omega_true = np.zeros(N_STEPS)
    tau_cmd = np.zeros(N_STEPS)
    z_clean = np.zeros(N_STEPS)

    for k in range(N_STEPS - 1):
        tau_cmd[k] = J_INERTIA * alpha_ref[k] + B_DAMPING * omega_ref[k]
        w_a = rng.normal(0.0, SIGMA_A)
        xn = A_MAT @ np.array([theta_true[k], omega_true[k]]) + B_VEC * tau_cmd[k] + G_VEC[:, 0] * w_a
        theta_true[k + 1], omega_true[k + 1] = xn[0], xn[1]

    for k in range(N_STEPS):
        z_raw = theta_true[k] + rng.normal(0.0, SIGMA_ELEC)
        z_clean[k] = round(z_raw / DELTA_LSB) * DELTA_LSB

    z_spike = z_clean.copy()
    z_spike[SPIKE_IDX] += SPIKE_AMP

    b_lp, a_lp = butter(2, 25.0 / (0.5 / DT), btype="low")

    def eval_diff(z_arr: np.ndarray) -> np.ndarray:
        w = np.zeros(N_STEPS)
        w[1:] = (z_arr[1:] - z_arr[:-1]) / DT
        return w

    def eval_lpf(z_arr: np.ndarray) -> np.ndarray:
        wd = eval_diff(z_arr)
        w_lp, _ = lfilter(b_lp, a_lp, wd, zi=lfilter_zi(b_lp, a_lp) * wd[0])
        return w_lp

    # Independent runs on CLEAN sequence
    w_diff_c = eval_diff(z_clean)
    w_lpf_c = eval_lpf(z_clean)
    xs_kf_ng_c, nis_kf_ng_c, rej_ng_c = run_kf2d(z_clean, tau_cmd, Q_MAT, use_gate=False)
    xs_kf_g_c, nis_kf_g_c, rej_g_c = run_kf2d(z_clean, tau_cmd, Q_MAT, use_gate=True)
    xs_sq_c, nis_sq_c, _ = run_kf2d(z_clean, tau_cmd, Q_MAT * 1e-4, use_gate=False)

    # Independent runs on CONTAMINATED sequence
    w_diff_s = eval_diff(z_spike)
    w_lpf_s = eval_lpf(z_spike)
    xs_kf_ng_s, nis_kf_ng_s, rej_ng_s = run_kf2d(z_spike, tau_cmd, Q_MAT, use_gate=False)
    xs_kf_g_s, nis_kf_g_s, rej_g_s = run_kf2d(z_spike, tau_cmd, Q_MAT, use_gate=True)

    sl = slice(EVAL_START, N_STEPS)
    pwin = slice(PEAK_WIN_START, PEAK_WIN_END + 1)

    def summarize(name: str, wc: np.ndarray, ws: np.ndarray,
                  nis_c: np.ndarray | None = None, nis_s: np.ndarray | None = None,
                  rej_c: int = 0, rej_s: int = 0) -> dict:
        return {
            "name": name,
            "clean_rmse": float(np.sqrt(np.mean((wc[sl] - omega_true[sl]) ** 2))),
            "spike_rmse": float(np.sqrt(np.mean((ws[sl] - omega_true[sl]) ** 2))),
            "spike_peak": float(np.max(np.abs(ws[pwin] - omega_true[pwin]))),
            "lag_ms": estimate_lag_ms(omega_true[sl], wc[sl]),
            "clean_mean_nis": float(np.mean(nis_c[sl])) if nis_c is not None else None,
            "spike_nis_820": float(nis_s[SPIKE_IDX]) if nis_s is not None else None,
            "clean_rejected": rej_c,
            "spike_rejected": rej_s,
        }

    methods = [
        summarize("Backward Diff", w_diff_c, w_diff_s),
        summarize("25Hz Butterworth", w_lpf_c, w_lpf_s),
        summarize("2D KF (no gate)", xs_kf_ng_c[:, 1], xs_kf_ng_s[:, 1], nis_kf_ng_c, nis_kf_ng_s, rej_ng_c, rej_ng_s),
        summarize("2D KF (Joseph+chi2)", xs_kf_g_c[:, 1], xs_kf_g_s[:, 1], nis_kf_g_c, nis_kf_g_s, rej_g_c, rej_g_s),
    ]

    # Causal 40-sample trailing mean NIS on CLEAN sequence (k >= 1)
    win = 40
    nis_kf_causal = np.array([0.0 if k == 0 else float(np.mean(nis_kf_g_c[max(1, k - win + 1): k + 1])) for k in range(N_STEPS)])
    nis_sq_causal = np.array([0.0 if k == 0 else float(np.mean(nis_sq_c[max(1, k - win + 1): k + 1])) for k in range(N_STEPS)])

    return {
        "t": t,
        "omega_true": omega_true,
        "w_diff_s": w_diff_s,
        "w_lpf_s": w_lpf_s,
        "w_kf_s": xs_kf_g_s[:, 1],
        "nis_kf_causal": nis_kf_causal,
        "nis_sq_causal": nis_sq_causal,
        "methods": methods,
        "sq_clean_rmse": float(np.sqrt(np.mean((xs_sq_c[sl, 1] - omega_true[sl]) ** 2))),
        "sq_clean_mean_nis": float(np.mean(nis_sq_c[sl])),
        "sq_clean_max_causal_nis": float(np.max(nis_sq_causal[80:])),
    }


def run_float32_joseph_check() -> dict:
    Pm32 = np.array([[3.0e7, 0.0], [0.0, 1.0]], dtype=np.float32)
    H32 = np.array([[1.0, 1.0]], dtype=np.float32)
    R32 = np.float32(1.0e-4)
    S32 = np.float32((H32 @ Pm32 @ H32.T)[0, 0] + R32)
    K32 = (Pm32 @ H32.T) / S32
    IKH32 = np.eye(2, dtype=np.float32) - K32 @ H32
    P_naive32 = IKH32 @ Pm32
    P_joseph32 = IKH32 @ Pm32 @ IKH32.T + R32 * (K32 @ K32.T)
    return {
        "naive_eigs": sorted(float(v) for v in np.linalg.eigvals(P_naive32.astype(np.float64))),
        "joseph_eigs": sorted(float(v) for v in np.linalg.eigvals(P_joseph32.astype(np.float64))),
    }


def run_cpp_benchmark() -> dict:
    cpp_src = r"""
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <iostream>
#include <vector>

struct JointKalman2D {
    double x[2]{0.0, 0.0};
    double P[2][2]{{1e-5, 0.0}, {0.0, 4.0}};
    double dt{0.001}, a11{0.9966666666666667};
    double B[2]{}, Q[2][2]{};
    double R{5.747557e-7}, chi2_gate{25.0};

    void configure(double dt_, double J, double b, double sigma_a, double r_enc) noexcept {
        dt = dt_;
        a11 = 1.0 - (b / J) * dt;
        const double g0 = 0.5 * dt * dt, g1 = dt;
        B[0] = g0 / J;
        B[1] = g1 / J;
        const double qa = sigma_a * sigma_a;
        Q[0][0] = qa * g0 * g0;
        Q[0][1] = Q[1][0] = qa * g0 * g1;
        Q[1][1] = qa * g1 * g1;
        R = r_enc;
    }

    double step(double tau_cmd, double z_theta, bool* accepted = nullptr) noexcept {
        const double xm0 = x[0] + dt * x[1] + B[0] * tau_cmd;
        const double xm1 = a11 * x[1] + B[1] * tau_cmd;
        const double ap00 = P[0][0] + dt * P[1][0], ap01 = P[0][1] + dt * P[1][1];
        const double pm00 = ap00 + dt * ap01 + Q[0][0];
        const double pm01 = a11 * ap01 + Q[0][1];
        const double pm11 = a11 * a11 * P[1][1] + Q[1][1];

        const double y = z_theta - xm0, S = pm00 + R, nis = (y * y) / S;
        if (nis > chi2_gate) {
            x[0] = xm0; x[1] = xm1;
            P[0][0] = pm00; P[0][1] = P[1][0] = pm01; P[1][1] = pm11;
            if (accepted) *accepted = false;
            return nis;
        }
        const double k0 = pm00 / S, k1 = pm01 / S;
        x[0] = xm0 + k0 * y;
        x[1] = xm1 + k1 * y;

        const double i00 = 1.0 - k0, i10 = -k1;
        const double t00 = i00 * pm00, t01 = i00 * pm01;
        const double t10 = i10 * pm00 + pm01, t11 = i10 * pm01 + pm11;
        P[0][0] = t00 * i00 + k0 * R * k0;
        P[0][1] = P[1][0] = t00 * i10 + t01 + k0 * R * k1;
        P[1][1] = t10 * i10 + t11 + k1 * R * k1;
        if (accepted) *accepted = true;
        return nis;
    }
};

int main() {
    constexpr int BUF_N = 4096;
    constexpr int WARMUP = 500000;
    constexpr int BATCH_STEPS = 500000;
    constexpr int N_BATCHES = 21;

    std::vector<double> u_buf(BUF_N), z_buf(BUF_N);
    double th = 0.0, om = 0.0;
    for (int i = 0; i < BUF_N; ++i) {
        double t = i * 0.001;
        double u = 0.8 * std::sin(2.0 * M_PI * 3.5 * t);
        om = 0.9966667 * om + (0.001 / 0.045) * u;
        th += 0.001 * om;
        u_buf[i] = u;
        z_buf[i] = th;
    }

    JointKalman2D kf;
    kf.configure(0.001, 0.045, 0.15, 35.0, 5.747557e-7);

    volatile double sink = 0.0;
    for (int i = 0; i < WARMUP; ++i) {
        int idx = i & (BUF_N - 1);
        sink += kf.step(u_buf[idx], z_buf[idx]);
    }

    std::vector<double> samples_ns;
    samples_ns.reserve(N_BATCHES);
    for (int b = 0; b < N_BATCHES; ++b) {
        auto t0 = std::chrono::steady_clock::now();
        double acc = 0.0;
        for (int i = 0; i < BATCH_STEPS; ++i) {
            int idx = i & (BUF_N - 1);
            acc += kf.step(u_buf[idx], z_buf[idx]);
        }
        auto t1 = std::chrono::steady_clock::now();
        sink += acc;
        double ns = std::chrono::duration<double, std::nano>(t1 - t0).count() / BATCH_STEPS;
        samples_ns.push_back(ns);
    }

    std::sort(samples_ns.begin(), samples_ns.end());
    double p50 = samples_ns[N_BATCHES / 2];
    double p95 = samples_ns[static_cast<int>(0.95 * (N_BATCHES - 1))];
    double p99 = samples_ns[N_BATCHES - 1];
    std::cout << samples_ns.front() << " " << p50 << " " << p95 << " " << p99 << " " << sink << "\n";
    return 0;
}
"""
    cpu_model = platform.processor() or "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    gpp_ver = subprocess.check_output(["g++", "--version"], text=True).splitlines()[0].strip()

    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / "bench_kf2d.cpp"
        exe = Path(td) / "bench_kf2d"
        src.write_text(cpp_src, encoding="utf-8")
        subprocess.run(["g++", "-O3", "-std=c++17", str(src), "-o", str(exe)], check=True)
        out = subprocess.check_output([str(exe)], text=True).strip().split()
        return {
            "cpu": cpu_model,
            "compiler": gpp_ver,
            "flags": "-O3 -std=c++17",
            "precision": "double (IEEE-754 float64)",
            "warmup_steps": 500000,
            "batches": 21,
            "steps_per_batch": 500000,
            "min_ns": float(out[0]),
            "p50_ns": float(out[1]),
            "p95_ns": float(out[2]),
            "p99_ns": float(out[3]),
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--json-out", type=str, default=None)
    args = parser.parse_args()

    cold = run_cold_start()
    sim = run_simulations()
    f32 = run_float32_joseph_check()
    bench = run_cpp_benchmark()

    print("=== 1. Parameters ===")
    print(f"R = {R_VAR:.6e} rad^2, sigma_z = {math.sqrt(R_VAR):.6f} rad ({math.degrees(math.sqrt(R_VAR)):.4f} deg)")
    print(f"raw_diff_std = {math.sqrt(2 * R_VAR) / DT:.4f} rad/s")
    print(f"Q = {Q_MAT.tolist()}")
    s1_g, s2_g, mu1_g, mu2_g = 0.89, 0.76, 0.0, 0.85
    p_g = 1.0 / (1.0 / s1_g**2 + 1.0 / s2_g**2)
    mu_g = p_g * (mu1_g / s1_g**2 + mu2_g / s2_g**2)
    print(f"Fig.2(a) 1D Gaussian: prior N({mu1_g}, {s1_g}^2), enc N({mu2_g}, {s2_g}^2) -> post N({mu_g:.4f}, {math.sqrt(p_g):.4f}^2) mrad")

    print("\n=== 2. Cold-Start Trace ===")
    k1 = cold["k1"]
    print(f"k=1ms: Pm00={k1['pm00']:.6e}, Pm10={k1['pm10']:.6e}, Pm11={k1['pm11']:.6f}, S={k1['S']:.6e}")
    print(f"k=1ms: K_th={k1['k_th']:.4f}, K_om={k1['k_om']:.2f} s^-1, std_th+={k1['std_th_p']:.6f}, std_om+={k1['std_om_p']:.4f}")
    print(f"k=1ms (+1.0 mrad innovation): d_theta={k1['k_th']*1.0:.3f} mrad, d_omega={k1['k_om']*0.001:.3f} rad/s")
    print(f"k=2ms: K_th={cold['k2']['k_th']:.4f}, K_om={cold['k2']['k_om']:.2f} s^-1, std_om+={cold['k2']['std_om_p']:.4f}")
    print(f"k=15ms: K_th={cold['k15']['k_th']:.4f}, K_om={cold['k15']['k_om']:.2f} s^-1, std_om+={cold['k15']['std_om_p']:.4f}")
    st = cold["steady"]
    print(f"steady(k=199ms): K_th={st['k_th']:.4f}, K_om={st['k_om']:.2f} s^-1, std_th={st['std_th_p']:.6f}, std_om={st['std_om_p']:.4f}")

    print("\n=== 3. Independent Clean vs. Contaminated 1 kHz Simulations (k=50..999) ===")
    for m in sim["methods"]:
        print(
            f"{m['name']:22s} | clean_RMSE={m['clean_rmse']:.6f} | spike_RMSE={m['spike_rmse']:.6f} "
            f"| peak(818..839)={m['spike_peak']:.3f} | lag={m['lag_ms']}ms "
            f"| clean_NIS={m['clean_mean_nis']} | spike_NIS820={m['spike_nis_820']} "
            f"| rej(c/s)={m['clean_rejected']}/{m['spike_rejected']}"
        )
    print(
        f"Q*1e-4 (clean, nogate) | clean_RMSE={sim['sq_clean_rmse']:.6f} "
        f"| clean_NIS={sim['sq_clean_mean_nis']:.4f} | max_causal40_NIS={sim['sq_clean_max_causal_nis']:.2f}"
    )

    print("\n=== 4. float32 Ill-Conditioned Joseph Check ===")
    print(f"P_naive32 eigs  = {f32['naive_eigs']}")
    print(f"P_joseph32 eigs = {f32['joseph_eigs']}")

    print("\n=== 5. C++17 double Benchmark ===")
    print(json.dumps(bench, indent=2, ensure_ascii=False))

    if args.json_out:
        summary = {
            "cold_start": {k: cold[k] for k in ("k1", "k2", "k15", "steady")},
            "methods": sim["methods"],
            "sq_clean": {
                "rmse": sim["sq_clean_rmse"],
                "mean_nis": sim["sq_clean_mean_nis"],
                "max_causal40_nis": sim["sq_clean_max_causal_nis"],
            },
            "float32_check": f32,
            "cpp_benchmark": bench,
        }
        Path(args.json_out).write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
