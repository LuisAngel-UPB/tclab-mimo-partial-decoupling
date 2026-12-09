"""Fig. 4 (with the OE grey box of NB07): open-loop validation on E3 (simultaneous APRBS on both heaters)
for C4, C2 (unseen) and C1. Measured vs. FOPDT 2x2 matrix identified on E1/E2 (NB05)."""
import os, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt, json
from scipy.linalg import expm
H = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(H, "data")
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
def fopdt_sim(t, u, K, tau, th, h=1.0):
    n = len(t); y = np.zeros(n); d = int(round(th / h)); a = np.exp(-h / tau)
    for k in range(1, n):
        uk = u[k - 1 - d] if k - 1 - d >= 0 else 0.0
        y[k] = a * y[k - 1] + K * (1 - a) * uk
    return y
OE = json.load(open(f"{D}/OE_entero_S3.json")); P = OE["params"]; A1, A2 = OE["alpha_Q"]
PADS = dict(C4=4, C2=2, C1=1)
def oe_sim(U, n):
    Ga, Gs, Ch, Cs, ts = P["Ga"], P["Gs"], P["Ch"], P["Cs"], P["ts"]
    g1, g2 = 1/(P["R0_1"]+n*P["Rp"]), 1/(P["R0_2"]+n*P["Rp"])
    M = np.array([[-(Ga+g1)/Ch,0,g1/Ch,0,0],[0,-(Ga+g2)/Ch,g2/Ch,0,0],[g1/Cs,g2/Cs,-(g1+g2+Gs)/Cs,0,0],
                  [1/ts,0,0,-1/ts,0],[0,1/ts,0,0,-1/ts]]); N = np.array([[A1/Ch,0],[0,A2/Ch],[0,0],[0,0],[0,0]])
    E = expm(np.block([[M, N], [np.zeros((2, 7))]])); Ad, Bd = E[:5,:5], E[:5,5:]
    z = np.zeros(5); out = np.zeros((len(U), 2))
    for k in range(len(U)): out[k] = z[-2:]; z = Ad @ z + Bd @ U[k]
    return out
cases = [("C4", "C4, 4 pads ($\\lambda_{11}=1.98$)"), ("C2", "C2, 2 pads, unseen ($\\lambda_{11}=2.87$)"),
         ("C1", "C1, 1 pad ($\\lambda_{11}=3.24$)")]
fig, axs = plt.subplots(3, 1, figsize=(3.45, 4.8), sharex=True)
for ax, (c, title) in zip(axs, cases):
    e = pd.read_csv(f"{D}/E3_{c}.csv"); f = pd.read_csv(f"{D}/fopdt_{c}.csv").set_index("canal")
    t = e.time.values; Q = [e.Q1.values, e.Q2.values]; T0 = [e.T1.values[0], e.T2.values[0]]
    rm = []; ro = []; yo = oe_sim(np.c_[Q[0], Q[1]], PADS[c])
    for i, (col, cy) in enumerate([("T1", "#1f4e79"), ("T2", "#b03a2e")]):
        y = T0[i] + sum(fopdt_sim(t, Q[j], *f.loc[f"G{i+1}{j+1}", ["K", "tau", "theta"]].values) for j in range(2))
        ax.plot(t / 60, e[col], color=cy, lw=0.9, label=f"$y_{i+1}$ measured")
        ax.plot(t / 60, y, color=cy, lw=0.9, ls="--", label=f"$y_{i+1}$ FOPDT")
        rm.append(np.sqrt(np.mean((e[col].values - y) ** 2)))
        ax.plot(t / 60, T0[i] + yo[:, i], color=cy, lw=0.8, ls=":", label=f"$y_{i+1}$ grey box (OE)")
        ro.append(np.sqrt(np.mean((e[col].values - T0[i] - yo[:, i]) ** 2)))
    ax.set_title(f"{title}\nRMSE FOPDT {rm[0]:.2f}/{rm[1]:.2f}, grey box {ro[0]:.2f}/{ro[1]:.2f} $^\\circ$C", fontsize=7, pad=2, linespacing=1.0)
    ax.set_ylabel(r"$T$ ($^\circ$C)"); ax.grid(alpha=0.3, lw=0.4)
    print(c, rm, ro)
axs[0].legend(ncol=2, frameon=False, fontsize=6, loc="lower right")
axs[-1].set_xlabel("time (min)"); axs[-1].set_xlim(0, 90)
fig.tight_layout(pad=0.3, h_pad=0.4)
fig.savefig(os.path.join(H, "..", "fig_id.pdf"))
