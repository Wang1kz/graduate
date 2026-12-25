# -*- coding: utf-8 -*-
"""
研究点一 · §3.3–§3.4 CNC + 边缘编排器算网联合编排模块（MISOCP）与 GCL 生成器
==============================================================================
对应论文第 3 章式 (3-1)～(3-4)、式 (3-12)、式 (3-17) 及 Step 2 文档 §2.2-2.3、§4、§6.2。

求解架构（经典外逼近 + 内点锥精修两阶段精确 MISOCP，参见 Lubin et al., MPC 2018 Pajarito）：
  - Stage A (Polyhedral Outer-Approximation Branch-and-Bound, HiGHS):
    利用旋转二阶锥 f_i * t_i^c >= c_i 与二次罚项 (τ_i - ϑ_i)^2 的向量化支撑超平面簇求全局最优离散结构
    (周期独热变量 b_{i,m} 与全部链路扩展 Korst 整数商变量 n_{ij}^e, n_{i,BE}^e)；
  - Stage B (Exact Continuous SOCP Polishing, Clarabel Interior-Point):
    固定 Stage A 求得的整数变量，直接用原对偶内点法精确求解原始旋转二阶锥 cp.SOC 与精确二次目标，
    确保最终输出的 (f_i, t_i^c, a_i, o_i, τ_i) 以机器精度 (~1e-11) 严格满足旋转二阶锥约束式 (3-1)！
"""
import time
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import cvxpy as cp
import numpy as np

from .scenario import WorkshopScenario


@dataclass
class CNCSolution:
    """CNC 算网编排子问题单步精确求解输出。"""
    feasible: bool
    status: str
    solve_time_s: float
    b: Optional[np.ndarray] = None          # shape=(N, M), 0-1 独热周期选择
    T_ms: Optional[np.ndarray] = None       # shape=(N,), 选定周期 (ms)
    f_cores: Optional[np.ndarray] = None    # shape=(N,), 算力配额 (cores)
    tc_ms: Optional[np.ndarray] = None      # shape=(N,), 计算耗时预算 (ms)
    a_ms: Optional[np.ndarray] = None       # shape=(N,), 采样偏移 (ms)
    o_up1_ms: Optional[np.ndarray] = None   # shape=(N,), 上行首跳门控开启时刻 (ms)
    o_dn1_ms: Optional[np.ndarray] = None   # shape=(N,), 下行首跳门控开启时刻 (ms)
    tau_ms: Optional[np.ndarray] = None     # shape=(N,), 确定性闭环总时延 (ms)
    net_cost: float = np.inf                # F^N(b, f) 算网资源归一化开销
    max_cone_viol: float = 0.0              # max_i (c_i - f_i * t_i^c) 旋转锥残差核验
    fixed_ints: Optional[dict] = None       # 锁定的离散整数商变量（供连续内点锥热精修对比）


def _collect_link_usages(scen: WorkshopScenario) -> Dict[str, List[Tuple[int, str, float, float]]]:
    """
    收集每条有向链路 e 上承载的全部控制流传输事件：
    返回 dict[link_id] -> list of (loop_idx, 'up'|'dn', hop_offset_ms, window_ms)
    """
    usage: Dict[str, List[Tuple[int, str, float, float]]] = {lid: [] for lid in scen.links}
    for i, lp in enumerate(scen.loops):
        up_offs = scen.hop_offsets_up(lp)
        for lid, h_off in zip(lp.up_links, up_offs):
            w_ms = scen.links[lid].window_ms(lp.plant.payload_bytes)
            usage[lid].append((i, "up", h_off, w_ms))
        dn_offs = scen.hop_offsets_dn(lp)
        for lid, h_off in zip(lp.dn_links, dn_offs):
            w_ms = scen.links[lid].window_ms(lp.plant.payload_bytes)
            usage[lid].append((i, "dn", h_off, w_ms))
    return usage


