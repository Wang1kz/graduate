"""Regression tests for M5 certificates, independent warm starts and capacity witnesses."""
from unittest.mock import patch
import os

import numpy as np

from . import admm_solver as solver
from .cnc_misocp import verify_gcl_zero_overlap
from .control_cuc import augmented_matrices, load_or_build_cuc_library
from .run_experiments import DATA_DIR, _write_csv
from .scenario import build_scenario


def main():
    scen = build_scenario(4, 3.2)
    lib = load_or_build_cuc_library(scen)
    with patch.object(solver, "solve_control_sdp", return_value=None):
        fail = solver.solve_consensus_admm(scen, lib, stop_on_first_feasible=True)
        assert not fail.feasible and fail.P_star_list is None and "certificate" in fail.note
        print("SDP failure rejected", fail.note)
    base = solver.solve_b1_serial(scen, lib)
    assert base.feasible and base.P_star_list is None
    with patch.object(solver, "polish_continuous_socp", return_value=None):
        fail = solver.solve_centralized_global(scen, lib)
        assert not fail.feasible and "B=failed" in fail.note
        print("Stage B failure rejected", fail.note)
    scen = build_scenario(15, 3.4)
    with patch.object(solver, "solve_b2_net_comp", side_effect=AssertionError), \
            patch.object(solver, "solve_b3_comm_ctrl", side_effect=AssertionError):
        sol = solver.solve_consensus_admm(scen, lib, max_iters=4, cnc_time_limit_s=4.,
                                          stop_on_first_feasible=True)
    print("N=15 independent repeat", sol.feasible, sol.note, sol.solve_time_s)
    if not sol.feasible:
        raise RuntimeError("N=15 not reproduced within search budget")
    assert verify_gcl_zero_overlap(sol.gcl_by_link)[0]
    assert sum(sol.f_cores) <= scen.f_max_cores + 1e-6
    rows = []
    for i, lp in enumerate(scen.loops):
        T, tau, P = sol.T_ms[i], sol.tau_ms[i], sol.P_star_list[i]
        A, B, W, _ = lp.plant.matrices()
        Ab, Bb, _ = augmented_matrices(A, B, W, T, tau)
        closed = Ab - Bb @ sol.K_list[i]
        defect = closed.T @ P @ closed - np.exp(-2*lp.plant.chi_per_ms*T)*P
        eig, err = np.linalg.eigvalsh(P).min(), np.linalg.eigvalsh(defect).max()
        assert eig > 0 and err <= 1e-7 * max(1., abs(P).max())
        assert sol.J_exact[i] <= lp.plant.gamma_app * (1+1e-6)
        row = dict(loop=i+1, T_ms=T, tau_ms=tau, a_ms=sol.a_ms[i],
                   o_up1_ms=sol.o_up1_ms[i], o_dn1_ms=sol.o_dn1_ms[i],
                   f_cores=sol.f_cores[i], tc_ms=sol.tc_ms[i], J=sol.J_exact[i],
                   P_min_eig=eig, defect_max_eig=err)
        row.update({f"K{j}": v for j, v in enumerate(sol.K_list[i].ravel())})
        row.update({f"P{j}": v for j, v in enumerate(P.ravel())})
        rows.append(row)
    print("Certificates", len(rows), "CPU", sum(sol.f_cores), "max defect", max(r["defect_max_eig"] for r in rows))
    _write_csv(os.path.join(DATA_DIR, "exp1_witness_N15_f34.csv"), list(rows[0]), rows)


if __name__ == "__main__":
    main()
