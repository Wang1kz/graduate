# M7 产出物 2 · IEEE Transactions 投稿检查清单（Submission Checklist）

**适用稿件**：`papers/point1_ieee/main.tex`  
**论文题目**：*Application-Oriented Deterministic Co-Configuration of Control, Edge Computing, and Multi-Hop IEEE 802.1Qbv TSN via Dual-Consensus ADMM*  
**核验日期**：2026-12-27

---

## 一、目标期刊规则对比与选刊开关（`已核实` / `待核实`）

| 核查维度 | 首选主投 A：**IEEE TNSM** | 并列主投 B：**IEEE T-ASE** | 冲刺备选 C：**IEEE IoT-J** | 当前稿件就绪状态 |
| :--- | :--- | :--- | :--- | :--- |
| **投稿系统入口** | ScholarOne (`https://mc.manuscriptcentral.com/tnsm`)（`已核实`） | IEEE Author Portal (`https://ieee.atyponrex.com/journal/t-ase`)（`已核实`） | IEEE Author Portal / ScholarOne（投稿前核对最新入口，`待核实`） | 源码包兼容两套系统 |
| **文档类与排版** | `\documentclass[journal]{IEEEtran}` 双栏 10pt（`已核实`） | `\documentclass[journal]{IEEEtran}` 双栏 10pt（`已核实`） | `\documentclass[journal]{IEEEtran}` 双栏 10pt（`已核实`） | **已就绪**（`main.tex` 第 1 行） |
| **免费基准页数与超页费** | 常规论文 10 页免费；第 11 页起约 \$220/页超页费（`已核实` 公开指南，具体以投稿页最新计费表为准 `待核实`） | 常规论文 8–12 页免费；第 13 页起约 \$175/页超页费（`已核实` IEEE-RAS 指南，投稿时二次确认 `待核实`） | 常规论文通常 10–12 页免费 + 超页费（以当期 Author Center 为准 `待核实`） | 实编约 **12.6–12.9 页**（若课题组希望零超页费投 T-ASE，仅需微缩约 0.6 页即可压入 12 页内） |
| **摘要字数上限** | 150–250 英文词（IEEE 统一门户校验上限 250 词，`已核实`） | 150–250 英文词（`已核实`） | 150–250 英文词（`已核实`） | **218 词**（`已核实` 通过） |
| **Note to Practitioners (NtP)** | **不需要**（保持 `main.tex` 中 `\iffalse`） | **强制要求**（摘要下方 100–300 词无重度公式工程说明，`已核实`） | **不需要**（保持 `\iffalse`） | **已内置一键开关**（`main.tex` 第 37 行改 `\iftrue` 即启用 185 词 NtP） |

---

## 二、格式、图表、公式与引用完整性核查表

- [x] **纯 ASCII 编码与语法闭合（`已核实`）**：`main.tex` 与 `references.bib` 均不含任何非 ASCII 隐藏字符、Markdown 反引号或未闭合括号，`verify_latex_and_page_budget.py` 静态审计 `PASS`（0 errors, 0 warnings）。
- [x] **单栏公式与双栏宽表零溢出（`已核实`）**：基于 Overleaf 首编 13 页 PDF 逐页排查，式 (2)/(3)/(4)/(8)/(10)/(15)/(16)/(17)/(19)/(22)/(23)/(24)/(25) 已全部重构为多行对齐结构；单栏 `Table II` 总物理宽度严格约束为 `3.42 in <= 3.50 in`，双栏 `Tables I, III, IV, V, VI` 总物理宽度严格约束在 `6.89–7.04 in <= 7.16 in` 内。
- [x] **图表编号、引用与分辨率（`已核实`）**：
  - 正文含 `Fig. 1`–`Fig. 6`（全部为嵌入 Type-42 TrueType 字体的矢量 PDF，配套 `300.000 DPI` PNG 与 `Fig. 1` SVG，采用 Okabe-Ito 色盲安全配色）、`Table I`–`Table VI`、`Algorithm 1`，全部按首次出现顺序编号并被正文显式引用。
  - `52/52` 处 `\label` 与 `\ref`/`\eqref` 一一对应，零悬空或未引用标签。
- [x] **参考文献核实与格式规范（`已核实`）**：
  - `26/26` 篇英文标准、期刊与会议文献均经仓库 PDF 或官方出版页核验卷期页码/DOI；
  - 已修正 `IEEEtran.bst` 下 `[1] IEC/IEEE {60802}` 数字断空、`[3]/[4]/[7]` 标准号 `IEEE Std.` 重复前缀及 `[24]` Clarabel `arXiv:2405.12762` 显示格式；
  - 已配置 `\IEEEtriggeratref{14}` 实现末页（第 13 页）双栏参考文献对称平衡。
- [x] **跨目录编译可移植性（`已核实`）**：已配置 `\graphicspath{{./}{figures/}{papers/point1_ieee/}{papers/point1_ieee/figures/}}` 与 `\IfFileExists` 文献路径自适应，无论在 Overleaf 同步整仓根目录还是单独打包上传 `papers/point1_ieee/` 均可直接编译。
- [x] **大论文中文资产隔离（`已核实`）**：`figures/point1/` 与 `docs/point1/` 保持 Git 零修改。

---

## 三、作者在投稿系统点击 Submit 前须人工补齐项（`AUTHOR_INPUT_NEEDED`）

- [ ] **1. 全体共同作者英文姓名、单位、邮箱与 IEEE 会员级别**：替换 `main.tex` 第 22–24 行的占位署名（确认通讯作者 `Corresponding Author` 标记）。
- [ ] **2. 全体作者 ORCID iD 绑定**：IEEE ScholarOne 与 IEEE Author Portal 均强制要求通讯作者（部分期刊要求全体作者）关联经过认证的 ORCID iD。
- [ ] **3. 基金资助致谢（Grant Acknowledgments）**：在 `\thanks{...}` 中填入导师确认的国家自然科学基金（NSFC）或省部级课题准确英文全称与编号；若无基金资助则删除占位句。
- [ ] **4. 作者简介与证件照（IEEE Biographies，可选/终稿阶段提供）**：初审投稿（Initial Submission）在 TNSM / T-ASE 中通常可省略作者照片与 Biography（节约篇幅）；录用或大修阶段按要求在 `\bibliography` 后追加 `\begin{IEEEbiography}`。
- [ ] **5. Overleaf 二次编译终检**：拉取最新 GitHub 提交后在 Overleaf 点击 **Recompile**，目视确认第 3/5/6/8/10/11/13 页公式、表格与末页双栏文献均衡无误，导出最终 `main.pdf` 及 LaTeX 源文件压缩包用于系统上传。
