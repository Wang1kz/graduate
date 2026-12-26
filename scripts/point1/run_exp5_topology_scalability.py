# -*- coding: utf-8 -*-
"""
Point 1 (IEEE Journal Extension) · Exp 5: Multi-Switch Topology Scalability & S=17 Closed-Loop Verification
===========================================================================================================
Stage: M5 — Effect Validation and Evaluation Design (Standalone IEEE Double-Column Paper Hardening)

Purpose:
  1. Parameterized IEC/IEEE 60802 multi-zone hierarchical industrial workshop topologies with
     S in {5, 9, 13, 17} TSN switches (18 -> 34 -> 50 -> 66 directed full-duplex links;
     loop round-trip path lengths spanning 6 to 14 hops).
  2. Fair 5-scheme comparison (B1_Serial, B2_NetComp, B3_CommCtrl, B4_NoKu, Proposed_3D) at fixed
     heterogeneous workload N = 12 loops (4 SERVO_FAST + 4 ROBOT_MED + 4 GUIDE_SLOW) and
     F_max = 2.85 cores, omega_tt = 0.30, enforcing:
       - Strict independent warm-start isolation (runtime-patched assertion blocking external baseline calls),
       - Strict SDP positive-definite exponential-decay certificate check (_valid_certificate),
       - End-to-end @_timed wall-clock timing,
       - Full GCL geometric zero-overlap verification across all directed links.
  3. Packet-level IEEE 802.1Qbv + 10 us continuous-time stochastic servo closed-loop verification
     on the largest topology (S = 17 switches, 66 directed links) across 10 independent random seeds
     (2026..2035) with 500-1500 B Poisson best-effort background traffic injected on every link.

Asset Boundary Guarantee:
  - Does NOT write to or modify `figures/point1/` or `docs/point1/`.
  - All outputs are isolated under `papers/point1_ieee/data/` and `papers/point1_ieee/evidence/scalability.log`.
"""
from concurrent.futures import ProcessPoolExecutor
import csv
import datetime as dt
import hashlib
from importlib.metadata import version
import os
import platform
import sys
import time
from typing import Dict, List, Tuple
from unittest.mock import patch

import numpy as np

from . import admm_solver
from .admm_solver import (
    ScheduleResult,
    solve_b1_serial,
    solve_b2_net_comp,
    solve_b3_comm_ctrl,
    solve_consensus_admm,
)
from .cnc_misocp import verify_gcl_zero_overlap
from .control_cuc import augmented_matrices, load_or_build_cuc_library
from .scenario import (
    PLANT_CLASSES,
    LinkSpec,
    LoopSpec,
    WorkshopScenario,
    build_scenario,
)
from .tsn_sim import ClosedLoopTSNSimulator


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IEEE_DIR = os.path.join(ROOT_DIR, "papers", "point1_ieee")
DATA_DIR = os.path.join(IEEE_DIR, "data")
EVIDENCE_DIR = os.path.join(IEEE_DIR, "evidence")
LOG_PATH = os.path.join(EVIDENCE_DIR, "scalability.log")
CUC_CACHE_PATH = os.path.join(DATA_DIR, "cuc_tables_cache_v1.pkl")

SWITCH_SCALES: Tuple[int, ...] = (5, 9, 13, 17)
N_LOOPS_FIXED: int = 12
F_MAX_CORES_FIXED: float = 3.40
OMEGA_TT_FIXED: float = 0.30
DELTA_GUARD_MS_FIXED: float = 0.035
SIM_SEEDS: Tuple[int, ...] = tuple(range(2026, 2036))
ZONE_CELL_ROLES: Tuple[str, ...] = ("C4", "C1", "C2", "C3")

# Identical deterministic 16-entry heterogeneous loop template from scenario.py
TEMPLATE_ORDER: List[Tuple[str, str]] = [
    ("C4", "SERVO_FAST"),
    ("C1", "ROBOT_MED"),
    ("C2", "GUIDE_SLOW"),
    ("C1", "SERVO_FAST"),
    ("C3", "GUIDE_SLOW"),
    ("C2", "ROBOT_MED"),
    ("C4", "SERVO_FAST"),
    ("C3", "ROBOT_MED"),
    ("C1", "GUIDE_SLOW"),
    ("C2", "SERVO_FAST"),
    ("C4", "ROBOT_MED"),
    ("C3", "GUIDE_SLOW"),
    ("C1", "SERVO_FAST"),
    ("C2", "ROBOT_MED"),
    ("C4", "GUIDE_SLOW"),
    ("C3", "ROBOT_MED"),
]


