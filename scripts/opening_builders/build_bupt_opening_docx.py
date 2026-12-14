# -*- coding: utf-8 -*-
"""Main builder for the official BUPT Master's Opening Report DOCX:
d:\\毕业论文\\北京邮电大学硕士研究生开题报告_工业应用确定性网算控调度研究.docx
"""

import os
import re
import docx
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

from docx_helpers import (
    set_run_style,
    set_para_format,
    clear_cell_keep_header,
    add_sub_heading,
    add_body_para,
    add_numbered_eq,
    add_figure,
    add_three_line_table,
    add_algorithm_box,
)
from content_sections_1_2 import (
    fill_cover_and_info_table,
    fill_section_1_rationale,
    fill_section_2_contents_and_goals,
)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEMPLATE_PATH = os.path.join(ROOT, "北京邮电大学硕士研究生开题报告模板.docx")
OUTPUT_PATH = os.path.join(ROOT, "北京邮电大学硕士研究生开题报告_工业应用确定性网算控调度研究.docx")

FIG_3_1 = os.path.join(ROOT, "figures", "report", "docx_fig_3_1_timing_admm.png")
FIG_5_1 = os.path.join(ROOT, "figures", "report", "docx_fig_5_1_preexp.png")


def fill_section_3_scheme_and_feasibility(doc):
    """Fill Table 3 (body[30]): 三、研究方案设计及可行性分析（不少于800字）."""
    cell = doc.tables[3].rows[0].cells[0]
    clear_cell_keep_header(cell)

    add_sub_heading(cell, "3.1 总体研究方法与统一核心符号体系", level=1)
    add_body_para(
        cell,
        "本课题采用“机理建模—凸化重构与分解算法设计—微秒级离散事件与连续物理闭环联合仿真”的研究方法。为保证三个研究点跨阶段推导严密衔接，表 3-1 给出了全文统一的核心数学符号定义。"
    )

    add_three_line_table(
        cell,
        "表 3-1  全文核心数学符号与物理含义对照",
        ["符号", "物理含义与数学定义", "所属阶段 / 维度"],
        [
            ["$x_i(t), u_i(t), w_i(t)$", "回路 $i \\in \\mathcal{N}$ 的连续物理状态、控制输入与高斯白噪声过程扰动（谱密度 $W_{c,i}$）", "公共（控）"],
            ["$\\epsilon_i^{\\mathrm{tol}}, \\Gamma_i^{\\mathrm{app}}, \\chi_i$", "工艺容差（$3\\sigma$ 口径）、稳态方差上限 $\\Gamma_i^{\\mathrm{app}}=(\\epsilon_i^{\\mathrm{tol}}/3)^2$ 与连续衰减率（$\\mathrm{s}^{-1}$）", "应用确定性约束"],
            ["$T_i, b_{i,m}, K_i$", "谐波采样周期 $T_i=\\sum_m b_{i,m}T_m$（$b_{i,m}\\in\\{0,1\\}$）与时延补偿反馈增益 $K_i=[K_{x,i},K_{u,i}]$", "研究点一（控）"],
            ["$f_i, c_i, \\mathbf{s}_i$", "确定性计算速率配额、最坏计算周期数（WCET）与采样及首跳门控偏移 $\\mathbf{s}_i=(a_i,o_{i,1}^{\\mathrm{up}},o_{i,1}^{\\mathrm{dn}})$", "研究点一（算/网）"],
            ["$\\tau_i, \\vartheta_i, \\lambda_i, \\mu_i$", "算网实际闭环总时延、控制期望拷贝时延，及共识 ADMM 的时延与周期对偶乘子", "研究点一（耦合）"],
            ["$\\Sigma_i^*, P_i^*=(\\Sigma_i^*)^{-1}$", "静态部署期求得的增广状态稳态协方差上界，及其逆矩阵构成的跨章李雅普诺夫矩阵", "**跨章衔接接口**"],
            ["$\\gamma_i(k), u_i(k), \\alpha_i(k), \\beta_i(k)$", "运行期第 $k$ 个控制周期闭环触发指示 $\\gamma_i\\in\\{0,1\\}$、在线控制量、瞬时算力配额与动态传输带宽", "研究点二（三维）"],
            ["$\\eta_i, \\Delta\\mathbf{s}_i, \\Delta f_i, \\bar{\\Delta}_i(V_i)$", "存量回路门控更新指示 $\\eta_i\\in\\{0,1\\}$、门控与算力微调量，及实时李雅普诺夫值决定的安全偏移半径", "研究点三（重构）"],
        ],
        col_widths_dxa=[1950, 5250, 1760],
        col_aligns=["center", "left", "center"],
        font_half_pts=18,
    )

    add_sub_heading(cell, "3.2 各研究点技术路线、理论建模与求解计算步骤", level=1)

    # --- 3.2.1 Point 1 ---
    add_sub_heading(cell, "3.2.1 研究点一技术路线与建模计算：面向 TSN 的网算控静态联合调度", level=2)
    add_body_para(
        cell,
        "研究点一的单周期端到端时序关系与共识 ADMM 交替求解流水线如图 3-1 所示。具体建模与求解分四步展开："
    )

    add_figure(
        cell,
        FIG_3_1,
        "图 3-1  面向 TSN 的单周期端到端时序与 CUC–CNC 双共识联合调度架构。",
        width_cm=15.4,
    )

    add_body_para(
        cell,
        "**步骤 1（边缘算力约束与端到端时序建模）**：边缘服务器总算力为 $F_{\\max}$，为 vPLC 容器 $i$ 分配确定性速率配额 $f_i$，利用二阶锥双曲变换 [29] 将耗时约束 $t_i^{\\mathrm{c}} \\ge c_i / f_i$ 等价转化为标准旋转二阶锥式 (3-1)。网络侧采用中间交换机零等待模型 [6]，第 $h$ 跳门控偏移由首跳线性导出：$o_{i,h} = o_{i,1} + (h-1)(d_i^{\\mathrm{w}} + \\delta_{\\mathrm{hop}})$；结合下行首跳门控 $o_{i,1}^{\\mathrm{dn}}$ 定时发包吸收边缘计算抖动，得到零抖动确定性闭环总时延式 (3-2)："
    )
    add_numbered_eq(
        cell,
        r"\left\|\begin{bmatrix} 2\sqrt{c_i} \\ f_i - t_i^{\mathrm{c}} \end{bmatrix}\right\|_2 \le f_i + t_i^{\mathrm{c}}, \quad \sum_{i=1}^{N} f_i \le F_{\max}, \quad f^{\min} \le f_i \le f^{\mathrm{core}}",
        "(3-1)",
    )
    add_numbered_eq(
        cell,
        [
            r"o_{i,1}^{\mathrm{dn}} \ge o_{i,H_i^{\mathrm{up}}}^{\mathrm{up}} + d_i^{\mathrm{w}} + \delta_{\mathrm{hop}} + t_i^{\mathrm{c}} + \delta_{\mathrm{vm}},",
            r"\tau_i(f_i, \mathbf{s}_i) = o_{i,H_i^{\mathrm{dn}}}^{\mathrm{dn}} + d_i^{\mathrm{w}} + \delta_{\mathrm{hop}} + \delta_{\mathrm{act}} - a_i \le T_i - \delta_{\mathrm{guard}}",
        ],
        "(3-2)",
    )

    add_body_para(
        cell,
        "**步骤 2（单周期内输入时延离散建模与双 LMI 增益整定）**：对连续对象 $\\dot{x}_i = A_i x_i + B_i u_i + w_i$ 在 $[kT_i, kT_i+\\tau_i)$ 保持 $u_i(k-1)$ 与 $[kT_i+\\tau_i, (k+1)T_i)$ 施加 $u_i(k)$ 两段精确积分 [13, 26]，定义增广状态 $z_i(k) = [x_i(k)^\\top, u_i(k-1)^\\top]^\\top$ 并引入本地上一周期指令补偿律 $u_i(k) = -K_{x,i}x_i(k) - K_{u,i}u_i(k-1) = -K_i z_i(k)$，得三维耦合闭环方程："
    )
    add_numbered_eq(
        cell,
        [
            r"z_i(k+1) = \mathcal{A}_{\mathrm{cl},i}(T_i, K_i, f_i, \mathbf{s}_i)\, z_i(k) + \tilde{w}_i(k),",
            r"\mathcal{A}_{\mathrm{cl},i} = \bar{A}_i - \bar{B}_i K_i = \begin{bmatrix} \Phi_i - \Gamma_{i,0}K_{x,i} & \Gamma_{i,1} - \Gamma_{i,0}K_{u,i} \\ -K_{x,i} & -K_{u,i} \end{bmatrix}",
        ],
        "(3-3)",
    )
    add_body_para(
        cell,
        "其中 $\\Phi_i = e^{A_i T_i}$，$\\Gamma_{i,0} = \\int_0^{T_i-\\tau_i} e^{A_i s}B_i\\,\\mathrm{d}s$，$\\Gamma_{i,1} = e^{A_i(T_i-\\tau_i)}\\int_0^{\\tau_i} e^{A_i s}B_i\\,\\mathrm{d}s$。因 $K_i$ 完整作用于增广状态 $z_i(k)$，作一一对应替换 $Y_i = K_i \\Sigma_i$，由 Schur 补将稳态协方差约束 $J_i = \\mathrm{Tr}(\\bar{Q}_i \\Sigma_i^{\\mathrm{ss}}) \\le \\Gamma_i^{\\mathrm{app}}$、连续衰减率约束 $\\rho(\\mathcal{A}_{\\mathrm{cl},i}) \\le \\gamma_i^{\\mathrm{stab}}(T_i) = e^{-\\chi_i T_i}$ 及执行器功率界转化为凸 SDP 子问题 [27, 28]："
    )
    add_numbered_eq(
        cell,
        [
            r"\min_{\Sigma_i, Y_i, U_i} \mathrm{Tr}(\bar{Q}_i \Sigma_i) \quad \mathrm{s.t.} \quad \begin{bmatrix} U_i & Y_i \\ Y_i^\top & \Sigma_i \end{bmatrix} \succeq 0, \;\; \mathrm{Tr}U_i \le \bar{u}_i^2,",
            r"\begin{bmatrix} \Sigma_i - \tilde{W}_i & \bar{A}_i\Sigma_i - \bar{B}_i Y_i \\ (\cdot)^\top & \Sigma_i \end{bmatrix} \succeq 0, \quad \begin{bmatrix} (\gamma_i^{\mathrm{stab}})^2\Sigma_i & \bar{A}_i\Sigma_i - \bar{B}_i Y_i \\ (\cdot)^\top & \Sigma_i \end{bmatrix} \succeq 0",
        ],
        "(3-4)",
    )
    add_body_para(
        cell,
        "由式 (3-4) 解出 $K_i^*(T_m, \\vartheta) = Y_i^*(\\Sigma_i^*)^{-1}$ 并代入离散李雅普诺夫方程精确计算稳态方差，即得离线最优控制误差曲线 $J_i^*(T_m, \\vartheta)$ 与最大可容忍时延 $\\vartheta_i^{\\max}(T_m)$；同时取逆定义 **$P_i^* := (\\Sigma_i^*)^{-1} \\succ 0$**，可严格证明 $\\mathcal{A}_{\\mathrm{cl},i}^\\top P_i^* \\mathcal{A}_{\\mathrm{cl},i} \\preceq (\\gamma_i^{\\mathrm{stab}})^2 P_i^*$，构成传递给第 4、5 章的合格李雅普诺夫矩阵。"
    )

    add_body_para(
        cell,
        "**步骤 3（面向可变周期的门控无冲突约束与联合优化模型）**：将经典 Korst 模 $\\gcd(T_i, T_j)$ 周期无冲突充要条件 [25] 与周期独热选择变量 $b_{i,m}$ 耦合，每条共享链路 $e$ 上每对流仅引入单个整数变量 $n_{ij}^e \\in \\mathbb{Z}$（记 $g_{mm'} = \\min(T_m, T_{m'})$）："
    )
    add_numbered_eq(
        cell,
        r"d_i^{\mathrm{w}} - M(2 - b_{i,m} - b_{j,m'}) \le s_{j,e} - s_{i,e} - g_{mm'} n_{ij}^e \le g_{mm'} - d_j^{\mathrm{w}} + M(2 - b_{i,m} - b_{j,m'})",
        "(3-5)",
    )
    add_body_para(
        cell,
        "由此建立面向应用确定性的网算控静态联合调度问题 $\\mathcal{P}_{\\mathrm{static}}$（受限于式 (3-1)~(3-5) 及非 TT 保护伪流约束）："
    )
    add_numbered_eq(
        cell,
        [
            r"\mathcal{P}_{\mathrm{static}}: \quad \min_{\{b_{i,m}, K_i, \Sigma_i, f_i, t_i^{\mathrm{c}}, \mathbf{s}_i, n_{ij}^e, \tau_i\}} \; \sum_{i=1}^{N} \left( w_{\mathrm{app}} \frac{J_i(T_i, \tau_i, K_i)}{\Gamma_i^{\mathrm{app}}} + w_{\mathrm{cpu}} \frac{f_i}{F_{\max}} \right)",
            r"+\, \sum_{i=1}^{N} w_{\mathrm{net}} \sum_{m=1}^{M} b_{i,m} \frac{(H_i^{\mathrm{up}} + H_i^{\mathrm{dn}}) d_i^{\mathrm{w}}}{T_m}",
        ],
        "(3-6)",
    )

    add_body_para(
        cell,
        "**步骤 4（CUC–CNC 共识 ADMM 交替求解计算）**：引入控制侧共识拷贝变量 $(\\hat{b}_i, \\vartheta_i)$ 与算网侧实际变量 $(b_i, \\tau_i)$，对一致性等式 $\\tau_i = \\vartheta_i, b_i = \\hat{b}_i$ 引入对偶乘子 $(\\lambda_i, \\mu_i)$ [30, 31]，构造增广拉格朗日函数式 (3-7) 并按算法 3-1 交替迭代直至收敛："
    )
    add_numbered_eq(
        cell,
        [
            r"\mathcal{L}_\rho = \sum_{i=1}^{N} \left[ F_i^{\mathrm{C}}(\hat{b}_i, \vartheta_i) + F_i^{\mathrm{N}}(b_i, f_i) + \lambda_i(\tau_i - \vartheta_i) + \frac{\rho}{2}(\tau_i - \vartheta_i)^2 \right]",
            r"+\, \sum_{i=1}^{N} \left[ \mu_i^\top(b_i - \hat{b}_i) + \frac{\rho_b}{2}\|b_i - \hat{b}_i\|_2^2 \right]",
        ],
        "(3-7)",
    )

    add_algorithm_box(
        cell,
        "算法 3-1  基于 CUC–CNC 共识 ADMM 的网算控静态联合调度算法",
        [
            "**Input:** 拓扑 $\\mathcal{G}=(\\mathcal{V},\\mathcal{E})$，对象动力学与业务参数 $\\{A_i, B_i, W_{c,i}, Q_i, c_i, L_i\\}$，确定性约束 $\\{\\chi_i, \\epsilon_i^{\\mathrm{tol}}, \\bar{u}_i\\}$",
            "**Output:** 最优周期 $T_i^*$、补偿增益 $K_i^*$、速率配额 $f_i^*$、门控表 $\\mathrm{GCL}(\\mathbf{s}_i^*)$ 及跨章李雅普诺夫矩阵 $P_i^*$",
            "1: **Offline (CUC):** 对各回路 $i$ 与档位 $T_m \\in \\mathcal{T}$ 离线求解 SDP 式 (3-4)，制表生成最优控制误差曲线 $J_i^*(T_m,\\vartheta)$ 与 $\\vartheta_i^{\\max}(T_m)$；",
            "2: **Initialize:** 以串行基准排表初始化 $(b^{(0)}, \\tau^{(0)})$，设对偶乘子 $\\lambda^{(0)}=0, \\mu^{(0)}=0$，记录现任最优可行解 incumbent；",
            "3: **for** $\\ell = 1, 2, \\dots, L_{\\max}$ **do**",
            "4:     **CUC 并行整定步：** 各回路查表极小化 $F_i^{\\mathrm{C}}(e_m,\\vartheta) - \\lambda_i\\vartheta + \\frac{\\rho}{2}(\\tau_i-\\vartheta)^2 - \\mu_{i,m} + \\frac{\\rho_b}{2}\\|b_i-e_m\\|_2^2$ 得 $(\\hat{b}_i^{(\\ell)}, \\vartheta_i^{(\\ell)})$；",
            "5:     **CNC 算网编排步：** 利用 $b_{i,m}^2=b_{i,m}$ 线性化二次项，在式 (3-1),(3-2),(3-5) 下求解集中式 MISOCP 得 $(b^{(\\ell)}, f^{(\\ell)}, \\mathbf{s}^{(\\ell)}, \\tau^{(\\ell)})$；",
            "6:     **对偶更新与判定：** 若可行且目标优于 incumbent 则更新；执行 $\\lambda_i \\leftarrow \\lambda_i + \\rho(\\tau_i - \\vartheta_i), \\mu_i \\leftarrow \\mu_i + \\rho_b(b_i - \\hat{b}_i)$，残差达标即退出；",
            "7: **end for**",
            "8: **Refinement:** 固定 incumbent 的 $(T_i^*, \\tau_i^*)$ 重解式 (3-4)，输出精确匹配增益 $K_i^*$ 与李雅普诺夫稳定证书 $P_i^* = (\\Sigma_i^*)^{-1}$。",
        ],
    )

    # --- 3.2.2 Point 2 ---
    add_sub_heading(cell, "3.2.2 研究点二技术路线与建模计算：随机扰动下网算控动态联合调度", level=2)
    add_body_para(
        cell,
        "运行期第 $k$ 个控制周期，给定受混部干扰后的剩余算力 $F_{\\mathrm{avail}}(k)$、共享链路可用带宽 $B_{\\mathrm{avail}}(k)$ 与各回路误差 $\\tilde{e}_i(k)$，同步决策触发开关 $\\gamma_i(k)\\in\\{0,1\\}$、控制量 $u_i(k)$、瞬时算力 $\\alpha_i(k)$（决定耗时 $c_i/\\alpha_i$ 与截断误差界 $\\|\\delta u_i\\|\\le\\varepsilon_i(\\alpha_i)$）和动态带宽 $\\beta_i(k)$。以静态期李雅普诺夫矩阵定义 $V_i(\\tilde{e}_i(k)) = \\tilde{e}_i(k)^\\top P_i^* \\tilde{e}_i(k)$，建立一步控制李雅普诺夫衰减（CLF）在线联合优化模型 $\\mathcal{P}_{\\mathrm{dynamic}}$："
    )
    add_numbered_eq(
        cell,
        [
            r"\tilde{e}_i(k+1) = \gamma_i(k)\left[\Phi_i(T_i^*)\tilde{e}_i(k) + \Gamma_{i,0}(T_i^*,\tau_i)(u_i(k)+\delta u_i(\alpha_i)) + \Gamma_{i,1}(T_i^*,\tau_i)u_i(k-1)\right]",
            r"+\, (1-\gamma_i(k))\mathcal{A}_{i,\mathrm{loc}}\tilde{e}_i(k) + \tilde{w}_i(k)",
        ],
        "(4-1)",
        font_half_pts=19,
    )
    add_numbered_eq(
        cell,
        [
            r"\min_{\{\gamma_i, u_i, \alpha_i, \beta_i, \zeta_i \ge 0\}} \; \sum_{i=1}^{N}\left[\Lambda_i\zeta_i^2 + \bar{V}_i^{\mathrm{next}}(\gamma_i,u_i,\alpha_i,\beta_i) + \eta_{\mathrm{cost}}\gamma_i(\nu_c\alpha_i + \nu_b\beta_i)\right]",
            r"\mathrm{s.t.}\quad \bar{V}_i^{\mathrm{next}}(\gamma_i,u_i,\alpha_i,\beta_i) - (1-\sigma_i)V_i(\tilde{e}_i(k)) \le \mathrm{Tr}(P_i^*\tilde{W}_i) + \zeta_i, \;\; \forall i \in \mathcal{N}",
        ],
        "(4-2)",
    )
    add_body_para(
        cell,
        "为消去容量约束 $\\sum_i \\gamma_i\\alpha_i \\le F_{\\mathrm{avail}}(k)$、$\\sum_i \\gamma_i\\beta_i \\le B_{\\mathrm{avail}}(k)$ 与时延约束中的离散-连续乘积非凸性，引入有效资源辅助变量替换 $\\tilde{\\alpha}_i = \\gamma_i\\alpha_i, \\tilde{\\beta}_i = \\gamma_i\\beta_i$，将时延约束转化为旋转二阶锥式 (4-3)，并围绕静态基准时延 $\\tau_i^*$ 作一阶灵敏度展开 $\\Gamma_{i,0}(T_i^*,\\tau_i) \\approx \\Gamma_{i,0}^* - e^{A_i(T_i^*-\\tau_i^*)}B_i(\\tau_i - \\tau_i^*)$，从而通过单步紧凑二阶锥规划（SOCP）在亚毫秒内完成求解："
    )
    add_numbered_eq(
        cell,
        [
            r"\gamma_i(k)^2 c_i \le \tilde{\alpha}_i(k)\,\tau_{i,1}(k), \quad \gamma_i(k)^2 L_i \le \tilde{\beta}_i(k)\,\tau_{i,2}(k),",
            r"\tau_{i,1}(k) + \tau_{i,2}(k) \le \gamma_i(k)(T_i^* - d_{\mathrm{prop}} - \delta_{\mathrm{guard}})",
        ],
        "(4-3)",
    )

    # --- 3.2.3 Point 3 ---
    add_sub_heading(cell, "3.2.3 研究点三技术路线与建模计算：业务与拓扑变更下网算控增量重构调度", level=2)
    add_body_para(
        cell,
        "在变更切换周期 $k_{\\mathrm{sw}}$，记待排全集为 $\\mathcal{N}_{\\mathrm{all}} = \\mathcal{N}_{\\mathrm{keep}} \\cup \\mathcal{N}_{\\mathrm{aff}} \\cup \\mathcal{N}_{\\mathrm{new}}$。存量正常回路 $i \\in \\mathcal{N}_{\\mathrm{keep}}$ 引入更新指示 $\\eta_i \\in \\{0,1\\}$，依据研究点二上报的实时李雅普诺夫值 $V_i(k_{\\mathrm{sw}}) = z_i(k_{\\mathrm{sw}})^\\top P_i^* z_i(k_{\\mathrm{sw}})$ 与安全阈值 $\\bar{V}_i^{\\mathrm{safe}}$，由单周期无越界过渡条件导出安全时延偏移容忍半径 $\\bar{\\Delta}_i(V_i(k_{\\mathrm{sw}}))$，并建立最小扰动增量重构优化模型 $\\mathcal{P}_{\\mathrm{reconf}}$："
    )
    add_numbered_eq(
        cell,
        [
            r"z_i(k_{\mathrm{sw}})^\top (\mathcal{A}_{\mathrm{cl},i}(T_i^*, K_i^{\mathrm{trans}}, \tau_i^{\mathrm{trans}}))^\top P_i^{\mathrm{new}} \mathcal{A}_{\mathrm{cl},i}(T_i^*, K_i^{\mathrm{trans}}, \tau_i^{\mathrm{trans}}) z_i(k_{\mathrm{sw}})",
            r"+\, \mathrm{Tr}(P_i^{\mathrm{new}}\tilde{W}_i) \le \bar{V}_i^{\mathrm{safe}}",
        ],
        "(5-1)",
    )
    add_numbered_eq(
        cell,
        r"\mathcal{P}_{\mathrm{reconf}}: \;\min\; \sum_{i \in \mathcal{N}_{\mathrm{all}}} \mathcal{J}_i^{\mathrm{steady}}(T_i^{\mathrm{new}}, \tau_i^{\mathrm{new}}, f_i^{\mathrm{new}}) + \sum_{i \in \mathcal{N}_{\mathrm{keep}}}\left(\kappa_{\mathrm{gcl}}\eta_i + \kappa_s\|\Delta\mathbf{s}_i\|_1 + \kappa_f|\Delta f_i|\right)",
        "(5-2)",
    )
    add_numbered_eq(
        cell,
        r"\mathrm{s.t.}\;\; \|\Delta\mathbf{s}_i\|_\infty \le M_s\eta_i, \quad |\tau_i^{\mathrm{new}} - \tau_i^{\mathrm{old}}| \le \bar{\Delta}_i\left(V_i(k_{\mathrm{sw}})\right)\eta_i, \quad J_i^*(T_i^{\mathrm{new}}, \tau_i^{\mathrm{new}}) \le \Gamma_i^{\mathrm{app}}, \quad \forall i \in \mathcal{N}_{\mathrm{keep}}",
        "(5-3)",
    )
    add_body_para(
        cell,
        "求解时先对高危紧迫回路（$\\bar{\\Delta}_i=0$）与无共享瓶颈链路回路直接冻结 $\\eta_i=0$，求解紧凑增量 MISOCP 获得最小 GCL 更新方案，再调用式 (3-4) 同步下发无扰过渡及新稳态增益 $(K_i^{\\mathrm{trans}}, K_i^{\\mathrm{new}})$ 并回写 $P_i^{\\mathrm{new}}$。"
    )

    add_sub_heading(cell, "3.3 闭环仿真实验方法、步骤与公平对比基线设计", level=1)
    add_body_para(
        cell,
        "全套实验采用纯 Python 模块化自研代码构建（不依赖闭源黑盒软件，代码结构透明、逐行标注对应公式编号并支持公开归档），分为三层：① `NumPy/SciPy` 连续时间随机微分方程微步长物理积分层（采用公开真机辨识的直线伺服进给轴与运动平台模型）；② 微秒级多跳 802.1Qbv GCL 门控与多核速率配额离散事件模拟层（对标 IEC/IEEE 60802 参数：4~6 台交换机多跳汇聚拓扑，现场链路 100 Mbps、汇聚瓶颈链路 1 Gbps，8~16 条 `{1, 2, 4} ms` 异构谐波回路，TT 带宽占比上限 $\\omega_{\\mathrm{TT}}=30\\%$）；③ 基于 `CVXPY + Clarabel + SCIP/Gurobi` 的凸锥与混合整数求解层。三章实验对比基线与考核指标规划如表 3-2 所示。"
    )

    add_three_line_table(
        cell,
        "表 3-2  三个研究点仿真实验场景、公平对比基线与核心评价指标设计",
        ["研究章节", "核心实验场景", "公平对比基线方案（含代表文献对标与消融）", "核心评价指标"],
        [
            ["**研究点一**\n（第 3 章）", "4~6 台交换机汇聚拓扑；8~16 条异构谐波回路递增压测", "① B1 传统三步串行（按预算时延整定增益）\n② B2 算网两维联合（对标 Barzegaran [22]）\n③ B3 通控两维联合（算力固定）\n④ B4 去 $K_u$ 消融方案与小规模全局基准", "最大可准入回路数；连续仿真实测误差 $3\\sigma$；算网利用率；ADMM 收敛步数与最优性间隙"],
            ["**研究点二**\n（第 4 章）", "注入突发 30%~50% 混部 AI 算力抢占、突发业务流挤压与外力冲击", "① 纯静态基准配置运行\n② 独立固定阈值 ETC [21] + 算网 EDF\n③ 先分算网后被动控制补偿的串行策略", "应用确定性超差违约率；均方根跟踪误差（RMSE）；平均通信帧率开销；单周期 SOCP 耗时"],
            ["**研究点三**\n（第 5 章）", "12 条在运回路中在线新增 2~4 条新回路，或单链路故障 3 条流改道", "① 存量全固定贪心插入\n② 全网全局重排（无安全半径与过渡增益）\n③ 无控制状态感知的随机局部调整 [24]", "新流在线准入率 / 故障恢复率；在运存量回路过渡期最大瞬态误差；GCL 表项更新率；求解耗时"],
        ],
        col_widths_dxa=[1180, 2120, 3180, 2480],
        col_aligns=["center", "left", "left", "left"],
        font_half_pts=18,
    )

    add_sub_heading(cell, "3.4 可行性分析", level=1)
    add_body_para(
        cell,
        "**（1）理论与数学模型可行性**：各研究点的核心非凸项均具有严格等价或紧致的凸锥/线性重构理论支撑（全状态增广反馈 Schur 补 LMI、速率配额与有效变量旋转二阶锥、可变周期 Korst 单整数变量线性化），跨章衔接李雅普诺夫矩阵 $P_i^* = (\\Sigma_i^*)^{-1}$ 的李雅普诺夫衰减性质已完成严格数学证明与特征值核验。**（2）计算复杂度与实时性可行性**：最优控制误差曲线制表可在部署前离线并行完成（单次 $3\\times 3$ SDP 仅需约 10 ms）；运行期单步紧凑 SOCP 变量维数与回路数呈线性关系，内点法可在亚毫秒内求解；变更期通过控制裕度预筛冻结绝大多数存量整数变量，可在百毫秒内完成增量重排。**（3）代码复用与开发进度可行性**：研究点三与研究点一共享 85% 以上的底层 Korst 门控约束生成器、旋转锥算力模块与离线误差映射表，研究点二与研究点三共享李雅普诺夫值评估模块，工程实现风险低、周期可控。"
    )


