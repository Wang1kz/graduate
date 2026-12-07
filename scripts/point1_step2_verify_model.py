# -*- coding: utf-8 -*-
"""
研究点一 · 第 2 步：数学建模关键推导的数值验证脚本
=====================================================
对应文档：研究点一_第2步_数学建模与算法求解细节.md

验证内容（V1~V5）：
  V1  跨拍时延离散化公式 (Phi, Gamma0, Gamma1) 与连续时间精细仿真逐拍比对
  V2  过程噪声离散协方差 W_d(T)（Van Loan 公式）与蒙特卡洛统计比对
  V3  控制整定 SDP（H2 协方差 LMI + 衰减率 LMI，共享 Σ）的正确性：
        a) Σ_bound ⪰ Σ_true（协方差上界成立）
        b) 谱半径 ρ(A_cl) ≤ γ(T) = exp(-σT)（衰减率契约成立）
        c) P* = Σ^{-1} 满足 A_cl^T P* A_cl ⪯ γ² P*（交给第 4 章的能量矩阵是合格的衰减证书）
        d) 与 Nelder-Mead 直接搜索 K 的“真最优”相比的次优间隙
  V4  控制价值曲线 J*(T, τ)：重整定 K=[K_x,K_u] vs 最优静态反馈(K_u=0) vs 固定增益；
      并演示“固定增益曲线族的下包络 = 重整定价值曲线”
  V5  谐波周期 TSN 帧无冲突充要条件（Korst 条件）与超周期暴力枚举比对

单位约定（保证 SDP 数值条件良好）：时间 ms，位置 μm，速度 μm/ms (= mm/s)

运行：  .venv/bin/python scripts/point1_step2_verify_model.py
输出：  figures/point1_step2_value_surface.png
"""
import os
import warnings

import cvxpy as cp
import numpy as np
import scipy.linalg as sla
from scipy.optimize import minimize

warnings.filterwarnings("ignore")
np.set_printoptions(precision=4, suppress=True)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SIGMA = 0.02          # 应用确定性契约：连续时间指数衰减率 χ = 20 s^-1（单位 1/ms；文档符号 χ_i）
UMAX = 300.0          # 执行器约束：速度指令标准差上限 300 mm/s
TOL_3SIGMA = 20.0     # 工艺容差：3σ 位置误差 ≤ 20 μm
STD_MAX = TOL_3SIGMA / 3.0


# ----------------------------------------------------------------------------
# 1. 被控对象：直线伺服进给轴位置环（驱动器本地速度环近似为一阶惯性环节）
#    x = [位置 μm, 速度 μm/ms]，u = 速度指令 (μm/ms)，w = 速度通道扰动
# ----------------------------------------------------------------------------
def servo_plant(tau_v=5.0, q=10.0):
    A = np.array([[0.0, 1.0], [0.0, -1.0 / tau_v]])
    B = np.array([[0.0], [1.0 / tau_v]])
    Wc = np.diag([0.0, q])          # 连续白噪声功率谱密度
    Q = np.diag([1.0, 0.0])         # 只考核位置误差方差
    return A, B, Wc, Q


# ----------------------------------------------------------------------------
# 2. 跨拍时延精确离散化
# ----------------------------------------------------------------------------
def gamma_int(A, B, t):
    """返回 (e^{At}, ∫_0^t e^{As} B ds)，用单个块矩阵指数计算。"""
    n, m = B.shape
    M = np.zeros((n + m, n + m))
    M[:n, :n], M[:n, n:] = A, B
    E = sla.expm(M * t)
    return E[:n, :n], E[:n, n:]


def discretize(A, B, Wc, T, tau):
    """x(k+1) = Phi x(k) + G0 u(k) + G1 u(k-1) + w_d(k),  Cov[w_d] = Wd"""
    n = A.shape[0]
    Phi, GT = gamma_int(A, B, T)
    _, G0 = gamma_int(A, B, T - tau)
    G1 = GT - G0                                   # = e^{A(T-τ)} ∫_0^τ e^{As}B ds
    V = np.zeros((2 * n, 2 * n))                   # Van Loan
    V[:n, :n], V[:n, n:], V[n:, n:] = -A, Wc, A.T
    EV = sla.expm(V * T)
    Wd = EV[n:, n:].T @ EV[:n, n:]
    return Phi, G0, G1, 0.5 * (Wd + Wd.T)


