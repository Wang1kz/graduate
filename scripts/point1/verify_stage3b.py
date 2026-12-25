# -*- coding: utf-8 -*-
"""
研究点一 · 阶段 3B 自检脚本：验证双共识 ADMM 收敛性、超周期零冲突及与集中式基准的有符号差距
============================================================================================
运行方式：
    d:\\毕业论文\\.venv\\Scripts\\python.exe -m scripts.point1.verify_stage3b
"""
import numpy as np

from .scenario import build_scenario
from .control_cuc import load_or_build_cuc_library
from .cnc_misocp import verify_gcl_zero_overlap
from .admm_solver import (
    solve_b1_serial,
    solve_b2_net_comp,
    solve_b3_comm_ctrl,
    solve_centralized_global,
    solve_consensus_admm,
)


def main():
    print("=" * 84)
    print("研究点一 · 阶段 3B 自检：CUC–CNC 双共识 ADMM vs 集中式近似基准 & B1-B4 基线")
    print("=" * 84)

    # 1. 小规模基准场景 (N=8, F_max=3.2 cores) —— 对标集中式近似基准 (§6.5)
    scen8 = build_scenario(n_loops=8, f_max_cores=3.2, omega_tt=0.30)
    cuc_lib = load_or_build_cuc_library(scen8)

    sol_admm = solve_consensus_admm(scen8, cuc_lib=cuc_lib, mode="full", max_iters=12)
    assert sol_admm.feasible, f"ADMM failed on N=8: {sol_admm.note}"

    print(f"\n[3B-1] N=8 双共识 ADMM 迭代轨迹 (总耗时 {sol_admm.solve_time_s:.2f} s, 终局目标={sol_admm.obj_total:.4f}):")
    for h in sol_admm.admm_history:
        if h.get("feasible"):
            print(f"  iter={h['iter']:2d} | cand_obj={h['cand_obj']:.4f} | incumb={h['incumbent_obj']:.4f} "
                  f"| max|τ-ϑ|={h['res_tau_ms']:.4f} ms | b不一致数={h['res_b_mismatch']} | CNC耗时={h['cnc_time_s']:.2f}s")
        else:
            print(f"  iter={h['iter']:2d} | infeasible ({h.get('status')})")

    clean, max_ov, msg = verify_gcl_zero_overlap(sol_admm.gcl_by_link)
    assert clean, msg
    print(f"\n[3B-2] 全网 18 条有向链路超周期 [0, {scen8.hyperperiod_ms:.1f} ms) 门控窗口几何扫描: "
          f"clean={clean}, max_overlap={max_ov*1000:.4f} μs")

    print("\n--- N=8 本文三维协同配置输出详情（周期 T_i* / 算力 f_i* / 闭环时延 τ_i* / 稳态 3σ）---")
    for i, lp in enumerate(scen8.loops):
        print(f"  {lp.name:18s} | T*={sol_admm.T_ms[i]:.0f} ms | f*={sol_admm.f_cores[i]:.3f} core "
              f"| τ*={sol_admm.tau_ms[i]:.3f} ms | 3σ={sol_admm.sigma3_um[i]:5.2f} / {lp.plant.tol_3sigma_um:.0f} μm "
              f"| K*={np.round(sol_admm.K_list[i].ravel(), 3)}")

    sol_glob = solve_centralized_global(scen8, cuc_lib=cuc_lib, n_pwl_segs=32, time_limit_s=30.0)
    assert sol_glob.feasible, f"Centralized global failed: {sol_glob.note}"
    gap_pct = (sol_admm.obj_total - sol_glob.obj_total) / sol_glob.obj_total * 100.0
    print(f"\n[3B-3] §6.5 集中式一体化近似基准对比 (N=8):")
    print(f"  集中式近似基准: obj={sol_glob.obj_total:.4f} (耗时 {sol_glob.solve_time_s:.2f} s, T*={sol_glob.T_ms})")
    print(f"  本文双共识ADMM: obj={sol_admm.obj_total:.4f} (耗时 {sol_admm.solve_time_s:.2f} s, T*={sol_admm.T_ms})")
    print(f"  ==> 双共识 ADMM 相对有符号差距 = {gap_pct:+.4f}%")

    # 2. 中高负载压测场景 (N=11, F_max=2.8 cores) —— 对比全部 5 组方案可行性与目标值
    print("\n" + "=" * 84)
    print("[3B-4] 中高负载压测场景 (N=11, F_max=2.8 cores, ω_TT=30%) 五组方案同台横向对比:")
    print("=" * 84)
    scen11 = build_scenario(n_loops=11, f_max_cores=2.8, omega_tt=0.30)
    runners = [
        ("B1 传统三步串行", lambda: solve_b1_serial(scen11, cuc_lib=cuc_lib)),
        ("B2 算网两维(Barzegaran)", lambda: solve_b2_net_comp(scen11, cuc_lib=cuc_lib)),
        ("B3 通控两维(均分算力)", lambda: solve_b3_comm_ctrl(scen11, cuc_lib=cuc_lib)),
        ("B4 消融无补偿(Ku=0)", lambda: solve_consensus_admm(scen11, cuc_lib=cuc_lib, mode="no_ku", max_iters=10)),
        ("本文 三维协同(ADMM)", lambda: solve_consensus_admm(scen11, cuc_lib=cuc_lib, mode="full", max_iters=10)),
    ]
    results11 = {}
    for title, fn in runners:
        res = fn()
        results11[title] = res
        if res.feasible:
            print(f"  {title:24s} | 可行 ✅ | 总目标={res.obj_total:6.3f} "
                  f"(控={res.obj_ctrl:.2f}, 算={res.obj_cpu:.2f}, 网={res.obj_net:.2f}) "
                  f"| ∑f={np.sum(res.f_cores):.2f}/{scen11.f_max_cores} | T={res.T_ms.astype(int).tolist()} | {res.solve_time_s:.2f}s")
        else:
            print(f"  {title:24s} | 不可行 ❌ | 原因: {res.note} ({res.solve_time_s:.2f}s)")

    assert 0 <= gap_pct <= 1.5, f"Gap too large: {gap_pct:.2f}%"
    assert results11["本文 三维协同(ADMM)"].feasible, "Proposed_3D_ADMM failed on N=11!"
    if results11["B3 通控两维(均分算力)"].feasible:
        assert results11["本文 三维协同(ADMM)"].obj_total < results11["B3 通控两维(均分算力)"].obj_total, (
            "Proposed_3D_ADMM should achieve lower total cost than B3 equal-CPU baseline!"
        )
    print("\nSTAGE_3B_ALL_PASSED")


if __name__ == "__main__":
    main()
