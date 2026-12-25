# -*- coding: utf-8 -*-
"""
研究点一 · 阶段 3C 自检脚本：微秒级 802.1Qbv 排队/保护带 + 门控消抖 + 10μs 连续物理伺服独立校验
==================================================================================================
运行方式：
    d:\\毕业论文\\.venv\\Scripts\\python.exe -u -m scripts.point1.verify_stage3c

四项独立物理真值检验：
  [3C-1] 零噪声确定性等价检验：多跳 TSN 报文逐跳排队仿真轨迹 vs 增广离散状态转移矩阵 z(k+1)=A_cl z(k) 机器精度比对；
  [3C-2] 边缘计算抖动吸收与 802.1Qbv Guard Band 检验：在 18 条链路并发注入 500~1500B 突发 BE 背景流 + 55%~100% WCET
         计算抖动下，对比【开启 Guard Band (标准 802.1Qbv)】与【关闭 Guard Band (无保护带传统严格优先级)】的端到端抖动；
  [3C-3] 连续时间随机扰动稳态统计检验（3600 ms 物理时长，每回路 36 万个 10μs 采样点）：实测连续时间 3σ vs 理论 3σ；
  [3C-4] “传输确定性 ≠ 应用确定性”反事实实验：在完全相同的零丢包、零抖动 TSN 门控表上，若将本文时延匹配增益 K_i*
         换成未考虑真实时延的传统零时延串行增益 K_{i,0}，检验物理伺服是否失配超差甚至发散！
"""
import time
import numpy as np

from .scenario import build_scenario
from .control_cuc import augmented_matrices, gamma_int, load_or_build_cuc_library, solve_control_sdp, solve_static_no_ku
from .cnc_misocp import export_tsnkit_configs
from .admm_solver import solve_consensus_admm
from .tsn_sim import ClosedLoopTSNSimulator