class _TeeStream:
    """Mirror stdout to both console and scalability.log without shell pipes."""
    def __init__(self, console, log_fp):
        self.console = console
        self.log_fp = log_fp

    def write(self, msg: str):
        self.console.write(msg)
        self.log_fp.write(msg)

    def flush(self):
        self.console.flush()
        self.log_fp.flush()


def _write_csv(path: str, fieldnames: List[str], rows: List[dict]):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class ScalableWorkshopScenario(WorkshopScenario):
    """
    Multi-tier IEC/IEEE 60802 workshop scenario with pipeline-aligned non-TT gate phasing.
    Every directed link strictly preserves the exact 70% protected BE window (w_BE = 0.350 ms per
    T_BE = 0.500 ms, i.e., omega_TT = 30%), while shifting the periodic window phase by 35 us per
    aggregation tier (Tier 0: Z1/Core, Tier 1: Z2, Tier 2: Z3/Z4) to match multi-hop wire flight time.
    For Tier 0 (S=5 baseline), phases reduce identically to 0.150 ms (uplink) and 0.000 ms (downlink).
    """
    tier_stagger_ms: float = 0.035

    @staticmethod
    def _node_tier(node: str) -> int:
        if node.startswith("Z2_") or node.startswith("SW_Z2_"):
            return 1
        if node.startswith(("Z3_", "SW_Z3_", "Z4_", "SW_Z4_")):
            return 2
        return 0

    def be_offset_ms(self, link_id: str) -> float:
        lk = self.links[link_id]
        if lk.is_uplink_dir:
            tier = self._node_tier(lk.src)
            return round(0.150 - tier * self.tier_stagger_ms, 6)
        tier = self._node_tier(lk.dst)
        return round(0.000 + tier * self.tier_stagger_ms, 6)


def build_scalable_topology(n_switches: int) -> Tuple[Dict[str, LinkSpec], Dict[str, Tuple[str, ...]]]:
    """
    Construct parameterized IEC/IEEE 60802 multi-zone hierarchical workshop topology for
    S in {5, 9, 13, 17} switches (S = 1 + 4 * Z, where Z in {1, 2, 3, 4} production zones):
      - Machine-room core switch `SW_CORE` <-> `EDGE` server (1 Gbps full-duplex trunk).
      - Each zone z in {1..Z} comprises 4 TSN switches (1 zone aggregation switch `SW_Z{z}_AGG`
        + 3 workcell access switches `SW_Z{z}_A1`, `SW_Z{z}_A2`, `SW_Z{z}_A3`, with cascaded
        branch `A3 -> A1 -> AGG`, direct branches `A1 -> AGG`, `A2 -> AGG`, and near cell `C4 -> AGG`)
        and 4 workcells (`Z{z}_C1..Z{z}_C4`) over 100 Mbps industrial Ethernet links.
      - Inter-zone hierarchical aggregation backbone:
          * Zone 1 (Tier-1 near hall) : `SW_Z1_AGG <-> SW_CORE` (RT 6, 8, 8, 10 hops)
          * Zone 2 (Tier-2 mid hall)  : `SW_Z2_AGG <-> SW_Z1_AGG` (RT 8, 10, 10, 12 hops)
          * Zone 3 (Tier-3 far bay A) : `SW_Z3_AGG <-> SW_Z2_AGG` (RT 10, 12, 12, 14 hops)
          * Zone 4 (Tier-3 far bay B) : `SW_Z4_AGG <-> SW_Z2_AGG` (RT 10, 12, 12, 14 hops)
      - Directed links: 18 (S=5), 34 (S=9), 50 (S=13), 66 (S=17).
    """
    if n_switches not in SWITCH_SCALES:
        raise ValueError(f"n_switches must be in {SWITCH_SCALES}, got {n_switches}")
    n_zones = (n_switches - 1) // 4

    links: Dict[str, LinkSpec] = {}

    def add_duplex(n1: str, n2: str, rate_mbps: float):
        if rate_mbps >= 1000.0:
            d_prop, d_sw, d_gb = 0.0005, 0.0025, 0.0080
        else:
            d_prop, d_sw, d_gb = 0.0005, 0.0035, 0.0016
        up_id = f"{n1}->{n2}"
        dn_id = f"{n2}->{n1}"
        links[up_id] = LinkSpec(up_id, n1, n2, rate_mbps, d_prop, d_sw, d_gb, is_uplink_dir=True)
        links[dn_id] = LinkSpec(dn_id, n2, n1, rate_mbps, d_prop, d_sw, d_gb, is_uplink_dir=False)

    # Core-to-Edge 1 Gbps trunk
    add_duplex("SW_CORE", "EDGE", 1000.0)

    # Zone upstream aggregation chain (zone_agg -> ... -> SW_CORE -> EDGE)
    upstream_parent = {
        1: "SW_CORE",
        2: "SW_Z1_AGG",
        3: "SW_Z2_AGG",
        4: "SW_Z2_AGG",
    }

    path_nodes: Dict[str, Tuple[str, ...]] = {}
    for z in range(1, n_zones + 1):
        agg = f"SW_Z{z}_AGG"
        a1 = f"SW_Z{z}_A1"
        a2 = f"SW_Z{z}_A2"
        a3 = f"SW_Z{z}_A3"
        c1, c2, c3, c4 = f"Z{z}_C1", f"Z{z}_C2", f"Z{z}_C3", f"Z{z}_C4"

        # Workcell access links (100 Mbps)
        add_duplex(c1, a1, 100.0)
        add_duplex(c2, a2, 100.0)
        add_duplex(c3, a3, 100.0)
        add_duplex(c4, agg, 100.0)
        # Intra-zone switch links (100 Mbps)
        add_duplex(a3, a1, 100.0)
        add_duplex(a1, agg, 100.0)
        add_duplex(a2, agg, 100.0)
        # Inter-zone / core trunk link (100 Mbps)
        add_duplex(agg, upstream_parent[z], 100.0)

        # Trace deterministic shortest uplink node sequence from agg to EDGE
        backbone: List[str] = [agg]
        cur = agg
        while cur != "SW_CORE":
            z_cur = int(cur.split("_")[1][1:])
            cur = upstream_parent[z_cur]
            backbone.append(cur)
        backbone.append("EDGE")

        path_nodes[c1] = (c1, a1, *backbone)
        path_nodes[c2] = (c2, a2, *backbone)
        path_nodes[c3] = (c3, a3, a1, *backbone)
        path_nodes[c4] = (c4, *backbone)

    return links, path_nodes


