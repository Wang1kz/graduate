# -*- coding: utf-8 -*-
"""
研究点一 · §3.4 对齐 IEEE 802.1Qcc 的双共识 ADMM 联合求解器、集中式近似基准与对比基线
=======================================================================================
对应论文第 3 章算法 3-1（式 3-13 ~ 式 3-17）及 Step 2 文档 §6、§8.2。

包含完整方案与全部公平对比基线：
  1. solve_consensus_admm(..., mode="full")  : 本文三维协同配置（CUC–CNC 双共识 ADMM + K=[Kx, Ku]）
  2. solve_consensus_admm(..., mode="no_ku") : 消融基线 B4（三维联合，但去掉历史指令补偿项 K_u=0）
  3. solve_centralized_global(...)           : §6.5 小规模集中式一体化近似基准（分段线性嵌入 J_i*，用于评估 ADMM 次优间隙）
  4. solve_b1_serial(...)                    : 基线 B1 传统三步串行（先定短周期与预设时延增益 → 算力均分 → TSN 排表）
  5. solve_b2_net_comp(...)                  : 基线 B2 算网两维协同（对标 Barzegaran & Pop 2021：固定周期与固定控制器，联合排算网）
  6. solve_b3_comm_ctrl(...)                 : 基线 B3 通控两维协同（联合优选周期、时延增益与门控，但边缘算力静态均分）
"""
import time
from functools import wraps
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cvxpy as cp
import numpy as np

from .scenario import WorkshopScenario
from .control_cuc import (
    PlantCUCTable,
    cuc_update_loop,
    exact_closed_loop_eval,
    augmented_matrices,
    qz_matrix,
    load_or_build_cuc_library,
    solve_control_sdp,
    solve_static_no_ku,
)
from .cnc_misocp import (
    CNCSolution,
    build_cnc_constraint_system,
    build_link_gcl_schedule,
    compute_net_cpu_cost_expr,
    extract_fixed_ints,
    fast_fixed_period_pack,
    polish_continuous_socp,
    solve_cnc_step,
    verify_gcl_zero_overlap,
)


@dataclass
class ScheduleResult:
    """统一配置输出结构（同时直接对接阶段 3C 独立微秒级 TSN + 连续物理闭环仿真器，以及第 4/5 章接口）。"""
    method: str
    feasible: bool
    solve_time_s: float
    obj_total: float = np.inf
    obj_ctrl: float = np.inf
    obj_cpu: float = np.inf
    obj_net: float = np.inf
    T_ms: Optional[np.ndarray] = None
    b: Optional[np.ndarray] = None
    f_cores: Optional[np.ndarray] = None
    tc_ms: Optional[np.ndarray] = None
    a_ms: Optional[np.ndarray] = None
    o_up1_ms: Optional[np.ndarray] = None
    o_dn1_ms: Optional[np.ndarray] = None
    tau_ms: Optional[np.ndarray] = None
    J_exact: Optional[np.ndarray] = None           # 各回路精确稳态方差 (μm^2)
    sigma3_um: Optional[np.ndarray] = None         # 各回路理论稳态 3σ 位置误差 (μm)
    K_list: Optional[List[np.ndarray]] = None      # 各回路反馈增益 K_i = [K_{x,i}, K_{u,i}]
    P_star_list: Optional[List[np.ndarray]] = None # 跨章正定李雅普诺夫矩阵 P_i* = (Σ_i*)^{-1}
    gcl_by_link: Optional[Dict] = None
    admm_history: List[dict] = field(default_factory=list)
    note: str = ""


