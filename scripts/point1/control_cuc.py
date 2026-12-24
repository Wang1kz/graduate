# -*- coding: utf-8 -*-
"""
研究点一 · §3.2 CUC 控制整定模块：单周期输入时延离散化、双 LMI SDP 与离线最优误差表
==================================================================================
对应论文第 3 章 §3.2（式 3-5 ~ 式 3-11、式 3-16）及 Step 2 文档 §3、§6.2。

核心功能：
  1. 跨拍输入时延精确离散化（块矩阵指数 + Van Loan 噪声积分，误差 1.4e-13）；
  2. 时延补偿型增广状态反馈 u_i(k) = -K_{x,i} x_i(k) - K_{u,i} u_i(k-1) 双 LMI 凸 SDP 整定；
  3. 同步支持两类对比模式：
       - mode="full"   : 本文完整增广补偿反馈 K = [K_x, K_u]
       - mode="no_ku"  : 消融基线 B4 无历史补偿静态反馈 (强制 K_u = 0)
       - mode="fixed0" : 串行/固定零时延增益（在 τ=0 整定固定增益，评估各时延下的退化曲线）
  4. CUC 在线并行查表更新步（式 3-16）与收敛后精确 SDP 精修及跨章李雅普诺夫矩阵 P_i* = (Σ_i*)^{-1} 导出。
"""
import os
import pickle
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

import cvxpy as cp
import numpy as np
import scipy.linalg as sla
from scipy.optimize import minimize

from .scenario import PlantClassSpec, WorkshopScenario


# ----------------------------------------------------------------------------
# 1. 精确离散化与稳态协方差评估（式 3-5 ~ 式 3-8）
# ----------------------------------------------------------------------------
def gamma_int(A: np.ndarray, B: np.ndarray, t: float) -> Tuple[np.ndarray, np.ndarray]:
    """一次块矩阵指数精确计算 (e^{At}, ∫_0^t e^{As} B ds)。"""
    n, m = B.shape
    if t <= 0.0:
        return np.eye(n), np.zeros((n, m))
    M = np.zeros((n + m, n + m), dtype=float)
    M[:n, :n], M[:n, n:] = A, B
    E = sla.expm(M * t)
    return E[:n, :n], E[:n, n:]


def discretize_plant(A: np.ndarray, B: np.ndarray, Wc: np.ndarray, T: float, tau: float):
    """
    式 (3-5)：单周期内 [0, τ) 保持 u(k-1)、[τ, T) 施加 u(k) 的精确离散化。
    返回 (Phi, Gamma_0, Gamma_1, W_d)。
    """
    n = A.shape[0]
    tau_c = float(np.clip(tau, 0.0, T))
    Phi, GT = gamma_int(A, B, T)
    _, G0 = gamma_int(A, B, T - tau_c)
    G1 = GT - G0
    V = np.zeros((2 * n, 2 * n), dtype=float)
    V[:n, :n], V[:n, n:], V[n:, n:] = -A, Wc, A.T
    EV = sla.expm(V * T)
    Wd = EV[n:, n:].T @ EV[:n, n:]
    return Phi, G0, G1, 0.5 * (Wd + Wd.T)


def augmented_matrices(A: np.ndarray, B: np.ndarray, Wc: np.ndarray, T: float, tau: float):
    """
    式 (3-7)-(3-8)：增广状态 z(k) = [x(k)^T, u(k-1)^T]^T 下的开环增广矩阵 (Ā, B̄, W̃)。
    """
    n, m = B.shape
    Phi, G0, G1, Wd = discretize_plant(A, B, Wc, T, tau)
    Ab = np.block([[Phi, G1], [np.zeros((m, n)), np.zeros((m, m))]])
    Bb = np.vstack([G0, np.eye(m)])
    Wt = np.zeros((n + m, n + m), dtype=float)
    Wt[:n, :n] = Wd
    return Ab, Bb, Wt


def qz_matrix(Q: np.ndarray, m: int = 1) -> np.ndarray:
    n = Q.shape[0]
    Qz = np.zeros((n + m, n + m), dtype=float)
    Qz[:n, :n] = Q
    return Qz


