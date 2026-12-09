"""Fig. 9 (9 Dec 2026): full closed-loop runs at C1 (first block) for kappa12 = 0, 0.75, 1 and P: setpoints and both
outputs over the whole step sequence, interaction windows shaded. Also writes data/interaction_kit.csv (IAE and peak of
the non-stepped output in the first 400 s of each weak-direction step; dominated by the noise floor, not plotted).
Usage: python fig_staircase.py [repository root]  (reads NB09_out/<assembly>/corridas; writes ../fig_staircase.pdf and
data/interaction_kit.csv)"""
import os, sys, re, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
ZIP = ["F", "C4", "C2", "C1"]
RUNS = lambda m: os.path.join(P, "NB09_out", m, "corridas")
runs = pd.read_csv(f"{H}/data/kit_runs.csv")
rows = []
for m in ZIP:
    for n in sorted(os.listdir(RUNS(m))):
        mm = re.search(rf"^(\d\d)_{m}_(.+)\.csv$", n)
        if not mm: continue
        rid = int(mm.group(1)); r = runs[(runs.montaje == m) & (runs.id == rid)]
        if len(r) == 0 or bool(r.excluida.iloc[0]): continue
        d = pd.read_csv(os.path.join(RUNS(m), n))
        out = {"montaje": m, "id": rid, "diseno": mm.group(2), "kappa12": r.kappa12.iloc[0]}
        for st, rc, other in (("r1+1", "r1", "T2"), ("r2+1", "r2", "T1")):
            t0 = d[(d.fase == st) & (d[rc] > 50.5)].t.iloc[0]
            g = d[(d.t >= t0) & (d.t < t0 + 400)]
            out[f"IAEint_{st}"] = float(np.abs(g[other] - 50.0).sum())
            out[f"peak_{st}"] = float(np.abs(g[other].rolling(15, center=True, min_periods=1).mean() - 50.0).max())
        rows.append(out)
I = pd.DataFrame(rows); I.to_csv(f"{H}/data/interaction_kit.csv", index=False)
S = I[I.diseno.str.startswith("k12")].groupby(["montaje", "kappa12"]).mean(numeric_only=True).reset_index()
print(S[["montaje", "kappa12", "IAEint_r1+1", "IAEint_r2+1", "peak_r1+1", "peak_r2+1"]].round(2).to_string())

fig, axs = plt.subplots(4, 1, figsize=(7.1, 4.4), sharex=True)
SEL = [("k12=0", 3, r"$\kappa_{12}=0$ (decentralized)"), ("k12=0.75", 4, r"$\kappa_{12}=0.75$"),
       ("k12=1", 5, r"$\kappa_{12}=1$ (full decoupling of the path $u_2\to y_1$)"), ("P", 1, r"learned P-PID ($\kappa_{12}=0.61$, $\kappa_{21}=0.22$)")]
for i, (k, rid, lab) in enumerate(SEL):
    ax = axs[i]
    n = [x for x in sorted(os.listdir(RUNS("C1"))) if re.match(rf"{rid:02d}_C1_", x)][0]
    d = pd.read_csv(os.path.join(RUNS("C1"), n)); t = (d.t - d.t.iloc[0]) / 60
    sm = lambda x: x.rolling(15, center=True, min_periods=1).mean() - 50
    for st, rc in (("r1+1", "r1"), ("r2+1", "r2")):
        t0 = d[(d.fase == st) & (d[rc] > 50.5)].t.iloc[0] / 60
        ax.axvspan(t0, t0 + 400 / 60, color="#f3e3c3", lw=0, zorder=0)
    ax.step(t, d.r1 - 50, where="post", color="#1f4e79", lw=0.7, ls=":")
    ax.step(t, d.r2 - 50, where="post", color="#b03a2e", lw=0.7, ls=":")
    ax.plot(t, sm(d.T1), color="#1f4e79", lw=0.9, label="$T_1$")
    ax.plot(t, sm(d.T2), color="#b03a2e", lw=0.9, label="$T_2$")
    ax.set_ylim(-0.9, 3.0); ax.set_xlim(0, t.iloc[-1]); ax.grid(alpha=0.3, lw=0.4)
    ax.text(0.005, 0.95, lab, transform=ax.transAxes, va="top", fontsize=7)
    ax.set_ylabel(r"$T-50$ ($^\circ$C)", fontsize=6.5)
    if i == 0: ax.legend(frameon=False, fontsize=6.5, loc="upper center", bbox_to_anchor=(0.62, 1.0), ncol=2, handlelength=1.5)
axs[-1].set_xlabel("time (min)")
fig.tight_layout(pad=0.3, h_pad=0.2)
fig.savefig(os.path.join(H, "..", "fig_staircase.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=200)
