# -*- coding: utf-8 -*-
"""
研究点一 · §3.5 独立微秒级 IEEE 802.1Qbv 多跳离散事件 + 连续物理伺服耦合闭环仿真器
===================================================================================
设计目的（独立于 CVXPY 优化求解器的物理仿真真值检验器，同时可直接用于答辩展示 Python TSN 排队实现）：
  1. 交换机端口层（TSNEgressPort）：
     - 显式维护 IEEE 802.1Q 多优先级 FIFO 队列：Q7（时间触发控制帧 TT）与 Q0（尽力而为突发背景流 BE）；
     - 按超周期 T_hp = 4000 μs 循环查表执行 GCL 门控开闭事件 (t_open, t_close, gate_mask)；
     - 完整实现 IEEE 802.1Qbv Guard Band（保护带）防越界机制：在非抢占以太网（无 802.1Qbu）下，
       出队前校验 `t_now_mod + wire_tx_ms <= t_window_close`，若剩余开窗时长不足以发完当前 BE 帧则留队阻塞，
       确保非实时大包（500~1500 B）绝不越界侵入后续 TT 控制窗口（亦可关闭该开关做反事实对比）。
  2. 边缘服务器算力层：
     - 模拟各回路在确定性速率配额 f_i* 下的真实指令耗时波动 t_exec(k) ~ Uniform(jitter_low, 1.0) * (c_i / f_i*)；
     - 验证提前算完的下行控制帧在源端整形缓冲与下行首跳门控 o_{i,1}^dn 处等待定时发包，将计算抖动 100% 吸收。
  3. 物理被控对象层（ContinuousServoPlant）：
     - 按 Δt = 10 μs (0.010 ms) 步长推进连续时间随机微分方程 dx = (Ax + Bu)dt + dW(t)，并在采样与执行到达的精确微秒时刻对齐分段；
     - 统计采样间隔内的真实连续时间位置误差 3σ = 3 * RMS(x_1(t))、峰值误差与工艺容差越界率（AoD Violation Rate）。
"""
from bisect import bisect_right
from collections import deque
from dataclasses import dataclass, field
import heapq
from typing import Deque, Dict, List, Optional, Tuple

import numpy as np
import scipy.linalg as sla

from .scenario import LinkSpec, LoopSpec, PlantClassSpec, WorkshopScenario
from .control_cuc import discretize_plant, gamma_int
from .admm_solver import ScheduleResult


# 门控掩码常量（8 位对应 PCP 0~7 队列，bit 7 对应 Q7 控制队列，bit 0 对应 Q0 背景队列）
GATE_ALL_CLOSED = 0b00000000
GATE_Q7_OPEN    = 0b10000000
GATE_Q0_OPEN    = 0b00000001


@dataclass
class Packet:
    """网络中逐跳传输的数据帧对象。"""
    pkt_id: int
    priority: int                  # 7 = TT 闭环控制帧, 0 = BE 突发背景干扰帧
    loop_id: int                   # 所属控制回路编号（BE 背景帧为 -1）
    direction: str                 # "UP" (传感上行) | "DN" (指令下行) | "BE" (单跳背景流)
    cycle_k: int                   # 所属控制周期拍号 k
    payload_bytes: int             # 以太网净荷字节数 L
    route: Tuple[str, ...]         # 有向链路序列
    hop_idx: int = 0               # 当前所在跳索引
    t_sample_ms: float = 0.0       # 传感器采样物理时刻 (ms)
    x_sampled: Optional[np.ndarray] = None  # 采样状态 x_i(k)
    u_cmd: float = 0.0             # 计算出的新控制指令 u_i(k)
    t_edge_arr_ms: float = 0.0     # 抵达边缘服务器时刻
    t_comp_done_ms: float = 0.0    # 边缘控制律执行完成时刻
    exec_dur_ms: float = 0.0       # 本拍实际边缘计算耗时


@dataclass(frozen=True)
class GCLEntry:
    """单条 IEEE 802.1Qbv 门控表项（超周期 [0, T_hp) 内的左闭右开时间窗）。"""
    t_open_ms: float
    t_close_ms: float
    gate_mask: int
    tag: str


