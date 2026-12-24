# -*- coding: utf-8 -*-
"""Generate A4-readable (2-top + 1-bottom) Fig 5-1 pre-experiment chart for the Word Opening Report.
Canvas width = 8.2 in -> inserted at 15.4 cm (6.06 in) -> 0.74x scale -> printed fonts 7.5~9.0 pt!
"""
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import point1_step2_verify_model as m


def style_ax(ax, grid_axis="both"):
    ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.65, color="#C8C8C8", alpha=0.85, zorder=0)
    ax.tick_params(direction="in", top=True, right=True, length=4.5, width=0.95, labelsize=10.5)
    for sp in ax.spines.values():
        sp.set_linewidth(1.05)
        sp.set_color("#000000")


def build_a4_fig51():
    res, env = m.value_surfaces()
    tm_rows = m.theta_max_table()

    plt.rcParams.update({
        "font.family": "serif",
        "font.serif": ["SimSun", "Songti SC", "LiSong Pro", "STFangsong", "NSimSun", "Times New Roman", "DejaVu Serif"],
        "mathtext.fontset": "stix",
        "axes.unicode_minus": False,
        "axes.linewidth": 1.05,
        "xtick.direction": "in",
        "ytick.direction": "in",
    })

    nan = lambda J: np.where(np.isfinite(J), np.sqrt(np.where(np.isfinite(J), J, 1.0)), np.nan)
    colors = {1.0: "#1F4E79", 2.0: "#2E75B6", 4.0: "#C55A11"}
    markers = {1.0: "o", 2.0: "s", 4.0: "^"}

    fig = plt.figure(figsize=(8.6, 6.7), dpi=300)
    ax_a = fig.add_axes([0.09, 0.57, 0.36, 0.39])
    ax_b = fig.add_axes([0.60, 0.57, 0.36, 0.39])
    ax_c = fig.add_axes([0.23, 0.08, 0.56, 0.35])

    # --- (a) 最优控制误差曲线 ---
    style_ax(ax_a)
    for T, r in res.items():
        mk = markers[T]
        ax_a.plot(
            r["tau"], nan(r["retuned"]), linestyle="-", marker=mk, markevery=2,
            ms=4.6, mfc="#FFFFFF", mew=1.15, lw=1.75, color=colors[T],
            label=rf"$T={T:.0f}$ ms 重整定"
        )
        ax_a.plot(
            r["tau"], nan(r["static"]), linestyle="--", lw=1.45, color=colors[T],
            label=rf"$T={T:.0f}$ ms $K_u=0$"
        )
        ax_a.plot(
            r["tau"], nan(r["fixed0"]), linestyle=":", lw=1.9, color=colors[T],
            label=rf"$T={T:.0f}$ ms 固定增益"
        )
    ax_a.axhline(m.STD_MAX, color="#C00000", lw=1.35, linestyle="-.")
    ax_a.text(1.68, m.STD_MAX - 2.4, r"阈值 $3\sigma \leq 20\,\mu\mathrm{m}$", color="#C00000", fontsize=9.8, fontweight="bold")
    ax_a.set_xlabel(r"闭环总时延 $\tau$ (ms)", fontsize=11.2)
    ax_a.set_ylabel(r"稳态误差标准差 $\sqrt{J}$ ($\mu\mathrm{m}$)", fontsize=11.2)
    ax_a.set_xlim(-0.06, 4.06)
    ax_a.set_ylim(0, 38.0)
    ax_a.legend(
        fontsize=8.2, ncol=2, loc="upper left", frameon=True,
        edgecolor="#BFBFBF", fancybox=False, framealpha=0.95,
        columnspacing=0.65, handlelength=1.65, labelspacing=0.25, borderpad=0.35
    )
    ax_a.text(0.5, -0.25, "(a) 不同周期下的最优控制误差曲线。", transform=ax_a.transAxes,
              ha="center", va="top", fontsize=11.2)

    # --- (b) 固定增益失配 vs 重整定下包络 ---
    style_ax(ax_b)
    ax_b.plot(
        env["tau"], nan(env["retuned"]), "-", lw=2.5, color="#1F4E79",
        label=r"重整定下包络 $J^*(T,\tau)$"
    )
    mismatch_styles = [
        ("#D95F02", "--", "^"),
        ("#2CA02C", "-.", "s"),
        ("#7570B3", ":", "o"),
    ]
    for fr, (c, ls, mk) in zip(env["fixed"], mismatch_styles):
        ax_b.plot(
            env["tau"], nan(env["fixed"][fr]), linestyle=ls, marker=mk, markevery=6,
            ms=4.4, mfc="#FFFFFF", mew=1.1, lw=1.6, color=c,
            label=rf"固定增益（$\bar{{\tau}}={fr:.2f}T$）"
        )
        ax_b.axvline(fr * 2.0, color=c, lw=0.85, linestyle=":", alpha=0.65)
    ax_b.axhline(m.STD_MAX, color="#C00000", lw=1.35, linestyle="-.")
    ax_b.text(0.95, m.STD_MAX - 2.1, r"阈值 $3\sigma \leq 20\,\mu\mathrm{m}$", color="#C00000", fontsize=9.8, fontweight="bold")
    ax_b.set_xlabel(r"闭环总时延 $\tau$ (ms)", fontsize=11.2)
    ax_b.set_ylabel(r"稳态误差标准差 $\sqrt{J}$ ($\mu\mathrm{m}$)", fontsize=11.2)
    ax_b.set_xlim(-0.03, 2.03)
    ax_b.set_ylim(0, 25.5)
    ax_b.legend(
        fontsize=8.8, loc="upper left", frameon=True,
        edgecolor="#BFBFBF", fancybox=False, framealpha=0.95,
        handlelength=1.8, labelspacing=0.28, borderpad=0.35
    )
    ax_b.text(0.5, -0.25, r"(b) 固定增益失配与下包络对比（$T=2$ ms）。", transform=ax_b.transAxes,
              ha="center", va="top", fontsize=11.2)

    # --- (c) 最大可容忍时延柱状图 ---
    style_ax(ax_c, grid_axis="y")
    keys = [
        ("retuned", r"本文联合重整定 $K=[K_x, K_u]$", "#4472C4", "///"),
        ("static", r"无补偿静态反馈 $K_u=0$", "#70AD47", "+++"),
        ("fixed0", r"串行固定零时延增益", "#ED7D31", "\\\\\\"),
    ]
    x = np.arange(len(res))
    tm = {k: [tm_rows[T][i] for T in res] for i, (k, _, _, _) in enumerate(keys)}
    width = 0.25
    for i, (k, lab, col, ht) in enumerate(keys):
        bars = ax_c.bar(
            x + (i - 1) * width, tm[k], width, label=lab,
            color=col, edgecolor="#000000", linewidth=0.95, hatch=ht, zorder=3
        )
        ax_c.bar_label(bars, fmt="%.2f", fontsize=9.2, padding=3.5)
    ax_c.set_xticks(x, [rf"$T={T:.0f}$ ms" for T in res])
    ax_c.set_xlabel("候选谐波控制周期", fontsize=11.2)
    ax_c.set_ylabel(r"最大可容忍时延 $\vartheta^{\max}$ (ms)", fontsize=11.2)
    ax_c.set_ylim(0, 1.18)
    ax_c.legend(
        fontsize=9.0, loc="upper right", frameon=True,
        edgecolor="#BFBFBF", fancybox=False, framealpha=0.95,
        handlelength=1.7, labelspacing=0.28, borderpad=0.35
    )
    ax_c.text(0.5, -0.26, "(c) 满足应用确定性要求的最大可容忍时延对比。", transform=ax_c.transAxes,
              ha="center", va="top", fontsize=11.2)

    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    out = os.path.join(root, "figures", "report", "docx_fig_5_1_preexp.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print(f"Saved A4-readable Fig 5-1: {out}")


if __name__ == "__main__":
    build_a4_fig51()
