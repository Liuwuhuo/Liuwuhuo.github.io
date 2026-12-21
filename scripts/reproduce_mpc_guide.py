#!/usr/bin/env python3
"""Reproducible numerical verification and timing benchmark for
notes/control/optimization-qp-mpc-guide.html.

Covers:
  1. 1D double-integrator 2-step backward Riccati hand calculation vs. dense condensing.
  2. Braking in front of a hard wall (p_wall = 1.00 m, |u| <= 2.2 m/s^2):
     LQR + clip vs. short-horizon MPC (N = 3, infeasible) vs. DARE-terminal MPC (N = 15)
     vs. soft-constraint MPC at a separate state 0.02 m beyond the boundary.
  3. 21-batch NumPy/SciPy timing crossover: O(N) sparse Riccati vs. O(N^3) dense condensing
     over horizons N in [5, 10, 20, 30, 50, 80].

Usage:
  python3 scripts/reproduce_mpc_guide.py
"""

from __future__ import annotations

import math
import platform
import time
from pathlib import Path

import numpy as np
import scipy.linalg as sla
from scipy.optimize import minimize

DT = 0.1
A_MAT = np.array([[1.0, DT], [0.0, 1.0]], dtype=np.float64)
B_MAT = np.array([[0.5 * DT**2], [DT]], dtype=np.float64)
Q_MAT = np.diag([100.0, 0.2])
R_MAT = np.array([[0.5]], dtype=np.float64)

X0 = np.array([0.10, 1.85], dtype=np.float64)
X_REF = np.array([0.92, 0.0], dtype=np.float64)
P_WALL = 1.00
U_MAX = 2.2


def run_lqr_2step_and_dare() -> dict:
    # 2-step backward Riccati from P_2 = Q
    P2 = Q_MAT.copy()
    S1 = R_MAT + B_MAT.T @ P2 @ B_MAT
    K1 = np.linalg.solve(S1, B_MAT.T @ P2 @ A_MAT)
    P1 = Q_MAT + A_MAT.T @ P2 @ (A_MAT - B_MAT @ K1)

    S0 = R_MAT + B_MAT.T @ P1 @ B_MAT
    K0 = np.linalg.solve(S0, B_MAT.T @ P1 @ A_MAT)
    P0 = Q_MAT + A_MAT.T @ P1 @ (A_MAT - B_MAT @ K0)

    # Equivalent 2-step dense condensing check on dx0 = X0 - X_REF
    dx0 = X0 - X_REF
    Phi = np.vstack([A_MAT, A_MAT @ A_MAT])
    Gamma = np.block([
        [B_MAT, np.zeros_like(B_MAT)],
        [A_MAT @ B_MAT, B_MAT],
    ])
    Q_bar = sla.block_diag(Q_MAT, P2)
    R_bar = sla.block_diag(R_MAT, R_MAT)
    H_dense = Gamma.T @ Q_bar @ Gamma + R_bar
    g_dense = Gamma.T @ Q_bar @ (Phi @ dx0)
    U_dense = -np.linalg.solve(H_dense, g_dense)

    u0_dp = float(-(K0 @ dx0)[0])
    dx1 = A_MAT @ dx0 + B_MAT[:, 0] * u0_dp
    u1_dp = float(-(K1 @ dx1)[0])

    # Infinite-horizon DARE
    P_inf = sla.solve_discrete_are(A_MAT, B_MAT, Q_MAT, R_MAT)
    K_inf = np.linalg.solve(R_MAT + B_MAT.T @ P_inf @ B_MAT, B_MAT.T @ P_inf @ A_MAT)

    return {
        "K1": K1[0],
        "P1": P1,
        "K0": K0[0],
        "P0": P0,
        "u_dp": np.array([u0_dp, u1_dp]),
        "u_dense": U_dense,
        "max_diff_dp_dense": float(np.max(np.abs(np.array([u0_dp, u1_dp]) - U_dense))),
        "P_inf": P_inf,
        "K_inf": K_inf[0],
    }


