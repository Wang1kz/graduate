"""M5 补充诊断。仅更改 TT 可用比例，其余沿用 Exp 1 的准入设置。"""
import os

from .run_experiments import DATA_DIR, _bottleneck_tt_util_pct, _write_csv
from .admm_solver import solve_consensus_admm
from .scenario import build_scenario
from .control_cuc import load_or_build_cuc_library


def probe():
    lib = load_or_build_cuc_library(build_scenario(8))
    rows = []
    for budget in (3.4, 2.8):
        scen = build_scenario(15, budget, omega_tt=.35)
        res = solve_consensus_admm(scen, lib, max_iters=4, cnc_time_limit_s=4.,
                                   stop_on_first_feasible=True)
        record = dict(n_loops=15, f_max_cores=budget, omega_tt=scen.omega_tt,
                      tt_slot_us=1000*(scen.be_subperiod_ms-scen.be_window_ms),
                      feasible=int(res.feasible), status=res.note,
                      cpu_used=sum(res.f_cores) if res.feasible else "",
                      tt_pct=_bottleneck_tt_util_pct(scen, res) if res.feasible else "",
                      periods_ms=" ".join(map(str, res.T_ms)) if res.feasible else "")
        print(record, flush=True)
        rows.append(record)
    _write_csv(os.path.join(DATA_DIR, "exp1_tt_sensitivity.csv"), list(rows[0]), rows)


if __name__ == "__main__":
    probe()
