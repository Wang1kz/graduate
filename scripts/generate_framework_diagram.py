import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False


def draw_box(ax, x, y, w, h, facecolor, edgecolor, lw=1.5, radius=0.015, alpha=1.0, zorder=2):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle=f"round,pad=0.004,rounding_size={radius}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder
    )
    ax.add_patch(patch)
    return patch


def main():
    fig, ax = plt.subplots(figsize=(14, 8.2), dpi=220)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    # 配色方案（学术深蓝 + 青蓝 + 琥珀金桥梁）
    c_navy = "#1B365D"
    c_navy_light = "#F0F4F9"
    c_navy_border = "#3B6291"

    c_teal = "#165B68"
    c_teal_light = "#EEF6F7"
    c_teal_border = "#2E8392"

    c_gold_bg = "#FFF8E7"
    c_gold_border = "#D9822B"
    c_gold_text = "#9C5100"

    c_top_bg = "#13294B"
    c_bot_bg = "#F5F7FA"
    c_bot_border = "#9AA8B8"

    # ==================== 1. 顶层目标横幅 ====================
    draw_box(ax, 0.04, 0.855, 0.92, 0.11, facecolor=c_top_bg, edgecolor=c_top_bg, radius=0.018)
    ax.text(
        0.50, 0.928,
        "工业应用确定性网算控调度研究",
        ha="center", va="center", fontsize=16.5, fontweight="bold", color="#FFFFFF", zorder=4
    )
    ax.text(
        0.50, 0.883,
        "核心立意：从“单段网络传输确定性”走向“端到端应用确定性”  |  破除串行分开调度，实现闭环稳定裕度与跟踪误差有界保障",
        ha="center", va="center", fontsize=10.5, color="#DCE6F2", zorder=4
    )

    # 顶层向下直角分叉连线（完全避开文字重叠）
    ax.plot([0.50, 0.50], [0.855, 0.830], color="#4A6583", lw=2.0, zorder=3)
    ax.plot([0.235, 0.765], [0.830, 0.830], color="#4A6583", lw=2.0, zorder=3)
    ax.annotate(
        "", xy=(0.235, 0.792), xytext=(0.235, 0.831),
        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.50", lw=2.0, color="#4A6583"),
        zorder=3
    )
    ax.annotate(
        "", xy=(0.765, 0.792), xytext=(0.765, 0.831),
        arrowprops=dict(arrowstyle="-|>,head_width=0.35,head_length=0.50", lw=2.0, color="#4A6583"),
        zorder=3
    )
    draw_box(ax, 0.115, 0.816, 0.24, 0.028, facecolor="#FFFFFF", edgecolor=c_navy_border, lw=1.1, radius=0.008, zorder=4)
    ax.text(0.235, 0.830, "第一阶段：业务部署期（静态基准）", ha="center", va="center",
            fontsize=9.5, fontweight="bold", color=c_navy, zorder=5)
    draw_box(ax, 0.645, 0.816, 0.24, 0.028, facecolor="#FFFFFF", edgecolor=c_teal_border, lw=1.1, radius=0.008, zorder=4)
    ax.text(0.765, 0.830, "第二阶段：生产运行期（动态抗扰）", ha="center", va="center",
            fontsize=9.5, fontweight="bold", color=c_teal, zorder=5)

    # ==================== 2. 左侧模块：研究点一 ====================
    lx, ly, lw_box, lh_box = 0.035, 0.155, 0.400, 0.635
    draw_box(ax, lx, ly, lw_box, lh_box, facecolor=c_navy_light, edgecolor=c_navy_border, lw=1.8, radius=0.018)
    # 左标题栏
    draw_box(ax, lx, ly + lh_box - 0.075, lw_box, 0.075, facecolor=c_navy, edgecolor=c_navy, radius=0.015, zorder=3)
    ax.text(
        lx + lw_box / 2, ly + lh_box - 0.038,
        "研究点一（第3章）：面向TSN的网算控静态联合调度",
        ha="center", va="center", fontsize=12, fontweight="bold", color="#FFFFFF", zorder=4
    )

    # 场景说明条
    draw_box(ax, lx + 0.018, 0.64, lw_box - 0.036, 0.058, facecolor="#FFFFFF", edgecolor="#C5D4E6", lw=1.1, radius=0.01, zorder=3)
    ax.text(lx + lw_box / 2, 0.669,
            "场景特征：周期性标称控制业务 · 聚焦车间多跳 TSN 门控网络与边缘算力池",
            ha="center", va="center", fontsize=9.3, color="#243B53", fontweight="bold", zorder=4)

    # 三维同步决策变量框
    ax.text(lx + 0.02, 0.612, "● 三维同步联合调度变量（非串行切分）：", ha="left", va="center",
            fontsize=9.8, fontweight="bold", color=c_navy, zorder=4)

    pill_y = [0.542, 0.478, 0.414]
    pill_labels_left = [
        ("【控维】", "采样控制周期 T_i  +  状态反馈增益矩阵 K_i", "#E3EDF8", "#2B5B84"),
        ("【算维】", "边缘服务器确定性计算速率配额 f_i", "#E3EDF8", "#2B5B84"),
        ("【网维】", "多跳 TSN 路径各端口门控开启时隙偏移 s_i", "#E3EDF8", "#2B5B84"),
    ]
    for py, (tag, desc, bg, bd) in zip(pill_y, pill_labels_left):
        draw_box(ax, lx + 0.02, py, lw_box - 0.04, 0.050, facecolor="#FFFFFF", edgecolor=bd, lw=1.2, radius=0.008, zorder=3)
        ax.text(lx + 0.032, py + 0.025, tag, ha="left", va="center", fontsize=9.5, fontweight="bold", color=c_navy, zorder=4)
        ax.text(lx + 0.105, py + 0.025, desc, ha="left", va="center", fontsize=9.3, color="#1F2933", zorder=4)

    # 耦合核心框
    draw_box(ax, lx + 0.018, 0.285, lw_box - 0.036, 0.108, facecolor="#FFFFFF", edgecolor=c_navy_border, lw=1.3, radius=0.01, zorder=3)
    ax.text(lx + lw_box / 2, 0.368, "非可分多维耦合机理", ha="center", va="center",
            fontsize=9.8, fontweight="bold", color=c_navy, zorder=4)
    ax.text(lx + lw_box / 2, 0.332,
            "三维变量共同嵌入闭环增广状态转移矩阵 A_cl(T_i, K_i, f_i, s_i)",
            ha="center", va="center", fontsize=9.0, color="#334E68", zorder=4)
    ax.text(lx + lw_box / 2, 0.303,
            "联立离散李雅普诺夫误差协方差界与超帧无冲突门控约束",
            ha="center", va="center", fontsize=9.0, color="#334E68", zorder=4)

    # 求解算法框
    draw_box(ax, lx + 0.018, 0.175, lw_box - 0.036, 0.090, facecolor="#DCE8F5", edgecolor=c_navy_border, lw=1.2, radius=0.01, zorder=3)
    ax.text(lx + lw_box / 2, 0.238, "联合求解方法：增广拉格朗日对偶协同（ADMM）",
            ha="center", va="center", fontsize=9.6, fontweight="bold", color=c_navy, zorder=4)
    ax.text(lx + lw_box / 2, 0.200,
            "以对偶乘子 λ_i, μ_i 驱动 LMI 控制整定与 MISOCP 算网编排交替收敛",
            ha="center", va="center", fontsize=8.8, color="#243B53", zorder=4)

    # ==================== 3. 中间跨章桥梁 ====================
    bx, by, bw, bh = 0.456, 0.365, 0.088, 0.215
    draw_box(ax, bx, by, bw, bh, facecolor=c_gold_bg, edgecolor=c_gold_border, lw=1.8, radius=0.012, zorder=5)
    ax.text(bx + bw / 2, by + bh - 0.032, "动静递进桥梁", ha="center", va="center",
            fontsize=9.5, fontweight="bold", color=c_gold_text, zorder=6)
    ax.text(bx + bw / 2, by + 0.092, "传递静态基准\n(T_i*, τ_i*)\n与闭环李雅普诺夫矩阵\nP_i* (正定)",
            ha="center", va="center", fontsize=8.7, fontweight="bold", color="#7A3E00", zorder=6)

    # 清晰展示“左框 -> 桥梁 -> 右框”的传递箭头
    ax.annotate(
        "", xy=(0.565, 0.605), xytext=(0.435, 0.605),
        arrowprops=dict(arrowstyle="-|>,head_width=0.42,head_length=0.65", lw=2.3, color=c_gold_border),
        zorder=4
    )
    ax.annotate(
        "", xy=(0.565, 0.335), xytext=(0.435, 0.335),
        arrowprops=dict(arrowstyle="-|>,head_width=0.42,head_length=0.65", lw=2.3, color=c_gold_border),
        zorder=4
    )

    # ==================== 4. 右侧模块：研究点二 ====================
    rx, ry, rw_box, rh_box = 0.565, 0.155, 0.400, 0.635
    draw_box(ax, rx, ry, rw_box, rh_box, facecolor=c_teal_light, edgecolor=c_teal_border, lw=1.8, radius=0.018)
    # 右标题栏
    draw_box(ax, rx, ry + rh_box - 0.075, rw_box, 0.075, facecolor=c_teal, edgecolor=c_teal, radius=0.015, zorder=3)
    ax.text(
        rx + rw_box / 2, ry + rh_box - 0.038,
        "研究点二（第4章）：随机扰动下网算控动态联合调度",
        ha="center", va="center", fontsize=12, fontweight="bold", color="#FFFFFF", zorder=4
    )

    # 场景说明条
    draw_box(ax, rx + 0.018, 0.64, rw_box - 0.036, 0.058, facecolor="#FFFFFF", edgecolor="#B8DCE2", lw=1.1, radius=0.01, zorder=3)
    ax.text(rx + rw_box / 2, 0.669,
            "场景特征：混部AI算力争用 F(k) · 突发背景流量 B(k) · 物理外力随机冲击",
            ha="center", va="center", fontsize=9.3, color="#1D3E45", fontweight="bold", zorder=4)

    # 三维同步决策变量框
    ax.text(rx + 0.02, 0.612, "● 三维在线同步调度变量（单拍闭环互济）：", ha="left", va="center",
            fontsize=9.8, fontweight="bold", color=c_teal, zorder=4)

    pill_labels_right = [
        ("【控维】", "按需闭环触发指示 γ_i(k)  +  在线控制输入 u_i(k)", "#E2F2F5", "#2E8392"),
        ("【算维】", "瞬时边缘算力与迭代求解精度配额 α_i(k)", "#E2F2F5", "#2E8392"),
        ("【网维】", "动态传输带宽 / 高优弹性时隙配额 β_i(k)", "#E2F2F5", "#2E8392"),
    ]
    for py, (tag, desc, bg, bd) in zip(pill_y, pill_labels_right):
        draw_box(ax, rx + 0.02, py, rw_box - 0.04, 0.050, facecolor="#FFFFFF", edgecolor=bd, lw=1.2, radius=0.008, zorder=3)
        ax.text(rx + 0.032, py + 0.025, tag, ha="left", va="center", fontsize=9.5, fontweight="bold", color=c_teal, zorder=4)
        ax.text(rx + 0.105, py + 0.025, desc, ha="left", va="center", fontsize=9.3, color="#1F2933", zorder=4)

    # 耦合核心框
    draw_box(ax, rx + 0.018, 0.285, rw_box - 0.036, 0.108, facecolor="#FFFFFF", edgecolor=c_teal_border, lw=1.3, radius=0.01, zorder=3)
    ax.text(rx + rw_box / 2, 0.368, "非可分多维耦合机理", ha="center", va="center",
            fontsize=9.8, fontweight="bold", color=c_teal, zorder=4)
    ax.text(rx + rw_box / 2, 0.332,
            "以 V_i(e) = e^T P_i* e 为标尺构建一步控制李雅普诺夫衰减约束(CLF)",
            ha="center", va="center", fontsize=9.0, color="#264B52", zorder=4)
    ax.text(rx + rw_box / 2, 0.303,
            "控侧静默主动清零算网乘积负载 γ_i·α_i，算网联手压低危急回路时延残差",
            ha="center", va="center", fontsize=9.0, color="#264B52", zorder=4)

    # 求解算法框
    draw_box(ax, rx + 0.018, 0.175, rw_box - 0.036, 0.090, facecolor="#D6ECEF", edgecolor=c_teal_border, lw=1.2, radius=0.01, zorder=3)
    ax.text(rx + rw_box / 2, 0.238, "联合求解方法：透视凸化重构 + 紧凑二阶锥规划（SOCP）",
            ha="center", va="center", fontsize=9.6, fontweight="bold", color=c_teal, zorder=4)
    ax.text(rx + rw_box / 2, 0.200,
            "消除离散-连续乘积非凸性，亚毫秒级一步同步解出 (γ_i*, u_i*, α_i*, β_i*)",
            ha="center", va="center", fontsize=8.8, color="#1D3E45", zorder=4)

    # ==================== 5. 底部验证底座 ====================
    draw_box(ax, 0.04, 0.03, 0.92, 0.092, facecolor=c_bot_bg, edgecolor=c_bot_border, lw=1.4, radius=0.015)
    ax.text(
        0.50, 0.092,
        "统一纯仿真实验验证底座（Python 离散事件算网模拟 + 多回路状态空间控制闭环）",
        ha="center", va="center", fontsize=10.8, fontweight="bold", color="#1F2933", zorder=4
    )
    ax.text(
        0.50, 0.055,
        "核心对比结论：全面对比“传统三步串行分开调度”、“两维半融合方案”与“本文三维联合调度”，验证最大准入业务数提升与动态零超差保障",
        ha="center", va="center", fontsize=9.4, color="#4A5568", zorder=4
    )

    # 左右模块指向底部验证底座的箭头
    ax.annotate("", xy=(0.245, 0.125), xytext=(0.245, 0.155),
                arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.45", lw=1.6, color="#627D98"), zorder=3)
    ax.annotate("", xy=(0.755, 0.125), xytext=(0.755, 0.155),
                arrowprops=dict(arrowstyle="-|>,head_width=0.3,head_length=0.45", lw=1.6, color="#627D98"), zorder=3)

    plt.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.01)
    out_path = "d:/毕业论文/研究框架图_工业应用确定性网算控调度研究.png"
    plt.savefig(out_path, dpi=220)
    plt.savefig("d:/毕业论文/研究框架图_面向应用确定性的网算控调度.png", dpi=220)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