def build_condensing(N: int) -> tuple[np.ndarray, np.ndarray]:
    nx, nu = A_MAT.shape[0], B_MAT.shape[1]
    Phi = np.zeros((N * nx, nx))
    Gamma = np.zeros((N * nx, N * nu))
    Ap = np.eye(nx)
    for k in range(N):
        Ap = A_MAT @ Ap
        Phi[k * nx : (k + 1) * nx, :] = Ap
        for j in range(k + 1):
            A_pow = np.linalg.matrix_power(A_MAT, k - j)
            Gamma[k * nx : (k + 1) * nx, j * nu : (j + 1) * nu] = A_pow @ B_MAT
    return Phi, Gamma


def solve_linear_mpc_step(
    x_cur: np.ndarray,
    N: int,
    Qf: np.ndarray,
    soft_wall: bool = False,
    rho1: float = 50.0,
    rho2: float = 200.0,
) -> tuple[float | None, bool]:
    """Solve condensed N-step linear MPC QP via SLSQP (strictly convex)."""
    Phi, Gamma = build_condensing(N)
    dx0 = x_cur - X_REF
    Q_blocks = [Q_MAT] * (N - 1) + [Qf]
    Q_bar = sla.block_diag(*Q_blocks)
    R_bar = sla.block_diag(*([R_MAT] * N))
    H_u = Gamma.T @ Q_bar @ Gamma + R_bar
    g_u = Gamma.T @ Q_bar @ (Phi @ dx0)

    # Extract predicted positions p_1..p_N: rows 0, 2, 4, ...
    pos_rows = np.arange(0, 2 * N, 2)
    p_free = X_REF[0] + (Phi @ dx0)[pos_rows]
    G_pos = Gamma[pos_rows, :]

    if not soft_wall:
        # Check feasibility of hard constraint G_pos U <= P_WALL - p_free with |U| <= U_MAX
        # Since G_pos >= 0 elementwise, minimum achievable position at every step is U = -U_MAX!
        p_min_possible = p_free + G_pos @ np.full(N, -U_MAX)
        if np.max(p_min_possible) > P_WALL + 1e-9:
            return None, False

        def obj(U):
            return 0.5 * float(U @ H_u @ U) + float(g_u @ U)

        def jac(U):
            return H_u @ U + g_u

        cons = {"type": "ineq", "fun": lambda U: P_WALL - (p_free + G_pos @ U), "jac": lambda U: -G_pos}
        bounds = [(-U_MAX, U_MAX)] * N
        res = minimize(obj, np.zeros(N), jac=jac, method="SLSQP", bounds=bounds, constraints=cons, options={"ftol": 1e-10, "maxiter": 200})
        if not res.success or np.max(p_free + G_pos @ res.x) > P_WALL + 1e-5:
            raise RuntimeError(f"Numerical failure after physical feasibility test: {res.message}")
        return float(res.x[0]), True
    else:
        # Decision vector z = [U (N), eps (N)], eps >= 0, p_free + G_pos U - eps <= P_WALL
        def obj(z):
            U, eps = z[:N], z[N:]
            return 0.5 * float(U @ H_u @ U) + float(g_u @ U) + rho1 * float(np.sum(eps)) + 0.5 * rho2 * float(eps @ eps)

        def jac(z):
            U, eps = z[:N], z[N:]
            return np.concatenate([H_u @ U + g_u, rho1 + rho2 * eps])

        C_mat = np.hstack([-G_pos, np.eye(N)])
        cons = {"type": "ineq", "fun": lambda z: P_WALL - p_free + C_mat @ z, "jac": lambda z: C_mat}
        bounds = [(-U_MAX, U_MAX)] * N + [(0.0, None)] * N
        z0 = np.concatenate([np.zeros(N), np.maximum(p_free - P_WALL, 0.0)])
        res = minimize(obj, z0, jac=jac, method="SLSQP", bounds=bounds, constraints=cons, options={"ftol": 1e-10, "maxiter": 200})
        return float(res.x[0]), bool(res.success)


