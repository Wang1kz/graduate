"""开题答辩 PPT 配图生成脚本（可公开、可逐行审查）。

生成内容：
1) figures/ppt/fig_feasible_region.png
   串行切分时延预算 vs 三维联合调度的可行域对比（示意）。
   - 横轴：边缘计算速率配额 f_i（核）；纵轴：留给网络的时延预算 tau_net（ms）。
   - 约束：tau_net + c_i / f_i <= theta_max，其中 theta_max 取自
     scripts/point1_step2_verify_model.py 的 V4' 输出（T = 1 ms）：
       重整定 K=[Kx,Ku]   : 0.980 ms
       静态反馈 K_u = 0   : 0.746 ms
       串行固定零时延增益 : 0.161 ms（且按经验对半切分给计算与网络）
   - 计算量 c_i = 0.12 ms·核 为示意取值（论文中以实测/设定参数替换）。
2) figures/ppt/fig_value_a.png / fig_value_b.png / fig_value_c.png
   将 figures/point1_step2_value_surface.png 的三个子图按空白列切分，单独放大展示。
"""
import os

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "figures", "ppt")

# ---- 来自 point1_step2_verify_model.py V4' 的数值（T = 1 ms）----
THETA_RETUNED = 0.980   # ms，本文联合重整定
THETA_STATIC = 0.746    # ms，去掉补偿项（消融）
THETA_SERIAL = 0.161    # ms，串行方案（固定零时延增益）
C_WORK = 0.12           # ms·核，示意计算量


def style_ax(ax):
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#000000")
        sp.set_linewidth(1.0)
    ax.tick_params(direction="in", which="both", top=True, right=True, length=4.0, width=0.9, labelsize=13)
    ax.grid(True, linestyle="--", linewidth=0.6, color="#BFBFBF", alpha=0.6)
    ax.set_axisbelow(True)


def plot_feasible_region():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["SimSun", "Songti SC", "LiSong Pro", "STFangsong", "PingFang SC", "Microsoft YaHei", "SimHei"]
    plt.rcParams["mathtext.fontset"] = "stix"
    plt.rcParams["axes.unicode_minus"] = False

    f = np.linspace(0.1, 2.0, 400)              # 计算速率配额（核）
    t_comp = C_WORK / f                          # 计算耗时 c/f（ms）

    fig, ax = plt.subplots(figsize=(6.4, 4.6), dpi=300)
    style_ax(ax)

    # 本文联合调度可行域：tau_net <= theta - c/f
    up_joint = np.clip(THETA_RETUNED - t_comp, 0, None)
    ax.fill_between(f, 0, up_joint, color="#BDD7EE", alpha=0.85, lw=0)
    ax.plot(f, up_joint, "-", color="#1F4E79", lw=2.2, label=r"联合整定：控增益同步（$\vartheta^{\max}=0.98$ ms）")

    # 消融：去掉补偿项
    up_static = np.clip(THETA_STATIC - t_comp, 0, None)
    ax.plot(f, up_static, "--", color="#548235", lw=1.8, label=r"消融：去补偿项 $K_u=0$（$\vartheta^{\max}=0.75$ ms）")

    # 串行：总时延上限 0.161 ms，按经验对半切分 → 矩形
    half = THETA_SERIAL / 2.0
    f_min_serial = C_WORK / half
    ax.add_patch(plt.Rectangle((f_min_serial, 0), 2.0 - f_min_serial, half,
                               facecolor="#F8CBAD", edgecolor="#C00000", lw=1.6, hatch="///"))
    ax.plot([], [], color="#C00000", lw=6, alpha=0.6, label=r"串行切分时延预算（$0.16$ ms 对半分）")

    ax.set_xlim(0.1, 2.0)
    ax.set_ylim(0, 1.0)
    ax.set_xlabel(r"边缘计算速率配额 $f_i$（核）", fontsize=14)
    ax.set_ylabel(r"可分配给网络的时延 $\tau_i^{\mathrm{net}}$（ms）", fontsize=14)
    ax.legend(fontsize=10.2, loc="upper left", frameon=True, edgecolor="#BFBFBF", fancybox=False, framealpha=0.95)
    ax.annotate("串行可行域\n（小矩形）", xy=(1.82, 0.06), xytext=(1.35, 0.23), fontsize=12, color="#C00000",
                ha="center", arrowprops=dict(arrowstyle="->", color="#C00000", lw=1.2))
    ax.text(1.66, 0.77, "联合调度可行域", fontsize=12, color="#1F4E79", fontweight="bold", ha="center")
    ax.annotate("控：增益同步整定\n抬高上限约 6 倍", xy=(0.54, 0.75), xytext=(0.74, 0.30), fontsize=11.5, color="#1F4E79",
                ha="center", arrowprops=dict(arrowstyle="->", color="#1F4E79", lw=1.3))

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "fig_feasible_region.png")
    fig.savefig(out, bbox_inches="tight", dpi=300)
    plt.close(fig)
    print("[图] 已保存", out)


def split_value_surface():
    """按整列空白切分三联子图。"""
    from PIL import Image

    src = os.path.join(ROOT, "figures", "point1_step2_value_surface.png")
    im = Image.open(src).convert("RGB")
    a = np.asarray(im)
    non_white = (a < 245).any(axis=2).sum(axis=0)   # 每列非白像素数
    w = a.shape[1]
    cuts = []
    for target in (w / 3.0, 2.0 * w / 3.0):
        lo, hi = int(target - w * 0.08), int(target + w * 0.08)
        cols = np.where(non_white[lo:hi] == 0)[0] + lo
        if len(cols) == 0:
            cuts.append(int(target))
            continue
        # 取最长连续空白段的中点
        runs, start = [], cols[0]
        for p, q in zip(cols[:-1], cols[1:]):
            if q != p + 1:
                runs.append((start, p))
                start = q
        runs.append((start, cols[-1]))
        s, e = max(runs, key=lambda r: r[1] - r[0])
        cuts.append((s + e) // 2)
    bounds = [0, cuts[0], cuts[1], w]
    for name, (x0, x1) in zip("abc", zip(bounds[:-1], bounds[1:])):
        out = os.path.join(OUT_DIR, f"fig_value_{name}.png")
        im.crop((x0, 0, x1, a.shape[0])).save(out)
        print("[图] 已保存", out, (x0, x1))


if __name__ == "__main__":
    plot_feasible_region()
    split_value_surface()