def fill_section_4_innovations(doc):
    """Fill Table 4 (body[32]): 四、本研究课题可能的创新之处（不少于500字）."""
    cell = doc.tables[4].rows[0].cells[0]
    clear_cell_keep_header(cell)

    add_body_para(
        cell,
        "围绕新型工业网络从“单段网络传输确定性”向“全周期端到端应用确定性”演进的核心需求，本课题预期在系统机理表征、跨时间尺度模型承接与在线重构机制三个方面形成如下创新点："
    )
    add_body_para(
        cell,
        "**1. 提出面向应用确定性的多跳 TSN 网算控静态联合调度模型与 CUC–CNC 共识 ADMM 交替求解机制（机理与静态建模创新）**：针对现有控制驱动型 TSN 雾计算排表研究（如 Barzegaran 与 Pop [22]）将控制器采样周期与反馈增益离线固定在优化环外导致可行域显著受限的问题，本文利用下行首跳 IEEE 802.1Qbv 门控定时发包特性彻底吸收边缘计算耗时抖动，并引入零额外通信开销的上一周期指令补偿增广状态反馈 $u_i(k) = -K_{x,i}x_i(k) - K_{u,i}u_i(k-1)$，消除了传统静态输出反馈 LMI 必须强制块对角结构带来的附加保守性，构造出所有固定增益退化曲线的最优下包络——最优控制误差曲线 $J_i^*(T_i, \\vartheta_i)$；同时将经典 Korst 周期无冲突定理推广至谐波周期可变场景，设计对齐 IEEE 802.1Qcc 控制面的时延-周期双变量共识 ADMM 算法，通过拉格朗日对偶乘子双向反馈实现控制整定与算网 MISOCP 编排的全局协同收敛。"
    )
    add_body_para(
        cell,
        "**2. 提出基于静态基准李雅普诺夫稳定证书严密承接与二阶锥凸化重构的亚毫秒级在线三维抗扰调度方法（动态跨维互济创新）**：针对通用边缘节点混部工业 AI 算力抢占与突发业务流挤压下传统“独立事件触发控制 + 独立算网优先级队列”割裂失配的局限，本文证明并利用静态部署期协方差上界之逆 $P_i^* = (\\Sigma_i^*)^{-1}$ 直接构造运行期一步控制李雅普诺夫（CLF）衰减约束，实现了静态与动态两阶段理论模型的严密衔接；通过引入有效资源辅助变量（$\\tilde{\\alpha}_i=\\gamma_i\\alpha_i, \\tilde{\\beta}_i=\\gamma_i\\beta_i$）与围绕基准时延的一阶灵敏度展开，将含离散触发开关与连续算网配额乘积耦合、且计入有限步计算截断误差的非凸问题紧致转化为单步凸二阶锥规划（SOCP），自然实现了“平稳低误差回路按需跳过本周期更新以让出算网资源，集中优先保障受扰严重的高危回路”的亚毫秒级双向互济。"
    )
    add_body_para(
        cell,
        "**3. 提出融合实时控制裕度安全偏移半径预筛与切换周期无扰增益切换的不停产增量重构方法（在线平滑重构创新）**：针对柔性产线在线新增工位回路与局部链路故障改道中“存量流全部固定导致碎片阻塞、准入率低”与“全网全局重排引发在运设备相位跳变震荡”的两难矛盾，本文首次将运行期实时监测的控制李雅普诺夫函数值引入 TSN 与边缘算力增量重排约束，定量导出关于当前李雅普诺夫值单调递减的安全时延偏移容忍半径 $\\bar{\\Delta}_i(V_i)$；建立了“高危存量回路保持参数固定以实现零扰动保护 + 平稳存量回路安全半径内进行稀疏微调 + 切换过渡周期与新稳态增益同步无扰切换（Bumpless Transfer）”的三维增量重构机制，在零停产、零超差与极低门控表更新开销下完成系统结构平滑演进。"
    )