def compute_net_cpu_cost_expr(scen: WorkshopScenario, b_var, f_var):
    """
    式 (3-13) 中的算网资源归一化开销项 sum_i F_i^N(b_i, f_i)：
        F_i^N = w_cpu * (f_i / F_max) + w_net * sum_m b_{i,m} * (sum_{e ∈ path_i} d_{i,e}^w / T_m)
    """
    periods = np.asarray(scen.periods_ms, dtype=float)
    win_totals = np.array([
        sum(scen.links[lid].window_ms(lp.plant.payload_bytes) for lid in (lp.up_links + lp.dn_links))
        for lp in scen.loops
    ], dtype=float)
    # bw_mat shape=(N, M)
    bw_mat = scen.w_net * (win_totals[:, None] / periods[None, :])
    cpu_cost = scen.w_cpu * cp.sum(f_var) / scen.f_max_cores
    net_cost = cp.sum(cp.multiply(bw_mat, b_var))
    return cpu_cost + net_cost


def build_cnc_constraint_system(
    scen: WorkshopScenario,
    b_var,
    f_var,
    tc_var,
    a_var,
    o_up1_var,
    o_dn1_var,
    tau_var,
    theta_caps: np.ndarray,
    use_exact_soc: bool = False,
    fixed_b: Optional[np.ndarray] = None,
    fixed_f: Optional[np.ndarray] = None,
    fixed_int_dict: Optional[dict] = None,
    inner_cpu: bool = False,
) -> Tuple[List, dict]:
    """
    构建 CNC 侧算网物理约束系统 (C2)-(C5)。
      - use_exact_soc=False: Stage A 向量化支撑切平面外逼近（用于混合整数分支定界快速锁定离散结构）；
      - use_exact_soc=True : Stage B 固定整数变量后的精确旋转二阶锥 cp.SOC（用于 Clarabel 内点法精修）。
    返回 (cons, int_vars_dict)。
    """
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)
    cons = []
    int_vars = {"n_be": {}, "n_pair": {}}

    # (C5) 谐波周期独热选择 + 不可行周期档位预排除
    if fixed_b is not None:
        cons.append(b_var == fixed_b)
    else:
        cons.append(cp.sum(b_var, axis=1) == 1)
        for i in range(N):
            for m in range(M):
                if theta_caps[i, m] <= 1e-6:
                    cons.append(b_var[i, m] == 0)

    # (C3) 边缘算力约束（精确旋转二阶锥 或 36 切平面向量化紧逼近）
    c_vec = np.array([lp.plant.wcet_ms_core for lp in scen.loops], dtype=float)
    if fixed_f is not None:
        cons.append(f_var == fixed_f)
        cons.append(tc_var >= c_vec / fixed_f)
        cons.append(tc_var <= scen.hyperperiod_ms)
    else:
        cons.append(cp.sum(f_var) <= scen.f_max_cores)
        cons.append(f_var >= scen.f_min_core)
        cons.append(f_var <= scen.f_core_max)
        cons.append(tc_var >= c_vec / scen.f_core_max)
        cons.append(tc_var <= scen.hyperperiod_ms)
        if use_exact_soc:
            for i in range(N):
                cons.append(cp.SOC(f_var[i] + tc_var[i],
                                   cp.hstack([2.0 * np.sqrt(c_vec[i]), f_var[i] - tc_var[i]])))
        elif inner_cpu:
            # 凸函数 c/f 的相邻割线最大值是保守上界，令集中式整数解可进入同一段精修。
            grid = np.geomspace(scen.f_min_core, scen.f_core_max, 65)
            lft, rgt = grid[:-1], grid[1:]
            slopes = -c_vec[:, None] / (lft * rgt)
            intercepts = c_vec[:, None] * (1/lft + 1/rgt)
            cons.append(tc_var[:, None] >= intercepts + cp.multiply(slopes, f_var[:, None]))
        else:
            # 12 条几何等比分布切线簇（带 1.002 内缩安全裕度，须做精确锥复核，且矩阵极度紧凑）
            f_knots = np.geomspace(scen.f_min_core, scen.f_core_max, 12)
            c_safe = c_vec * 1.002
            const_mat = (2.0 * c_safe[:, None]) / f_knots[None, :]
            slope_mat = c_safe[:, None] / (f_knots[None, :] ** 2)
            cons.append(tc_var[:, None] >= const_mat - cp.multiply(slope_mat, f_var[:, None]))

    # (C2) 单周期端到端零等待时序因果链约束（向量化构建）
    T_vec_expr = b_var @ periods
    w_first_vec = np.array([scen.links[lp.up_links[0]].window_ms(lp.plant.payload_bytes) for lp in scen.loops])
    up_tr_vec = np.array([scen.up_transit_ms(lp) for lp in scen.loops])
    dn_tr_vec = np.array([scen.dn_transit_ms(lp) for lp in scen.loops])
    cap_mat = np.minimum(theta_caps, periods[None, :] - scen.delta_guard_ms)

    cons += [
        a_var >= 0.0,
        a_var <= T_vec_expr - w_first_vec,
        o_up1_var >= a_var + scen.delta_sen_ms,
        o_up1_var <= a_var + T_vec_expr,
        o_dn1_var >= o_up1_var + up_tr_vec + tc_var + scen.delta_vm_ms,
        o_dn1_var <= 2.0 * scen.hyperperiod_ms,
        tau_var == o_dn1_var + dn_tr_vec - a_var,
        tau_var >= scen.delta_sen_ms + up_tr_vec + scen.delta_vm_ms + dn_tr_vec,
        tau_var <= cp.sum(cp.multiply(cap_mat, b_var), axis=1),
    ]

    # (C4) 多跳 TSN 扩展 Korst 可变周期无冲突约束 + 非 TT 保护伪流
    usage = _collect_link_usages(scen)
    T_max = scen.hyperperiod_ms
    M_big = 2.5 * T_max
    n_bound = int(np.ceil(1.5 * T_max / periods[0]))
    T_be = scen.be_subperiod_ms
    w_be = scen.be_window_ms
    n_be_hi = int(np.ceil(2.0 * T_max / T_be))

    b_const = fixed_b if fixed_b is not None else None

    for lid, items in usage.items():
        if not items:
            continue
        o_be = scen.be_offset_ms(lid)

        # 1) 非 TT 保护伪流无冲突
        if fixed_int_dict is not None:
            n_be_vec = fixed_int_dict["n_be"][lid]
        else:
            n_be_vec = cp.Variable(len(items), integer=True)
            cons += [n_be_vec >= -1, n_be_vec <= n_be_hi]
            int_vars["n_be"][lid] = n_be_vec

        s_list = [(o_up1_var[i] if dtag == "up" else o_dn1_var[i]) + h_off for (i, dtag, h_off, _) in items]
        w_list = np.array([w_ie for (_, _, _, w_ie) in items])
        s_vec = cp.hstack(s_list)
        diff_be = s_vec - o_be - T_be * n_be_vec
        cons += [diff_be >= w_be, diff_be <= T_be - w_list]

        # 2) 控制流两两扩展 Korst 无冲突
        K_flows = len(items)
        if K_flows < 2:
            continue
        pairs = [(u, v) for u in range(K_flows) for v in range(u + 1, K_flows)]
        if fixed_int_dict is not None:
            n_pair = fixed_int_dict["n_pair"][lid]
        else:
            n_pair = cp.Variable(len(pairs), integer=True)
            cons += [n_pair >= -n_bound, n_pair <= n_bound]
            int_vars["n_pair"][lid] = n_pair

        if b_const is not None:
            # 周期已知（Stage B 精修 或 B1/B2 固定周期基线）：直接用纯常数 gcd 向量化约束
            u_idx = [u for u, _ in pairs]
            v_idx = [v for _, v in pairs]
            g_vec = np.array([
                min(float(periods @ b_const[items[u][0]]), float(periods @ b_const[items[v][0]]))
                for u, v in pairs
            ])
            wu_vec = np.array([items[u][3] for u in u_idx])
            wv_vec = np.array([items[v][3] for v in v_idx])
            su_vec = cp.hstack([s_list[u] for u in u_idx])
            sv_vec = cp.hstack([s_list[v] for v in v_idx])
            diff_p = sv_vec - su_vec - cp.multiply(g_vec, n_pair)
            cons += [diff_p >= wu_vec, diff_p <= g_vec - wv_vec]
        else:
            # 周期可变（Stage A 混合整数搜索）：按 gcd ∈ {1, 2, 4} ms 向量化构建全部对的 Big-M 约束
            u_idx = [u for u, _ in pairs]
            v_idx = [v for _, v in pairs]
            i_loops = [items[u][0] for u in u_idx]
            j_loops = [items[v][0] for v in v_idx]
            wu_vec = np.array([items[u][3] for u in u_idx])
            wv_vec = np.array([items[v][3] for v in v_idx])
            su_vec = cp.hstack([s_list[u] for u in u_idx])
            sv_vec = cp.hstack([s_list[v] for v in v_idx])
            ds_vec = sv_vec - su_vec

            bi0, bi1, bi2 = b_var[i_loops, 0], b_var[i_loops, 1], b_var[i_loops, 2]
            bj0, bj1, bj2 = b_var[j_loops, 0], b_var[j_loops, 1], b_var[j_loops, 2]

            # g = 1.0 ms
            for sw in (1.0 - bi0, 1.0 - bj0):
                cons += [ds_vec - 1.0 * n_pair >= wu_vec - M_big * sw,
                         ds_vec - 1.0 * n_pair <= 1.0 - wv_vec + M_big * sw]
            # g = 2.0 ms
            for sw in (1.0 - bi1 + bj0, 1.0 - bj1 + bi0):
                cons += [ds_vec - 2.0 * n_pair >= wu_vec - M_big * sw,
                         ds_vec - 2.0 * n_pair <= 2.0 - wv_vec + M_big * sw]
            # g = 4.0 ms
            sw3 = 2.0 - bi2 - bj2
            cons += [ds_vec - 4.0 * n_pair >= wu_vec - M_big * sw3,
                     ds_vec - 4.0 * n_pair <= 4.0 - wv_vec + M_big * sw3]

    return cons, int_vars


