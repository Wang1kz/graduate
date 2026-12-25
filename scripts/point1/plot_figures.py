# -*- coding: utf-8 -*-
"""
研究点一 · 第 3 章出版级实验结果绘图模块（纯读取 `figures/point1/data/*.csv` 真实实验数据）
============================================================================================
全套 5 张学术图表体系（其中前 3 张均为与 B1~B4 先前基线方案的正面多维硬指标对比）：
  - 图 3-2 (`fig3_2_capacity_and_cost`)       : 五方案最大可准入业务容量对比 & 并发回路规模-总代价演化曲线；
  - 图 3-3 (`fig3_3_cost_breakdown_and_margin`): 五方案三维分项代价堆叠拆解 & 瓶颈回路误差占容差红线比例演化；
  - 图 3-4 (`fig3_4_multischeme_closed_loop_aod`): 微秒级 802.1Qbv + 连续物理闭环仿真下五方案仿真位置误差容差占比对比 & 时域响应波形；
  - 图 3-5 (`fig3_5_admm_convergence_and_gap`) : CUC–CNC 双共识 ADMM 时延残差收敛轨迹 & 32 段集中式近似基准对比；
  - 图 3-6 (`fig3_6_resource_allocation_and_gcl`): 三类异构设备“削慢济快”算力倾斜对比 & 500μs 局部门控表与连续 6 拍门控互补消抖仿真。

严格遵循北京邮电大学表扬学位论文图表规范：
  1) 1.0pt 四面全闭合黑色实线外框 + 朝内刻度线（direction='in', top=True, right=True）+ 浅灰虚线网格；
  2) 中文宋体（SimSun）+ 英文/数学 STIX LaTeX 斜体上下标（严禁裸露下划线）；
  3) 折线采用“配色 + 线型 + 空心几何 Marker”三重冗余区分；柱状图采用“黑实线描边 + 差异化斜线/网格 Hatching”，黑白打印完全可辨；
  4) 子图图注统一置于各子图正下方居中且句末带中文句号 `。`；同步输出 300 DPI `.png` 与可编辑矢量 `.pdf`。
"""
import csv
import os
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator
import numpy as np


def _setup_rc():
    plt.rcParams["font.sans-serif"] = ["SimSun", "Songti SC", "Microsoft YaHei", "SimHei"]
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["axes.linewidth"] = 1.0
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42


def _style_ax(ax, grid_axis: str = "both"):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#000000")
        sp.set_linewidth(1.0)
    ax.tick_params(direction="in", which="both", top=True, right=True, length=4.0, width=0.9, labelsize=9.5)
    if grid_axis != "none":
        ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.6, color="#BFBFBF", alpha=0.55)
    ax.set_axisbelow(True)


def read_csv(path: str) -> List[dict]:
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


# 全章统一五方案视觉映射（颜色 + 纹理 + 线型 + 标记跨图完全一致）
SCHEME_META = [
    ("B1_Serial",   "B1 传统三步串行",             "#A5A5A5", "...",  "--", "v"),
    ("B2_NetComp",  "B2 算网两维",    "#ED7D31", "\\\\\\", ":",  "^"),
    ("B3_CommCtrl", "B3 通控两维 (算力均分)",       "#8EA9DB", "xxx",  "--", "s"),
    ("B4_NoKu",     r"B4 消融无补偿 ($K_u=0$)",     "#70AD47", "+++",  "-.", "D"),
    ("Proposed_3D", r"本文 三维协同 ($K=[K_x,K_u]$)", "#2F5597", "///",  "-",  "o"),
]

LINE_COLORS = {
    "B1_Serial": "#666666",
    "B2_NetComp": "#C55A11",
    "B3_CommCtrl": "#5B6FB6",
    "B4_NoKu": "#2E8B57",
    "Proposed_3D": "#1F4E79",
}