def fill_section_5_foundation_and_conditions(doc):
    """Fill Table 5 (body[34]): 五、研究基础与工作条件（不少于500字）."""
    cell = doc.tables[5].rows[0].cells[0]
    clear_cell_keep_header(cell)

    add_sub_heading(cell, "5.1 与本项目相关的前期研究工作积累基础", level=1)
    add_body_para(
        cell,
        "围绕本课题研究内容，本人已完成工业确定性网络标准（IEEE 802.1Qbv / 802.1Qcc、IEC/IEEE 60802）、中国信通院《新型工业网络体系架构蓝皮书（2025年）》及国内外网算控协同领域核心文献的系统调研，明确了全生命周期三阶段研究路线，并**已独立推通研究点一（第 3 章）的完整数学模型与 Python 数值核验脚本**，取得了扎实的阶段性预实验成果："
    )
    add_body_para(
        cell,
        "**（1）底层数学推导与模块交叉验证已全部通过**：在课题组工作站上基于 Python 完成了研究点一五大核心模块的独立基准比对：① 单周期内输入时延增广离散模型与连续时间微步长精细积分比对（30 个周期最大相对误差仅 $1.4 \\times 10^{-13}$）；② Van Loan 离散白噪声协方差公式与 20,000 次蒙特卡洛仿真比对（最大相对偏差 `0.95%`）；③ 双 LMI 整定增益与穷举全局最优增益比对（次优间隙 $\\le 1.68\\%$）及跨章逆矩阵证书 $P_i^*=(\\Sigma_i^*)^{-1}$ 正定衰减特征值核验（残差 $\\approx 6\\times 10^{-10}$）；④ 扩展 Korst 可变谐波周期无冲突条件与超周期逐微秒时间轴暴力展开碰撞检测比对（20,000 组随机实例 **0 例不符**）。"
    )
    add_body_para(
        cell,
        "**（2）单回路最优控制误差曲线与可行时延域扩张预实验已完成**：以典型精密直线伺服进给轴位置外环（速度内环时间常数 5 ms，工艺容差要求 $3\\sigma \\le 20\\,\\mu\\mathrm{m}$、连续衰减率 $\\chi = 20\\,\\mathrm{s}^{-1}$、速度指令标准差上限 300 mm/s）开展闭环预实验，结果如图 5-1 与表 5-1 所示。预实验定量证实：① 在 $T = 1\\,\\mathrm{ms}$ 周期下，本文三维联合同步重整定将满足应用确定性要求的最大可容忍时延从传统串行固定增益方案的 0.16 ms 大幅扩张至 **0.98 ms（提升 6.1 倍）**，其中上一周期指令补偿项 $-K_{u,i}u_i(k-1)$ 单独贡献了 0.75 ms → 0.98 ms 的无代价提升；② 图 5-1(b) 揭示了重要机理规律——按标称时延 $0.5T$ 整定的固定补偿增益在实际时延更小（如 0.1 ms）时反而因“过补偿”突破容差上限甚至失稳，从动力学根源上证实了依托 TSN 门控消抖固定时延并联合整定增益的必要性。"
    )

    add_figure(
        cell,
        FIG_5_1,
        "图 5-1  研究点一预实验结果：(a) 不同谐波周期下的最优控制误差曲线；(b) 重整定下包络与固定增益退化曲线对比；(c) 不同调度策略下的最大可容忍闭环时延对比。",
        width_cm=15.4,
    )

    add_three_line_table(
        cell,
        "表 5-1  前期预实验中不同控制与调度耦合策略下的最大可容忍闭环时延对比",
        ["候选采样周期", "本文三维联合：重整定 $K=[K_x, K_u]$", "消融方案：无历史补偿 ($K_u=0$)", "传统串行：固定零时延增益", "可行时延域扩张倍数"],
        [
            ["$T = 1\\,\\mathrm{ms}$", "**0.98 ms**（覆盖单周期 98% 区间）", "0.75 ms", "0.16 ms", "**6.1 倍**"],
            ["$T = 2\\,\\mathrm{ms}$", "**0.46 ms**", "0.38 ms", "0.21 ms", "**2.2 倍**"],
            ["$T = 4\\,\\mathrm{ms}$", "不可行（零时延误差已达 11 μm）", "不可行", "不可行", "由周期变量自动排除"],
        ],
        col_widths_dxa=[1400, 2460, 1950, 1850, 1300],
        col_aligns=["center", "center", "center", "center", "center"],
        font_half_pts=18,
    )

    add_sub_heading(cell, "5.2 实验工作条件、尚缺少的实验条件及拟解决途径", level=1)
    add_body_para(
        cell,
        "**（1）已具备的实验与研究条件**：所在实验室长期从事网络传输控制、确定性网络与边缘计算资源调度研究，拥有充足的多核高性能计算服务器与开发工作站；项目已配置并跑通基于 `Python 3 + NumPy/SciPy + CVXPY + Clarabel + SCIP` 的完整科学计算与凸半定/二阶锥/混合整数优化软件环境，依托学校图书馆拥有 IEEE Xplore、ACM Digital Library、CNKI 等完备文献与国际标准检索渠道。"
    )
    add_body_para(
        cell,
        "**（2）尚缺少的实验条件及拟解决途径**：① *尚缺少多轴工业伺服电机与多跳商用硬件 TSN 交换机联合实物测试平台*——**拟解决途径**：严格采用国际标准 **IEC/IEEE 60802 工业自动化测试集**标定拓扑、帧长、同步保护带与转发时延参数，并直接引用 *IEEE TIE / TII* 权威文献经真实直线电机与运动控制平台系统辨识公开的连续状态空间参数与扰动谱，构建微秒级离散事件（门控开闭与 CPU 速率抢占）与连续时间微分方程耦合的高保真闭环仿真器进行严谨验证；② *在 12~16 条回路满载压测下纯开源混合整数二阶锥求解器分支定界耗时可能偏长*——**拟解决途径**：利用北京邮电大学教育邮箱申请 **Gurobi 学术免费许可（Academic License）** 加速旋转二阶锥混合整数求解，并结合串行可行解热启动（Warm-Start）与控制稳定裕度变量预筛冻结技术大幅缩减搜索空间。"
    )