class TSNEgressPort:
    """
    IEEE 802.1Qbv 时间感知整形器（TAS）交换机/网卡出端口离散事件模型。
    注意：交换机端口本身【完全不识别 loop_id】，仅按标准优先级队列 (Q7 / Q0) 先进先出与 GCL 门控掩码转发！
    """
    def __init__(
        self,
        link: LinkSpec,
        hyperperiod_ms: float,
        raw_windows: List[Tuple[float, float, str, int]],
        guard_band_enabled: bool = True,
    ):
        self.link = link
        self.T_hp = float(hyperperiod_ms)
        self.guard_band_enabled = guard_band_enabled

        # 多优先级 FIFO 输出队列：Q7 (TT 控制帧) > Q0 (BE 背景帧)
        self.queues: Dict[int, Deque[Packet]] = {
            7: deque(),
            0: deque(),
        }
        self.wire_busy_until_ms: float = -1.0

        # 运行统计计数器
        self.tx_count_tt: int = 0
        self.tx_count_be: int = 0
        self.guard_band_blocks: int = 0
        self.q7_gate_blocks: int = 0
        self.q7_early_blocks = 0
        self.q7_first_block = None
        self.max_tt_start_error_ms = 0.0
        self.tt_wait_due_to_be_overrun: int = 0

        # 将规划器输出的超周期窗口表编译为标准 IEEE 802.1Qbv 门控掩码时间表：
        # 每个 TT 排表窗口 [st, ed) 长度为 wire_tx + δ_gb，其中 [st, ed - δ_gb) 打开 Q7 允许发包，
        # 尾端 δ_gb 为时钟同步与帧间隔全闭保护隙，防止相邻窗口后一帧提前抢跑。
        self.gcl: List[GCLEntry] = self._compile_gcl(raw_windows)
        self._gcl_opens: List[float] = [e.t_open_ms for e in self.gcl]

    def _compile_gcl(self, raw_windows: List[Tuple[float, float, str, int]]) -> List[GCLEntry]:
        """
        将超周期窗口编译为循环 IEEE 802.1Qbv 门控表，并正确处理跨超周期首尾回绕 (T_hp -> 0) 的窗口：
        若某 TT 窗口跨 T_hp 被拆为 [st, T_hp) 与 [0, ed_wrap) 两段，同步保护隙 δ_gb 仅置于第二段末尾，
        绝不在 T_hp 回绕切分点插入虚假关门隙！
        """
        sorted_w = sorted(raw_windows, key=lambda w: (w[0], w[1]))
        head_tags = {(w[2], w[3]) for w in sorted_w if abs(w[0]) < 1e-8 and w[2] != "BE_WIN"}

        entries: List[GCLEntry] = []
        cursor = 0.0
        gb = self.link.delta_gb_ms
        for (st, ed, tag, lid_idx) in sorted_w:
            if st > cursor + 1e-7:
                entries.append(GCLEntry(cursor, st, GATE_Q0_OPEN, "IDLE_BE"))
            if tag == "BE_WIN":
                entries.append(GCLEntry(st, ed, GATE_Q0_OPEN, "BE_PROTECTED"))
            else:
                # 判断是否为跨超周期回绕的前半段 (ed == T_hp 且 0.0 处有同流续接段)
                is_wrapped_first_half = (abs(ed - self.T_hp) < 1e-7) and ((tag, lid_idx) in head_tags)
                if is_wrapped_first_half:
                    entries.append(GCLEntry(st, ed, GATE_Q7_OPEN, tag))
                else:
                    active_ed = max(st, ed - gb)
                    if active_ed > st + 1e-8 and active_ed < ed - 1e-8:
                        entries.append(GCLEntry(st, active_ed, GATE_Q7_OPEN, tag))
                        entries.append(GCLEntry(active_ed, ed, GATE_ALL_CLOSED, "SYNC_MARGIN"))
                    elif active_ed <= st + 1e-8:
                        entries.append(GCLEntry(st, ed, GATE_ALL_CLOSED, "SYNC_MARGIN"))
                    else:
                        entries.append(GCLEntry(st, ed, GATE_Q7_OPEN, tag))
            cursor = max(cursor, ed)

        if cursor < self.T_hp - 1e-7:
            entries.append(GCLEntry(cursor, self.T_hp, GATE_Q0_OPEN, "IDLE_BE"))

        # 合并相邻同掩码区间（Q0 或连续 Q7）
        merged: List[GCLEntry] = []
        for e in entries:
            if merged and merged[-1].gate_mask == e.gate_mask and abs(merged[-1].t_close_ms - e.t_open_ms) < 1e-7:
                merged[-1] = GCLEntry(merged[-1].t_open_ms, e.t_close_ms, e.gate_mask, merged[-1].tag)
            else:
                merged.append(e)
        return merged

    def remaining_open_ms(self, idx: int, t_mod: float, bit_mask: int) -> float:
        """
        计算从当前时刻 t_mod 起，指定队列门控位 bit_mask 连续保持开启的剩余毫秒数（自动跨越 T_hp -> 0 循环边界）。
        对标 IEEE Std 802.1Qbv-2015 §8.6.8.4 与 `ChuanyuXue/tsnkit` (`tas.py` line 249 `e - current_t >= trans_delay`)。
        """
        n_gcl = len(self.gcl)
        cur = self.gcl[idx]
        if not (cur.gate_mask & bit_mask):
            return 0.0
        rem = cur.t_close_ms - max(t_mod, cur.t_open_ms)
        # 若一直开到超周期末尾 T_hp，继续累加下一超周期开头 0.0 处同掩码开启时长
        if abs(cur.t_close_ms - self.T_hp) < 1e-7 and n_gcl > 1:
            k = 0
            while k < idx and (self.gcl[k].gate_mask & bit_mask):
                rem += (self.gcl[k].t_close_ms - self.gcl[k].t_open_ms)
                if abs(self.gcl[k].t_close_ms - self.T_hp) < 1e-7:
                    break
                if k + 1 < n_gcl and abs(self.gcl[k + 1].t_open_ms - self.gcl[k].t_close_ms) < 1e-7:
                    k += 1
                else:
                    break
        return rem

    def lookup_gcl(self, t_ms: float) -> Tuple[int, GCLEntry]:
        """利用二分查找 O(log G) 查询当前时刻 t_ms 在超周期 [0, T_hp) 中命中的 GCL 表项。"""
        t_mod = t_ms % self.T_hp
        if t_mod >= self.T_hp - 1e-9:
            t_mod = 0.0
        idx = bisect_right(self._gcl_opens, t_mod + 1e-9) - 1
        if idx < 0:
            idx = 0
        return idx, self.gcl[idx]


