# 硕士毕业论文选题方案 B · 混部边缘与 TSN 耦合下的工业伺服弹性预测控制与算网联合调度

> **适用背景**：信息与通信工程学院（网络方向实验室）· 硕士学位论文 · 纯仿真实现（不涉及无线物理层信道公式，100% 聚焦工业有线多跳 TSN 确定性网络 + 混部边缘容器算力调度 + 伺服预测控制）  
> **论文结构定位**：对原有《TSN边缘伺服确定性控制》选题的全面理论升级，彻底消除“双候选打包发送即可替代”的审稿漏洞。全篇包含两个紧密咬合的研究点——**研究点一（单回路微观机制：亚毫秒 TSN 门控感知的伺服 Anytime MPC 弹性选窗与增量重定锚）** $\rightarrow$ **研究点二（多回路宏观调度：控制敏感度驱动的混部边缘算力配额与多跳 TSN 门控联合编排）**。

---

## 一、 整体研究背景与痛点提炼

在工业互联网产业联盟《新型工业网络体系架构蓝皮书（2025年）》中，指出了新型工控与工业算力网演进的两大核心趋势与矛盾：
1. **边缘控制硬件通用化与实时/非实时混部干扰（蓝皮书第 26–28 页图 5、第 41 页）**：传统专用的硬件 PLC 正演进为运行在通用工业边缘服务器上的虚拟化控制服务（实时虚拟机/容器承载高精度运动控制，非实时虚拟机/容器承载机器视觉推理、数据分析等工业 AI 负载）。然而，共享末级缓存（LLC）、内存带宽与宿主机中断会导致实时控制任务的计算耗时发生显著抖动。
2. **传统静态预留模式的资源浪费与违约风险（蓝皮书第 8 页“应用确定性需求”专栏）**：蓝皮书明确指出——*“传统网络通常直接由工程师预估处理和计算的时间，用控制周期减去预估时间确定网络确定性要求，而计算部分的确定性实际上是不准确或被过度预留的估计值，会造成网络或计算资源的浪费。”*

在采用 **IEEE 802.1Qbv 时间感知整形器（TAS / GCL 门控）** 的车间有线 TSN 网络中，交换机按亚毫秒级周期严格开关门。当边缘控制算法采用需要在线迭代求解的**模型预测控制（MPC）**以处理电机速度/加速度硬约束时，**“算得越久解越准，但算过头就会错过当前 TSN 门控窗口”** 构成了算、网、控三者之间最本质的内生矛盾。

---

## 二、 研究点一：混部边缘与亚毫秒 TSN 门控耦合下的伺服 Anytime MPC 动态选窗与重定锚控制

* **拟投小论文参考题目**：*Gate-Aware Anytime Model Predictive Control with Incremental Re-Anchoring for TSN-Based Edge Servo Systems*
* **核心科学问题**：在混部边缘算力随机抖动下，在线迭代型 MPC 控制器如何在多个亚毫秒级 TSN 候选门控截止时刻之间动态权衡“解的收敛精度”与“门控等待时延”，并在被迫顺延窗口时消除状态预测锚点失配？

### 1. 研究背景与具体场景
考虑单轴高精度取放料伺服滑台系统：现场驱动器闭合高速电流环与速度内环，边缘服务器实时容器以周期 $T_{\text{ctrl}}$（如 `4.0 ms`）闭合位置外环并输出带幅值与斜率硬约束的速度指令。车间有线 TSN 交换机运行亚毫秒级门控超帧（周期 $T_{\text{gcl}} = 1.0\text{ ms}$，即每个控制周期内有 `W1~W4` 共 4 个离散发送机会）。边缘服务器同时运行突发性的工业视觉检测容器，对 MPC 迭代求解速率造成随机干扰。