def polish_continuous_socp(
    scen: WorkshopScenario,
    theta_caps: np.ndarray,
    b_fixed: np.ndarray,
    fixed_ints: dict,
    fixed_f: Optional[np.ndarray] = None,
    lam: Optional[np.ndarray] = None,
    theta: Optional[np.ndarray] = None,
    rho: float = 0.0,
    min_sum_tau: bool = False,
    tau_lo: Optional[np.ndarray] = None,
    pwl_segments: Optional[np.ndarray] = None,
) -> Optional[dict]:
    """
    Stage B：固定离散变量 (b, n_be, n_pair)，用 Clarabel 内点法求解
    连续旋转二阶锥规划（SOCP），彻底消除切平面外逼近误差！
    """
    N = len(scen.loops)
    M = len(scen.periods_ms)
    b_var = cp.Parameter((N, M), value=b_fixed)
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)

    cons, _ = build_cnc_constraint_system(
        scen, b_var, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=True,
        fixed_b=b_fixed, fixed_f=fixed_f, fixed_int_dict=fixed_ints,
    )
    if tau_lo is not None:
        cons.append(tau_var >= tau_lo)

    f_net_expr = compute_net_cpu_cost_expr(scen, b_fixed, f_var)
    if pwl_segments is not None:
        left, right, intercept, slope = pwl_segments.T
        cons.extend([tau_var >= left, tau_var <= right])
        obj = f_net_expr + cp.sum(intercept) + slope @ tau_var
    elif min_sum_tau:
        obj = cp.sum(tau_var)
    else:
        obj = f_net_expr
        if lam is not None:
            obj = obj + lam @ tau_var
        if theta is not None and rho > 0.0:
            obj = obj + 0.5 * rho * cp.sum_squares(tau_var - theta)

    prob = cp.Problem(cp.Minimize(obj), cons)
    try:
        prob.solve(solver=cp.CLARABEL)
    except Exception:
        return None
    if prob.status not in ("optimal", "optimal_inaccurate") or tau_var.value is None:
        return None

    f_val = np.asarray(f_var.value, dtype=float)
    tc_val = np.asarray(tc_var.value, dtype=float)
    c_vec = np.array([lp.plant.wcet_ms_core for lp in scen.loops])
    viol = float(np.max(c_vec - f_val * tc_val))
    return dict(
        f_cores=f_val,
        tc_ms=np.maximum(tc_val, c_vec / np.maximum(f_val, 1e-9)),
        a_ms=np.asarray(a_var.value, dtype=float),
        o_up1_ms=np.asarray(o_up1_var.value, dtype=float),
        o_dn1_ms=np.asarray(o_dn1_var.value, dtype=float),
        tau_ms=np.asarray(tau_var.value, dtype=float),
        net_cost=float(f_net_expr.value),
        max_cone_viol=viol,
    )


