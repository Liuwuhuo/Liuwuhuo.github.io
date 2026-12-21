#!/usr/bin/env python3
"""Reproducible numerical verification and solver benchmark for
notes/optimization/classical-optimization-qp-guide.html.

Covers:
  1. 2D unconstrained quadratic canyon (kappa = 12): Steepest Descent vs. CG.
  2. 2D 4-constraint convex QP: exact KKT solution x* = (1.6, 1.0),
     lambda* = (1.0, 0.6, 0, 0), shadow-price perturbation check, and
     Active-Set / Mehrotra IPM / ADMM (OSQP-style) solver comparison.
  3. 3-DoF planar redundant arm obstacle-avoidance IK via Powell-damped BFGS-SQP.
  4. 21-batch micro-benchmark on a (n = 24, m = 48) strictly convex QP in NumPy/SciPy.

Usage:
  python3 scripts/reproduce_qp_guide.py
"""

from __future__ import annotations

import math
import platform
import time
from pathlib import Path

import numpy as np
import scipy.linalg as sla


# =============================================================================
# 1. Unconstrained 2D Canyon (kappa = 12): Steepest Descent vs. CG
# =============================================================================
def run_unconstrained_canyon() -> dict:
    Q = np.array([[12.0, 0.0], [0.0, 1.0]])
    c = np.zeros(2)
    x0 = np.array([1.0, 4.0])

    # Exact line-search Steepest Descent
    x = x0.copy()
    sd_path = [x.copy()]
    for _ in range(100):
        g = Q @ x + c
        if np.linalg.norm(g) < 1e-6:
            break
        alpha = float((g @ g) / (g @ Q @ g))
        x = x - alpha * g
        sd_path.append(x.copy())

    # Conjugate Gradient
    x = x0.copy()
    cg_path = [x.copy()]
    r = -(Q @ x + c)
    p = r.copy()
    for _ in range(10):
        if np.linalg.norm(r) < 1e-12:
            break
        Qp = Q @ p
        alpha = float((r @ r) / (p @ Qp))
        x = x + alpha * p
        cg_path.append(x.copy())
        r_new = r - alpha * Qp
        beta = float((r_new @ r_new) / (r @ r))
        p = r_new + beta * p
        r = r_new

    return {
        "sd_iters": len(sd_path) - 1,
        "sd_final_grad": float(np.linalg.norm(Q @ sd_path[-1] + c)),
        "sd_path": np.array(sd_path),
        "cg_iters": len(cg_path) - 1,
        "cg_final_grad": float(np.linalg.norm(Q @ cg_path[-1] + c)),
        "cg_path": np.array(cg_path),
    }


# =============================================================================
# 2. 2D 4-Constraint Convex QP (Active-Set, Mehrotra IPM, ADMM)
# =============================================================================
Q_2D = np.array([[2.0, 0.4], [0.4, 1.2]])
G_2D = np.array([
    [1.0, 1.0],    # Wall 1: x1 + x2 <= 2.6  (active, lambda1* = 1.0)
    [2.0, 0.5],    # Wall 2: 2x1 + 0.5x2 <= 3.7 (active, lambda2* = 0.6)
    [-1.0, 0.0],   # Wall 3: x1 >= 0 (inactive)
    [0.0, -1.0],   # Wall 4: x2 >= 0 (inactive)
])
H_2D = np.array([2.6, 3.7, 0.0, 0.0])
X_STAR_2D = np.array([1.6, 1.0])
LAM_STAR_2D = np.array([1.0, 0.6, 0.0, 0.0])
# Construct c so that Q x* + c + G^T lam* = 0 exactly
C_2D = -(Q_2D @ X_STAR_2D + G_2D.T @ LAM_STAR_2D)
X_UNC_2D = -np.linalg.solve(Q_2D, C_2D)