### 2. 国内外研究现状与现有不足
* **网络化预测控制与 TSN 门控研究现状**：经典网络化预测控制（如 Liu 等, IEEE TIE 2007）针对离散随机网络时延预计算多步控制序列；近年 TSN 控制协同工作（如 Barzegaran & Pop, IEEE Access 2021）通过离线约束规划对齐控制任务执行窗口与 TSN 门控。实时优化领域提出了面向固定截止期的 Anytime MPC（提前终止一阶投影梯度或 ADMM 迭代）。
* **现有方案的三难困境（Research Gap）**：
  1. **最坏计算时间静态预留（传统工程做法）**：一律按最慢情况固定在最后一个门控窗口 `W4 (3.9ms)` 发包。虽能保证迭代收敛，但在 80% 以上的轻载周期白白空等近 `3 ms`，导致因果轨迹跟踪滞后、抗外部负载扰动能力下降。
  2. **激进首窗强行截断（传统固定截止期 Anytime MPC）**：死卡第一个门控窗口 `W1 (0.9ms)` 强行停止迭代发包。一旦遭遇混部 AI 容器突发抢占，仅能完成寥寥数步迭代，发出的欠收敛劣质控制量会诱发伺服滑台剧烈振荡甚至超调。
  3. **固定迭代步数随缘过门（忽视锚点失配）**：围绕首窗状态预测起点（锚点）算满固定步数后赶上哪扇门就从哪扇门发。然而当指令滑落至后续窗口 `W2/W3` 才生效时，滑台真实物理位置早已偏离首窗锚点，造成严重的**梯度锚点失配误差（Anchor Mismatch）**。

### 3. 我们的研究做了什么（核心机制）
利用一阶凸优化器的 **Anytime 保约束迭代特性**，提出一种 **“残差-门控联合感知的动态选窗与增量热启动重定锚（Incremental Re-anchoring）”** 方法：
1. **构建窗口参数化的紧凑强凸 QP 模型**：将候选门控窗口序号 $m \in \{1,\dots,M\}$ 对应的真实驱动器生效时刻映射为状态预测锚点 $\hat{x}_{k,m}$，揭示跨窗口延迟对二次规划线性梯度项 $f(\hat{x}_{k,m})$ 的精确摄动关系。
2. **基于 KKT 投影梯度残差的实时次优界监控**：采用每步严格满足电机速度/加减速硬约束的加速投影梯度法（APGD），利用强凸性质建立在线可计算的解误差上界判据，无需知道真实最优解即可实时量化当前迭代质量。
3. **逐门控弹性早停与跨窗口增量重定锚切换律**：在每个亚毫秒 TSN 门控截止时刻前检查残差——若已收敛达标则**弹性早停**，抢搭最早可用门控极速生效并提前释放边缘 CPU；若受混部干扰尚未收敛，则拒绝发送劣质解，主动顺延至下一扇门控，**立即将梯度更新为下一窗口真实锚点 $f(\hat{x}_{k,m+1})$ 并以当前半成品解做投影热启动（Warm-start）接着迭代**，实现零算力浪费的精准补偿。

### 4. 研究意义
* **彻底解决原方案的审稿质疑**：不同于单次代数公式计算，迭代型 Anytime MPC 的计算耗时与控制精度连续耦合，无法通过“多打包几个字节”规避算力竞争，问题具备天然的优化非平凡性。
* **理论与工程双重价值**：既可写出严谨的强凸次优误差上界引理（Proposition），又直接破解了蓝皮书第 8 页指出的“算力过度预留浪费资源 vs 估计不足破坏应用确定性”难题。

### 5. 初步系统建模与核心公式

#### (1) 亚毫秒多候选门控时序与在途感知状态锚点模型
设位置外环采样周期为 $T_{\text{ctrl}}$，TSN 门控基本周期为 $T_{\text{gcl}} = T_{\text{ctrl}} / M$。在第 $k$ 拍采样时刻 $t_k = k T_{\text{ctrl}}$，本周期内第 $m \in \mathcal{M} = \{1, 2, \dots, M\}$ 个候选门控发包截止时刻为：

$$g_{k,m} = t_k + m T_{\text{gcl}} - \delta_{\text{tx}}$$