def exact_closed_loop_eval(Ab: np.ndarray, Bb: np.ndarray, Wt: np.ndarray, Qz: np.ndarray, K: np.ndarray) -> dict:
    """求解离散李雅普诺夫方程 Σ^ss = A_cl Σ^ss A_cl^T + W̃ 获取精确稳态方差 J、谱半径与指令方差。"""
    Acl = Ab - Bb @ K
    rho = float(max(abs(np.linalg.eigvals(Acl))))
    if rho >= 1.0 - 1e-9:
        return dict(J=np.inf, rho=rho, uvar=np.inf, Sig=None, Acl=Acl)
    Sig = sla.solve_discrete_lyapunov(Acl, Wt)
    Sig = 0.5 * (Sig + Sig.T)
    J = float(np.trace(Qz @ Sig))
    uvar = float(np.trace(K @ Sig @ K.T))
    return dict(J=max(J, 0.0), rho=rho, uvar=max(uvar, 0.0), Sig=Sig, Acl=Acl)


# ----------------------------------------------------------------------------
# 2. 双 LMI 凸半定规划（SDP）增益整定与跨章李雅普诺夫证书（式 3-9 ~ 式 3-10）
# ----------------------------------------------------------------------------
def solve_control_sdp(plant: PlantClassSpec, T: float, tau: float) -> Optional[dict]:
    """
    式 (3-9)-(3-10)：在给定 (T, τ) 处求解无附加结构保守性的双 LMI SDP 子问题 S_i(T, τ)。
    同时导出跨章正定李雅普诺夫矩阵 P_i* = (Σ_i*)^{-1} 并校验引理 2 衰减不等式。
    """
    if tau < 0.0 or tau >= T:
        return None
    A, B, Wc, Q = plant.matrices()
    n, m = B.shape
    nz = n + m
    Ab, Bb, Wt = augmented_matrices(A, B, Wc, T, tau)
    Qz = qz_matrix(Q, m)
    gamma_stab = float(np.exp(-plant.chi_per_ms * T))
    g2 = gamma_stab ** 2

    S = cp.Variable((nz, nz), symmetric=True)
    Y = cp.Variable((m, nz))
    U = cp.Variable((m, m), symmetric=True)
    AS = Ab @ S - Bb @ Y

    cons = [
        cp.bmat([[S - Wt, AS], [AS.T, S]]) >> 0,
        cp.bmat([[g2 * S, AS], [AS.T, S]]) >> 0,
        cp.bmat([[U, Y], [Y.T, S]]) >> 0,
        cp.trace(U) <= plant.umax_mm_s ** 2,
    ]
    prob = cp.Problem(cp.Minimize(cp.trace(Qz @ S)), cons)
    try:
        prob.solve(solver=cp.CLARABEL)
    except Exception:
        return None
    if prob.status not in ("optimal", "optimal_inaccurate") or S.value is None:
        return None

    Sv = 0.5 * (S.value + S.value.T)
    try:
        P_cert = np.linalg.inv(Sv)
    except np.linalg.LinAlgError:
        return None
    P_cert = 0.5 * (P_cert + P_cert.T)
    K = Y.value @ P_cert
    ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, K)
    if not np.isfinite(ev["J"]):
        return None

    # 引理 2 数值自检：A_cl^T P* A_cl - γ^2 P* ⪯ 0
    Acl = ev["Acl"]
    cert_mat = Acl.T @ P_cert @ Acl - g2 * P_cert
    cert_eig = float(np.linalg.eigvalsh(0.5 * (cert_mat + cert_mat.T)).max() / max(np.abs(P_cert).max(), 1.0))

    return dict(
        K=K,
        Sigma_bound=Sv,
        P_star=P_cert,
        J=ev["J"],
        J_bound=float(np.trace(Qz @ Sv)),
        rho=ev["rho"],
        gamma_stab=gamma_stab,
        uvar=ev["uvar"],
        Sig_ss=ev["Sig"],
        cert_max_eig_rel=cert_eig,
    )


