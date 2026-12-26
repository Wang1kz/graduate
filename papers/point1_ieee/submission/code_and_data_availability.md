# M7 产出物 3 · 代码、数据与仿真原型可复现性说明（Code, Data & Prototype Availability）

> **证据边界声明**：遵循 `SCI-Skills` 零虚构原则，本文档仅盘点仓库内已实际存在并核验通过的真实脚本、CSV 数据集与运行日志，**绝不编造尚未注册的外部 DOI 或公开仓库链接**。待作者或导师决定公开托管平台后，按文末模板填入真实永久标识符。

---

## 一、论文图表与真实数据源—代码一对一溯源清单（`已核实`）

| 论文图表 / 章节 | 图表类型 | 只读真实输入 CSV 数据集 | 求解 / 仿真生成源码 | 独立英文绘图源码 | 验证日志 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Fig. 1** (`fig1_timing_and_admm.pdf`) | `EXPLANATORY` | 方法时序与算法结构（无实验像素） | `scripts/point1/{control_cuc,cnc_misocp,admm_solver}.py` | `papers/point1_ieee/scripts/plot_ieee_fig1.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 2(a)** (`fig2_capacity_and_cost.pdf`) | `RESULT` | `figures/point1/data/exp1_capacity_sweep.csv` | `scripts/point1/run_all_experiments.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 2(b) & Fig. 3(b)** | `RESULT` | `figures/point1/data/exp2_cost_vs_loops.csv` | `scripts/point1/run_all_experiments.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 3(a)** (`fig3_cost_breakdown_and_margin.pdf`) | `RESULT` | `figures/point1/data/exp2b_fixed_load_breakdown.csv` | `scripts/point1/run_all_experiments.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 4 & Table IV** (`N=8`, 10 seeds, 50 runs) | `RESULT` | `figures/point1/data/exp4_closed_loop_stats.csv`, `exp4_closed_loop_trajectories.csv` | `scripts/point1/tsn_sim.py`, `run_m5_followup.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 5 & Table V** (`N=4..12` ADMM vs. 32-seg PWL) | `RESULT` | `figures/point1/data/exp3_admm_trace.csv`, `exp3_centralized_gap.csv` | `scripts/point1/admm_solver.py`, `run_m5_followup.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Fig. 6** (`fig6_resource_and_gcl.pdf`) | `RESULT` | `figures/point1/data/exp4_resource_allocation.csv`, `exp4_gcl_windows.csv`, `exp4_gate_dejitter.csv` | `scripts/point1/cnc_misocp.py`, `tsn_sim.py` | `papers/point1_ieee/scripts/plot_ieee_results.py` | `papers/point1_ieee/evidence/ieee_figures.log` |
| **Table VI** (`S ∈ {5,9,13,17}` & `S=17` 10-seed audit) | `RESULT` | `papers/point1_ieee/data/exp5_topology_scalability.csv`, `exp5_closed_loop_S17_summary.csv`, `exp5_closed_loop_S17_seeds.csv`, `exp5_S17_certificates.csv` | `scripts/point1/run_exp5_topology_scalability.py` | LaTeX `Table VI` 直接引用 CSV 实测值 | `papers/point1_ieee/evidence/scalability.log` |

---

## 二、原型运行环境与完全开源求解器栈（`已核实`）

本原型全部依赖开源学术软件栈，**无需 Gurobi / CPLEX / MOSEK 等商业许可证**，任何审稿人或读者均可在 macOS / Linux / Windows 标准 Python 环境下直接复现：

- **Python 版本**：Python 3.13（兼容 Python 3.10+）
- **核心数值与优化库**：`numpy`、`scipy`（矩阵指数与离散 Lyapunov 方程求解）、`cvxpy 1.9.4`、`highspy 1.16.1`（Stage-A 混合整数线性外逼近求解器）、`clarabel 0.11.1`（双 LMI 半定规划与 Stage-B 精确内点旋转二阶锥求解器）、`matplotlib`（出版级矢量绘图）
- **标准 TSN 配置导出接口**：`scripts/point1/cnc_misocp.py` 中的 `export_tsnkit_configs()` 直接输出 100 ns 时钟周期对齐的 `GCL.csv`、`OFFSET.csv`、`QUEUE.csv`、`ROUTE.csv`，兼容开源 `tsnkit` 工具链。

### 一键复现实验与英文图表命令
```bash
# 1. 运行多交换机拓扑扩展性 (S=5/9/13/17) 与 S=17 十种子微秒级闭环验证
.venv/bin/python scripts/point1/run_exp5_topology_scalability.py

# 2. 从锁定的真实 CSV 重新渲染全部 6 幅英文 IEEE 矢量 PDF 与 300 DPI PNG 图件
.venv/bin/python papers/point1_ieee/scripts/plot_ieee_results.py

# 3. 执行 IEEEtran LaTeX 语法、52 处交叉引用、26 篇文献、表宽与篇幅静态审计
/usr/bin/python3 papers/point1_ieee/scripts/verify_latex_and_page_budget.py
```

---

## 三、IEEE 正文与投稿系统可用性声明标准文本（Data and Code Availability Statement）

### 方案 A（当前默认写入 `main.tex`：审稿期随补充材料提交 / 录用后归档 Zenodo 或 IEEE DataPort + GitHub 永久 DOI）
> **Data Availability Statement:** All Dual-LMI SDP, two-stage HiGHS/Clarabel MISOCP, CUC--CNC dual-consensus ADMM, discrete-event IEEE 802.1Qbv TAS simulator, and CSV/plotting scripts reproducing Figs. 1--6 and Tables III--VI are self-contained in Python 3.13 without proprietary solver dependencies. The reproducibility package is available for peer review as supplementary material and will be permanently archived on GitHub and Zenodo/IEEE DataPort under an open-source MIT license upon publication.

### 方案 B（若导师同意在投稿前即刻建立独立公开匿名或实名仓库）
1. 建议新建独立公开英文代码仓（**注意不要直接公开包含中文毕业大论文全文的私人总仓**，仅抽取 `scripts/point1/`、`figures/point1/data/*.csv`、`papers/point1_ieee/data/*.csv` 与 `papers/point1_ieee/scripts/` 独立建仓，附上 `LICENSE (MIT)` 与 `requirements.txt`）；
2. 在 Zenodo 关联该独立 GitHub Release 生成真实永久 DOI 后，将真实 URL 与 DOI 替换入 `main.tex` 的 `\section*{Data Availability and Compliance Statements}`。