def _timed(fn):
    """同一墙钟口径，包含内部初值、建模、求解、精修和终检。"""
    @wraps(fn)
    def measured(*args, **kwargs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        result.solve_time_s = time.perf_counter() - start
        return result
    return measured


def _valid_certificate(sol, Ab, Bb, gamma):
    if sol is None:
        return False
    P, S = sol["P_star"], sol["Sigma_bound"]
    if not (np.isfinite(P).all() and np.isfinite(S).all()
            and np.allclose(P, P.T) and np.linalg.eigvalsh(P).min() > 0
            and np.linalg.eigvalsh(S).min() > 0
            and np.allclose(P @ S, np.eye(len(P)), atol=1e-6)):
        return False
    Acl = Ab - Bb @ sol["K"]
    defect = Acl.T @ P @ Acl - gamma**2 * P
    return np.linalg.eigvalsh((defect + defect.T)/2).max() <= 1e-7 * max(1., np.abs(P).max())


def _build_theta_caps(scen: WorkshopScenario, cuc_lib: Dict[Tuple[str, str], PlantCUCTable], mode: str) -> np.ndarray:
    N = len(scen.loops)
    M = len(scen.periods_ms)
    caps = np.zeros((N, M), dtype=float)
    for i, lp in enumerate(scen.loops):
        tbl = cuc_lib[(lp.plant.class_id, mode)]
        for m, T_m in enumerate(scen.periods_ms):
            cv = tbl.curves[T_m]
            caps[i, m] = cv.theta_max if cv.feasible else 0.0
    return caps


def _finalize_and_refine(
    method: str,
    scen: WorkshopScenario,
    cuc_lib: Dict[Tuple[str, str], PlantCUCTable],
    mode: str,
    b_val: np.ndarray,
    f_val: np.ndarray,
    tc_val: np.ndarray,
    a_val: np.ndarray,
    o_up1_val: np.ndarray,
    o_dn1_val: np.ndarray,
    tau_val: np.ndarray,
    solve_time_s: float,
    fixed_K_list: Optional[List[np.ndarray]] = None,
    history: Optional[List[dict]] = None,
    note: str = "",
) -> ScheduleResult:
    """
    算法 3-1 第 16 行（Exact Refinement）：在最终确定的排表 (T_i*, τ_i*) 上精确重解控制增益 K_i*
    （若为固定增益基线 B1/B2 则使用其预设固定增益），计算真实李雅普诺夫稳态性能与联合目标值，
    并生成全网 GCL 门控表做几何零冲突终检。
    """
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    T_val = b_val @ periods

    for i, lp in enumerate(scen.loops):
        required = o_up1_val[i] + scen.up_transit_ms(lp) + tc_val[i] + scen.delta_vm_ms
        if (f_val[i] * tc_val[i] < lp.plant.wcet_ms_core - 1e-6
                or required > o_dn1_val[i] + 1e-6):
            return ScheduleResult(method, False, solve_time_s, note=f"Loop {i} WCET/causality violation")

    K_list: List[np.ndarray] = []
    P_list: List[np.ndarray] = []
    J_vec = np.zeros(N, dtype=float)

    for i, lp in enumerate(scen.loops):
        Ti = float(T_val[i])
        tau_i = float(tau_val[i])
        plant = lp.plant
        A, B, Wc, Q = plant.matrices()
        Qz = qz_matrix(Q, 1)
        g_stab = float(np.exp(-plant.chi_per_ms * Ti))

        if fixed_K_list is not None:
            Ki = fixed_K_list[i]
            Ab, Bb, Wt = augmented_matrices(A, B, Wc, Ti, tau_i)
            ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, Ki)
            if (not np.isfinite(ev["J"])) or ev["J"] > plant.gamma_app * 1.005 or ev["rho"] > g_stab + 1e-3:
                return ScheduleResult(
                    method=method, feasible=False, solve_time_s=solve_time_s,
                    note=f"Loop {i} fixed-gain AoD violated at T={Ti}, tau={tau_i:.3f}ms (J={ev['J']:.2f} vs {plant.gamma_app:.2f}, rho={ev['rho']:.3f})",
                )
            K_list.append(Ki)
            J_vec[i] = ev["J"]
        elif mode == "full":
            sdp = solve_control_sdp(plant, Ti, tau_i)
            Ab, Bb, _ = augmented_matrices(A, B, Wc, Ti, tau_i)
            if (not _valid_certificate(sdp, Ab, Bb, g_stab)
                    or not np.isfinite(sdp["J"]) or sdp["J"] > plant.gamma_app * (1 + 1e-6)
                    or sdp["uvar"] > plant.umax_mm_s**2 * 1.002):
                return ScheduleResult(method, False, solve_time_s, admm_history=history or [],
                                      note=f"Loop {i} failed SDP/AoD/certificate check at {Ti=}, {tau_i=}")
            K_list.append(sdp["K"])
            P_list.append(sdp["P_star"])
            J_vec[i] = sdp["J"]
        elif mode == "no_ku":
            tbl = cuc_lib[(plant.class_id, "no_ku")]
            Ki_init = tbl.curves[Ti].eval_K(tau_i)
            d = solve_static_no_ku(plant, Ti, tau_i, K_init=Ki_init)
            if d is None or d["J"] > plant.gamma_app * 1.01:
                return ScheduleResult(method=method, feasible=False, solve_time_s=solve_time_s,
                                      note=f"Loop {i} no_ku refinement infeasible at T={Ti}, tau={tau_i:.3f}")
            K_list.append(d["K"])
            J_vec[i] = d["J"]
        else:
            raise ValueError(f"Unsupported mode: {mode}")

    # 计算式 (3-13) 三维归一化目标分项
    obj_ctrl = sum(scen.w_app * (J_vec[i] / scen.loops[i].plant.gamma_app) for i in range(N))
    obj_cpu = sum(scen.w_cpu * (float(f_val[i]) / scen.f_max_cores) for i in range(N))
    obj_net = sum(
        scen.w_net * sum(scen.links[lid].window_ms(scen.loops[i].plant.payload_bytes)
                         for lid in (scen.loops[i].up_links + scen.loops[i].dn_links)) / float(T_val[i])
        for i in range(N)
    )
    obj_total = float(obj_ctrl + obj_cpu + obj_net)

    gcl = build_link_gcl_schedule(scen, T_val, o_up1_val, o_dn1_val)
    clean, max_ov, ov_msg = verify_gcl_zero_overlap(gcl)
    if not clean:
        return ScheduleResult(method=method, feasible=False, solve_time_s=solve_time_s, note=ov_msg)

    return ScheduleResult(
        method=method,
        feasible=True,
        solve_time_s=solve_time_s,
        obj_total=obj_total,
        obj_ctrl=float(obj_ctrl),
        obj_cpu=float(obj_cpu),
        obj_net=float(obj_net),
        T_ms=T_val,
        b=b_val,
        f_cores=f_val,
        tc_ms=tc_val,
        a_ms=a_val,
        o_up1_ms=o_up1_val,
        o_dn1_ms=o_dn1_val,
        tau_ms=tau_val,
        J_exact=J_vec,
        sigma3_um=3.0 * np.sqrt(np.maximum(J_vec, 0.0)),
        K_list=K_list,
        P_star_list=P_list if len(P_list) == N else None,
        gcl_by_link=gcl,
        admm_history=history or [],
        note=note,
    )