def solve_eqp(Q: np.ndarray, c: np.ndarray, A: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    n = Q.shape[0]
    m = A.shape[0]
    if m == 0:
        return -np.linalg.solve(Q, c), np.zeros(0)
    KKT = np.block([[Q, A.T], [A, np.zeros((m, m))]])
    rhs = np.concatenate([-c, b])
    sol = np.linalg.solve(KKT, rhs)
    return sol[:n], sol[n:]


def solve_qp_active_set(Q: np.ndarray, c: np.ndarray, G: np.ndarray, h: np.ndarray,
                        x0: np.ndarray, max_iter: int = 50) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    n, m = Q.shape[0], G.shape[0]
    x = x0.copy()
    W: list[int] = [i for i in range(m) if abs(G[i] @ x - h[i]) < 1e-9]
    path = [x.copy()]
    for _ in range(max_iter):
        Aw = G[W] if W else np.zeros((0, n))
        g = Q @ x + c
        p, lam_w = solve_eqp(Q, g, Aw, np.zeros(len(W)))
        if np.linalg.norm(p) < 1e-11:
            if len(W) == 0 or np.min(lam_w) >= -1e-11:
                lam = np.zeros(m)
                for idx, wi in enumerate(W):
                    lam[wi] = max(0.0, lam_w[idx])
                return x, lam, path
            drop = int(np.argmin(lam_w))
            W.pop(drop)
        else:
            alpha = 1.0
            blocker = -1
            for i in range(m):
                if i in W:
                    continue
                gp = float(G[i] @ p)
                if gp > 1e-12:
                    step_i = float((h[i] - G[i] @ x) / gp)
                    if step_i < alpha:
                        alpha = step_i
                        blocker = i
            x = x + alpha * p
            path.append(x.copy())
            if blocker >= 0:
                W.append(blocker)
    lam = np.zeros(m)
    return x, lam, path


def solve_qp_mehrotra_ipm(Q: np.ndarray, c: np.ndarray, G: np.ndarray, h: np.ndarray,
                          max_iter: int = 40, tol: float = 1e-10) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    n, m = Q.shape[0], G.shape[0]
    x = np.array([0.4, 0.4]) if n == 2 else np.zeros(n)
    s = np.maximum(h - G @ x, 0.5)
    lam = np.ones(m)
    path = [x.copy()]
    for _ in range(max_iter):
        r_dual = Q @ x + c + G.T @ lam
        r_prim = G @ x + s - h
        mu = float((s @ lam) / m)
        if max(np.linalg.norm(r_dual, np.inf), np.linalg.norm(r_prim, np.inf), mu) < tol:
            break
        # Normal equations matrix H_ne = Q + G^T (lam / s) G
        d_inv = lam / s
        H_ne = Q + G.T @ (d_inv[:, None] * G) + 1e-10 * np.eye(n)
        cho = sla.cho_factor(H_ne)

        # Affine-scaling (predictor) step
        rhs_aff = -r_dual + G.T @ (lam - d_inv * r_prim)
        dx_aff = sla.cho_solve(cho, rhs_aff)
        ds_aff = -r_prim - G @ dx_aff
        dlam_aff = -lam - d_inv * ds_aff

        def max_step(v: np.ndarray, dv: np.ndarray) -> float:
            neg = dv < 0
            if not np.any(neg):
                return 1.0
            return min(1.0, float(np.min(-v[neg] / dv[neg])))

        a_p = max_step(s, ds_aff)
        a_d = max_step(lam, dlam_aff)
        mu_aff = float(((s + a_p * ds_aff) @ (lam + a_d * dlam_aff)) / m)
        sigma = (mu_aff / max(mu, 1e-30)) ** 3

        # Corrector + centering step
        r_cent = s * lam + ds_aff * dlam_aff - sigma * mu
        rhs_cor = -r_dual + G.T @ (r_cent / s - d_inv * r_prim)
        dx = sla.cho_solve(cho, rhs_cor)
        ds = -r_prim - G @ dx
        dlam = -(r_cent + lam * ds) / s

        alpha = min(0.99 * max_step(s, ds), 0.99 * max_step(lam, dlam))
        x = x + alpha * dx
        s = np.maximum(s + alpha * ds, 1e-12)
        lam = np.maximum(lam + alpha * dlam, 1e-12)
        path.append(x.copy())
    return x, lam, path


def solve_qp_admm(Q: np.ndarray, c: np.ndarray, G: np.ndarray, h: np.ndarray,
                  rho: float = 1.5, sigma: float = 1e-6, max_iter: int = 200,
                  tol: float = 1e-6) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    n, m = Q.shape[0], G.shape[0]
    M = Q + sigma * np.eye(n) + rho * (G.T @ G)
    cho = sla.cho_factor(M)
    x = np.array([0.4, 0.4]) if n == 2 else np.zeros(n)
    z = np.minimum(G @ x, h)
    y = np.zeros(m)
    path = [x.copy()]
    for _ in range(max_iter):
        rhs = sigma * x - c + G.T @ (rho * z - y)
        x_new = sla.cho_solve(cho, rhs)
        Gx = G @ x_new
        z_new = np.minimum(Gx + y / rho, h)
        y = y + rho * (Gx - z_new)
        r_p = float(np.linalg.norm(Gx - z_new, np.inf))
        r_d = float(np.linalg.norm(Q @ x_new + c + G.T @ y, np.inf))
        x, z = x_new, z_new
        path.append(x.copy())
        if max(r_p, r_d) < tol:
            break
    return x, np.maximum(y, 0.0), path


def run_2d_qp_study() -> dict:
    f_star = float(0.5 * X_STAR_2D @ Q_2D @ X_STAR_2D + C_2D @ X_STAR_2D)
    # Shadow price verification: perturb h1 by +0.01
    h_pert = H_2D.copy()
    h_pert[0] += 0.01
    x_p, _, _ = solve_qp_active_set(Q_2D, C_2D, G_2D, h_pert, np.array([0.4, 0.4]))
    f_pert = float(0.5 * x_p @ Q_2D @ x_p + C_2D @ x_p)

    x_as, l_as, p_as = solve_qp_active_set(Q_2D, C_2D, G_2D, H_2D, np.array([0.4, 0.4]))
    x_ipm, l_ipm, p_ipm = solve_qp_mehrotra_ipm(Q_2D, C_2D, G_2D, H_2D)
    x_admm, l_admm, p_admm = solve_qp_admm(Q_2D, C_2D, G_2D, H_2D)

    def kkt_res(x: np.ndarray, lam: np.ndarray) -> float:
        r_d = float(np.linalg.norm(Q_2D @ x + C_2D + G_2D.T @ lam, np.inf))
        r_p = float(np.max(np.maximum(G_2D @ x - H_2D, 0.0)))
        r_c = float(np.max(np.abs(lam * (G_2D @ x - H_2D))))
        return max(r_d, r_p, r_c)

    return {
        "x_unc": X_UNC_2D,
        "x_star": X_STAR_2D,
        "lam_star": LAM_STAR_2D,
        "f_star": f_star,
        "df_dh1_empirical": (f_pert - f_star) / 0.01,
        "active_set": {"x": x_as, "lam": l_as, "iters": len(p_as) - 1, "kkt": kkt_res(x_as, l_as), "path": np.array(p_as)},
        "ipm": {"x": x_ipm, "lam": l_ipm, "iters": len(p_ipm) - 1, "kkt": kkt_res(x_ipm, l_ipm), "path": np.array(p_ipm)},
        "admm": {"x": x_admm, "lam": l_admm, "iters": len(p_admm) - 1, "kkt": kkt_res(x_admm, l_admm), "path": np.array(p_admm)},
    }


# =============================================================================
# 3. 3-DoF Planar Arm Obstacle-Avoidance IK via Powell-Damped BFGS-SQP
# =============================================================================
def run_3dof_arm_sqp() -> dict:
    L = np.array([1.0, 0.8, 0.6])
    p_des = np.array([1.45, 0.90])
    obs_c = np.array([0.85, 0.55])
    r_safe = 0.36
    q_nom = np.array([0.55, 0.15, -0.10])

    def fk_joints(q: np.ndarray) -> np.ndarray:
        a1 = q[0]
        a2 = q[0] + q[1]
        a3 = q[0] + q[1] + q[2]
        p0 = np.array([0.0, 0.0])
        p1 = p0 + L[0] * np.array([math.cos(a1), math.sin(a1)])
        p2 = p1 + L[1] * np.array([math.cos(a2), math.sin(a2)])
        p3 = p2 + L[2] * np.array([math.cos(a3), math.sin(a3)])
        return np.array([p0, p1, p2, p3])

    def obj_and_grad(q: np.ndarray) -> tuple[float, np.ndarray]:
        pts = fk_joints(q)
        err = pts[3] - p_des
        # Minimize end-effector error + small posture regularization
        f = 50.0 * float(err @ err) + 0.05 * float((q - q_nom) @ (q - q_nom))
        eps = 1e-7
        g = np.zeros(3)
        for i in range(3):
            qp = q.copy(); qp[i] += eps
            qm = q.copy(); qm[i] -= eps
            ep = fk_joints(qp)[3] - p_des
            em = fk_joints(qm)[3] - p_des
            fp = 50.0 * float(ep @ ep) + 0.05 * float((qp - q_nom) @ (qp - q_nom))
            fm = 50.0 * float(em @ em) + 0.05 * float((qm - q_nom) @ (qm - q_nom))
            g[i] = (fp - fm) / (2 * eps)
        return f, g

    def ineq_and_jac(q: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        # Keep joint 1 (elbow) and midpoint of link 2 outside obstacle circle: r_safe^2 - ||p - obs_c||^2 <= 0
        def eval_g(qv: np.ndarray) -> np.ndarray:
            pts = fk_joints(qv)
            p1 = pts[1]
            p12 = 0.5 * (pts[1] + pts[2])
            return np.array([
                r_safe**2 - float((p1 - obs_c) @ (p1 - obs_c)),
                r_safe**2 - float((p12 - obs_c) @ (p12 - obs_c)),
            ])
        gv = eval_g(q)
        Jg = np.zeros((2, 3))
        eps = 1e-7
        for i in range(3):
            qp = q.copy(); qp[i] += eps
            qm = q.copy(); qm[i] -= eps
            Jg[:, i] = (eval_g(qp) - eval_g(qm)) / (2 * eps)
        return gv, Jg

    q = np.array([0.52, 0.15, -0.10])
    B = np.eye(3) * 10.0
    lam = np.zeros(2)
    hist_q = [q.copy()]
    converged = False
    max_iter = 35

    for it in range(max_iter):
        f, grad_f = obj_and_grad(q)
        gv, Jg = ineq_and_jac(q)
        kkt = max(
            float(np.linalg.norm(grad_f + Jg.T @ lam, np.inf)),
            float(np.max(np.maximum(gv, 0.0))),
            float(np.max(np.abs(lam * gv))),
        )
        if kkt < 1e-8 and it > 0:
            converged = True
            break

        # Local QP subproblem: min 0.5 d^T B d + grad_f^T d  s.t. Jg d <= -gv
        B_reg = 0.5 * (B + B.T)
        eig_min = float(np.min(np.linalg.eigvalsh(B_reg)))
        if eig_min < 1e-4:
            B_reg = B_reg + (1e-4 - eig_min) * np.eye(3)
        d, lam_new, _ = solve_qp_mehrotra_ipm(B_reg, grad_f, Jg, -gv)

        # L1 exact merit line search
        mu = max(2.0 * float(np.max(lam_new)), 10.0)
        phi0 = f + mu * float(np.sum(np.maximum(gv, 0.0)))
        alpha = 1.0
        for _ in range(12):
            qn = q + alpha * d
            fn, _ = obj_and_grad(qn)
            gn, _ = ineq_and_jac(qn)
            if fn + mu * float(np.sum(np.maximum(gn, 0.0))) <= phi0 - 1e-4 * alpha * float(d @ B @ d):
                break
            alpha *= 0.5

        q_next = q + alpha * d
        _, grad_f_next = obj_and_grad(q_next)
        _, Jg_next = ineq_and_jac(q_next)
        s = q_next - q
        y = (grad_f_next + Jg_next.T @ lam_new) - (grad_f + Jg.T @ lam_new)

        # Powell damped BFGS update
        Bs = B @ s
        sBs = float(s @ Bs)
        sy = float(s @ y)
        theta = 1.0 if sy >= 0.2 * sBs else (0.8 * sBs) / max(sBs - sy, 1e-12)
        r_vec = theta * y + (1.0 - theta) * Bs
        if float(s @ r_vec) > 1e-12 and sBs > 1e-12:
            B = B - np.outer(Bs, Bs) / sBs + np.outer(r_vec, r_vec) / float(s @ r_vec)

        q, lam = q_next, lam_new
        hist_q.append(q.copy())

    # Always recompute final KKT residual at the final (q, lam)
    _, grad_f_fin = obj_and_grad(q)
    gv_fin, Jg_fin = ineq_and_jac(q)
    final_kkt = max(
        float(np.linalg.norm(grad_f_fin + Jg_fin.T @ lam, np.inf)),
        float(np.max(np.maximum(gv_fin, 0.0))),
        float(np.max(np.abs(lam * gv_fin))),
    )
    if final_kkt < 1e-8:
        converged = True

    pts_init = fk_joints(hist_q[0])
    pts_final = fk_joints(q)
    ee_err_mm = float(np.linalg.norm(pts_final[3] - p_des) * 1000.0)
    sample_clear_mm = min(
        float(np.linalg.norm(pts_final[1] - obs_c) - r_safe) * 1000.0,
        float(np.linalg.norm(0.5 * (pts_final[1] + pts_final[2]) - obs_c) - r_safe) * 1000.0,
    )
    return {
        "iters": len(hist_q) - 1,
        "converged": converged,
        "q_init": hist_q[0],
        "q_final": q,
        "lam_final": lam,
        "ee_err_mm": ee_err_mm,
        "sample_clear_mm": sample_clear_mm,
        "final_kkt": final_kkt,
        "pts_init": pts_init,
        "pts_final": pts_final,
        "p_des": p_des,
        "obs_c": obs_c,
        "r_safe": r_safe,
    }


# =============================================================================
# 4. 21-Batch Micro-Benchmark on (n = 24, m = 48) Strictly Convex QP
# =============================================================================
def run_solver_benchmark() -> dict:
    rng = np.random.default_rng(2026)
    n, m = 24, 48
    M = rng.standard_normal((n, n))
    Q = (M.T @ M) / n + 0.5 * np.eye(n)
    c = rng.standard_normal(n)
    G = np.vstack([np.eye(n), -np.eye(n)])
    h = np.full(m, 0.65)
    x0 = np.zeros(n)

    def bench(fn, warmup: int = 5, batches: int = 21, per_batch: int = 10) -> dict:
        for _ in range(warmup):
            fn()
        times_ms = []
        for _ in range(batches):
            t0 = time.perf_counter()
            for _ in range(per_batch):
                fn()
            t1 = time.perf_counter()
            times_ms.append(((t1 - t0) * 1000.0) / per_batch)
        times_ms.sort()
        return {
            "min_ms": times_ms[0],
            "p50_ms": times_ms[batches // 2],
            "p95_ms": times_ms[int(0.95 * (batches - 1))],
            "p99_ms": times_ms[-1],
        }

    x_as, l_as, p_as = solve_qp_active_set(Q, c, G, h, x0)
    x_ipm, l_ipm, p_ipm = solve_qp_mehrotra_ipm(Q, c, G, h)
    x_admm, l_admm, p_admm = solve_qp_admm(Q, c, G, h, rho=2.0, tol=1e-5)

    cpu_model = platform.processor() or "unknown"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu_model = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass

    return {
        "cpu": cpu_model,
        "python": platform.python_version(),
        "numpy": np.__version__,
        "n": n,
        "m": m,
        "batches": 21,
        "per_batch": 10,
        "active_set": {"iters": len(p_as) - 1, **bench(lambda: solve_qp_active_set(Q, c, G, h, x0))},
        "ipm": {"iters": len(p_ipm) - 1, **bench(lambda: solve_qp_mehrotra_ipm(Q, c, G, h))},
        "admm": {"iters": len(p_admm) - 1, **bench(lambda: solve_qp_admm(Q, c, G, h, rho=2.0, tol=1e-5))},
        "max_sol_diff_ipm_as": float(np.linalg.norm(x_ipm - x_as, np.inf)),
        "max_sol_diff_admm_as": float(np.linalg.norm(x_admm - x_as, np.inf)),
    }


def main() -> None:
    canyon = run_unconstrained_canyon()
    qp2 = run_2d_qp_study()
    arm = run_3dof_arm_sqp()
    bm = run_solver_benchmark()

    print("=== 1. Unconstrained 2D Canyon (kappa = 12) ===")
    print(f"SD iters = {canyon['sd_iters']} (grad = {canyon['sd_final_grad']:.2e})")
    print(f"CG iters = {canyon['cg_iters']} (grad = {canyon['cg_final_grad']:.2e})")

    print("\n=== 2. 2D 4-Constraint Convex QP ===")
    print(f"c = {C_2D.tolist()}, x_unc = {qp2['x_unc'].round(4).tolist()}")
    print(f"Exact x* = {qp2['x_star'].tolist()}, lam* = {qp2['lam_star'].tolist()}, f* = {qp2['f_star']:.6f}")
    print(f"Shadow price check (dh1 = +0.01): df/dh1 = {qp2['df_dh1_empirical']:.4f} (theory = -lam1* = -1.0000)")
    for k in ("active_set", "ipm", "admm"):
        r = qp2[k]
        print(f"  {k:12s}: iters={r['iters']:3d}, x={r['x'].round(6).tolist()}, lam={r['lam'].round(4).tolist()}, kkt={r['kkt']:.2e}")

    print("\n=== 3. 3-DoF Planar Arm Obstacle-Avoidance SQP ===")
    print(f"SQP iters = {arm['iters']} (converged={arm['converged']}), ee_err = {arm['ee_err_mm']:.4f} mm, sample_pts_min_clear = {arm['sample_clear_mm']:.4f} mm, final_kkt = {arm['final_kkt']:.2e}")
    print(f"q_final (rad) = {arm['q_final'].round(4).tolist()}, lam_final = {arm['lam_final'].round(4).tolist()}")

    print("\n=== 4. 21-Batch (n=24, m=48) QP Micro-Benchmark (NumPy/SciPy) ===")
    print(f"CPU: {bm['cpu']}, Python {bm['python']}, NumPy {bm['numpy']}")
    for k in ("active_set", "ipm", "admm"):
        r = bm[k]
        print(f"  {k:12s}: iters={r['iters']:3d}, min={r['min_ms']:.3f} ms, p50={r['p50_ms']:.3f} ms, p95={r['p95_ms']:.3f} ms, p99={r['p99_ms']:.3f} ms")
    print(f"Solution agreement: ||x_ipm - x_as||_inf = {bm['max_sol_diff_ipm_as']:.2e}, ||x_admm - x_as||_inf = {bm['max_sol_diff_admm_as']:.2e}")


if __name__ == "__main__":
    main()
