"""Fig. 5 (v10, 9 Dec 2026): two panels. (a) surrogate grades vs surrogate lambda11 (sweep + per-assembly).
(b) hardware: kit grid minimum vs measured lambda11 (bar = range of the two identifications), label = bootstrap
frequency of argmin (kit_joint.json); diamonds = surrogate grid minimum. F open (different family)."""
import os, sys, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "data")
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
b = pd.read_csv(f"{D}/barrido_kappa_lambda.csv").sort_values("lambda11")
k = pd.read_csv(f"{D}/kappa_por_montaje.csv")
fig, (ax, bx) = plt.subplots(1, 2, figsize=(3.45, 2.6), sharey=True)
sty = {("A", 0.15): dict(color="#1f4e79", lw=1.4, label=r"$\kappa_{12}^\ast$, $\bar\delta=0.15$ (nominal weights)"),
       ("B", 0.15): dict(color="#1f4e79", lw=0.8, ls=(0, (4, 2)), label=r"$\kappa_{12}^\ast$, other weights"),
       ("C", 0.15): dict(color="#1f4e79", lw=0.8, ls=(0, (4, 2))),
       ("A", 0.0): dict(color="#b03a2e", lw=1.2, ls="-.", label=r"$\kappa_{12}^\ast$, $\bar\delta=0$")}
for (w, d), s in sty.items():
    g = b[(b.pesos == w) & (b.dbar == d)]
    ax.plot(g.lambda11, g.kappa12, marker=".", ms=3, **s)
g = b[(b.pesos == "A") & (b.dbar == 0.15)]
ax.plot(g.lambda11, g.kappa21, color="0.5", lw=0.8, marker=".", ms=3, label=r"$\kappa_{21}^\ast$, $\bar\delta=0.15$")
for _, r in k.iterrows():
    c = "#d4892a" if r.montaje == "C2" else "k"
    ax.plot(r.lambda11_modelo, r.kappa12_P, "o", ms=4.5, color=c, zorder=5)
    ax.plot(r.lambda11_modelo, r.kappa21_P, "o", ms=4.5, mfc="white", mec=c, zorder=5)
    lab = r.montaje + (" (pred.)" if r.montaje == "C2" else "")
    ax.annotate(lab, (r.lambda11_modelo, r.kappa12_P), textcoords="offset points", xytext=(3, 4), fontsize=6.5, color=c)
sys.path.insert(0, H); from kit_summary import additive
import json
J = json.load(open(f"{D}/kit_joint.json"))["main"]["argmin_boot"]
R = pd.read_csv(f"{D}/kit_runs.csv")
LR = {"F": (1.16, 1.22), "C4": (1.94, 2.02), "C2": (2.83, 2.87), "C1": (3.10, 3.24)}
SIMG = {"F": 0.25, "C4": 0.5, "C2": 0.75, "C1": 0.5}
for m in ["F", "C4", "C2", "C1"]:
    g = R[(R.montaje == m) & ~R.excluida]; a, _, sd = additive(g, "ell")
    gr = {float(kk.split("=")[1].split("-")[0]): v for kk, v in a.items() if kk != "P-PID"}
    kb = min(gr, key=gr.get); lam = g.lambda11.iloc[0]; lo, hi = LR[m]
    bx.plot([lo, hi], [kb, kb], color="#2e7d32", lw=1.6, zorder=4)
    bx.plot(lam, kb, "s", ms=4.6, color="#2e7d32", mfc=("white" if m == "F" else "#2e7d32"), zorder=6,
            label=("kit, lowest cost" if m == "C4" else None))
    bx.plot(lam, SIMG[m], "D", ms=3.6, mfc="white", mec="#1f4e79", zorder=5, label=("surrogate grid min." if m == "F" else None))
    fr = J[m][f"{kb:g}"]
    bx.annotate(f"{m}\n{fr:.2f}", (lam, kb), textcoords="offset points", xytext={"C2": (-7, 5), "C1": (7, 5)}.get(m, (0, 5)), ha="center", fontsize=5.8, color="#2e7d32")
ax.set_xlabel(r"$\lambda_{11}$ of the surrogate"); ax.set_ylabel(r"grade $\kappa_{12}$, $\kappa_{21}$")
bx.set_xlabel(r"$\lambda_{11}$ measured")
ax.set_xlim(1, 5.5); ax.set_ylim(-0.03, 1.08); bx.set_xlim(0.9, 3.5)
for t, x in (("(a) surrogates", ax), ("(b) hardware", bx)):
    x.set_title(t, fontsize=7.5, pad=2); x.grid(alpha=0.3, lw=0.4)
h1, l1 = ax.get_legend_handles_labels(); h2, l2 = bx.get_legend_handles_labels()
fig.legend(h1 + h2, l1 + l2, frameon=False, fontsize=5.6, loc="lower center", ncol=2, handlelength=2.0, columnspacing=0.8)
fig.tight_layout(pad=0.3, rect=(0, 0.22, 1, 1), w_pad=0.6)
fig.savefig(os.path.join(H, "..", "fig_kappa.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=200)
