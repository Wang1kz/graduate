# -*- coding: utf-8 -*-
"""
IEEE Transactions Result Figures 2-6 (RESULT, Input-to-Pixel Traceable):
  Reads verified experimental CSV datasets read-only from `figures/point1/data/*.csv`
  and renders English IEEE double-column publication figures (.pdf + 300 DPI .png)
  exclusively into `papers/point1_ieee/figures/`, logging execution provenance and
  SHA-256 checksums to `papers/point1_ieee/evidence/ieee_figures.log`.

  - Fig. 2 (`fig2_capacity_and_cost`)        : Admission capacity vs. F_max & joint cost vs. N
  - Fig. 3 (`fig3_cost_breakdown_and_margin`): 3D cost breakdown & bottleneck tolerance ratio vs. N
  - Fig. 4 (`fig4_closed_loop_aod`)          : 10-seed packet-level 802.1Qbv + continuous servo 3-sigma & L02 waveform
  - Fig. 5 (`fig5_admm_convergence_and_gap`) : Dual-consensus ADMM residual trajectories & 32-segment PWL comparison
  - Fig. 6 (`fig6_resource_and_gcl`)         : Asymmetric CPU tilting, 500 us trunk GCL windows & 6-cycle gate de-jittering

Never modifies `figures/point1/` or `docs/point1/`.
"""
import csv
import datetime as dt
import hashlib
import os
import platform
import sys
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator
import numpy as np

from plot_ieee_fig1 import plot_fig1_timing_and_admm_en


def _setup_ieee_rc():
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"]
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
    ax.tick_params(direction="in", which="both", top=True, right=True, length=4.0, width=0.9, labelsize=9.3)
    if grid_axis != "none":
        ax.grid(True, axis=grid_axis, linestyle="--", linewidth=0.6, color="#BFBFBF", alpha=0.55)
    ax.set_axisbelow(True)