def extract_fixed_ints(int_vars: dict) -> dict:
    return {
        "n_be": {k: np.round(np.asarray(v.value, dtype=float)) for k, v in int_vars["n_be"].items()},
        "n_pair": {k: np.round(np.asarray(v.value, dtype=float)) for k, v in int_vars["n_pair"].items()},
    }


def fast_fixed_period_pack(
    scen: WorkshopScenario,
    theta_caps: np.ndarray,
    b_fixed: np.ndarray,
    fixed_f: Optional[np.ndarray] = None,
    time_limit_s: float = 4.0,
) -> CNCSolution:
    """
    Phase-0 固定周期线性快速可行热启动（不含 18 段二次切线簇，直接寻找合法门控整数并在 Stage B 用 Clarabel 精确锥精修）。
    """
    t0 = time.perf_counter()
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)

    b_param = cp.Parameter((N, M), value=b_fixed)
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)

    cons, int_vars = build_cnc_constraint_system(
        scen, b_param, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=False, fixed_b=b_fixed, fixed_f=fixed_f,
        inner_cpu=True,
    )
    f_net_expr = compute_net_cpu_cost_expr(scen, b_fixed, f_var)
    prob = cp.Problem(cp.Minimize(f_net_expr + 0.05 * cp.sum(tau_var)), cons)
    try:
        prob.solve(solver=cp.SCIPY, scipy_options={"time_limit": float(time_limit_s), "mip_rel_gap": 0.12})
    except Exception as e:
        return CNCSolution(feasible=False, status=f"error:{e}", solve_time_s=time.perf_counter() - t0)

    if tau_var.value is None:
        return CNCSolution(feasible=False, status=str(prob.status), solve_time_s=time.perf_counter() - t0)

    fixed_ints = extract_fixed_ints(int_vars)
    pol = polish_continuous_socp(
        scen=scen, theta_caps=theta_caps, b_fixed=b_fixed, fixed_ints=fixed_ints, fixed_f=fixed_f,
    )
    dt = time.perf_counter() - t0
    if pol is None:
        return CNCSolution(feasible=False, status="SOCP polish failed", solve_time_s=dt)
    return CNCSolution(
        feasible=True, status="warm_polished_socp", solve_time_s=dt,
        b=b_fixed.copy(), T_ms=b_fixed @ periods,
        f_cores=pol["f_cores"], tc_ms=pol["tc_ms"],
        a_ms=pol["a_ms"], o_up1_ms=pol["o_up1_ms"], o_dn1_ms=pol["o_dn1_ms"],
        tau_ms=pol["tau_ms"], net_cost=pol["net_cost"],
        max_cone_viol=pol["max_cone_viol"],
        fixed_ints=fixed_ints,
    )


