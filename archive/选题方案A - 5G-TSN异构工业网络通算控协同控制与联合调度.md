# 硕士毕业论文选题方案 A · 5G-TSN 异构工业网络下边缘工控系统的通算控协同研究

> **适用背景**： 硕士学位论文 · 纯仿真实现（Python 离散事件与状态空间闭环仿真）  
> **论文结构定位**：聚焦两个层层递进的核心研究点——**研究点一（单回路微观机理：5G-TSN 时隙失配建模、门控相位对齐与边端双模预测控制）** $\rightarrow$ **研究点二（多回路宏观编排：基于控制信息价值 VoI 的 5G 空口、多跳 TSN 与边缘算力在线联合调度）**。

---

## 一、 整体研究背景与切入视角

根据工业互联网产业联盟发布的《新型工业网络体系架构蓝皮书（2025年）》，传统五层金字塔工控架构（ISA-95）正加速向扁平化的“云—边—端”算网控一体化架构演进：
1. **有线与无线异构确定性融合（蓝皮书第 14、25、35 页）**：现代柔性产线中，移动滑台、AGV、协作机械臂等现场装备需通过 **5G URLLC（超可靠低时延通信）** 实现免布线灵活接入，再经由 5G-TSN 转换网桥（DS-TT / NW-TT）汇入**车间有线 TSN（时间敏感网络）骨干网**，与部署在边缘算力节点的虚拟化控制器（vPLC）构成实时控制闭环。
2. **从“传输确定性”走向“应用确定性”（蓝皮书第 8、14、43 页）**：传统设计将无线空口、有线门控与控制算法割裂设计——通信侧只看平均时延或孤立丢包率，控制侧则假设时延服从平滑分布。在 5G 与 TSN 异构拼接界面上，**无线随机重传抖动与有线严格周期门控之间的“时隙失配（Slot Mismatch）”** 会引发控制生效时刻的剧烈阶跃跳变，成为制约高精度工业控制的核心瓶颈。

本选题紧扣上述异构融合痛点，以**信通院最擅长的“网络时序建模 + 跨层资源调度”为主干**，以**轻量级线性状态空间伺服/轨迹控制为闭环业务评价指标**，兼具鲜明的通信学科特色与通算控交叉创新性。

---

## 二、 研究点一：5G-TSN 时隙失配感知的门控相位对齐与边端双模预测控制

* **小论文参考题目**：*Slot-Mismatch-Aware Gate Phase Alignment and Dual-Mode Predictive Control for 5G-TSN Industrial Edge Systems*
* **核心科学问题**：当 5G 无线短包的随机 HARQ 重传抖动撞上 TSN 交换机的周期性开关门（GCL）时，端到端控制时延会发生怎样的畸变？如何联合配置 TSN 门控开门相位与边端控制律，消除“差之毫厘、晚之一拍”引发的轨迹超调？

### 1. 研究背景与具体场景
考虑车间内一台执行高速往返取放料或轨迹跟踪的移动工控设备（如电驱滑台或导轨式移动操作臂）：现场传感器每周期 $T_s$（如 `4 ms`）采集位置与速度状态，经 5G 上行传至边缘服务器 vPLC；边缘计算出速度指令后，经 5G-TSN 网桥进入有线 TSN 链路发往现场驱动器执行。

### 2. 国内外研究现状与现有不足
* **5G-TSN 网络传输现状**：3GPP R16/R17 标准将 5G 系统抽象为逻辑 TSN 网桥，近年研究（如 Li 等 *DecAge*, IEEE TNSE 2023；Zhang 等, IEEE TII 2024）开始利用全路径信息年龄（FP-AoI）协调 5G 与 TSN 调度。但多数工作仅优化网络队列时延均值，未刻画门控截断对物理运动状态预测的影响。
* **时延感知网络化控制现状**：已有云雾控制研究（如 Lyu 等, IEEE TASE 2025；Liu 等经典网络化预测控制 NPC, IEEE TIE 2007）针对随机时延设计了状态预测补偿器。
* **现有研究的断层（Research Gap）**：
  1. **忽视“多峰重传 + 周期门控”的时延阶跃放大机理**：5G URLLC 在阴影衰落与混合自动重传请求（HARQ）下呈现**离散多峰长尾时延**（首传峰、一次重传峰、二次重传峰）。若 TSN 门控按无线平均时延静态设门，哪怕无线传输仅慢 `0.1 ms` 越过关门时刻，报文就会被锁在网桥缓冲区多等整整一个周期 $T_s$，导致生效时延陡增数倍。
  2. **单侧优化存在性能天花板**：仅调控制算法救不回高达 30%~45% 的门控错失率；仅调 TSN 门控相位虽能大幅降低错失率，但残余的二次 HARQ 长尾包一旦超时，传统驱动器采用零阶保持（ZOH，死守上一拍加减速指令）仍会在轨迹拐点造成严重峰值超调。