加上有线链路与驱动器固定时延 $d_{\text{wire}}$，选定窗口 $m$ 对应的相对生效时延为 $\tau_m = m T_{\text{gcl}} - \delta_{\text{tx}} + d_{\text{wire}}$。结合采样时刻已知状态 $x(t_k) = [p(t_k), v(t_k)]^\top$ 及此前已发出的在途控制指令，可得窗口 $m$ 生效时刻的**精确预测锚点状态**：

$$\hat{x}_{k,m} = \Phi(\tau_m) x(t_k) + \Gamma(\tau_m) u_{k-1}^{\text{app}}$$

#### (2) 混部边缘算力抖动与可用迭代预算模型
设第 $k$ 拍实时控制容器遭受宿主机/混部容器抢占延迟 $t_{k,\text{stall}} \ge 0$，第 $i$ 步迭代耗时为随机变量 $\Delta c_{k,i} > 0$（受 LLC 缓存命中率波动影响）。则截至第 $m$ 个 TSN 门控关门前，累计可执行的迭代总步数为：

$$I_k(m) = \max \left\{ I \in \mathbb{Z}_{\ge 0} \;\middle|\; t_{k,\text{stall}} + \sum_{i=1}^{I} \Delta c_{k,i} \le m T_{\text{gcl}} - \delta_{\text{tx}} \right\}$$

#### (3) 窗口锚点参数化的伺服约束 MPC 二次规划模型
设预测时域为 $N_p$ 步，优化变量为未来速度给定序列 $U = [u_0, u_1, \dots, u_{N_p-1}]^\top \in \mathbb{R}^{N_p}$。电机最大允许速度 $u_{\max}$ 与首步最大加减速变化量 $\Delta u_{\max}$ 构成凸盒约束集：

$$\mathcal{U}(u_{\text{prev}}) = \left\{ U \in \mathbb{R}^{N_p} \;\middle|\; |u_j| \le u_{\max}, \; \forall j \in [0, N_p-1]; \quad |u_0 - u_{\text{prev}}| \le \Delta u_{\max} \right\}$$

利用多步状态预测矩阵 $S_x \in \mathbb{R}^{2N_p \times 2}$、$S_u \in \mathbb{R}^{2N_p \times N_p}$ 及一阶差分矩阵 $D \in \mathbb{R}^{N_p \times N_p}$，针对候选门控窗口 $m$ 的有限时域跟踪控制问题可紧凑表示为强凸二次规划 $\mathcal{P}(\hat{x}_{k,m})$：

$$\min_{U \in \mathcal{U}(u_{k-1}^{\text{app}})} \; J_m(U) = \frac{1}{2} U^\top H U + f(\hat{x}_{k,m})^\top U$$

其中离线常海森矩阵与窗口相关的在线梯度向量分别为：

$$H = S_u^\top \bar{Q} S_u + r_u D^\top D \succ 0$$

$$f(\hat{x}_{k,m}) = S_u^\top \bar{Q} \left( S_x \hat{x}_{k,m} - X_{k,m}^{\text{ref}} \right) - r_u D^\top d_0 u_{k-1}^{\text{app}}$$

记 $H$ 的最大与最小特征值分别为 $L \ge \mu > 0$，$X_{k,m}^{\text{ref}}$ 为由采样时刻已知目标状态因果外推得到的参考序列。

#### (4) 加速投影梯度迭代、KKT 次优界与增量重定锚准则
1. **保约束 Anytime 迭代格式**：取步长 $\eta = 1/L$，动量系数 $\beta = \frac{\sqrt{L}-\sqrt{\mu}}{\sqrt{L}+\sqrt{\mu}}$，正交投影算子 $\Pi_{\mathcal{U}}(\cdot)$ 为逐分量裁剪。围绕当前目标窗口 $m$ 的第 $i$ 步迭代为：
   $$U^{(i)} = \Pi_{\mathcal{U}}\!\Big( Y^{(i-1)} - \eta \big( H Y^{(i-1)} + f(\hat{x}_{k,m}) \big) \Big)$$
   $$Y^{(i)} = \Pi_{\mathcal{U}}\!\Big( U^{(i)} + \beta \big( U^{(i)} - U^{(i-1)} \big) \Big)$$