def solve_cnc_step(
    scen: WorkshopScenario,
    theta_caps: np.ndarray,
    b_hat: np.ndarray,
    theta: np.ndarray,
    lam: np.ndarray,
    mu: np.ndarray,
    rho: float,
    rho_b: float,
    fixed_b: Optional[np.ndarray] = None,
    fixed_f: Optional[np.ndarray] = None,
    time_limit_s: float = 3.0,
    prev_cnc: Optional[CNCSolution] = None,
) -> CNCSolution:
    """
    式 (3-17)：CNC + 边缘编排器集中式算网联合编排步（Stage A HiGHS + Stage B Clarabel 精确 SOCP）。
    """
    t0 = time.perf_counter()
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)

    b_var = cp.Variable((N, M), boolean=(fixed_b is None))
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)
    sq_var = cp.Variable(N, nonneg=True)

    cons, int_vars = build_cnc_constraint_system(
        scen, b_var, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=False, fixed_b=fixed_b, fixed_f=fixed_f,
        inner_cpu=True,
    )

    # 向量化二次增广罚项 (τ_i - ϑ_i)^2 的零点加密切线紧逼近（消除零点附近平坦死区，死区半径压缩至 ±3 μs）
    d_knots = np.array([
        -1.60, -1.00, -0.60, -0.35, -0.20, -0.10, -0.05, -0.02, -0.006,
         0.006,  0.02,  0.05,  0.10,  0.20,  0.35,  0.60,  1.00,  1.60,
    ], dtype=float)
    diff_col = cp.reshape(tau_var - theta, (N, 1), order="F")
    cons.append(sq_var[:, None] >= 2.0 * (diff_col @ d_knots[None, :]) - (d_knots[None, :] ** 2))

    f_net_expr = compute_net_cpu_cost_expr(scen, b_var, f_var)
    lin_b_coeff = mu + 0.5 * rho_b * (1.0 - 2.0 * b_hat)

    aug_obj = (
        f_net_expr
        + lam @ tau_var
        + 0.5 * rho * cp.sum(sq_var)
        + cp.sum(cp.multiply(lin_b_coeff, b_var))
    )

    prob = cp.Problem(cp.Minimize(aug_obj), cons)
    try:
        prob.solve(
            solver=cp.SCIPY,
            scipy_options={"time_limit": float(time_limit_s), "mip_rel_gap": 0.012},
        )
    except Exception as e:
        return CNCSolution(feasible=False, status=f"error:{e}", solve_time_s=time.perf_counter() - t0)

    if tau_var.value is None:
        return CNCSolution(feasible=False, status=str(prob.status), solve_time_s=time.perf_counter() - t0)

    b_val = np.round(np.asarray(b_var.value, dtype=float)) if fixed_b is None else fixed_b.copy()
    fixed_ints = extract_fixed_ints(int_vars)

    # Stage B: Clarabel 精确连续旋转二阶锥精修
    pol = polish_continuous_socp(
        scen=scen, theta_caps=theta_caps, b_fixed=b_val, fixed_ints=fixed_ints,
        fixed_f=fixed_f, lam=lam, theta=theta, rho=rho,
    )
    def _exact_aug_val(b_arr, tau_arr, ncost):
        return float(
            ncost
            + float(lam @ tau_arr)
            + 0.5 * rho * float(np.sum((tau_arr - theta) ** 2))
            + float(np.sum(lin_b_coeff * b_arr))
        )

    dt = time.perf_counter() - t0
    if pol is None:
        return CNCSolution(feasible=False, status="SOCP polish failed", solve_time_s=dt)
    else:
        cand_sol = CNCSolution(
            feasible=True, status="optimal_polished_socp", solve_time_s=dt,
            b=b_val, T_ms=b_val @ periods,
            f_cores=pol["f_cores"], tc_ms=pol["tc_ms"],
            a_ms=pol["a_ms"], o_up1_ms=pol["o_up1_ms"], o_dn1_ms=pol["o_dn1_ms"],
            tau_ms=pol["tau_ms"], net_cost=pol["net_cost"],
            max_cone_viol=pol["max_cone_viol"],
            fixed_ints=fixed_ints,
        )

    # 若上一轮已锁定合法整数结构，仅在同一周期选择结构下用 Clarabel 内点法精修对比，严禁旧周期阻断新周期跳变
    if prev_cnc is not None and prev_cnc.feasible and prev_cnc.fixed_ints is not None:
        if np.allclose(prev_cnc.b, cand_sol.b) and (fixed_b is None or np.allclose(prev_cnc.b, fixed_b)):
            pol_prev = polish_continuous_socp(
                scen=scen, theta_caps=theta_caps, b_fixed=prev_cnc.b, fixed_ints=prev_cnc.fixed_ints,
                fixed_f=fixed_f, lam=lam, theta=theta, rho=rho,
            )
            if pol_prev is not None:
                v_new = _exact_aug_val(cand_sol.b, cand_sol.tau_ms, cand_sol.net_cost)
                v_prv = _exact_aug_val(prev_cnc.b, pol_prev["tau_ms"], pol_prev["net_cost"])
                if v_prv < v_new - 1e-10:
                    return CNCSolution(
                        feasible=True, status="optimal_prev_int_polished", solve_time_s=time.perf_counter() - t0,
                        b=prev_cnc.b.copy(), T_ms=prev_cnc.b @ periods,
                        f_cores=pol_prev["f_cores"], tc_ms=pol_prev["tc_ms"],
                        a_ms=pol_prev["a_ms"], o_up1_ms=pol_prev["o_up1_ms"], o_dn1_ms=pol_prev["o_dn1_ms"],
                        tau_ms=pol_prev["tau_ms"], net_cost=pol_prev["net_cost"],
                        max_cone_viol=pol_prev["max_cone_viol"],
                        fixed_ints=prev_cnc.fixed_ints,
                    )

    return cand_sol