def augmented(A, B, Wc, T, tau):
    """z = [x; u(k-1)],  z(k+1) = (Ab - Bb K) z(k) + wt(k)"""
    n, m = B.shape
    Phi, G0, G1, Wd = discretize(A, B, Wc, T, tau)
    Ab = np.block([[Phi, G1], [np.zeros((m, n)), np.zeros((m, m))]])
    Bb = np.vstack([G0, np.eye(m)])
    Wt = np.zeros((n + m, n + m))
    Wt[:n, :n] = Wd
    return Ab, Bb, Wt


def qz_of(Q, m=1):
    n = Q.shape[0]
    Qz = np.zeros((n + m, n + m))
    Qz[:n, :n] = Q
    return Qz


# ----------------------------------------------------------------------------
# 3. 精确性能评估 + 控制整定子块 SDP
# ----------------------------------------------------------------------------
def exact_eval(Ab, Bb, Wt, Qz, K):
    """给定增益的精确稳态性能：J = Tr(Q Σ_ss)，谱半径 ρ，控制量方差，Σ_ss"""
    Acl = Ab - Bb @ K
    rho = max(abs(np.linalg.eigvals(Acl)))
    if rho >= 1.0:
        return dict(J=np.inf, rho=rho, uvar=np.inf, Sig=None)
    Sig = sla.solve_discrete_lyapunov(Acl, Wt)
    return dict(J=float(np.trace(Qz @ Sig)), rho=rho, uvar=float((K @ Sig @ K.T)[0, 0]), Sig=Sig)


def contract_ok(ev, g, umax=UMAX):
    return np.isfinite(ev["J"]) and ev["rho"] <= g + 1e-9 and ev["uvar"] <= umax ** 2 * (1 + 1e-3)


def control_design(A, B, Wc, Q, T, tau, sigma=SIGMA, umax=UMAX):
    """
    控制整定子块：min Tr(QΣ)
      s.t. [Σ - W̃,  ĀΣ - B̄Y; *, Σ] ⪰ 0      (H2 协方差 LMI)
           [γ²Σ,    ĀΣ - B̄Y; *, Σ] ⪰ 0      (衰减率 LMI，共享 Σ, Y)
           [U, Y; Y^T, Σ] ⪰ 0, Tr U ≤ ū²     (执行器方差约束)
    K = Y Σ^{-1}；随后用离散李雅普诺夫方程精确评估真实性能（价值曲面使用精确值）。
    """
    n, m = B.shape
    nz = n + m
    Ab, Bb, Wt = augmented(A, B, Wc, T, tau)
    Qz = qz_of(Q, m)
    g2 = np.exp(-2.0 * sigma * T)
    S = cp.Variable((nz, nz), symmetric=True)
    Y = cp.Variable((m, nz))
    U = cp.Variable((m, m), symmetric=True)
    AS = Ab @ S - Bb @ Y
    cons = [cp.bmat([[S - Wt, AS], [AS.T, S]]) >> 0,
            cp.bmat([[g2 * S, AS], [AS.T, S]]) >> 0,
            cp.bmat([[U, Y], [Y.T, S]]) >> 0,
            cp.trace(U) <= umax ** 2]
    prob = cp.Problem(cp.Minimize(cp.trace(Qz @ S)), cons)
    prob.solve(solver=cp.CLARABEL)
    if prob.status not in ("optimal", "optimal_inaccurate"):
        return None
    Sv = 0.5 * (S.value + S.value.T)
    K = Y.value @ np.linalg.inv(Sv)
    ev = exact_eval(Ab, Bb, Wt, Qz, K)
    return dict(K=K, S=Sv, P=np.linalg.inv(Sv), J_bound=float(np.trace(Qz @ Sv)),
                J=ev["J"], rho=ev["rho"], uvar=ev["uvar"], Sig=ev["Sig"],
                Ab=Ab, Bb=Bb, Wt=Wt, Qz=Qz, g=np.sqrt(g2))


