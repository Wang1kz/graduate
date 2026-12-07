"""
方案 B · 研究点一 Demo：
《混部边缘与亚毫秒 TSN 门控耦合下的伺服 Anytime MPC 动态选窗与重定锚控制》

真实工业参数设定（严格对齐《新型工业网络体系架构蓝皮书》第8页与第14页）：
- 边缘 MPC 位置外环控制周期：T_ctrl = 4.0 ms
- 车间级 TSN 周期门控 (IEEE 802.1Qbv GCL) 基本周期：T_gcl = 1.0 ms (亚毫秒级周期门控)
  即每个控制周期内存在 4 个候选门控发送截止时刻：W1(0.9ms), W2(1.9ms), W3(2.9ms), W4(3.9ms)，
  加上链路与驱动器延迟 0.2ms，对应生效时刻分别为 1.1ms, 2.1ms, 3.1ms, 4.1ms。
- 混部边缘干扰：边缘节点混部实时控制容器与视觉 AI 容器，导致在线 QP 求解器每步迭代耗时随机波动。

对比四种典型策略：
1. Worst-Case Static Budget (蓝皮书第8页批评的传统过度预留法)：统一按最坏计算耗时预留至 W4 (3.9ms) 发包，不丢包但常年承受大时延。
2. Aggressive W1 Cutoff (激进早发截断法)：死卡第一个门控 W1 (0.9ms) 强行截断发送，混部拥塞时发送严重未收敛解。
3. Fixed-Iter No-Reanchor (固定迭代步数随缘过门法)：算满 K=36 步后赶上哪个门控算哪个，但预测锚点仍停留在初始标称时刻，造成锚点失配。
4. Proposed (本文方法：亚毫秒门控感知的 Anytime MPC 动态选窗与增量重定锚)：
   在每个候选门控截止线前检验收敛残差——轻载时在 W1/W2 弹性早停极速生效；
   遇混部算力尖峰未达收敛阈值时，主动顺延至下一门控窗口并实时修正状态预测锚点 (Incremental Re-anchoring) 热启动续算！
"""

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

