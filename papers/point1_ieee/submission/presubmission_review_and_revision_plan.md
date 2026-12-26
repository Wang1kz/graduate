# M7 产出物 4 · 模拟同行评审体检与投稿前修改闭环计划（Pre-Submission Review & Revision Plan）

基于 `sci-skills-presubmission-review`（贡献定位 `CONTRIBUTION`、方法与统计严谨性 `METHODS`、表达与排版合规 `COMMUNICATION` 三独立审稿视角）及 `sci-skills-aigc-authorial-rewriting` 作者化表达审计，对 `papers/point1_ieee/` 完整 13 页双栏稿件进行投稿前体检。

**当前综合就绪度评估**：**`CONDITIONALLY_READY` → 完成作者署名与 Overleaf 二次重编确认后即达 `READY`**（全部技术、排版与方法论阻塞项均已在本轮 M7 终稿中闭环修复）。

---

## 一、已在 M7 终稿 `main.tex` / `references.bib` 中闭环解决的修改项（`已核实`）

| 编号 | 审稿视角与严重度 | 发现位置与具体问题 | 已执行的精确修复方案 | 状态 |
| :--- | :--- | :--- | :--- | :---: |
| **R-1** | `COMMUNICATION` (`BLOCKER`) | **Overleaf 13 页首编 PDF 公式与宽表超栏**：式 (8)、(10)、(16)、(19-C1)、(25) 超出 `3.5 in` 单栏宽度，式 (2)/(3)/(4)/(17)/(22)–(24) 编号被迫挤至下一行；`Table II` 超出单栏、`Tables I, III–VI` 超出 `7.16 in` 双栏版心。 | 全部 12 处宽公式拆分为均衡多行 `aligned`/`align`；6 张表全部改为显式 `p{...in}` 自动换行定宽列（单栏表总宽 `3.42 in <= 3.50 in`，双栏表总宽 `6.89–7.04 in <= 7.16 in`），并在 `verify_latex_and_page_budget.py` 中新增物理表宽硬校验。 | **已闭环** |
| **R-2** | `COMMUNICATION` (`MODERATE`) | **BibTeX 标准号渲染瑕疵与末页双栏失衡**：首编 PDF 第 12–13 页 `[1]` 渲染为 `60 802`，`[3]/[4]/[7]` 出现 `IEEE Std. IEEE Std` 重复前缀，`[24]` 缺失 `arXiv:2405.12762` 标识，且第 13 页仅左栏有文献。 | 在 `references.bib` 中为 `{60802}` 加花括号保护、去除 `number` 字段冗余 `IEEE Std` 前缀、为 `[24]` 增补 `howpublished = {arXiv preprint arXiv:2405.12762}`；在 `main.tex` 增补 `\IEEEtriggeratref{14}` 平衡末页双栏文献。 | **已闭环** |
| **R-3** | `METHODS` (`MODERATE`) | **`N=12` 非凸混合整数 ADMM 局部均衡物理机制解释**：`Table V` 中 `N=12`（`F_max=3.2` 核）终止于 `r_b=0, r_tau=2.38 us`（`+14.8235%` 间隙），审稿人易追问为何未降至 `< 1 us` 以及是否影响闭环安全认证。 | 在 Section VI-D 明确阐明：紧算力单区段高负载下，离散无重叠门窗边界在连续抛物线目标 $\vartheta_i$ 与最近可行门窗 $\tau_i$ 间产生 `2.38 us` 台阶偏移；`Algorithm 1` 第 12 行严格在**实际落地的 CNC 时延 $\tau_i^*$** 处重解双 LMI SDP 并校验 $P_i^* \succ 0$，保证 100% 闭环物理有效性。 | **已闭环** |
| **R-4** | `COMMUNICATION` (`MINOR`) | **IEEE 投稿门户摘要字数限制与双刊格式兼容**：原摘要约 246 词逼近 ScholarOne 250 词硬上限；若改投 IEEE T-ASE 需提供 100–300 词 `Note to Practitioners`，且正文缺少显式合规与数据可用性声明节。 | 摘要精炼至 **218 词**（保留全部方法机制与核心量化指标）；在摘要下方内置 T-ASE 专属 185 词 `Note to Practitioners`（`\iffalse/\iftrue` 一键切换）；在文末新增 `Data Availability and Compliance Statements` 节并优化套话连接词。 | **已闭环** |