def brute_force(A, B, Wc, Q, T, tau, K0, static=False, sigma=SIGMA, umax=UMAX):
    """直接对增益做无导数搜索（以精确性能为目标，契约作罚函数），作为“真最优”参照"""
    Ab, Bb, Wt = augmented(A, B, Wc, T, tau)
    Qz = qz_of(Q)
    g = np.exp(-sigma * T)
    n = A.shape[0]

    def unpack(k):
        return (np.hstack([k, [0.0]]) if static else k)[None, :]

    def cost(k):
        ev = exact_eval(Ab, Bb, Wt, Qz, unpack(k))
        if not np.isfinite(ev["J"]):
            return 1e6 + 1e3 * ev["rho"]
        return ev["J"] + 1e4 * max(0, ev["rho"] - g) + 1e2 * max(0, ev["uvar"] - umax ** 2) / umax ** 2

    best = None
    x_init = K0[0, :n] if static else K0[0]
    for s in [1.0, 0.7, 0.4, 0.15, 1.5]:
        r = minimize(cost, s * x_init, method="Nelder-Mead",
                     options=dict(xatol=1e-7, fatol=1e-9, maxiter=6000))
        if best is None or r.fun < best.fun:
            best = r
    ev = exact_eval(Ab, Bb, Wt, Qz, unpack(best.x))
    return ev["J"] if contract_ok(ev, g, umax) else np.inf


# ----------------------------------------------------------------------------
# V1 离散化验证
# ----------------------------------------------------------------------------
def verify_discretization():
    A, B, Wc, Q = servo_plant()
    T, tau = 2.0, 1.3
    K = np.array([[0.8, 0.3, -0.2]])               # 任意增广反馈增益
    Ab, Bb, _ = augmented(A, B, Wc, T, tau)
    Acl = Ab - Bb @ K
    z = np.array([5.0, -1.0, 0.5])
    # 连续时间精细仿真：每个周期内 [0,τ) 保持 u(k-1)，[τ,T) 施加 u(k)
    x, u_prev = z[:2].copy(), z[2]
    zs_pred, zs_sim = [z.copy()], [z.copy()]
    dt = 1e-3
    Ed, Gd = gamma_int(A, B, dt)
    zk = z.copy()
    for _ in range(30):
        u_k = float(-(K @ np.hstack([x, [u_prev]]))[0])
        for _ in range(int(round(tau / dt))):
            x = Ed @ x + (Gd * u_prev).ravel()
        for _ in range(int(round((T - tau) / dt))):
            x = Ed @ x + (Gd * u_k).ravel()
        u_prev = u_k
        zs_sim.append(np.hstack([x, [u_prev]]))
        zk = Acl @ zk
        zs_pred.append(zk.copy())
    err = np.max(np.abs(np.array(zs_sim) - np.array(zs_pred)))
    scale = np.max(np.abs(np.array(zs_sim)))
    _, G0, G1, _ = discretize(A, B, Wc, T, tau)
    _, GT = gamma_int(A, B, T)
    print(f"[V1] 增广离散模型 vs 连续精细仿真（30 拍）最大相对误差 = {err / scale:.2e}")
    print(f"     恒等式 Γ0+Γ1 = Γ(T) 误差 = {np.max(np.abs(G0 + G1 - GT)):.2e}")