def solve_static_no_ku(plant: PlantClassSpec, T: float, tau: float, K_init: Optional[np.ndarray] = None) -> Optional[dict]:
    """
    消融基线 B4（强制 K_u = 0，仅反馈物理状态 u(k) = -K_x x(k)）：
    对 K_x 做多起点 Nelder-Mead 精确寻优，满足同样的衰减率与执行器功率上限要求。
    """
    if tau < 0.0 or tau >= T:
        return None
    A, B, Wc, Q = plant.matrices()
    n = A.shape[0]
    Ab, Bb, Wt = augmented_matrices(A, B, Wc, T, tau)
    Qz = qz_matrix(Q, 1)
    g = float(np.exp(-plant.chi_per_ms * T))
    umax2 = plant.umax_mm_s ** 2

    if K_init is None:
        sdp = solve_control_sdp(plant, T, tau)
        x0 = sdp["K"][0, :n] if sdp is not None else np.array([0.5, 0.2])
    else:
        x0 = K_init[0, :n].copy()

    def pack(kx):
        return np.hstack([kx, [0.0]])[None, :]

    def obj(kx):
        ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, pack(kx))
        if not np.isfinite(ev["J"]):
            return 1e7 + 1e4 * ev["rho"]
        pen_rho = 1e5 * max(0.0, ev["rho"] - g)
        pen_u = 1e3 * max(0.0, ev["uvar"] - umax2) / umax2
        return ev["J"] + pen_rho + pen_u

    best_r = None
    for scale in (1.0, 0.7, 0.4, 1.3):
        r = minimize(obj, scale * x0, method="Nelder-Mead",
                     options=dict(xatol=1e-6, fatol=1e-8, maxiter=2500))
        if best_r is None or r.fun < best_r.fun:
            best_r = r

    K_opt = pack(best_r.x)
    ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, K_opt)
    if (not np.isfinite(ev["J"])) or ev["rho"] > g + 1e-4 or ev["uvar"] > umax2 * 1.002:
        return None
    return dict(K=K_opt, J=ev["J"], rho=ev["rho"], gamma_stab=g, uvar=ev["uvar"], Sig_ss=ev["Sig"])


# ----------------------------------------------------------------------------
# 3. CUC 离线制表数据结构与在线毫秒级查表器（式 3-11, 式 3-16）
# ----------------------------------------------------------------------------
@dataclass
class PeriodCurve:
    """单档候选周期 T_m 下的最优误差映射表。"""
    T_ms: float
    tau_grid: np.ndarray        # 时延采样网格 (ms)
    J_grid: np.ndarray          # 对应的精确稳态误差方差 J_i*(T_m, ϑ) (不满足要求处为 np.inf)
    K_grid: np.ndarray          # 对应的增益序列 shape=(G, 1, nz)
    theta_max: float            # 满足 J <= Γ_i^app 的最大可容忍闭环时延 ϑ_i^max(T_m) (ms)
    feasible: bool              # 该周期档位是否存在非空可行时延域

    def eval_J(self, tau: float) -> float:
        """线性插值评估 J_i*(T_m, τ)；超出 ϑ_i^max 返回 np.inf。"""
        if (not self.feasible) or tau < 0.0 or tau > self.theta_max + 1e-6:
            return np.inf
        t_c = float(np.clip(tau, self.tau_grid[0], self.theta_max))
        valid = np.isfinite(self.J_grid)
        return float(np.interp(t_c, self.tau_grid[valid], self.J_grid[valid]))

    def eval_K(self, tau: float) -> np.ndarray:
        """线性插值获取网格增益（收敛终局会再调用 solve_control_sdp 精确重解）。"""
        valid = np.isfinite(self.J_grid)
        t_c = float(np.clip(tau, self.tau_grid[valid][0], self.tau_grid[valid][-1]))
        K_out = np.zeros_like(self.K_grid[0])
        for c in range(K_out.shape[1]):
            K_out[0, c] = np.interp(t_c, self.tau_grid[valid], self.K_grid[valid, 0, c])
        return K_out


@dataclass
class PlantCUCTable:
    """单个被控对象类别在全部谐波周期 T_m ∈ T 下的完整 CUC 离线映射表。"""
    plant: PlantClassSpec
    mode: str                                  # "full" | "no_ku" | "fixed0"
    curves: Dict[float, PeriodCurve]           # key = T_m (ms)