def build_link_gcl_schedule(
    scen: WorkshopScenario,
    T_ms: np.ndarray,
    o_up1_ms: np.ndarray,
    o_dn1_ms: np.ndarray,
) -> Dict[str, List[Tuple[float, float, str, int]]]:
    """
    §4.2 GCL 门控表生成器：将未折叠绝对偏移折叠到超周期 [0, T_hp) 内，
    输出每条有向链路出端口在超周期内的全部门控窗口列表。
    """
    T_hp = scen.hyperperiod_ms
    usage = _collect_link_usages(scen)
    gcl: Dict[str, List[Tuple[float, float, str, int]]] = {}

    for lid, items in usage.items():
        windows: List[Tuple[float, float, str, int]] = []
        T_be = scen.be_subperiod_ms
        w_be = scen.be_window_ms
        o_be = scen.be_offset_ms(lid)
        n_rep_be = int(round(T_hp / T_be))
        for q in range(n_rep_be):
            st = (o_be + q * T_be) % T_hp
            ed = st + w_be
            if ed <= T_hp + 1e-9:
                windows.append((st, min(ed, T_hp), "BE_WIN", -1))
            else:
                windows.append((st, T_hp, "BE_WIN", -1))
                windows.append((0.0, ed - T_hp, "BE_WIN", -1))

        for (i, dtag, h_off, w_ie) in items:
            Ti = float(T_ms[i])
            s_base = float((o_up1_ms[i] if dtag == "up" else o_dn1_ms[i]) + h_off)
            n_rep = int(round(T_hp / Ti))
            tag = f"TT_L{i+1:02d}_{dtag.upper()}"
            for p in range(n_rep):
                st = (s_base + p * Ti) % T_hp
                ed = st + w_ie
                if ed <= T_hp + 1e-9:
                    windows.append((st, min(ed, T_hp), tag, i))
                else:
                    windows.append((st, T_hp, tag, i))
                    windows.append((0.0, ed - T_hp, tag, i))

        windows.sort(key=lambda x: (x[0], x[1]))
        gcl[lid] = windows
    return gcl