### 3. 我们的研究做了什么（核心机制）
提出一种 **“网侧门控相位统计对齐 + 控侧边端双模协同兜底”** 的联合设计方法：
1. **建立 5G-TSN 跨网段时隙失配解析时序模型**：推导包含有限块长（FBL）短包误块率、HARQ 重传截断分布与 IEEE 802.1Qbv 周期门控向上取整算子的端到端生效时延分布公式。
2. **HARQ 分布感知的 TSN 门控相位偏移寻优**：以最小化闭环有效控制时延二阶矩及跨周期违约概率为目标，自动校准 TSN 门控在控制周期内的开门相位偏移 $\phi^*$，使首传抖动包与一次重传包实现“精准卡点过门”。
3. **边端双模预测控制机制**（呼应蓝皮书第 38 页“边缘指令与本地快速响应协同”）：边缘 vPLC 基于对齐门控时刻计算主指令 $u_k^{\text{cmd}}$，同时顺带前推一步生成跨窗失配时的平滑阻尼兜底指令 $u_k^{\text{bkp}}$ 随帧下发；驱动器在门控同步点若未收到当拍新帧，立即无扰切换至本地兜底前馈模式，取代传统盲目零阶保持。

### 4. 研究意义
* **理论意义**：揭示了无线随机重传与有线确定性门控在边界处的非线性时延跳变规律，建立了通信门控参数 $\phi$ 与控制误差方差的显式映射。
* **工程意义**：无需增加无线频谱带宽，仅通过微秒级门控相位重对齐与每帧增加 4 字节兜底载荷，即可大幅削减异构工控回路的峰值跟踪误差。

### 5. 初步系统建模与核心公式

#### (1) 被控物理设备状态空间模型
设伺服滑台/移动执行器在时刻 $t$ 的状态为位置与速度 $x(t) = [p(t), v(t)]^\top \in \mathbb{R}^2$，控制输入为速度给定 $u(t) \in \mathbb{R}$，驱动器速度内环等效时间常数为 $\tau_v$，$w(t)$ 为过程扰动：

$$\dot{x}(t) = A_c x(t) + B_c u(t) + w(t), \quad A_c = \begin{bmatrix} 0 & 1 \\ 0 & -1/\tau_v \end{bmatrix}, \; B_c = \begin{bmatrix} 0 \\ 1/\tau_v \end{bmatrix}$$

对于任意时间间隔 $\Delta t > 0$，零阶保持精确离散化转移矩阵与输入矩阵为：

$$\Phi(\Delta t) = e^{A_c \Delta t}, \quad \Gamma(\Delta t) = \int_0^{\Delta t} e^{A_c s} B_c \, \mathrm{d}s$$

#### (2) 5G 短包 HARQ 重传与边缘处理时延模型
设控制采样周期为 $T_s$，第 $k$ 拍采样时刻为 $t_k = k T_s$。在有限块长（Finite Blocklength, FBL）机制下，包长为 $L_b$ 比特、信道块长为 $n_b$ 符号、接收信噪比为 $\gamma$ 时，单次传输误块率（BLER）由 Polyanskiy 近似给出：

$$\varepsilon(\gamma, n_b) \approx Q\!\left( \sqrt{\frac{n_b}{V(\gamma)}} \left( \log_2(1 + \gamma) - \frac{L_b}{n_b} \right) \ln 2 \right)$$

其中 $V(\gamma) = 1 - (1+\gamma)^{-2}$ 为信道色散，$Q(\cdot)$ 为标准正态尾函数。设最大允许重传次数为 $R_{\max}$，单次 HARQ 往返增量为 $T_{\text{retx}}$，基础传输与边缘计算耗时为 $d_{k,0} \in [d_{\min}, d_{\max}]$，则报文到达 TSN 网桥入口的相对时延 $d_k$ 为：