def run_braking_simulations(P_inf: np.ndarray, K_inf: np.ndarray) -> dict:
    T = 35

    # 1. LQR + clip
    x = X0.copy()
    xs_lqr = [x.copy()]
    us_lqr = []
    for _ in range(T):
        u = float(np.clip(-(K_inf @ (x - X_REF)), -U_MAX, U_MAX))
        us_lqr.append(u)
        x = A_MAT @ x + B_MAT[:, 0] * u
        xs_lqr.append(x.copy())

    # 2. Short-horizon MPC (N = 3, Qf = Q, hard wall)
    x = X0.copy()
    xs_n3 = [x.copy()]
    infeasible_step_n3 = None
    for k in range(T):
        u, ok = solve_linear_mpc_step(x, N=3, Qf=Q_MAT, soft_wall=False)
        if not ok or u is None:
            infeasible_step_n3 = k
            break
        x = A_MAT @ x + B_MAT[:, 0] * u
        xs_n3.append(x.copy())

    # 3. Stabilized MPC (N = 15, Qf = P_inf, hard wall)
    x = X0.copy()
    xs_n15 = [x.copy()]
    us_n15 = []
    for _ in range(T):
        u, ok = solve_linear_mpc_step(x, N=15, Qf=P_inf, soft_wall=False)
        assert ok and u is not None
        us_n15.append(u)
        x = A_MAT @ x + B_MAT[:, 0] * u
        xs_n15.append(x.copy())

    # Swap one design choice at a time, keeping the initial state and limits fixed.
    comparisons = []
    for n, terminal, name in [(3, P_inf, "P_inf"), (15, Q_MAT, "Q")]:
        x = X0.copy()
        positions = [x[0]]
        for _ in range(T):
            u, ok = solve_linear_mpc_step(x, n, terminal)
            if not ok:
                break
            x = A_MAT @ x + B_MAT[:, 0] * u
            positions.append(x[0])
        comparisons.append((n, name, len(positions) - 1, max(positions)))

    # 4. Independent one-step boundary test, not a continuation of the trajectories
    x_gust = np.array([1.02, 0.25])  # already 2 cm past wall with outward velocity!
    _, ok_hard = solve_linear_mpc_step(x_gust, N=15, Qf=P_inf, soft_wall=False)
    u_soft, ok_soft = solve_linear_mpc_step(x_gust, N=15, Qf=P_inf, soft_wall=True)

    return {
        "p_stop_min": float(X0[0] + X0[1] ** 2 / (2.0 * U_MAX)),
        "lqr": {"xs": np.array(xs_lqr), "us": np.array(us_lqr), "p_max": float(np.max(np.array(xs_lqr)[:, 0]))},
        "mpc_n3": {"xs": np.array(xs_n3), "infeasible_step": infeasible_step_n3},
        "mpc_n15": {"xs": np.array(xs_n15), "us": np.array(us_n15), "p_max": float(np.max(np.array(xs_n15)[:, 0])), "u0": us_n15[0]},
        "comparisons": comparisons,
        "gust_test": {"x_gust": x_gust, "hard_feasible": ok_hard, "soft_feasible": ok_soft, "u_soft": u_soft},
    }


