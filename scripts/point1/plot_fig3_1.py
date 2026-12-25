# -*- coding: utf-8 -*-
"""
研究点一 · 图 3-1 绘制模块：单周期多跳传输与门控消抖时序图 (a) + CUC–CNC 双共识 ADMM 架构流程图 (b)
========================================================================================================
严格对标 IEEE TII (Lu et al., 2023 Fig. 1-2)、IEEE Access (Barzegaran & Pop, 2021 Fig. 3-7)
及北京邮电大学表扬硕士学位论文（潘昊宇 图 1-2、图 3-8、图 3-9）的工科 Visio 矢量制图规范：
  1) 纯白底 + 0.9pt 直角黑实线模块框 + 0.8pt 黑色虚线跨域边界框 + 浅灰细横线表头分隔（零深色海报顶栏、零大圆角卡片）；
  2) (a) 采用四轨工程信号时序图（传感器与上行多跳零等待阶梯 + 边缘 vPLC 计算/缓冲 + 802.1Qbv 门控逻辑脉冲 + 执行器零阶保持阶跃波形）；
  3) (b) 采用标准跨域框图 + 菱形收敛判据节点 + 正交折线单向反馈箭头；
  4) 全图统一中文宋体（SimSun）+ STIX LaTeX 斜体数学符号，同步输出矢量 `.pdf`、可转形状矢量 `.svg` 与 `300 DPI .png`。
"""
import os
from typing import List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import numpy as np


def _draw_titled_box(ax, x: float, y: float, w: float, h: float, title: str,
                     hdr_h: float = 0.34, hdr_fill: str = "#EFEFEF", body_fill: str = "#FFFFFF",
                     lw: float = 0.95, title_fs: float = 9.4, zorder: int = 3):
    """绘制北邮表扬论文/Visio 风格直角分栏模块框（细黑线外框 + 浅灰窄表头 + 纯白内容区）。"""
    rect_body = Rectangle((x, y), w, h, facecolor=body_fill, edgecolor="#000000", linewidth=lw, zorder=zorder)
    rect_hdr = Rectangle((x, y + h - hdr_h), w, hdr_h, facecolor=hdr_fill, edgecolor="#000000", linewidth=lw, zorder=zorder + 1)
    ax.add_patch(rect_body)
    ax.add_patch(rect_hdr)
    ax.text(x + w / 2.0, y + h - hdr_h / 2.0, title, ha="center", va="center",
            fontsize=title_fs, fontweight="bold", color="#000000", zorder=zorder + 2)


def _draw_orth_arrow(ax, pts: List[tuple], color: str = "#000000", lw: float = 0.95,
                     ls: str = "-", head_len: float = 0.13, head_w: float = 0.085, zorder: int = 5):
    """绘制带实心三角箭头的正交折线连接线。"""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    ax.plot(xs[:-1], ys[:-1], color=color, linewidth=lw, linestyle=ls, solid_capstyle="projecting", zorder=zorder)
    x0, y0 = pts[-2]
    x1, y1 = pts[-1]
    dx, dy = x1 - x0, y1 - y0
    L = float(np.hypot(dx, dy))
    if L < 1e-9:
        return
    ux, uy = dx / L, dy / L
    bx, by = x1 - head_len * ux, y1 - head_len * uy
    ax.plot([x0, bx], [y0, by], color=color, linewidth=lw, linestyle=ls, zorder=zorder)
    px, py = -uy * head_w, ux * head_w
    tri = Polygon([(x1, y1), (bx + px, by + py), (bx - px, by - py)],
                  closed=True, facecolor=color, edgecolor=color, linewidth=0.5, zorder=zorder + 1)
    ax.add_patch(tri)