$$d_k = d_{k,0} + r_k T_{\text{retx}}, \quad \mathbb{P}(r_k = r) = \varepsilon^r (1 - \varepsilon), \; r \in \{0, 1, \dots, R_{\max}-1\}$$

#### (3) TSN 周期门控截断与生效时延阶跃模型
设 TSN 出口门控周期为 $T_s$，周期内开门相位偏移为 $\phi \in (0, T_s]$，有线链路与驱动器固定传输处理耗时为 $d_{\text{wire}}$。第 $k$ 拍报文在 TSN 网桥错过的门控周期数 $m_k(d_k, \phi)$ 及最终到达驱动器的**端到端生效时延** $\tau_k(d_k, \phi)$ 为：

$$m_k(d_k, \phi) = \left\lceil \frac{\max(0, \, d_k - \phi)}{T_s} \right\rceil$$

$$\tau_k(d_k, \phi) = m_k(d_k, \phi) T_s + \phi + d_{\text{wire}}$$

#### (4) 门控相位优化与边端双模控制律公式
**网络侧门控相位对齐问题**：最小化生效时延二阶矩与跨窗失配率加权代价：

$$\phi^* = \arg\min_{\phi \in (0, T_s]} \; \mathbb{E}_{d_k}\!\left[ \tau_k(d_k, \phi)^2 \right] + \lambda \, \mathbb{P}(d_k > \phi)$$

**控制侧双模指令生成与执行切换律**：令标称生效时延 $\tau^{(0)} = \phi^* + d_{\text{wire}}$，标称生效时刻 $t_{k,\text{act}} = t_k + \tau^{(0)}$。边缘节点前向预测门控生效状态并同时生成主指令 $u_k^{\text{cmd}}$ 与下一拍失配兜底指令 $u_k^{\text{bkp}}$：

$$\hat{x}(t_{k,\text{act}} \mid t_k) = \Phi(\tau^{(0)}) x(t_k) + \Gamma(\tau^{(0)}) u_{k-1}^{\text{app}}$$

$$u_k^{\text{cmd}} = \operatorname{sat}_{u_{\max}}\!\Big( v_{\text{ref}}(t_{k,\text{act}}) + K \big( x_{\text{ref}}(t_{k,\text{act}}) - \hat{x}(t_{k,\text{act}} \mid t_k) \big) \Big)$$

$$\hat{x}(t_{k+1,\text{act}} \mid t_k) = \Phi(T_s)\hat{x}(t_{k,\text{act}} \mid t_k) + \Gamma(T_s) u_k^{\text{cmd}}$$

$$u_k^{\text{bkp}} = \operatorname{sat}_{u_{\max}}\!\Big( v_{\text{ref}}(t_{k+1,\text{act}}) + \gamma_d K \big( x_{\text{ref}}(t_{k+1,\text{act}}) - \hat{x}(t_{k+1,\text{act}} \mid t_k) \big) \Big)$$

驱动器在同步门控生效点 $t_{k,\text{act}}$ 的双模切换规则为：

$$u_k^{\text{app}} = \begin{cases} u_k^{\text{cmd}}, & \text{若 } d_k \le \phi^* \text{（本拍控制帧准时过门）} \\[4pt] u_{k-1}^{\text{bkp}}, & \text{若 } d_k > \phi^* \text{（发生时隙失配，启用前馈平滑兜底）} \end{cases}$$

> **预实验验证结论**（见同目录脚本 `demo_point1_schemeA_5g_tsn.py`）：在 `25%` 首传重传率下，本文方法将首窗错失率从 `45.2%` 降至 `3.4%`，并将轨迹峰值跟踪误差从 `0.947 mm` 降至 `0.544 mm`（降幅达 `42.6%`），显著优于“仅改网络门控”与“仅做控制补偿”两种消融基线。

---

## 三、 研究点二：面向控制信息价值（VoI）的多回路 5G-TSN 与边缘算力在线联合调度