# ----------------------------------------------------------------------------
# 1. 本文核心算法：CUC–CNC 双共识 ADMM（算法 3-1，同时支持本文 full 与消融 B4 no_ku）
# ----------------------------------------------------------------------------
@_timed
def solve_consensus_admm(
    scen: WorkshopScenario,
    cuc_lib: Optional[Dict[Tuple[str, str], PlantCUCTable]] = None,
    mode: str = "full",
    max_iters: int = 8,
    rho_init: float = 0.70,
    rho_b_init: float = 0.25,
    eps_tau_ms: float = 1e-3,
    cnc_time_limit_s: float = 5.5,
    stop_on_first_feasible: bool = False,
) -> ScheduleResult:
    """
    算法 3-1：对齐 IEEE 802.1Qcc 的双共识 ADMM 交替求解器。
      - mode="full"  : 本文三维联合配置（带历史补偿 K=[Kx, Ku]）
      - mode="no_ku" : 消融方案 B4（去掉历史补偿 K_u=0）
    """
    t_start = time.perf_counter()
    if cuc_lib is None:
        cuc_lib = load_or_build_cuc_library(scen)

    method_name = "Proposed_3D_ADMM" if mode == "full" else "B4_Ablation_NoKu"
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)
    theta_caps = _build_theta_caps(scen, cuc_lib, mode=mode)

    # 检查是否存在所有周期档位均物理不可行的回路
    for i, lp in enumerate(scen.loops):
        t_min_phys = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                      + lp.plant.wcet_ms_core / scen.f_core_max
                      + scen.delta_vm_ms + scen.dn_transit_ms(lp))
        if np.max(theta_caps[i, :]) < t_min_phys - 1e-6:
            return ScheduleResult(
                method=method_name, feasible=False,
                solve_time_s=time.perf_counter() - t_start,
                note=f"Loop {i} theta_max < physical transit min ({t_min_phys:.3f} ms)",
            )

    # 放松链路冲突后的必要算力下界。
    min_cpu = sum(max(scen.f_min_core, lp.plant.wcet_ms_core / (
        theta_caps[i].max() - scen.delta_sen_ms - scen.up_transit_ms(lp)
        - scen.delta_vm_ms - scen.dn_transit_ms(lp))) for i, lp in enumerate(scen.loops))
    if min_cpu > scen.f_max_cores + 1e-6:
        return ScheduleResult(method_name, False, 0, note=f"CPU lower bound {min_cpu:.6f}")

    # 初始化 (b^(0), τ^(0))：按名义均分算力 f_nom = F_max / N 估计初始可行周期档位（避免全 1ms 超算力死胡同，对齐算法 1 第 2 行）
    f_nom = max(scen.f_min_core, min(scen.f_core_max, scen.f_max_cores / N))
    b_cur = np.zeros((N, M), dtype=float)
    tau_cur = np.zeros(N, dtype=float)
    for i, lp in enumerate(scen.loops):
        t_est_nom = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                     + lp.plant.wcet_ms_core / f_nom
                     + scen.delta_vm_ms + scen.dn_transit_ms(lp))
        feas_nom = [m for m in range(M) if theta_caps[i, m] >= t_est_nom]
        if feas_nom:
            m0 = feas_nom[0]
            tau_cur[i] = min(0.55 * (t_est_nom + theta_caps[i, m0]), theta_caps[i, m0] - 0.01)
        else:
            # 均分算力下已不可行（需靠本文算力倾斜救活的高负载回路！）：选可容忍时延最大的可行档位
            m0 = int(np.argmax(theta_caps[i, :]))
            t_min_phys = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                          + lp.plant.wcet_ms_core / scen.f_core_max
                          + scen.delta_vm_ms + scen.dn_transit_ms(lp))
            tau_cur[i] = 0.55 * (t_min_phys + theta_caps[i, m0])
        b_cur[i, m0] = 1.0

    lam = np.zeros(N, dtype=float)
    mu = np.zeros((N, M), dtype=float)
    rho = float(rho_init)
    rho_b = float(rho_b_init)

    incumbent_obj = np.inf
    incumbent_cnc: Optional[CNCSolution] = None
    last_cnc_sol: Optional[CNCSolution] = None
    history: List[dict] = []
    consec_converged = 0
    prev_res = np.inf

    # 固定档位热启动：依次尝试名义均分档位 b^(0) 与最大容忍时延档位 b^max
    b_max_tol = np.zeros((N, M), dtype=float)
    tau_max_init = np.zeros(N, dtype=float)
    for i, lp in enumerate(scen.loops):
        m_best = int(np.argmax(theta_caps[i, :]))
        b_max_tol[i, m_best] = 1.0
        t_min_p = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                   + lp.plant.wcet_ms_core / scen.f_core_max
                   + scen.delta_vm_ms + scen.dn_transit_ms(lp))
        tau_max_init[i] = 0.55 * (t_min_p + theta_caps[i, m_best])

    # 同一约束下内部生成固定周期、算力余量贪心短周期与均分算力候选，不读取基线结果。
    b_policy = np.eye(M)[[0 if lp.plant.class_id == "SERVO_FAST" else 1 for lp in scen.loops]]

    # 贪心短周期种子族：SERVO 优先保 1ms，随后按往返跳数从近到远贪心将 ROBOT（及富余时的近端 GUIDE）升至 1ms
    def _est_cpu_for_period(i_idx: int, m_idx: int) -> float:
        lp_i = scen.loops[i_idx]
        t_avail = (theta_caps[i_idx, m_idx]
                   - scen.delta_sen_ms - scen.up_transit_ms(lp_i)
                   - scen.delta_vm_ms - scen.dn_transit_ms(lp_i))
        if t_avail <= 1e-4:
            return np.inf
        return max(scen.f_min_core, lp_i.plant.wcet_ms_core / (0.95 * t_avail))

    def _make_greedy_seed(budget_ratio: float):
        mg = [0 if (lp.plant.class_id == "SERVO_FAST" and theta_caps[i, 0] > 1e-6)
              else (1 if theta_caps[i, 1] > 1e-6 else int(np.argmax(theta_caps[i, :])))
              for i, lp in enumerate(scen.loops)]
        csum = sum(_est_cpu_for_period(i, mg[i]) for i in range(N))
        r_ord = sorted(
            [i for i, lp in enumerate(scen.loops) if lp.plant.class_id == "ROBOT_MED" and mg[i] != 0 and theta_caps[i, 0] > 1e-6],
            key=lambda idx: (scen.loops[idx].n_hops_total, idx),
        )
        for r_idx in r_ord:
            dc = _est_cpu_for_period(r_idx, 0) - _est_cpu_for_period(r_idx, mg[r_idx])
            if csum + dc <= budget_ratio * scen.f_max_cores:
                mg[r_idx] = 0
                csum += dc
        bg = np.eye(M)[mg]
        tg = np.array([0.55 * theta_caps[i, mg[i]] for i in range(N)], dtype=float)
        return bg, tg

    b_g_rob, tau_g_rob = _make_greedy_seed(0.95)
    b_g_92, tau_g_92 = _make_greedy_seed(0.92)
    b_g_mid, tau_g_mid = _make_greedy_seed(0.86)

    seeds = [
        ("greedy_1ms", b_g_92, tau_g_92, None),
        ("greedy_95", b_g_rob, tau_g_rob, None),
        ("greedy_mid", b_g_mid, tau_g_mid, None),
        ("nominal", b_cur, tau_cur, None),
        ("max_cap", b_max_tol, tau_max_init, None),
        ("fixed_period", b_policy, 0.45 * (b_policy @ periods), None),
    ]
    if f_nom * N <= scen.f_max_cores + 1e-9:
        seeds.append(("equal_cpu", b_cur, tau_cur, np.full(N, f_nom)))
    origin = "none"
    seen = set()
    warm_limit = 11.0 if N >= 12 else (4.5 if N >= 10 else 2.5)
    for label, b_seed, tau_seed, fixed_f in seeds:
        key = (b_seed.tobytes(), fixed_f is None)
        if key in seen:
            continue
        seen.add(key)
        if not (np.all(np.sum(b_seed, axis=1) == 1.0) and np.all(np.sum(b_seed * theta_caps, axis=1) > 1e-6)):
            continue
        warm_sol = fast_fixed_period_pack(
            scen=scen, theta_caps=theta_caps,
            b_fixed=b_seed, fixed_f=fixed_f, time_limit_s=warm_limit,
        )
        if warm_sol.feasible:
            j_warm = 0.0
            warm_ok = True
            for i, lp in enumerate(scen.loops):
                ji = cuc_lib[(lp.plant.class_id, mode)].curves[float(warm_sol.T_ms[i])].eval_J(float(warm_sol.tau_ms[i]))
                if not np.isfinite(ji):
                    warm_ok = False
                    break
                j_warm += scen.w_app * (ji / lp.plant.gamma_app)
            if warm_ok and (j_warm + warm_sol.net_cost) < incumbent_obj:
                incumbent_obj = float(j_warm + warm_sol.net_cost)
                incumbent_cnc = warm_sol
                last_cnc_sol = warm_sol
                b_cur = warm_sol.b.copy()
                tau_cur = warm_sol.tau_ms.copy()
                origin = label
                if stop_on_first_feasible:
                    break

    if stop_on_first_feasible and incumbent_cnc is not None:
        return _finalize_and_refine(
            method=method_name, scen=scen, cuc_lib=cuc_lib, mode=mode,
            b_val=incumbent_cnc.b, f_val=incumbent_cnc.f_cores, tc_val=incumbent_cnc.tc_ms,
            a_val=incumbent_cnc.a_ms, o_up1_val=incumbent_cnc.o_up1_ms, o_dn1_val=incumbent_cnc.o_dn1_ms,
            tau_val=incumbent_cnc.tau_ms, solve_time_s=time.perf_counter() - t_start,
            history=history, note=f"warm={origin}",
        )

    for it in range(1, max_iters + 1):
        # Step 1: CUC 各回路并行查表更新 (b_hat, ϑ) —— 式 (3-16)
        b_hat = np.zeros((N, M), dtype=float)
        theta = np.zeros(N, dtype=float)
        for i, lp in enumerate(scen.loops):
            tbl = cuc_lib[(lp.plant.class_id, mode)]
            t_floor = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                       + lp.plant.wcet_ms_core / scen.f_core_max
                       + scen.delta_vm_ms + scen.dn_transit_ms(lp))
            bh_i, th_i, _ = cuc_update_loop(
                tbl, scen.periods_ms, scen.w_app,
                b_cnc=b_cur[i], tau_cnc=float(tau_cur[i]),
                lam=float(lam[i]), mu=mu[i], rho=rho, rho_b=rho_b,
                tau_min_floor=t_floor,
            )
            b_hat[i] = bh_i
            theta[i] = th_i

        # Step 2: CNC + 边缘编排器集中式 MISOCP 编排 —— 式 (3-17)
        if incumbent_cnc is None:
            t_lim_iter = max(cnc_time_limit_s, 14.0)
        elif it <= 2:
            t_lim_iter = max(cnc_time_limit_s, 8.0)
        else:
            t_lim_iter = cnc_time_limit_s

        # 前两轮保持全周期自由搜索；从第 3 轮起若 CUC 期望周期已与当前共识周期一致 (b_hat == b_cur)，免除冗余 Big-M 开关并在已锁定门控序下内点精修消除 MILP 间隙抖动
        same_period = (it >= 3) and np.allclose(b_hat, b_cur)
        if same_period and it >= 5 and last_cnc_sol is not None and last_cnc_sol.fixed_ints is not None and np.allclose(last_cnc_sol.b, b_hat):
            pol_lock = polish_continuous_socp(
                scen=scen, theta_caps=theta_caps, b_fixed=b_hat,
                fixed_ints=last_cnc_sol.fixed_ints, lam=lam, theta=theta, rho=rho,
            )
            if pol_lock is not None:
                cnc_sol = CNCSolution(
                    feasible=True, status="consensus_locked_socp", solve_time_s=0.01,
                    b=b_hat.copy(), T_ms=b_hat @ periods,
                    f_cores=pol_lock["f_cores"], tc_ms=pol_lock["tc_ms"],
                    a_ms=pol_lock["a_ms"], o_up1_ms=pol_lock["o_up1_ms"], o_dn1_ms=pol_lock["o_dn1_ms"],
                    tau_ms=pol_lock["tau_ms"], net_cost=pol_lock["net_cost"],
                    max_cone_viol=pol_lock["max_cone_viol"], fixed_ints=last_cnc_sol.fixed_ints,
                )
            else:
                cnc_sol = solve_cnc_step(
                    scen=scen, theta_caps=theta_caps, b_hat=b_hat, theta=theta,
                    lam=lam, mu=mu, rho=rho, rho_b=rho_b, fixed_b=b_hat,
                    time_limit_s=t_lim_iter, prev_cnc=last_cnc_sol,
                )
        else:
            cnc_sol = solve_cnc_step(
                scen=scen, theta_caps=theta_caps,
                b_hat=b_hat, theta=theta, lam=lam, mu=mu,
                rho=rho, rho_b=rho_b, fixed_b=(b_hat if same_period else None),
                time_limit_s=t_lim_iter, prev_cnc=last_cnc_sol,
            )

        if (not cnc_sol.feasible) and incumbent_cnc is not None and incumbent_cnc.fixed_ints is not None:
            # 当单步 Big-M MILP 限时未搜完时，在现任最优可行整数结构上用内点精确锥推进对偶协调，防止迭代中断
            pol_inc = polish_continuous_socp(
                scen=scen, theta_caps=theta_caps, b_fixed=incumbent_cnc.b,
                fixed_ints=incumbent_cnc.fixed_ints, lam=lam, theta=theta, rho=rho,
            )
            if pol_inc is not None:
                cnc_sol = CNCSolution(
                    feasible=True, status="incumbent_anchor_socp", solve_time_s=cnc_sol.solve_time_s,
                    b=incumbent_cnc.b.copy(), T_ms=incumbent_cnc.T_ms.copy(),
                    f_cores=pol_inc["f_cores"], tc_ms=pol_inc["tc_ms"],
                    a_ms=pol_inc["a_ms"], o_up1_ms=pol_inc["o_up1_ms"], o_dn1_ms=pol_inc["o_dn1_ms"],
                    tau_ms=pol_inc["tau_ms"], net_cost=pol_inc["net_cost"],
                    max_cone_viol=pol_inc["max_cone_viol"], fixed_ints=incumbent_cnc.fixed_ints,
                )

        if not cnc_sol.feasible:
            consec_converged = 0
            history.append(dict(iter=it, feasible=False, status=cnc_sol.status))
            # 若尚未找到可行解，更新乘子惩罚过紧周期与时延，继续下一轮搜索
            lam = lam + 0.5 * rho * (np.maximum(tau_cur, theta) - theta)
            mu = mu - 0.5 * rho_b * b_hat
            rho_b = min(1.6 * rho_b, 2.0)
            if it >= 3 and incumbent_cnc is None:
                break
            continue

        # 评估当前排表在查表曲线下的近似目标值式 (3-13)，维护 incumbent
        j_norm_sum = 0.0
        all_ctrl_ok = True
        for i, lp in enumerate(scen.loops):
            tbl = cuc_lib[(lp.plant.class_id, mode)]
            Ti = float(cnc_sol.T_ms[i])
            ji = tbl.curves[Ti].eval_J(float(cnc_sol.tau_ms[i]))
            if not np.isfinite(ji):
                all_ctrl_ok = False
                break
            j_norm_sum += scen.w_app * (ji / lp.plant.gamma_app)

        cand_obj = (j_norm_sum + cnc_sol.net_cost) if all_ctrl_ok else np.inf
        if cand_obj < incumbent_obj:
            incumbent_obj = cand_obj
            incumbent_cnc = cnc_sol
            origin = f"iter{it}"
        elif incumbent_cnc is not None and incumbent_cnc.fixed_ints is not None and cand_obj > incumbent_obj * 1.10:
            # 防止限时截断的劣质分支节点(>10%恶化)带偏后续共识轨迹
            pol_inc = polish_continuous_socp(
                scen=scen, theta_caps=theta_caps, b_fixed=incumbent_cnc.b,
                fixed_ints=incumbent_cnc.fixed_ints, lam=lam, theta=theta, rho=rho,
            )
            if pol_inc is not None:
                cnc_sol = CNCSolution(
                    feasible=True, status="incumbent_protected_socp", solve_time_s=cnc_sol.solve_time_s,
                    b=incumbent_cnc.b.copy(), T_ms=incumbent_cnc.T_ms.copy(),
                    f_cores=pol_inc["f_cores"], tc_ms=pol_inc["tc_ms"],
                    a_ms=pol_inc["a_ms"], o_up1_ms=pol_inc["o_up1_ms"], o_dn1_ms=pol_inc["o_dn1_ms"],
                    tau_ms=pol_inc["tau_ms"], net_cost=pol_inc["net_cost"],
                    max_cone_viol=pol_inc["max_cone_viol"], fixed_ints=incumbent_cnc.fixed_ints,
                )
                j_inc_sum = sum(
                    scen.w_app * cuc_lib[(scen.loops[i].plant.class_id, mode)].curves[float(cnc_sol.T_ms[i])].eval_J(float(cnc_sol.tau_ms[i])) / scen.loops[i].plant.gamma_app
                    for i in range(N)
                )
                cand_obj = float(j_inc_sum + cnc_sol.net_cost)
                if cand_obj < incumbent_obj:
                    incumbent_obj = cand_obj
                    incumbent_cnc = cnc_sol
                    origin = f"iter{it}"

        last_cnc_sol = cnc_sol
        b_cur = cnc_sol.b
        tau_cur = cnc_sol.tau_ms

        # Step 3: 对偶乘子更新与自适应递增罚参数（严格对应算法 1 第 9-11 行）
        res_tau = float(np.max(np.abs(tau_cur - theta)))
        res_b = int(np.sum(np.abs(b_cur - b_hat) > 0.5))
        lam = lam + rho * (tau_cur - theta)
        mu = mu + rho_b * (b_cur - b_hat)

        history.append(dict(
            iter=it,
            feasible=True,
            cand_obj=float(cand_obj),
            incumbent_obj=float(incumbent_obj),
            res_tau_ms=res_tau,
            res_b_mismatch=res_b,
            rho=rho,
            cnc_time_s=cnc_sol.solve_time_s,
        ))

        if stop_on_first_feasible and incumbent_cnc is not None:
            break
        if res_tau <= eps_tau_ms and res_b == 0:
            consec_converged += 1
            if consec_converged >= 2:
                break
        else:
            consec_converged = 0

        if res_tau > 0.75 * prev_res or res_b > 0:
            rho = min(1.65 * rho, 35.0)
            rho_b = min(1.55 * rho_b, 4.0)
        prev_res = res_tau

    total_dt = time.perf_counter() - t_start
    if incumbent_cnc is None:
        return ScheduleResult(method=method_name, feasible=False, solve_time_s=total_dt,
                              admm_history=history, note="No certified schedule within search budget")

    return _finalize_and_refine(
        method=method_name, scen=scen, cuc_lib=cuc_lib, mode=mode,
        b_val=incumbent_cnc.b, f_val=incumbent_cnc.f_cores, tc_val=incumbent_cnc.tc_ms,
        a_val=incumbent_cnc.a_ms, o_up1_val=incumbent_cnc.o_up1_ms, o_dn1_val=incumbent_cnc.o_dn1_ms,
        tau_val=incumbent_cnc.tau_ms, solve_time_s=total_dt,
        history=history, note=f"iters={len(history)} best={origin}",
    )


