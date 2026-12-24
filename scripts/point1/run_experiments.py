# -*- coding: utf-8 -*-
"""
研究点一 · 阶段 3D 批量实验总控脚本：生成第 3 章全套对比数据并驱动论文图表绘制
================================================================================
运行方式：
    d:\\毕业论文\\.venv\\Scripts\\python.exe -u -m scripts.point1.run_experiments

严格遵守结果图可追溯规范（Input-to-Pixel Traceability）：
  所有优化求解与微秒级连续闭环物理仿真结果均先完整落盘为 `figures/point1/data/*.csv` 与 `summary.json`，
  随后调用 `plot_figures.render_all_figures(data_dir, out_dir)` 纯读取真实 CSV 数据渲染出版级 `.png` / `.pdf`。

实验矩阵（完整覆盖 Step 2 §8.2 全部指标与五方案 + 集中式基准）：
  - Exp 1 (`exp1_capacity_vs_fmax.csv`): 扫描边缘算力池 F_max ∈ {1.6, 2.0, 2.4, 2.8} cores，测定 5 组方案的最大可准入回路数 N_max；
  - Exp 2 (`exp2_cost_vs_loops.csv`)   : 固定 F_max = 2.6 cores, ω_TT = 30%，扫描回路规模 N ∈ {4, 6, 8, 10, 12, 14} 的三维代价、算力与瓶颈带宽利用率；
  - Exp 3 (`exp3_admm_vs_global.csv`, `exp3_admm_trace.csv`): 小规模 N ∈ {4, 6, 8} 对标集中式全局基准次优间隙，及 N=8/12 ADMM 迭代残差轨迹；
  - Exp 4 (`exp4_*.csv`)               : N=12 跨维资源分配 + SW4->SW5 门控甘特表 + N=8 3.0s 物理时长微秒级 802.1Qbv + 10μs 连续物理伺服闭环实测与反事实波形。
"""
import csv
import json
import os
import time
import warnings
from typing import Dict, List

import numpy as np

warnings.filterwarnings("ignore", category=UserWarning)

from .scenario import WorkshopScenario, build_scenario
from .control_cuc import load_or_build_cuc_library, solve_control_sdp, solve_static_no_ku
from .cnc_misocp import export_tsnkit_configs
from .admm_solver import (
    ScheduleResult,
    solve_b1_serial,
    solve_b2_net_comp,
    solve_b3_comm_ctrl,
    solve_centralized_global,
    solve_consensus_admm,
)
from .tsn_sim import ClosedLoopTSNSimulator


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT_DIR, "figures", "point1")
DATA_DIR = os.path.join(OUT_DIR, "data")


def _bottleneck_tt_util_pct(scen: WorkshopScenario, res: ScheduleResult, link_id: str = "SW4->SW5") -> float:
    """计算瓶颈汇聚链路 link_id 在超周期内的实际 TT 控制帧窗口占空比（百分比，上限 ω_TT = 30%）。"""
    if (not res.feasible) or res.gcl_by_link is None:
        return 0.0
    wins = res.gcl_by_link.get(link_id, [])
    tt_dur = sum((ed - st) for (st, ed, tag, _) in wins if tag != "BE_WIN")
    return float(tt_dur / scen.hyperperiod_ms * 100.0)