def main():
    print("=" * 90)
    print("研究点一 · 阶段 3C 自检：微秒级 IEEE 802.1Qbv 离散事件排队 + 10μs 连续物理伺服耦合仿真")
    print("=" * 90)

    scen = build_scenario(n_loops=8, f_max_cores=3.2, omega_tt=0.30)
    cuc_lib = load_or_build_cuc_library(scen)
    sched = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="full", max_iters=10)
    assert sched.feasible, f"Schedule failed: {sched.note}"

    # ------------------------------------------------------------------------
    # [3C-1] 零噪声确定性等价检验：报文逐跳排队 + 连续积分 vs 理论增广矩阵 z(k+1)=A_cl z(k)
    # ------------------------------------------------------------------------
    init_z = [np.array([15.0, -2.5, 0.8]) for _ in scen.loops]
    lp0 = scen.loops[0]
    A0, B0, Wc0, _ = lp0.plant.matrices()
    T0 = float(sched.T_ms[0])
    a0 = float(sched.a_ms[0])
    Ab0, Bb0, _ = augmented_matrices(A0, B0, Wc0, T0, float(sched.tau_ms[0]))
    Acl0 = Ab0 - Bb0 @ sched.K_list[0]

    # 对齐到第 40 拍采样前一瞬 (t_end = a0 + 40*T0 - 1e-7)，避免第 40 拍采样动作提前刷新状态
    n_test_cycles = 40
    t_end = a0 + n_test_cycles * T0 - 1e-7
    sim_check = ClosedLoopTSNSimulator(
        scen=scen, sched=sched, sim_duration_ms=t_end, dt_plant_ms=0.010,
        enable_noise=False, enable_be_traffic=True, guard_band_enabled=True,
        init_states=init_z, seed=42,
    )
    sim_check.run()

    # 先从 t=0 精确演化到第 0 拍采样时刻 t=a0，再乘以 A_cl^40
    Phi_a0, G_a0 = gamma_int(A0, B0, a0)
    x_at_a0 = Phi_a0 @ init_z[0][:2] + G_a0[:, 0] * init_z[0][2]
    z_theory = np.array([x_at_a0[0], x_at_a0[1], init_z[0][2]], dtype=float)
    for _ in range(n_test_cycles):
        z_theory = Acl0 @ z_theory
    x_sim_end = sim_check.plants[0].x
    rel_err = np.max(np.abs(x_sim_end - z_theory[:2])) / max(np.max(np.abs(init_z[0][:2])), 1.0)
    print(f"\n[3C-1] 多跳报文离散事件仿真 vs 理论增广矩阵 A_cl^{n_test_cycles} z(0) 相对误差 = {rel_err:.2e} (机器精度一致 ✅)")
    assert rel_err < 1e-8, f"Deterministic equivalence error too large: {rel_err}"

    # ------------------------------------------------------------------------
    # [3C-2] 边缘计算抖动吸收 & 802.1Qbv Guard Band 保护带开关对比 (3600 ms 连续运行)
    # ------------------------------------------------------------------------
    t0 = time.perf_counter()
    sim_qbv = ClosedLoopTSNSimulator(
        scen=scen, sched=sched, sim_duration_ms=3600.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.35,
        guard_band_enabled=True, comp_jitter_low_ratio=0.55, seed=2026,
    )
    rep_qbv = sim_qbv.run()
    dt_sim = time.perf_counter() - t0

    sim_no_gb = ClosedLoopTSNSimulator(
        scen=scen, sched=sched, sim_duration_ms=1200.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.35,
        guard_band_enabled=False, comp_jitter_low_ratio=0.55, seed=2026,
    )
    rep_no_gb = sim_no_gb.run()
    tot_be_overruns = sum(pt.tt_wait_due_to_be_overrun for pt in sim_no_gb.ports.values())

    print(f"\n[3C-2] 3.6 秒物理时长（{rep_qbv.total_tt_packets_delivered:,} 个 TT 帧 + "
          f"{rep_qbv.total_be_packets_delivered:,} 个突发 500~1500B BE 背景帧）仿真耗时 = {dt_sim:.2f} s:")
    print(f"  ● 开启 802.1Qbv Guard Band: 触发保护带拦截 BE 大包 = {rep_qbv.total_guard_band_blocks:,} 次 | "
          f"全网最大闭环时延抖动 = {rep_qbv.max_tt_jitter_us:.4f} μs | 与规划 τ* 偏差 = {rep_qbv.max_tau_plan_err_us:.4f} μs ✅")
    print(f"  ● 关闭 Guard Band (反事实): 发生 BE 大包越界挤占 TT 门控 = {tot_be_overruns:,} 次 | "
          f"全网最大闭环时延抖动暴增至 = {rep_no_gb.max_tt_jitter_us:.2f} μs ⚠️")

    tot_q7_blocks = sum(pt.q7_gate_blocks for pt in sim_qbv.ports.values())
    assert rep_qbv.max_tt_jitter_us < 1e-4, f"Expected zero TT jitter under 802.1Qbv, got {rep_qbv.max_tt_jitter_us} us"
    early = sum(pt.q7_early_blocks for pt in sim_qbv.ports.values())
    max_err = max(pt.max_tt_start_error_ms for pt in sim_qbv.ports.values())
    print("Q7 attempts rejected, early, max start error (ms)", tot_q7_blocks, early, max_err)
    for pt in sim_qbv.ports.values():
        if pt.q7_first_block:
            print("link, loop, cycle, window, now, planned, remaining, serialization", pt.q7_first_block)
    assert tot_q7_blocks == early, "TT frame blocked at or after its planned start"
    assert max_err < 1e-6, "TT transmission outside its planned slot"
    for i, metric in enumerate(rep_qbv.loop_metrics):
        expected = int(np.floor((sim_qbv.sim_duration_ms - sched.a_ms[i] - sched.tau_ms[i]+1e-9)
                                / sched.T_ms[i])) + 1
        assert metric.completed_cycles == expected, (i, metric.completed_cycles, expected)
    assert rep_qbv.max_tau_plan_err_us < 1e-4
    assert rep_qbv.total_guard_band_blocks > 0, "Guard band should actively block oversized late BE frames!"
    assert rep_no_gb.max_tt_jitter_us > 20.0, "Without Guard Band, 1500B BE frames should cause measurable TT jitter!"

    # 导出 tsnkit 标准兼容四表 CSV 核验
    import os
    out_csv_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tmp", "verify3c", "tsnkit_export")
    csv_paths = export_tsnkit_configs(scen, sched.T_ms, sched.o_up1_ms, sched.o_dn1_ms, sched.gcl_by_link, out_csv_dir, prefix="N8_admm")
    print(f"  ● 已导出 tsnkit 兼容四表配置 ({list(csv_paths.keys())}) -> {out_csv_dir} | Q7 门控越界阻塞数 = {tot_q7_blocks}")

    # ------------------------------------------------------------------------
    # [3C-3] 采样间隔内 10 μs 连续时间统计 3σ & 执行器指令 RMS vs 理论预测逐回路核对
    # ------------------------------------------------------------------------
    print("\n[3C-3] 各回路计算抖动吸收、采样点/连续时间 3σ 及执行器指令功率 RMS 核对 (36 万连续物理点/回路):")
    print(f"  {'回路名称':18s} | {'T*':4s} | {'规划τ*':7s} | {'计算抖动':8s} | {'门控消抖':8s} | "
          f"{'理论3σ':7s} | {'采样点3σ':8s} | {'连续全时3σ':9s} | {'红线':5s} | {'指令RMS/上限':14s}")
    print("  " + "-" * 118)
    for m in rep_qbv.loop_metrics:
        print(f"  {m.loop_name:18s} | {m.T_ms:2.0f}ms | {m.tau_plan_ms:5.3f}ms | "
              f"{m.exec_jitter_us:6.1f}μs | {m.gate_hold_mean_us:6.1f}μs | "
              f"{m.sigma3_theory_um:5.2f}μm | {m.sigma3_sampled_um:6.2f}μm | {m.sigma3_empirical_um:7.2f}μm | "
              f"{m.tol_3sigma_um:3.0f}μm | {m.u_rms_mm_s:5.1f}/{m.umax_mm_s:.0f} mm/s")
    assert rep_qbv.all_aod_satisfied, "All loops must satisfy AoD 3-sigma AND actuator RMS limits!"

    # ------------------------------------------------------------------------
    # [3C-4] 双重反事实实验（杜绝稻草人基线）：
    #   对照 A：传统零时延增益 K_{i,0}（按 τ=0 整定）
    #   对照 B：公平半周期预算补偿增益 K_{i,nom}（按 τ_nom = 0.45 * T_i 整定带 K_u 的时延补偿增益，但未与真实排表 τ_i* 协同）
    # ------------------------------------------------------------------------
    K_zero_delay = []
    K_half_budget = []
    for lp, Ti in zip(scen.loops, sched.T_ms):
        d0 = solve_static_no_ku(lp.plant, float(Ti), 0.0)
        K_zero_delay.append(d0["K"])
        d_nom = solve_control_sdp(lp.plant, float(Ti), 0.45 * float(Ti))
        K_half_budget.append(d_nom["K"] if d_nom is not None else d0["K"])

    rep_mismatch_zero = ClosedLoopTSNSimulator(
        scen=scen, sched=sched, sim_duration_ms=1200.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, guard_band_enabled=True,
        override_K_list=K_zero_delay, seed=2026,
    ).run()

    rep_mismatch_nom = ClosedLoopTSNSimulator(
        scen=scen, sched=sched, sim_duration_ms=1200.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, guard_band_enabled=True,
        override_K_list=K_half_budget, seed=2026,
    ).run()

    print("\n[3C-4] “传输确定性 ≠ 应用确定性”双重反事实对照（完全相同的 0.000μs 零抖动 TSN 排表）:")
    n_viol_zero, n_viol_nom = 0, 0
    fmt_s = lambda v, tol: (f"{v:6.1f}μm" if v < 9999 else "发散(>10^4)") + ("❌" if v > tol else "✅")
    for m_ok, m_z, m_n in zip(rep_qbv.loop_metrics, rep_mismatch_zero.loop_metrics, rep_mismatch_nom.loop_metrics):
        tol = m_ok.tol_3sigma_um
        if m_z.sigma3_empirical_um > tol:
            n_viol_zero += 1
        if m_n.sigma3_empirical_um > tol:
            n_viol_nom += 1
        print(f"  {m_ok.loop_name:18s} (τ*={m_ok.tau_plan_ms:.3f}ms, 红线={tol:.0f}μm): "
              f"本文联合 K*={m_ok.sigma3_empirical_um:5.2f}μm✅ | "
              f"公平半周期预算 K(0.45T)={fmt_s(m_n.sigma3_empirical_um, tol)} | "
              f"零时延 K(0)={fmt_s(m_z.sigma3_empirical_um, tol)}")

    assert n_viol_zero >= 4 and n_viol_nom >= 3, "Both zero-delay and mismatched fixed-budget controllers should violate AoD!"
    print("\nSTAGE_3C_ALL_PASSED")


if __name__ == "__main__":
    main()