# ----------------------------------------------------------------------------
# 2. §6.5 集中式一体化近似基准（分段线性近似嵌入 J_i*(T_m, τ)）
# ----------------------------------------------------------------------------
@_timed
def solve_centralized_global(
    scen: WorkshopScenario,
    cuc_lib: Optional[Dict[Tuple[str, str], PlantCUCTable]] = None,
    n_pwl_segs: int = 32,
    time_limit_s: float = 35.0,
) -> ScheduleResult:
    """保留历史函数名。PWL 混合整数搜索 + 同段 SOCP 精修，不提供原问题最优性证明。"""
    if n_pwl_segs < 1:
        raise ValueError("positive segment count required")
    t0 = time.perf_counter()
    if cuc_lib is None:
        cuc_lib = load_or_build_cuc_library(scen)

    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)
    theta_caps = _build_theta_caps(scen, cuc_lib, mode="full")

    b_var = cp.Variable((N, M), boolean=True)
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)
    j_norm_var = cp.Variable(N, nonneg=True)

    cons, int_vars = build_cnc_constraint_system(
        scen, b_var, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=False, inner_cpu=True,
    )

    segments = {}
    for i, lp in enumerate(scen.loops):
        tbl = cuc_lib[(lp.plant.class_id, "full")]
        transit = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                   + scen.delta_vm_ms + scen.dn_transit_ms(lp))
        c = lp.plant.wcet_ms_core
        t_floor = transit + c / scen.f_core_max
        tau_parts, j_parts, f_parts = [], [], []
        for m, T_m in enumerate(periods):
            cv = tbl.curves[T_m]
            if not cv.feasible or cv.theta_max < t_floor:
                cons.append(b_var[i, m] == 0)
                continue
            knots = np.linspace(t_floor, cv.theta_max, n_pwl_segs + 1)
            costs = np.array([scen.w_app * cv.eval_J(t) / lp.plant.gamma_app for t in knots])
            # z 选段，alpha 是该段右端点的权重。
            z = cp.Variable(n_pwl_segs, boolean=True)
            alpha = cp.Variable(n_pwl_segs, nonneg=True)
            cons += [cp.sum(z) == b_var[i, m], alpha <= z]
            def interp(values):
                return values[:-1] @ z + np.diff(values) @ alpha
            tau_parts.append(interp(knots))
            j_parts.append(interp(costs))
            # 无等待时所需算力的分段割线，用于收紧 Stage A 松弛。
            f_parts.append(interp(c / (knots - transit)))
            slopes = np.diff(costs) / np.maximum(1e-12, np.diff(knots))
            segments[i, m] = z, np.column_stack((
                knots[:-1], knots[1:], costs[:-1] - slopes*knots[:-1], slopes))
        if not tau_parts:
            return ScheduleResult("Centralized_PWL", False, 0, note=f"No segments for loop {i}")
        cons += [tau_var[i] == cp.sum(tau_parts), j_norm_var[i] >= cp.sum(j_parts),
                 f_var[i] >= cp.sum(f_parts)]

    f_net_expr = compute_net_cpu_cost_expr(scen, b_var, f_var)
    prob = cp.Problem(cp.Minimize(cp.sum(j_norm_var) + f_net_expr), cons)
    try:
        prob.solve(solver=cp.SCIPY, scipy_options={"time_limit": float(time_limit_s), "mip_rel_gap": 0.0001})
    except cp.error.SolverError as exc:
        return ScheduleResult("Centralized_PWL", False, 0, note=str(exc))
    status = f"A={prob.status} mip_gap={prob.solver_stats.extra_stats.get('mip_gap') if prob.solver_stats.extra_stats else None}"
    if tau_var.value is None:
        return ScheduleResult("Centralized_PWL", False, 0, note=status)
    b_val = np.rint(b_var.value)
    selected = []
    for i, m in enumerate(b_val.argmax(axis=1)):
        z, lines = segments[i, m]
        selected.append(lines[np.argmax(z.value)])
    pol = polish_continuous_socp(
        scen=scen, theta_caps=theta_caps, b_fixed=b_val,
        fixed_ints=extract_fixed_ints(int_vars), pwl_segments=np.asarray(selected),
    )
    if pol is None:
        return ScheduleResult("Centralized_PWL", False, 0, note=status+" B=failed")
    return _finalize_and_refine(
        method="Centralized_PWL", scen=scen, cuc_lib=cuc_lib, mode="full",
        b_val=b_val, f_val=pol["f_cores"], tc_val=pol["tc_ms"],
        a_val=pol["a_ms"], o_up1_val=pol["o_up1_ms"], o_dn1_val=pol["o_dn1_ms"],
        tau_val=pol["tau_ms"], solve_time_s=time.perf_counter()-t0, note=status+" B=SOCP",
    )


