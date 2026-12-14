"""Two-way step of the design procedure on the grey-box surrogate of the kit (NB11, Section 6 of the paper).
For each assembly, the grade kappa_mu(lambda11 of the surrogate, dbar = 0.15) of Proposition 1 is computed as in
NB10 (worst-case Grosdidier-Morari mu over the input-gain corners, 81-point grid on [0, 1]), and the surrogate cost
ell of the grids already tuned by NB08 (symmetric grid kappa12 = kappa21, step 0.2: task nivel|<assembly>|PID;
one-way grid kappa21 = 0, step 0.25: task rejilla12|<assembly>|PID) is interpolated linearly at kappa_mu and at 0.75.
Regret (%) = cost / best tuned design of the assembly (both tasks, fixed-structure comparator FS excluded) - 1.
Reads NB08_out/tabla_disenos.csv. Writes NB11_out/regla_dos_sentidos_sustituto_tclab.csv.
Usage: python rule_two_way_surrogate.py [repository root]"""
import os, sys, math, numpy as np, pandas as pd

H = os.path.dirname(os.path.abspath(__file__))
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.abspath(os.path.join(H, "..", ".."))
DBAR = 0.15
TH = np.linspace(0, 2 * np.pi, 121)


def mu2(E):
    return max(np.abs(np.linalg.eigvals(E * np.array([1, t])[None, :])).max() for t in np.exp(1j * TH))


def E_one(kap, phi, d1, d2):
    p = phi * (1 + d1) * ((1 + d2) - kap * (1 + d1)) / (1 - kap * phi); q = math.sqrt(abs(p))
    return np.array([[d1, q if p >= 0 else -q], [q, (d2 - kap * phi * d1) / (1 - kap * phi)]], complex)


def mu_worst(kap, lam, db):
    phi = 1 - 1 / lam; cs = [-db, 0.0, db]
    return max(mu2(E_one(kap, phi, a, b)) for a in cs for b in cs)


def kappa_mu(lam, db, ks=np.linspace(0, 1, 81)):
    v = [mu_worst(k, lam, db) for k in ks]; return float(ks[int(np.argmin(v))])


T = pd.read_csv(os.path.join(ROOT, "NB08_out", "tabla_disenos.csv"))
rows = []
for m in ["F", "C4", "C2", "C1"]:
    sym = T[T.tarea == f"nivel|{m}|PID"]; one = T[T.tarea == f"rejilla12|{m}|PID"]
    best = pd.concat([sym, one]).query("diseno != 'FS'").ell.min()
    gs = sym[sym.diseno != "P"].query("diseno != 'FS'").sort_values("kappa12")
    go = one.sort_values("kappa12")
    lam = float(sym.lambda11_modelo.iloc[0]); km = kappa_mu(lam, DBAR)
    reg = lambda v: 100 * (v / best - 1)
    interp = lambda g, k: float(np.interp(k, g.kappa12.values, g.ell.values))
    ks = gs.loc[gs.ell.idxmin()]; P = sym[sym.diseno == "P"].iloc[0]
    rows.append(dict(montaje=m, lam_sur=lam, kappa_mu=km, reg_two_way_kmu=reg(interp(gs, km)),
                     reg_one_way_kmu=reg(interp(go, km)), reg_one075=reg(interp(go, 0.75)),
                     reg_sym_best=reg(ks.ell), k_sym_best=float(ks.kappa12),
                     reg_full2=reg(float(gs[gs.diseno == "B2"].ell.iloc[0])),
                     reg_B1=reg(float(gs[gs.diseno == "B1"].ell.iloc[0])),
                     P=str([round(float(P.kappa12), 2), round(float(P.kappa21), 2)]),
                     one_grid=str([float(k) for k in go.kappa12.values])))
R = pd.DataFrame(rows)
out = os.path.join(ROOT, "NB11_out", "regla_dos_sentidos_sustituto_tclab.csv"); os.makedirs(os.path.dirname(out), exist_ok=True)
R.to_csv(out, index=False); print(R.round(3).to_string(index=False))
