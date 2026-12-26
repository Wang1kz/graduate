# -*- coding: utf-8 -*-
"""
IEEE Transactions Figure 1 (EXPLANATORY, Approved Route 2B):
  (a) Single-cycle multi-hop no-wait transmission, downlink 802.1Qbv gate de-jittering,
      and delay-compensating zero-order-hold (ZOH) actuation timing.
  (b) IEEE 802.1Qcc-aligned CUC-CNC dual-consensus ADMM co-configuration architecture
      and positive-definite Lyapunov decay certificate export.

Outputs exclusively to `papers/point1_ieee/figures/` (.pdf, .svg, 300 DPI .png).
Never modifies `figures/point1/`.
"""
import os
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np


def _setup_ieee_rc():
    plt.rcParams["font.family"] = "serif"
    plt.rcParams["font.serif"] = ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"]
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42


def _draw_titled_box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    hdr_h: float = 0.34,
    hdr_fill: str = "#EFEFEF",
    body_fill: str = "#FFFFFF",
    lw: float = 0.95,
    title_fs: float = 8.9,
    zorder: int = 3,
):
    rect_body = Rectangle((x, y), w, h, facecolor=body_fill, edgecolor="#000000", linewidth=lw, zorder=zorder)
    rect_hdr = Rectangle((x, y + h - hdr_h), w, hdr_h, facecolor=hdr_fill, edgecolor="#000000", linewidth=lw, zorder=zorder + 1)
    ax.add_patch(rect_body)
    ax.add_patch(rect_hdr)
    ax.text(
        x + w / 2.0,
        y + h - hdr_h / 2.0,
        title,
        ha="center",
        va="center",
        fontsize=title_fs,
        fontweight="bold",
        color="#000000",
        zorder=zorder + 2,
    )


def _draw_orth_arrow(
    ax,
    pts: List[tuple],
    color: str = "#000000",
    lw: float = 0.95,
    ls: str = "-",
    head_len: float = 0.13,
    head_w: float = 0.085,
    zorder: int = 5,
):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, solid_capstyle="projecting", zorder=zorder)
    x0, y0 = pts[-2]
    x1, y1 = pts[-1]
    dx, dy = x1 - x0, y1 - y0
    length = float(np.hypot(dx, dy))
    if length < 1e-9:
        return
    ux, uy = dx / length, dy / length
    bx, by = x1 - head_len * ux, y1 - head_len * uy
    ax.plot([x0, bx], [y0, by], color=color, linewidth=lw, linestyle=ls, zorder=zorder)
    px, py = -uy * head_w, ux * head_w
    tri = Polygon(
        [(x1, y1), (bx + px, by + py), (bx - px, by - py)],
        closed=True,
        facecolor=color,
        edgecolor=color,
        linewidth=0.5,
        zorder=zorder + 1,
    )
    ax.add_patch(tri)


def _draw_dim_arrow(
    ax,
    x0: float,
    x1: float,
    y: float,
    text: str,
    color: str = "#000000",
    fs: float = 8.7,
    tick_h: float = 0.10,
):
    ax.plot([x0, x0], [y - tick_h, y + tick_h], color=color, lw=0.85, zorder=4)
    ax.plot([x1, x1], [y - tick_h, y + tick_h], color=color, lw=0.85, zorder=4)
    ax.annotate(
        "",
        xy=(x1, y),
        xytext=(x0, y),
        arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0),
        zorder=4,
    )
    ax.text(
        (x0 + x1) / 2.0,
        y,
        text,
        ha="center",
        va="center",
        fontsize=fs,
        color=color,
        bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF", edgecolor="none"),
        zorder=5,
    )