class ContinuousServoPlant:
    """
    单条物理被控对象的连续时间随机微分方程（SDE）精细积分器：
        dx(t) = (A x(t) + B u_applied(t)) dt + dW(t),   E[dW dW^T] = W_c dt
    采用 Δt = 10 μs (0.010 ms) 精确零阶保持 + Van Loan 离散白噪声协方差推进，
    并在传感器采样与执行器生效的任意精确微秒时刻无量化误差分段对齐。
    """
    def __init__(
        self,
        plant: PlantClassSpec,
        dt_sub_ms: float = 0.010,
        enable_noise: bool = True,
        rng: Optional[np.random.Generator] = None,
        record_trace_ms: float = 60.0,
    ):
        self.plant = plant
        self.A, self.B, self.Wc, _ = plant.matrices()
        self.dt_sub_ms = float(dt_sub_ms)
        self.enable_noise = enable_noise
        self.rng = rng if rng is not None else np.random.default_rng(0)
        self.record_trace_ms = float(record_trace_ms)

        # 预计算 10 μs 标准子步的精确矩阵指数与 Van Loan 噪声平方根矩阵
        Phi_s, G0_s, _, Wd_s = discretize_plant(self.A, self.B, self.Wc, self.dt_sub_ms, 0.0)
        self.e00, self.e01 = float(Phi_s[0, 0]), float(Phi_s[0, 1])
        self.e10, self.e11 = float(Phi_s[1, 0]), float(Phi_s[1, 1])
        self.g0, self.g1 = float(G0_s[0, 0]), float(G0_s[1, 0])
        eigvals, eigvecs = np.linalg.eigh(0.5 * (Wd_s + Wd_s.T))
        self.L_sub = eigvecs @ np.diag(np.sqrt(np.maximum(eigvals, 0.0)))

        # 实时连续物理状态：x = [位置误差 μm, 速度 μm/ms]，零阶保持器当前锁存控制量 u_applied
        self.t_cur_ms: float = 0.0
        self.x: np.ndarray = np.zeros(2, dtype=float)
        self.u_applied: float = 0.0
        self.u_prev_cycle: float = 0.0
        self.diverged: bool = False

        # 采样间隔内连续时间统计量 + 采样点离散统计量（跳过热身期 warmup_ms 后累积）
        self.warmup_ms: float = 200.0
        self.sum_sq_pos: float = 0.0
        self.sum_sq_u: float = 0.0
        self.n_samples: int = 0
        self.viol_samples: int = 0
        self.max_abs_pos_um: float = 0.0
        self.sum_sq_sampled_pos: float = 0.0
        self.n_sampled_pts: int = 0

        # 前 record_trace_ms 毫秒的精细波形记录（用于绘制连续轨迹与门控时序图）
        self.trace_t: List[float] = [0.0]
        self.trace_pos: List[float] = [0.0]
        self.trace_u: List[float] = [0.0]

    def advance_to(self, t_target_ms: float):
        """将物理对象从 t_cur_ms 精确积分推进至 t_target_ms（期间保持 u_applied 恒定）。"""
        rem = t_target_ms - self.t_cur_ms
        if rem <= 1e-12:
            self.t_cur_ms = t_target_ms
            return

        dt = self.dt_sub_ms
        n_full = int(np.floor(rem / dt + 1e-9))
        u_val = self.u_applied
        x0, x1 = float(self.x[0]), float(self.x[1])
        tol = self.plant.tol_3sigma_um

        if n_full > 0:
            e00, e01, e10, e11 = self.e00, self.e01, self.e10, self.e11
            gu0, gu1 = self.g0 * u_val, self.g1 * u_val
            if self.enable_noise:
                noises = self.rng.standard_normal((n_full, 2)) @ self.L_sub.T
            else:
                noises = None

            t_step = self.t_cur_ms
            for s in range(n_full):
                if noises is not None:
                    nx0 = e00 * x0 + e01 * x1 + gu0 + float(noises[s, 0])
                    nx1 = e10 * x0 + e11 * x1 + gu1 + float(noises[s, 1])
                else:
                    nx0 = e00 * x0 + e01 * x1 + gu0
                    nx1 = e10 * x0 + e11 * x1 + gu1
                # 物理导轨极限限幅保护（±10^6 μm = ±1 m），防止失稳反事实基线出现浮点数溢出警告
                if abs(nx0) > 1e6 or abs(nx1) > 1e6:
                    self.diverged = True
                    nx0 = float(np.clip(nx0, -1e6, 1e6))
                    nx1 = float(np.clip(nx1, -1e6, 1e6))
                x0, x1 = nx0, nx1
                t_step += dt

                if t_step >= self.warmup_ms:
                    self.sum_sq_pos += x0 * x0
                    self.sum_sq_u += u_val * u_val
                    self.n_samples += 1
                    ap = abs(x0)
                    if ap > self.max_abs_pos_um:
                        self.max_abs_pos_um = ap
                    if ap > tol:
                        self.viol_samples += 1

                if t_step <= self.record_trace_ms:
                    self.trace_t.append(t_step)
                    self.trace_pos.append(x0)
                    self.trace_u.append(u_val)

            self.t_cur_ms += n_full * dt

        # 处理不足 10 μs 的精确微秒尾步（确保采样与执行切换时刻零时间量化误差）
        tail = t_target_ms - self.t_cur_ms
        if tail > 1e-11:
            Phi_t, G0_t, _, Wd_t = discretize_plant(self.A, self.B, self.Wc, tail, 0.0)
            xv = Phi_t @ np.array([x0, x1]) + (G0_t[:, 0] * u_val)
            if self.enable_noise:
                ev_w, evec_w = np.linalg.eigh(0.5 * (Wd_t + Wd_t.T))
                L_t = evec_w @ np.diag(np.sqrt(np.maximum(ev_w, 0.0)))
                xv = xv + L_t @ self.rng.standard_normal(2)
            x0 = float(np.clip(xv[0], -1e6, 1e6))
            x1 = float(np.clip(xv[1], -1e6, 1e6))
            self.t_cur_ms = t_target_ms
            if t_target_ms <= self.record_trace_ms:
                self.trace_t.append(t_target_ms)
                self.trace_pos.append(x0)
                self.trace_u.append(u_val)
        else:
            self.t_cur_ms = t_target_ms

        self.x[0], self.x[1] = x0, x1