# ----------------------------------------------------------------------------
# V2 噪声离散协方差验证
# ----------------------------------------------------------------------------
def verify_noise(n_mc=20000):
    A, B, Wc, Q = servo_plant()
    T = 4.0
    _, _, _, Wd = discretize(A, B, Wc, T, 0.0)
    rng = np.random.default_rng(0)
    steps = 400
    dt = T / steps
    Ed, _ = gamma_int(A, B, dt)
    X = np.zeros((n_mc, 2))
    for _ in range(steps):  # Euler-Maruyama 精细步：增量协方差 Wc*dt
        X = X @ Ed.T + rng.standard_normal((n_mc, 2)) @ np.sqrt(Wc * dt).T
    Wmc = np.cov(X.T)
    rel = np.abs(Wmc - Wd).max() / np.abs(Wd).max()
    print(f"[V2] W_d(T=4ms)  Van Loan 解析 = {Wd.ravel()}  蒙特卡洛({n_mc}) = {Wmc.ravel()}  最大相对偏差 = {rel:.2%}")


# ----------------------------------------------------------------------------
# V3 控制整定 SDP 正确性与次优间隙
# ----------------------------------------------------------------------------
def verify_control_block():
    A, B, Wc, Q = servo_plant()
    worst_bound, worst_rho, worst_cert, worst_gap = -np.inf, -np.inf, -np.inf, -np.inf
    for T in [1.0, 2.0, 4.0]:
        for fr in [0.05, 0.3, 0.5, 0.7, 0.95]:
            tau = fr * T
            d = control_design(A, B, Wc, Q, T, tau)
            Acl = d["Ab"] - d["Bb"] @ d["K"]
            worst_bound = max(worst_bound, -np.linalg.eigvalsh(d["S"] - d["Sig"]).min())
            worst_rho = max(worst_rho, d["rho"] - d["g"])
            cert = Acl.T @ d["P"] @ Acl - d["g"] ** 2 * d["P"]
            worst_cert = max(worst_cert, np.linalg.eigvalsh(0.5 * (cert + cert.T)).max() / np.abs(d["P"]).max())
            Jbf = brute_force(A, B, Wc, Q, T, tau, d["K"])
            worst_gap = max(worst_gap, (d["J"] - Jbf) / Jbf)
    print(f"[V3] a) 协方差上界：max(-λ_min(Σ_bound-Σ_true)) = {worst_bound:.2e}（≤0 即上界成立）")
    print(f"     b) 衰减率契约：max(ρ(A_cl)-γ(T)) = {worst_rho:.2e}（≤0 即成立）")
    print(f"     c) 第4章能量证书：max λ(A^T P* A - γ² P*)/|P*| = {worst_cert:.2e}（≤0 即成立）")
    print(f"     d) SDP 整定增益 vs 直接搜索真最优：最大相对次优间隙 = {worst_gap:.2%}")


# ----------------------------------------------------------------------------
# V4 价值曲线
# ----------------------------------------------------------------------------
def fixed_gain_curve(A, B, Wc, Q, T, taus, tau_design, static=False):
    K = control_design(A, B, Wc, Q, T, tau_design)["K"].copy()
    if static:
        K[:, -1] = 0.0
    out = []
    for tau in taus:
        Ab, Bb, Wt = augmented(A, B, Wc, T, tau)
        ev = exact_eval(Ab, Bb, Wt, qz_of(Q), K)
        out.append(ev["J"] if contract_ok(ev, np.exp(-SIGMA * T)) else np.inf)
    return np.array(out)


def value_surfaces():
    A, B, Wc, Q = servo_plant()
    periods = [1.0, 2.0, 4.0]
    res = {}
    for T in periods:
        taus = np.linspace(0.02, 0.96, 18) * T
        Jr, Js = [], []
        for tau in taus:
            d = control_design(A, B, Wc, Q, T, tau)
            Jr.append(d["J"])
            Js.append(brute_force(A, B, Wc, Q, T, tau, d["K"], static=True))
        Jf = fixed_gain_curve(A, B, Wc, Q, T, taus, 0.0, static=True)
        res[T] = dict(tau=taus, retuned=np.array(Jr), static=np.array(Js), fixed0=Jf)
    # 包络演示：T = 2 ms，固定增益分别在 τ̄ = 0.25T, 0.5T, 0.75T 处整定
    T = 2.0
    taus = np.linspace(0.02, 0.96, 40) * T
    env = dict(tau=taus, retuned=np.array([control_design(A, B, Wc, Q, T, t)["J"] for t in taus]),
               fixed={fr: fixed_gain_curve(A, B, Wc, Q, T, taus, fr * T) for fr in [0.25, 0.5, 0.75]})

    print("[V4] 稳态位置误差标准差 √J (μm)：重整定 K=[K_x,K_u] | 最优静态反馈 K_u=0 | 固定零时延增益")
    fmt = lambda v: f"{np.sqrt(v):6.2f}" if np.isfinite(v) else "  违约"
    for T in periods:
        r = res[T]
        print(f"  T = {T:.0f} ms")
        for k in range(0, len(r["tau"]), 4):
            print(f"    τ={r['tau'][k]:5.2f}ms  {fmt(r['retuned'][k])} | {fmt(r['static'][k])} | {fmt(r['fixed0'][k])}")
    return res, env