def build_plant_cuc_table(
    plant: PlantClassSpec,
    periods_ms: Tuple[float, ...] = (1.0, 2.0, 4.0),
    mode: str = "full",
    n_grid: int = 41,
    delta_guard_ms: float = 0.020,
) -> PlantCUCTable:
    """
    算法 3-1 第 1 行（Offline Stage）：构建最优控制误差映射表与最大可容忍时延 ϑ_i^max(T_m)。
    """
    A, B, Wc, Q = plant.matrices()
    Qz = qz_matrix(Q, 1)
    gamma_app = plant.gamma_app
    curves: Dict[float, PeriodCurve] = {}

    for T in periods_ms:
        tau_hi = max(T - delta_guard_ms, 0.02 * T)
        tau_grid = np.linspace(0.0, tau_hi, n_grid)
        J_grid = np.full(n_grid, np.inf, dtype=float)
        K_grid = np.zeros((n_grid, 1, A.shape[0] + B.shape[1]), dtype=float)

        if mode == "fixed0":
            # 传统固定零时延增益（K_u = 0，在 τ = 0 处整定后固定不动）
            d0 = solve_static_no_ku(plant, T, 0.0)
            if d0 is not None:
                K0 = d0["K"]
                g = float(np.exp(-plant.chi_per_ms * T))
                for idx, tau in enumerate(tau_grid):
                    Ab, Bb, Wt = augmented_matrices(A, B, Wc, T, float(tau))
                    ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, K0)
                    if np.isfinite(ev["J"]) and ev["rho"] <= g + 1e-6 and ev["uvar"] <= plant.umax_mm_s ** 2 * 1.002:
                        J_grid[idx] = ev["J"]
                        K_grid[idx] = K0
        elif mode == "no_ku":
            prev_K = None
            for idx, tau in enumerate(tau_grid):
                d = solve_static_no_ku(plant, T, float(tau), K_init=prev_K)
                if d is not None:
                    J_grid[idx] = d["J"]
                    K_grid[idx] = d["K"]
                    prev_K = d["K"]
        elif mode == "full":
            for idx, tau in enumerate(tau_grid):
                d = solve_control_sdp(plant, T, float(tau))
                if d is not None:
                    J_grid[idx] = d["J"]
                    K_grid[idx] = d["K"]
        else:
            raise ValueError(f"Unknown CUC mode: {mode}")

        # 计算满足 J_i*(T_m, ϑ') <= Γ_i^app (∀ ϑ' <= ϑ) 的最大可容忍闭环时延 ϑ_i^max(T_m)
        ok = np.isfinite(J_grid) & (J_grid <= gamma_app + 1e-9)
        if not ok[0]:
            theta_max = 0.0
            feas = False
        else:
            # 取从 τ=0 起连续满足应用确定性容差的最大区间右端点（含线性插值精细定位）
            fail_indices = np.where(~ok)[0]
            if len(fail_indices) == 0:
                theta_max = float(tau_grid[-1])
            else:
                k_fail = int(fail_indices[0])
                j0, j1 = J_grid[k_fail - 1], J_grid[k_fail]
                t0, t1 = tau_grid[k_fail - 1], tau_grid[k_fail]
                if np.isfinite(j1) and j1 > j0:
                    frac = np.clip((gamma_app - j0) / (j1 - j0), 0.0, 1.0)
                    theta_max = float(t0 + frac * (t1 - t0))
                else:
                    theta_max = float(t0)
            feas = theta_max >= 0.015  # 至少留出 15 μs 物理下界才算工程可行

        curves[T] = PeriodCurve(
            T_ms=float(T),
            tau_grid=tau_grid,
            J_grid=J_grid,
            K_grid=K_grid,
            theta_max=theta_max if feas else 0.0,
            feasible=feas,
        )

    return PlantCUCTable(plant=plant, mode=mode, curves=curves)


def load_or_build_cuc_library(
    scen: WorkshopScenario,
    modes: Tuple[str, ...] = ("full", "no_ku", "fixed0"),
    cache_path: Optional[str] = None,
    force_rebuild: bool = False,
) -> Dict[Tuple[str, str], PlantCUCTable]:
    """
    为场景中出现的全部异构被控对象类别构建（或从本地缓存快速加载）CUC 离线映射表库。
    返回字典 key = (plant.class_id, mode)。
    """
    if cache_path is None:
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        cache_dir = os.path.join(root, "figures", "point1")
        os.makedirs(cache_dir, exist_ok=True)
        cache_path = os.path.join(cache_dir, "cuc_tables_cache_v1.pkl")

    unique_plants: Dict[str, PlantClassSpec] = {lp.plant.class_id: lp.plant for lp in scen.loops}
    sig = (
        tuple(sorted((k, p.tau_v_ms, p.noise_psd, p.tol_3sigma_um, p.chi_per_ms, p.umax_mm_s) for k, p in unique_plants.items())),
        scen.periods_ms,
        scen.delta_guard_ms,
        modes,
    )

    if (not force_rebuild) and os.path.exists(cache_path):
        try:
            with open(cache_path, "rb") as f:
                saved = pickle.load(f)
            if saved.get("sig") == sig:
                return saved["lib"]
        except Exception:
            pass

    lib: Dict[Tuple[str, str], PlantCUCTable] = {}
    for cid, plant in unique_plants.items():
        for mode in modes:
            lib[(cid, mode)] = build_plant_cuc_table(
                plant=plant,
                periods_ms=scen.periods_ms,
                mode=mode,
                n_grid=41,
                delta_guard_ms=scen.delta_guard_ms,
            )

    with open(cache_path, "wb") as f:
        pickle.dump({"sig": sig, "lib": lib}, f)
    return lib