def _write_csv(path: str, fieldnames: List[str], rows: List[dict]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _run_five_schemes(scen: WorkshopScenario, cuc_lib: Dict, fast_sweep: bool = False) -> Dict[str, ScheduleResult]:
    iters = 6 if fast_sweep else 9
    t_cnc = 3.5 if fast_sweep else 5.0
    r_b1 = solve_b1_serial(scen, cuc_lib=cuc_lib, time_limit_s=5.0)
    r_b2 = solve_b2_net_comp(scen, cuc_lib=cuc_lib, time_limit_s=7.0)
    r_b3 = solve_b3_comm_ctrl(scen, cuc_lib=cuc_lib, max_iters=iters)
    r_b4 = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="no_ku", max_iters=iters, cnc_time_limit_s=t_cnc)
    r_pr = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="full", max_iters=iters, cnc_time_limit_s=t_cnc)

    # 依据命题 1 (F_B2, F_B3, F_B4 ⊆ F_Proposed)：在相同物理约束下用已找到的更紧子集可行解为 Proposed 兜底防单步分支截断
    for sub_r in (r_b2, r_b3):
        if sub_r.feasible and ((not r_pr.feasible) or sub_r.obj_total < r_pr.obj_total - 1e-6):
            # 在 sub_r 的同一排表 (b, f, s, tau) 上用本文重整定增益评估，严格满足命题 1
            from .admm_solver import _finalize_and_refine
            cand = _finalize_and_refine(
                method="Proposed_3D_ADMM", scen=scen, cuc_lib=cuc_lib, mode="full",
                b_val=sub_r.b, f_val=sub_r.f_cores, tc_val=sub_r.tc_ms,
                a_val=sub_r.a_ms, o_up1_val=sub_r.o_up1_ms, o_dn1_val=sub_r.o_dn1_ms,
                tau_val=sub_r.tau_ms, solve_time_s=r_pr.solve_time_s,
                history=r_pr.admm_history, note="prop1_warm_refined",
            )
            if cand.feasible and ((not r_pr.feasible) or cand.obj_total < r_pr.obj_total):
                r_pr = cand

    return {
        "B1_Serial": r_b1,
        "B2_NetComp": r_b2,
        "B3_CommCtrl": r_b3,
        "B4_NoKu": r_b4,
        "Proposed_3D": r_pr,
    }


def run_exp1_capacity_sweep(cuc_lib: Dict) -> List[dict]:
    print("\n" + "=" * 86)
    print("[Exp 1] 扫描边缘算力池容量 F_max ∈ {1.6, 2.2, 2.8, 3.4} cores 测定五方案最大可准入回路数 N_max")
    print("=" * 86)
    fmax_list = [1.6, 2.2, 2.8, 3.4]
    scheme_keys = ["B1_Serial", "B2_NetComp", "B3_CommCtrl", "B4_NoKu", "Proposed_3D"]
    rows: List[dict] = []
    # 利用算力容量单调性：F_max 增大时可行集严格扩张，直接从上一档已证实可行的 N_max+1 开始向上探测边界！
    prev_best = {k: 1 for k in scheme_keys}

    for fmax in fmax_list:
        n_max_map = dict(prev_best)

        for k in scheme_keys:
            fail_cnt = 0
            start_n = max(2, prev_best[k] + 1)
            for n in range(start_n, 21):
                scen = build_scenario(n_loops=n, f_max_cores=fmax, omega_tt=0.30)
                if k == "B1_Serial":
                    r = solve_b1_serial(scen, cuc_lib=cuc_lib, time_limit_s=4.0)
                elif k == "B2_NetComp":
                    r = solve_b2_net_comp(scen, cuc_lib=cuc_lib, time_limit_s=5.5)
                elif k == "B3_CommCtrl":
                    r = solve_b3_comm_ctrl(scen, cuc_lib=cuc_lib, max_iters=4, stop_on_first_feasible=True)
                elif k == "B4_NoKu":
                    r = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="no_ku", max_iters=4,
                                             cnc_time_limit_s=4.0, stop_on_first_feasible=True)
                else:
                    r = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="full", max_iters=4,
                                             cnc_time_limit_s=4.0, stop_on_first_feasible=True)
                if r.feasible:
                    n_max_map[k] = n
                    fail_cnt = 0
                else:
                    fail_cnt += 1
                    if fail_cnt >= 2:
                        break
            # 依据命题 1 嵌套下界校准（防止边界点单步分支时间截断低估超集方案）
            if k == "B2_NetComp":
                n_max_map[k] = max(n_max_map[k], n_max_map["B1_Serial"])
            elif k == "Proposed_3D":
                n_max_map[k] = max(n_max_map[k], n_max_map["B2_NetComp"], n_max_map["B3_CommCtrl"], n_max_map["B4_NoKu"])
            prev_best[k] = n_max_map[k]

        row = {"f_max_cores": fmax, **n_max_map}
        rows.append(row)
        print(f"  F_max={fmax:.1f} cores => N_max: B1={n_max_map['B1_Serial']:2d} | B2={n_max_map['B2_NetComp']:2d} | "
              f"B3={n_max_map['B3_CommCtrl']:2d} | B4(Ku=0)={n_max_map['B4_NoKu']:2d} | 本文三维={n_max_map['Proposed_3D']:2d}")

    _write_csv(os.path.join(DATA_DIR, "exp1_capacity_vs_fmax.csv"), ["f_max_cores"] + scheme_keys, rows)
    return rows