def theta_max_bisect(Jfun, T, tol=0.005):
    """二分法求最大可容忍时延 ϑ_max(T)：满足 √J ≤ STD_MAX 的最大 τ（假设 J 关于 τ 单调，已由 V4 数值核对）"""
    feas = lambda tau: np.isfinite(J := Jfun(tau)) and np.sqrt(J) <= STD_MAX
    lo, hi = 0.0, 0.98 * T
    if not feas(1e-3):
        return 0.0
    if feas(hi):
        return hi
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if feas(mid) else (lo, mid)
    return lo


def theta_max_table():
    A, B, Wc, Q = servo_plant()
    rows = {}
    for T in [1.0, 2.0, 4.0]:
        K0 = control_design(A, B, Wc, Q, T, 0.0)["K"].copy()
        K0[:, -1] = 0.0

        def J_fixed(tau):
            Ab, Bb, Wt = augmented(A, B, Wc, T, tau)
            ev = exact_eval(Ab, Bb, Wt, qz_of(Q), K0)
            return ev["J"] if contract_ok(ev, np.exp(-SIGMA * T)) else np.inf

        J_ret = lambda tau: control_design(A, B, Wc, Q, T, tau)["J"]
        J_sta = lambda tau: brute_force(A, B, Wc, Q, T, tau, control_design(A, B, Wc, Q, T, tau)["K"], static=True)
        rows[T] = (theta_max_bisect(J_ret, T), theta_max_bisect(J_sta, T), theta_max_bisect(J_fixed, T))
    print("[V4'] 二分法精确求最大可容忍时延 ϑ_max (ms)：  重整定 | 最优静态反馈 | 固定零时延增益")
    for T, (a, b, c) in rows.items():
        print(f"      T={T:.0f}ms:  {a:5.3f} | {b:5.3f} | {c:5.3f}")
    return rows