def fill_section_6_work_plan(doc):
    """Fill Table 6 (body[36]): 工作计划 (Rows 2..8 = 7 stages)."""
    tbl = doc.tables[6]
    plan_rows = [
        (
            "2026.09 – 2026.12",
            "完成工业应用确定性与网算控协同文献调研；推通研究点一完整数学模型与单回路预实验验证；撰写开题报告并参加开题答辩。",
            "完成开题报告与答辩，跑通研究点一模型核验代码。",
        ),
        (
            "2027.01 – 2027.03",
            "搭建多跳汇聚 TSN（4~6 台交换机、8~16 条异构回路）微秒级闭环仿真平台；实现研究点一共识 ADMM 算法与 5 组基线对比及消融实验。",
            "获得研究点一完整多跳闭环仿真数据与规范实验图表。",
        ),
        (
            "2027.03 – 2027.04",
            "系统整理研究点一理论推导、可行域嵌套证明与多跳准入实验结果，撰写学术小论文并完成期刊/会议投稿。",
            "完成高水平学术小论文 1 篇撰写与投稿。",
        ),
        (
            "2027.05 – 2027.07",
            "开展研究点二（随机扰动下动态联合调度）研究：实现基于基准李雅普诺夫矩阵承接的二阶锥凸化单步 SOCP 求解器与并发抗扰实验。",
            "完成研究点二闭环仿真验证，顺利通过硕士中期考核。",
        ),
        (
            "2027.08 – 2027.10",
            "开展研究点三（业务与拓扑变更下增量重构调度）研究：开发实时稳定裕度安全偏移半径预筛增量 MISOCP 与切换过渡周期无扰增益切换模块。",
            "完成热增工位与链路故障改道实验，打通三阶段全周期代码库。",
        ),
        (
            "2027.11 – 2028.01",
            "对全套纯 Python 仿真源码逐行自查、补充公式映射注释并按学校规范整理归档；整合第 1~6 章成果撰写硕士学位论文初稿。",
            "完成硕士学位论文完整初稿及可公开存档的仿真源码包。",
        ),
        (
            "2028.02 – 2028.05",
            "根据导师审阅意见、查重检测及盲审专家反馈修改打磨学位论文，制作毕业答辩 PPT 并参加硕士学位论文答辩。",
            "通过学位论文评阅盲审，顺利完成硕士毕业答辩。",
        ),
    ]
    for idx, (t_span, content, outcome) in enumerate(plan_rows):
        row = tbl.rows[2 + idx]
        vals = [t_span, content, outcome]
        aligns = ["center", "left", "left"]
        tcs = row._tr.findall(qn("w:tc"))
        for c_i, tc in enumerate(tcs):
            for p_old in list(tc.findall(qn("w:p")))[1:]:
                tc.remove(p_old)
            p = Paragraph(tc.find(qn("w:p")), doc._body)
            for r in list(p._p.findall(qn("w:r"))):
                p._p.remove(r)
            set_para_format(
                p, align=aligns[c_i], first_line_dxa=0,
                before_dxa=20, after_dxa=20, line_val=280, line_rule="auto"
            )
            r = p.add_run(vals[c_i])
            set_run_style(r, font_half_pts=20, bold=False, east_asia="宋体")