def read_csv(path: str) -> List[dict]:
    with open(path, "r", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


SCHEME_META = [
    ("B1_Serial",   "B1: 3-Step Sequential",              "#A5A5A5", "...",   "--", "v"),
    ("B2_NetComp",  "B2: Compute-TSN 2D",                 "#ED7D31", "\\\\\\", ":",  "^"),
    ("B3_CommCtrl", "B3: Comm-Control 2D (Equal CPU)",    "#8EA9DB", "xxx",   "--", "s"),
    ("B4_NoKu",     r"B4: Ablation ($K_u=0$)",            "#70AD47", "+++",   "-.", "D"),
    ("Proposed_3D", r"Proposed 3D ($K=[K_x,K_u]$)",       "#2F5597", "///",   "-",  "o"),
]

LINE_COLORS = {
    "B1_Serial": "#666666",
    "B2_NetComp": "#C55A11",
    "B3_CommCtrl": "#5B6FB6",
    "B4_NoKu": "#2E8B57",
    "Proposed_3D": "#1F4E79",
}


def plot_fig2_capacity_and_cost(data_dir: str, out_dir: str) -> List[str]:
    cap_rows = read_csv(os.path.join(data_dir, "exp1_capacity_vs_fmax.csv"))
    cost_rows = read_csv(os.path.join(data_dir, "exp2_cost_vs_loops.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.95), dpi=300)
    fig.subplots_adjust(bottom=0.23, wspace=0.23)

    # (a) Maximum admitted loops vs F_max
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
            x + offset,
            vals,
            width,
            label=label,
            color=col,
            edgecolor="#000000",
            linewidth=0.85,
            hatch=hatch,
            zorder=3,
        )
        ax.bar_label(bars, fmt="%d", fontsize=7.9, padding=2.4)

    ax.set_xticks(x, [rf"$F_{{\max}}={fv:.1f}$" for fv in f_vals])
    ax.set_xlabel(r"Edge Real-Time CPU Pool Budget $F_{\max}$ ($\mathrm{cores}$)", fontsize=10.2)
    ax.set_ylabel(r"Max. Admitted Control Loops $N_{\max}$", fontsize=10.2)
    ax.set_yticks(np.arange(0, max_y + 7, 2))
    ax.set_ylim(0, max_y + 6.8)
    ax.legend(fontsize=7.8, loc="upper left", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(
        0.5,
        -0.23,
        r"(a) Admitted loop capacity across edge CPU budgets ($\omega_{\mathrm{TT}}=30\%$).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.9,
    )

    # (b) Joint objective J vs N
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
                xs,
                ys,
                linestyle=ls,
                marker=mk,
                ms=5.4,
                mfc="#FFFFFF" if skey != "Proposed_3D" else LINE_COLORS[skey],
                mew=1.2,
                lw=lw,
                color=LINE_COLORS[skey],
                label=label,
                zorder=4 if skey == "Proposed_3D" else 3,
            )
            if len(xs) == 1:
                ax.annotate(
                    f"{skey[:2]} feasible only at N={xs[0]}",
                    (xs[0], ys[0]),
                    xytext=(20, 46),
                    textcoords="offset points",
                    fontsize=8.0,
                    arrowprops=dict(arrowstyle="->", color="#444444"),
                )
            if xs[-1] < n_unique[-1]:
                ax.scatter([xs[-1]], [ys[-1]], s=55, facecolors="none", edgecolors="#C00000", linewidths=1.2, zorder=5)

    ax.set_xticks(n_unique, [str(n) for n in n_unique])
    ax.set_xlabel(r"Number of Concurrent Heterogeneous Control Loops $N$", fontsize=10.2)
    ax.set_ylabel(r"Joint Objective Cost $J$", fontsize=10.2)
    ax.set_xlim(min(n_unique) - 0.6, max(n_unique) + 0.6)
    ax.set_ylim(0.0, ymax_c * 1.28 if ymax_c > 0 else 8.0)
    ax.legend(fontsize=8.0, loc="upper left", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(
        0.5,
        -0.23,
        r"(b) Joint objective vs. loop count ($F_{\max}=2.6\ \mathrm{cores}$; red circle marks last feasible $N$).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.9,
    )

    p_png = os.path.join(out_dir, "fig2_capacity_and_cost.png")
    p_pdf = os.path.join(out_dir, "fig2_capacity_and_cost.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig3_cost_breakdown_and_margin(data_dir: str, out_dir: str) -> List[str]:
    bd_rows = read_csv(os.path.join(data_dir, "exp2b_breakdown_f34.csv"))
    cost_rows = read_csv(os.path.join(data_dir, "exp2_cost_vs_loops.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.6, 5.1), dpi=300)
    fig.subplots_adjust(bottom=0.25, wspace=0.24)

    # (a) Stacked cost breakdown at N=6 and N=8 (F_max=3.4)
    ax = axes[0]
    _style_ax(ax, grid_axis="y")
    short_names = ["B1 Seq.", "B2 Comp-TSN", "B3 Comm-Ctrl", "B4 No-Ku", "Proposed 3D"]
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
                ax.text(xpos, 0.42, "Infeas.", ha="center", va="bottom", fontsize=7.5, color="#C00000", fontweight="bold")
                continue

            c_ctrl = float(rec["obj_ctrl"])
            c_cpu = float(rec["obj_cpu"])
            c_net = float(rec["obj_net"])
            c_tot = float(rec["obj_total"])
            ymax_bd = max(ymax_bd, c_tot)

            lbl_ctrl = r"Control Cost $J_{\mathrm{ctrl}}$" if (grp_idx == 0 and k_i == 0) else None
            lbl_cpu = r"CPU Cost $J_{\mathrm{cpu}}$" if (grp_idx == 0 and k_i == 0) else None
            lbl_net = r"Network Cost $J_{\mathrm{net}}$" if (grp_idx == 0 and k_i == 0) else None

            lw_edge = 1.25 if skey == "Proposed_3D" else 0.85
            ax.bar(xpos, c_ctrl, bar_w, bottom=0.0, color="#2F5597", edgecolor="#000000", linewidth=lw_edge, hatch="///", label=lbl_ctrl, zorder=3)
            ax.bar(xpos, c_cpu, bar_w, bottom=c_ctrl, color="#F4B183", edgecolor="#000000", linewidth=lw_edge, hatch="...", label=lbl_cpu, zorder=3)
            ax.bar(xpos, c_net, bar_w, bottom=c_ctrl + c_cpu, color="#A9D18E", edgecolor="#000000", linewidth=lw_edge, hatch="\\\\\\", label=lbl_net, zorder=3)

            ax.text(
                xpos,
                c_tot + 0.08,
                f"{c_tot:.2f}",
                ha="center",
                va="bottom",
                fontsize=7.8,
                fontweight="bold" if skey == "Proposed_3D" else "normal",
                color="#1F4E79" if skey == "Proposed_3D" else "#000000",
            )

    ax.axvline(5.05, color="#808080", linestyle=":", lw=1.2, zorder=2)
    top_lim = max(ymax_bd * 1.46, 5.35)
    ax.text(
        2.0,
        top_lim * 0.81,
        r"Moderate Load ($N=6$)",
        ha="center",
        va="center",
        fontsize=8.9,
        fontweight="bold",
        color="#333333",
        bbox=dict(boxstyle="square,pad=0.20", facecolor="#F8F9FA", edgecolor="#BFBFBF", lw=0.7),
    )
    ax.text(
        8.1,
        top_lim * 0.81,
        r"High Load ($N=8$)",
        ha="center",
        va="center",
        fontsize=8.9,
        fontweight="bold",
        color="#333333",
        bbox=dict(boxstyle="square,pad=0.20", facecolor="#F8F9FA", edgecolor="#BFBFBF", lw=0.7),
    )

    ax.set_xticks(all_x, short_names + short_names, rotation=26, ha="right", fontsize=8.3)
    ax.set_xlim(-0.75, 10.85)
    ax.set_ylim(0.0, top_lim)
    ax.set_ylabel(r"Objective Terms and Total Cost $J$", fontsize=10.2)
    ax.legend(fontsize=8.0, loc="upper left", ncol=3, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(
        0.5,
        -0.26,
        r"(a) Three-dimensional objective breakdown across schemes ($F_{\max}=3.4\ \mathrm{cores}$).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.9,
    )

    # (b) Worst-loop tolerance occupancy vs N
    ax = axes[1]
    _style_ax(ax, grid_axis="both")
    n_unique = sorted({int(r["n_loops"]) for r in cost_rows})

    ax.axhspan(100.0, 122.0, facecolor="#FADBD8", alpha=0.38, zorder=1)
    ax.axhline(100.0, color="#C00000", linestyle="-.", lw=1.6, zorder=4, label=r"AoD Tolerance Limit ($100\%$)")
    ax.text(max(n_unique) + 0.35, 103.5, "AoD Violation (>100%)", ha="right", va="bottom", fontsize=8.0, color="#C00000", fontweight="bold")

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
                xs,
                ys,
                linestyle=ls,
                marker=mk,
                ms=5.4,
                mfc="#FFFFFF" if skey != "Proposed_3D" else LINE_COLORS[skey],
                mew=1.2,
                lw=lw,
                color=LINE_COLORS[skey],
                label=label,
                zorder=4 if skey == "Proposed_3D" else 3,
            )
            if xs[-1] < n_unique[-1]:
                ax.scatter([xs[-1]], [ys[-1]], s=55, facecolors="none", edgecolors="#C00000", linewidths=1.2, zorder=5)

    ax.set_xticks(n_unique, [str(n) for n in n_unique])
    ax.set_xlim(min(n_unique) - 0.6, max(n_unique) + 0.6)
    ax.set_ylim(30.0, 120.0)
    ax.set_xlabel(r"Number of Concurrent Heterogeneous Control Loops $N$", fontsize=10.2)
    ax.set_ylabel(r"Worst-Loop Error-to-Tolerance Ratio $\mathrm{max}_i (3\sigma_i/\epsilon_i^{\mathrm{tol}})$ ($\%$)", fontsize=9.8)
    ax.legend(fontsize=7.6, loc="lower right", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(
        0.5,
        -0.26,
        r"(b) Bottleneck-loop steady-state tolerance occupancy vs. $N$ ($F_{\max}=2.6\ \mathrm{cores}$).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.9,
    )

    p_png = os.path.join(out_dir, "fig3_cost_breakdown_and_margin.png")
    p_pdf = os.path.join(out_dir, "fig3_cost_breakdown_and_margin.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig4_closed_loop_aod(data_dir: str, out_dir: str) -> List[str]:
    msim_rows = read_csv(os.path.join(data_dir, "exp4_multischeme_sim_N8.csv"))
    if len(msim_rows) != len(SCHEME_META) or any(int(r["n_seeds"]) != 10 for r in msim_rows):
        raise ValueError("Exp 4A requires all five schemes and ten seeds each")
    wf_rows = read_csv(os.path.join(data_dir, "exp4_waveforms_L02.csv"))

    fig, axes = plt.subplots(1, 2, figsize=(13.9, 5.1), dpi=300)
    fig.subplots_adjust(bottom=0.24, wspace=0.25)

    # (a) 10-seed closed-loop 3-sigma tolerance occupancy
    ax = axes[0]
    _style_ax(ax, grid_axis="y")

    categories = [
        ("servo_max_pct", "Linear Servo\n" + r"($\epsilon^{\mathrm{tol}}=20\ \mu\mathrm{m}$)"),
        ("robot_max_pct", "Robot Arm\n" + r"($\epsilon^{\mathrm{tol}}=32\ \mu\mathrm{m}$)"),
        ("guide_max_pct", "Guide Axis\n" + r"($\epsilon^{\mathrm{tol}}=75\ \mu\mathrm{m}$)"),
        ("overall_worst_pct", "System Worst\nLoop"),
    ]
    x = np.arange(len(categories), dtype=float)
    width = 0.155
    cap_display = 106.0

    ax.axhspan(100.0, 176.0, facecolor="#FADBD8", alpha=0.34, zorder=1)
    ax.axhline(100.0, color="#C00000", linestyle="-.", lw=1.6, zorder=4, label=r"AoD Tolerance Limit $\epsilon_i^{\mathrm{tol}}\ (100\%)$")

    for idx, (skey, label, col, hatch, _ls, _mk) in enumerate(SCHEME_META):
        rec = next((r for r in msim_rows if r["method"] == skey), None)
        if rec is None:
            continue
        raw_vals = [float(rec[col_key]) for col_key, _ in categories]
        deviations = [float(rec[k + "_sd"]) for k, _ in categories]
        if not int(rec["aod_admitted"]):
            label = "B1: 3-Step Seq. (Pure TSN)"
        draw_vals = [min(v, cap_display) for v in raw_vals]
        offset = (idx - 2.0) * width
        bars = ax.bar(
            x + offset,
            draw_vals,
            width,
            label=label,
            color=col,
            edgecolor="#C00000" if any(v > 100.0 for v in raw_vals) and skey == "B1_Serial" else "#000000",
            linewidth=0.9,
            hatch=hatch,
            zorder=3,
        )
        for b_i, (bar, rv) in enumerate(zip(bars, raw_vals)):
            bx = bar.get_x() + bar.get_width() / 2.0
            sd = deviations[b_i]
            if rv > cap_display:
                for y in (87, 93):
                    xx = [bx - width * 0.54, bx + width * 0.54]
                    ax.plot(xx, [y - 2, y + 2], color="white", lw=3.4, zorder=6)
                    ax.plot(xx, [y - 2, y + 2], color="black", lw=0.9, zorder=7)
                exponent = int(np.floor(np.log10(rv)))
                txt = rf"${rv / 10 ** exponent:.1f}\times10^{{{exponent}}}$"
                ax.text(bx, cap_display + 1.8, txt, ha="center", va="bottom", fontsize=6.7, color="#912310", fontweight="bold")
            else:
                ax.errorbar(bx, rv, yerr=sd, capsize=2.4, capthick=0.95, color="black", lw=0.95, zorder=6)
                ax.text(
                    bx,
                    rv + sd + 1.8,
                    f"{rv:.1f}",
                    ha="center",
                    va="bottom",
                    fontsize=6.8,
                    fontweight="bold" if skey == "Proposed_3D" else "normal",
                    color="#1F4E79" if skey == "Proposed_3D" else "#000000",
                )

    ax.set_xticks(x, [c[1] for c in categories], fontsize=8.9)
    ax.set_ylim(0, 175)
    ax.set_yticks(range(0, 101, 20))
    ax.set_xlim(-0.57, 3.55)
    ax.set_ylabel(r"Empirical $3\sigma$ Tolerance Occupancy (%)", fontsize=10.1)
    ax.legend(fontsize=7.5, loc="upper left", ncol=2, frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax.text(
        0.5,
        -0.24,
        "(a) Closed-loop simulation across 10 seeds (mean $\\pm$ sample SD; broken bars show unstable values).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    # (b) Time-domain perturbation response on L02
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

    ax.plot(t_mm, ym_c, linestyle=":", lw=1.65, color="#C00000", label=r"Fixed Gain: Same GCL + Preset $K(0.45T)$", zorder=3)
    if trip_mm is not None:
        ax.scatter([trip_mm[0]], [trip_mm[1]], marker="X", s=65, color="#C00000", zorder=5)

    ax.plot(t_ng, yn_c, linestyle="--", lw=1.55, color="#C55A11", label="No Guard Band: 802.1Qbv Protection Off", zorder=3)
    if trip_ng is not None:
        ax.scatter([trip_ng[0]], [trip_ng[1]], marker="X", s=65, color="#C55A11", zorder=5)

    ax.plot(ts, y_ok, linestyle="-", lw=2.05, color="#1F4E79", label=r"Proposed 3D: 802.1Qbv Guard + Matched $K^*$", zorder=4)

    ax.axhline(32.0, color="#333333", linestyle="-.", lw=1.1)
    ax.axhline(-32.0, color="#333333", linestyle="-.", lw=1.1, label=r"AoD Envelope $\pm\epsilon_i^{\mathrm{tol}}=\pm 32\ \mu\mathrm{m}$")
    ax.set_xlim(0.0, 45.0)
    ax.set_ylim(-102.0, 118.0)
    ax.set_xlabel(r"Continuous Physical Time $t$ ($\mathrm{ms}$)", fontsize=10.2)
    ax.set_ylabel(r"Position Tracking Error $x_{1,i}(t)$ ($\mu\mathrm{m}$)", fontsize=10.2)
    ax.legend(fontsize=7.6, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(
        0.5,
        -0.24,
        r"(b) Perturbation response of loop L02 ($\times$ marks trip at $\pm 82\ \mu\mathrm{m}$ display clip).",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    p_png = os.path.join(out_dir, "fig4_closed_loop_aod.png")
    p_pdf = os.path.join(out_dir, "fig4_closed_loop_aod.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig5_admm_convergence_and_gap(data_dir: str, out_dir: str) -> List[str]:
    trace_rows = read_csv(os.path.join(data_dir, "exp3_admm_trace.csv"))
    bench_rows = [r for r in read_csv(os.path.join(data_dir, "exp3_admm_vs_global.csv")) if int(r["n_loops"]) in (4, 6, 8)]
    if len(bench_rows) != 3 or any(int(r["n_pwl_segs"]) != 32 for r in bench_rows):
        raise ValueError("Exp 3 missing 32-segment comparison")

    fig, axes = plt.subplots(1, 2, figsize=(13.4, 4.9), dpi=300)
    fig.subplots_adjust(bottom=0.23, wspace=0.25)

    # (a) Delay consensus residual trajectories
    ax = axes[0]
    _style_ax(ax, grid_axis="both")
    case_styles = [
        ("N=4 (F_max=3.2)", r"$N=4,\ F_{\max}=3.2\ \mathrm{cores}$", "#C55A11", "--", "s"),
        ("N=6 (F_max=3.2)", r"$N=6,\ F_{\max}=3.2\ \mathrm{cores}$", "#2E8B57", "-.", "^"),
        ("N=8 (F_max=3.2)", r"$N=8,\ F_{\max}=3.2\ \mathrm{cores}$", "#1F4E79", "-", "o"),
    ]
    max_it = 1
    for ctag, clab, col, ls, mk in case_styles:
        sub = [r for r in trace_rows if r["case_tag"] == ctag]
        if not sub:
            continue
        its = [int(r["iter"]) for r in sub]
        res_ms = [max(float(r["res_tau_ms"]), 3e-5) if r["res_tau_ms"] else np.nan for r in sub]
        max_it = max(max_it, max(its))
        ax.semilogy(its, res_ms, linestyle=ls, marker=mk, ms=5.2, mfc="#FFFFFF", mew=1.2, lw=1.8, color=col, label=clab)

    ax.axhline(1e-3, color="#C00000", linestyle=":", lw=1.4, label=r"Tolerance $\varepsilon_{\tau}=10^{-3}\ \mathrm{ms}\ (1\ \mu\mathrm{s})$")
    ax.set_xticks(range(1, max_it + 1))
    ax.set_ylim(1.6e-5, 1.5)
    ax.text(
        0.025,
        0.045,
        r"Residuals $<3\times10^{-5}$ ms clipped for log scale",
        fontsize=8.0,
        transform=ax.transAxes,
        bbox=dict(fc="white", ec="none"),
    )
    ax.yaxis.set_major_locator(FixedLocator([1e0, 1e-1, 1e-2, 1e-3, 1e-4]))
    ax.yaxis.set_major_formatter(FixedFormatter([r"$10^{0}$", r"$10^{-1}$", r"$10^{-2}$", r"$10^{-3}$", r"$10^{-4}$"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xlabel(r"Dual-Consensus ADMM Iteration $\ell$", fontsize=10.2)
    ax.set_ylabel(r"Max. Delay Residual $\mathrm{max}_i |\tau_i - \vartheta_i|$ ($\mathrm{ms}$)", fontsize=10.2)
    ax.legend(fontsize=8.0, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(
        0.5,
        -0.23,
        "(a) Delay-consensus residual convergence trajectories across loop counts.",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    # (b) 32-segment PWL centralized reference vs Proposed ADMM
    ax = axes[1]
    _style_ax(ax, grid_axis="y")
    ns = [int(r["n_loops"]) for r in bench_rows]
    g_objs = [float(r["obj_global"]) for r in bench_rows]
    a_objs = [float(r["obj_admm"]) for r in bench_rows]
    gaps = [float(r["gap_pct"]) for r in bench_rows]

    x = np.arange(len(ns))
    w = 0.29
    b1 = ax.bar(x - w / 2, g_objs, w, label="32-Segment PWL Centralized Ref.", color="#D9534F", edgecolor="#000000", linewidth=0.9, hatch="\\\\\\", zorder=3)
    b2 = ax.bar(x + w / 2, a_objs, w, label="Proposed CUC-CNC ADMM (Decoupled)", color="#2F5597", edgecolor="#000000", linewidth=0.9, hatch="///", zorder=3)
    ax.bar_label(b1, fmt="%.3f", fontsize=8.0, padding=3.0)
    ax.bar_label(b2, fmt="%.3f", fontsize=8.0, padding=3.0)

    for k_i in range(len(ns)):
        top_y = max(g_objs[k_i], a_objs[k_i])
        gap_txt = r"Gap $< +0.01\%$" if (0.0 <= gaps[k_i] < 0.01) else rf"Gap ${gaps[k_i]:+.2f}\%$"
        ax.text(x[k_i], top_y + 0.19, gap_txt, ha="center", va="bottom", fontsize=8.4, color="#1F4E79", fontweight="bold")

    ax.set_xticks(x, [rf"$N={n}$" for n in ns])
    ax.set_xlabel("Concurrent Control Loops in Tractable Benchmark Set", fontsize=10.2)
    ax.set_ylabel(r"Joint Objective Cost $J$", fontsize=10.2)
    ax.set_ylim(0.0, max(max(g_objs), max(a_objs)) * 1.35)
    ax.legend(fontsize=8.0, loc="upper left", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.text(
        0.5,
        -0.23,
        "(b) Objective comparison against 32-segment PWL centralized approximation.",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    p_png = os.path.join(out_dir, "fig5_admm_convergence_and_gap.png")
    p_pdf = os.path.join(out_dir, "fig5_admm_convergence_and_gap.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def plot_fig6_resource_and_gcl(data_dir: str, out_dir: str) -> List[str]:
    alloc_rows = read_csv(os.path.join(data_dir, "exp4_loop_alloc_N8.csv"))
    gcl_rows = read_csv(os.path.join(data_dir, "exp4_gcl_windows_N8.csv"))
    jitter_us = float(read_csv(os.path.join(data_dir, "exp4_closed_loop_sim_N8.csv"))[0]["tau_jitter_us"])
    dj_rows = read_csv(os.path.join(data_dir, "exp4_dejitter_L01.csv"))

    fig = plt.figure(figsize=(14.2, 5.45), dpi=300)
    gs = fig.add_gridspec(2, 2, width_ratios=[1.05, 1.05], height_ratios=[0.95, 1.15], wspace=0.30, hspace=0.46, bottom=0.19)

    # (a) Asymmetric CPU tilting & harmonic period stratification
    ax_a = fig.add_subplot(gs[:, 0])
    _style_ax(ax_a, grid_axis="y")

    class_order = {"SERVO_FAST": 0, "ROBOT_MED": 1, "GUIDE_SLOW": 2}
    sorted_alloc = sorted(alloc_rows, key=lambda r: (class_order[r["plant_class"]], int(r["loop_id"])))

    cls_style = {
        "SERVO_FAST": (r"Linear Servo (Fast / $20\ \mu\mathrm{m}$)", "#2F5597", "///"),
        "ROBOT_MED":  (r"Robot Arm (Medium / $32\ \mu\mathrm{m}$)", "#70AD47", "+++"),
        "GUIDE_SLOW": (r"Guide Axis (Slow / $75\ \mu\mathrm{m}$)", "#ED7D31", "\\\\\\"),
    }
    x = np.arange(len(sorted_alloc))
    f_vals = [float(r["f_cores"]) for r in sorted_alloc]
    t_vals = [int(float(r["T_ms"])) for r in sorted_alloc]

    f_equal = float(sorted_alloc[0]["f_max_cores"]) / len(sorted_alloc)
    for idx, r in enumerate(sorted_alloc):
        _, col, ht = cls_style[r["plant_class"]]
        ax_a.bar(idx, f_vals[idx], 0.58, color=col, edgecolor="#000000", linewidth=0.85, hatch=ht, zorder=3)
        y_txt = max(f_vals[idx] + 0.012, f_equal + 0.028) if f_vals[idx] > f_equal - 0.10 else f_vals[idx] + 0.012
        ax_a.text(
            idx,
            y_txt,
            f"T={t_vals[idx]}ms\n({f_vals[idx]:.2f})",
            ha="center",
            va="bottom",
            fontsize=7.5,
            color="#000000",
            bbox=dict(boxstyle="square,pad=0.09", facecolor="#FFFFFF", edgecolor="none", alpha=0.85),
            zorder=5,
        )

    n_servo = sum(1 for r in sorted_alloc if r["plant_class"] == "SERVO_FAST")
    n_robot = sum(1 for r in sorted_alloc if r["plant_class"] == "ROBOT_MED")
    ax_a.axvline(n_servo - 0.5, color="#808080", linestyle=":", lw=1.1, zorder=2)
    ax_a.axvline(n_servo + n_robot - 0.5, color="#808080", linestyle=":", lw=1.1, zorder=2)

    eq_line = ax_a.axhline(
        f_equal,
        color="#C00000",
        linestyle="--",
        lw=1.5,
        zorder=4,
        label=rf"Equal-CPU Ref. ($F_{{\max}}/N={f_equal:.2f}\ \mathrm{{core}}$)",
    )

    legend_handles = [
        Patch(facecolor=col, edgecolor="#000000", hatch=ht, label=lab)
        for lab, col, ht in cls_style.values()
    ] + [eq_line]
    ax_a.set_xticks(x, [f"L{int(r['loop_id']):02d}" for r in sorted_alloc], fontsize=9.0)
    ax_a.set_xlabel("Control Loops Grouped by Plant Class (Top: Period & Allocated Cores)", fontsize=9.9)
    ax_a.set_ylabel(r"Allocated Edge CPU Rate Quota  $f_i^*$ ($\mathrm{core}$)", fontsize=10.2)
    ax_a.set_ylim(0.0, max(f_vals) * 1.48)
    ax_a.legend(handles=legend_handles, fontsize=7.8, loc="upper right", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.96)
    ax_a.text(
        0.5,
        -0.19,
        "(a) Asymmetric CPU quota tilting and harmonic period stratification across plant classes.",
        transform=ax_a.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    # (b1) [0, 500 us] bottleneck trunk GCL zoom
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
                ax_b1.broken_barh(
                    [(st_us, dur_us)],
                    (y_pos - 0.30, 0.60),
                    facecolors="#EFEFEF",
                    edgecolors="#888888",
                    linewidth=0.8,
                    hatch="...",
                    zorder=2,
                )
                if dur_us >= 200.0:
                    ax_b1.text(
                        st_us + dur_us / 2.0,
                        y_pos,
                        "70% Protected BE Window (Q0 Open / Q7 Closed)",
                        ha="center",
                        va="center",
                        fontsize=7.3,
                        color="#444444",
                        bbox=dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.84),
                    )
            else:
                _, col, hatch = cls_style[r["plant_class"]]
                ax_b1.broken_barh(
                    [(st_us, dur_us)],
                    (y_pos - 0.33, 0.66),
                    facecolors=col,
                    hatch=hatch,
                    edgecolors="#000000",
                    linewidth=0.85,
                    zorder=3,
                )

    gcl_handles = [
        *[
            Patch(facecolor=c, edgecolor="black", hatch=h, label=label)
            for (_, c, h), label in zip(cls_style.values(), ("Servo TT", "Robot TT", "Guide TT"))
        ],
        Patch(facecolor="#EFEFEF", edgecolor="#888888", hatch="...", label="70% BE Window"),
    ]
    ax_b1.set_yticks([0.0, 1.0], [r"SW5$\rightarrow$SW4" + "\n(Downlink)", r"SW4$\rightarrow$SW5" + "\n(Uplink)"], fontsize=8.5)
    ax_b1.set_xlim(0.0, 500.0)
    ax_b1.set_ylim(-0.56, 2.16)
    ax_b1.set_xlabel(r"Bottleneck Trunk GCL Sub-Cycle $t \in [0, 500]\ \mu\mathrm{s}$ (Zero TT Overlap)", fontsize=9.4)
    ax_b1.legend(handles=gcl_handles, fontsize=7.3, loc="upper center", ncol=4, frameon=True, edgecolor="#BFBFBF", fancybox=False)

    # (b2) 6-cycle complementary gate-hold de-jittering trace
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

    ax_b2.axvline(gate_const_us, ymax=0.81, color="#7F6000", linestyle=":", lw=1.3, zorder=4)
    ax_b2.axvline(tau_const_us, ymax=0.81, color="#C00000", linestyle="-", lw=2.0, zorder=5)
    ax_b2.text(
        tau_const_us + 13.0,
        (n_cyc - 1) * 0.5,
        "Actuation Latch\n" + rf"$\tau_1^*={tau_const_us:.1f}\ \mu\mathrm{{s}}$" + "\n" + rf"(Jitter ${jitter_us:.2f}\ \mu\mathrm{{s}}$)",
        va="center",
        ha="left",
        fontsize=7.7,
        color="#C00000",
        fontweight="bold",
    )

    seg_handles = [
        Patch(facecolor="#9DC3E6", edgecolor="#000000", label="1: Sample+Uplink"),
        Patch(facecolor="#F4B183", edgecolor="#000000", hatch="///", label="2: Variable Compute"),
        Patch(facecolor="#FFF2CC", edgecolor="#7F6000", linestyle="--", label="3: Gate Hold"),
        Patch(facecolor="#2F5597", edgecolor="#000000", label="4: Downlink+Latch"),
    ]
    ax_b2.set_yticks(np.arange(n_cyc), [f"Cycle {int(picked[n_cyc - 1 - k]['cycle_k'])}" for k in range(n_cyc)], fontsize=8.4)
    ax_b2.set_xlim(0.0, tau_const_us * 1.41)
    ax_b2.set_ylim(-0.65, n_cyc + 0.55)
    ax_b2.set_xlabel(r"Elapsed Time Within Control Cycle ($\mu\mathrm{s}$)", fontsize=9.5)
    ax_b2.legend(handles=seg_handles, fontsize=7.1, loc="upper center", ncol=4, frameon=True, edgecolor="#BFBFBF", fancybox=False)
    ax_b2.text(
        0.5,
        -0.37,
        "(b) Trunk GCL sub-cycle (top) and 6-cycle complementary gate de-jittering of loop L01 (bottom).",
        transform=ax_b2.transAxes,
        ha="center",
        va="top",
        fontsize=9.8,
    )

    p_png = os.path.join(out_dir, "fig6_resource_and_gcl.png")
    p_pdf = os.path.join(out_dir, "fig6_resource_and_gcl.pdf")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf]


def render_all_ieee_figures() -> List[str]:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    data_dir = os.path.join(root, "figures", "point1", "data")
    out_dir = os.path.join(root, "papers", "point1_ieee", "figures")
    ev_dir = os.path.join(root, "papers", "point1_ieee", "evidence")
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(ev_dir, exist_ok=True)

    _setup_ieee_rc()
    paths: List[str] = []
    paths += plot_fig1_timing_and_admm_en(out_dir)
    paths += plot_fig2_capacity_and_cost(data_dir, out_dir)
    paths += plot_fig3_cost_breakdown_and_margin(data_dir, out_dir)
    paths += plot_fig4_closed_loop_aod(data_dir, out_dir)
    paths += plot_fig5_admm_convergence_and_gap(data_dir, out_dir)
    paths += plot_fig6_resource_and_gcl(data_dir, out_dir)

    log_path = os.path.join(ev_dir, "ieee_figures.log")
    with open(log_path, "w", encoding="utf-8") as fp:
        fp.write(f"Generated at : {dt.datetime.now().astimezone().isoformat(timespec='seconds')}\n")
        fp.write(f"Platform     : {platform.platform()} | Python {sys.version.split()[0]}\n")
        fp.write(f"Input CSV dir: {os.path.relpath(data_dir, root)} (read-only)\n")
        fp.write(f"Output dir   : {os.path.relpath(out_dir, root)}\n\n")
        for p in paths:
            rel_p = os.path.relpath(p, root)
            line = f"{rel_p} | bytes={os.path.getsize(p)} | sha256={_sha256_file(p)}"
            print(line)
            fp.write(line + "\n")
    return paths


if __name__ == "__main__":
    render_all_ieee_figures()
