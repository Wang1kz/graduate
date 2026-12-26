# M7 产出物 5 · 投稿信（Cover Letter）与核心亮点/图形摘要说明（Highlights & Dissemination）

> **使用说明**：将下方方括号 `[...]` 中的目标刊名、主编称呼、作者署名与单位信息替换为最终确认内容后，直接导出为 PDF 或粘贴至 ScholarOne / IEEE Author Portal 的 Cover Letter 文本框。全文所有指标均 100% 锁定已核实实验真值。

---

## 一、IEEE Transactions 投稿信模板（Cover Letter）

```text
[Date: Month Day, Year]

Dear Editor-in-Chief and Editorial Board of [IEEE Transactions on Network and Service Management / IEEE Transactions on Automation Science and Engineering],

Please find enclosed our original regular research manuscript entitled "Application-Oriented Deterministic Co-Configuration of Control, Edge Computing, and Multi-Hop IEEE 802.1Qbv TSN via Dual-Consensus ADMM" by [Yikai Wang, Co-Author Names] for consideration for publication in [IEEE Transactions on Network and Service Management / IEEE Transactions on Automation Science and Engineering].

As industrial automation migrates toward containerized virtual programmable logic controllers (vPLCs) consolidated on shared multi-core edge servers over multi-hop IEEE 802.1Qbv Time-Sensitive Networking (TSN), field commissioning still partitions timing budgets sequentially across control, compute, and network domains. Under multi-loop contention, this decoupled workflow triggers premature gate-scheduling failure and phase-mismatch servo oscillations even when packet delivery itself is jitter-free.

To resolve this cross-layer bottleneck while respecting the IEEE 802.1Qcc architectural boundary between the user-domain Centralized User Configuration (CUC) and the network-domain Central Network Controller (CNC), this paper makes four contributions:
1. We establish a constant-delay three-dimensional co-configuration model in which holding early-finished vPLC packets until the scheduled downlink first-hop 802.1Qbv gate opening absorbs execution-time variance and turns closed-loop delay into an exact deployment constant.
2. We formulate a non-conservative dual-LMI convex semidefinite program over input-memory-augmented plant dynamics that separates steady-state covariance bounding from continuous-time-consistent exponential decay, exporting certified positive-definite Lyapunov matrices P_i^* = (\Sigma_i^*)^{-1} > 0 and lower-envelope optimal error curves.
3. We design an IEEE 802.1Qcc-aligned CUC-CNC dual-consensus ADMM algorithm pairing closed-form piecewise-parabolic CUC lookups with a commercial-solver-free two-stage HiGHS outer-approximation MILP and Clarabel interior-point rotated-cone CNC solver, requiring less than 1.5 KB of scalar shadow-price exchanges without exposing raw plant dynamics or network gate states.
4. Across a 5-switch benchmark and multi-zone IEC/IEEE 60802 workshop trees scaling from 5 to 17 switches (18 to 66 directed links, 6 to 14 round-trip hops) audited in an independent packet-level 802.1Qbv and 10-us continuous-time stochastic servo simulator, our framework increases admitted loop capacity by 1.67x-2.50x, matches a 32-segment centralized reference within +0.0034% to +0.1974% on tractable instances (N <= 8), and remains exclusively feasible at 13-17 switches with zero time-triggered packet jitter and 85.10% +/- 1.09% continuous-time 3-sigma tolerance occupancy across ten independent random seeds.

This manuscript is original, has not been published previously, and is not under consideration for publication elsewhere. All authors have approved the manuscript and agree with its submission to [Journal Name]. The authors declare no conflicts of interest.

Thank you very much for your time and consideration.

Sincerely,

[Corresponding Author Name], [IEEE Membership Grade, if applicable]
School of Information and Communication Engineering
Beijing University of Posts and Telecommunications (BUPT), Beijing 100876, China
E-mail: [corresponding_author@bupt.edu.cn]
ORCID: [0000-0000-0000-0000]
```

---

## 二、五大核心研究亮点（Key Highlights，适用于投稿系统摘要栏与学术汇报）

- **Downlink TAS Gate De-Jittering**: Absorbs variable multi-core vPLC execution time at the first-hop IEEE 802.1Qbv egress gate, pinning end-to-end closed-loop delay to an exact deployment constant with `0.000 us` packet jitter under `500–1500 B` background bursts.
- **Non-Conservative Dual-LMI Control Synthesis**: Decouples steady-state covariance bounding from exponential decay over augmented state `[x(k); u(k-1)]`, expanding admissible 1 ms servo delay slack by `6.1x` (`0.16 ms -> 0.98 ms`) with certified Lyapunov matrices `P_i^* = (\Sigma_i^*)^{-1} > 0`.
- **IEEE 802.1Qcc Privacy-Preserving Dual-Consensus ADMM**: Coordinates sub-millisecond closed-form CUC parabolic lookups with a two-stage HiGHS/Clarabel MISOCP CNC scheduler using `< 1.5 KB` scalar price exchanges, achieving `+0.0034%` to `+0.1974%` gaps at `N <= 8` and `2.03x` speedup over time-limited centralized MILP at `N = 10`.
- **Multi-Zone Topology Scalability up to 17 Switches (66 Links)**: Spatially tilts edge CPU quotas toward 14-hop far-zone servos (`0.4708 core` vs. `0.2158 core` near-zone), remaining exclusively AoD-feasible at `S = 13` and `S = 17` switches with near-flat solver runtime (`58.05 s -> 81.59 s`).
- **Standards-Ready Toolchain**: Directly exports 100-ns-tick `tsnkit` switch tables alongside Linux `SCHED_DEADLINE` CPU parameters and NIC `ETF` LaunchTime offsets, boosting shop-floor loop capacity by `1.67x–2.50x`.

---

## 三、IEEE Xplore 图形摘要（Graphical Abstract）配置说明

若目标期刊投稿系统提供可选的 **Graphical Abstract** 上传槽位（IEEE Xplore 摘要页展示）：
- **推荐直接使用图件**：`papers/point1_ieee/figures/fig1_timing_and_admm.pdf`（或同目录 `300 DPI` `fig1_timing_and_admm.png`，分辨率 `3316 × 2365 px`）。
- **选用依据**：该图完整自包含展示了上半部分的“多跳零等待转发 + 边缘算力消抖 + 增广延迟补偿控制”单周期物理机制与下半部分的“对齐 IEEE 802.1Qcc 的 CUC–CNC 双共识 ADMM + 正定衰减证书输出”闭环流程，且不含任何需要二次授权的第三方素材。
