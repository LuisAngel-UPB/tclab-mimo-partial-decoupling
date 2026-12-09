"""Fig. 6 (NB09, 9 Dec 2026): hardware cost versus the decoupling grade kappa12 (kappa21 = 0) at each assembly,
against the surrogate. Each assembly in its own panel; both costs as % deviation from the mean over the five grades.
Kit: one marker per run after removing the block (C4/C2/C1) or session (F) effect of the additive model of
kit_summary.py; line through the adjusted grade means. Surrogate (NB08): dashed. Star: learned P-PID on hardware.
C2 run 06 (perturbed) excluded. Data: data/kit_runs.csv (build_kit_data.py)."""
import os, sys, numpy as np, pandas as pd, matplotlib
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from kit_summary import additive
matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
R = pd.read_csv(os.path.join(H, "data", "kit_runs.csv"))
fig, axs = plt.subplots(2, 2, figsize=(3.45, 3.0), sharex=True, sharey=True)
KIT, SIM = "#1f4e79", "#b03a2e"
for ax, m in zip(axs.flat, ["F", "C4", "C2", "C1"]):
    g = R[(R.montaje == m) & ~R.excluida].copy()
    a, b, s = additive(g, "ell")
    g["adj"] = g.ell - g.sesion.astype(str).map(b)
    gr = g[g.diseno != "P-PID"]; ref = np.mean([v for k, v in a.items() if k != "P-PID"])
    sim = gr.drop_duplicates("kappa12").sort_values("kappa12"); refs = sim.ell_sim.mean()
    mk = {"1": "o", "2": "s", "A": "o", "B": "s"}
    for ses, gg in gr.groupby("sesion"):
        ax.plot(gg.kappa12, 100 * (gg.adj / ref - 1), mk[str(ses)], ms=3, mfc="white", mec=KIT, mew=0.7, zorder=3)
    mean = gr.groupby("kappa12").adj.mean()
    ax.plot(mean.index, 100 * (mean / ref - 1), "-", color=KIT, lw=1.2, zorder=2)
    kb = mean.idxmin(); ax.plot([kb], [100 * (mean[kb] / ref - 1)], "o", ms=4.2, color=KIT, zorder=4)
    ax.plot(sim.kappa12, 100 * (sim.ell_sim / refs - 1), "--", color=SIM, lw=1.0, marker=".", ms=3)
    p = g[g.diseno == "P-PID"]
    ax.plot([p.kappa12.iloc[0]], [100 * (p.adj.mean() / ref - 1)], "*", ms=6, color="#d4892a", mec="k", mew=0.3, zorder=5)
    ax.axhline(0, color="0.6", lw=0.4)
    ax.set_title(rf"{m}, $\lambda_{{11}}={g.lambda11.iloc[0]:.2f}$, s.d. {100 * s / ref:.0f}%", fontsize=7, pad=2)
    ax.grid(alpha=0.3, lw=0.4); ax.set_xticks([0, 0.25, 0.5, 0.75, 1])
for ax in axs[1]: ax.set_xlabel(r"$\kappa_{12}$")
for ax in axs[:, 0]: ax.set_ylabel(r"cost $\ell$, % from mean")
axs[0, 0].set_ylim(-22, 22)
h = [plt.Line2D([], [], color=KIT, lw=1.2, marker="o", ms=3, mfc="white", label="kit (runs, mean)"),
     plt.Line2D([], [], color=SIM, lw=1.0, ls="--", label="surrogate"),
     plt.Line2D([], [], ls="", marker="*", ms=6, color="#d4892a", mec="k", mew=0.3, label="learned P (kit)")]
fig.legend(handles=h, loc="upper center", ncol=3, frameon=False, fontsize=6.3, bbox_to_anchor=(0.53, 1.0))
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.95), h_pad=0.4, w_pad=0.3)
fig.savefig(os.path.join(H, "..", "fig_kit_kappa.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=200)