@dataclass
class LoopSimMetrics:
    """单条控制回路在连续闭环仿真中的实测统计结果。"""
    loop_id: int
    loop_name: str
    plant_name: str
    T_ms: float
    tau_plan_ms: float
    tau_sim_mean_ms: float
    tau_sim_min_ms: float
    tau_sim_max_ms: float
    tau_jitter_us: float               # 实测端到端闭环时延峰峰值抖动 (μs)
    exec_jitter_us: float              # 注入的边缘计算执行耗时峰峰值抖动 (μs)
    gate_hold_mean_us: float           # 下行门控平均消抖等待时长 (μs)
    sigma3_theory_um: float            # 第 3 章离散李雅普诺夫方程预测的采样时刻理论 3σ (μm)
    sigma3_sampled_um: float           # 闭环仿真在采样时刻记录的离散实测 3σ (μm)
    sigma3_empirical_um: float         # 10 μs 连续时间全过程（含采样间波纹）统计的真实 3σ = 3 * RMS (μm)
    tol_3sigma_um: float               # 工艺容差红线 ε_i^tol (μm)
    u_rms_mm_s: float                  # 连续时间实测执行器控制指令标准差 RMS(u) (mm/s)
    umax_mm_s: float                   # 执行器能力上限 ū_i (mm/s，对应 AoD 契约第三项)
    max_abs_pos_um: float              # 全程最大瞬时绝对误差 (μm)
    aod_violation_rate: float          # |x_1(t)| > ε_i^tol 的时间占比（高斯稳态理论值 ≤ 0.27%）
    completed_cycles: int


@dataclass
class SimulationReport:
    """整网多跳 TSN + 多回路连续控制耦合仿真总报告。"""
    method: str
    sim_duration_ms: float
    guard_band_enabled: bool
    be_traffic_enabled: bool
    total_tt_packets_delivered: int
    total_be_packets_delivered: int
    total_guard_band_blocks: int
    max_tt_jitter_us: float
    max_tau_plan_err_us: float
    all_aod_satisfied: bool
    loop_metrics: List[LoopSimMetrics]
    plants: List[ContinuousServoPlant] = field(repr=False, default_factory=list)
    de_jitter_samples: List[dict] = field(repr=False, default_factory=list)


# 事件类型优先级常量（同一时刻先处理门控切换与线路释放，再处理入队与采样/执行）
EVT_WIRE_FREE   = 10
EVT_GATE_CHANGE = 20
EVT_PORT_ENQ    = 30
EVT_ACT_LATCH   = 40
EVT_EDGE_DONE   = 50
EVT_EDGE_ARR    = 60
EVT_SENSOR_SAMP = 70
EVT_BE_ARRIVAL  = 80