---

## 二、正式提交前需作者/导师确认的事项（`AUTHOR_INPUT_NEEDED`）

1. **A-1（署名与基金填充）**：将真实作者顺序、单位英文标准拼写、通讯作者邮箱与资助基金号填入 `main.tex` `\author{...}`。
2. **A-2（目标期刊篇幅与超页费决策）**：当前双栏实编篇幅约 **12.8 页**：
   - 若首投 **IEEE TNSM**（10 页免费 + 超页费）并接受常规 2–3 页超页预算，可直接以当前 12.8 页完整版提交（信息量与多交换机实验支撑最饱满）；
   - 若首投 **IEEE T-ASE**（12 页免费基准）且希望**零超页费**，仅需将 `Figs. 2–6` 的 `width=0.92\textwidth` 微调至 `0.84\textwidth` 并紧缩约 250 词过渡句，即可无损压入 12.0 页以内。
3. **A-3（Overleaf 重编目视终检）**：同步最新 GitHub 提交并在 Overleaf 重新编译导出最终 `main.pdf`。

---

## 三、潜在审稿人尖锐意见预判与答复预案（Proactive Rebuttal Playbook）

| 潜在审稿质询焦点 | 风险等级 | 现有正文锚点证据 | 一审 Rebuttal 预备应对策略 |
| :--- | :---: | :--- | :--- |
| **Q1：为何采用微秒级离散事件 + 10 us 连续 SDE 仿真而非硬件 TSN 交换机实物测试床？** | 高（`MAJOR`） | Section VI-C/E（严格 `Q7>Q0` 端口队列、前瞻保护带拦截 `109,434` 次非抢占背景帧、`[0.55,1.0]` 随机执行抖动、`tsnkit` 100 ns 表导出）、Section VII-A/B | 强调本研究聚焦多回路部署期 CUC–CNC 跨层联合求解与可扩展架构验证（覆盖 17 台交换机 66 链路）；我们的导出器已原生生成 100 ns 粒度 `tsnkit` 配置并给出 Linux `SCHED_DEADLINE` 与 `ETF` 硬件发包映射，同时在 Section VII-B 诚实界定了物理网卡 DMA 抖动与本地驱动器看门狗保护边界。若审稿期实验室具备 2–3 台 TSN 开发板（如 Intel i210/i225 + TTTech/NXP 评估板），可补充单回路硬件在环（HIL）门前消抖波形作为小规模实物佐证。 |
| **Q2：最短路固定路由（Assumption A4）与零等待约束在环网/网状拓扑下是否会限制可行性？** | 中（`MODERATE`） | Section III-D、Section VI-B（30%→35% $\omega_{\mathrm{TT}}$ 瓶颈转移诊断）、Section VII-B 第 1 条 | 正文已通过 30%→35% 配额对照实验主动揭示了 `N=14→15` 处零等待门窗打包瓶颈，并量化了“零等待换取 17 交换机耗时仅增 1.41 倍（`58.05->81.59 s`）”的计算收益；可在答复信中给出在瓶颈汇聚干线引入有界单跳缓存偏移变量 $\Delta q_{i,e} \ge 0$ 的线性扩展形式。 |
| **Q3：部署后若边缘服务器发生瞬时算力过载或容器干扰，静态配置如何保障安全？** | 中（`MODERATE`） | Lemma 1、Algorithm 1 第 12 行（输出全部回路特征值核验通过的正定衰减证书 $P_i^* = (\Sigma_i^*)^{-1} \succ 0$）、Section VII-B 第 4 条 | 说明静态联合配置输出的正定矩阵 $P_i^*$ 恰为运行时在线调度的控制李雅普诺夫函数（CLF）底座——当运行时监测到 $d_{i,k}^{\mathrm{exec}}$ 逼近 $t_i^{\mathrm{c}}$ 时，可依据 $z_i^\top P_i^* z_i$ 实时裕度触发预计算的谐波降频或驱动器本地安全回退，无需在线重解全局 MILP（同时这也是作者硕士论文后续章节的自然衔接）。 |