* **拟投小论文参考题目**：*Value-of-Information-Driven Online Joint Radio, TSN Gate, and Edge Compute Scheduling for Multi-Loop Industrial Control*
* **核心科学问题**：当车间内多台移动工控设备共享受限的 5G 空口资源块（RB）、多跳 TSN 确定性时隙（如 CQF 循环队列槽位）和边缘服务器算力池时，面对信道时变衰落与各回路不同的运动紧迫度，如何动态决定每一拍“谁先传、分配多少算力、进哪个 TSN 时隙”，使全车间整体控制精度最优？

### 1. 研究背景与问题演进
研究点一解决了单条回路在给定信道统计特性下的时隙对齐与双模控制问题。然而在实际智能车间中，往往有 $N$ 条异构工控回路（如高速轨迹跟踪机械臂、中速搬运 AGV、定速巡检设备）并发运行：
* 无线侧：5G 基站每周期可用的 URLLC 频谱资源块（RB）有限；
* 边缘侧：多条 vPLC 控制任务共享边缘多核 CPU 算力；
* 有线侧：多跳 TSN 交换机采用循环队列转发（CQF，IEEE 802.1Qch）或时隙门控，单个时隙队列容量受限，必须避免缓冲区溢出并满足端到端时隙衔接。

### 2. 国内外研究现状与现有不足
* **传统算网调度现状**：多数 5G-TSN 联合调度研究以最大化吞吐量或最小化所有数据流的平均时延 / 普通信息年龄（AoI）为目标。
* **现有不足**：**“信息越旧（AoI 大）”不等于“控制越危险”**！例如，正在直线匀速巡航的 AGV 即使连续两拍不更新指令，其轨迹偏差依然极小；而正处于急转弯或高速精密对接阶段的滑台哪怕晚一拍，位置误差就会急剧发散。按均等优先级或纯 AoI 分配有限的 5G RB 与 TSN 时隙，会导致关键运动阶段的控制回路因资源挤占而失稳。

### 3. 我们的研究做了什么（核心机制）
1. **定义耦合点一双模机制的“控制信息价值（VoI）”指标**：推导每条回路若在本拍成功对齐门控更新 vs 未能更新（退化为兜底模式）之间的**一步期望跟踪误差缩减量**，将其定义为实时控制信息价值 $\text{VoI}_i(k)$。
2. **建立“5G RB 分配 — 边缘算力切分 — 多跳 TSN 时隙注入”联合优化模型**：显式刻画“无线传输耗时 + 边缘计算耗时 $\le$ TSN 注入时隙截止线”的跨层时序因果耦合约束，以及各回路长期连续失配率（弱硬实时稳定性）约束。
3. **基于李雅普诺夫优化（Lyapunov Optimization）的低复杂度在线分解调度算法**：利用虚拟赤字队列（Virtual Deficit Queue）转化长期可靠性约束，在每一控制周期将原长期随机优化问题解耦为“边缘算力凸分配”与“5G-TSN 资源带权二分图匹配”两个毫秒级在线子问题求解。

### 4. 研究意义
将信通院经典的无线资源管理、多跳 TSN 流量整形与控制回路实时动力学状态打通，实现了蓝皮书第 43 页提出的 **“面向应用的确定性（AoD）算网控资源精确编排”**，在同等频谱与算力资源下显著提升可稳定承载的工业控制回路数量。

### 5. 初步系统建模与核心公式

#### (1) 多回路闭环误差演化与控制信息价值（VoI）定义
考虑集合 $\mathcal{N} = \{1, 2, \dots, N\}$ 共 $N$ 个独立控制回路。令二元调度成功指示变量 $\theta_i(k) \in \{0, 1\}$ 表示回路 $i$ 在第 $k$ 拍是否获得资源并在目标 TSN 窗口准时更新（$\theta_i(k)=1$ 准时更新，$\theta_i(k)=0$ 未调度或失配并触发点一的本地兜底模式）。

记回路 $i$ 在第 $k$ 拍的状态估计误差协方差为 $P_i(k) = \mathbb{E}[e_i(k)e_i(k)^\top]$，其动态递推关系为：

$$P_i(k+1) = \begin{cases} \Sigma_{i,\text{sync}}\big(\tau_i(k)\big), & \text{若 } \theta_i(k) = 1 \\[6pt] \Phi_i(T_s) P_i(k) \Phi_i(T_s)^\top + W_i, & \text{若 } \theta_i(k) = 0 \end{cases}$$