2. **实时解误差上界判据（可作为论文理论引理）**：定义 KKT 一步投影梯度残差 $r_m(U^{(i)})$：
   $$r_m(U^{(i)}) = \left\| U^{(i)} - \Pi_{\mathcal{U}}\!\Big( U^{(i)} - \eta \big( H U^{(i)} + f(\hat{x}_{k,m}) \big) \Big) \right\|_2$$
   由 $\mathcal{P}(\hat{x}_{k,m})$ 的 $\mu$-强凸性与投影非扩张性，当前次优解与窗口 $m$ 真实全局最优解 $U_m^*$ 的欧氏距离满足上界：
   $$\left\| U^{(i)} - U_m^* \right\|_2 \le \frac{L}{\mu} \, r_m(U^{(i)})$$
3. **门控截止线动态选窗与增量重定锚切换律**：当挂钟时间到达门控截止线 $g_{k,m}$（对应步数 $i = I_k(m)$）时：
   $$\text{Decision}(g_{k,m}) = \begin{cases} \textbf{锁定窗口 } m \textbf{ 发包：} u_k^{\text{cmd}} = e_1^\top U^{(i)}, & \text{若 } r_m(U^{(i)}) \le \epsilon_{\text{safe}} \text{ 或 } m = M \\[8pt] \textbf{顺延并重定锚至 } m+1\textbf{：} \begin{aligned} &f \leftarrow f(\hat{x}_{k,m+1}), \\ &Y^{(i)} \leftarrow \Pi_{\mathcal{U}}(U^{(i)}) \end{aligned} & \text{若 } r_m(U^{(i)}) > \epsilon_{\text{safe}} \text{ 且 } m < M \end{cases}$$

> **预实验验证结论**（见同目录脚本 `demo_point1_schemeB_anytime_mpc.py`）：在混部边缘算力抖动场景下，本文方法取得 `RMSE = 0.436 mm`、`峰值误差 = 1.245 mm` 的最优成绩，相较“传统最坏预算固定预留法”峰值误差降低 `26.8%`，相较“无锚点重对齐的固定步数法”（`8.695 mm`）降低 `85.7%`。

---

## 三、 研究点二：控制敏感度驱动的多伺服回路边缘算力与多跳 TSN 联合弹性调度

* **拟投小论文参考题目**：*Control-Sensitivity-Aware Joint Edge CPU Quota and Multi-Hop TSN Scheduling for Multi-Axis Servo Systems*
* **核心科学问题**：当车间内多台伺服设备通过多跳有线 TSN 拓扑（如线型/环型交换网）汇聚至同一混部边缘服务器时，不同回路在不同运动阶段对“计算迭代精度”与“门控时延”的敏感度截然不同。如何在保障混部非实时 AI 任务吞吐量的前提下，在线联合切分边缘多核 CPU 时间配额与多跳 TSN 门控时隙，最小化整机最大跟踪误差？

### 1. 研究背景与问题演进
研究点一在单轴视角下将混部干扰视为被动观测的外部环境波动。而在包含 $N$ 台伺服电机（如多工位协同组装线）与多台 TSN 交换机的边缘算力网中（蓝皮书第 41–43 页“工业算力管控与算网编排”），边缘算力控制器与 TSN 集中网络控制器（CNC）可以**主动协同分配资源**：
* 正在执行匀速直线段或静止保持段的伺服轴，仅需极少迭代步数（小算力配额）和靠后的 TSN 窗口（如 `W3/W4`）即可维持高精度；
* 正处于高速加减速拐角或精密交接段的伺服轴，其梯度范数与轨迹曲率极大，必须优先获得充裕的边缘 CPU 时间片以快速压低 KKT 残差，并抢占最早的多跳 TSN 门控通道（如 `W1/W2`）。

