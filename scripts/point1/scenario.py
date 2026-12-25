# -*- coding: utf-8 -*-
"""
研究点一 · §3.1 系统场景建模：多跳汇聚 TSN 拓扑与异构工业闭环回路库
====================================================================
对应论文第 3 章 §3.1 及《研究点一_第2步_数学建模与算法求解细节.md》§2、§8.1。

物理单位统一约定（与 Step 2 验证脚本保持严格一致，保证 SDP/MISOCP 数值条件良好）：
  - 时间：毫秒 (ms)，微秒换算 1 ms = 1000 μs
  - 位置误差：微米 (μm)
  - 速度 / 速度指令：μm/ms（数值上等于 mm/s）
  - 算力配额 f_i：等效标准核心速率（core，单核上限 f_core = 1.0 core）
  - 计算量 c_i：单次控制律最坏执行工作量（ms·core，即分配 1.0 core 时的 WCET 毫秒数）
"""
from dataclasses import dataclass, field
from typing import Dict, List, Tuple
import numpy as np


@dataclass(frozen=True)
class LinkSpec:
    """有向全双工物理链路参数（对应 §2.1 有向边 e ∈ E）。"""
    link_id: str
    src: str
    dst: str
    rate_mbps: float          # 链路速率 R_e (Mbps；1 Mbps = 1000 bit/ms)
    d_prop_ms: float          # 传播时延 d_prop (ms)
    d_sw_ms: float            # 交换机存储转发固定处理时延上界 d_sw (ms)
    delta_gb_ms: float        # TT 窗尾固定同步裕度 δ_gb（前瞻检查另计） (ms，对应假设 A2/A4)
    is_uplink_dir: bool       # 用于区分上/下行方向的非 TT 保护伪流错相偏移

    @property
    def delta_hop_ms(self) -> float:
        """每跳固定转发与传播开销 δ_hop = d_prop + d_sw（§2.2）。"""
        return self.d_prop_ms + self.d_sw_ms

    def window_ms(self, payload_bytes: int, overhead_bytes: int = 38) -> float:
        """
        式 (3-1 前置)：单跳门控独占窗口长度
            d_{i,e}^w = 8 * (L_i + L_oh) / R_e + δ_gb
        其中 L_oh = 38 B（以太网头 14B + 802.1Q 4B + FCS 4B + 前导码 8B + 帧间距 12B）。
        注：rate_mbps (Mbps) 换算为 bit/ms 即 rate_mbps * 1000.0。
        """
        tx_ms = 8.0 * (payload_bytes + overhead_bytes) / (self.rate_mbps * 1000.0)
        return tx_ms + self.delta_gb_ms

    def wire_tx_ms(self, payload_bytes: int, overhead_bytes: int = 38) -> float:
        """纯比特上线序列化时长（不含保护带裕度，供 3C 离散事件物理仿真器精确推进）。"""
        return 8.0 * (payload_bytes + overhead_bytes) / (self.rate_mbps * 1000.0)


@dataclass(frozen=True)
class PlantClassSpec:
    """被控物理对象动力学与工艺应用确定性要求（对应 §3.1-§3.3）。"""
    class_id: str
    name_cn: str
    tau_v_ms: float           # 驱动器速度内环等效时间常数 (ms)
    noise_psd: float          # 速度通道连续白噪声功率谱密度 q
    tol_3sigma_um: float      # 应用确定性稳态位置精度要求：3σ ≤ ε_i^tol (μm)
    chi_per_ms: float         # 连续时间指数衰减率 χ_i (1/ms；例如 20 s^-1 = 0.02 /ms)
    umax_mm_s: float          # 执行器速度指令标准差上限 ū_i (mm/s = μm/ms)
    wcet_ms_core: float       # 控制律单周期最坏计算量 c_i (ms·core)
    payload_bytes: int        # 传感/控制报文净荷长度 L_i (Bytes，符合 IEC/IEEE 60802 64~256 B)

    @property
    def gamma_app(self) -> float:
        """式 (3-9)：稳态位置误差方差上限 Γ_i^app = (ε_i^tol / 3)^2 (μm^2)。"""
        return (self.tol_3sigma_um / 3.0) ** 2

    def matrices(self) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """返回连续时间状态空间矩阵 (A_i, B_i, W_{c,i}, Q_i)。"""
        A = np.array([[0.0, 1.0], [0.0, -1.0 / self.tau_v_ms]], dtype=float)
        B = np.array([[0.0], [1.0 / self.tau_v_ms]], dtype=float)
        Wc = np.diag([0.0, float(self.noise_psd)])
        Q = np.diag([1.0, 0.0])
        return A, B, Wc, Q


