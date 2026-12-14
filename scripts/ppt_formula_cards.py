# -*- coding: utf-8 -*-
"""Generate crisp 350-DPI STIX mathematical formula cards for Opening Defense PPT (Slides 10-13)."""

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "PingFang SC", "Heiti SC", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "figures", "ppt")
os.makedirs(OUT_DIR, exist_ok=True)

NAVY = "#002060"
DARK = "#111111"
RED = "#C00000"
GREEN = "#1E5631"


def render_card(filename, w_in, h_in, items, bg="white"):
    """Render a list of (y_norm, text, fontsize, color, weight, x_norm, ha) onto a clean card."""
    fig = plt.figure(figsize=(w_in, h_in), dpi=350, facecolor=bg)
    ax = fig.add_axes([0, 0, 1, 1], facecolor=bg)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    for y, txt, fs, col, wt, x, ha in items:
        ax.text(
            x, y, txt,
            fontsize=fs,
            color=col,
            fontweight=wt,
            ha=ha,
            va="center",
            transform=ax.transAxes,
        )
    out_path = os.path.join(OUT_DIR, filename)
    fig.savefig(out_path, dpi=350, facecolor=bg)
    plt.close(fig)
    print("Saved:", out_path)


def main():
    # ------------------------------------------------------------------
    # Slide 10 Left Card: 周期内输入时延增广闭环模型与双 LMI 约束 (5.95 x 1.82 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p1_ctrl.png", 5.95, 1.82,
        [
            (0.80, r"$\bullet$ 时延补偿反馈：  $u_i(k) = -K_{x,i}\,x_i(k) - K_{u,i}\,u_i(k-1) = -K_i\,z_i(k)$", 14.0, DARK, "normal", 0.03, "left"),
            (0.49, r"$\bullet$ 三维耦合闭环：  $z_i(k+1) = \mathcal{A}_{\mathrm{cl},i}(T_i,\, K_i,\, f_i,\, \mathbf{s}_i)\,z_i(k) + \tilde{w}_i(k)$", 14.0, NAVY, "normal", 0.03, "left"),
            (0.18, r"$\bullet$ 应用确定性约束： $J_i = \mathrm{Tr}(\bar{Q}_i \Sigma_i^{\mathrm{ss}}) \leq \Gamma_i^{\mathrm{app}},\quad \rho(\mathcal{A}_{\mathrm{cl},i}) \leq e^{-\chi_i T_i}$", 13.8, RED, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 10 Right Card: 静态联合调度优化问题 P_static (5.95 x 1.82 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p1_opt.png", 5.95, 1.82,
        [
            (0.77, r"$\min_{\{b_{i,m},\,K_i,\,f_i,\,\mathbf{s}_i\}} \; \sum_{i=1}^{N}\left( w_{\mathrm{app}}\frac{J_i(T_i,\tau_i,K_i)}{\Gamma_i^{\mathrm{app}}} + w_{\mathrm{cpu}}\frac{f_i}{F_{\max}} + w_{\mathrm{net}}\frac{H_i\,d_i^{\mathrm{w}}}{T_i} \right)$", 13.6, NAVY, "normal", 0.03, "left"),
            (0.42, r"$\mathrm{s.t.}\;\; f_i\,t_i^{\mathrm{c}} \geq c_i\;$（旋转锥），  $\sum_{i=1}^{N} f_i \leq F_{\max},\;\; \tau_i(f_i,\mathbf{s}_i) \leq T_i - \delta_{\mathrm{guard}}$", 13.0, DARK, "normal", 0.03, "left"),
            (0.14, r"$\quad\;\;\; d_i^{\mathrm{w}} \leq s_{j,e} - s_{i,e} - g_{ij}\,n_{ij}^{e} \leq g_{ij} - d_j^{\mathrm{w}}$（扩展 Korst 门控无冲突）", 13.0, DARK, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 11 Right Panel: 共识 ADMM 增广拉格朗日与三步交替迭代 (5.65 x 4.45 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p1_admm.png", 5.65, 4.45,
        [
            (0.91, r"共识分裂：控制侧 $(\hat{b}_i,\,\vartheta_i)$ 与算网侧 $(b_i,\,\tau_i)$，约束 $\tau_i = \vartheta_i,\; b_i = \hat{b}_i$", 13.2, DARK, "normal", 0.03, "left"),
            (0.76, r"$\mathcal{L}_{\rho} = \sum_{i=1}^{N}\left[ F_i^{\mathrm{C}}(\hat{b}_i,\vartheta_i) + F_i^{\mathrm{N}}(b_i,f_i) + \lambda_i(\tau_i - \vartheta_i) + \frac{\rho}{2}(\tau_i - \vartheta_i)^2 \right.$", 13.4, NAVY, "normal", 0.03, "left"),
            (0.63, r"$\qquad\qquad \left. +\, \mu_i^{\top}(b_i - \hat{b}_i) + \frac{\rho_b}{2}\|b_i - \hat{b}_i\|_2^2 \right]$", 13.4, NAVY, "normal", 0.03, "left"),
            (0.46, r"① CUC 并行查表： $(\hat{b}_i,\vartheta_i) \leftarrow \arg\min\; F_i^{\mathrm{C}} - \lambda_i\vartheta_i + \frac{\rho}{2}(\tau_i - \vartheta_i)^2 + \cdots$", 13.2, DARK, "normal", 0.03, "left"),
            (0.31, r"② CNC 算网编排： $(b,f,\mathbf{s},\tau) \leftarrow \arg\min_{\mathrm{C2-C5}}\; \sum_{i}\left[F_i^{\mathrm{N}} + \lambda_i\tau_i + \frac{\rho}{2}(\tau_i - \vartheta_i)^2 + \cdots\right]$", 12.8, DARK, "normal", 0.03, "left"),
            (0.16, r"③ 对偶乘子更新： $\lambda_i \leftarrow \lambda_i + \rho(\tau_i - \vartheta_i),\quad \mu_i \leftarrow \mu_i + \rho_b(b_i - \hat{b}_i)$", 13.2, RED, "normal", 0.03, "left"),
            (0.05, r"收敛均衡： $\lambda_i = \partial F_i^{\mathrm{C}} / \partial \vartheta_i = -\partial F_i^{\mathrm{N}} / \partial \tau_i$（串行即 $\lambda_i=\mu_i=0$ 特例）", 12.4, GREEN, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 12 Bottom-Left Card: 一步 CLF 动态调度模型 P_dynamic (5.95 x 1.68 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p2_clf.png", 5.95, 1.68,
        [
            (0.82, r"$\bullet$ 李雅普诺夫评价函数： $V_i(\tilde{e}_i(k)) = \tilde{e}_i(k)^{\top} P_i^{*}\, \tilde{e}_i(k),\quad P_i^{*} = (\Sigma_i^{*})^{-1}$", 13.2, NAVY, "normal", 0.03, "left"),
            (0.51, r"$\bullet$ 一步 CLF 衰减约束： $\bar{V}_i^{\mathrm{next}}(\gamma_i, u_i, \alpha_i, \beta_i) - (1-\sigma_i)V_i(\tilde{e}_i) \leq \mathrm{Tr}(P_i^{*}\tilde{W}_i) + \zeta_i$", 13.1, RED, "normal", 0.03, "left"),
            (0.22, r"$\bullet$ 触发-资源乘积容量： $\sum_{i=1}^{N}\gamma_i(k)\alpha_i(k) \leq F_{\mathrm{avail}}(k),\;\; \sum_{i=1}^{N}\gamma_i(k)\beta_i(k) \leq B_{\mathrm{avail}}(k)$", 13.0, DARK, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 12 Bottom-Right Card: 变量替换凸化与单步 SOCP 求解 (5.95 x 1.68 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p2_socp.png", 5.95, 1.68,
        [
            (0.79, r"$\bullet$ 辅助变量消乘积： $\tilde{\alpha}_i = \gamma_i \alpha_i,\;\; \tilde{\beta}_i = \gamma_i \beta_i\;\;\Rightarrow\;\;\sum_i \tilde{\alpha}_i \leq F_{\mathrm{avail}}(k)$", 13.5, NAVY, "normal", 0.03, "left"),
            (0.47, r"$\bullet$ 旋转二阶锥约束： $\gamma_i(k)^2 c_i \leq \tilde{\alpha}_i(k)\,\tau_{i,1}(k),\quad \gamma_i(k)^2 L_i \leq \tilde{\beta}_i(k)\,\tau_{i,2}(k)$", 13.2, DARK, "normal", 0.03, "left"),
            (0.16, r"$\bullet$ 基准时延一阶展开： $\Gamma_{i,0}(T_i^{*},\tau_i) \approx \Gamma_{i,0}^{*} - e^{A_i(T_i^{*}-\tau_i^{*})}B_i(\tau_i - \tau_i^{*})\;\;(<1\;\mathrm{ms})$", 13.0, GREEN, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 13 Right Card 1: 切换过渡周期李雅普诺夫安全与偏移半径 (5.85 x 1.55 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p3_safe.png", 5.85, 1.55,
        [
            (0.76, r"切换周期零越界： $z_i(k_{\mathrm{sw}})^{\top}(\mathcal{A}_{\mathrm{cl},i}^{\mathrm{trans}})^{\top} P_i^{\mathrm{new}}\mathcal{A}_{\mathrm{cl},i}^{\mathrm{trans}} z_i(k_{\mathrm{sw}}) + \mathrm{Tr}(P_i^{\mathrm{new}}\tilde{W}_i) \leq \bar{V}_i^{\mathrm{safe}}$", 12.2, NAVY, "normal", 0.03, "left"),
            (0.42, r"导出单调递减于实时李雅普诺夫值 $V_i(k_{\mathrm{sw}})$ 的安全时延偏移半径 $\bar{\Delta}_i(V_i) \geq 0$：", 12.6, DARK, "normal", 0.03, "left"),
            (0.14, r"高危紧迫回路 $\bar{\Delta}_i = 0 \Rightarrow \eta_i = 0$ 保持固定；平稳回路 $|\tau_i^{\mathrm{new}} - \tau_i^{\mathrm{old}}| \leq \bar{\Delta}_i\,\eta_i$", 12.9, RED, "normal", 0.03, "left"),
        ],
    )

    # ------------------------------------------------------------------
    # Slide 13 Right Card 2: 最小扰动增量重构模型 P_reconf (5.85 x 1.55 in)
    # ------------------------------------------------------------------
    render_card(
        "eq_p3_opt.png", 5.85, 1.55,
        [
            (0.75, r"$\mathcal{P}_{\mathrm{reconf}}:\;\; \min \; \sum_{i \in \mathcal{N}_{\mathrm{all}}} \mathcal{J}_i^{\mathrm{steady}} + \sum_{i \in \mathcal{N}_{\mathrm{keep}}}\left(\kappa_{\mathrm{gcl}}\,\eta_i + \kappa_s\|\Delta\mathbf{s}_i\|_1 + \kappa_f|\Delta f_i|\right)$", 13.0, NAVY, "normal", 0.03, "left"),
            (0.41, r"$\mathrm{s.t.}\;\; \|\Delta\mathbf{s}_i\|_{\infty} \leq M_s\,\eta_i,\quad J_i^{*}(T_i^{\mathrm{new}},\tau_i^{\mathrm{new}}) \leq \Gamma_i^{\mathrm{app}},\quad \sum_{i \in \mathcal{N}_{\mathrm{all}}} f_i^{\mathrm{new}} \leq F_{\max}$", 12.7, DARK, "normal", 0.03, "left"),
            (0.13, r"预筛冻结紧迫流 $\rightarrow$ 增量 MISOCP $\rightarrow$ 无扰切换 $(K_i^{\mathrm{trans}},\, K_i^{\mathrm{new}})$ 并刷新 $P_i^{\mathrm{new}}$", 11.8, GREEN, "normal", 0.03, "left"),
        ],
    )


if __name__ == "__main__":
    main()