plt.rcParams["font.sans-serif"] = ["SimHei", "Microsoft YaHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def get_discrete_servo_matrices(dt_ms=4.0, tau_v_ms=5.5):
    """二阶伺服状态空间精确离散化: x = [pos(mm), vel(mm/ms)]^T, u = vel_cmd(mm/ms)"""
    alpha = np.exp(-dt_ms / tau_v_ms)
    A = np.array([
        [1.0, tau_v_ms * (1.0 - alpha)],
        [0.0, alpha]
    ])
    B = np.array([
        [dt_ms - tau_v_ms * (1.0 - alpha)],
        [1.0 - alpha]
    ])
    return A, B


def build_mpc_qp_matrices(A, B, Np=10, q_pos=450.0, q_vel=12.0, r_du=0.8):
    nx = A.shape[0]
    Sx = np.zeros((nx * Np, nx))
    Su = np.zeros((nx * Np, Np))
    A_pow = np.eye(nx)
    for i in range(Np):
        A_pow = A_pow @ A
        Sx[i * nx:(i + 1) * nx, :] = A_pow
        for j in range(i + 1):
            A_ij = np.linalg.matrix_power(A, i - j)
            Su[i * nx:(i + 1) * nx, j:j + 1] = A_ij @ B

    Q_blk = np.kron(np.eye(Np), np.diag([q_pos, q_vel]))
    D = np.eye(Np) - np.eye(Np, k=-1)
    d0 = np.zeros(Np)
    d0[0] = 1.0

    H = Su.T @ Q_blk @ Su + r_du * (D.T @ D)
    eigs = np.linalg.eigvalsh(H)
    L_max, mu_min = float(eigs[-1]), float(eigs[0])
    step_lr = 1.0 / L_max
    beta = (np.sqrt(L_max) - np.sqrt(mu_min)) / (np.sqrt(L_max) + np.sqrt(mu_min))
    return H, Sx, Su, Q_blk, D, d0, r_du, step_lr, beta


def make_f_vec(x_anchor, x_ref_seq, u_prev, Sx, Su, Q_blk, D, d0, r_du):
    err0 = Sx @ x_anchor - x_ref_seq
    return Su.T @ (Q_blk @ err0) - r_du * (D.T @ (d0 * u_prev))


def project_box(U, u_prev, u_max=1.10, du_max=0.55):
    U_p = np.clip(U, -u_max, u_max)
    U_p[0] = np.clip(U_p[0], u_prev - du_max, u_prev + du_max)
    return U_p


def apgd_step(U, Y, H, f_vec, step_lr, beta, u_prev):
    grad = H @ Y + f_vec
    U_next = project_box(Y - step_lr * grad, u_prev)
    Y_next = project_box(U_next + beta * (U_next - U), u_prev)
    step_diff = float(np.linalg.norm(U_next - project_box(U_next - step_lr * (H @ U_next + f_vec), u_prev)))
    return U_next, Y_next, step_diff


def generate_ref_traj(t_ms):
    t_sec = t_ms * 1e-3
    w = 2 * np.pi * 1.5
    pos = 50.0 * (1.0 - np.cos(w * t_sec)) + 16.0 * np.sin(2 * w * t_sec)
    vel_sec = 50.0 * w * np.sin(w * t_sec) + 32.0 * w * np.cos(2 * w * t_sec)
    return pos, vel_sec * 1e-3


def sample_edge_compute_profiles(rng, n_cycles, max_iters=80):
    """
    模拟混部边缘服务器在每拍内的算力负载波动：
    - 50% 轻载：延迟 0.08ms，每步 0.032~0.040ms (W1=0.9ms 内可跑 ~22 步收敛，直接赶上 W1！)
    - 32% 中度 AI 并发：延迟 0.25ms，每步 0.055~0.072ms (W1 内仅跑 ~9 步欠收敛，顺延至 W2=1.9ms 即可完全收敛！)
    - 18% 重度缓存/调度抢占：突发阻塞 0.85~1.55ms，每步 0.065~0.085ms (需顺延至 W3=2.9ms 或 W4=3.9ms)
    """
    profiles = []
    for _ in range(n_cycles):
        r = rng.random()
        if r < 0.50:
            stall = rng.uniform(0.06, 0.12)
            dt_iter = rng.uniform(0.032, 0.040, size=max_iters)
        elif r < 0.82:
            stall = rng.uniform(0.22, 0.35)
            dt_iter = rng.uniform(0.055, 0.072, size=max_iters)
        else:
            stall = rng.uniform(0.85, 1.55)
            dt_iter = rng.uniform(0.065, 0.085, size=max_iters)
        profiles.append((stall, dt_iter))
    return profiles


def run_sim(profiles, disturbances, strategy="proposed"):
    Ts_ms, dt_ms = 4.0, 0.1
    steps_per_cycle = int(round(Ts_ms / dt_ms))
    n_cycles = len(profiles)
    total_steps = n_cycles * steps_per_cycle
    t_ms = np.arange(total_steps) * dt_ms
    pos_ref, vel_ref = generate_ref_traj(t_ms)

    tau_v_ms = 5.5
    A_dt, B_dt = get_discrete_servo_matrices(dt_ms, tau_v_ms)
    A_ts, B_ts = get_discrete_servo_matrices(Ts_ms, tau_v_ms)
    Np = 10
    H, Sx, Su, Q_blk, D, d0, r_du, step_lr, beta = build_mpc_qp_matrices(A_ts, B_ts, Np=Np)

    # 亚毫秒级 TSN GCL 候选门控截止时刻 (ms) 与对应驱动器生效时刻 (+0.2ms)
    gate_ddls = [0.9, 1.9, 2.9, 3.9]
    wire_ms = 0.2
    K_full = 38
    res_tol = 0.0005

    x = np.array([pos_ref[0], vel_ref[0]])
    u_applied = vel_ref[0]
    pos_hist = np.zeros(total_steps)
    pending = []
    latest_cyc = -1
    act_delays = []

    def pred_x(x0, cur_step, u_hold, dur_ms):
        xk = x0.copy()
        u_sim = u_hold
        sim_cyc = latest_cyc
        for s_off in range(int(round(dur_ms / dt_ms))):
            s_cur = cur_step + s_off
            for p_step, p_u, p_c in pending:
                if p_step == s_cur and p_c > sim_cyc:
                    u_sim = p_u
                    sim_cyc = p_c
            xk = A_dt @ xk + B_dt.flatten() * u_sim
        return xk, u_sim

    def get_causal_ref(sample_step, anc_ms):
        """严格因果参考外推：仅使用采样时刻 sample_step 当前已知的目标位置与速度外推预测时域"""
        p0 = pos_ref[sample_step]
        v0 = vel_ref[sample_step]
        v = np.zeros(2 * Np)
        for i in range(Np):
            dt_ahead = anc_ms + (i + 1) * Ts_ms
            v[2 * i] = p0 + v0 * dt_ahead
            v[2 * i + 1] = v0
        return v

    for step in range(total_steps):
        if step % steps_per_cycle == 0:
            k = step // steps_per_cycle
            stall_ms, iter_costs = profiles[k]
            elapsed = stall_ms

            if strategy == "worst_case_budget":
                # 传统静态最坏预留：固定按第 4 个门控 W4 (3.9ms -> 4.1ms生效) 预测并发送
                act_ms = gate_ddls[-1] + wire_ms
                x_anc, u_p = pred_x(x, step, u_applied, act_ms)
                f_vec = make_f_vec(x_anc, get_causal_ref(step, act_ms), u_p, Sx, Su, Q_blk, D, d0, r_du)
                U = np.zeros(Np)
                Y = U.copy()
                for i in range(K_full):
                    if elapsed + iter_costs[i] > gate_ddls[-1]:
                        break
                    U, Y, _ = apgd_step(U, Y, H, f_vec, step_lr, beta, u_p)
                    elapsed += iter_costs[i]
                chosen_act_ms = act_ms
                u_cmd = float(U[0])

            elif strategy == "aggressive_w1":
                # 死卡第一个门控 W1 (0.9ms) 截断：若抢占本身已超过 0.9ms 则只能发零增量旧值
                act_ms = gate_ddls[0] + wire_ms
                x_anc, u_p = pred_x(x, step, u_applied, act_ms)
                f_vec = make_f_vec(x_anc, get_causal_ref(step, act_ms), u_p, Sx, Su, Q_blk, D, d0, r_du)
                U = np.zeros(Np)
                Y = U.copy()
                iters = 0
                for i in range(K_full):
                    if elapsed + iter_costs[i] > gate_ddls[0]:
                        break
                    U, Y, _ = apgd_step(U, Y, H, f_vec, step_lr, beta, u_p)
                    elapsed += iter_costs[i]
                    iters += 1
                chosen_act_ms = act_ms
                u_cmd = float(U[0]) if iters > 0 else u_p

            elif strategy == "fixed_iter_no_reanchor":
                # 按标称 W1 锚点固定算满 K_full 步，算完赶上哪扇门就从哪扇门发（未重定锚）
                act_nom = gate_ddls[0] + wire_ms
                x_anc, u_p = pred_x(x, step, u_applied, act_nom)
                f_vec = make_f_vec(x_anc, get_causal_ref(step, act_nom), u_p, Sx, Su, Q_blk, D, d0, r_du)
                U = np.zeros(Np)
                Y = U.copy()
                for i in range(K_full):
                    U, Y, _ = apgd_step(U, Y, H, f_vec, step_lr, beta, u_p)
                    elapsed += iter_costs[i]
                chosen_ddl = gate_ddls[-1]
                for g in gate_ddls:
                    if elapsed <= g:
                        chosen_ddl = g
                        break
                chosen_act_ms = chosen_ddl + wire_ms
                u_cmd = float(U[0])

            elif strategy == "proposed":
                # 【本文方法】逐门控检查残差 + 未收敛时增量重定锚热启动 (Incremental Re-anchoring)
                U = np.zeros(Np)
                Y = U.copy()
                iter_idx = 0
                chosen_act_ms = gate_ddls[-1] + wire_ms
                u_cmd = u_applied

                for g_idx, g_ddl in enumerate(gate_ddls):
                    if elapsed >= g_ddl:
                        continue  # 该门控已在抢占等待中错过，直接瞄准下一扇门！
                    act_ms = g_ddl + wire_ms
                    x_anc, u_p = pred_x(x, step, u_applied, act_ms)
                    f_vec = make_f_vec(x_anc, get_causal_ref(step, act_ms), u_p, Sx, Su, Q_blk, D, d0, r_du)
                    U = project_box(U, u_p)
                    Y = U.copy()
                    res = 1e9
                    while iter_idx < 75 and elapsed + iter_costs[iter_idx] <= g_ddl:
                        U, Y, res = apgd_step(U, Y, H, f_vec, step_lr, beta, u_p)
                        elapsed += iter_costs[iter_idx]
                        iter_idx += 1
                        if res <= res_tol and iter_idx >= 16:
                            break
                    if res <= res_tol * 2.0 or g_idx == len(gate_ddls) - 1:
                        chosen_act_ms = act_ms
                        u_cmd = float(U[0])
                        break

            act_delays.append(chosen_act_ms)
            apply_step = step + int(round(chosen_act_ms / dt_ms))
            pending.append((apply_step, u_cmd, k))

        arrived = [p for p in pending if p[0] == step]
        if arrived:
            for _, uc, cyc in arrived:
                if cyc > latest_cyc:
                    u_applied = uc
                    latest_cyc = cyc
            pending = [p for p in pending if p[0] > step]

        pos_hist[step] = x[0]
        # 注入相同的外部负载扰动 (如导轨摩擦波动、取放料冲击扰动)
        x = A_dt @ x + B_dt.flatten() * (u_applied + disturbances[step])

    err = np.abs(pos_ref - pos_hist)
    return {
        "t_sec": t_ms * 1e-3,
        "pos_ref": pos_ref,
        "pos_hist": pos_hist,
        "err": err,
        "rmse": float(np.sqrt(np.mean((pos_ref - pos_hist) ** 2))),
        "peak_err": float(np.max(err)),
        "mean_act_ms": float(np.mean(act_delays)),
    }


def main():
    rng = np.random.default_rng(2026)
    n_cycles = 450
    profiles = sample_edge_compute_profiles(rng, n_cycles=n_cycles, max_iters=80)
    # 生成各对比组完全共享的外部负载速度扰动序列 (低频切削/摩擦脉动 + 高频随机微扰)
    total_steps = n_cycles * 40
    t_s = np.arange(total_steps) * 0.0001
    disturbances = 0.14 * np.sin(2 * np.pi * 18.0 * t_s) + rng.normal(0.0, 0.06, size=total_steps)

    r_static = run_sim(profiles, disturbances, "worst_case_budget")
    r_w1 = run_sim(profiles, disturbances, "aggressive_w1")
    r_fixed = run_sim(profiles, disturbances, "fixed_iter_no_reanchor")
    r_prop = run_sim(profiles, disturbances, "proposed")

    print(f"=== 方案 B · 研究点一 (混部边缘 Anytime MPC 亚毫秒门控动态选窗与重定锚) 仿真结果 ===")
    print(f"{'对比策略':<36} | {'平均生效时延(ms)':<15} | {'RMSE(mm)':<10} | {'峰值误差(mm)':<10}")
    print("-" * 80)
    for name, r in [
        ("1. 传统最坏预算预留 (固定W4=3.9ms)", r_static),
        ("2. 激进首窗强行截断 (死卡W1=0.9ms)", r_w1),
        ("3. 固定步数随缘过门 (无锚点重对齐)", r_fixed),
        ("4. 本文动态选窗+增量热启动重定锚", r_prop),
    ]:
        print(f"{name:<36} | {r['mean_act_ms']:>14.2f} | {r['rmse']:>9.3f} | {r['peak_err']:>9.3f}")

    fig, axes = plt.subplots(2, 1, figsize=(10, 6.5), sharex=True)
    idx = r_prop["t_sec"] <= 1.0
    axes[0].plot(r_prop["t_sec"][idx], r_prop["pos_ref"][idx], "k--", lw=1.8, label="参考轨迹")
    axes[0].plot(r_w1["t_sec"][idx], r_w1["pos_hist"][idx], color="#d62728", alpha=0.75, label="激进首窗截断(欠收敛)")
    axes[0].plot(r_fixed["t_sec"][idx], r_fixed["pos_hist"][idx], color="#ff7f0e", alpha=0.85, label="固定步数无重定锚")
    axes[0].plot(r_prop["t_sec"][idx], r_prop["pos_hist"][idx], color="#1f77b4", lw=1.7, label="本文动态选窗+重定锚MPC")
    axes[0].set_ylabel("滑台位置 (mm)")
    axes[0].set_title("方案B·研究点一：混部边缘算力抖动与亚毫秒TSN门控耦合下的跟踪对比")
    axes[0].legend(loc="upper right")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(r_w1["t_sec"][idx], r_w1["err"][idx], color="#d62728", alpha=0.75, label=f"激进首窗截断 (Peak={r_w1['peak_err']:.2f}mm)")
    axes[1].plot(r_fixed["t_sec"][idx], r_fixed["err"][idx], color="#ff7f0e", alpha=0.85, label=f"固定步数无重定锚 (Peak={r_fixed['peak_err']:.2f}mm)")
    axes[1].plot(r_static["t_sec"][idx], r_static["err"][idx], color="#2ca02c", alpha=0.8, label=f"传统最坏预留W4 (Peak={r_static['peak_err']:.2f}mm)")
    axes[1].plot(r_prop["t_sec"][idx], r_prop["err"][idx], color="#1f77b4", lw=1.8, label=f"本文方法 (Peak={r_prop['peak_err']:.2f}mm)")
    axes[1].set_xlabel("时间 (s)")
    axes[1].set_ylabel("绝对跟踪误差 |e(t)| (mm)")
    axes[1].legend(loc="upper right")
    axes[1].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("d:/毕业论文/demo_schemeB_result.png", dpi=160)
    print("已生成对比结果图: d:/毕业论文/demo_schemeB_result.png")


if __name__ == "__main__":
    main()
