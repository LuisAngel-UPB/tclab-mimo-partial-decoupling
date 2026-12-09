"""Joint analysis of the hardware grid (main analysis of Sec. 5.3; review M5), 9 Dec 2026.
Model: log(ell) = block (8 blocks/sessions, nested in assembly) + grade, OLS on the 40 grid runs
(P-PID and the excluded C2 run left out). Reports: global grade test, Holm-adjusted contrasts of 0.75 against every
other grade, grade x assembly interaction, residual s.d., residual-bootstrap frequency of the argmin per assembly,
and sensitivity analyses (with the excluded run, without F, transient IAE). Writes data/kit_joint.json.
Usage: python kit_joint.py"""
import os, json, warnings, numpy as np, pandas as pd
import statsmodels.formula.api as smf
from statsmodels.stats.anova import anova_lm
from statsmodels.stats.multitest import multipletests
warnings.filterwarnings("ignore")
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "data")
R = pd.read_csv(f"{D}/kit_runs.csv"); R["blk"] = R.montaje + "_" + R.sesion.astype(str)
def prep(df, col="ell"):
    g = df[df.diseno != "P-PID"].copy(); g["k"] = g.kappa12.map(lambda v: f"{v:g}"); g["y"] = np.log(g[col]); return g
def analyse(g, boot=0):
    m0 = smf.ols("y~C(blk)+C(k)", g).fit()
    glob = anova_lm(m0, typ=2).loc["C(k)"]
    mm = smf.ols('y~C(blk)+C(k, Treatment("0.75"))', g).fit()
    names = [n for n in mm.params.index if "Treatment" in n]
    p = mm.pvalues[names].values; ph = multipletests(p, method="holm")[1]
    con = {n.split("T.")[-1].rstrip("]"): dict(diff_pct=100 * (np.exp(-mm.params[n]) - 1),
           ci=[100 * (np.exp(-mm.conf_int().loc[n, 1]) - 1), 100 * (np.exp(-mm.conf_int().loc[n, 0]) - 1)],
           p=float(pi), p_holm=float(phi)) for n, pi, phi in zip(names, p, ph)}
    out = dict(F=float(glob.F), df=[int(glob.df), int(m0.df_resid)], p=float(glob["PR(>F)"]), sd=float(np.sqrt(m0.scale)), contrasts=con)
    if g.montaje.nunique() > 1:
        m1 = smf.ols("y~C(blk)+C(k)*C(montaje)", g).fit(); a = anova_lm(m0, m1)
        out["interaction"] = dict(F=float(a.F.iloc[1]), df=[int(a.df_diff.iloc[1]), int(a.df_resid.iloc[1])], p=float(a["Pr(>F)"].iloc[1]))
    if boot:
        rng = np.random.default_rng(1); m1 = smf.ols("y~C(blk)+C(k)*C(montaje)", g).fit(); res = m0.resid.values
        freq = {m: {} for m in g.montaje.unique()}
        for _ in range(boot):
            gg = g.copy(); gg["y"] = m1.fittedvalues + rng.choice(res, len(res))
            for m in freq:
                s = gg[gg.montaje == m]; f = smf.ols("y~C(blk)+C(k)", s).fit()
                pr = pd.DataFrame({"k": sorted(s.k.unique()), "blk": s.blk.iloc[0]}); km = pr.k[int(np.argmin(f.predict(pr)))]
                freq[m][km] = freq[m].get(km, 0) + 1 / boot
        out["argmin_boot"] = freq
    return out
res = {"main": analyse(prep(R[~R.excluida]), boot=1000),
       "with_excluded_run": analyse(prep(R)),
       "without_F": analyse(prep(R[~R.excluida & (R.montaje != "F")])),
       "transient_IAE": analyse(prep(R[~R.excluida], "IAE_tr"))}
json.dump(res, open(f"{D}/kit_joint.json", "w"), indent=1)
for k, v in res.items():
    print(k, f"F={v['F']:.2f} p={v['p']:.4f} sd={v['sd']:.3f}", v.get("interaction"))
    for c, w in v["contrasts"].items(): print("   0.75 vs", c, f"{w['diff_pct']:.1f}% [{w['ci'][0]:.1f},{w['ci'][1]:.1f}] p={w['p']:.4f} holm={w['p_holm']:.4f}")
print(res["main"]["argmin_boot"])