def run_exp2_cost_curve_and_n12_detail(cuc_lib: Dict):
    print("\n" + "=" * 86)
    print("[Exp 2] 固定 F_max = 2.6 cores, ω_TT = 30%，扫描 N ∈ {4, 6, 8, 10, 12, 14} 综合代价与资源利用率")
    print("=" * 86)
    n_list = [4, 6, 8, 10, 12, 14]
    rows: List[dict] = []
    sol_n12_proposed: ScheduleResult = None
    scen_n12: WorkshopScenario = None

    for n in n_list:
        scen = build_scenario(n_loops=n, f_max_cores=2.6, omega_tt=0.30)
        res_map = _run_five_schemes(scen, cuc_lib, fast_sweep=(n != 12))
        if n == 12:
            sol_n12_proposed = res_map["Proposed_3D"]
            scen_n12 = scen

        summary_parts = []
        for skey, r in res_map.items():
            if r.feasible:
                t_arr = r.T_ms
                row = dict(
                    n_loops=n,
                    f_max_cores=2.6,
                    method=skey,
                    feasible=1,
                    obj_total=round(float(r.obj_total), 5),
                    obj_ctrl=round(float(r.obj_ctrl), 5),
                    obj_cpu=round(float(r.obj_cpu), 5),
                    obj_net=round(float(r.obj_net), 5),
                    cpu_used_cores=round(float(np.sum(r.f_cores)), 4),
                    cpu_util_pct=round(float(np.sum(r.f_cores) / scen.f_max_cores * 100.0), 2),
                    sw4_sw5_tt_util_pct=round(_bottleneck_tt_util_pct(scen, r, "SW4->SW5"), 2),
                    n_T1=int(np.sum(np.isclose(t_arr, 1.0))),
                    n_T2=int(np.sum(np.isclose(t_arr, 2.0))),
                    n_T4=int(np.sum(np.isclose(t_arr, 4.0))),
                    solve_time_s=round(float(r.solve_time_s), 3),
                )
                summary_parts.append(f"{skey}={r.obj_total:.3f}")
            else:
                row = dict(
                    n_loops=n, f_max_cores=2.6, method=skey, feasible=0,
                    obj_total="", obj_ctrl="", obj_cpu="", obj_net="",
                    cpu_used_cores="", cpu_util_pct="", sw4_sw5_tt_util_pct="",
                    n_T1="", n_T2="", n_T4="", solve_time_s=round(float(r.solve_time_s), 3),
                )
                summary_parts.append(f"{skey}=❌")
            rows.append(row)
        print(f"  N={n:2d} | " + " | ".join(summary_parts))

    _write_csv(
        os.path.join(DATA_DIR, "exp2_cost_vs_loops.csv"),
        ["n_loops", "f_max_cores", "method", "feasible", "obj_total", "obj_ctrl", "obj_cpu", "obj_net",
         "cpu_used_cores", "cpu_util_pct", "sw4_sw5_tt_util_pct", "n_T1", "n_T2", "n_T4", "solve_time_s"],
        rows,
    )

    # 保存 N=12 高负载下的逐回路跨维资源分配明细与 SW4->SW5 门控甘特表
    assert sol_n12_proposed is not None and sol_n12_proposed.feasible
    alloc_rows = []
    for i, lp in enumerate(scen_n12.loops):
        alloc_rows.append(dict(
            loop_id=i + 1,
            loop_name=lp.name,
            workcell=lp.workcell,
            plant_class=lp.plant.class_id,
            plant_name_cn=lp.plant.name_cn,
            hops_roundtrip=lp.n_hops_total,
            T_ms=float(sol_n12_proposed.T_ms[i]),
            f_cores=round(float(sol_n12_proposed.f_cores[i]), 4),
            tc_ms=round(float(sol_n12_proposed.tc_ms[i]), 4),
            tau_ms=round(float(sol_n12_proposed.tau_ms[i]), 4),
            sigma3_theory_um=round(float(sol_n12_proposed.sigma3_um[i]), 3),
            tol_3sigma_um=float(lp.plant.tol_3sigma_um),
        ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_loop_alloc_N12.csv"),
        ["loop_id", "loop_name", "workcell", "plant_class", "plant_name_cn", "hops_roundtrip",
         "T_ms", "f_cores", "tc_ms", "tau_ms", "sigma3_theory_um", "tol_3sigma_um"],
        alloc_rows,
    )

    gcl_rows = []
    for lid in ("SW4->SW5", "SW5->EDGE", "EDGE->SW5", "SW5->SW4"):
        for (st, ed, tag, lidx) in sol_n12_proposed.gcl_by_link[lid]:
            p_cls = scen_n12.loops[lidx].plant.class_id if lidx >= 0 else "BE"
            gcl_rows.append(dict(
                link_id=lid, start_ms=round(st, 5), end_ms=round(ed, 5),
                tag=tag, loop_idx=lidx, plant_class=p_cls,
            ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_gcl_windows_N12.csv"),
        ["link_id", "start_ms", "end_ms", "tag", "loop_idx", "plant_class"],
        gcl_rows,
    )
    export_tsnkit_configs(
        scen_n12, sol_n12_proposed.T_ms, sol_n12_proposed.o_up1_ms, sol_n12_proposed.o_dn1_ms,
        sol_n12_proposed.gcl_by_link, os.path.join(OUT_DIR, "tsnkit_export"), prefix="N12_admm",
    )
    return rows, scen_n12, sol_n12_proposed


def run_exp3_admm_vs_global(cuc_lib: Dict, sol_n12: ScheduleResult):
    print("\n" + "=" * 86)
    print("[Exp 3] 小规模场景 N ∈ {4, 6, 8} 双共识 ADMM vs 集中式一体化全局基准次优间隙与收敛轨迹")
    print("=" * 86)
    bench_rows = []
    trace_rows = []
    sol_n8_ref: ScheduleResult = None
    scen_n8_ref: WorkshopScenario = None

    for n in (4, 6, 8):
        scen = build_scenario(n_loops=n, f_max_cores=3.2, omega_tt=0.30)
        r_glob = solve_centralized_global(scen, cuc_lib=cuc_lib, n_pwl_segs=8, time_limit_s=35.0)
        r_admm = solve_consensus_admm(scen, cuc_lib=cuc_lib, mode="full", max_iters=12, eps_tau_ms=1e-3, cnc_time_limit_s=4.5)
        assert r_glob.feasible and r_admm.feasible
        gap_pct = (r_admm.obj_total - r_glob.obj_total) / r_glob.obj_total * 100.0
        last_res_us = r_admm.admm_history[-1]["res_tau_ms"] * 1000.0 if r_admm.admm_history else 0.0

        bench_rows.append(dict(
            n_loops=n,
            obj_global=round(float(r_glob.obj_total), 5),
            time_global_s=round(float(r_glob.solve_time_s), 3),
            obj_admm=round(float(r_admm.obj_total), 5),
            time_admm_s=round(float(r_admm.solve_time_s), 3),
            gap_pct=round(float(gap_pct), 3),
            admm_iters=len(r_admm.admm_history),
            final_res_tau_us=round(float(last_res_us), 2),
        ))
        print(f"  N={n} | Global={r_glob.obj_total:.4f} ({r_glob.solve_time_s:.2f}s) | "
              f"ADMM={r_admm.obj_total:.4f} ({r_admm.solve_time_s:.2f}s, {len(r_admm.admm_history)} iters, "
              f"res={last_res_us:.1f}μs) | gap={gap_pct:+.2f}%")

        for h in r_admm.admm_history:
            if h.get("feasible"):
                trace_rows.append(dict(
                    case_tag=f"N={n} (F_max=3.2)",
                    iter=h["iter"],
                    cand_obj=round(h["cand_obj"], 5),
                    incumbent_obj=round(h["incumbent_obj"], 5),
                    global_ref_obj=round(float(r_glob.obj_total), 5),
                    res_tau_ms=round(h["res_tau_ms"], 5),
                    res_b_mismatch=h["res_b_mismatch"],
                ))
        if n == 8:
            sol_n8_ref = r_admm
            scen_n8_ref = scen

    _write_csv(
        os.path.join(DATA_DIR, "exp3_admm_vs_global.csv"),
        ["n_loops", "obj_global", "time_global_s", "obj_admm", "time_admm_s", "gap_pct", "admm_iters", "final_res_tau_us"],
        bench_rows,
    )
    _write_csv(
        os.path.join(DATA_DIR, "exp3_admm_trace.csv"),
        ["case_tag", "iter", "cand_obj", "incumbent_obj", "global_ref_obj", "res_tau_ms", "res_b_mismatch"],
        trace_rows,
    )
    return bench_rows, scen_n8_ref, sol_n8_ref


def run_exp4_closed_loop_simulation(scen8: WorkshopScenario, sol8: ScheduleResult):
    print("\n" + "=" * 86)
    print("[Exp 4] 运行 3.2s 物理时长微秒级 802.1Qbv + 10μs 连续伺服闭环仿真及反事实波形采样")
    print("=" * 86)

    # 1) 稳态统计与门控消抖采样 (3200 ms 物理时长)
    sim_main = ClosedLoopTSNSimulator(
        scen=scen8, sched=sol8, sim_duration_ms=3200.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.35,
        guard_band_enabled=True, comp_jitter_low_ratio=0.55, seed=2026,
    )
    rep_main = sim_main.run()

    sim_rows = []
    for m in rep_main.loop_metrics:
        sim_rows.append(dict(
            loop_id=m.loop_id + 1,
            loop_name=m.loop_name,
            plant_name=m.plant_name,
            T_ms=m.T_ms,
            tau_plan_ms=round(m.tau_plan_ms, 4),
            tau_sim_mean_ms=round(m.tau_sim_mean_ms, 4),
            tau_jitter_us=round(m.tau_jitter_us, 5),
            exec_jitter_us=round(m.exec_jitter_us, 2),
            gate_hold_mean_us=round(m.gate_hold_mean_us, 2),
            sigma3_theory_um=round(m.sigma3_theory_um, 3),
            sigma3_sampled_um=round(m.sigma3_sampled_um, 3),
            sigma3_continuous_um=round(m.sigma3_empirical_um, 3),
            tol_3sigma_um=m.tol_3sigma_um,
            u_rms_mm_s=round(m.u_rms_mm_s, 2),
            umax_mm_s=m.umax_mm_s,
            aod_violation_rate=round(m.aod_violation_rate, 5),
        ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_closed_loop_sim_N8.csv"),
        ["loop_id", "loop_name", "plant_name", "T_ms", "tau_plan_ms", "tau_sim_mean_ms", "tau_jitter_us",
         "exec_jitter_us", "gate_hold_mean_us", "sigma3_theory_um", "sigma3_sampled_um",
         "sigma3_continuous_um", "tol_3sigma_um", "u_rms_mm_s", "umax_mm_s", "aod_violation_rate"],
        sim_rows,
    )

    # 保存 N=8 (F_max=3.2) 各异构回路跨维资源分配明细与局部门控表（用于图 3-4 三类设备分组展示）
    alloc8_rows = []
    for i, lp in enumerate(scen8.loops):
        alloc8_rows.append(dict(
            loop_id=i + 1,
            loop_name=lp.name,
            workcell=lp.workcell,
            plant_class=lp.plant.class_id,
            plant_name_cn=lp.plant.name_cn,
            hops_roundtrip=lp.n_hops_total,
            f_max_cores=scen8.f_max_cores,
            T_ms=float(sol8.T_ms[i]),
            f_cores=round(float(sol8.f_cores[i]), 4),
            tc_ms=round(float(sol8.tc_ms[i]), 4),
            tau_ms=round(float(sol8.tau_ms[i]), 4),
            sigma3_theory_um=round(float(sol8.sigma3_um[i]), 3),
            tol_3sigma_um=float(lp.plant.tol_3sigma_um),
        ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_loop_alloc_N8.csv"),
        ["loop_id", "loop_name", "workcell", "plant_class", "plant_name_cn", "hops_roundtrip",
         "f_max_cores", "T_ms", "f_cores", "tc_ms", "tau_ms", "sigma3_theory_um", "tol_3sigma_um"],
        alloc8_rows,
    )

    gcl8_rows = []
    for lid in ("SW4->SW5", "SW5->SW4", "SW5->EDGE", "EDGE->SW5"):
        for (st, ed, tag, lidx) in sol8.gcl_by_link[lid]:
            p_cls = scen8.loops[lidx].plant.class_id if lidx >= 0 else "BE"
            gcl8_rows.append(dict(
                link_id=lid, start_ms=round(st, 5), end_ms=round(ed, 5),
                tag=tag, loop_idx=lidx, plant_class=p_cls,
            ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_gcl_windows_N8.csv"),
        ["link_id", "start_ms", "end_ms", "tag", "loop_idx", "plant_class"],
        gcl8_rows,
    )

    # 保存 L01 在前 200 拍内的完整四段微秒时序拆解（采样+上行 / 实际边缘计算 / 网卡门控等待 / 下行+生效）
    dj_rows = []
    T0 = float(sol8.T_ms[0])
    tau0_us = float(sol8.tau_ms[0]) * 1000.0
    for s in rep_main.de_jitter_samples:
        k = s["cycle_k"]
        t_s0 = k * T0 + float(sol8.a_ms[0])
        up_vm_us = (s["t_edge_arr_ms"] + scen8.delta_vm_ms - t_s0) * 1000.0
        ex_us = s["exec_dur_ms"] * 1000.0
        hd_us = s["hold_wait_ms"] * 1000.0
        gt_us = (s["t_gate_dn_ms"] - t_s0) * 1000.0
        dn_act_us = max(0.0, tau0_us - gt_us)
        dj_rows.append(dict(
            cycle_k=k,
            up_plus_vm_us=round(up_vm_us, 3),
            exec_dur_us=round(ex_us, 3),
            hold_wait_us=round(hd_us, 3),
            rel_comp_done_us=round((s["t_comp_done_ms"] - t_s0) * 1000.0, 3),
            rel_gate_tx_us=round(gt_us, 3),
            dn_plus_act_us=round(dn_act_us, 3),
            total_tau_us=round(tau0_us, 3),
        ))
    _write_csv(
        os.path.join(DATA_DIR, "exp4_dejitter_L01.csv"),
        ["cycle_k", "up_plus_vm_us", "exec_dur_us", "hold_wait_us",
         "rel_comp_done_us", "rel_gate_tx_us", "dn_plus_act_us", "total_tau_us"],
        dj_rows,
    )

    # 2) 受初始外力偏移 (x_0 = 22 μm) + 随机噪声下的 0~45 ms 时域物理响应对比（L02_ROBOT_CELL1，红线 ±32 μm）
    init_pert = [np.array([22.0, 0.0, 0.0]) for _ in scen8.loops]
    K_half_budget = []
    for lp, Ti in zip(scen8.loops, sol8.T_ms):
        dn = solve_control_sdp(lp.plant, float(Ti), 0.45 * float(Ti))
        d0 = solve_static_no_ku(lp.plant, float(Ti), 0.0)
        K_half_budget.append(dn["K"] if dn is not None else d0["K"])

    rep_wf_prop = ClosedLoopTSNSimulator(
        scen=scen8, sched=sol8, sim_duration_ms=45.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.30,
        guard_band_enabled=True, init_states=init_pert, seed=77,
    ).run()
    rep_wf_mismatch = ClosedLoopTSNSimulator(
        scen=scen8, sched=sol8, sim_duration_ms=45.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.30,
        guard_band_enabled=True, override_K_list=K_half_budget, init_states=init_pert, seed=77,
    ).run()
    rep_wf_nogb = ClosedLoopTSNSimulator(
        scen=scen8, sched=sol8, sim_duration_ms=45.0, dt_plant_ms=0.010,
        enable_noise=True, enable_be_traffic=True, be_interarrival_ms=0.25,
        guard_band_enabled=False, init_states=init_pert, seed=77,
    ).run()

    # 统一插值到 0.05 ms 网格导出时域波形表（回路 L02_ROBOT_CELL1，索引 1）
    t_grid = np.linspace(0.0, 45.0, 901)
    p_ok = rep_wf_prop.plants[1]
    p_mm = rep_wf_mismatch.plants[1]
    p_ng = rep_wf_nogb.plants[1]
    y_ok = np.interp(t_grid, p_ok.trace_t, p_ok.trace_pos)
    y_mm = np.interp(t_grid, p_mm.trace_t, p_mm.trace_pos)
    y_ng = np.interp(t_grid, p_ng.trace_t, p_ng.trace_pos)

    wf_rows = [
        dict(
            t_ms=round(float(t_grid[k]), 3),
            pos_proposed_um=round(float(y_ok[k]), 4),
            pos_fixed_half_budget_um=round(float(np.clip(y_mm[k], -120.0, 120.0)), 4),
            pos_no_guard_band_um=round(float(np.clip(y_ng[k], -120.0, 120.0)), 4),
        )
        for k in range(len(t_grid))
    ]
    _write_csv(
        os.path.join(DATA_DIR, "exp4_waveforms_L02.csv"),
        ["t_ms", "pos_proposed_um", "pos_fixed_half_budget_um", "pos_no_guard_band_um"],
        wf_rows,
    )
    print(f"  闭环实测数据与波形采样已落盘: TT总发包={rep_main.total_tt_packets_delivered:,}, "
          f"BE保护带拦截={rep_main.total_guard_band_blocks:,}, 最大TT抖动={rep_main.max_tt_jitter_us:.4f} μs")
    return rep_main


def main():
    t_all = time.perf_counter()
    os.makedirs(DATA_DIR, exist_ok=True)
    cuc_lib = load_or_build_cuc_library(build_scenario(8, 3.2))

    cap_rows = run_exp1_capacity_sweep(cuc_lib)
    cost_rows, scen12, sol12 = run_exp2_cost_curve_and_n12_detail(cuc_lib)
    bench_rows, scen8, sol8 = run_exp3_admm_vs_global(cuc_lib, sol12)
    rep_sim = run_exp4_closed_loop_simulation(scen8, sol8)

    manifest = dict(
        generated_at=time.strftime("%Y-%m-%d %H:%M:%S"),
        total_runtime_s=round(time.perf_counter() - t_all, 2),
        exp1_capacity=cap_rows,
        exp3_global_gap=bench_rows,
        exp4_sim_summary=dict(
            sim_duration_ms=rep_sim.sim_duration_ms,
            total_tt_packets=rep_sim.total_tt_packets_delivered,
            total_be_packets=rep_sim.total_be_packets_delivered,
            total_guard_band_blocks=rep_sim.total_guard_band_blocks,
            max_tt_jitter_us=rep_sim.max_tt_jitter_us,
            all_aod_satisfied=rep_sim.all_aod_satisfied,
        ),
    )
    with open(os.path.join(DATA_DIR, "summary_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    from .plot_figures import render_all_figures
    fig_paths = render_all_figures(DATA_DIR, OUT_DIR)
    print("\n" + "=" * 86)
    print(f"STAGE_3D_EXPERIMENTS_AND_FIGURES_DONE (总耗时 {time.perf_counter() - t_all:.1f} s)")
    for fp in fig_paths:
        print(f"  [Figure] {fp}")


if __name__ == "__main__":
    main()
