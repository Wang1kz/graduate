"""
方案 A · 研究点一 Demo：
《5G-TSN 异构工业网络下时隙失配感知的门控相位对齐与双模预测控制》

场景设定：
- 控制对象：工业移动滑台 / AGV 位置跟踪（离散时间步长 dt = 0.2 ms，控制采样周期 Ts = 4.0 ms）
- 网络链路：现场端 -> 5G URLLC 上下行(含随机抖动与 HARQ 重传) -> 5G-TSN 网桥(周期门控 GCL, 周期 Ts = 4.0 ms) -> 驱动器
- 核心痛点（时隙失配 Slot Mismatch）：
  5G 首传时延约 1.1~1.6 ms，若发生一次 HARQ 重传则跳变至 2.4~3.0 ms，二次重传至 3.8~4.4 ms。
  若 TSN 门控开门时刻固定配置不当（例如在 t_gate = 1.5 ms），大量微小抖动包和一次重传包会刚好错过本轮门控，
  被迫在网桥排队等整整一个 Ts (4 ms)，导致控制指令晚生效并引发严重超调！

对比四种方法：
1. Baseline 1 (传统默认门控 + 常规固定时延控制 + 零阶保持 ZOH)
2. Baseline 2 (传统默认门控 + 时延感知预测补偿)：只改控制，不调 TSN 门控偏移
3. Baseline 3 (信道感知 TSN 门控相位优化 + 常规控制)：只调网络门控，不做双模预测控制
4. Proposed (本文方法：HARQ 分布感知的 TSN 门控相位对齐 + 边端双模预测控制)
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def generate_reference_trajectory(t_array):
    """生成平滑 S 型往返加减速取放料参考轨迹 (单位: mm, mm/s)"""
    pos_ref = np.zeros_like(t_array)
    vel_ref = np.zeros_like(t_array)
    # 使用多频正弦合成高动态平滑轨迹（含急加减速拐点）
    omega = 2 * np.pi * 1.25  # 1.25 Hz 高速往返工位跟踪
    pos_ref = 50.0 * (1.0 - np.cos(omega * t_array)) + 15.0 * np.sin(2 * omega * t_array)
    vel_ref = 50.0 * omega * np.sin(omega * t_array) + 30.0 * omega * np.cos(2 * omega * t_array)
    return pos_ref, vel_ref


def sample_5g_compute_delay(rng, n_cycles, bler1=0.22, bler2=0.15):
    """
    模拟每一拍“5G传输 + 边缘计算”到达 TSN 网桥入口的总耗时 (单位: ms)
    - 首传成功 (概率 1 - bler1): 1.15 ~ 1.65 ms
    - 1次 HARQ 重传 (概率 bler1 * (1 - bler2)): 额外增加 1.25 ms -> 2.40 ~ 2.90 ms
    - 2次 HARQ 重传 (长尾): 额外增加 2.50 ms -> 3.65 ~ 4.15 ms
    """
    delays = np.zeros(n_cycles)
    retx_counts = np.zeros(n_cycles, dtype=int)
    for k in range(n_cycles):
        base = rng.uniform(1.15, 1.65)
        u1 = rng.random()
        if u1 < bler1:
            if rng.random() < bler2:
                retx = 2
            else:
                retx = 1
        else:
            retx = 0
        retx_counts[k] = retx
        delays[k] = base + retx * 1.25
    return delays, retx_counts


def calc_tsn_actuation_delay(arr_delay_ms, gate_offset_ms, Ts_ms=4.0, wire_delay_ms=0.2):
    """
    给定报文到达 TSN 网桥的相对时刻 arr_delay_ms (相对于采样时刻 k*Ts)
    以及 TSN 周期门控在每个周期内的开门相位 gate_offset_ms in (0, Ts]:
    计算该指令最终到达驱动器生效的相对总时延 tau_act (ms)。
    门控打开时刻序列为: m * Ts + gate_offset_ms (m = 0, 1, 2, ...)
    需要满足: m * Ts + gate_offset_ms >= arr_delay_ms
    """
    if arr_delay_ms <= gate_offset_ms:
        gate_tx_time = gate_offset_ms
        missed_first_gate = 0
    else:
        m = np.ceil((arr_delay_ms - gate_offset_ms) / Ts_ms)
        gate_tx_time = m * Ts_ms + gate_offset_ms
        missed_first_gate = int(m)
    return gate_tx_time + wire_delay_ms, missed_first_gate


def optimize_gate_offset(sample_delays_calib, Ts_ms=4.0, wire_delay_ms=0.2):
    """
    【网络侧核心算法】基于 5G HARQ 时延统计分布的 TSN 门控相位偏移寻优
    目标：最小化闭环有效控制时延的二阶矩 E[tau_act^2]（与线性系统跟踪误差方差正相关）
    """
    candidates = np.linspace(0.4, Ts_ms - 0.2, 73)  # 步长 0.05 ms 搜索门控偏移
    best_offset = candidates[0]
    best_cost = float("inf")
    for phi in candidates:
        taus = [calc_tsn_actuation_delay(d, phi, Ts_ms, wire_delay_ms)[0] for d in sample_delays_calib]
        taus = np.array(taus)
        # 二阶时延代价 + 跨周期惩罚（抑制长尾跳变）
        miss_rate = np.mean(taus > Ts_ms)
        cost = np.mean(taus ** 2) + 25.0 * miss_rate
        if cost < best_cost:
            best_cost = cost
            best_offset = phi
    return best_offset


def predict_plant_state(pos, vel, u_applied, horizon_ms, tau_v_ms=6.0):
    """
    利用电机速度内环等效一阶惯性模型预测未来 horizon_ms 后的 (位置, 速度)
    dv/dt = (u - v) / tau_v,  dp/dt = v
    精确解析离散化公式：
    """
    if horizon_ms <= 0:
        return pos, vel
    alpha = np.exp(-horizon_ms / tau_v_ms)
    # 注意时间单位换算：速度 mm/s，时间 ms -> 乘以 1e-3 秒
    t_sec = horizon_ms * 1e-3
    tau_sec = tau_v_ms * 1e-3
    vel_pred = alpha * vel + (1.0 - alpha) * u_applied
    pos_pred = pos + u_applied * t_sec + (vel - u_applied) * tau_sec * (1.0 - alpha)
    return pos_pred, vel_pred


def run_closed_loop_sim(delays_ms, gate_offset_ms, mode="proposed", Ts_ms=4.0, dt_ms=0.1):
    """
    运行精细时间步 (dt = 0.1 ms) 闭环伺服仿真
    mode:
      - 'baseline_naive': 默认门控 + 无预测补偿 + 超时维持旧指令(ZOH)
      - 'ctrl_only': 默认门控 + 门控时刻预测控制(不含门控优化与双模兜底)
      - 'net_only': 优化门控偏移 + 常规固定标称补偿控制
      - 'proposed': 优化门控偏移 + 门控感知预测控制 + 边端双模安全前馈兜底
    """
    n_cycles = len(delays_ms)
    steps_per_cycle = int(round(Ts_ms / dt_ms))
    total_steps = n_cycles * steps_per_cycle
    t_sec = np.arange(total_steps) * (dt_ms * 1e-3)
    pos_ref, vel_ref = generate_reference_trajectory(t_sec)

    tau_v_ms = 6.0
    kp = 95.0  # 位置外环比例增益 (1/s)
    u_max = 650.0  # 最大允许速度指令 (mm/s)

    pos = pos_ref[0]
    vel = vel_ref[0]
    u_current = vel_ref[0]
    u_backup_next = vel_ref[0]  # 双模机制随包附带的下一拍兜底指令

    pos_hist = np.zeros(total_steps)
    act_delays = np.zeros(n_cycles)
    miss_count = 0

    # Scheduled updates: list of (apply_step, u_cmd, u_backup, sample_cycle_idx)
    pending_updates = []
    latest_applied_cycle = -1

    for k in range(n_cycles):
        sample_step = k * steps_per_cycle
        pos_s = pos if k == 0 else None  # 将在主循环采样时刻读取

    # 按物理时间步推进
    pending_updates = []
    for step in range(total_steps):
        # 1) 若到达采样时刻 k * Ts，触发第 k 拍采样、边缘计算与发包规划
        if step % steps_per_cycle == 0:
            k = step // steps_per_cycle
            arr_d = delays_ms[k]
            tau_act_ms, missed = calc_tsn_actuation_delay(arr_d, gate_offset_ms, Ts_ms, wire_delay_ms=0.2)
            act_delays[k] = tau_act_ms
            if missed > 0:
                miss_count += 1

            apply_step = step + int(round(tau_act_ms / dt_ms))

            # 预期正常在本轮门控生效的标称时延
            nominal_act_ms = gate_offset_ms + 0.2
            nom_step = min(step + int(round(nominal_act_ms / dt_ms)), total_steps - 1)
            next_nom_step = min(step + int(round((nominal_act_ms + Ts_ms) / dt_ms)), total_steps - 1)

            if mode == "baseline_naive":
                # 忽略时延，直接用采样时刻误差算指令
                u_cmd = vel_ref[step] + kp * (pos_ref[step] - pos)
                u_bkp = u_cmd
            elif mode == "net_only":
                # 仅网络调了门控，控制器只用简单固定小补偿
                u_cmd = vel_ref[step] + kp * (pos_ref[step] - pos)
                u_bkp = u_cmd
            elif mode == "ctrl_only":
                # 边缘预测本轮门控时刻状态并补偿，但无双模兜底、无门控对齐
                p_hat, _ = predict_plant_state(pos, vel, u_current, nominal_act_ms, tau_v_ms)
                u_cmd = vel_ref[nom_step] + kp * (pos_ref[nom_step] - p_hat)
                u_bkp = u_cmd
            elif mode == "proposed":
                # 边缘预测本轮门控生效状态 p_hat_0，并同时生成若下一拍因重传跨窗口时的本地安全兜底指令 u_bkp
                p_hat0, v_hat0 = predict_plant_state(pos, vel, u_current, nominal_act_ms, tau_v_ms)
                u_cmd = np.clip(vel_ref[nom_step] + kp * (pos_ref[nom_step] - p_hat0), -u_max, u_max)
                # 预测若下一拍发生长尾未按时到，在 next_nom_step 处需要的平滑跟踪速度（双模 Fallback）
                p_hat1, _ = predict_plant_state(p_hat0, v_hat0, u_cmd, Ts_ms, tau_v_ms)
                u_bkp = np.clip(vel_ref[next_nom_step] + 0.8 * kp * (pos_ref[next_nom_step] - p_hat1), -u_max, u_max)

            u_cmd = float(np.clip(u_cmd, -u_max, u_max))
            u_bkp = float(np.clip(u_bkp, -u_max, u_max))
            pending_updates.append((apply_step, u_cmd, u_bkp, k, nom_step))

        # 2) 检查是否有控制包在当前时刻到达驱动器更新（忽略乱序旧包）
        arrived_now = [item for item in pending_updates if item[0] == step]
        if arrived_now:
            for apply_s, u_c, u_b, cyc_idx, _ in arrived_now:
                if cyc_idx > latest_applied_cycle:
                    # 如果这是跨窗口迟到包，且我们已经是 proposed 模式：
                    # 若迟到太久，结合最新时刻修正或按顺序接管
                    u_current = u_c
                    u_backup_next = u_b
                    latest_applied_cycle = cyc_idx
            pending_updates = [item for item in pending_updates if item[0] > step]

        # 3) 【Proposed 双模机制】在预期门控到达点 (k*Ts + nominal_act_ms)，若本拍新包因 HARQ 重传没赶上，驱动器自动切换本地兜底模式！
        if mode == "proposed":
            k_cur = step // steps_per_cycle
            expected_arrival_in_cycle = int(round((gate_offset_ms + 0.2) / dt_ms))
            if (step % steps_per_cycle == expected_arrival_in_cycle) and (latest_applied_cycle < k_cur):
                u_current = u_backup_next

        # 4) 推进伺服电机物理状态 dt_ms
        pos_hist[step] = pos
        pos, vel = predict_plant_state(pos, vel, u_current, dt_ms, tau_v_ms)

    err = np.abs(pos_ref - pos_hist)
    rmse = float(np.sqrt(np.mean((pos_ref - pos_hist) ** 2)))
    peak_err = float(np.max(err))
    miss_rate = miss_count / n_cycles * 100.0
    return {
        "t_sec": t_sec,
        "pos_ref": pos_ref,
        "pos_hist": pos_hist,
        "err": err,
        "rmse": rmse,
        "peak_err": peak_err,
        "miss_rate": miss_rate,
        "mean_delay": float(np.mean(act_delays)),
    }


def main():
    rng = np.random.default_rng(42)
    # 离线/准静态信道探针样本求最优门控偏移
    calib_delays, _ = sample_5g_compute_delay(rng, 2000, bler1=0.25, bler2=0.15)
    opt_offset = optimize_gate_offset(calib_delays, Ts_ms=4.0, wire_delay_ms=0.2)
    default_offset = 1.50  # 传统按平均无线时延(1.4ms)静态配置的门控偏移

    # 正式闭环测试 (500个控制周期 = 2.0秒)
    test_delays, retx = sample_5g_compute_delay(rng, 500, bler1=0.25, bler2=0.15)

    res_b1 = run_closed_loop_sim(test_delays, default_offset, mode="baseline_naive")
    res_b2 = run_closed_loop_sim(test_delays, default_offset, mode="ctrl_only")
    res_b3 = run_closed_loop_sim(test_delays, opt_offset, mode="net_only")
    res_prop = run_closed_loop_sim(test_delays, opt_offset, mode="proposed")

    print(f"=== 方案 A · 研究点一 (5G-TSN 时隙失配与边端双模控制) 仿真结果 ===")
    print(f"默认门控相位: {default_offset:.2f} ms | 寻优对齐门控相位: {opt_offset:.2f} ms")
    print(f"{'对比方案':<28} | {'首窗错过率(%)':<12} | {'平均生效时延(ms)':<15} | {'RMSE(mm)':<10} | {'峰值误差(mm)':<10}")
    print("-" * 88)
    for name, r in [
        ("1. 默认门控 + 常规控制(ZOH)", res_b1),
        ("2. 默认门控 + 预测补偿(仅控)", res_b2),
        ("3. 门控相位对齐 + 常规控制(仅网)", res_b3),
        ("4. 本文方法(门控对齐+双模预测)", res_prop),
    ]:
        print(f"{name:<28} | {r['miss_rate']:>11.1f}% | {r['mean_delay']:>14.2f} | {r['rmse']:>9.3f} | {r['peak_err']:>9.3f}")

    # 绘制对比图
    fig, axes = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)
    idx = res_prop["t_sec"] <= 1.0  # 展示前 1.0 秒细节
    axes[0].plot(res_prop["t_sec"][idx], res_prop["pos_ref"][idx], "k--", lw=1.8, label="参考轨迹")
    axes[0].plot(res_b1["t_sec"][idx], res_b1["pos_hist"][idx], color="#d62728", alpha=0.8, label="默认门控+常规控制")
    axes[0].plot(res_prop["t_sec"][idx], res_prop["pos_hist"][idx], color="#1f77b4", lw=1.6, label="本文方法(门控对齐+双模预测)")
    axes[0].set_ylabel("滑台位置 (mm)")
    axes[0].set_title("方案A·研究点一：5G-TSN 时隙失配下的轨迹跟踪与瞬态误差对比")
    axes[0].legend(loc="upper right")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(res_b1["t_sec"][idx], res_b1["err"][idx], color="#d62728", alpha=0.75, label=f"默认门控+常规 (Peak={res_b1['peak_err']:.2f}mm)")
    axes[1].plot(res_b2["t_sec"][idx], res_b2["err"][idx], color="#ff7f0e", alpha=0.8, label=f"仅控制预测补偿 (Peak={res_b2['peak_err']:.2f}mm)")
    axes[1].plot(res_b3["t_sec"][idx], res_b3["err"][idx], color="#2ca02c", alpha=0.8, label=f"仅门控相位对齐 (Peak={res_b3['peak_err']:.2f}mm)")
    axes[1].plot(res_prop["t_sec"][idx], res_prop["err"][idx], color="#1f77b4", lw=1.8, label=f"本文通控协同方法 (Peak={res_prop['peak_err']:.2f}mm)")
    axes[1].set_xlabel("时间 (s)")
    axes[1].set_ylabel("绝对跟踪误差 |e(t)| (mm)")
    axes[1].legend(loc="upper right")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("d:/毕业论文/demo_schemeA_result.png", dpi=160)
    print("已生成对比结果图: d:/毕业论文/demo_schemeA_result.png")


if __name__ == "__main__":
    main()
