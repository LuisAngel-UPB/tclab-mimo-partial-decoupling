"""Table of the design rule (leave-one-assembly-out regret on the kit), from data/kit_runs.csv.
Per assembly, block-adjusted mean costs come from the additive model of kit_summary.py (C2 run 06 excluded).
Rule: kappa21 = 0 and the grid grade with the lowest mean log cost (each assembly's profile centred) over the
other three assemblies. Regret = adjusted cost of a choice / adjusted cost of the best grid grade of the held-out
assembly - 1 (%). Writes data/rule_loo.csv.
Usage: python rule_loo.py"""
import os, sys, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "data"); sys.path.insert(0, H)
from kit_summary import additive
R = pd.read_csv(os.path.join(D, "kit_runs.csv"))
M = ["F", "C4", "C2", "C1"]
A, SIM = {}, {}
for m in M:
    g = R[R.montaje == m]
    a, _, _ = additive(g, "ell"); A[m] = a
    s = g[g.diseno != "P-PID"].drop_duplicates("kappa12").set_index("kappa12").ell_sim; SIM[m] = s.idxmin()
grid = lambda a: {float(k.split("=")[1].split("-")[0]): v for k, v in a.items() if k != "P-PID"}
prof = {m: pd.Series({k: np.log(v) for k, v in grid(A[m]).items()}) for m in M}
rows = []
for m in M:
    others = pd.concat([prof[o] - prof[o].mean() for o in M if o != m], axis=1).mean(axis=1); rule = others.idxmin()
    gm = grid(A[m]); best = min(gm.values()); reg = lambda v: round(100 * (v / best - 1), 1)
    rows.append(dict(assembly=m, rule_grade=rule, rule=reg(gm[rule]), kappa12_1=reg(gm[1.0]), kappa12_0=reg(gm[0.0]),
                     P_PID=reg(A[m]["P-PID"]), surr_grid_min=reg(gm[SIM[m]]), surr_grade=SIM[m]))
T = pd.DataFrame(rows); T.to_csv(os.path.join(D, "rule_loo.csv"), index=False); print(T.to_string(index=False))
