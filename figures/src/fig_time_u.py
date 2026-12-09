"""Fig. 9 (NB09, 9 Dec 2026): heater inputs u1, u2 (%) of the closed-loop responses on hardware at the four assemblies (rows) to the three steps
(columns: +1 degC in r1, +1 degC in r2, +2 degC in both), for kappa12 = 0, 0.75 and 1 (kappa21 = 0) and the learned
P-PID. First block at C4/C2/C1; at F, kappa12 = 0.75 comes from the second session (runs 00, 01, 02 and 09).
Input of the stepped loop thick, the other input thin (both steps: u1 thick, u2 thin); 15-s centred moving average; same runs as Fig. 8.
Usage: python fig_time_u.py [repository root]"""
import os, sys, re, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
RUNS = {"F": {"k12=0": 0, "k12=0.75": 9, "k12=1": 2, "P": 1}, "C4": {"k12=0": 4, "k12=0.75": 1, "k12=1": 0, "P": 5},
        "C2": {"k12=0": 4, "k12=0.75": 1, "k12=1": 5, "P": 3}, "C1": {"k12=0": 3, "k12=0.75": 4, "k12=1": 5, "P": 1}}
STY = {"k12=0": ("0.55", "-", r"$\kappa_{12}=0$"), "k12=0.75": ("#1f4e79", "-", r"$\kappa_{12}=0.75$"),
       "k12=1": ("#b03a2e", (0, (3, 1.5)), r"$\kappa_{12}=1$"), "P": ("#d4892a", "-", "learned P")}
STEPS = [("r1+1", "r1", r"$+1^\circ$C in $r_1$"), ("r2+1", "r2", r"$+1^\circ$C in $r_2$"), ("ambas+2", "r1", r"$+2^\circ$C in both")]
fig, axs = plt.subplots(4, 3, figsize=(7.1, 5.6), sharex=True)
for i, m in enumerate(["F", "C4", "C2", "C1"]):
    runs_dir = os.path.join(P, "NB09_out", m, "corridas")
    for key, rid in RUNS[m].items():
        fn = [n for n in sorted(os.listdir(runs_dir)) if re.match(rf"{rid:02d}_{m}_", n)][0]
        d = pd.read_csv(os.path.join(runs_dir, fn)); c, ls, lab = STY[key]
        for j, (st, rc, _) in enumerate(STEPS):
            t0 = d[(d.fase == st) & (d[rc] > 50.5)].t.iloc[0]
            g = d[(d.t >= t0 - 60) & (d.t <= t0 + 900)]; t = g.t - t0
            sm = lambda x: x.rolling(15, center=True, min_periods=1).mean()
            stepped = ["T1"] if st == "r1+1" else ["T2"] if st == "r2+1" else ["T1", "T2"]
            for T, Q in [("T1", "Q1"), ("T2", "Q2")]:
                main = (T in stepped) if st != "ambas+2" else T == "T1"
                axs[i, j].plot(t, sm(g[Q]), color=c, ls=ls, lw=0.9 if main else 0.5, alpha=1 if main else 0.8,
                               label=lab if (i == 0 and j == 0 and T == "T1") else None)
    for j, (st, rc, ttl) in enumerate(STEPS):
        ax = axs[i, j]; amp = 2 if st == "ambas+2" else 1
        ax.set_ylim(-3, 100 if st == "ambas+2" else 80); ax.grid(alpha=0.3, lw=0.4)
        if i == 0: ax.set_title(ttl, fontsize=7.5, pad=3)
    axs[i, 0].set_ylabel(r"$u$ (%)")
    for ax in axs[i]: ax.text(0.98, 0.95, m, transform=ax.transAxes, ha="right", va="top", fontsize=8, fontweight="bold")
for ax in axs[3]: ax.set_xlabel("time from the step (s)")
fig.legend(loc="upper center", ncol=4, frameon=False, fontsize=7, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(pad=0.3, rect=(0, 0, 1, 0.965), h_pad=0.3, w_pad=0.5)
fig.savefig(os.path.join(H, "..", "fig_time_u.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=130)