@dataclass(frozen=True)
class LoopSpec:
    """单条闭环控制回路完整规格。"""
    loop_id: int
    name: str
    workcell: str
    plant: PlantClassSpec
    up_links: Tuple[str, ...]     # 上行有向链路序列 E_i^up
    dn_links: Tuple[str, ...]     # 下行有向链路序列 E_i^dn

    @property
    def n_hops_total(self) -> int:
        return len(self.up_links) + len(self.dn_links)


@dataclass
class WorkshopScenario:
    """多跳汇聚 TSN 车间与多核边缘服务器完整测试场景。"""
    name: str
    periods_ms: Tuple[float, ...]                 # 候选谐波周期集合 T = {1.0, 2.0, 4.0} ms
    links: Dict[str, LinkSpec]
    loops: List[LoopSpec]
    f_max_cores: float = 4.0                      # 边缘服务器实时控制池总算力上限 F_max (cores)
    f_min_core: float = 0.12                      # 单回路最低速率配额 f^min (core)
    f_core_max: float = 1.00                      # 单核速率配额上限 f^core (core)
    omega_tt: float = 0.30                        # 链路 TT 控制流可用带宽比例上限 ω_TT = 30%
    be_subperiod_ms: float = 0.50                 # 非 TT 保护伪流基础谐波周期 T_BE = 0.5 ms (整除 1/2/4 ms)
    delta_sen_ms: float = 0.005                   # 传感器采样打包固定延迟 δ_sen = 5 μs
    delta_vm_ms: float = 0.010                    # 边缘容器内核唤醒与网络栈固定开销 δ_vm = 10 μs
    delta_act_ms: float = 0.005                   # 执行器解包锁存固定开销 δ_act = 5 μs
    delta_guard_ms: float = 0.020                 # 周期尾端安全保护余量 δ_guard = 20 μs
    w_app: float = 1.00                           # 联合目标权重：归一化控制跟踪误差项
    w_cpu: float = 0.35                           # 联合目标权重：边缘算力消耗项
    w_net: float = 0.35                           # 联合目标权重：多跳门控带宽占空比项

    @property
    def hyperperiod_ms(self) -> float:
        return float(max(self.periods_ms))

    @property
    def be_window_ms(self) -> float:
        """非 TT 背景保护伪流单次窗口宽度 = (1 - ω_TT) * T_BE（占满 70% 带宽保护非实时流量）。"""
        return (1.0 - self.omega_tt) * self.be_subperiod_ms

    def be_offset_ms(self, link_id: str) -> float:
        """
        上行与下行全双工链路的非 TT 保护伪流固定起点偏移：
          - 上行链路：TT 可用槽在 [0, 0.15) 与 [0.50, 0.65) ms，故 BE 伪流起点 0.15 ms（占 [0.15, 0.50)）；
          - 下行链路：TT 可用槽在 [0.35, 0.50) ms 内，使边缘计算完成后在周期中后段亦有对称下行 TT 窗口。
        两条有向链路独立全双工，各自的 BE 保护比例均严格等于 1 - ω_TT = 70%。
        """
        lk = self.links[link_id]
        return 0.15 if lk.is_uplink_dir else 0.00

    def hop_offsets_up(self, loop: LoopSpec) -> List[float]:
        """
        §2.2 中间交换机零等待（No-Wait）上行各跳相对首跳 o_{i,1}^up 的累积线性偏移：
            o_{i,h}^up = o_{i,1}^up + sum_{r=1}^{h-1} (d_{i,e_r}^w + δ_hop(e_r))
        """
        acc = [0.0]
        cur = 0.0
        for lid in loop.up_links[:-1]:
            lk = self.links[lid]
            cur += lk.window_ms(loop.plant.payload_bytes) + lk.delta_hop_ms
            acc.append(cur)
        return acc

    def hop_offsets_dn(self, loop: LoopSpec) -> List[float]:
        """§2.2 中间交换机零等待（No-Wait）下行各跳相对首跳 o_{i,1}^dn 的累积线性偏移。"""
        acc = [0.0]
        cur = 0.0
        for lid in loop.dn_links[:-1]:
            lk = self.links[lid]
            cur += lk.window_ms(loop.plant.payload_bytes) + lk.delta_hop_ms
            acc.append(cur)
        return acc

    def up_transit_ms(self, loop: LoopSpec) -> float:
        """上行首跳发包时刻 o_{i,1}^up 到报文完整抵达边缘服务器网卡的总传输耗时。"""
        return sum(
            self.links[lid].window_ms(loop.plant.payload_bytes) + self.links[lid].delta_hop_ms
            for lid in loop.up_links
        )

    def dn_transit_ms(self, loop: LoopSpec) -> float:
        """下行首跳发包时刻 o_{i,1}^dn 到报文完整抵达现场执行器并生效的总传输耗时。"""
        return sum(
            self.links[lid].window_ms(loop.plant.payload_bytes) + self.links[lid].delta_hop_ms
            for lid in loop.dn_links
        ) + self.delta_act_ms