def build_scalable_scenario(
    n_switches: int,
    n_loops: int = N_LOOPS_FIXED,
    f_max_cores: float = F_MAX_CORES_FIXED,
    omega_tt: float = OMEGA_TT_FIXED,
) -> WorkshopScenario:
    """
    Build deterministic multi-switch scenario:
      - For S = 5: delegates directly to `build_scenario` so link/workcell IDs are 100% identical
        to the 5-switch baseline benchmark.
      - For S in {9, 13, 17}: preserves the exact same N-loop heterogeneous plant sequence from
        `TEMPLATE_ORDER` and maps the k-th instance of each plant class monotonically across zones
        via `z = 1 + (k * Z) // n_per_class` while preserving its within-zone cell role (C1..C4).
    """
    if n_switches == 5:
        scen5 = build_scenario(n_loops=n_loops, f_max_cores=f_max_cores, omega_tt=omega_tt)
        scen5.delta_guard_ms = DELTA_GUARD_MS_FIXED
        return scen5

    links, path_nodes = build_scalable_topology(n_switches)
    n_zones = (n_switches - 1) // 4

    # Count total instances per plant class in the N-loop prefix for uniform monotonic zone spread
    class_totals: Dict[str, int] = {}
    for idx in range(n_loops):
        _, pkey = TEMPLATE_ORDER[idx % len(TEMPLATE_ORDER)]
        class_totals[pkey] = class_totals.get(pkey, 0) + 1

    class_seen: Dict[str, int] = {k: 0 for k in class_totals}
    loops: List[LoopSpec] = []
    for idx in range(n_loops):
        _, pkey = TEMPLATE_ORDER[idx % len(TEMPLATE_ORDER)]
        k_cls = class_seen[pkey]
        class_seen[pkey] += 1
        n_cls = max(class_totals[pkey], 1)
        zone_id = min(n_zones, 1 + (k_cls * n_zones) // n_cls)
        cell_role = ZONE_CELL_ROLES[k_cls % len(ZONE_CELL_ROLES)]
        workcell = f"Z{zone_id}_{cell_role}"
        nodes = path_nodes[workcell]
        up_lks = tuple(f"{nodes[h]}->{nodes[h + 1]}" for h in range(len(nodes) - 1))
        dn_lks = tuple(f"{nodes[h]}->{nodes[h - 1]}" for h in range(len(nodes) - 1, 0, -1))
        plant = PLANT_CLASSES[pkey]
        loops.append(LoopSpec(
            loop_id=idx,
            name=f"L{idx + 1:02d}_{pkey.split('_')[0]}_{workcell}",
            workcell=workcell,
            plant=plant,
            up_links=up_lks,
            dn_links=dn_lks,
        ))

    return ScalableWorkshopScenario(
        name=f"BUPT_TSN_{n_switches}SW_{n_loops}Loops",
        periods_ms=(1.0, 2.0, 4.0),
        links=links,
        loops=loops,
        f_max_cores=f_max_cores,
        omega_tt=omega_tt,
        delta_guard_ms=DELTA_GUARD_MS_FIXED,
    )


def _max_link_tt_utilization(scen: WorkshopScenario, res: ScheduleResult) -> Tuple[float, str]:
    """Compute maximum TT gate duty cycle (%) across all directed links in the topology."""
    if (not res.feasible) or res.gcl_by_link is None:
        return 0.0, ""
    best_pct = -1.0
    best_lid = ""
    for lid, wins in res.gcl_by_link.items():
        tt_dur = sum((ed - st) for (st, ed, tag, _) in wins if tag != "BE_WIN")
        pct = float(tt_dur / scen.hyperperiod_ms * 100.0)
        if pct > best_pct:
            best_pct = pct
            best_lid = lid
    return best_pct, best_lid


def _verify_schedule_and_certificates(
    scen: WorkshopScenario,
    res: ScheduleResult,
    require_p_star: bool,
) -> Tuple[bool, bool, List[dict]]:
    """
    Independently verify GCL zero-overlap across all directed links, CPU/cone feasibility,
    and positive-definite Lyapunov exponential-decay certificates P_i^* (when require_p_star=True).
    """
    if (not res.feasible) or res.gcl_by_link is None:
        return False, False, []

    gcl_clean, max_ov, ov_msg = verify_gcl_zero_overlap(res.gcl_by_link)
    if not gcl_clean:
        raise RuntimeError(f"GCL overlap detected in {res.method} on {scen.name}: {ov_msg} ({max_ov})")

    if float(np.sum(res.f_cores)) > scen.f_max_cores + 1e-5:
        raise RuntimeError(f"CPU pool exceeded in {res.method}: {np.sum(res.f_cores)} > {scen.f_max_cores}")

    for i, lp in enumerate(scen.loops):
        if float(res.f_cores[i] * res.tc_ms[i]) < lp.plant.wcet_ms_core - 1e-5:
            raise RuntimeError(f"Rotated SOC violation on loop {i} in {res.method}")

    if not require_p_star:
        return True, False, []

    if res.P_star_list is None or len(res.P_star_list) != len(scen.loops):
        raise RuntimeError(f"Missing P_star_list on {res.method} ({scen.name})")

    cert_rows: List[dict] = []
    for i, lp in enumerate(scen.loops):
        Ti = float(res.T_ms[i])
        tau_i = float(res.tau_ms[i])
        P = res.P_star_list[i]
        Ki = res.K_list[i]
        A, B, Wc, _ = lp.plant.matrices()
        Ab, Bb, _ = augmented_matrices(A, B, Wc, Ti, tau_i)
        Acl = Ab - Bb @ Ki
        g_stab = float(np.exp(-lp.plant.chi_per_ms * Ti))
        defect = Acl.T @ P @ Acl - (g_stab ** 2) * P
        defect_sym = 0.5 * (defect + defect.T)
        p_min_eig = float(np.linalg.eigvalsh(0.5 * (P + P.T)).min())
        def_max_eig = float(np.linalg.eigvalsh(defect_sym).max())
        tol_bound = 1e-7 * max(1.0, float(np.abs(P).max()))
        j_ok = float(res.J_exact[i]) <= lp.plant.gamma_app * (1.0 + 1e-6)
        valid = bool(np.isfinite(P).all() and p_min_eig > 0.0 and def_max_eig <= tol_bound and j_ok)
        if not valid:
            raise RuntimeError(
                f"Invalid SDP certificate on {scen.name} loop {i}: "
                f"p_min_eig={p_min_eig}, def_max_eig={def_max_eig} (bound {tol_bound}), j_ok={j_ok}"
            )
        cert_rows.append(dict(
            loop_id=i + 1,
            loop_name=lp.name,
            workcell=lp.workcell,
            plant_class=lp.plant.class_id,
            rt_hops=lp.n_hops_total,
            T_ms=Ti,
            f_cores=round(float(res.f_cores[i]), 5),
            tc_ms=round(float(res.tc_ms[i]), 5),
            tau_ms=round(tau_i, 5),
            sigma3_theory_um=round(float(res.sigma3_um[i]), 4),
            tol_3sigma_um=float(lp.plant.tol_3sigma_um),
            tol_ratio_pct=round(float(res.sigma3_um[i] / lp.plant.tol_3sigma_um * 100.0), 3),
            P_min_eig=p_min_eig,
            lyap_defect_max_eig=def_max_eig,
            cert_valid=1,
        ))
    return True, True, cert_rows


def _simulate_s17_seed(job: Tuple[WorkshopScenario, ScheduleResult, int]) -> dict:
    """Worker for independent packet-level 802.1Qbv + 10 us physical closed-loop seed check on S=17."""
    scen, sched, seed = job
    rep = ClosedLoopTSNSimulator(
        scen=scen,
        sched=sched,
        sim_duration_ms=3200.0,
        dt_plant_ms=0.010,
        enable_noise=True,
        enable_be_traffic=True,
        be_interarrival_ms=0.35,
        guard_band_enabled=True,
        comp_jitter_low_ratio=0.55,
        seed=seed,
    ).run()

    metrics = rep.loop_metrics
    if len(metrics) != len(scen.loops) or any(m.completed_cycles == 0 for m in metrics):
        raise RuntimeError(f"Incomplete S=17 closed-loop simulation for seed={seed}")

    ratios = np.array([100.0 * m.sigma3_empirical_um / m.tol_3sigma_um for m in metrics], dtype=float)
    sampled_ratios = np.array([100.0 * m.sigma3_sampled_um / m.tol_3sigma_um for m in metrics], dtype=float)
    u_ratios = np.array([100.0 * m.u_rms_mm_s / m.umax_mm_s for m in metrics], dtype=float)

    row = dict(
        n_switches=17,
        n_directed_links=len(scen.links),
        n_loops=len(scen.loops),
        method="Proposed_3D",
        seed=seed,
        all_aod_satisfied=int(rep.all_aod_satisfied),
        total_tt_packets=rep.total_tt_packets_delivered,
        total_be_packets=rep.total_be_packets_delivered,
        total_guard_band_blocks=rep.total_guard_band_blocks,
        max_tt_jitter_us=rep.max_tt_jitter_us,
        max_tau_plan_err_us=rep.max_tau_plan_err_us,
    )
    for label, cls in (
        ("servo", "SERVO_FAST"),
        ("robot", "ROBOT_MED"),
        ("guide", "GUIDE_SLOW"),
    ):
        mask = np.array([lp.plant.class_id == cls for lp in scen.loops], dtype=bool)
        grp = ratios[mask]
        row[f"{label}_mean_pct"] = float(np.mean(grp))
        row[f"{label}_max_pct"] = float(np.max(grp))

    row["sampled_mean_pct"] = float(np.mean(sampled_ratios))
    row["sampled_worst_pct"] = float(np.max(sampled_ratios))
    row["overall_mean_pct"] = float(np.mean(ratios))
    row["overall_worst_pct"] = float(np.max(ratios))
    row["max_u_rms_pct"] = float(np.max(u_ratios))
    for i, r_pct in enumerate(ratios):
        row[f"L{i + 1:02d}_pct"] = float(r_pct)
    return row


def run_all():
    os.makedirs(DATA_DIR, exist_ok=True)
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    t_wall_start = time.perf_counter()

    with open(LOG_PATH, "w", encoding="utf-8") as log_fp:
        orig_stdout = sys.stdout
        sys.stdout = _TeeStream(orig_stdout, log_fp)
        try:
            print("=" * 96)
            print("Point 1 IEEE Journal Extension · Exp 5 Multi-Switch Topology Scalability (S in {5, 9, 13, 17})")
            print("=" * 96)
            print(f"Timestamp        : {dt.datetime.now().astimezone().isoformat(timespec='seconds')}")
            print(f"Platform         : {platform.platform()} | Python {sys.version.split()[0]}")
            for pkg in ("numpy", "scipy", "cvxpy", "clarabel", "highspy"):
                try:
                    print(f"Package          : {pkg} == {version(pkg)}")
                except Exception:
                    print(f"Package          : {pkg} == (unavailable)")
            print(
                f"Fixed Workload   : N = {N_LOOPS_FIXED} heterogeneous loops "
                f"(4 SERVO_FAST + 4 ROBOT_MED + 4 GUIDE_SLOW), "
                f"F_max = {F_MAX_CORES_FIXED:.2f} cores, omega_TT = {OMEGA_TT_FIXED * 100:.0f}%"
            )
            print("-" * 96, flush=True)

            # Build or load CUC lookup library inside papers/point1_ieee/data/ (never touching figures/point1/)
            ref_scen = build_scalable_scenario(5)
            cuc_lib = load_or_build_cuc_library(ref_scen, cache_path=CUC_CACHE_PATH)

            scalability_rows: List[dict] = []
            admm_trace_rows: List[dict] = []
            s17_scen: WorkshopScenario = None
            s17_proposed: ScheduleResult = None
            s17_cert_rows: List[dict] = []

            eps_tau_ms = 1e-3
            admm_max_iters = 22
            cnc_t_limit = 8.5

            for n_sw in SWITCH_SCALES:
                scen = build_scalable_scenario(
                    n_switches=n_sw,
                    n_loops=N_LOOPS_FIXED,
                    f_max_cores=F_MAX_CORES_FIXED,
                    omega_tt=OMEGA_TT_FIXED,
                )
                n_zones = (n_sw - 1) // 4
                n_links = len(scen.links)
                rt_hops = np.array([lp.n_hops_total for lp in scen.loops], dtype=int)
                servo_hops = [lp.n_hops_total for lp in scen.loops if lp.plant.class_id == "SERVO_FAST"]
                robot_hops = [lp.n_hops_total for lp in scen.loops if lp.plant.class_id == "ROBOT_MED"]
                guide_hops = [lp.n_hops_total for lp in scen.loops if lp.plant.class_id == "GUIDE_SLOW"]

                print(
                    f"\n[Topology S={n_sw:2d} switches | Z={n_zones} zones | |E|={n_links:2d} directed links] "
                    f"RT hops min/mean/max = {int(rt_hops.min())}/{float(rt_hops.mean()):.2f}/{int(rt_hops.max())} "
                    f"(SERVO={servo_hops}, ROBOT={robot_hops}, GUIDE={guide_hops})",
                    flush=True,
                )

                # Run 5 schemes strictly serially for clean @_timed end-to-end wall-clock measurements.
                # Runtime assertions block any external baseline call inside B4_NoKu and Proposed_3D.
                r_b1 = solve_b1_serial(scen, cuc_lib=cuc_lib, time_limit_s=10.0)
                r_b2 = solve_b2_net_comp(scen, cuc_lib=cuc_lib, time_limit_s=12.0)
                r_b3 = solve_b3_comm_ctrl(scen, cuc_lib=cuc_lib, max_iters=10)

                with patch.object(admm_solver, "solve_b1_serial", side_effect=AssertionError("B1 call forbidden")), \
                        patch.object(admm_solver, "solve_b2_net_comp", side_effect=AssertionError("B2 call forbidden")), \
                        patch.object(admm_solver, "solve_b3_comm_ctrl", side_effect=AssertionError("B3 call forbidden")):
                    r_b4 = solve_consensus_admm(
                        scen,
                        cuc_lib=cuc_lib,
                        mode="no_ku",
                        max_iters=admm_max_iters,
                        eps_tau_ms=eps_tau_ms,
                        cnc_time_limit_s=cnc_t_limit,
                    )
                    r_pr = solve_consensus_admm(
                        scen,
                        cuc_lib=cuc_lib,
                        mode="full",
                        max_iters=admm_max_iters,
                        eps_tau_ms=eps_tau_ms,
                        cnc_time_limit_s=cnc_t_limit,
                    )

                scheme_results = [
                    ("B1_Serial", r_b1, False),
                    ("B2_NetComp", r_b2, False),
                    ("B3_CommCtrl", r_b3, True),
                    ("B4_NoKu", r_b4, False),
                    ("Proposed_3D", r_pr, True),
                ]

                for skey, res, need_p_star in scheme_results:
                    hist = res.admm_history or []
                    last_feas = next((h for h in reversed(hist) if h.get("feasible")), None)
                    converged = (
                        len(hist) >= 2
                        and all(
                            h.get("feasible")
                            and h.get("res_tau_ms", np.inf) <= eps_tau_ms
                            and h.get("res_b_mismatch", 1) == 0
                            for h in hist[-2:]
                        )
                    )

                    for h in hist:
                        admm_trace_rows.append(dict(
                            n_switches=n_sw,
                            n_directed_links=n_links,
                            method=skey,
                            iter=h["iter"],
                            feasible=int(h["feasible"]),
                            status=h.get("status", ""),
                            cand_obj=h.get("cand_obj", ""),
                            incumbent_obj=h.get("incumbent_obj", ""),
                            res_tau_us=round(1000.0 * float(h["res_tau_ms"]), 6) if "res_tau_ms" in h else "",
                            res_b_mismatch=h.get("res_b_mismatch", ""),
                            cnc_time_s=round(float(h.get("cnc_time_s", 0.0)), 4) if "cnc_time_s" in h else "",
                        ))

                    if res.feasible:
                        gcl_ok, cert_ok, cert_rows = _verify_schedule_and_certificates(
                            scen, res, require_p_star=need_p_star
                        )
                        tol_pcts = np.array([
                            float(res.sigma3_um[i]) / float(scen.loops[i].plant.tol_3sigma_um) * 100.0
                            for i in range(len(scen.loops))
                        ], dtype=float)
                        max_tt_pct, bn_lid = _max_link_tt_utilization(scen, res)
                        t_arr = res.T_ms
                        row = dict(
                            n_switches=n_sw,
                            n_zones=n_zones,
                            n_directed_links=n_links,
                            n_loops=N_LOOPS_FIXED,
                            f_max_cores=F_MAX_CORES_FIXED,
                            min_rt_hops=int(rt_hops.min()),
                            mean_rt_hops=round(float(rt_hops.mean()), 2),
                            max_rt_hops=int(rt_hops.max()),
                            method=skey,
                            feasible=1,
                            obj_total=round(float(res.obj_total), 5),
                            obj_ctrl=round(float(res.obj_ctrl), 5),
                            obj_cpu=round(float(res.obj_cpu), 5),
                            obj_net=round(float(res.obj_net), 5),
                            mean_tol_pct=round(float(np.mean(tol_pcts)), 2),
                            worst_tol_pct=round(float(np.max(tol_pcts)), 2),
                            cpu_used_cores=round(float(np.sum(res.f_cores)), 4),
                            cpu_util_pct=round(float(np.sum(res.f_cores) / scen.f_max_cores * 100.0), 2),
                            max_link_tt_util_pct=round(max_tt_pct, 2),
                            bottleneck_link=bn_lid,
                            n_T1=int(np.sum(np.isclose(t_arr, 1.0))),
                            n_T2=int(np.sum(np.isclose(t_arr, 2.0))),
                            n_T4=int(np.sum(np.isclose(t_arr, 4.0))),
                            admm_iters=len(hist) if hist else "",
                            final_res_tau_us=round(1000.0 * float(last_feas["res_tau_ms"]), 4) if last_feas else "",
                            final_res_b=int(last_feas["res_b_mismatch"]) if last_feas else "",
                            converged=int(converged) if hist else "",
                            cert_all_valid=int(cert_ok),
                            gcl_zero_overlap=int(gcl_ok),
                            solve_time_s=round(float(res.solve_time_s), 3),
                            note=res.note,
                        )
                        print(
                            f"  {skey:12s} | FEASIBLE=1 | J={res.obj_total:.5f} (J_ctrl={res.obj_ctrl:.5f}) | "
                            f"worst_tol={np.max(tol_pcts):.2f}% | CPU={np.sum(res.f_cores):.3f}/{scen.f_max_cores:.2f} | "
                            f"max_TT={max_tt_pct:.2f}% ({bn_lid}) | T(1/2/4)=({row['n_T1']},{row['n_T2']},{row['n_T4']}) | "
                            f"iters={row['admm_iters']} res_tau={row['final_res_tau_us']}us res_b={row['final_res_b']} | "
                            f"cert={row['cert_all_valid']} | time={res.solve_time_s:.3f}s | {res.note}",
                            flush=True,
                        )
                        if n_sw == 17 and skey == "Proposed_3D":
                            s17_scen = scen
                            s17_proposed = res
                            s17_cert_rows = cert_rows
                    else:
                        row = dict(
                            n_switches=n_sw,
                            n_zones=n_zones,
                            n_directed_links=n_links,
                            n_loops=N_LOOPS_FIXED,
                            f_max_cores=F_MAX_CORES_FIXED,
                            min_rt_hops=int(rt_hops.min()),
                            mean_rt_hops=round(float(rt_hops.mean()), 2),
                            max_rt_hops=int(rt_hops.max()),
                            method=skey,
                            feasible=0,
                            obj_total="",
                            obj_ctrl="",
                            obj_cpu="",
                            obj_net="",
                            mean_tol_pct="",
                            worst_tol_pct="",
                            cpu_used_cores="",
                            cpu_util_pct="",
                            max_link_tt_util_pct="",
                            bottleneck_link="",
                            n_T1="",
                            n_T2="",
                            n_T4="",
                            admm_iters=len(hist) if hist else "",
                            final_res_tau_us="",
                            final_res_b="",
                            converged=0 if hist else "",
                            cert_all_valid=0,
                            gcl_zero_overlap=0,
                            solve_time_s=round(float(res.solve_time_s), 3),
                            note=res.note,
                        )
                        print(
                            f"  {skey:12s} | FEASIBLE=0 | time={res.solve_time_s:.3f}s | reason: {res.note}",
                            flush=True,
                        )
                    scalability_rows.append(row)

            scalability_csv = os.path.join(DATA_DIR, "exp5_topology_scalability.csv")
            _write_csv(scalability_csv, list(scalability_rows[0].keys()), scalability_rows)

            trace_csv = os.path.join(DATA_DIR, "exp5_admm_trace.csv")
            if admm_trace_rows:
                _write_csv(trace_csv, list(admm_trace_rows[0].keys()), admm_trace_rows)

            if s17_scen is None or s17_proposed is None or not s17_proposed.feasible:
                raise RuntimeError("Proposed_3D failed on S=17; cannot run S=17 closed-loop verification!")

            cert_csv = os.path.join(DATA_DIR, "exp5_S17_certificates.csv")
            _write_csv(cert_csv, list(s17_cert_rows[0].keys()), s17_cert_rows)

            # Part B: Largest topology (S=17, 66 directed links) packet-level 802.1Qbv + 10 us continuous servo check
            print("\n" + "=" * 96)
            print(
                f"[S=17 Closed-Loop Verification] 66 directed links, {len(SIM_SEEDS)} independent seeds "
                f"({SIM_SEEDS[0]}..{SIM_SEEDS[-1]}), 3200 ms duration, dt=10 us, 500-1500 B BE traffic on all links"
            )
            print("=" * 96, flush=True)

            jobs = [(s17_scen, s17_proposed, seed) for seed in SIM_SEEDS]
            with ProcessPoolExecutor(max_workers=min(5, len(SIM_SEEDS))) as pool:
                seed_rows = list(pool.map(_simulate_s17_seed, jobs))

            for sr in seed_rows:
                print(
                    f"  seed={sr['seed']} | AoD_ok={sr['all_aod_satisfied']} | "
                    f"TT_pkts={sr['total_tt_packets']} BE_pkts={sr['total_be_packets']} "
                    f"GB_blocks={sr['total_guard_band_blocks']} | "
                    f"max_jitter={sr['max_tt_jitter_us']:.6e} us | "
                    f"worst_3sigma_tol={sr['overall_worst_pct']:.2f}% (mean={sr['overall_mean_pct']:.2f}%)",
                    flush=True,
                )

            seeds_csv = os.path.join(DATA_DIR, "exp5_closed_loop_S17_seeds.csv")
            _write_csv(seeds_csv, list(seed_rows[0].keys()), seed_rows)

            # Aggregate mean +/- sample standard deviation (ddof=1) across 10 independent random seeds
            summary_cols = [
                "max_tt_jitter_us",
                "max_tau_plan_err_us",
                "servo_mean_pct",
                "servo_max_pct",
                "robot_mean_pct",
                "robot_max_pct",
                "guide_mean_pct",
                "guide_max_pct",
                "sampled_mean_pct",
                "sampled_worst_pct",
                "overall_mean_pct",
                "overall_worst_pct",
                "max_u_rms_pct",
                "total_tt_packets",
                "total_be_packets",
                "total_guard_band_blocks",
            ]
            sum_row = dict(
                n_switches=17,
                n_directed_links=len(s17_scen.links),
                n_loops=len(s17_scen.loops),
                method="Proposed_3D",
                n_seeds=len(seed_rows),
                all_seeds_aod_satisfied=int(all(r["all_aod_satisfied"] == 1 for r in seed_rows)),
            )
            for col in summary_cols:
                vals = np.array([float(r[col]) for r in seed_rows], dtype=float)
                sum_row[f"{col}_mean"] = round(float(np.mean(vals)), 6)
                sum_row[f"{col}_sd"] = round(float(np.std(vals, ddof=1)), 6)

            summary_csv = os.path.join(DATA_DIR, "exp5_closed_loop_S17_summary.csv")
            _write_csv(summary_csv, list(sum_row.keys()), [sum_row])

            print("-" * 96)
            print(
                f"[S=17 10-Seed Summary (mean +/- sample SD, ddof=1)] "
                f"AoD_pass={sum_row['all_seeds_aod_satisfied']} ({len(seed_rows)}/{len(seed_rows)} seeds) | "
                f"max_TT_jitter = {sum_row['max_tt_jitter_us_mean']:.3e} +/- {sum_row['max_tt_jitter_us_sd']:.3e} us | "
                f"overall_worst_tol = {sum_row['overall_worst_pct_mean']:.2f}% +/- {sum_row['overall_worst_pct_sd']:.2f}% | "
                f"overall_mean_tol = {sum_row['overall_mean_pct_mean']:.2f}% +/- {sum_row['overall_mean_pct_sd']:.2f}% | "
                f"SERVO_max = {sum_row['servo_max_pct_mean']:.2f}% +/- {sum_row['servo_max_pct_sd']:.2f}% | "
                f"ROBOT_max = {sum_row['robot_max_pct_mean']:.2f}% +/- {sum_row['robot_max_pct_sd']:.2f}% | "
                f"GUIDE_max = {sum_row['guide_max_pct_mean']:.2f}% +/- {sum_row['guide_max_pct_sd']:.2f}%"
            )

            print("\n[Artifact SHA-256 Checksums]")
            for out_p in (scalability_csv, trace_csv, cert_csv, seeds_csv, summary_csv):
                if os.path.exists(out_p):
                    rel_p = os.path.relpath(out_p, ROOT_DIR)
                    print(f"  {rel_p} : {_sha256_file(out_p)}")

            print(f"\nTotal Exp 5 wall-clock runtime: {time.perf_counter() - t_wall_start:.2f} s")
            print("=" * 96, flush=True)
        finally:
            sys.stdout = orig_stdout


if __name__ == "__main__":
    run_all()