def run_horizon_crossover() -> dict:
    """21-batch NumPy timing crossover: O(N) backward Riccati vs. O(N^3) dense condensing."""
    horizons = [5, 10, 20, 30, 50, 80]
    dx0 = X0 - X_REF
    results = []

    def solve_riccati_n(N: int) -> float:
        P = Q_MAT.copy()
        Ks = []
        for _ in range(N):
            S = R_MAT + B_MAT.T @ P @ B_MAT
            K = np.linalg.solve(S, B_MAT.T @ P @ A_MAT)
            P = Q_MAT + A_MAT.T @ P @ (A_MAT - B_MAT @ K)
            Ks.append(K)
        return float(-(Ks[-1] @ dx0)[0])

    def solve_dense_n(N: int) -> float:
        Phi, Gamma = build_condensing(N)
        Q_bar = sla.block_diag(*([Q_MAT] * N))
        R_bar = sla.block_diag(*([R_MAT] * N))
        H_u = Gamma.T @ Q_bar @ Gamma + R_bar
        g_u = Gamma.T @ Q_bar @ (Phi @ dx0)
        U = -np.linalg.solve(H_u, g_u)
        return float(U[0])

    def bench(fn, batches: int = 21, per_batch: int = 10) -> dict:
        for _ in range(3):
            fn()
        vals = []
        for _ in range(batches):
            t0 = time.perf_counter()
            for _ in range(per_batch):
                fn()
            t1 = time.perf_counter()
            vals.append(((t1 - t0) * 1000.0) / per_batch)
        vals.sort()
        return {"min_ms": vals[0], "p50_ms": vals[batches // 2], "max_ms": vals[-1]}

    for N in horizons:
        r_dp = bench(lambda n=N: solve_riccati_n(n))
        r_dn = bench(lambda n=N: solve_dense_n(n))
        results.append({"N": N, "riccati_p50_ms": r_dp["p50_ms"], "dense_p50_ms": r_dn["p50_ms"], "riccati": r_dp, "dense": r_dn})

    cpu_model = platform.processor() or "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    return {"cpu": cpu_model, "python": platform.python_version(), "numpy": np.__version__, "rows": results}


def main() -> None:
    lqr = run_lqr_2step_and_dare()
    brk = run_braking_simulations(lqr["P_inf"], lqr["K_inf"])
    cr = run_horizon_crossover()

    print("=== 1. 2-Step Backward Riccati vs. Dense Condensing & DARE ===")
    print(f"K1 = {lqr['K1'].round(4).tolist()}, K0 = {lqr['K0'].round(4).tolist()}")
    print(f"u_dp = {lqr['u_dp'].round(6).tolist()}, u_dense = {lqr['u_dense'].round(6).tolist()}, max_diff = {lqr['max_diff_dp_dense']:.2e}")
    print(f"DARE K_inf = {lqr['K_inf'].round(4).tolist()}, P_inf = {lqr['P_inf'].round(3).tolist()}")

    print("\n=== 2. 1D Hard-Wall Braking Simulations (p_wall = 1.00 m, |u| <= 2.2 m/s^2) ===")
    print(f"Physical minimum stopping pos = {brk['p_stop_min']:.4f} m (< 1.00 m)")
    print(f"LQR + clip: p_max = {brk['lqr']['p_max']:.4f} m (violation = {max(0.0, brk['lqr']['p_max']-P_WALL)*1000:.1f} mm), u0 = {brk['lqr']['us'][0]:.3f} m/s^2")
    print(f"MPC (N=3, hard, Qf=Q): infeasible at step k = {brk['mpc_n3']['infeasible_step']} (t = {brk['mpc_n3']['infeasible_step']*DT:.1f} s)")
    print(f"MPC (N=15, hard, Qf=P_inf): p_max = {brk['mpc_n15']['p_max']:.4f} m (violation = {max(0.0, brk['mpc_n15']['p_max']-P_WALL)*1000:.1f} mm), u0 = {brk['mpc_n15']['u0']:.3f} m/s^2")
    for n, name, count, peak in brk["comparisons"]:
        print(f"MPC (N={n}, Qf={name}): feasible steps={count}, sampled peak={peak:.4f} m")
    g = brk["gust_test"]
    print(f"Boundary snapshot x={g['x_gust'].tolist()}: hard_feasible={g['hard_feasible']}, soft_feasible={g['soft_feasible']}, u_soft={g['u_soft']:.3f} m/s^2")

    print("\n=== 3. 21-Batch Horizon Complexity Crossover (NumPy/SciPy) ===")
    print(f"CPU: {cr['cpu']}, Python {cr['python']}, NumPy {cr['numpy']}")
    for row in cr["rows"]:
        print(f"  N={row['N']:2d}: Riccati O(N) p50={row['riccati_p50_ms']:.3f} ms | Dense O(N^3) p50={row['dense_p50_ms']:.3f} ms")


if __name__ == "__main__":
    main()
