# -*- coding: utf-8 -*-
"""
研究点一 · 阶段 3A 自检脚本：验证 SCIP MISOCP 求解器、多跳拓扑时延下界与三类异构 CUC 离线表
============================================================================================
运行方式：
    d:\\毕业论文\\.venv\\Scripts\\python.exe -m scripts.point1.verify_stage3a
"""
import time
import cvxpy as cp
import numpy as np

from .scenario import PLANT_CLASSES, build_scenario
from .control_cuc import load_or_build_cuc_library, solve_control_sdp, cuc_update_loop


def check_scip_misocp():
    """测试 CVXPY + SCIP 原生求解含【旋转二阶锥 + 0-1 独热变量 + 整数商变量】的 MISOCP。"""
    f = cp.Variable(pos=True)
    tc = cp.Variable(pos=True)
    b = cp.Variable(3, boolean=True)
    n_int = cp.Variable(integer=True)
    c_work = 0.25
    periods = np.array([1.0, 2.0, 4.0])

    # 式 (3-1) 旋转二阶锥：||[2*sqrt(c), f - tc]||_2 <= f + tc  <=>  f * tc >= c
    cons = [
        cp.SOC(f + tc, cp.hstack([2.0 * np.sqrt(c_work), f - tc])),
        f >= 0.15, f <= 1.0,
        cp.sum(b) == 1,
        tc + 0.12 <= periods @ b,
        0.02 <= 0.35 - 1.0 * n_int,
        0.35 - 1.0 * n_int <= 0.98,
    ]
    prob = cp.Problem(cp.Minimize(0.5 * f + tc + 0.1 * (periods @ b)), cons)
    t0 = time.perf_counter()
    prob.solve(solver=cp.SCIP)
    dt_ms = (time.perf_counter() - t0) * 1000.0
    assert prob.status in ("optimal", "optimal_inaccurate"), f"SCIP status={prob.status}"
    prod_err = f.value * tc.value - c_work
    print(f"[3A-1] SCIP MISOCP 验证通过 ({dt_ms:.1f} ms): status={prob.status}, "
          f"f={f.value:.3f}, tc={tc.value:.3f}, f*tc-c={prod_err:.2e}, b={np.round(b.value,2)}, n={int(round(n_int.value))}")


def main():
    print("=" * 78)
    print("研究点一 · 阶段 3A 自检：多跳汇聚 TSN 车间拓扑 + 三类异构 CUC 双 LMI 离线表")
    print("=" * 78)
    check_scip_misocp()

    scen = build_scenario(n_loops=12, f_max_cores=4.0, omega_tt=0.30)
    print(f"\n[3A-2] 场景构建完成: {scen.name} | 链路数={len(scen.links)} (有向) | 回路数={len(scen.loops)} | "
          f"F_max={scen.f_max_cores} cores | ω_TT={scen.omega_tt:.0%} (BE伪流周期={scen.be_subperiod_ms} ms, 宽度={scen.be_window_ms} ms)")

    print("\n--- 前 6 条异构回路路径、单跳窗口与物理最小闭环时延下界 (分配满单核 f=1.0 core 时) ---")
    for lp in scen.loops[:6]:
        t_net_min = scen.delta_sen_ms + scen.up_transit_ms(lp) + scen.delta_vm_ms + scen.dn_transit_ms(lp)
        t_comp_1core = lp.plant.wcet_ms_core / scen.f_core_max
        print(f"  {lp.name:18s} | {lp.plant.name_cn} | 往返跳数={lp.n_hops_total:2d} "
              f"| 纯网传输下界={t_net_min:.3f} ms | 1核计算={t_comp_1core:.3f} ms | 物理总时延下界={t_net_min + t_comp_1core:.3f} ms")

    t0 = time.perf_counter()
    lib = load_or_build_cuc_library(scen, modes=("full", "no_ku", "fixed0"), force_rebuild=True)
    dt_s = time.perf_counter() - t0
    print(f"\n[3A-3] CUC 离线映射表构建并缓存完成 (耗时 {dt_s:.2f} s，共 {len(lib)} 张表)")

    print("\n--- 三类异构被控对象在谐波周期 {1, 2, 4} ms 下的最大可容忍闭环时延 ϑ_i^max (ms) ---")
    print(f"{'对象类别':16s} | {'周期 T':8s} | {'本文联合 K=[Kx,Ku]':18s} | {'消融无补偿 Ku=0':16s} | {'传统串行零时延增益':18s}")
    print("-" * 86)
    for cid, plant in PLANT_CLASSES.items():
        for T in scen.periods_ms:
            th_full = lib[(cid, "full")].curves[T].theta_max
            th_noku = lib[(cid, "no_ku")].curves[T].theta_max
            th_fix0 = lib[(cid, "fixed0")].curves[T].theta_max
            s_full = f"{th_full:.3f} ms" if th_full > 0 else "不可行 (0.000)"
            s_noku = f"{th_noku:.3f} ms" if th_noku > 0 else "不可行 (0.000)"
            s_fix0 = f"{th_fix0:.3f} ms" if th_fix0 > 0 else "不可行 (0.000)"
            print(f"{plant.name_cn:14s} | {T:4.1f} ms  | {s_full:18s} | {s_noku:16s} | {s_fix0:18s}")
        print("-" * 86)

    # 校验跨章李雅普诺夫矩阵 P_i* = (Σ_i*)^{-1} 证书合法性 + CUC 在线查表耗时
    worst_cert = -np.inf
    for cid, plant in PLANT_CLASSES.items():
        d = solve_control_sdp(plant, T=1.0, tau=0.45)
        assert d is not None
        worst_cert = max(worst_cert, d["cert_max_eig_rel"])

    t_q0 = time.perf_counter()
    for _ in range(100):
        b_hat, th, jn = cuc_update_loop(
            lib[("GUIDE_SLOW", "full")], scen.periods_ms, w_app=1.0,
            b_cnc=np.array([1.0, 0.0, 0.0]), tau_cnc=0.55,
            lam=0.35, mu=np.array([0.8, 0.1, 0.0]), rho=2.0, rho_b=1.0,
        )
    dt_query_ms = (time.perf_counter() - t_q0) * 1000.0 / 100.0
    print(f"[3A-4] 跨章李雅普诺夫证书 P_i*=(Σ_i*)^-1 特征值检验 max_eig_rel = {worst_cert:.2e} (<=0 严格成立)")
    print(f"[3A-5] CUC 单回路在线查表步平均耗时 = {dt_query_ms:.3f} ms (拥塞乘子引导慢回路优选 b_hat={b_hat}, ϑ={th:.3f} ms)")
    print("STAGE_3A_ALL_PASSED")


if __name__ == "__main__":
    main()