def verify_gcl_zero_overlap(
    gcl: Dict[str, List[Tuple[float, float, str, int]]],
    tol_ms: float = 1e-6,
) -> Tuple[bool, float, str]:
    """独立几何区间扫描核验：检查全网所有有向链路在超周期内的任意两个门控窗口是否严格零重叠。"""
    max_ov = 0.0
    worst_msg = "0 overlaps across all directed links"
    for lid, wins in gcl.items():
        for k in range(len(wins) - 1):
            w1, w2 = wins[k], wins[k + 1]
            ov = w1[1] - w2[0]
            if ov > max_ov:
                max_ov = ov
                if ov > tol_ms:
                    worst_msg = f"Overlap {ov*1000:.3f} us on {lid} between {w1} and {w2}"
    return (max_ov <= tol_ms), max_ov, worst_msg


def export_tsnkit_configs(
    scen: WorkshopScenario,
    T_ms: np.ndarray,
    o_up1_ms: np.ndarray,
    o_dn1_ms: np.ndarray,
    gcl: Dict[str, List[Tuple[float, float, str, int]]],
    out_dir: str,
    prefix: str = "point1",
    slot_ns: int = 100,
) -> Dict[str, str]:
    """
    导出对齐开源基准框架 `ChuanyuXue/tsnkit` 标准四表格式的硬件配置文件（时间单位：slot_ns，默认 100 ns）：
      1) `{prefix}-GCL.csv`    : columns = [link, queue, start, end, cycle]
      2) `{prefix}-OFFSET.csv` : columns = [stream, frame, offset]
      3) `{prefix}-QUEUE.csv`  : columns = [stream, frame, link, queue]
      4) `{prefix}-ROUTE.csv`  : columns = [stream, link]
    其中每条控制回路拆分为两条单向 TSN 流（stream 2*i 为传感上行流，stream 2*i+1 为指令下行流，优先级队列 7；
    非 TT 保护窗口映射至队列 0），便于直接存档审计或与外部 TSN 工具链交叉核验。
    """
    import csv
    import os

    os.makedirs(out_dir, exist_ok=True)
    ms_to_ticks = lambda ms_val: int(round((float(ms_val) * 1e6) / slot_ns))
    cycle_ticks = ms_to_ticks(scen.hyperperiod_ms)

    # 节点字符串映射为整数编号（兼容 tsnkit `(src_id, dst_id)` 拓扑元组格式）
    nodes_sorted = sorted({lk.src for lk in scen.links.values()} | {lk.dst for lk in scen.links.values()})
    node_id = {name: idx for idx, name in enumerate(nodes_sorted)}
    link_tuple_str = {lid: f"({node_id[lk.src]}, {node_id[lk.dst]})" for lid, lk in scen.links.items()}

    p_gcl = os.path.join(out_dir, f"{prefix}-GCL.csv")
    p_off = os.path.join(out_dir, f"{prefix}-OFFSET.csv")
    p_que = os.path.join(out_dir, f"{prefix}-QUEUE.csv")
    p_rou = os.path.join(out_dir, f"{prefix}-ROUTE.csv")

    with open(p_gcl, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["link", "queue", "start", "end", "cycle"])
        for lid, wins in gcl.items():
            gb = scen.links[lid].delta_gb_ms
            for (st, ed, tag, _loop_idx) in wins:
                q_id = 0 if tag == "BE_WIN" else 7
                ed_eff = ed if q_id == 0 else max(st + 1e-4, ed - gb)
                st_t, ed_t = ms_to_ticks(st), ms_to_ticks(ed_eff)
                if ed_t > st_t:
                    w.writerow([link_tuple_str[lid], q_id, st_t, ed_t, cycle_ticks])

    with open(p_off, "w", newline="", encoding="utf-8") as f_off, \
         open(p_que, "w", newline="", encoding="utf-8") as f_que, \
         open(p_rou, "w", newline="", encoding="utf-8") as f_rou:
        w_off = csv.writer(f_off)
        w_que = csv.writer(f_que)
        w_rou = csv.writer(f_rou)
        w_off.writerow(["stream", "frame", "offset"])
        w_que.writerow(["stream", "frame", "link", "queue"])
        w_rou.writerow(["stream", "link"])

        for i, lp in enumerate(scen.loops):
            Ti = float(T_ms[i])
            for s_id, o1, route_lks in (
                (2 * i, float(o_up1_ms[i]), lp.up_links),
                (2 * i + 1, float(o_dn1_ms[i]), lp.dn_links),
            ):
                w_off.writerow([s_id, 0, ms_to_ticks(o1 % Ti)])
                for lid in route_lks:
                    w_rou.writerow([s_id, link_tuple_str[lid]])
                    w_que.writerow([s_id, 0, link_tuple_str[lid], 7])

    return {"gcl": p_gcl, "offset": p_off, "queue": p_que, "route": p_rou}