class ClosedLoopTSNSimulator:
    """
    微秒级离散事件 TSN 交换网 + 多核边缘计算抖动 + 连续时间物理伺服耦合闭环仿真引擎。
    核心事件循环基于最小堆优先队列 `heapq` 按时间戳 `(t_ms, evt_prio, seq, payload)` 严格因果推进。
    """
    def __init__(
        self,
        scen: WorkshopScenario,
        sched: ScheduleResult,
        sim_duration_ms: float = 2400.0,
        dt_plant_ms: float = 0.010,
        enable_noise: bool = True,
        enable_be_traffic: bool = True,
        be_interarrival_ms: float = 0.45,
        guard_band_enabled: bool = True,
        comp_jitter_low_ratio: float = 0.55,
        override_K_list: Optional[List[np.ndarray]] = None,
        init_states: Optional[List[np.ndarray]] = None,
        seed: int = 2026,
    ):
        assert sched.feasible and sched.gcl_by_link is not None, "ScheduleResult must be feasible with GCL!"
        self.scen = scen
        self.sched = sched
        self.sim_duration_ms = float(sim_duration_ms)
        self.enable_be_traffic = enable_be_traffic
        self.be_interarrival_ms = float(be_interarrival_ms)
        self.guard_band_enabled = guard_band_enabled
        self.comp_jitter_low_ratio = float(comp_jitter_low_ratio)
        self.K_list = override_K_list if override_K_list is not None else sched.K_list
        self.rng = np.random.default_rng(seed)

        # 1. 初始化全网 18 个有向 IEEE 802.1Qbv 出端口
        self.ports: Dict[str, TSNEgressPort] = {
            lid: TSNEgressPort(
                link=lk,
                hyperperiod_ms=scen.hyperperiod_ms,
                raw_windows=sched.gcl_by_link[lid],
                guard_band_enabled=guard_band_enabled,
            )
            for lid, lk in scen.links.items()
        }

        # 2. 初始化 N 套连续时间物理伺服对象
        self.plants: List[ContinuousServoPlant] = []
        for i, lp in enumerate(scen.loops):
            sub_rng = np.random.default_rng(seed + 101 * (i + 1))
            cp_obj = ContinuousServoPlant(
                plant=lp.plant,
                dt_sub_ms=dt_plant_ms,
                enable_noise=enable_noise,
                rng=sub_rng,
            )
            if init_states is not None:
                cp_obj.x = init_states[i][:2].copy()
                if len(init_states[i]) >= 3:
                    cp_obj.u_applied = float(init_states[i][2])
                    cp_obj.u_prev_cycle = float(init_states[i][2])
            self.plants.append(cp_obj)

        # 3. 离散事件优先队列与观测日志
        self._pq: List[tuple] = []
        self._seq: int = 0
        self._pkt_seq: int = 0
        self.loop_taus_ms: List[List[float]] = [[] for _ in scen.loops]
        self.loop_execs_ms: List[List[float]] = [[] for _ in scen.loops]
        self.loop_holds_ms: List[List[float]] = [[] for _ in scen.loops]
        self.de_jitter_samples: List[dict] = []

    def _push(self, t_ms: float, evt_type: int, data):
        if t_ms <= self.sim_duration_ms + 1e-9:
            self._seq += 1
            heapq.heappush(self._pq, (float(t_ms), int(evt_type), self._seq, data))

    def _planned_start(self, pkt: Packet) -> float:
        """只做审计，不参与队列选择、门控判定和事件推进。"""
        i = pkt.loop_id
        if pkt.direction == "UP":
            first, offsets = self.sched.o_up1_ms, self.scen.hop_offsets_up
        else:
            first, offsets = self.sched.o_dn1_ms, self.scen.hop_offsets_dn
        return pkt.cycle_k*self.sched.T_ms[i] + first[i] + offsets(self.scen.loops[i])[pkt.hop_idx]

    def _try_schedule_port(self, lid: str, t_now: float):
        """
        IEEE 802.1Qbv 出端口核心调度逻辑：
          1) 若物理线路仍在发送上一帧，等待 EVT_WIRE_FREE；
          2) 查询当前时刻 t_now 命中的 GCL 门控掩码；
          3) 按严格优先级 Q7 -> Q0 扫描当前开闸队列：
             - 若开启 Guard Band，检查 `t_mod + wire_tx <= gcl_entry.t_close`；
             - 通过检查则立即出队占用线路发送，并在 `t_now + wire_tx` 触发线路释放、
               在 `t_now + wire_tx + d_prop + d_sw` 触发下一节点接收完成！
        """
        port = self.ports[lid]
        if t_now < port.wire_busy_until_ms - 1e-9:
            return

        gcl_idx, gcl_e = port.lookup_gcl(t_now)
        t_mod = t_now % port.T_hp
        if t_mod >= port.T_hp - 1e-9:
            t_mod = 0.0

        for prio, bit_mask in ((7, GATE_Q7_OPEN), (0, GATE_Q0_OPEN)):
            if not (gcl_e.gate_mask & bit_mask):
                continue
            q = port.queues[prio]
            if not q:
                continue

            pkt = q[0]
            tx_ms = port.link.wire_tx_ms(pkt.payload_bytes)

            # 对齐 IEEE Std 802.1Qbv-2015 §8.6.8.4 与 tsnkit (`e - current_t >= trans_delay`)：
            # 对所有受门控队列 (Q7 与 Q0) 统一校验剩余连续开窗时长是否足以完整发完当前帧！
            if self.guard_band_enabled:
                rem_open = port.remaining_open_ms(gcl_idx, t_mod, bit_mask)
                if prio == 0 and rem_open < tx_ms + 1e-7:
                    port.guard_band_blocks += 1
                    continue
                if prio == 7 and rem_open < tx_ms - 1e-6:
                    port.q7_gate_blocks += 1
                    planned = self._planned_start(pkt)
                    if t_now < planned - 1e-6:
                        port.q7_early_blocks += 1
                    if port.q7_first_block is None:
                        port.q7_first_block = (lid, pkt.loop_id+1, pkt.cycle_k, gcl_e.tag,
                                               t_now, planned, rem_open, tx_ms)
                    continue

            # 出队上线序列化传输
            q.popleft()
            port.wire_busy_until_ms = t_now + tx_ms
            if prio == 7:
                port.tx_count_tt += 1
                port.max_tt_start_error_ms = max(port.max_tt_start_error_ms,
                                                 abs(t_now - self._planned_start(pkt)))
            else:
                port.tx_count_be += 1

            self._push(t_now + tx_ms, EVT_WIRE_FREE, lid)

            # 计算抵达链路对端节点的时刻
            t_arrive_next = t_now + tx_ms + port.link.delta_hop_ms
            if pkt.direction == "BE":
                # 单跳背景干扰流到达下一交换机后即完成本跳负载使命
                pass
            elif pkt.hop_idx + 1 < len(pkt.route):
                pkt.hop_idx += 1
                next_lid = pkt.route[pkt.hop_idx]
                self._push(t_arrive_next, EVT_PORT_ENQ, (next_lid, pkt))
            else:
                # 已完成本段路径最后一跳！
                if pkt.direction == "UP":
                    self._push(t_arrive_next, EVT_EDGE_ARR, pkt)
                elif pkt.direction == "DN":
                    # 现场执行器同步接收锁存（吸收末跳时钟同步保护裕度 δ_gb + 执行器 DAC 锁存开销 δ_act）
                    t_latch = t_arrive_next + port.link.delta_gb_ms + self.scen.delta_act_ms
                    self._push(t_latch, EVT_ACT_LATCH, pkt)
            return

    def run(self) -> SimulationReport:
        scen = self.scen
        sched = self.sched

        # 1. 预置所有端口的首个 GCL 门控跳变事件，驱动超周期门控时钟
        for lid, port in self.ports.items():
            for e in port.gcl:
                if e.gate_mask != GATE_ALL_CLOSED:
                    self._push(e.t_open_ms, EVT_GATE_CHANGE, (lid, e.t_open_ms))

        # 2. 预置各控制回路第 0 拍的传感器采样事件
        for i in range(len(scen.loops)):
            self._push(float(sched.a_ms[i]), EVT_SENSOR_SAMP, (i, 0))

        # 3. 预置所有有向链路上的突发非实时 BE 背景干扰流（500 ~ 1500 B 泊松到达）
        if self.enable_be_traffic:
            for lid in self.ports:
                t_first_be = float(self.rng.exponential(self.be_interarrival_ms))
                self._push(t_first_be, EVT_BE_ARRIVAL, lid)

        # 4. 离散事件主循环
        while self._pq:
            t_now, evt_type, _, payload = heapq.heappop(self._pq)
            if t_now > self.sim_duration_ms + 1e-9:
                break

            if evt_type == EVT_WIRE_FREE:
                lid = payload
                self._try_schedule_port(lid, t_now)

            elif evt_type == EVT_GATE_CHANGE:
                lid, base_open = payload
                port = self.ports[lid]
                # 若曾发生无保护带 BE 越界占用线路，记录其对 Q7 窗口开启时刻的阻塞次数
                if (not self.guard_band_enabled) and port.queues[7] and t_now < port.wire_busy_until_ms - 1e-7:
                    port.tt_wait_due_to_be_overrun += 1
                if port.queues[7] or port.queues[0]:
                    self._try_schedule_port(lid, t_now)
                # 滚动注册下一超周期的同相位开闸事件
                self._push(t_now + port.T_hp, EVT_GATE_CHANGE, (lid, base_open))

            elif evt_type == EVT_PORT_ENQ:
                lid, pkt = payload
                self.ports[lid].queues[pkt.priority].append(pkt)
                self._try_schedule_port(lid, t_now)

            elif evt_type == EVT_BE_ARRIVAL:
                lid = payload
                self._pkt_seq += 1
                be_bytes = int(self.rng.integers(500, 1501))
                be_pkt = Packet(
                    pkt_id=self._pkt_seq,
                    priority=0,
                    loop_id=-1,
                    direction="BE",
                    cycle_k=-1,
                    payload_bytes=be_bytes,
                    route=(lid,),
                )
                self.ports[lid].queues[0].append(be_pkt)
                self._try_schedule_port(lid, t_now)
                t_next_be = t_now + float(self.rng.exponential(self.be_interarrival_ms))
                self._push(t_next_be, EVT_BE_ARRIVAL, lid)

            elif evt_type == EVT_SENSOR_SAMP:
                i, k = payload
                lp = scen.loops[i]
                Ti = float(sched.T_ms[i])
                plant_sim = self.plants[i]

                # 先将连续物理对象精确积分推进到当前采样时刻 t_now
                plant_sim.advance_to(t_now)
                x_k = plant_sim.x.copy()
                if t_now >= plant_sim.warmup_ms:
                    plant_sim.sum_sq_sampled_pos += float(x_k[0] * x_k[0])
                    plant_sim.n_sampled_pts += 1

                self._pkt_seq += 1
                up_pkt = Packet(
                    pkt_id=self._pkt_seq,
                    priority=7,
                    loop_id=i,
                    direction="UP",
                    cycle_k=k,
                    payload_bytes=lp.plant.payload_bytes,
                    route=lp.up_links,
                    hop_idx=0,
                    t_sample_ms=t_now,
                    x_sampled=x_k,
                )
                # IEEE 802.1Qcc 源端传感器 Talker TimeAwareOffset 准时发包：
                # 传感器在 t_now + δ_sen 打包完毕后，于源端整形偏移 k*T_i + o_{i,1}^up 送入首跳端口 Q7
                t_talker_up = max(t_now + scen.delta_sen_ms, k * Ti + float(sched.o_up1_ms[i]))
                self._push(t_talker_up, EVT_PORT_ENQ, (lp.up_links[0], up_pkt))

                # 注册下一周期第 k+1 拍采样事件
                self._push(t_now + Ti, EVT_SENSOR_SAMP, (i, k + 1))

            elif evt_type == EVT_EDGE_ARR:
                pkt: Packet = payload
                i = pkt.loop_id
                lp = scen.loops[i]
                pkt.t_edge_arr_ms = t_now

                # 边缘容器在确定性速率配额 f_i* 下执行控制律，注入真实计算耗时波动 [low_ratio, 1.0] * WCET
                wcet_i = lp.plant.wcet_ms_core / float(sched.f_cores[i])
                ratio = float(self.rng.uniform(self.comp_jitter_low_ratio, 1.0))
                exec_ms = ratio * wcet_i
                pkt.exec_dur_ms = exec_ms

                # 计算时延补偿增广反馈控制量 u_i(k) = -K_{x,i} x_i(k) - K_{u,i} u_i(k-1)
                Ki = self.K_list[i].ravel()
                u_prev = self.plants[i].u_prev_cycle
                z_k = np.array([pkt.x_sampled[0], pkt.x_sampled[1], u_prev], dtype=float)
                u_k = float(np.clip(-(Ki @ z_k), -1e6, 1e6))
                pkt.u_cmd = u_k
                self.plants[i].u_prev_cycle = u_k

                t_comp_done = t_now + scen.delta_vm_ms + exec_ms
                pkt.t_comp_done_ms = t_comp_done
                self._push(t_comp_done, EVT_EDGE_DONE, pkt)

            elif evt_type == EVT_EDGE_DONE:
                pkt: Packet = payload
                i = pkt.loop_id
                k = pkt.cycle_k
                lp = scen.loops[i]
                Ti = float(sched.T_ms[i])

                self._pkt_seq += 1
                dn_pkt = Packet(
                    pkt_id=self._pkt_seq,
                    priority=7,
                    loop_id=i,
                    direction="DN",
                    cycle_k=k,
                    payload_bytes=lp.plant.payload_bytes,
                    route=lp.dn_links,
                    hop_idx=0,
                    t_sample_ms=pkt.t_sample_ms,
                    u_cmd=pkt.u_cmd,
                    t_edge_arr_ms=pkt.t_edge_arr_ms,
                    t_comp_done_ms=t_now,
                    exec_dur_ms=pkt.exec_dur_ms,
                )

                # 下行首跳门控消抖（Linux ETF / 802.1Qcc Talker TimeAwareOffset + EDGE->SW5 Q7 TAS 门控）：
                # 提前算完的控制指令帧在边缘网卡整形队列等待至 k*T_i + o_{i,1}^dn 门控开启时刻准时发出！
                t_gate_dn = k * Ti + float(sched.o_dn1_ms[i])
                hold_ms = max(0.0, t_gate_dn - t_now)
                self.loop_execs_ms[i].append(pkt.exec_dur_ms)
                self.loop_holds_ms[i].append(hold_ms)
                if len(self.de_jitter_samples) < 200 and i == 0:
                    self.de_jitter_samples.append(dict(
                        cycle_k=k,
                        t_sample_ms=pkt.t_sample_ms,
                        t_edge_arr_ms=pkt.t_edge_arr_ms,
                        exec_dur_ms=pkt.exec_dur_ms,
                        t_comp_done_ms=t_now,
                        hold_wait_ms=hold_ms,
                        t_gate_dn_ms=t_gate_dn,
                    ))

                t_enq_dn = max(t_now, t_gate_dn)
                self._push(t_enq_dn, EVT_PORT_ENQ, (lp.dn_links[0], dn_pkt))

            elif evt_type == EVT_ACT_LATCH:
                pkt: Packet = payload
                i = pkt.loop_id
                plant_sim = self.plants[i]

                # 将连续物理伺服对象推进到执行器生效时刻 t_now，并从 u(k-1) 切换锁存为新指令 u(k)
                plant_sim.advance_to(t_now)
                plant_sim.u_applied = pkt.u_cmd

                tau_actual = t_now - pkt.t_sample_ms
                self.loop_taus_ms[i].append(tau_actual)

        # 5. 推进所有物理对象至仿真终点并汇总指标
        for p in self.plants:
            p.advance_to(self.sim_duration_ms)

        metrics: List[LoopSimMetrics] = []
        max_tt_jitter_us = 0.0
        max_tau_err_us = 0.0
        all_aod_ok = True

        for i, lp in enumerate(scen.loops):
            taus = np.asarray(self.loop_taus_ms[i], dtype=float)
            execs = np.asarray(self.loop_execs_ms[i], dtype=float)
            holds = np.asarray(self.loop_holds_ms[i], dtype=float)
            p_sim = self.plants[i]

            t_plan = float(sched.tau_ms[i])
            t_mean = float(np.mean(taus)) if len(taus) else np.nan
            t_min = float(np.min(taus)) if len(taus) else np.nan
            t_max = float(np.max(taus)) if len(taus) else np.nan
            jit_us = (t_max - t_min) * 1000.0 if len(taus) else np.nan
            ex_jit_us = (float(np.max(execs) - np.min(execs)) * 1000.0) if len(execs) else 0.0
            hold_us = float(np.mean(holds)) * 1000.0 if len(holds) else 0.0

            rms_pos = np.sqrt(p_sim.sum_sq_pos / max(p_sim.n_samples, 1))
            rms_u = float(np.sqrt(p_sim.sum_sq_u / max(p_sim.n_samples, 1)))
            rms_samp = np.sqrt(p_sim.sum_sq_sampled_pos / max(p_sim.n_sampled_pts, 1))
            sig3_emp = 3.0 * float(rms_pos)
            sig3_samp = 3.0 * float(rms_samp)
            sig3_th = float(sched.sigma3_um[i])
            viol_rate = float(p_sim.viol_samples) / max(p_sim.n_samples, 1)

            max_tt_jitter_us = max(max_tt_jitter_us, jit_us)
            max_tau_err_us = max(max_tau_err_us, abs(t_mean - t_plan) * 1000.0)
            if sig3_emp > lp.plant.tol_3sigma_um * 1.08 or rms_u > lp.plant.umax_mm_s * 1.05:
                all_aod_ok = False

            metrics.append(LoopSimMetrics(
                loop_id=i,
                loop_name=lp.name,
                plant_name=lp.plant.name_cn,
                T_ms=float(sched.T_ms[i]),
                tau_plan_ms=t_plan,
                tau_sim_mean_ms=t_mean,
                tau_sim_min_ms=t_min,
                tau_sim_max_ms=t_max,
                tau_jitter_us=jit_us,
                exec_jitter_us=ex_jit_us,
                gate_hold_mean_us=hold_us,
                sigma3_theory_um=sig3_th,
                sigma3_sampled_um=sig3_samp,
                sigma3_empirical_um=sig3_emp,
                tol_3sigma_um=lp.plant.tol_3sigma_um,
                u_rms_mm_s=rms_u,
                umax_mm_s=lp.plant.umax_mm_s,
                max_abs_pos_um=p_sim.max_abs_pos_um,
                aod_violation_rate=viol_rate,
                completed_cycles=len(taus),
            ))

        tot_tt = sum(pt.tx_count_tt for pt in self.ports.values())
        tot_be = sum(pt.tx_count_be for pt in self.ports.values())
        tot_gb = sum(pt.guard_band_blocks for pt in self.ports.values())

        return SimulationReport(
            method=sched.method,
            sim_duration_ms=self.sim_duration_ms,
            guard_band_enabled=self.guard_band_enabled,
            be_traffic_enabled=self.enable_be_traffic,
            total_tt_packets_delivered=tot_tt,
            total_be_packets_delivered=tot_be,
            total_guard_band_blocks=tot_gb,
            max_tt_jitter_us=max_tt_jitter_us,
            max_tau_plan_err_us=max_tau_err_us,
            all_aod_satisfied=all_aod_ok,
            loop_metrics=metrics,
            plants=self.plants,
            de_jitter_samples=self.de_jitter_samples,
        )
