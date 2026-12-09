"""Summary of the NB09 hardware campaign per assembly (Table 5 of the manuscript), from data/kit_runs.csv.
Additive model ell = a(design) + b(block) by least squares (block = repetition block at C4/C2/C1, session at F),
excluding C2 run 06 (perturbed, excluded post hoc). Writes data/kit_summary.csv."""
import os, numpy as np, pandas as pd
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "data")
R = pd.read_csv(f"{D}/kit_runs.csv")
def additive(g, col):
    g = g[~g.excluida]
    des = sorted(g.diseno.unique()); blk = sorted(g.sesion.astype(str).unique())
    X = np.zeros((len(g), len(des) + len(blk) - 1)); y = g[col].values
    for i, (_, r) in enumerate(g.iterrows()):
        X[i, des.index(r.diseno)] = 1
        j = blk.index(str(r.sesion))
        if j > 0: X[i, len(des) + j - 1] = 1
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    a = dict(zip(des, beta[:len(des)])); b = {blk[0]: 0.0, **{blk[j]: beta[len(des) + j - 1] for j in range(1, len(blk))}}
    # centre block effects so that adjusted values keep the overall level
    mb = np.mean([b[str(s)] for s in g.sesion]); a = {k: v + mb for k, v in a.items()}; b = {k: v - mb for k, v in b.items()}
    res = y - X @ beta; dof = len(y) - X.shape[1]
    return a, b, float(np.sqrt((res ** 2).sum() / max(dof, 1)))
def main():
  rows = []
  for m in ["F", "C4", "C2", "C1"]:
      g = R[R.montaje == m]
      a, b, s = additive(g, "ell"); at, _, st = additive(g, "IAE_tr")
      grid = {k: v for k, v in a.items() if k != "P-PID"}; kk = {k: float(k.split("=")[1].split("-")[0]) for k in grid}
      gridt = {k: v for k, v in at.items() if k != "P-PID"}
      best = min(grid, key=grid.get); bestt = min(gridt, key=gridt.get)
      sim = g.drop_duplicates("diseno").set_index("diseno").ell_sim
      simg = {k: sim[k] for k in grid}; bests = min(simg, key=simg.get)
      # paired, per block (only blocks with both designs)
      def paired(d1, d0):
          v = []
          for s_, gg in g[~g.excluida].groupby("sesion"):
              x1 = gg[gg.diseno == d1].ell; x0 = gg[gg.diseno == d0].ell
              if len(x1) and len(x0): v.append(100 * (x1.mean() / x0.mean() - 1))
          return v
      m75 = "k12=0.75-PID"
      rows.append(dict(montaje=m, lambda11=g.lambda11.iloc[0], n_runs=int((~g.excluida).sum()),
          kappa_sim_grid=kk[bests], kappa12_P=g[g.diseno == "P-PID"].kappa12.iloc[0],
          kappa_kit_ell=kk[best], kappa_kit_IAEtr=kk[bestt],
          d75_vs_0=100 * (a[m75] / a["k12=0-PID"] - 1), d75_vs_1=100 * (a[m75] / a["k12=1-PID"] - 1),
          dP_vs_0=100 * (a["P-PID"] / a["k12=0-PID"] - 1), d1_vs_0=100 * (a["k12=1-PID"] / a["k12=0-PID"] - 1),
          paired75_0=";".join(f"{v:.1f}" for v in paired(m75, "k12=0-PID")),
          paired75_1=";".join(f"{v:.1f}" for v in paired(m75, "k12=1-PID")),
          sd_rel=100 * s / np.mean(list(grid.values())), sim_range=100 * (max(simg.values()) / min(simg.values()) - 1),
          block_eff=";".join(f"{k}:{v:+.2f}" for k, v in b.items()),
          **{f"a_{kk[k]:g}": v for k, v in grid.items()}, a_P=a["P-PID"]))
  S = pd.DataFrame(rows); S.to_csv(f"{D}/kit_summary.csv", index=False, float_format="%.3f")
  pd.set_option("display.width", 250); print(S.T.to_string())

if __name__ == "__main__":
    main()