其中 $W_i \succeq 0$ 为外部扰动与轨迹曲率外推误差协方差，$\Sigma_{i,\text{sync}}(\tau_i)$ 为准时同步更新后的残余预测误差矩阵。据此定义回路 $i$ 在第 $k$ 拍的**控制信息价值（VoI）** $V_i(k)$ 为成功下发更新所带来的加权误差迹缩减量：

$$V_i(k) = \operatorname{Tr}\!\Big( Q_i \big( \Phi_i(T_s) P_i(k) \Phi_i(T_s)^\top + W_i - \Sigma_{i,\text{sync}}(\tau_i) \big) \Big)$$

> **物理含义**：系统越不稳定（$\|\Phi_i\|$ 大）、当前扰动/加减速曲率越剧烈（$W_i$ 大）或已连续多拍未更新（$P_i(k)$ 累积大），$V_i(k)$ 就越大，调度器会赋予其越高的抢占优先级！

#### (2) 5G 空口、边缘算力与多跳 TSN 时隙耦合约束
在每一周期 $k$，联合决策变量包括：分配给回路 $i$ 的 5G 资源块数 $b_i(k) \in \mathbb{Z}_{\ge 0}$、边缘服务器 CPU 算力配额 $f_i(k) \ge 0$（计算工作量为 $c_i$ CPU 周期），以及注入多跳 TSN 网络（CQF 时隙集 $\mathcal{S} = \{1, \dots, S\}$，单时隙长 $T_{\text{cqf}}$）的槽位选择变量 $z_{i,s}(k) \in \{0, 1\}$。

1. **无线与算力总量受限约束**：
   $$\sum_{i=1}^{N} b_i(k) \le B_{\max}, \quad \sum_{i=1}^{N} f_i(k) \le F_{\max}$$
2. **跨层时序因果对齐约束**（无线传输耗时 + 边缘计算耗时必须赶上所选 TSN 注入时隙 $s$ 的关门时刻）：
   $$d_{i,\text{5G}}\big(b_i(k), \gamma_i(k)\big) + \frac{c_i}{f_i(k)} \le \sum_{s \in \mathcal{S}} s T_{\text{cqf}} \, z_{i,s}(k) + M_{\text{big}}\big(1 - y_i(k)\big)$$
   其中 $y_i(k) = \sum_{s \in \mathcal{S}} z_{i,s}(k) \in \{0, 1\}$ 表示是否准入调度。
3. **多跳 TSN 链路 CQF 时隙容量无拥塞约束**（沿路由路径 $\mathcal{E}_i$ 经过第 $h_i(e)$ 跳交换机链路 $e$ 时，落入槽位 $s + h_i(e)$ 的总帧长不超过端口时隙容量 $C_e$）：
   $$\sum_{i: \, e \in \mathcal{E}_i} L_i \, z_{i, \, s - h_i(e)}(k) \le C_e, \quad \forall e \in \mathcal{E}, \; \forall s$$
4. **控制稳定性长期更新率约束**（每个回路长期平均有效更新率不低于最低稳定门限 $\eta_i^{\min}$）：
   $$\liminf_{K \to \infty} \frac{1}{K} \sum_{k=0}^{K-1} \mathbb{E}\big[\theta_i(k)\big] \ge \eta_i^{\min}, \quad \forall i \in \mathcal{N}$$

#### (3) 基于李雅普诺夫漂移加惩罚（Drift-Plus-Penalty）的在线调度公式
为消除长期时间平均约束，为每个回路构造虚拟欠账队列 $Z_i(k)$：

$$Z_i(k+1) = \max\!\big\{ Z_i(k) + \eta_i^{\min} - \theta_i(k), \; 0 \big\}$$

定义李雅普诺夫函数 $L(\mathbf{Z}(k)) = \frac{1}{2}\sum_{i=1}^N Z_i(k)^2$，通过最小化每拍“队列漂移 + 控制误差惩罚（等价于最大化 VoI 收益）”上界，原随机长期规划等价转化为每拍在线求解如下加权收益最大化问题：

$$\max_{\{b_i(k), \, f_i(k), \, z_{i,s}(k)\}} \; \sum_{i=1}^{N} \Big( \underbrace{\beta_V V_i(k)}_{\text{实时控制紧迫度}} + \underbrace{Z_i(k)}_{\text{长期稳定性欠账}} \Big) p_{i,\text{succ}}\big(b_i(k), f_i(k), s_i(k)\big)$$