# ----------------------------------------------------------------------------
# 标准三类异构工业被控对象模板（对应 §8.1）
# ----------------------------------------------------------------------------
PLANT_CLASSES: Dict[str, PlantClassSpec] = {
    # A 类：高精直线伺服进给轴（与 Step 2 预实验对象参数 100% 一致！）
    "SERVO_FAST": PlantClassSpec(
        class_id="SERVO_FAST",
        name_cn="高精直线伺服轴",
        tau_v_ms=5.0,
        noise_psd=10.0,
        tol_3sigma_um=20.0,
        chi_per_ms=0.020,      # 20 s^-1
        umax_mm_s=300.0,
        wcet_ms_core=0.18,     # 1 core 下 0.18 ms
        payload_bytes=128,
    ),
    # B 类：多关节协作机械臂位置环（计算量较重，可工作在 1 ms 或 2 ms）
    "ROBOT_MED": PlantClassSpec(
        class_id="ROBOT_MED",
        name_cn="协作机械臂关节",
        tau_v_ms=7.5,
        noise_psd=6.0,
        tol_3sigma_um=32.0,
        chi_per_ms=0.015,      # 15 s^-1
        umax_mm_s=280.0,
        wcet_ms_core=0.28,     # 含运动学补偿，计算量较大
        payload_bytes=192,
    ),
    # C 类：精密导引与柔性传送跟踪环（容差较宽，可在 1/2/4 ms 间弹性降频让出时隙）
    "GUIDE_SLOW": PlantClassSpec(
        class_id="GUIDE_SLOW",
        name_cn="柔性导引传送轴",
        tau_v_ms=12.0,
        noise_psd=3.2,
        tol_3sigma_um=75.0,
        chi_per_ms=0.010,      # 10 s^-1
        umax_mm_s=240.0,
        wcet_ms_core=0.34,
        payload_bytes=224,
    ),
}


def build_workshop_topology() -> Dict[str, LinkSpec]:
    """
    构建 5 台 TSN 交换机多跳汇聚车间拓扑（对齐开题报告图 2-1 / Backup 1 与 IEC/IEEE 60802）：
      - 工位接入层：
          CELL1 <-> SW1 (100 Mbps) ---\
          CELL2 <-> SW2 (100 Mbps) ----+--> SW4 (汇聚) <--> SW5 (核心) <==1 Gbps==> EDGE (边缘服务器)
          CELL3 <-> SW3 <-> SW1        /    CELL4 <-> SW4 (近端工位)
      - 回路跳数覆盖 3 跳（往返 6 跳）、4 跳（往返 8 跳）、5 跳（往返 10 跳）异构路径，
        且全部控制流最终汇聚至瓶颈干线 SW4<->SW5<->EDGE。
    """
    links: Dict[str, LinkSpec] = {}

    def add_duplex(n1: str, n2: str, rate_mbps: float):
        if rate_mbps >= 1000.0:
            # 1 Gbps 汇聚干线：TT 窗尾固定同步裕度 8.0 μs
            d_prop, d_sw, d_gb = 0.0005, 0.0025, 0.0080
        else:
            # 100 Mbps 现场工业以太网链路：传播 0.5 μs，转发 3.5 μs，TT 窗尾固定同步裕度 1.6 μs
            d_prop, d_sw, d_gb = 0.0005, 0.0035, 0.0016
        up_id = f"{n1}->{n2}"
        dn_id = f"{n2}->{n1}"
        links[up_id] = LinkSpec(up_id, n1, n2, rate_mbps, d_prop, d_sw, d_gb, is_uplink_dir=True)
        links[dn_id] = LinkSpec(dn_id, n2, n1, rate_mbps, d_prop, d_sw, d_gb, is_uplink_dir=False)

    # 现场工位接入链路 (100 Mbps)
    add_duplex("CELL1", "SW1", 100.0)
    add_duplex("CELL2", "SW2", 100.0)
    add_duplex("CELL3", "SW3", 100.0)
    add_duplex("CELL4", "SW4", 100.0)
    # 交换机间车间汇聚链路 (100 Mbps 支线 + 100 Mbps/1 Gbps 主干)
    add_duplex("SW3", "SW1", 100.0)
    add_duplex("SW1", "SW4", 100.0)
    add_duplex("SW2", "SW4", 100.0)
    add_duplex("SW4", "SW5", 100.0)       # 车间区段汇聚瓶颈 (100 Mbps)
    add_duplex("SW5", "EDGE", 1000.0)     # 边缘机房服务器千兆接入干线 (1 Gbps)
    return links