def plot_fig3_2_capacity_and_cost(data_dir: str, out_dir: str) -> List[str]:
    """图 3-2：五方案最大可准入业务容量对比与联合目标随规模演化曲线。"""
    cap_rows = read_csv(os.path.join(data_dir, "exp1_capacity_vs_fmax.csv"))
    cost_rows = read_csv(os.path.join(data_dir, "exp2_cost_vs_loops.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.0), dpi=300)
    fig.subplots_adjust(bottom=0.23, wspace=0.24)

    # --- (a) 最大可准入回路数柱状图 ---
    ax = axes[0]
    _style_ax(ax, grid_axis="y")
    f_vals = [float(r["f_max_cores"]) for r in cap_rows]
    x = np.arange(len(f_vals))
    width = 0.155

    max_y = 0
    for idx, (skey, label, col, hatch, _ls, _mk) in enumerate(SCHEME_META):
        vals = [int(r[skey]) for r in cap_rows]
        max_y = max(max_y, max(vals))
        offset = (idx - 2.0) * width
        bars = ax.bar(
            x + offset, vals, width, label=label,
            color=col, edgecolor="#000000", linewidth=0.85, hatch=hatch, zorder=3,
        )
        ax.bar_label(bars, fmt="%d", fontsize=8.0, padding=2.5)

    ax.set_xticks(x, [rf"$F_{{\max}}={fv:.1f}$" for fv in f_vals])
    ax.set_xlabel(r"边缘服务器实时控制池总算力上限 $F_{\max}$ ($\mathrm{cores}$)", fontsize=10.5)
    ax.set_ylabel(r"搜索到的最大准入回路数 $N_{\max}$", fontsize=10.5)
    ax.set_yticks(np.arange(0, max_y+7, 2))
    ax.set_ylim(0, max_y+7)
    ax.legend(fontsize=8.0, loc="upper left", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(0.5, -0.23, r"(a) 不同算力下搜索到的准入规模（$\omega_{\mathrm{TT}}=30\%$）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    # --- (b) 联合总目标随回路数 N 变化折线图 ---
    ax = axes[1]
    _style_ax(ax, grid_axis="both")
    n_unique = sorted({int(r["n_loops"]) for r in cost_rows})

    ymax_c = 0.0
    for skey, label, _bcol, _ht, ls, mk in SCHEME_META:
        xs, ys = [], []
        for n in n_unique:
            rec = next((r for r in cost_rows if int(r["n_loops"]) == n and r["method"] == skey), None)
            if rec and int(rec["feasible"]) == 1:
                xs.append(n)
                ys.append(float(rec["obj_total"]))
        if xs:
            ymax_c = max(ymax_c, max(ys))
            lw = 2.1 if skey == "Proposed_3D" else 1.45
            ax.plot(
                xs, ys, linestyle=ls, marker=mk, ms=5.5,
                mfc="#FFFFFF" if skey != "Proposed_3D" else LINE_COLORS[skey],
                mew=1.2, lw=lw, color=LINE_COLORS[skey], label=label, zorder=4 if skey == "Proposed_3D" else 3,
            )
            if len(xs) == 1:
                ax.annotate(f"{skey[:2]} 仅 N={xs[0]} 可行", (xs[0], ys[0]),
                            xytext=(24, 50), textcoords="offset points", fontsize=8.2,
                            arrowprops=dict(arrowstyle="->", color="#444444"))
            if xs[-1] < n_unique[-1]:
                ax.scatter([xs[-1]], [ys[-1]], s=55, facecolors="none", edgecolors="#C00000", linewidths=1.2, zorder=5)

    ax.set_xticks(n_unique, [str(n) for n in n_unique])
    ax.set_xlabel(r"车间并发异构闭环控制回路数 $N$", fontsize=10.5)
    ax.set_ylabel(r"联合目标函数值 $J$", fontsize=10.5)
    ax.set_xlim(min(n_unique) - 0.6, max(n_unique) + 0.6)
    ax.set_ylim(0.0, ymax_c * 1.28 if ymax_c > 0 else 8.0)
    ax.legend(fontsize=8.2, loc="upper left", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(0.5, -0.23, r"(b) 并发回路规模增长下的联合目标函数值对比（$F_{\max}=2.6\ \mathrm{cores}$，红圈示末个可行点）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    p_png = os.path.join(out_dir, "fig3_2_capacity_and_cost.png")
    p_pdf = os.path.join(out_dir, "fig3_2_capacity_and_cost.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig3_3_cost_breakdown_and_margin(data_dir: str, out_dir: str) -> List[str]:
    """图 3-3（五方案对比 ②）：三维分项代价堆叠拆解与瓶颈回路稳态误差占容差红线比例演化。"""
    bd_rows = read_csv(os.path.join(data_dir, "exp2b_breakdown_f34.csv"))
    cost_rows = read_csv(os.path.join(data_dir, "exp2_cost_vs_loops.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.1), dpi=300)
    fig.subplots_adjust(bottom=0.25, wspace=0.24)

    # --- (a) N=6 与 N=8 (F_max=3.4) 下五方案三维分项代价堆叠柱状图 ---
    ax = axes[0]
    _style_ax(ax, grid_axis="y")
    short_names = ["B1 串行", "B2 算网", "B3 通控", "B4 无补偿", "本文协同"]
    scheme_keys = [m[0] for m in SCHEME_META]

    x_left = np.arange(5, dtype=float)
    x_right = np.arange(5, dtype=float) + 6.1
    all_x = np.concatenate([x_left, x_right])
    bar_w = 0.62

    ymax_bd = 0.0
    for grp_idx, (n_val, xs_grp) in enumerate([(6, x_left), (8, x_right)]):
        for k_i, skey in enumerate(scheme_keys):
            rec = next((r for r in bd_rows if int(r["n_loops"]) == n_val and r["method"] == skey), None)
            xpos = xs_grp[k_i]
            if rec is None or int(rec["feasible"]) == 0:
                ax.scatter([xpos], [0.22], marker="X", s=65, color="#C00000", zorder=5)
                ax.text(xpos, 0.42, "未准入", ha="center", va="bottom", fontsize=7.6,
                        color="#C00000", fontweight="bold")
                continue

            c_ctrl = float(rec["obj_ctrl"])
            c_cpu = float(rec["obj_cpu"])
            c_net = float(rec["obj_net"])
            c_tot = float(rec["obj_total"])
            ymax_bd = max(ymax_bd, c_tot)

            lbl_ctrl = r"控制误差项 $J_{\mathrm{ctrl}}$" if (grp_idx == 0 and k_i == 0) else None
            lbl_cpu = r"算力占用项 $J_{\mathrm{cpu}}$" if (grp_idx == 0 and k_i == 0) else None
            lbl_net = r"门控带宽项 $J_{\mathrm{net}}$" if (grp_idx == 0 and k_i == 0) else None

            lw_edge = 1.25 if skey == "Proposed_3D" else 0.85
            ax.bar(xpos, c_ctrl, bar_w, bottom=0.0, color="#2F5597", edgecolor="#000000",
                   linewidth=lw_edge, hatch="///", label=lbl_ctrl, zorder=3)
            ax.bar(xpos, c_cpu, bar_w, bottom=c_ctrl, color="#F4B183", edgecolor="#000000",
                   linewidth=lw_edge, hatch="...", label=lbl_cpu, zorder=3)
            ax.bar(xpos, c_net, bar_w, bottom=c_ctrl + c_cpu, color="#A9D18E", edgecolor="#000000",
                   linewidth=lw_edge, hatch="\\\\\\", label=lbl_net, zorder=3)

            ax.text(xpos, c_tot + 0.08, f"{c_tot:.2f}", ha="center", va="bottom",
                    fontsize=7.9, fontweight="bold" if skey == "Proposed_3D" else "normal",
                    color="#1F4E79" if skey == "Proposed_3D" else "#000000")

    ax.axvline(5.05, color="#808080", linestyle=":", lw=1.2, zorder=2)
    top_lim = max(ymax_bd * 1.46, 5.35)
    ax.text(2.0, top_lim * 0.82, r"中载共同基准 ($N=6$)", ha="center", va="center",
            fontsize=9.2, fontweight="bold", color="#333333",
            bbox=dict(boxstyle="square,pad=0.22", facecolor="#F8F9FA", edgecolor="#BFBFBF", lw=0.7))
    ax.text(8.1, top_lim * 0.82, r"高负载 ($N=8$)", ha="center", va="center",
            fontsize=9.2, fontweight="bold", color="#333333",
            bbox=dict(boxstyle="square,pad=0.22", facecolor="#F8F9FA", edgecolor="#BFBFBF", lw=0.7))

    ax.set_xticks(all_x, short_names + short_names, rotation=28, ha="right", fontsize=8.4)
    ax.set_xlim(-0.75, 10.85)
    ax.set_ylim(0.0, top_lim)
    ax.set_ylabel(r"目标函数分项与总值 $J$", fontsize=10.5)
    ax.legend(fontsize=8.2, loc="upper left", ncol=3, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(0.5, -0.26, r"(a) 中载与高负载下五方案的目标函数分项堆叠拆解（$F_{\max}=3.4\ \mathrm{cores}$）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    # --- (b) 随回路数 N 增长五方案瓶颈（最差）回路稳态误差占容差红线百分比演化 ---
    ax = axes[1]
    _style_ax(ax, grid_axis="both")
    n_unique = sorted({int(r["n_loops"]) for r in cost_rows})

    ax.axhspan(100.0, 122.0, facecolor="#FADBD8", alpha=0.38, zorder=1)
    red_line = ax.axhline(100.0, color="#C00000", linestyle="-.", lw=1.6, zorder=4,
                          label=r"应用确定性容差红线 ($100\%$)")
    ax.text(max(n_unique) + 0.35, 103.5, "超出容差 (>100%)", ha="right", va="bottom",
            fontsize=8.2, color="#C00000", fontweight="bold")

    for skey, label, _bcol, _ht, ls, mk in SCHEME_META:
        xs, ys = [], []
        for n in n_unique:
            rec = next((r for r in cost_rows if int(r["n_loops"]) == n and r["method"] == skey), None)
            if rec and int(rec["feasible"]) == 1 and rec.get("worst_tol_pct", "") != "":
                xs.append(n)
                ys.append(float(rec["worst_tol_pct"]))
        if xs:
            lw = 2.1 if skey == "Proposed_3D" else 1.45
            ax.plot(
                xs, ys, linestyle=ls, marker=mk, ms=5.5,
                mfc="#FFFFFF" if skey != "Proposed_3D" else LINE_COLORS[skey],
                mew=1.2, lw=lw, color=LINE_COLORS[skey], label=label, zorder=4 if skey == "Proposed_3D" else 3,
            )
            if xs[-1] < n_unique[-1]:
                ax.scatter([xs[-1]], [ys[-1]], s=55, facecolors="none", edgecolors="#C00000", linewidths=1.2, zorder=5)

    ax.set_xticks(n_unique, [str(n) for n in n_unique])
    ax.set_xlim(min(n_unique) - 0.6, max(n_unique) + 0.6)
    ax.set_ylim(30.0, 120.0)
    ax.set_xlabel(r"车间并发异构闭环控制回路数 $N$", fontsize=10.5)
    ax.set_ylabel(r"瓶颈回路稳态误差占容差红线比 $\max_i (3\sigma_i/\epsilon_i^{\mathrm{tol}})$ ($\%$)", fontsize=10.2)
    ax.legend(fontsize=7.9, loc="lower right", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(0.5, -0.26, r"(b) 并发规模增长下五方案瓶颈回路误差占容差红线比演化（$F_{\max}=2.6\ \mathrm{cores}$）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    p_png = os.path.join(out_dir, "fig3_3_cost_breakdown_and_margin.png")
    p_pdf = os.path.join(out_dir, "fig3_3_cost_breakdown_and_margin.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig3_4_multischeme_closed_loop_aod(data_dir: str, out_dir: str) -> List[str]:
    """图 3-4（五方案对比 ③）：微秒级 802.1Qbv + 连续物理伺服闭环仿真下五方案仿真位置误差对比与时域响应波形。"""
    msim_rows = read_csv(os.path.join(data_dir, "exp4_multischeme_sim_N8.csv"))
    if len(msim_rows) != len(SCHEME_META) or any(int(r["n_seeds"]) != 10 for r in msim_rows):
        raise ValueError("Exp 4A requires all five groups and ten seeds each")
    wf_rows = read_csv(os.path.join(data_dir, "exp4_waveforms_L02.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.9, 5.1), dpi=300)
    fig.subplots_adjust(bottom=0.24, wspace=0.26)

    # --- (a) 五方案在三类异构设备及全车间最差瓶颈回路上的闭环仿真 3σ / 容差红线 (%) 正面对比 ---
    ax = axes[0]
    _style_ax(ax, grid_axis="y")

    categories = [
        ("servo_max_pct",   "高精直线伺服\n(容差 20 μm)"),
        ("robot_max_pct",   "协作机械臂\n(容差 32 μm)"),
        ("guide_max_pct",   "柔性导引轴\n(容差 75 μm)"),
        ("overall_worst_pct", "全车间最差\n回路"),
    ]
    x = np.arange(len(categories), dtype=float)
    width = 0.155
    cap_display = 106.0

    ax.axhspan(100.0, 176.0, facecolor="#FADBD8", alpha=0.34, zorder=1)
    ax.axhline(100.0, color="#C00000", linestyle="-.", lw=1.6, zorder=4,
               label=r"工艺容差红线 $\epsilon_i^{\mathrm{tol}}\ (100\%)$")

    for idx, (skey, label, col, hatch, _ls, _mk) in enumerate(SCHEME_META):
        rec = next((r for r in msim_rows if r["method"] == skey), None)
        if rec is None:
            continue
        raw_vals = [float(rec[col_key]) for col_key, _ in categories]
        deviations = [float(rec[k+"_sd"]) for k, _ in categories]
        if not int(rec["aod_admitted"]):
            label = "B1 传统三步串行（仅排 TSN）"
        draw_vals = [min(v, cap_display) for v in raw_vals]
        offset = (idx - 2.0) * width
        bars = ax.bar(
            x + offset, draw_vals, width, label=label,
            color=col, edgecolor="#C00000" if any(v > 100.0 for v in raw_vals) and skey == "B1_Serial" else "#000000",
            linewidth=0.9, hatch=hatch, zorder=3,
        )
        for b_i, (bar, rv) in enumerate(zip(bars, raw_vals)):
            bx = bar.get_x() + bar.get_width() / 2.0
            sd = deviations[b_i]
            if rv > cap_display:
                # 仅截断显示高度，超量程数量级在断柱正上方紧凑标出。
                for y in (87, 93):
                    xx = [bx - width * 0.54, bx + width * 0.54]
                    ax.plot(xx, [y - 2, y + 2], color="white", lw=3.4, zorder=6)
                    ax.plot(xx, [y - 2, y + 2], color="black", lw=0.9, zorder=7)
                exponent = int(np.floor(np.log10(rv)))
                txt = rf"${rv/10**exponent:.1f}\times10^{{{exponent}}}$"
                ax.text(bx, cap_display + 1.8, txt, ha="center", va="bottom",
                        fontsize=6.8, color="#912310", fontweight="bold")
            else:
                ax.errorbar(bx, rv, yerr=sd, capsize=2.4, capthick=0.95, color="black", lw=0.95, zorder=6)
                ax.text(bx, rv + sd + 1.8, f"{rv:.1f}", ha="center", va="bottom", fontsize=6.8,
                        fontweight="bold" if skey == "Proposed_3D" else "normal",
                        color="#1F4E79" if skey == "Proposed_3D" else "#000000")
    ax.set_xticks(x, [c[1] for c in categories], fontsize=9.2)
    ax.set_ylim(0, 174)
    ax.set_yticks(range(0, 101, 20))
    ax.set_xlim(-0.57, 3.55)
    ax.set_ylabel(r"类内或全网最差回路的容差占比（%）", fontsize=10.2)
    ax.legend(fontsize=7.8, loc="upper left", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(0.5, -0.24, r"(a) 五方案闭环仿真（10 个种子，均值 ± 样本标准差，断柱标原值）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    # --- (b) 时域物理位置误差波形对比 ---
    ax = axes[1]
    _style_ax(ax, grid_axis="both")
    ts = np.array([float(r["t_ms"]) for r in wf_rows])
    y_ok = np.array([float(r["pos_proposed_um"]) for r in wf_rows])
    y_mm = np.array([float(r["pos_fixed_half_budget_um"]) for r in wf_rows])
    y_ng = np.array([float(r["pos_no_guard_band_um"]) for r in wf_rows])

    def _clip_at_trip(t_arr, y_arr, trip_um=82.0):
        over = np.where(np.abs(y_arr) >= trip_um)[0]
        if len(over) == 0:
            return t_arr, y_arr, None
        k_stop = int(over[0])
        return t_arr[: k_stop + 1], y_arr[: k_stop + 1], (t_arr[k_stop], y_arr[k_stop])

    t_mm, ym_c, trip_mm = _clip_at_trip(ts, y_mm, 82.0)
    t_ng, yn_c, trip_ng = _clip_at_trip(ts, y_ng, 82.0)

    ax.plot(t_mm, ym_c, linestyle=":", lw=1.65, color="#C00000",
            label=r"固定增益对照：同门控表 + 预设增益 $K(0.45T)$", zorder=3)
    if trip_mm is not None:
        ax.scatter([trip_mm[0]], [trip_mm[1]], marker="X", s=65, color="#C00000", zorder=5)


    ax.plot(t_ng, yn_c, linestyle="--", lw=1.55, color="#C55A11",
            label="无保护带对照：关闭 802.1Qbv 门控保护", zorder=3)
    if trip_ng is not None:
        ax.scatter([trip_ng[0]], [trip_ng[1]], marker="X", s=65, color="#C55A11", zorder=5)


    ax.plot(ts, y_ok, linestyle="-", lw=2.05, color="#1F4E79",
            label=r"本文方案：802.1Qbv 门控保护 + 匹配增益 $K^*$", zorder=4)

    ax.axhline(32.0, color="#333333", linestyle="-.", lw=1.1)
    ax.axhline(-32.0, color="#333333", linestyle="-.", lw=1.1,
               label=r"应用确定性容差包络 $\pm\epsilon_i^{\mathrm{tol}}=\pm 32\ \mu\mathrm{m}$")
    ax.set_xlim(0.0, 45.0)
    ax.set_ylim(-102.0, 116.0)
    ax.set_xlabel(r"连续物理运行时间 $t$ ($\mathrm{ms}$)", fontsize=10.5)
    ax.set_ylabel(r"物理位置跟踪误差 $x_{1,i}(t)$ ($\mu\mathrm{m}$)", fontsize=10.5)
    ax.legend(fontsize=7.8, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(0.5, -0.24, r"(b) L02 单次扰动响应（× 表示首次达到绘图截断阈值 82 μm）。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    p_png = os.path.join(out_dir, "fig3_4_multischeme_closed_loop_aod.png")
    p_pdf = os.path.join(out_dir, "fig3_4_multischeme_closed_loop_aod.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig3_5_admm_convergence_and_gap(data_dir: str, out_dir: str) -> List[str]:
    """图 3-5：双共识 ADMM 亚微秒级收敛轨迹与32 段集中式近似基准对比。"""
    trace_rows = read_csv(os.path.join(data_dir, "exp3_admm_trace.csv"))
    bench_rows = [r for r in read_csv(os.path.join(data_dir, "exp3_admm_vs_global.csv"))
                  if int(r["n_loops"]) in (4, 6, 8)]
    if len(bench_rows) != 3 or any(int(r["n_pwl_segs"]) != 32 for r in bench_rows):
        raise ValueError("Exp 3 missing 32-segment comparison")

    fig, axes = plt.subplots(1, 2, figsize=(13.4, 4.9), dpi=300)
    fig.subplots_adjust(bottom=0.23, wspace=0.25)

    # --- (a) ADMM 时延共识原始残差收敛曲线 (单位 ms，对数纵轴 10^0 -> 10^-4 ms) ---
    ax = axes[0]
    _style_ax(ax, grid_axis="both")
    case_styles = [
        ("N=4 (F_max=3.2)",  r"$N=4,\ F_{\max}=3.2\ \mathrm{cores}$",  "#C55A11", "--", "s"),
        ("N=6 (F_max=3.2)",  r"$N=6,\ F_{\max}=3.2\ \mathrm{cores}$",  "#2E8B57", "-.", "^"),
        ("N=8 (F_max=3.2)",  r"$N=8,\ F_{\max}=3.2\ \mathrm{cores}$",  "#1F4E79", "-",  "o"),
    ]
    max_it = 1
    for ctag, clab, col, ls, mk in case_styles:
        sub = [r for r in trace_rows if r["case_tag"] == ctag]
        if not sub:
            continue
        its = [int(r["iter"]) for r in sub]
        res_ms = [max(float(r["res_tau_ms"]), 3e-5) if r["res_tau_ms"] else np.nan for r in sub]
        max_it = max(max_it, max(its))
        ax.semilogy(
            its, res_ms, linestyle=ls, marker=mk, ms=5.2, mfc="#FFFFFF",
            mew=1.2, lw=1.8, color=col, label=clab,
        )

    ax.axhline(1e-3, color="#C00000", linestyle=":", lw=1.4,
               label=r"收敛判据 $\varepsilon_{\tau}=10^{-3}\ \mathrm{ms}\ (1\ \mu\mathrm{s})$")
    ax.set_xticks(range(1, max_it + 1))
    ax.set_ylim(1.6e-5, 1.5)
    ax.text(.025, .045, r"低于 $3\times10^{-5}$ ms 的残差按该值显示",
            fontsize=8.4, transform=ax.transAxes, bbox=dict(fc="white", ec="none"))
    ax.yaxis.set_major_locator(FixedLocator([1e0, 1e-1, 1e-2, 1e-3, 1e-4]))
    ax.yaxis.set_major_formatter(FixedFormatter([r"$10^{0}$", r"$10^{-1}$", r"$10^{-2}$", r"$10^{-3}$", r"$10^{-4}$"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xlabel(r"双共识 ADMM 交替迭代轮次 $\ell$", fontsize=10.5)
    ax.set_ylabel(r"最大时延共识残差 $\max_i |\tau_i - \vartheta_i|$ ($\mathrm{ms}$)", fontsize=10.5)
    ax.legend(fontsize=8.2, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(0.5, -0.23, "(a) 不同回路规模下双共识 ADMM 时延一致性残差收敛曲线。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    # --- (b) 集中式参照（32 段） vs 本文 CUC–CNC 双共识 ADMM ---
    ax = axes[1]
    _style_ax(ax, grid_axis="y")
    ns = [int(r["n_loops"]) for r in bench_rows]
    g_objs = [float(r["obj_global"]) for r in bench_rows]
    a_objs = [float(r["obj_admm"]) for r in bench_rows]
    gaps = [float(r["gap_pct"]) for r in bench_rows]

    x = np.arange(len(ns))
    w = 0.29
    b1 = ax.bar(x - w / 2, g_objs, w, label="32 段分段线性集中式基准",
                color="#D9534F", edgecolor="#000000", linewidth=0.9, hatch="\\\\\\", zorder=3)
    b2 = ax.bar(x + w / 2, a_objs, w, label="本文 CUC–CNC 双共识 ADMM（分布式解耦）",
                color="#2F5597", edgecolor="#000000", linewidth=0.9, hatch="///", zorder=3)
    ax.bar_label(b1, fmt="%.3f", fontsize=8.2, padding=3.0)
    ax.bar_label(b2, fmt="%.3f", fontsize=8.2, padding=3.0)

    for k_i in range(len(ns)):
        top_y = max(g_objs[k_i], a_objs[k_i])
        gap_txt = r"差距 $< +0.01\%$" if (0.0 <= gaps[k_i] < 0.01) else rf"差距 ${gaps[k_i]:+.2f}\%$"
        ax.text(x[k_i], top_y + 0.19, gap_txt,
                ha="center", va="bottom", fontsize=8.5, color="#1F4E79")

    ax.set_xticks(x, [rf"$N={n}$" for n in ns])
    ax.set_xlabel("小规模测试集并发回路数", fontsize=10.5)
    ax.set_ylabel(r"联合目标函数值 $J$", fontsize=10.5)
    ax.set_ylim(0.0, max(max(g_objs), max(a_objs)) * 1.34)
    ax.legend(fontsize=8.3, loc="upper left", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(0.5, -0.23, "(b) 本文双共识分解算法与 32 段分段线性集中式基准对比。",
            transform=ax.transAxes, ha="center", va="top", fontsize=10.5)

    p_png = os.path.join(out_dir, "fig3_5_admm_convergence_and_gap.png")
    p_pdf = os.path.join(out_dir, "fig3_5_admm_convergence_and_gap.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig3_6_resource_and_gcl(data_dir: str, out_dir: str) -> List[str]:
    """
    图 3-6：三类异构设备分组的跨维资源倾斜对比（左）+ 500μs 局部放大门控无冲突特写（右上）+ 连续 6 拍门控互补消抖仿真条带（右下）。
    """
    alloc_path_n8 = os.path.join(data_dir, "exp4_loop_alloc_N8.csv")
    alloc_rows = read_csv(alloc_path_n8)
    gcl_path_n8 = os.path.join(data_dir, "exp4_gcl_windows_N8.csv")
    gcl_rows = read_csv(gcl_path_n8)
    jitter_us = float(read_csv(os.path.join(data_dir, "exp4_closed_loop_sim_N8.csv"))[0]["tau_jitter_us"])
    dj_rows = read_csv(os.path.join(data_dir, "exp4_dejitter_L01.csv"))

    fig = plt.figure(figsize=(14.2, 5.4), dpi=300)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.05], height_ratios=[0.95, 1.15], wspace=0.30, hspace=0.46, bottom=0.19)

    # --- 左大图 (a): 按【高精伺服组 | 协作机械臂组 | 柔性导引轴组】归类排序展示“削慢济快”三阶梯 ---
    ax_a = fig.add_subplot(gs[:, 0])
    _style_ax(ax_a, grid_axis="y")

    class_order = {"SERVO_FAST": 0, "ROBOT_MED": 1, "GUIDE_SLOW": 2}
    sorted_alloc = sorted(alloc_rows, key=lambda r: (class_order[r["plant_class"]], int(r["loop_id"])))

    cls_style = {
        "SERVO_FAST": ("高精直线伺服轴（快响应 / 20 μm）", "#2F5597", "///"),
        "ROBOT_MED":  ("协作机械臂关节（中惯量 / 32 μm）", "#70AD47", "+++"),
        "GUIDE_SLOW": ("柔性导引传送轴（大惯量 / 75 μm）", "#ED7D31", "\\\\\\"),
    }
    x = np.arange(len(sorted_alloc))
    f_vals = [float(r["f_cores"]) for r in sorted_alloc]
    t_vals = [int(float(r["T_ms"])) for r in sorted_alloc]

    f_equal = float(sorted_alloc[0]["f_max_cores"]) / len(sorted_alloc)
    for idx, r in enumerate(sorted_alloc):
        _, col, ht = cls_style[r["plant_class"]]
        ax_a.bar(idx, f_vals[idx], 0.58, color=col, edgecolor="#000000", linewidth=0.85, hatch=ht, zorder=3)
        ax_a.text(
            idx, max(f_vals[idx] + 0.012, f_equal + .028) if f_vals[idx] > f_equal-.10 else f_vals[idx]+.012, f"T={t_vals[idx]}ms\n({f_vals[idx]:.2f})",
            ha="center", va="bottom", fontsize=7.6, color="#000000",
            bbox=dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
            zorder=5,
        )

    n_servo = sum(1 for r in sorted_alloc if r["plant_class"] == "SERVO_FAST")
    n_robot = sum(1 for r in sorted_alloc if r["plant_class"] == "ROBOT_MED")
    ax_a.axvline(n_servo - 0.5, color="#808080", linestyle=":", lw=1.1, zorder=2)
    ax_a.axvline(n_servo + n_robot - 0.5, color="#808080", linestyle=":", lw=1.1, zorder=2)

    eq_line = ax_a.axhline(
        f_equal, color="#C00000", linestyle="--", lw=1.5, zorder=4,
        label=rf"均分参照 ($F_{{\max}}/N={f_equal:.2f}\ \mathrm{{core}}$)",
    )

    legend_handles = [
        Patch(facecolor=col, edgecolor="#000000", hatch=ht, label=lab)
        for lab, col, ht in cls_style.values()
    ] + [eq_line]
    ax_a.set_xticks(x, [f"L{int(r['loop_id']):02d}" for r in sorted_alloc], fontsize=9.0)
    ax_a.set_xlabel("按三类异构物理设备分组排列的回路编号（柱顶为选定周期与核数）", fontsize=10.3)
    ax_a.set_ylabel(r"边缘服务器分配算力配额 $f_i^*$ ($\mathrm{core}$)", fontsize=10.5)
    ax_a.set_ylim(0.0, max(f_vals) * 1.48)
    ax_a.legend(handles=legend_handles, fontsize=8.0, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax_a.text(0.5, -0.19, "(a) 三类异构设备分组下的“削慢济快”算力倾斜与谐波周期分层效果。",
              transform=ax_a.transAxes, ha="center", va="top", fontsize=10.5)

    # --- 右上子图 (b1): [0, 500 μs] 单个基础子周期局部放大特写 ---
    ax_b1 = fig.add_subplot(gs[0, 1])
    _style_ax(ax_b1, grid_axis="x")
    link_tracks = [("SW4->SW5", 1.0), ("SW5->SW4", 0.0)]
    for lid, y_pos in link_tracks:
        sub_w = [r for r in gcl_rows if r["link_id"] == lid and float(r["start_ms"]) < 0.50]
        for r in sub_w:
            st_us = float(r["start_ms"]) * 1000.0
            ed_us = min(float(r["end_ms"]), 0.50) * 1000.0
            dur_us = ed_us - st_us
            if r["tag"] == "BE_WIN":
                ax_b1.broken_barh([(st_us, dur_us)], (y_pos - 0.30, 0.60),
                                  facecolors="#EFEFEF", edgecolors="#888888", linewidth=0.8, hatch="...", zorder=2)
                if dur_us >= 200.0:
                    ax_b1.text(st_us + dur_us / 2.0, y_pos, "70% 非实时背景流保护窗 (Q0开/Q7关)",
                               ha="center", va="center", fontsize=7.6, color="#444444",
                               bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none", alpha=0.82))
            else:
                _, col, hatch = cls_style[r["plant_class"]]
                ax_b1.broken_barh([(st_us, dur_us)], (y_pos - 0.33, 0.66),
                                  facecolors=col, hatch=hatch, edgecolors="#000000", linewidth=0.85, zorder=3)

    gcl_handles = [
        *[Patch(facecolor=c, edgecolor="black", hatch=h, label=label)
          for (_, c, h), label in zip(cls_style.values(), ("伺服门控窗", "机械臂门控窗", "导引轴门控窗"))],
        Patch(facecolor="#EFEFEF", edgecolor="#888888", hatch="...", label="70% 背景流保护窗"),
    ]
    ax_b1.set_yticks([0.0, 1.0], ["SW5→SW4\n(下行链路)", "SW4→SW5\n(上行链路)"], fontsize=8.8)
    ax_b1.set_xlim(0.0, 500.0)
    ax_b1.set_ylim(-0.56, 2.14)
    ax_b1.set_xlabel(r"瓶颈链路局部放大时间窗 $t \in [0, 500]\ \mu\mathrm{s}$（控制帧窗口零重叠）", fontsize=9.6)
    ax_b1.legend(handles=gcl_handles, fontsize=7.4, loc="upper center", ncol=4, frameon=True, edgecolor="#BFBFBF", fancybox=False)

    # --- 右下子图 (b2): 连续 6 个周期端到端微秒时序拆解条带 ---
    ax_b2 = fig.add_subplot(gs[1, 1])
    _style_ax(ax_b2, grid_axis="x")
    picked = dj_rows[1:7]
    n_cyc = len(picked)

    tau_const_us = float(picked[0]["total_tau_us"])
    gate_const_us = float(picked[0]["rel_gate_tx_us"])

    for row_i, r in enumerate(picked):
        up_us = float(r["up_plus_vm_us"])
        ex_us = float(r["exec_dur_us"])
        hd_us = float(r["hold_wait_us"])
        dn_us = float(r["dn_plus_act_us"])
        yb = (n_cyc - 1 - row_i) - 0.31
        yh = 0.62

        ax_b2.broken_barh([(0.0, up_us)], (yb, yh), facecolors="#9DC3E6", edgecolors="#000000", lw=0.75, zorder=3)
        ax_b2.broken_barh([(up_us, ex_us)], (yb, yh), facecolors="#F4B183", edgecolors="#000000", lw=0.75, hatch="///", zorder=3)
        ax_b2.broken_barh([(up_us + ex_us, hd_us)], (yb, yh), facecolors="#FFF2CC", edgecolors="#7F6000", lw=0.8, linestyle="--", zorder=3)
        ax_b2.broken_barh([(up_us + ex_us + hd_us, dn_us)], (yb, yh), facecolors="#2F5597", edgecolors="#000000", lw=0.75, zorder=3)

    ax_b2.axvline(gate_const_us, ymax=.81, color="#7F6000", linestyle=":", lw=1.3, zorder=4)
    ax_b2.axvline(tau_const_us, ymax=.81, color="#C00000", linestyle="-", lw=2.0, zorder=5)
    ax_b2.text(tau_const_us + 14.0, (n_cyc - 1) * 0.5,
               "执行生效时刻对齐\n" + rf"$\tau_1^*={tau_const_us:.1f}\ \mu\mathrm{{s}}$" + "\n" + f"(抖动 {jitter_us:.2f} μs)",
               va="center", ha="left", fontsize=7.9, color="#C00000", fontweight="bold")

    seg_handles = [
        Patch(facecolor="#9DC3E6", edgecolor="#000000", label="①采样+上行"),
        Patch(facecolor="#F4B183", edgecolor="#000000", hatch="///", label="②边缘计算(随机快慢)"),
        Patch(facecolor="#FFF2CC", edgecolor="#7F6000", linestyle="--", label="③门控等待(互补补齐)"),
        Patch(facecolor="#2F5597", edgecolor="#000000", label="④下行+生效"),
    ]
    ax_b2.set_yticks(np.arange(n_cyc), [f"第 {int(picked[n_cyc - 1 - k]['cycle_k'])} 拍" for k in range(n_cyc)], fontsize=8.6)
    ax_b2.set_xlim(0.0, tau_const_us * 1.39)
    ax_b2.set_ylim(-0.65, n_cyc + 0.55)
    ax_b2.set_xlabel(r"单周期内相对当拍采样起点的时间进程 ($\mu\mathrm{s}$)", fontsize=9.8)
    ax_b2.legend(handles=seg_handles, fontsize=7.3, loc="upper center", ncol=4, frameon=True, edgecolor="#BFBFBF", fancybox=False)
    ax_b2.text(0.5, -0.37, "(b) 干线门控窗（上）与 L01 连续六拍的计算及等待时间（下）。",
               transform=ax_b2.transAxes, ha="center", va="top", fontsize=10.3)

    p_png = os.path.join(out_dir, "fig3_6_resource_allocation_and_gcl.png")
    p_pdf = os.path.join(out_dir, "fig3_6_resource_allocation_and_gcl.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def render_all_figures(data_dir: str, out_dir: str) -> List[str]:
    from .plot_fig3_1 import plot_fig3_1_timing_and_admm
    _setup_rc()
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    paths += plot_fig3_1_timing_and_admm(out_dir)
    paths += plot_fig3_2_capacity_and_cost(data_dir, out_dir)
    paths += plot_fig3_3_cost_breakdown_and_margin(data_dir, out_dir)
    paths += plot_fig3_4_multischeme_closed_loop_aod(data_dir, out_dir)
    paths += plot_fig3_5_admm_convergence_and_gap(data_dir, out_dir)
    paths += plot_fig3_6_resource_and_gcl(data_dir, out_dir)
    return paths


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    out = os.path.join(root, "figures", "point1")
    render_all_figures(os.path.join(out, "data"), out)
