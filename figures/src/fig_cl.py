"""Fig. 7 (NB09, 9 Dec 2026): closed-loop responses at C1 (strongest coupling) to +1 degC in r1 alone (weak
direction), block 1 (1 Dec 2026, consecutive night runs 03-05, 19:31-00:16), for kappa12 = 0, 0.75 and 1 (kappa21 = 0).
Outputs as deviations from the operating point (50, 50) degC; inputs in %. All signals shown as a 15-s centred moving
average for readability (sensor resolution about 0.3 degC); costs are computed on the raw signals.
Usage: python fig_cl.py [repository root]"""
import os, sys, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
runs_dir = os.path.join(P, "NB09_out", "C1", "corridas")
runs = [("03_C1_k12=0-PID.csv", r"$\kappa_{12}=0$", "0.55", "-"), ("04_C1_k12=0.75-PID.csv", r"$\kappa_{12}=0.75$", "#1f4e79", "-"),
        ("05_C1_k12=1-PID.csv", r"$\kappa_{12}=1$", "#b03a2e", (0, (3, 1.5)))]
fig, axs = plt.subplots(2, 2, figsize=(3.45, 2.6), sharex=True)
for fn, lab, c, ls in runs:
    d = pd.read_csv(os.path.join(runs_dir, fn))
    t0 = d[(d.fase == "r1+1") & (d.r1 > 50.5)].t.iloc[0]  # step applied 10 s after the segment starts
    g = d[(d.t >= t0 - 60) & (d.t <= t0 + 640)].reset_index(drop=True); t = g.t - t0
    g = g.assign(**{c_: g[c_].rolling(15, center=True, min_periods=1).mean() for c_ in ["T1", "T2", "Q1", "Q2"]})
    kw = dict(color=c, ls=ls, lw=0.9, label=lab)
    axs[0, 0].plot(t, g.T1 - 50, **kw); axs[0, 1].plot(t, g.T2 - 50, **kw)
    axs[1, 0].plot(t, g.Q1, **kw); axs[1, 1].plot(t, g.Q2, **kw)
axs[0, 0].plot(t, g.r1 - 50, color="k", lw=0.5, ls=":")
for ax, yl in zip(axs.flat, [r"$y_1-\bar T$ ($^\circ$C)", r"$y_2-\bar T$ ($^\circ$C)", r"$u_1$ (%)", r"$u_2$ (%)"]):
    ax.set_ylabel(yl, labelpad=1); ax.grid(alpha=0.3, lw=0.4)
for ax in axs[1]: ax.set_xlabel("time from the step (s)")
axs[0, 1].set_ylim(-0.6, 0.6)
axs[0, 0].legend(frameon=False, fontsize=6, loc="lower right", handlelength=1.8)
fig.tight_layout(pad=0.3, h_pad=0.3, w_pad=0.6)
fig.savefig(os.path.join(H, "..", "fig_cl.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=200)