# ----------------------------------------------------------------------------
# 3. 公平对比基线 B1（三步串行）、B2（算网两维，对标 Barzegaran'21）、B3（通控两维）
# ----------------------------------------------------------------------------
def _design_fixed_controllers(scen: WorkshopScenario, budget_ratio: float = 0.50):
    """
    §8.2 公平固定控制器设计（用于 B1 串行三步与 B2 算网两维）：
      1) 控制工程师独立给定各回路固定周期 T_i^fix（高精伺服 1 ms，机械臂/导引默认 2 ms 以避免全 1 ms 稻草人）；
      2) 按预设标称时延预算 τ_i^nom = budget_ratio * T_i^fix 离线整定固定增益 K_i^fix（非零时延，避免过度弱化基线），
         并扫描该固定增益下的真实可行时延区间 [τ_min_ok, τ_max_ok]（注意：固定补偿增益在时延过小或过大时均可能越界！）。
    """
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)
    fixed_b = np.zeros((N, M), dtype=float)
    fixed_K: List[np.ndarray] = []
    tau_lo = np.zeros(N, dtype=float)
    tau_hi = np.zeros(N, dtype=float)

    for i, lp in enumerate(scen.loops):
        m_fix = 0 if lp.plant.class_id == "SERVO_FAST" else 1  # SERVO->1ms, ROBOT/GUIDE->2ms
        fixed_b[i, m_fix] = 1.0
        Ti = float(periods[m_fix])
        tau_nom = budget_ratio * Ti
        sdp = solve_control_sdp(lp.plant, Ti, tau_nom)
        if sdp is None:
            d0 = solve_static_no_ku(lp.plant, Ti, 0.0)
            Ki = d0["K"]
        else:
            Ki = sdp["K"]
        fixed_K.append(Ki)

        # 扫描该固定控制器 Ki 在 [0, Ti - δ_guard] 上满足 AoD 的真实可行时延窗口 [lo, hi]
        A, B, Wc, Q = lp.plant.matrices()
        Qz = qz_matrix(Q, 1)
        g = float(np.exp(-lp.plant.chi_per_ms * Ti))
        grid = np.linspace(0.01, Ti - scen.delta_guard_ms, 80)
        ok_taus = []
        for t_test in grid:
            Ab, Bb, Wt = augmented_matrices(A, B, Wc, Ti, float(t_test))
            ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, Ki)
            if np.isfinite(ev["J"]) and ev["J"] <= lp.plant.gamma_app and ev["rho"] <= g + 1e-5:
                ok_taus.append(float(t_test))
        if not ok_taus:
            tau_lo[i], tau_hi[i] = 1.0, 0.0
        else:
            tau_lo[i], tau_hi[i] = min(ok_taus), max(ok_taus)

    return fixed_b, fixed_K, tau_lo, tau_hi