def plot_fig1_timing_and_admm_en(out_dir: str) -> List[str]:
    _setup_ieee_rc()
    os.makedirs(out_dir, exist_ok=True)
    fig = plt.figure(figsize=(11.8, 8.4), dpi=300, facecolor="#FFFFFF")

    # =========================================================================
    # Panel (a): Four-track single-cycle timing & downlink TAS gate de-jittering
    # =========================================================================
    ax1 = fig.add_axes([0.04, 0.555, 0.92, 0.415])
    ax1.set_xlim(0.0, 12.0)
    ax1.set_ylim(-0.74, 4.78)
    ax1.axis("off")

    ax1.add_patch(Rectangle((0.02, -0.34), 11.96, 5.06, facecolor="#FFFFFF", edgecolor="#000000", lw=1.0, zorder=0))

    x_lbl = 2.15
    t_samp = 2.52
    t_up1 = 2.84
    t_edge = 4.42
    t_exec_end = 5.95
    t_dn1 = 7.12
    t_act = 8.70
    t_next = 11.38

    track_ys = [3.48, 2.52, 1.56, 0.52]
    track_names = [
        "Sensor & Uplink TSN\n(No-Wait Forwarding)",
        "Edge Server vPLC\n(Rate-Quota Execution)",
        "Downlink 802.1Qbv\nFirst-Hop Gate Pulse",
        "Actuator ZOH Input\n" + r"Signal $u_i(t)$",
    ]
    ax1.plot([x_lbl, x_lbl], [0.02, 4.05], color="#000000", lw=0.8, zorder=2)
    for ty in (3.00, 2.04, 1.06):
        ax1.plot([0.08, 11.88], [ty, ty], color="#D0D0D0", lw=0.65, ls=":", zorder=1)
    for ty, tname in zip(track_ys, track_names):
        ax1.text(x_lbl / 2.0 + 0.03, ty, tname, ha="center", va="center", fontsize=8.5, color="#000000")

    for tx, col_v in [
        (t_samp, "#333333"),
        (t_up1, "#777777"),
        (t_edge, "#777777"),
        (t_dn1, "#1F4E79"),
        (t_act, "#A61C1C"),
        (t_next, "#333333"),
    ]:
        ax1.plot(
            [tx, tx],
            [0.04, 4.05],
            color=col_v,
            lw=0.8 if tx not in (t_samp, t_act, t_next) else 0.95,
            ls="--",
            zorder=1,
        )

    _draw_dim_arrow(
        ax1,
        t_samp,
        t_next,
        4.48,
        r"Control Period $T_i$ (Harmonic Candidate $T_m \in \mathcal{T}$)",
        color="#000000",
        fs=8.9,
    )
    _draw_dim_arrow(
        ax1,
        t_samp,
        t_act,
        4.08,
        r"Deterministic Closed-Loop Delay $\tau_i$ (Fixed to Constant via Gate De-Jittering)",
        color="#A61C1C",
        fs=8.6,
    )

    # Track 1: Sensor sampling + uplink multi-hop no-wait windows
    y1 = 3.24
    h_blk = 0.46
    _draw_orth_arrow(ax1, [(t_samp, y1), (t_samp, y1 + 0.52)], color="#000000", lw=1.05, head_len=0.11, head_w=0.065)
    ax1.add_patch(Rectangle((t_samp, y1), t_up1 - t_samp, h_blk, facecolor="#F2F2F2", edgecolor="#000000", lw=0.8, zorder=3))
    up_hops = np.linspace(t_up1, t_edge, 4)
    hop_labels_up = [r"$e_{i,1}^{\mathrm{up}}$", r"$\cdots$", r"$e_{i,H}^{\mathrm{up}}$"]
    for h_i in range(3):
        ax1.add_patch(
            Rectangle(
                (up_hops[h_i], y1),
                up_hops[h_i + 1] - up_hops[h_i],
                h_blk,
                facecolor="#D9E2F3",
                edgecolor="#000000",
                lw=0.8,
                hatch="///" if h_i != 1 else "",
                zorder=3,
            )
        )
        ax1.text(
            (up_hops[h_i] + up_hops[h_i + 1]) / 2.0,
            y1 + h_blk / 2.0,
            hop_labels_up[h_i],
            ha="center",
            va="center",
            fontsize=8.3,
            bbox=dict(boxstyle="square,pad=0.09", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
            zorder=4,
        )

    # Track 2: Actual vPLC compute + NIC shaping buffer hold
    y2 = 2.26
    ax1.add_patch(
        Rectangle(
            (t_edge, y2),
            t_exec_end - t_edge,
            h_blk,
            facecolor="#FCE4D6",
            edgecolor="#000000",
            lw=0.85,
            hatch="///",
            zorder=3,
        )
    )
    ax1.text(
        (t_edge + t_exec_end) / 2.0,
        y2 + h_blk / 2.0,
        r"Actual Exec. $d_{i,k}^{\mathrm{exec}}$",
        ha="center",
        va="center",
        fontsize=8.1,
        bbox=dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.96),
        zorder=4,
    )
    ax1.add_patch(
        Rectangle(
            (t_exec_end, y2),
            t_dn1 - t_exec_end,
            h_blk,
            facecolor="#FAFAFA",
            edgecolor="#555555",
            lw=0.85,
            ls="--",
            zorder=3,
        )
    )
    ax1.text(
        (t_exec_end + t_dn1) / 2.0,
        y2 + h_blk / 2.0,
        "NIC Hold for Gate",
        ha="center",
        va="center",
        fontsize=7.9,
        color="#333333",
        zorder=4,
    )
    _draw_dim_arrow(
        ax1,
        t_edge,
        t_dn1,
        y2 + h_blk + 0.14,
        r"Reserved Budget $t_i^{\mathrm{c}} \geq c_i / f_i$ (Absorbs Compute Jitter)",
        color="#333333",
        fs=7.9,
        tick_h=0.07,
    )

    # Track 3: Downlink first-hop Q7 gate pulse + multi-hop windows
    y3_low = 1.28
    y3_high = 1.74
    dn_hops = np.linspace(t_dn1, t_act, 4)
    w_gate_open = float(dn_hops[1] - dn_hops[0])
    gx = [t_samp - 0.12, t_dn1, t_dn1, t_dn1 + w_gate_open, t_dn1 + w_gate_open, t_next + 0.15]
    gy = [y3_low, y3_low, y3_high, y3_high, y3_low, y3_low]
    ax1.fill_between([t_dn1, t_dn1 + w_gate_open], y3_low, y3_high, color="#D9E2F3", hatch="///", alpha=0.85, zorder=2)
    ax1.plot(gx, gy, color="#1F4E79", lw=1.35, zorder=4)
    ax1.text(t_dn1 - 0.12, y3_low + 0.06, "Q7 Closed (0)", ha="right", va="bottom", fontsize=7.6, color="#555555")
    ax1.text(
        t_dn1 + w_gate_open / 2.0 + 0.04,
        y3_high + 0.06,
        "Q7 Open (1)",
        ha="center",
        va="bottom",
        fontsize=7.8,
        color="#1F4E79",
        fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"),
        zorder=5,
    )
    ax1.text(
        t_dn1 + w_gate_open / 2.0,
        (y3_low + y3_high) / 2.0,
        r"$e_{i,1}^{\mathrm{dn}}$",
        ha="center",
        va="center",
        fontsize=8.1,
        bbox=dict(boxstyle="square,pad=0.07", facecolor="#FFFFFF", edgecolor="none", alpha=0.95),
        zorder=5,
    )

    hop_labels_dn = [r"$e_{i,1}^{\mathrm{dn}}$", r"$\cdots$", r"$e_{i,H'}^{\mathrm{dn}}$"]
    for h_i in range(1, 3):
        ax1.add_patch(
            Rectangle(
                (dn_hops[h_i], y3_low),
                dn_hops[h_i + 1] - dn_hops[h_i],
                y3_high - y3_low,
                facecolor="#EAEFF7",
                edgecolor="#000000",
                lw=0.8,
                zorder=3,
            )
        )
        ax1.text(
            (dn_hops[h_i] + dn_hops[h_i + 1]) / 2.0,
            (y3_low + y3_high) / 2.0,
            hop_labels_dn[h_i],
            ha="center",
            va="center",
            fontsize=8.1,
            zorder=4,
        )

    # Track 4: Actuator ZOH control waveform u_i(t)
    y4_base = 0.20
    y4_old = 0.42
    y4_new = 0.80
    ax1.fill_between([t_samp, t_act], y4_base, y4_old, color="#EDEDED", zorder=2)
    ax1.fill_between([t_act, t_next], y4_base, y4_new, color="#E2EFDA", zorder=2)
    wx = [t_samp - 0.12, t_act, t_act, t_next + 0.15]
    wy = [y4_old, y4_old, y4_new, y4_new]
    ax1.plot(wx, wy, color="#000000", lw=1.35, zorder=4)
    ax1.text(
        (t_samp + t_act) / 2.0,
        (y4_base + y4_old) / 2.0 + 0.12,
        r"Hold Previous Input $u_i(k-1)$",
        ha="center",
        va="bottom",
        fontsize=8.3,
        color="#222222",
        zorder=5,
    )
    ax1.text(
        (t_act + t_next) / 2.0,
        (y4_base + y4_new) / 2.0 + 0.02,
        r"$u_i(k) = -K_{x,i}x_i(k) - K_{u,i}u_i(k-1)$",
        ha="center",
        va="center",
        fontsize=8.1,
        color="#000000",
        zorder=5,
    )

    # Bottom time axis
    _draw_orth_arrow(ax1, [(t_samp - 0.18, 0.04), (11.75, 0.04)], color="#000000", lw=1.0, head_len=0.14, head_w=0.07)
    ax1.text(11.82, 0.04, r"$t$", ha="left", va="center", fontsize=10.0)
    ticks_info = [
        (t_samp, "#000000"),
        (t_up1, "#444444"),
        (t_dn1, "#1F4E79"),
        (t_act, "#A61C1C"),
        (t_next, "#000000"),
    ]
    for tx, tcol in ticks_info:
        ax1.plot([tx, tx], [-0.03, 0.09], color=tcol, lw=0.95, zorder=4)
    ax1.text(t_samp - 0.16, -0.18, r"$t_{i,k}=kT_i+a_i$", ha="center", va="center", fontsize=8.3, color="#000000")
    ax1.text(t_up1 + 0.42, -0.18, r"$kT_i+o_{i,1}^{\mathrm{up}}$", ha="center", va="center", fontsize=8.2, color="#444444")
    ax1.text(t_dn1, -0.18, r"$kT_i+o_{i,1}^{\mathrm{dn}}$", ha="center", va="center", fontsize=8.3, color="#1F4E79")
    ax1.text(t_act, -0.18, r"$t_{i,k}+\tau_i$", ha="center", va="center", fontsize=8.5, color="#A61C1C")
    ax1.text(t_next, -0.18, r"$t_{i,k}+T_i$", ha="center", va="center", fontsize=8.3, color="#000000")

    ax1.text(
        6.0,
        -0.56,
        "(a) Single-cycle multi-hop no-wait forwarding, downlink TAS gate de-jittering, and delay-compensating ZOH actuation timing.",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#000000",
    )

    # =========================================================================
    # Panel (b): IEEE 802.1Qcc-aligned CUC-CNC Dual-Consensus ADMM Architecture
    # =========================================================================
    ax2 = fig.add_axes([0.04, 0.055, 0.92, 0.455])
    ax2.set_xlim(0.0, 12.0)
    ax2.set_ylim(-0.66, 4.86)
    ax2.axis("off")

    ax2.add_patch(Rectangle((0.02, -0.22), 11.96, 4.98, facecolor="#FFFFFF", edgecolor="#000000", lw=1.0, zorder=0))

    # Left dashed domain: Control Domain (CUC)
    ax2.add_patch(Rectangle((0.22, 1.08), 3.52, 3.48, facecolor="#FFFFFF", edgecolor="#000000", lw=0.85, ls="--", zorder=1))
    ax2.text(
        1.98,
        4.56,
        "Control Domain: CUC (IEEE 802.1Qcc)",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.15", facecolor="#FFFFFF", edgecolor="#000000", lw=0.75),
        zorder=3,
    )

    _draw_titled_box(ax2, 0.38, 2.88, 3.20, 1.38, "(1) Offline Dual-LMI Control Tabulation", hdr_h=0.32, title_fs=8.5)
    ax2.text(
        1.98,
        3.41,
        "Plant $(A_i, B_i, W_{c,i})$ & AoD SLA $(\\chi_i, \\epsilon_i^{\\mathrm{tol}}, \\bar{u}_i)$\n"
        "Solve convex SDP $\\mathcal{S}_i(T_m, \\vartheta)$ across delay grid\n"
        "Build $J_i^*(T_m, \\vartheta)$ & delay cap $\\vartheta_i^{\\max}(T_m)$",
        ha="center",
        va="center",
        fontsize=8.0,
        linespacing=1.38,
        zorder=5,
    )

    _draw_titled_box(ax2, 0.38, 1.24, 3.20, 1.32, "(2) Parallel CUC Lookup Step", hdr_h=0.32, title_fs=8.5)
    ax2.text(
        1.98,
        1.74,
        "Given dual prices $(\\lambda_i, \\mu_i)$ & CNC $(b_i, \\tau_i)$\n"
        "Piecewise-parabolic closed-form update:\n"
        "$(\\hat{b}_i, \\vartheta_i) \\leftarrow \\arg\\min \\; \\mathcal{L}_\\rho^{\\mathrm{C}}(\\hat{b}_i, \\vartheta_i)$",
        ha="center",
        va="center",
        fontsize=8.0,
        linespacing=1.38,
        zorder=5,
    )
    _draw_orth_arrow(ax2, [(1.98, 2.88), (1.98, 2.56)], color="#000000", lw=0.9)

    # Right dashed domain: Compute & Network Domain (CNC + Edge Orchestrator)
    ax2.add_patch(Rectangle((8.26, 1.08), 3.52, 3.48, facecolor="#FFFFFF", edgecolor="#000000", lw=0.85, ls="--", zorder=1))
    ax2.text(
        10.02,
        4.56,
        "Compute-Network Domain: CNC & Edge",
        ha="center",
        va="center",
        fontsize=8.8,
        fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.15", facecolor="#FFFFFF", edgecolor="#000000", lw=0.75),
        zorder=3,
    )

    _draw_titled_box(ax2, 8.42, 2.88, 3.20, 1.38, "(3) Coupled Compute-TSN Constraints", hdr_h=0.32, title_fs=8.5)
    ax2.text(
        10.02,
        3.40,
        "Rotated SOC: $f_i t_i^{\\mathrm{c}} \\geq c_i,\\; \\Sigma_i f_i \\leq F_{\\max}$\n"
        "Extended Korst GCL: $o_{j,e} - o_{i,e} - g_{mm'}n_{ij}^e$\n"
        "Q0 Look-Ahead Guard Band ($1-\\omega_{\\mathrm{TT}}$)",
        ha="center",
        va="center",
        fontsize=7.95,
        linespacing=1.56,
        zorder=5,
    )

    _draw_titled_box(ax2, 8.42, 1.24, 3.20, 1.32, "(4) Two-Stage CNC MISOCP Step", hdr_h=0.32, title_fs=8.5)
    ax2.text(
        10.02,
        1.74,
        "Stage A (HiGHS MILP): lock $(b_i, n_{ij}^e)$\n"
        "Stage B (Clarabel SOCP): polish continuous\n"
        "variables $(f_i, t_i^{\\mathrm{c}}, a_i, \\mathbf{o}_i, \\tau_i)$",
        ha="center",
        va="center",
        fontsize=8.0,
        linespacing=1.38,
        zorder=5,
    )
    _draw_orth_arrow(ax2, [(10.02, 2.88), (10.02, 2.56)], color="#000000", lw=0.9)

    # Center coordination zone
    _draw_titled_box(ax2, 4.54, 3.12, 2.92, 1.14, "(5) Dual Multiplier Update", hdr_h=0.30, title_fs=8.5)
    ax2.text(
        6.00,
        3.53,
        "$\\lambda_i \\leftarrow \\lambda_i + \\rho(\\tau_i - \\vartheta_i)$\n"
        "$\\mu_i \\leftarrow \\mu_i + \\rho_b(b_i - \\hat{b}_i)$",
        ha="center",
        va="center",
        fontsize=8.6,
        linespacing=1.42,
        zorder=5,
    )

    cx, cy, dw, dh = 6.00, 1.66, 1.38, 0.58
    diamond = Polygon(
        [(cx, cy + dh), (cx + dw, cy), (cx, cy - dh), (cx - dw, cy)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="#000000",
        linewidth=0.95,
        zorder=3,
    )
    ax2.add_patch(diamond)
    ax2.text(
        cx,
        cy,
        "Dual Consensus?\n$\\max_i|\\tau_i-\\vartheta_i|\\leq\\varepsilon_\\tau$\nand $b_i = \\hat{b}_i$",
        ha="center",
        va="center",
        fontsize=7.85,
        linespacing=1.24,
        zorder=5,
    )

    _draw_orth_arrow(ax2, [(3.58, 1.66), (4.62, 1.66)], color="#1F4E79", lw=1.0)
    ax2.text(
        4.10,
        1.53,
        r"Target $(\hat{b}_i, \vartheta_i)$",
        ha="center",
        va="top",
        fontsize=7.85,
        color="#1F4E79",
        bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )

    _draw_orth_arrow(ax2, [(8.42, 1.66), (7.38, 1.66)], color="#1F4E79", lw=1.0)
    ax2.text(
        7.90,
        1.53,
        r"Actual $(b_i, \tau_i)$",
        ha="center",
        va="top",
        fontsize=7.85,
        color="#1F4E79",
        bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )

    _draw_orth_arrow(ax2, [(6.00, 2.24), (6.00, 3.12)], color="#A61C1C", lw=1.0)
    ax2.text(6.14, 2.68, "No", ha="left", va="center", fontsize=8.0, color="#A61C1C", fontweight="bold")

    _draw_orth_arrow(ax2, [(4.54, 3.68), (3.98, 3.68), (3.98, 2.12), (3.58, 2.12)], color="#A61C1C", lw=0.95, ls="--")
    ax2.text(
        4.14,
        3.80,
        r"Prices $(\lambda_i, \mu_i)$",
        ha="center",
        va="bottom",
        fontsize=7.85,
        color="#A61C1C",
        bbox=dict(boxstyle="square,pad=0.04", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )

    _draw_orth_arrow(ax2, [(7.46, 3.68), (8.02, 3.68), (8.02, 2.12), (8.42, 2.12)], color="#A61C1C", lw=0.95, ls="--")
    ax2.text(
        7.86,
        3.80,
        r"Prices $(\lambda_i, \mu_i)$",
        ha="center",
        va="bottom",
        fontsize=7.85,
        color="#A61C1C",
        bbox=dict(boxstyle="square,pad=0.04", facecolor="#FFFFFF", edgecolor="none"),
        zorder=6,
    )

    # Bottom exact refinement & certificate output box
    ax2.add_patch(Rectangle((0.85, 0.02), 10.30, 0.74, facecolor="#F7F7F7", edgecolor="#000000", lw=0.95, zorder=3))
    _draw_orth_arrow(ax2, [(6.00, 1.08), (6.00, 0.76)], color="#000000", lw=1.05)
    ax2.text(6.15, 0.92, "Yes (or incumbent at iteration cap)", ha="left", va="center", fontsize=7.85, color="#000000")

    ax2.text(
        6.00,
        0.39,
        "(6) Exact SDP Refinement & GCL Zero-Overlap Audit: Output Certified Co-Configuration "
        "$(T_i^*,\\; K_i^*=[K_{x,i}^*, K_{u,i}^*],\\; f_i^*,\\; \\mathrm{GCL})$\n"
        "and Eigenvalue-Verified Positive-Definite Lyapunov Decay Certificate $P_i^* = (\\Sigma_i^*)^{-1} \\succ 0$ "
        "($\\mathcal{A}_{\\mathrm{cl},i}^\\top P_i^* \\mathcal{A}_{\\mathrm{cl},i} \\preceq \\gamma_i^2 P_i^*$)",
        ha="center",
        va="center",
        fontsize=8.15,
        linespacing=1.38,
        color="#000000",
        zorder=5,
    )

    ax2.text(
        6.0,
        -0.46,
        "(b) IEEE 802.1Qcc-aligned CUC-CNC dual-consensus ADMM workflow preserving domain-model privacy between control and network.",
        ha="center",
        va="center",
        fontsize=9.8,
        color="#000000",
    )

    p_png = os.path.join(out_dir, "fig1_timing_and_admm.png")
    p_pdf = os.path.join(out_dir, "fig1_timing_and_admm.pdf")
    p_svg = os.path.join(out_dir, "fig1_timing_and_admm.svg")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    fig.savefig(p_svg, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf, p_svg]


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    plot_fig1_timing_and_admm_en(os.path.join(root, "papers", "point1_ieee", "figures"))