# ----------------------------------------------------------------------------
# V5 Korst 无冲突条件
# ----------------------------------------------------------------------------
def verify_korst(trials=20000):
    rng = np.random.default_rng(1)
    Tset = [1000, 2000, 4000, 8000]                 # μs，谐波周期
    mismatch = 0
    for _ in range(trials):
        Ti, Tj = rng.choice(Tset, 2)
        di, dj = rng.integers(5, 60, 2)            # 帧窗口 μs
        oi, oj = rng.integers(0, 3 * Ti), rng.integers(0, 3 * Tj)   # 允许“未折叠”的绝对偏移
        g = np.gcd(Ti, Tj)
        korst = di <= (oj - oi) % g <= g - dj
        H = np.lcm(Ti, Tj)
        busy = np.zeros(H, dtype=int)              # 超周期内（首尾环绕）逐微秒统计占用次数
        for p in range(H // Ti):
            busy[(oi + p * Ti + np.arange(di)) % H] += 1
        for q in range(H // Tj):
            busy[(oj + q * Tj + np.arange(dj)) % H] += 1
        brute = busy.max() <= 1
        mismatch += int(korst != brute)
    print(f"[V5] Korst 条件 vs 超周期暴力枚举：{trials} 组随机实例，不一致 {mismatch} 组")


# ----------------------------------------------------------------------------
# 作图
# ----------------------------------------------------------------------------
def plot_all(res, env, tm_rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["font.sans-serif"] = ["PingFang SC", "Heiti SC", "Arial Unicode MS", "SimHei", "Microsoft YaHei"]
    plt.rcParams["axes.unicode_minus"] = False
    nan = lambda J: np.where(np.isfinite(J), np.sqrt(np.where(np.isfinite(J), J, 1.0)), np.nan)
    colors = {1.0: "#1B365D", 2.0: "#2E8392", 4.0: "#C9822B"}
    fig, axes = plt.subplots(1, 3, figsize=(17, 4.8), dpi=170)

    ax = axes[0]
    for T, r in res.items():
        ax.plot(r["tau"], nan(r["retuned"]), "-o", ms=3, color=colors[T], label=f"T={T:.0f}ms 重整定 K=[K_x,K_u]")
        ax.plot(r["tau"], nan(r["static"]), "--", color=colors[T], label=f"T={T:.0f}ms 最优静态反馈 K_u=0")
        ax.plot(r["tau"], nan(r["fixed0"]), ":", lw=2.4, color=colors[T], label=f"T={T:.0f}ms 固定零时延增益")
    ax.axhline(STD_MAX, color="#B03A2E", lw=1.3)
    ax.text(2.2, STD_MAX - 1.6, "应用确定性红线 3σ ≤ 20 μm", color="#B03A2E", fontsize=9)
    ax.set(xlabel="闭环总时延 τ (ms)", ylabel="稳态位置误差标准差 √J (μm)", ylim=(0, 30),
           title="(a) 控制价值曲线 J*(T, τ)")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=6.8, loc="upper left")

    ax = axes[1]
    ax.plot(env["tau"], nan(env["retuned"]), "-", lw=3, color="#1B365D", label="重整定价值曲线（下包络）")
    for fr, c in zip(env["fixed"], ["#C9822B", "#2E8392", "#8E44AD"]):
        ax.plot(env["tau"], nan(env["fixed"][fr]), "--", lw=1.6, color=c, label=f"固定增益（按 τ̄={fr:.2f}T 整定）")
        ax.axvline(fr * 2.0, color=c, lw=0.8, alpha=0.5)
    ax.axhline(STD_MAX, color="#B03A2E", lw=1.3)
    ax.set(xlabel="闭环总时延 τ (ms)", ylabel="√J (μm)", ylim=(0, 25),
           title="(b) T=2ms：固定增益只在整定点附近有效（偏大偏小都会失配）")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")

    ax = axes[2]
    keys = [("retuned", "重整定 K=[K_x,K_u]"), ("static", "最优静态反馈 K_u=0"), ("fixed0", "固定零时延增益")]
    x = np.arange(len(res))
    tm = {k: [tm_rows[T][i] for T in res] for i, (k, _) in enumerate(keys)}
    for i, (k, lab) in enumerate(keys):
        bars = ax.bar(x + (i - 1) * 0.26, tm[k], 0.26, label=lab, color=["#1B365D", "#2E8392", "#C9822B"][i])
        ax.bar_label(bars, fmt="%.2f", fontsize=7, padding=1)
    ax.set_xticks(x, [f"T={T:.0f}ms" for T in res])
    ax.set(ylabel="满足契约的最大可容忍时延 θ_max (ms)", title="(c) 应用确定性可行时延域")
    ax.grid(alpha=0.3, axis="y")
    ax.legend(fontsize=8)
    fig.tight_layout()
    out = os.path.join(ROOT, "figures", "point1_step2_value_surface.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, bbox_inches="tight")
    print(f"[图] 已保存 {out}")
    print("     最大可容忍时延 ϑ_max (ms)：", {lab: [round(v, 2) for v in tm[k]] for k, lab in keys})


if __name__ == "__main__":
    verify_discretization()
    verify_noise()
    verify_control_block()
    res, env = value_surfaces()
    tm_rows = theta_max_table()
    verify_korst()
    plot_all(res, env, tm_rows)