### 2. 国内外研究现状与现有不足
* **现有 TSN + 边缘联合调度现状**：近年研究多采用离线整数线性规划（ILP）或可满足性模理论（SMT），将所有控制任务的执行时间固定为常数最坏执行时间（WCET），求取静态周期门控表（如 Craciunas 等；Barzegaran & Pop 2021）；或采用弱硬实时 `(m, k)` 约束离线允许固定丢包模式（Maggio 等, ECRTS 2020）。
* **现有不足**：
  1. **将控制任务视为“刚性矩形块（固定 WCET）”**：忽略了迭代型控制器（Anytime MPC）计算时间可弹性伸缩的特性，导致重负载下大批控制流被静态准入控制拒绝，而轻负载时又严重浪费算力。
  2. **缺乏多跳网络门控与混部 AI 队列的运行时协同**：静态离线表无法根据各伺服轴实时的轨迹曲率/跟踪误差动态让渡算力与时隙给急需的回路或突发的工业 AI 推理任务。

### 3. 我们的研究做了什么（核心机制）
1. **建立“迭代配额 + 门控时延 $\to$ 闭环跟踪误差上界”的二元耦合代价函数**：直接承接研究点一的收敛率公式，将分配给回路 $i$ 的边缘计算时间配额 $\tau_{i,\text{comp}}$ 与所选多跳 TSN 到达时隙 $m_i$ 联合映射为一步预测跟踪代价 $J_i^{\text{ctrl}}(\tau_{i,\text{comp}}, m_i)$。
2. **多跳 TSN（CQF / 分时门控）与边缘多核弹性配额联合规划模型**：联合考虑边缘多核实时容器时间片分配、非实时 AI 任务队列稳定性约束，以及多跳 TSN 交换机逐跳时隙对齐与链路容量约束。
3. **双时间尺度混合编排算法（离线多跳时隙模板预置 + 在线控制敏感度快速重映射）**：为了规避每毫秒重算全网 GCL 的配置开销，离线在多跳 TSN 上生成若干条确定性低抖动虚拟时隙管道（Virtual Slot Pipes）；在线每控制周期仅需根据各回路实时控制敏感度权重，求解一个多项式时间可解的**弹性算力切分与管道指派匹配问题**，实现微秒级开销的算网控动态协同！

### 4. 研究意义
巧妙避开了传统“在线重配全网 TSN 门控表硬件来不及生效”的工程痛点（通过“离线多跳管道预置 + 在线流与算力动态绑定”），完美契合信通院在确定性网络柔性编排（蓝皮书第 36–37 页）上的前沿方向。

### 5. 初步系统建模与核心公式

#### (1) 基于点一理论的多回路“算力-时延”二元控制代价模型
考虑 $N$ 个伺服控制回路 $i \in \mathcal{N}$ 经由多跳有线 TSN 拓扑 $\mathcal{G} = (\mathcal{V}, \mathcal{E})$ 连接至具备 $C_{\text{core}}$ 个处理核的混部边缘节点。对回路 $i$，设其在第 $k$ 拍分配到的边缘 CPU 执行时长为 $\alpha_i(k) \in [\alpha_i^{\min}, \alpha_i^{\max}]$，指派的多跳 TSN 发送管道序号为 $m \in \mathcal{M} = \{1, \dots, M\}$（经路径跳数 $h_i$ 传输后的端到端门控生效时延为 $\tau_{i,m} = (m + h_i) T_{\text{gcl}}$）。

由**研究点一**的 APGD 收敛率定理（收敛因子 $\rho_i = 1 - \sqrt{\mu_i / L_i} \in (0, 1)$，单步均值耗时 $\bar{c}_i$），分配时长 $\alpha_i(k)$ 可执行的迭代步数为 $I_i(\alpha_i) = \lfloor \alpha_i(k) / \bar{c}_i \rfloor$。回路 $i$ 在本拍的**有效控制损耗上界**由“计算截断次优误差”与“门控等待开环发散误差”共同构成：

$$\Psi_i\big(\alpha_i(k), m; \, \chi_i(k)\big) = \underbrace{\chi_i(k) \, \rho_i^{2 \alpha_i(k) / \bar{c}_i}}_{\text{算力不足导致的迭代次优代价}} + \underbrace{\omega_i(k) \, \tau_{i,m}^2}_{\text{门控推迟导致的开环扰动滞后代价}}$$