def _draw_dim_arrow(ax, x0: float, x1: float, y: float, text: str, color: str = "#000000",
                    fs: float = 9.0, tick_h: float = 0.10):
    """绘制工程制图双向尺寸标注线 |<--- label --->|。"""
    ax.plot([x0, x0], [y - tick_h, y + tick_h], color=color, lw=0.85, zorder=4)
    ax.plot([x1, x1], [y - tick_h, y + tick_h], color=color, lw=0.85, zorder=4)
    ax.annotate("", xy=(x1, y), xytext=(x0, y),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0), zorder=4)
    ax.text((x0 + x1) / 2.0, y, text, ha="center", va="center", fontsize=fs, color=color,
            bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF", edgecolor="none"), zorder=5)


def plot_fig3_1_timing_and_admm(out_dir: str) -> List[str]:
    plt.rcParams["font.sans-serif"] = ["SimSun", "Songti SC", "Microsoft YaHei", "SimHei"]
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["pdf.fonttype"] = 42
    plt.rcParams["ps.fonttype"] = 42

    fig = plt.figure(figsize=(11.6, 8.3), dpi=300, facecolor="#FFFFFF")

    # =========================================================================
    # 子图 (a)：单周期四轨工程信号与门控消抖时序图
    # =========================================================================
    ax1 = fig.add_axes([0.04, 0.555, 0.92, 0.415])
    ax1.set_xlim(0.0, 12.0)
    ax1.set_ylim(-0.72, 4.75)
    ax1.axis("off")

    # 外围 1.0pt 闭合直角黑实线图框
    ax1.add_patch(Rectangle((0.02, -0.32), 11.96, 5.02, facecolor="#FFFFFF", edgecolor="#000000", lw=1.0, zorder=0))

    # 关键时刻横坐标
    x_lbl = 1.95
    t_samp = 2.35       # t_{i,k} = k T_i + a_i
    t_up1 = 2.68        # k T_i + o_{i,1}^{up}
    t_edge = 4.30       # 上行多跳抵达边缘服务器
    t_exec_end = 5.95   # 当拍实际计算完成（早于 WCET 预算）
    t_dn1 = 7.05        # k T_i + o_{i,1}^{dn}（下行首跳门控准时开启）
    t_act = 8.65        # t_{i,k} + \tau_i（执行器同步锁存生效）
    t_next = 11.35      # t_{i,k} + T_i（下一周期采样）

    # 左侧四条物理轨道标题与分隔细虚线
    track_ys = [3.48, 2.52, 1.56, 0.52]
    track_names = [
        "传感与上行 TSN\n(零等待转发)",
        "边缘服务器 vPLC\n(速率配额计算)",
        "下行 802.1Qbv\n首跳门控脉冲",
        "执行器控制量\n" + r"零阶保持 $u_i(t)$",
    ]
    ax1.plot([x_lbl, x_lbl], [0.02, 4.05], color="#000000", lw=0.8, zorder=2)
    for ty in (3.00, 2.04, 1.06):
        ax1.plot([0.08, 11.88], [ty, ty], color="#D0D0D0", lw=0.65, ls=":", zorder=1)
    for ty, tname in zip(track_ys, track_names):
        ax1.text(x_lbl / 2.0 + 0.03, ty, tname, ha="center", va="center", fontsize=8.9, color="#000000")

    # 关键时刻纵向投影虚线
    for tx, col_v in [
        (t_samp, "#333333"), (t_up1, "#777777"), (t_edge, "#777777"),
        (t_dn1, "#1F4E79"), (t_act, "#A61C1C"), (t_next, "#333333"),
    ]:
        ax1.plot([tx, tx], [0.04, 4.05], color=col_v, lw=0.8 if tx not in (t_samp, t_act, t_next) else 0.95,
                 ls="--", zorder=1)

    # 顶部双层工程尺寸标注
    _draw_dim_arrow(ax1, t_samp, t_next, 4.48, r"单控制周期 $T_i$（谐波候选 $T_m \in \mathcal{T}$）", color="#000000", fs=9.1)
    _draw_dim_arrow(ax1, t_samp, t_act, 4.08, r"确定性闭环总时延 $\tau_i$（由门控消抖固定为常数）", color="#A61C1C", fs=8.9)

    # --- Track 1: 采样脉冲 + 上行多跳零等待帧块 ---
    y1 = 3.24
    h_blk = 0.46
    _draw_orth_arrow(ax1, [(t_samp, y1), (t_samp, y1 + 0.52)], color="#000000", lw=1.05, head_len=0.11, head_w=0.065)
    ax1.add_patch(Rectangle((t_samp, y1), t_up1 - t_samp, h_blk, facecolor="#F2F2F2", edgecolor="#000000", lw=0.8, zorder=3))
    up_hops = np.linspace(t_up1, t_edge, 4)
    hop_labels_up = [r"$e_{i,1}^{\mathrm{up}}$", r"$\cdots$", r"$e_{i,H}^{\mathrm{up}}$"]
    for h_i in range(3):
        ax1.add_patch(Rectangle(
            (up_hops[h_i], y1), up_hops[h_i + 1] - up_hops[h_i], h_blk,
            facecolor="#D9E2F3", edgecolor="#000000", lw=0.8, hatch="///" if h_i != 1 else "", zorder=3,
        ))
        ax1.text((up_hops[h_i] + up_hops[h_i + 1]) / 2.0, y1 + h_blk / 2.0, hop_labels_up[h_i],
                 ha="center", va="center", fontsize=8.3,
                 bbox=dict(boxstyle="square,pad=0.10", facecolor="#FFFFFF", edgecolor="none", alpha=0.96), zorder=4)

    # --- Track 2: 边缘计算实际执行 + 网卡门控前等待缓冲 ---
    y2 = 2.26
    ax1.add_patch(Rectangle((t_edge, y2), t_exec_end - t_edge, h_blk,
                            facecolor="#FCE4D6", edgecolor="#000000", lw=0.85, hatch="///", zorder=3))
    ax1.text((t_edge + t_exec_end) / 2.0, y2 + h_blk / 2.0,
             r"实际计算 $d_{i,k}^{\mathrm{exec}}$", ha="center", va="center", fontsize=8.4,
             bbox=dict(boxstyle="square,pad=0.11", facecolor="#FFFFFF", edgecolor="none", alpha=0.96), zorder=4)

    ax1.add_patch(Rectangle((t_exec_end, y2), t_dn1 - t_exec_end, h_blk,
                            facecolor="#FAFAFA", edgecolor="#555555", lw=0.85, ls="--", zorder=3))
    ax1.text((t_exec_end + t_dn1) / 2.0, y2 + h_blk / 2.0,
             "网卡等待下行门", ha="center", va="center", fontsize=8.1, color="#333333", zorder=4)
    _draw_dim_arrow(ax1, t_edge, t_dn1, y2 + h_blk + 0.14,
                    r"预留计算预算 $t_i^{\mathrm{c}} \geq c_i / f_i$（吸收计算抖动）", color="#333333", fs=8.0, tick_h=0.07)

    # --- Track 3: 下行首跳 802.1Qbv Q7 门控方波脉冲 + 下行多跳帧块 ---
    y3_low = 1.28
    y3_high = 1.74
    dn_hops = np.linspace(t_dn1, t_act, 4)
    w_gate_open = float(dn_hops[1] - dn_hops[0])
    gx = [t_samp - 0.15, t_dn1, t_dn1, t_dn1 + w_gate_open, t_dn1 + w_gate_open, t_next + 0.15]
    gy = [y3_low, y3_low, y3_high, y3_high, y3_low, y3_low]
    ax1.fill_between([t_dn1, t_dn1 + w_gate_open], y3_low, y3_high, color="#D9E2F3", hatch="///", alpha=0.85, zorder=2)
    ax1.plot(gx, gy, color="#1F4E79", lw=1.35, zorder=4)
    ax1.text(t_dn1 - 0.14, y3_low + 0.06, "Q7 关 (0)", ha="right", va="bottom", fontsize=7.8, color="#555555")
    ax1.text(t_dn1 + w_gate_open / 2.0 + 0.04, y3_high + 0.06, "Q7 开 (1)", ha="center", va="bottom",
             fontsize=7.9, color="#1F4E79", fontweight="bold",
             bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none"), zorder=5)
    ax1.text(t_dn1 + w_gate_open / 2.0, (y3_low + y3_high) / 2.0, r"$e_{i,1}^{\mathrm{dn}}$",
             ha="center", va="center", fontsize=8.1,
             bbox=dict(boxstyle="square,pad=0.08", facecolor="#FFFFFF", edgecolor="none", alpha=0.95), zorder=5)

    hop_labels_dn = [r"$e_{i,1}^{\mathrm{dn}}$", r"$\cdots$", r"$e_{i,H'}^{\mathrm{dn}}$"]
    for h_i in range(1, 3):
        ax1.add_patch(Rectangle(
            (dn_hops[h_i], y3_low), dn_hops[h_i + 1] - dn_hops[h_i], y3_high - y3_low,
            facecolor="#EAEFF7", edgecolor="#000000", lw=0.8, zorder=3,
        ))
        ax1.text((dn_hops[h_i] + dn_hops[h_i + 1]) / 2.0, (y3_low + y3_high) / 2.0, hop_labels_dn[h_i],
                 ha="center", va="center", fontsize=8.1, zorder=4)

    # --- Track 4: 执行器零阶保持阶跃控制波形 u_i(t) ---
    y4_base = 0.20
    y4_old = 0.42
    y4_new = 0.80
    ax1.fill_between([t_samp, t_act], y4_base, y4_old, color="#EDEDED", zorder=2)
    ax1.fill_between([t_act, t_next], y4_base, y4_new, color="#E2EFDA", zorder=2)
    wx = [t_samp - 0.15, t_act, t_act, t_next + 0.15]
    wy = [y4_old, y4_old, y4_new, y4_new]
    ax1.plot(wx, wy, color="#000000", lw=1.35, zorder=4)
    ax1.text((t_samp + t_act) / 2.0, (y4_base + y4_old) / 2.0 + 0.12,
             r"保持上一拍指令 $u_i(k-1)$", ha="center", va="bottom", fontsize=8.5, color="#222222", zorder=5)
    ax1.text((t_act + t_next) / 2.0, (y4_base + y4_new) / 2.0 + 0.02,
             r"新指令 $u_i(k) = -K_{x,i}x_i(k) - K_{u,i}u_i(k-1)$",
             ha="center", va="center", fontsize=8.4, color="#000000", zorder=5)

    # 底部时间坐标轴 t
    _draw_orth_arrow(ax1, [(t_samp - 0.22, 0.04), (11.75, 0.04)], color="#000000", lw=1.0, head_len=0.14, head_w=0.07)
    ax1.text(11.82, 0.04, r"$t$", ha="left", va="center", fontsize=10.0)
    ticks_info = [
        (t_samp, r"$t_{i,k}=kT_i+a_i$", "#000000"),
        (t_up1,  r"$kT_i+o_{i,1}^{\mathrm{up}}$", "#444444"),
        (t_dn1,  r"$kT_i+o_{i,1}^{\mathrm{dn}}$", "#1F4E79"),
        (t_act,  r"$t_{i,k}+\tau_i$", "#A61C1C"),
        (t_next, r"$t_{i,k}+T_i$", "#000000"),
    ]
    for tx, tlab, tcol in ticks_info:
        ax1.plot([tx, tx], [-0.03, 0.09], color=tcol, lw=0.95, zorder=4)
    ax1.text(t_samp - 0.12, -0.17, r"$t_{i,k}=kT_i+a_i$", ha="center", va="center", fontsize=8.6, color="#000000")
    ax1.text(t_up1 + 0.36, -0.17, r"$kT_i+o_{i,1}^{\mathrm{up}}$", ha="center", va="center", fontsize=8.4, color="#444444")
    ax1.text(t_dn1, -0.17, r"$kT_i+o_{i,1}^{\mathrm{dn}}$", ha="center", va="center", fontsize=8.6, color="#1F4E79")
    ax1.text(t_act, -0.17, r"$t_{i,k}+\tau_i$", ha="center", va="center", fontsize=8.8, color="#A61C1C")
    ax1.text(t_next, -0.17, r"$t_{i,k}+T_i$", ha="center", va="center", fontsize=8.6, color="#000000")

    ax1.text(6.0, -0.54, "(a) 单周期多跳零等待传输、下行门控消抖与增广控制律切换时序。",
             ha="center", va="center", fontsize=10.5, color="#000000")

    # =========================================================================
    # 子图 (b)：对齐 IEEE 802.1Qcc 的跨域 CUC–CNC 双共识 ADMM 协同配置框图
    # =========================================================================
    ax2 = fig.add_axes([0.04, 0.055, 0.92, 0.455])
    ax2.set_xlim(0.0, 12.0)
    ax2.set_ylim(-0.65, 4.85)
    ax2.axis("off")

    ax2.add_patch(Rectangle((0.02, -0.22), 11.96, 4.98, facecolor="#FFFFFF", edgecolor="#000000", lw=1.0, zorder=0))

    # --- 左侧虚线域：控制域 CUC ---
    ax2.add_patch(Rectangle((0.24, 1.08), 3.44, 3.48, facecolor="#FFFFFF", edgecolor="#000000", lw=0.85, ls="--", zorder=1))
    ax2.text(1.96, 4.56, "控制域：集中式用户配置器 (CUC)", ha="center", va="center", fontsize=9.2, fontweight="bold",
             bbox=dict(boxstyle="square,pad=0.16", facecolor="#FFFFFF", edgecolor="#000000", lw=0.75), zorder=3)

    _draw_titled_box(ax2, 0.44, 2.88, 3.04, 1.38, "① 离线双 LMI 控制制表", hdr_h=0.32)
    ax2.text(1.96, 3.41,
             "动力学 $(A_i, B_i, W_{c,i})$ 与契约 $(\\chi_i, \\epsilon_i^{\\mathrm{tol}}, \\bar{u}_i)$\n"
             "求解凸 SDP $\\mathcal{S}_i(T_m, \\vartheta)$ 生成离线表\n"
             "$J_i^*(T_m, \\vartheta)$ 与容忍上界 $\\vartheta_i^{\\max}(T_m)$",
             ha="center", va="center", fontsize=8.25, linespacing=1.42, zorder=5)

    _draw_titled_box(ax2, 0.44, 1.24, 3.04, 1.32, "② 在线并行查表步 (式 3-16)", hdr_h=0.32)
    ax2.text(1.96, 1.74,
             "按当前乘子 $(\\lambda_i, \\mu_i)$ 与参考 $(b_i, \\tau_i)$\n"
             "单回路分段抛物线闭式极小化：\n"
             "$(\\hat{b}_i, \\vartheta_i) \\leftarrow \\arg\\min \\; \\mathcal{L}_\\rho^{\\mathrm{C}}(\\hat{b}_i, \\vartheta_i)$",
             ha="center", va="center", fontsize=8.25, linespacing=1.42, zorder=5)
    _draw_orth_arrow(ax2, [(1.96, 2.88), (1.96, 2.56)], color="#000000", lw=0.9)

    # --- 右侧虚线域：网络与边缘算力域 CNC ---
    ax2.add_patch(Rectangle((8.32, 1.08), 3.44, 3.48, facecolor="#FFFFFF", edgecolor="#000000", lw=0.85, ls="--", zorder=1))
    ax2.text(10.04, 4.56, "算网域：CNC 与边缘编排器", ha="center", va="center", fontsize=9.2, fontweight="bold",
             bbox=dict(boxstyle="square,pad=0.16", facecolor="#FFFFFF", edgecolor="#000000", lw=0.75), zorder=3)

    _draw_titled_box(ax2, 8.52, 2.88, 3.04, 1.38, "③ 算网耦合约束建模", hdr_h=0.32)
    ax2.text(10.04, 3.41,
             "• 边缘算力旋转锥：$f_i t_i^{\\mathrm{c}} \\geq c_i,\\; \\sum_i f_i \\leq F_{\\max}$\n"
             "• 扩展 Korst 门控防冲突：$o_{j,e} - o_{i,e} - g_{mm'}n_{ij}^e$\n"
             "• 背景流 Q0 尾端前瞻闭门保护 ($1-\\omega_{\\mathrm{TT}}$)",
             ha="center", va="center", fontsize=8.15, linespacing=1.42, zorder=5)

    _draw_titled_box(ax2, 8.52, 1.24, 3.04, 1.32, "④ 两阶段 MISOCP 编排 (式 3-17)", hdr_h=0.32)
    ax2.text(10.04, 1.74,
             "Stage A 整数搜索锁定 $(b_i, n_{ij}^e)$\n"
             "Stage B 内点精确锥精修连续变量\n"
             "输出实际排表 $(b_i, f_i, \\mathbf{s}_i, \\tau_i)$",
             ha="center", va="center", fontsize=8.25, linespacing=1.42, zorder=5)
    _draw_orth_arrow(ax2, [(10.04, 2.88), (10.04, 2.56)], color="#000000", lw=0.9)

    # --- 中间共识协调区：对偶乘子更新框 + 菱形收敛判定节点 ---
    _draw_titled_box(ax2, 4.54, 3.12, 2.92, 1.14, "⑤ 对偶乘子更新", hdr_h=0.30)
    ax2.text(6.00, 3.53,
             "$\\lambda_i \\leftarrow \\lambda_i + \\rho(\\tau_i - \\vartheta_i)$\n"
             "$\\mu_i \\leftarrow \\mu_i + \\rho_b(b_i - \\hat{b}_i)$",
             ha="center", va="center", fontsize=8.8, linespacing=1.45, zorder=5)

    # 标准流程图菱形收敛判据节点
    cx, cy, dw, dh = 6.00, 1.66, 1.36, 0.58
    diamond = Polygon([(cx, cy + dh), (cx + dw, cy), (cx, cy - dh), (cx - dw, cy)],
                      closed=True, facecolor="#FFFFFF", edgecolor="#000000", linewidth=0.95, zorder=3)
    ax2.add_patch(diamond)
    ax2.text(cx, cy,
             "共识收敛判据\n$\\max_i|\\tau_i-\\vartheta_i|\\leq\\varepsilon_\\tau$\n且 $b_i = \\hat{b}_i$ ?",
             ha="center", va="center", fontsize=8.1, linespacing=1.26, zorder=5)

    # 下通道（y=1.66）：CUC / CNC -> 菱形判据（无交叉直线）
    _draw_orth_arrow(ax2, [(3.48, 1.66), (4.64, 1.66)], color="#1F4E79", lw=1.0)
    ax2.text(4.12, 1.54, r"期望 $(\hat{b}_i, \vartheta_i)$", ha="center", va="top", fontsize=8.1, color="#1F4E79",
             bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    _draw_orth_arrow(ax2, [(8.52, 1.66), (7.36, 1.66)], color="#1F4E79", lw=1.0)
    ax2.text(7.88, 1.54, r"实际 $(b_i, \tau_i)$", ha="center", va="top", fontsize=8.1, color="#1F4E79",
             bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    # 菱形 "否" -> 向上进 ⑤ 对偶乘子更新 -> 上通道（y=2.12）回传 CUC 与 CNC（全程零交叉）
    _draw_orth_arrow(ax2, [(6.00, 2.24), (6.00, 3.12)], color="#A61C1C", lw=1.0)
    ax2.text(6.14, 2.68, "否 (未收敛)", ha="left", va="center", fontsize=8.0, color="#A61C1C")

    _draw_orth_arrow(ax2, [(4.54, 3.68), (3.96, 3.68), (3.96, 2.12), (3.48, 2.12)], color="#A61C1C", lw=0.95, ls="--")
    ax2.text(4.14, 3.80, r"乘子 $(\lambda_i, \mu_i)$", ha="center", va="bottom", fontsize=8.1, color="#A61C1C",
             bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    _draw_orth_arrow(ax2, [(7.46, 3.68), (8.04, 3.68), (8.04, 2.12), (8.52, 2.12)], color="#A61C1C", lw=0.95, ls="--")
    ax2.text(7.86, 3.80, r"乘子 $(\lambda_i, \mu_i)$", ha="center", va="bottom", fontsize=8.1, color="#A61C1C",
             bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none"), zorder=6)

    # --- 底部终检与跨章输出框 ---
    ax2.add_patch(Rectangle((1.10, 0.02), 9.80, 0.74, facecolor="#F7F7F7", edgecolor="#000000", lw=0.95, zorder=3))
    _draw_orth_arrow(ax2, [(6.00, 1.08), (6.00, 0.76)], color="#000000", lw=1.05)
    ax2.text(6.15, 0.92, "是（或达轮次上限取最优可行解）", ha="left", va="center", fontsize=8.0, color="#000000")

    ax2.text(6.00, 0.39,
             "⑥ 终局精确 SDP 增益重解与门控零重叠终检：输出全局配置 "
             "$(T_i^*,\\; K_i^*=[K_{x,i}^*, K_{u,i}^*],\\; f_i^*,\\; \\mathrm{GCL})$\n"
             "及经衰减不等式特征值核验的正定李雅普诺夫矩阵 $P_i^* = (\\Sigma_i^*)^{-1} \\succ 0$（传递至第 4、5 章动态调度与增量重配）",
             ha="center", va="center", fontsize=8.45, linespacing=1.42, color="#000000", zorder=5)

    ax2.text(6.0, -0.46, "(b) 对齐 IEEE 802.1Qcc 架构的 CUC–CNC 双共识 ADMM 协同配置流程（CUC 与 CNC 无需共享内部动力学与拓扑模型）。",
             ha="center", va="center", fontsize=10.5, color="#000000")

    p_png = os.path.join(out_dir, "fig3_1_timing_admm.png")
    p_pdf = os.path.join(out_dir, "fig3_1_timing_admm.pdf")
    p_svg = os.path.join(out_dir, "fig3_1_timing_admm.svg")
    fig.savefig(p_png, bbox_inches="tight", dpi=300)
    fig.savefig(p_pdf, bbox_inches="tight")
    fig.savefig(p_svg, bbox_inches="tight")
    plt.close(fig)
    return [p_png, p_pdf, p_svg]


if __name__ == "__main__":
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    plot_fig3_1_timing_and_admm(os.path.join(root, "figures", "point1"))