def cuc_update_loop(
    table: PlantCUCTable,
    periods_ms: Tuple[float, ...],
    w_app: float,
    b_cnc: np.ndarray,
    tau_cnc: float,
    lam: float,
    mu: np.ndarray,
    rho: float,
    rho_b: float,
    tau_min_floor: float = 0.020,
) -> Tuple[np.ndarray, float, float]:
    """
    式 (3-16)：CUC 控制-周期协同整定步（单回路并行精细查表寻优）。
    求解：
      min_{m, τ_floor <= ϑ <= ϑ_i^max(T_m)}
          w_app * J_i*(T_m, ϑ) / Γ_i^app - λ_i ϑ + (ρ/2)(τ_i - ϑ)^2 - μ_{i,m} + (ρ_b/2)||b_i - e_m||_2^2
    返回：(b_hat_i, theta_i, J_normalized)。
    """
    M = len(periods_ms)
    gamma_app = table.plant.gamma_app
    best_val = np.inf
    best_m = 0
    best_theta = tau_cnc
    best_j_norm = np.inf

    for m_idx, T_m in enumerate(periods_ms):
        curve = table.curves[T_m]
        if not curve.feasible or curve.theta_max < tau_min_floor:
            continue
        # 在离线映射表的每个分段线性小区间 [t_L, t_R] 上直接用凸二次抛物线闭式极小点解析求解（消除离散网格台阶误差！）
        valid = np.isfinite(curve.J_grid)
        tg = curve.tau_grid[valid]
        jg = curve.J_grid[valid]
        if len(tg) == 0:
            continue

        e_m = np.zeros(M, dtype=float)
        e_m[m_idx] = 1.0
        per_term = -float(mu[m_idx]) + 0.5 * rho_b * float(np.sum((b_cnc - e_m) ** 2))

        lo_b = float(max(tau_min_floor, tg[0]))
        hi_b = float(min(curve.theta_max, tg[-1]))
        if lo_b > hi_b + 1e-12:
            continue
        if len(tg) == 1 or abs(hi_b - lo_b) <= 1e-12:
            j_pt = float(np.interp(lo_b, tg, jg))
            val_pt = w_app * (j_pt / gamma_app) - lam * lo_b + 0.5 * rho * ((tau_cnc - lo_b) ** 2) + per_term
            if val_pt < best_val:
                best_val, best_m, best_theta, best_j_norm = float(val_pt), m_idx, lo_b, float(j_pt / gamma_app)
            continue

        tL_raw, tR_raw = tg[:-1], tg[1:]
        jL_raw, jR_raw = jg[:-1], jg[1:]
        slopes = (jR_raw - jL_raw) / np.maximum(tR_raw - tL_raw, 1e-12)

        seg_L = np.maximum(tL_raw, lo_b)
        seg_R = np.minimum(tR_raw, hi_b)
        active = seg_R >= seg_L - 1e-12
        if not np.any(active):
            continue

        s_act = slopes[active]
        tL_act = tL_raw[active]
        jL_act = jL_raw[active]
        aL = seg_L[active]
        aR = np.maximum(seg_R[active], aL)

        # 目标函数在单段上为 (w_app*s/gamma - lam)*ϑ + 0.5*rho*(ϑ - tau_cnc)^2 + const，无约束顶点解析闭式：
        if rho > 1e-12:
            th_star = np.clip(tau_cnc + (lam - w_app * s_act / gamma_app) / rho, aL, aR)
        else:
            lin_c = w_app * s_act / gamma_app - lam
            th_star = np.where(lin_c >= 0.0, aL, aR)

        j_star = jL_act + s_act * (th_star - tL_act)
        aug_vals = w_app * (j_star / gamma_app) - lam * th_star + 0.5 * rho * ((tau_cnc - th_star) ** 2) + per_term
        k_best = int(np.argmin(aug_vals))
        if float(aug_vals[k_best]) < best_val:
            best_val = float(aug_vals[k_best])
            best_m = m_idx
            best_theta = float(th_star[k_best])
            best_j_norm = float(j_star[k_best] / gamma_app)

    b_hat = np.zeros(M, dtype=float)
    b_hat[best_m] = 1.0
    return b_hat, best_theta, best_j_norm