其中**实时控制敏感度因子** $\chi_i(k) = \| f_i(\hat{x}_{i,k}) \|_2^2$ 与 $\omega_i(k) = \| e_i(t_k) \|_{Q_i}^2 + \sigma_{w,i}^2$ 在每拍采样到达时可直接由当前误差和轨迹加减速曲率算出！

#### (2) 多跳 TSN 管道容量与混部边缘 CPU 耦合约束
令二元指派变量 $z_{i,m}(k) \in \{0, 1\}$ 表示回路 $i$ 在第 $k$ 拍是否选用第 $m$ 号 TSN 发送窗口管道（$\sum_{m=1}^M z_{i,m}(k) = 1$）：

1. **计算完成先于门控注入因果约束**（回路 $i$ 的边缘计算必须在所选管道 $m$ 的首跳交换机注入截止时刻前完成）：
   $$t_{i,\text{up}} + \alpha_i(k) \le \sum_{m=1}^{M} g_{m}^{\text{inj}} \, z_{i,m}(k), \quad \forall i \in \mathcal{N}$$
2. **多跳 TSN 链路逐跳时隙无冲突容量约束**（考虑路径 $\mathcal{E}_i$ 上第 $h_{i,e}$ 跳的确定性时隙推进，同一物理链路 $e \in \mathcal{E}$ 在任意子周期槽位 $s \in \{1,\dots,M + H_{\max}\}$ 上的并发控制帧数不超过门控队列容量 $B_e^{\text{tsn}}$）：
   $$\sum_{i: \, e \in \mathcal{E}_i} \sum_{m: \, m + h_{i,e} = s} L_i \, z_{i,m}(k) \le B_e^{\text{tsn}}, \quad \forall e \in \mathcal{E}, \; \forall s$$
3. **实时控制与混部非实时 AI 任务的总算力共享约束**（设边缘节点每周期总可用核时容量为 $C_{\text{core}} T_{\text{ctrl}}$，分配给混部 AI 推理队列的算力为 $\alpha_{\text{AI}}(k)$，其任务积压队列为 $Q_{\text{AI}}(k)$）：
   $$\sum_{i=1}^{N} \alpha_i(k) + \alpha_{\text{AI}}(k) \le C_{\text{core}} T_{\text{ctrl}}$$
   $$Q_{\text{AI}}(k+1) = \max\!\big\{ Q_{\text{AI}}(k) - \mu_{\text{AI}}\alpha_{\text{AI}}(k), \, 0 \big\} + A_{\text{AI}}(k)$$

#### (3) 双层在线协同求解算法公式
每拍在线联合优化目标是在稳定混部 AI 推理队列的同时，最小化全体伺服回路的加权控制代价（或最小化最大单轴代价 $\max_i \Psi_i$）：

$$\min_{\{\alpha_i(k), \, \alpha_{\text{AI}}(k), \, z_{i,m}(k)\}} \; \sum_{i=1}^{N} \Psi_i\big(\alpha_i(k), m_i; \, \chi_i(k)\big) - \gamma_{\text{AI}} Q_{\text{AI}}(k) \mu_{\text{AI}} \alpha_{\text{AI}}(k)$$

* **内层（给定管道指派 $\{m_i\}$ 时的边缘算力最优切分）**：目标函数关于 $\alpha_i(k)$ 严格凸！通过 KKT 条件对 $\alpha_i$ 求偏导，直接导出**解析水位线分配公式（Water-filling Closed-Form）**：
  $$\alpha_i^*(m_i) = \operatorname{clip}_{[\alpha_i^{\min}, \, g_{m_i}^{\text{inj}} - t_{i,\text{up}}]}\!\left( \frac{\bar{c}_i}{2 \ln(1/\rho_i)} \ln\!\left( \frac{2 \ln(1/\rho_i) \, \chi_i(k)}{\bar{c}_i \, \nu^*} \right) \right)$$
  其中拉格朗日乘子 $\nu^* \ge \gamma_{\text{AI}} Q_{\text{AI}}(k) \mu_{\text{AI}}$ 通过二分法在数十微秒内精确求得。