def build_scenario(n_loops: int = 10, f_max_cores: float = 4.0, omega_tt: float = 0.30) -> WorkshopScenario:
    """
    生成包含 n_loops 条异构闭环回路（支持 4 ~ 16 条渐进准入压测）的标准测试场景。
    回路按固定确定性顺序交替分布在 4 个工位与 3 类被控对象上（100% 可复现、无随机黑盒）。
    """
    if not (1 <= n_loops <= 20):
        raise ValueError(f"n_loops must be in [1, 20], got {n_loops}")
    links = build_workshop_topology()

    # (工位名, 上行节点链, 物理对象类别) —— 交替混合快/中/慢回路与 3~4 跳路径
    PATH_NODES = {
        "CELL1": ("CELL1", "SW1", "SW4", "SW5", "EDGE"),          # 单程 4 跳（往返 8 跳）
        "CELL2": ("CELL2", "SW2", "SW4", "SW5", "EDGE"),          # 单程 4 跳（往返 8 跳）
        "CELL3": ("CELL3", "SW3", "SW1", "SW4", "SW5", "EDGE"),   # 单程 5 跳（往返 10 跳，最远深跳工位）
        "CELL4": ("CELL4", "SW4", "SW5", "EDGE"),                 # 单程 3 跳（往返 6 跳，近端高精工位）
    }
    TEMPLATE_ORDER = [
        ("CELL4", "SERVO_FAST"),
        ("CELL1", "ROBOT_MED"),
        ("CELL2", "GUIDE_SLOW"),
        ("CELL1", "SERVO_FAST"),
        ("CELL3", "GUIDE_SLOW"),
        ("CELL2", "ROBOT_MED"),
        ("CELL4", "SERVO_FAST"),
        ("CELL3", "ROBOT_MED"),
        ("CELL1", "GUIDE_SLOW"),
        ("CELL2", "SERVO_FAST"),
        ("CELL4", "ROBOT_MED"),
        ("CELL3", "GUIDE_SLOW"),
        ("CELL1", "SERVO_FAST"),
        ("CELL2", "ROBOT_MED"),
        ("CELL4", "GUIDE_SLOW"),
        ("CELL3", "ROBOT_MED"),
    ]

    loops: List[LoopSpec] = []
    for idx in range(n_loops):
        cell, pkey = TEMPLATE_ORDER[idx % len(TEMPLATE_ORDER)]
        nodes = PATH_NODES[cell]
        up_lks = tuple(f"{nodes[k]}->{nodes[k+1]}" for k in range(len(nodes) - 1))
        dn_lks = tuple(f"{nodes[k]}->{nodes[k-1]}" for k in range(len(nodes) - 1, 0, -1))
        plant = PLANT_CLASSES[pkey]
        loops.append(LoopSpec(
            loop_id=idx,
            name=f"L{idx+1:02d}_{pkey.split('_')[0]}_{cell}",
            workcell=cell,
            plant=plant,
            up_links=up_lks,
            dn_links=dn_lks,
        ))

    return WorkshopScenario(
        name=f"BUPT_TSN_5SW_{n_loops}Loops",
        periods_ms=(1.0, 2.0, 4.0),
        links=links,
        loops=loops,
        f_max_cores=f_max_cores,
        omega_tt=omega_tt,
    )