@_timed
def solve_b1_serial(scen: WorkshopScenario, cuc_lib: Optional[Dict] = None, time_limit_s: float = 12.0) -> ScheduleResult:
    """
    基线 B1（传统三步串行调度）：
      Step 1 [控]: 独立固定周期与预设时延增益 K_i^fix；
      Step 2 [算]: 边缘算力按计算量权重/均分静态切分 f_i^fix = min(f^core, F_max / N)（或按 c_i 比例静态预分）；
      Step 3 [网]: 在固定周期、固定算力与固定控制器容忍时延窗 [tau_lo, tau_hi] 下排多跳 GCL。
    """
    t0 = time.perf_counter()
    if cuc_lib is None:
        cuc_lib = load_or_build_cuc_library(scen)
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)

    fixed_b, fixed_K, tau_lo, tau_hi = _design_fixed_controllers(scen, budget_ratio=0.45)
    if np.any(tau_lo > tau_hi):
        return ScheduleResult(method="B1_Serial_3Step", feasible=False, solve_time_s=time.perf_counter() - t0,
                              note="Fixed controller has empty AoD interval")

    # 算力静态均分（单核截断）
    f_share = min(scen.f_core_max, scen.f_max_cores / N)
    if f_share < scen.f_min_core:
        return ScheduleResult(method="B1_Serial_3Step", feasible=False, solve_time_s=time.perf_counter() - t0,
                              note="Equal CPU split below f_min")
    fixed_f = np.full(N, f_share, dtype=float)

    theta_caps = np.zeros((N, M), dtype=float)
    for i in range(N):
        theta_caps[i, :] = tau_hi[i]

    b_var = cp.Variable((N, M))
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)

    cons, int_vars = build_cnc_constraint_system(
        scen, b_var, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=False, fixed_b=fixed_b, fixed_f=fixed_f,
    )
    cons.append(tau_var >= tau_lo)

    prob = cp.Problem(cp.Minimize(cp.sum(tau_var)), cons)
    try:
        prob.solve(solver=cp.SCIPY, scipy_options={"time_limit": float(time_limit_s), "mip_rel_gap": 0.005})
    except Exception as e:
        return ScheduleResult(method="B1_Serial_3Step", feasible=False, solve_time_s=time.perf_counter() - t0, note=str(e))
    dt = time.perf_counter() - t0
    if tau_var.value is None:
        return ScheduleResult(method="B1_Serial_3Step", feasible=False, solve_time_s=dt, note=str(prob.status))

    c_vec = np.array([lp.plant.wcet_ms_core for lp in scen.loops])
    tc_val = np.maximum(np.asarray(tc_var.value, dtype=float), c_vec / fixed_f)
    return _finalize_and_refine(
        method="B1_Serial_3Step", scen=scen, cuc_lib=cuc_lib, mode="full",
        b_val=fixed_b, f_val=fixed_f, tc_val=tc_val,
        a_val=np.asarray(a_var.value, dtype=float),
        o_up1_val=np.asarray(o_up1_var.value, dtype=float),
        o_dn1_val=np.asarray(o_dn1_var.value, dtype=float),
        tau_val=np.asarray(tau_var.value, dtype=float),
        solve_time_s=dt, fixed_K_list=fixed_K,
    )


