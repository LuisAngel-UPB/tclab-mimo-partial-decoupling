"""Fig. 10: stability analysis of the designs run on the kit (9 Dec 2026). No new runs.
Linear discrete closed loop (h = 1 s) of the exact kit code (Eqs. pid_d, dec_d; no saturation) with the grey-box plant
(PINN_entera_s0 = tuning model, OE_entero = model not used for tuning). Controller and plant state-space matrices are
obtained as exact Jacobians of the (linear) one-step maps. Outputs data/stability.json and ../fig_stability.pdf.
 (1) nominal: spectral radius of the closed loop; (2) parametric: max spectral radius over input-gain corners
 delta in [-0.15, 0.15]^2 (and the largest dbar keeping it < 1); (3) robust: structured singular value of the input
 complementary sensitivity T_I for diagonal complex input uncertainty (2x2: D-scaled bound is exact), robust margin
 1/max mu; (4) integrity: spectral radius with one loop open (its PID removed, v_j frozen, decoupler active).
Usage: python stability.py [repository root] [sustitutos_dir]"""
import os, sys, json, itertools, numpy as np, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
sys.argv = [sys.argv[0], P, "OE_entero"] + sys.argv[2:3]
import importlib.util
src = open(os.path.join(H, "sim_check.py")).read(); src = src[:src.index("out = {}")]
ns = {"__file__": os.path.join(H, "sim_check.py")}; exec(compile(src, "sim_check_defs", "exec"), ns)
CTRL = ns["CTRL"]
def plant(m, model):
    ns["MODEL"] = model; return ns["plant"](m)
def ctrl_ss(d, open_loop=None):
    """controller state c = [df(2), yprev(2), I(2), xd(2), ubuf(Q x 2)]; input y (deviation); output u (deviation)."""
    g = lambda k: np.array(d[k], float)
    Kp, Ki, Kd, Tf = g('Kp'), g('Ki'), g('Kd'), g('Tf'); dec = d['desacoplador']; kap = g('kappa')
    gd = -kap * np.array([dec['k12'], dec['k21']]); dd = [max(1, int(round(dec['theta12']))), max(1, int(round(dec['theta21'])))]
    ad = np.exp(-1.0 / g('d')); rat = g('n') / g('d'); Q = max(dd)
    on = np.ones(2) if open_loop is None else np.array([0.0 if i == open_loop else 1.0 for i in range(2)])
    nc = 8 + 2 * Q
    def step(c, y):
        df, yp, I, xd = c[0:2], c[2:4], c[4:6], c[6:8]; buf = c[8:].reshape(Q, 2)   # buf[0] = u(k-1), buf[q-1] = u(k-q)
        df = Tf / (Tf + 1) * df + Kd / (Tf + 1) * (-(y - yp))
        v = on * (-Kp * y + I + df)
        wdec = np.array([buf[dd[0] - 1][1], buf[dd[1] - 1][0]])
        xd = ad * xd + (1 - ad) * wdec
        u = v + gd * (rat * wdec + (1 - rat) * xd)
        I = I + on * Ki * (-y)
        buf = np.vstack([u[None, :], buf[:-1]])
        return np.concatenate([df, y, I, xd, buf.ravel()]), u
    Ac = np.zeros((nc, nc)); Bc = np.zeros((nc, 2)); Cc = np.zeros((2, nc)); Dc = np.zeros((2, 2))
    for i in range(nc):
        e = np.zeros(nc); e[i] = 1; c1, u1 = step(e, np.zeros(2)); Ac[:, i] = c1; Cc[:, i] = u1
    for i in range(2):
        e = np.zeros(2); e[i] = 1; c1, u1 = step(np.zeros(nc), e); Bc[:, i] = c1; Dc[:, i] = u1
    return Ac, Bc, Cc, Dc
def closed(G, K, delta=(0, 0)):
    Ad, Bd = G["Ad"], G["Bd"] @ np.diag(1 + np.array(delta)); nx = Ad.shape[0]; Cp = np.zeros((2, nx)); Cp[:, -2:] = np.eye(2)
    Ac, Bc, Cc, Dc = K
    # y(k) = Cp x(k); u(k) = Cc c(k) + Dc y(k); x+ = Ad x + Bd u; c+ = Ac c + Bc y
    return np.block([[Ad + Bd @ Dc @ Cp, Bd @ Cc], [Bc @ Cp, Ac]])
rho = lambda A: float(np.max(np.abs(np.linalg.eigvals(A))))
def rho_fail(A):   # drop the eigenvalue at 1 of the frozen integrator of the opened loop
    ev = np.linalg.eigvals(A); ev = ev[np.abs(ev - 1) > 1e-9]; return float(np.max(np.abs(ev)))