def count_chinese_chars_in_cell(cell) -> int:
    """Count pure Chinese characters (excluding P0 prompt header) inside a section table cell."""
    tc = cell._tc
    # Collect all w:t texts except top-level P0 header
    top_ps = tc.findall(qn("w:p"))
    header_p = top_ps[0] if top_ps else None
    total_txt = []
    for elem in tc.iter():
        if elem is header_p:
            continue
        if elem.tag == qn("w:t") and elem.text:
            total_txt.append(elem.text)
    # Subtract P0 header text explicitly
    hdr_txt = "".join(t.text or "" for t in header_p.findall(".//" + qn("w:t"))) if header_p is not None else ""
    joined = "".join(total_txt)
    if joined.startswith(hdr_txt):
        joined = joined[len(hdr_txt):]
    cn_chars = re.findall(r"[\u4e00-\u9fff]", joined)
    return len(cn_chars)


def main():
    doc = docx.Document(TEMPLATE_PATH)
    fill_cover_and_info_table(doc)
    fill_section_1_rationale(doc)
    fill_section_2_contents_and_goals(doc)
    fill_section_3_scheme_and_feasibility(doc)
    fill_section_4_innovations(doc)
    fill_section_5_foundation_and_conditions(doc)
    fill_section_6_work_plan(doc)

    doc.save(OUTPUT_PATH)
    print("Saved DOCX:", OUTPUT_PATH)

    # Audit section Chinese character counts vs official BUPT minimums
    thresholds = [
        (1, "一、立题依据", 800),
        (2, "二、研究内容和目标", 2500),
        (3, "三、研究方案设计及可行性分析", 800),
        (4, "四、本研究课题可能的创新之处", 500),
        (5, "五、研究基础与工作条件", 500),
    ]
    total_cn = 0
    for tbl_idx, name, min_req in thresholds:
        c = doc.tables[tbl_idx].rows[0].cells[0]
        cnt = count_chinese_chars_in_cell(c)
        total_cn += cnt
        status = "PASS" if cnt >= min_req else "FAIL"
        print(f"  [{status}] {name}: {cnt} 纯汉字 (模板要求 >= {min_req})")
    print(f"  Total pure Chinese characters across 5 main sections: {total_cn}")


if __name__ == "__main__":
    main()