其中 $\beta_V > 0$ 为权衡参数，$p_{i,\text{succ}}(\cdot) = \mathbb{P}(\theta_i(k)=1 \mid b_i, f_i, s_i)$ 直接由**研究点一**推导的 FBL-HARQ 过门成功概率公式给出！对于固定的 $(i, s)$ 组合，最优算力 $f_i^*$ 有拉格朗日闭式解，随后通过匈牙利算法/贪心匹配即可在亚毫秒内完成在线算网资源分配。

---

## 四、 两个研究点的递进关系与大论文整体框架

| 维度 | 研究点一（硕士论文第 3 章） | 研究点二（硕士论文第 4 章） |
| :--- | :--- | :--- |
| **研究视角** | **单条 5G-TSN 闭环回路（微观时序与控制协同）** | **多条并发回路 + 多跳 TSN 骨干网（宏观算网控调度）** |
| **解决痛点** | 无线 HARQ 抖动撞上 TSN 周期门控引发时延阶跃与超调 | 频谱、多跳门控槽位与边缘算力受限下的多回路资源争抢 |
| **核心决策** | TSN 门控开门相位 $\phi^*$ + 边端双模控制指令 $(u^{\text{cmd}}, u^{\text{bkp}})$ | 每拍 5G RB $b_i(k)$ + 边缘算力 $f_i(k)$ + 多跳 TSN 槽位 $z_{i,s}(k)$ |
| **数学工具** | 有限块长 BLER、截断几何分布、矩阵指数状态预测 | 状态误差协方差（VoI）、CQF 流量整形约束、李雅普夫优化 |
| **前后衔接** | 为研究点二提供**过门成功概率模型 $p_{i,\text{succ}}$** 与**失配兜底误差转移律** | 在研究点一单流机制之上，实现整车间多流动态资源编排 |

---

## 五、 精选核心参考文献

1. 工业互联网产业联盟，《新型工业网络体系架构蓝皮书（2025年）》，2025年5月。（重点支撑第14、25、35、38、43页架构与需求）
2. J. Jin, K. Yu, J. Kua, N. Zhang, Z. Pang, and Q.-L. Han, "Cloud-Fog Automation: Vision, Enabling Technologies, and Future Research Directions," *IEEE Transactions on Industrial Informatics*, vol. 20, no. 2, pp. 1039–1054, Feb. 2024. [DOI: 10.1109/TII.2023.3272696](https://doi.org/10.1109/TII.2023.3272696)
3. M. Li, S. Guo, C. Chen, C. Chen, X. Liao, and X. Guan, "DecAge: Decentralized Flow Scheduling for Industrial 5G and TSN Integrated Networks," *IEEE Transactions on Network Science and Engineering*, vol. 11, no. 1, pp. 690–703, 2024. [DOI: 10.1109/TNSE.2023.3301879](https://doi.org/10.1109/TNSE.2023.3301879)
4. X. Wang, J. Zhang, C. Chen, J. He, Y. Ma, and X. Guan, "Trust-AoI-Aware Codesign of Scheduling and Control for Edge-Enabled IIoT Systems," *IEEE Transactions on Industrial Informatics*, vol. 20, no. 2, pp. 2833–2842, Feb. 2024. [DOI: 10.1109/TII.2023.3299040](https://doi.org/10.1109/TII.2023.3299040)
5. H. Lyu, A. Bengtsson, S. Nilsson, Z. Pang, A. Isaksson, and G. Yang, "Latency-Aware Control for Wireless Cloud-Fog Automation: Framework and Case Study," *IEEE Transactions on Automation Science and Engineering*, vol. 22, pp. 5400–5410, 2025. [DOI: 10.1109/TASE.2024.3420770](https://doi.org/10.1109/TASE.2024.3420770)
6. Y. Polyanskiy, H. V. Poor, and S. Verdú, "Channel Coding Rate in the Finite Blocklength Regime," *IEEE Transactions on Information Theory*, vol. 56, no. 5, pp. 2307–2359, May 2010. [DOI: 10.1109/TIT.2010.2043769](https://doi.org/10.1109/TIT.2010.2043769)