W = np.logspace(-4, np.log10(np.pi), 400)
def mu_TI(G, K):
    Ad, Bd = G["Ad"], G["Bd"]; nx = Ad.shape[0]; Cp = np.zeros((2, nx)); Cp[:, -2:] = np.eye(2); Ac, Bc, Cc, Dc = K
    out = []
    for w in W:
        z = np.exp(1j * w); Gz = Cp @ np.linalg.solve(z * np.eye(nx) - Ad, Bd)
        Kz = Cc @ np.linalg.solve(z * np.eye(Ac.shape[0]) - Ac, Bc) + Dc      # u = Kz y
        L = -Kz @ Gz; T = np.linalg.solve(np.eye(2) + L, L)
        best = min(np.linalg.svd(np.diag([dsc, 1]) @ T @ np.diag([1 / dsc, 1]), compute_uv=False)[0] for dsc in np.logspace(-3, 3, 121))
        out.append(best)
    return np.array(out)
GRID = ["k12=0", "k12=0.25", "k12=0.5", "k12=0.75", "k12=1", "P"]
res = {}
for model in ["PINN_entera_s0", "OE_entero"]:
    res[model] = {}
    for m in ["F", "C4", "C2", "C1"]:
        G = plant(m, model); res[model][m] = {}
        for dz in GRID:
            d = CTRL[f"{m}|{dz}-PID"]; K = ctrl_ss(d)
            r0 = rho(closed(G, K)); rc = max(rho(closed(G, K, dl)) for dl in itertools.product([-0.15, 0.15], repeat=2))
            dmax = 0.0
            for db in np.arange(0.05, 0.96, 0.05):
                if max(rho(closed(G, K, dl)) for dl in itertools.product([-db, db], repeat=2)) < 1: dmax = db
                else: break
            mu = mu_TI(G, K); fail = [rho_fail(closed(G, ctrl_ss(d, j))) for j in range(2)]
            res[model][m][dz] = dict(rho=r0, rho_corners=rc, dbar_max_param=round(dmax, 2), mu_peak=float(mu.max()),
                                    w_peak=float(W[mu.argmax()]), rho_fail=fail, mu=mu.tolist() if dz in ("k12=0", "k12=0.75", "k12=1", "P") else None)
            print(model, m, dz, f"rho {r0:.5f} corners {rc:.5f} dmax {dmax:.2f} mu {mu.max():.2f} @ {W[mu.argmax()]:.4f} fail {fail[0]:.6f} {fail[1]:.6f}", flush=True)
json.dump({k: {m: {dz: {kk: vv for kk, vv in v.items() if kk != 'mu'} for dz, v in mm.items()} for m, mm in vv.items()} for k, vv in res.items()},
          open(os.path.join(H, "data", "stability.json"), "w"), indent=1)
plt.rcParams.update({"font.family": "serif", "font.size": 7.5, "axes.linewidth": 0.6, "pdf.fonttype": 42})
fig, axs = plt.subplots(1, 4, figsize=(7.1, 2.0), sharey=True)
STY = {"k12=0": ("0.55", "-", r"$\kappa_{12}=0$"), "k12=0.75": ("#1f4e79", "-", r"$\kappa_{12}=0.75$"),
       "k12=1": ("#b03a2e", (0, (3, 1.5)), r"$\kappa_{12}=1$"), "P": ("#d4892a", "-", "learned P")}
for ax, m in zip(axs, ["F", "C4", "C2", "C1"]):
    for dz, (c, ls, lab) in STY.items():
        ax.semilogx(W, res["PINN_entera_s0"][m][dz]["mu"], color=c, ls=ls, lw=1, label=lab)
    ax.set_title(m, fontsize=7.5, pad=2); ax.grid(alpha=0.3, lw=0.4, which="both")
    ax.set_xlabel(r"$\omega$ (rad/s)"); ax.set_xlim(1e-4, np.pi)
axs[0].set_ylabel(r"$\mu_\Delta(T_I)$"); axs[0].set_ylim(0, 1.7)

fig.legend(*axs[0].get_legend_handles_labels(), frameon=False, fontsize=6.5, loc="lower center", ncol=4)
fig.tight_layout(pad=0.3, rect=(0, 0.1, 1, 1), w_pad=0.4)
fig.savefig(os.path.join(H, "..", "fig_stability.pdf"))
if os.environ.get("PNG"): fig.savefig(os.environ["PNG"], dpi=200)