* **外层（多跳 TSN 管道指派）**：将闭式最优算力代入每个 $(i, m)$ 组合得到边权 $w_{i,m} = \Psi_i(\alpha_i^*(m), m)$，原问题化简为标准的**带链路容量约束的最小权匹配 / 最小费用流问题**，可在亚毫秒级求得全局近似最优或精确解！

---

## 四、 两个研究点的递进关系与大论文整体框架

| 维度 | 研究点一（硕士论文第 3 章） | 研究点二（硕士论文第 4 章） |
| :--- | :--- | :--- |
| **研究对象** | **单个混部边缘伺服回路 + 单条多窗口 TSN 链路** | **多伺服回路 + 多跳有线 TSN 拓扑 + 混部 AI 任务队列** |
| **核心创新** | 提出基于 KKT 残差的 **Anytime MPC 逐门控选窗与增量重定锚** | 提出基于控制敏感度的 **解析注水算力切分 + 多跳 TSN 虚拟管道动态匹配** |
| **关键公式** | 窗口参数化 QP $\mathcal{P}(\hat{x}_{k,m})$、次优误差界 $\frac{L}{\mu}r_m$、热启动切换律 | 算网二元误差上界 $\Psi_i(\alpha_i, m)$、多跳时隙推进约束、KKT 闭式算力解 $\alpha_i^*$ |
| **前后咬合** | 证明单回路“算力-门控”弹性权衡机理，导出收敛率模型 | 直接以点一导出的收敛率与时延代价作为多流全局调度的目标函数 |

---

## 五、 精选核心参考文献

1. 工业互联网产业联盟，《新型工业网络体系架构蓝皮书（2025年）》，2025年5月。（重点支撑第8页“应用确定性需求”、第26–28页图5“实时+非实时虚拟机混部工控架构”、第41–43页“工业算力隔离与算网控编排”）
2. J. Jin, K. Yu, J. Kua, N. Zhang, Z. Pang, and Q.-L. Han, "Cloud-Fog Automation: Vision, Enabling Technologies, and Future Research Directions," *IEEE Transactions on Industrial Informatics*, vol. 20, no. 2, pp. 1039–1054, Feb. 2024. [DOI: 10.1109/TII.2023.3272696](https://doi.org/10.1109/TII.2023.3272696)
3. M. Barzegaran and P. Pop, "Communication Scheduling for Control Performance in TSN-Based Fog Computing Platforms," *IEEE Access*, vol. 9, pp. 50782–50797, 2021. [DOI: 10.1109/ACCESS.2021.3069142](https://doi.org/10.1109/ACCESS.2021.3069142)
4. S. S. Craciunas, R. S. Oliver, M. Chmelík, and W. Steiner, "Scheduling Real-Time Communication in IEEE 802.1Qbv Time Sensitive Networks," *Proc. ACM RTNS*, pp. 183–192, 2016. [DOI: 10.1145/2997465.2997470](https://doi.org/10.1145/2997465.2997470)
5. M. Maggio, A. Hamann, E. Mayer-John, and D. Ziegenbein, "Control-System Stability Under Consecutive Deadline Misses Constraints," *ECRTS 2020*, pp. 21:1–21:24, 2020. [DOI: 10.4230/LIPIcs.ECRTS.2020.21](https://doi.org/10.4230/LIPIcs.ECRTS.2020.21)
6. G.-P. Liu, Y. Xia, J. Chen, D. Rees, and W. Hu, "Networked Predictive Control of Systems With Random Network Delays in Both Forward and Feedback Channels," *IEEE Transactions on Industrial Electronics*, vol. 54, no. 3, pp. 1282–1297, Jun. 2007. [DOI: 10.1109/TIE.2007.893073](https://doi.org/10.1109/TIE.2007.893073)