@_timed
def solve_b2_net_comp(scen: WorkshopScenario, cuc_lib: Optional[Dict] = None, time_limit_s: float = 15.0) -> ScheduleResult:
    """
    基线 B2（算 + 网两维联合编排，严格对标 Barzegaran & Pop, IEEE Access 2021）：
      控制器周期 T_i^fix 与增益 K_i^fix 离线固定在优化环外，计算每条固定增益控制器的真实 Jitterbug
      U 型凸性能退化曲线 J_i(T_i^fix, τ; K_i^fix)，在同一 MISOCP 中联合优化边缘算力 f_i 与多跳门控 s_i。
      一并比较固定增益下的均分特例。
    """
    t0 = time.perf_counter()
    if cuc_lib is None:
        cuc_lib = load_or_build_cuc_library(scen)
    N = len(scen.loops)
    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)

    fixed_b, fixed_K, tau_lo, tau_hi = _design_fixed_controllers(scen, budget_ratio=0.45)
    if np.any(tau_lo > tau_hi):
        return ScheduleResult(method="B2_NetComp_2D", feasible=False, solve_time_s=time.perf_counter() - t0,
                              note="Fixed controller empty AoD interval")

    # B2 内部把相同固定增益下的均分特例作为可行候选。
    b1_ref = solve_b1_serial(scen, cuc_lib=cuc_lib, time_limit_s=min(4.0, 0.4 * time_limit_s))

    theta_caps = np.zeros((N, M), dtype=float)
    for i in range(N):
        theta_caps[i, :] = tau_hi[i]

    b_var = cp.Variable((N, M))
    f_var = cp.Variable(N, pos=True)
    tc_var = cp.Variable(N, pos=True)
    a_var = cp.Variable(N)
    o_up1_var = cp.Variable(N)
    o_dn1_var = cp.Variable(N)
    tau_var = cp.Variable(N)
    j_fix_var = cp.Variable(N, nonneg=True)

    cons, int_vars = build_cnc_constraint_system(
        scen, b_var, f_var, tc_var, a_var, o_up1_var, o_dn1_var, tau_var,
        theta_caps=theta_caps, use_exact_soc=False, fixed_b=fixed_b, fixed_f=None,
    )
    cons.append(tau_var >= tau_lo)

    # 精确嵌入固定控制器 K_i^fix 的 U 型凸误差曲线 w_app * J_i(T_i^fix, τ; K_i^fix) / Γ_i^app 割线包络
    tau_best_fixed = np.zeros(N, dtype=float)
    for i, lp in enumerate(scen.loops):
        Ti = float(fixed_b[i] @ periods)
        Ki = fixed_K[i]
        A, B, Wc, Q = lp.plant.matrices()
        Qz = qz_matrix(Q, 1)
        t_knots = np.linspace(tau_lo[i], tau_hi[i], 15)
        y_knots = []
        for tk in t_knots:
            Ab, Bb, Wt = augmented_matrices(A, B, Wc, Ti, float(tk))
            ev = exact_closed_loop_eval(Ab, Bb, Wt, Qz, Ki)
            jv = ev["J"] if np.isfinite(ev["J"]) else lp.plant.gamma_app * 1.5
            y_knots.append(scen.w_app * (jv / lp.plant.gamma_app))
        y_arr = np.asarray(y_knots, dtype=float)
        tau_best_fixed[i] = float(t_knots[int(np.argmin(y_arr))])
        for s in range(len(t_knots) - 1):
            slope = (y_arr[s + 1] - y_arr[s]) / max(t_knots[s + 1] - t_knots[s], 1e-9)
            cons.append(j_fix_var[i] >= y_arr[s] + slope * (tau_var[i] - t_knots[s]))

    f_net_expr = compute_net_cpu_cost_expr(scen, b_var, f_var)
    prob = cp.Problem(cp.Minimize(cp.sum(j_fix_var) + f_net_expr), cons)
    solved_ok = False
    try:
        prob.solve(solver=cp.SCIPY, scipy_options={"time_limit": float(time_limit_s), "mip_rel_gap": 0.005})
        solved_ok = (tau_var.value is not None)
    except Exception as e:
        err_note = str(e)
    else:
        err_note = str(prob.status)
    dt = time.perf_counter() - t0

    if not solved_ok:
        if b1_ref.feasible:
            b1_ref.method = "B2_NetComp_2D"
            b1_ref.solve_time_s = dt
            return b1_ref
        return ScheduleResult(method="B2_NetComp_2D", feasible=False, solve_time_s=dt, note=err_note)

    pol = polish_continuous_socp(
        scen=scen, theta_caps=theta_caps, b_fixed=fixed_b,
        fixed_ints=extract_fixed_ints(int_vars),
        theta=np.asarray(tau_var.value, dtype=float), rho=4.0, tau_lo=tau_lo,
    )
    f_val = pol["f_cores"] if pol is not None else np.asarray(f_var.value, dtype=float)
    c_vec = np.array([lp.plant.wcet_ms_core for lp in scen.loops])
    tc_val = pol["tc_ms"] if pol is not None else np.maximum(np.asarray(tc_var.value, dtype=float), c_vec / np.maximum(f_val, 1e-9))
    a_v = pol["a_ms"] if pol is not None else np.asarray(a_var.value, dtype=float)
    o_up_v = pol["o_up1_ms"] if pol is not None else np.asarray(o_up1_var.value, dtype=float)
    o_dn_v = pol["o_dn1_ms"] if pol is not None else np.asarray(o_dn1_var.value, dtype=float)
    tau_v = pol["tau_ms"] if pol is not None else np.asarray(tau_var.value, dtype=float)
    res_b2 = _finalize_and_refine(
        method="B2_NetComp_2D", scen=scen, cuc_lib=cuc_lib, mode="full",
        b_val=fixed_b, f_val=f_val, tc_val=tc_val,
        a_val=a_v, o_up1_val=o_up_v, o_dn1_val=o_dn_v, tau_val=tau_v,
        solve_time_s=dt, fixed_K_list=fixed_K,
    )
    if b1_ref.feasible and ((not res_b2.feasible) or b1_ref.obj_total < res_b2.obj_total):
        b1_ref.method = "B2_NetComp_2D"
        b1_ref.solve_time_s = dt
        return b1_ref
    return res_b2


@_timed
def solve_b3_comm_ctrl(
    scen: WorkshopScenario,
    cuc_lib: Optional[Dict] = None,
    max_iters: int = 10,
    stop_on_first_feasible: bool = False,
) -> ScheduleResult:
    """
    基线 B3（通 + 控两维联合设计）：
      控制周期 T_i、时延补偿增益 K_i=[Kx, Ku] 与多跳 TSN 门控 s_i 通过双共识 ADMM 联合寻优，
      但忽略边缘算力弹性（算力静态均分 f_i = min(f^core, F_max / N)）。
    """
    t0 = time.perf_counter()
    if cuc_lib is None:
        cuc_lib = load_or_build_cuc_library(scen)
    N = len(scen.loops)
    f_share = min(scen.f_core_max, scen.f_max_cores / N)
    if f_share < scen.f_min_core:
        return ScheduleResult(method="B3_CommCtrl_2D", feasible=False, solve_time_s=time.perf_counter() - t0,
                              note="Equal CPU split below f_min")
    fixed_f = np.full(N, f_share, dtype=float)

    periods = np.asarray(scen.periods_ms, dtype=float)
    M = len(periods)
    theta_caps = _build_theta_caps(scen, cuc_lib, mode="full")

    b_cur = np.zeros((N, M), dtype=float)
    b_long = np.zeros((N, M), dtype=float)
    tau_cur = np.zeros(N, dtype=float)
    for i, lp in enumerate(scen.loops):
        t_min_fixedf = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                        + lp.plant.wcet_ms_core / f_share
                        + scen.delta_vm_ms + scen.dn_transit_ms(lp))
        feas_m = [m for m in range(M) if theta_caps[i, m] >= t_min_fixedf]
        if not feas_m:
            return ScheduleResult(method="B3_CommCtrl_2D", feasible=False, solve_time_s=time.perf_counter() - t0,
                                  note=f"Loop {i} infeasible under equal CPU f={f_share:.3f} (min tau={t_min_fixedf:.3f})")
        b_cur[i, feas_m[0]] = 1.0
        b_long[i, feas_m[-1]] = 1.0
        tau_cur[i] = 0.5 * (t_min_fixedf + theta_caps[i, feas_m[0]])

    lam = np.zeros(N, dtype=float)
    mu = np.zeros((N, M), dtype=float)
    rho, rho_b = 0.65, 0.035
    incumbent_obj = np.inf
    incumbent_cnc: Optional[CNCSolution] = None
    last_cnc_sol: Optional[CNCSolution] = None

    for b_seed in (b_cur, b_long):
        w_b3 = solve_cnc_step(
            scen, theta_caps, b_seed, tau_cur, lam, mu, 0.3 * rho, 0.0,
            fixed_b=b_seed, fixed_f=fixed_f, time_limit_s=2.0,
        )
        if w_b3.feasible:
            j_w = sum(scen.w_app * (cuc_lib[(scen.loops[i].plant.class_id, "full")].curves[float(w_b3.T_ms[i])].eval_J(float(w_b3.tau_ms[i])) / scen.loops[i].plant.gamma_app) for i in range(N))
            if np.isfinite(j_w):
                incumbent_obj = float(j_w + w_b3.net_cost)
                incumbent_cnc = w_b3
                b_cur, tau_cur = w_b3.b.copy(), w_b3.tau_ms.copy()
                break

    if stop_on_first_feasible and incumbent_cnc is not None:
        return _finalize_and_refine(
            method="B3_CommCtrl_2D", scen=scen, cuc_lib=cuc_lib, mode="full",
            b_val=incumbent_cnc.b, f_val=incumbent_cnc.f_cores, tc_val=incumbent_cnc.tc_ms,
            a_val=incumbent_cnc.a_ms, o_up1_val=incumbent_cnc.o_up1_ms, o_dn1_val=incumbent_cnc.o_dn1_ms,
            tau_val=incumbent_cnc.tau_ms, solve_time_s=time.perf_counter() - t0,
        )

    for it in range(1, max_iters + 1):
        b_hat = np.zeros((N, M), dtype=float)
        theta = np.zeros(N, dtype=float)
        for i, lp in enumerate(scen.loops):
            tbl = cuc_lib[(lp.plant.class_id, "full")]
            t_floor = (scen.delta_sen_ms + scen.up_transit_ms(lp)
                       + lp.plant.wcet_ms_core / f_share
                       + scen.delta_vm_ms + scen.dn_transit_ms(lp))
            bh_i, th_i, _ = cuc_update_loop(
                tbl, scen.periods_ms, scen.w_app, b_cur[i], float(tau_cur[i]),
                float(lam[i]), mu[i], rho, rho_b, tau_min_floor=t_floor,
            )
            b_hat[i], theta[i] = bh_i, th_i

        cnc_sol = solve_cnc_step(
            scen, theta_caps, b_hat, theta, lam, mu, rho, rho_b,
            fixed_f=fixed_f, time_limit_s=3.0,
        )
        if not cnc_sol.feasible:
            break
        b_cur, tau_cur = cnc_sol.b, cnc_sol.tau_ms

        j_sum = 0.0
        ok = True
        for i, lp in enumerate(scen.loops):
            ji = cuc_lib[(lp.plant.class_id, "full")].curves[float(cnc_sol.T_ms[i])].eval_J(float(tau_cur[i]))
            if not np.isfinite(ji):
                ok = False
                break
            j_sum += scen.w_app * (ji / lp.plant.gamma_app)
        if ok and (j_sum + cnc_sol.net_cost) < incumbent_obj:
            incumbent_obj = j_sum + cnc_sol.net_cost
            incumbent_cnc = cnc_sol
            if stop_on_first_feasible:
                break

        res_tau = float(np.max(np.abs(tau_cur - theta)))
        res_b = int(np.sum(np.abs(b_cur - b_hat) > 0.5))
        lam = lam + rho * (tau_cur - theta)
        mu = mu + rho_b * (b_cur - b_hat)
        if res_tau <= 0.008 and res_b == 0 and it >= 2:
            break

    dt = time.perf_counter() - t0
    if incumbent_cnc is None:
        return ScheduleResult(method="B3_CommCtrl_2D", feasible=False, solve_time_s=dt, note="Infeasible under fixed equal CPU")

    return _finalize_and_refine(
        method="B3_CommCtrl_2D", scen=scen, cuc_lib=cuc_lib, mode="full",
        b_val=incumbent_cnc.b, f_val=incumbent_cnc.f_cores, tc_val=incumbent_cnc.tc_ms,
        a_val=incumbent_cnc.a_ms, o_up1_val=incumbent_cnc.o_up1_ms, o_dn1_val=incumbent_cnc.o_dn1_ms,
        tau_val=incumbent_cnc.tau_ms, solve_time_s=dt,
    )
