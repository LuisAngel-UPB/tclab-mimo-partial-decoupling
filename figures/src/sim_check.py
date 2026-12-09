"""Model-based checks for the review (M2, M3, M4, M6), 9 Dec 2026.
Plant: grey-box ODE (Eqs. 1-3) with parameters from NB07 sustitutos/<MODEL>_{S3,F2}.json at n = 4, 2, 1 pads or F.
MODEL = 'OE_entero' (cross-model evaluation: the designs were tuned on the PINN grey box) or 'PINN_entera_s0'
(check of this simulator against the NB08 costs). The FOPDT matrices were tried first and discarded: their apparent
dead times (up to 93 s) make every design far more oscillatory than on the kit.
Controllers: the exact discrete code run on the kit (NB09 Controller, PID class) with the constants of
NB08_out/controladores_NB09.json. Three steps of the protocol from equilibrium at (50, 50) degC (T_amb 28 degC), 1200 s
each; cost ell as on the kit (IAE/IAE0 + 0.1 TV(u filtered 20 s)/TV0, mean over the steps), noise-free, averaged over
input-gain corners delta in {-d, 0, d}^2. Outputs data/sim_check_<MODEL>.json.
Usage: python sim_check.py [repository root] [OE_entero | PINN_entera_s0]"""
import os, sys, json, math, itertools, copy, numpy as np, pandas as pd
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__)); TS = 1.0
CTRL = json.load(open(f"{P}/NB08_out/controladores_NB09.json"))
REF = json.load(open(f"{P}/NB08_out/referencias_B0.json"))
MODEL = sys.argv[2] if len(sys.argv) > 2 else "OE_entero"
SUR = sys.argv[3] if len(sys.argv) > 3 else os.path.join(P, "NB07_out", "sustitutos")
from scipy.linalg import expm
def plant(m):
    fam = "F2" if m == "F" else "S3"; f = f"{SUR}/{MODEL.replace('_s0', '')}_{fam}{'_s0' if MODEL.endswith('_s0') else ''}.json"
    J = json.load(open(f)); p = J["params"]; a1, a2 = J["alpha_Q"]
    if m == "F":
        Ga, Gc, Ch, ts = p["Ga"], p["Gc"], p["Ch"], p["ts"]
        A = np.array([[-(Ga + Gc) / Ch, Gc / Ch, 0, 0], [Gc / Ch, -(Ga + Gc) / Ch, 0, 0], [1 / ts, 0, -1 / ts, 0], [0, 1 / ts, 0, -1 / ts]])
        B = np.array([[a1 / Ch, 0], [0, a2 / Ch], [0, 0], [0, 0]])
    else:
        n = {"C4": 4, "C2": 2, "C1": 1}[m]
        g1, g2 = 1 / (p["R0_1"] + n * p["Rp"]), 1 / (p["R0_2"] + n * p["Rp"]); Ga, Gs, Ch, Cs, ts = p["Ga"], p["Gs"], p["Ch"], p["Cs"], p["ts"]
        A = np.array([[-(Ga + g1) / Ch, 0, g1 / Ch, 0, 0], [0, -(Ga + g2) / Ch, g2 / Ch, 0, 0], [g1 / Cs, g2 / Cs, -(g1 + g2 + Gs) / Cs, 0, 0],
                      [1 / ts, 0, 0, -1 / ts, 0], [0, 1 / ts, 0, 0, -1 / ts]])
        B = np.array([[a1 / Ch, 0], [0, a2 / Ch], [0, 0], [0, 0], [0, 0]])
    nx = A.shape[0]; E = expm(np.block([[A, B], [np.zeros((2, nx + 2))]]) * TS)
    Ad, Bd = E[:nx, :nx], E[:nx, nx:]; K = (np.linalg.solve(np.eye(nx) - Ad, Bd))[-2:]
    return dict(Ad=Ad, Bd=Bd, K=K)
class Controller:   # PID branch of NB09 (cell 3), unchanged
    def __init__(self, d):
        g = lambda k: np.array(d[k], float)
        self.Kp, self.Ki, self.Kd, self.b, self.Kt, self.Tf, self.c = g('Kp'), g('Ki'), g('Kd'), g('b'), g('Kt'), g('Tf'), g('c')
        dec = d['desacoplador']; kap = g('kappa')
        self.gdec = -kap * np.array([dec['k12'], dec['k21']])
        self.dd = [max(1, int(round(dec['theta12'] / TS))), max(1, int(round(dec['theta21'] / TS)))]
        self.ad = np.exp(-TS / g('d')); self.rat = g('n') / g('d')
    def start(self, r, y, u_now):
        self.df = np.zeros(2); self.wprev = self.c * r - y; self.I = np.zeros(2)
        self.ubuf = [np.array(u_now, float)] * (max(self.dd) + 1); self.xd = np.array(u_now[::-1], float)
        v_now = np.array(u_now, float) - self.gdec * np.array([u_now[1], u_now[0]])
        self.bias = v_now - self.Kp * (self.b * r - y)
    def __call__(self, r, y):
        e = r - y; h = TS; w = self.c * r - y
        self.df = self.Tf / (self.Tf + h) * self.df + self.Kd / (self.Tf + h) * (w - self.wprev); self.wprev = w
        v = self.bias + self.Kp * (self.b * r - y) + self.I + self.df
        wdec = np.array([self.ubuf[-self.dd[0]][1], self.ubuf[-self.dd[1]][0]])
        self.xd = self.ad * self.xd + (1 - self.ad) * wdec
        u = v + self.gdec * (self.rat * wdec + (1 - self.rat) * self.xd)
        us = np.clip(u, 0.0, 100.0); et = e + self.Kt * (us - u)
        self.I = self.I + h * self.Ki * et
        self.ubuf.append(us); self.ubuf = self.ubuf[-(max(self.dd) + 2):]
        return us
def simulate(d, G, m, delta=(0, 0), Tamb=28.0, TB=50.0, T=1200):
    K = G["K"]
    u0 = np.linalg.solve(K * (1 + np.array(delta))[None, :], [TB - Tamb] * 2)
    ref = REF[m]["T1800"]; a_tv = math.exp(-TS / 20.0); ells = []
    for st in [(1, 0), (0, 1), (2, 2)]:
        C = Controller(d); y = np.array([TB, TB]); C.start(np.array([TB, TB]), y, u0)
        # channel states (deviation from equilibrium), delays as input buffers
        x = np.zeros(G["Ad"].shape[0])
        iae = np.zeros(2); tv = np.zeros(2); uf = u0.copy()
        for k in range(T):
            r = np.array([TB, TB]) + (np.array(st) if k >= 10 else 0)
            u = C(r, y); du = (u - u0) * (1 + np.array(delta))
            x = G["Ad"] @ x + G["Bd"] @ du
            y = TB + x[-2:]
            iae += np.abs(r - y) * TS; un = a_tv * uf + (1 - a_tv) * u; tv += np.abs(un - uf); uf = un
        ells.append((iae / np.array(ref["IAE0"])).sum() + 0.1 * (tv / np.array(ref["TV0"])).sum())
    return float(np.mean(ells))
def cost(d, m, dbar=0.15):
    G = plant(m); return float(np.mean([simulate(d, G, m, dl) for dl in itertools.product([-dbar, 0, dbar], repeat=2)]))
out = {}
grid = ["k12=0", "k12=0.25", "k12=0.5", "k12=0.75", "k12=1"]
FAST = MODEL.endswith("_s0")
for m in ["F", "C4", "C2", "C1"]:
    o = {}
    for dz in grid + ["P", "FS"]:
        o[dz] = cost(CTRL[f"{m}|{dz}-PID"], m)
    dP = copy.deepcopy(CTRL[f"{m}|P-PID"]); dP["kappa"][1] = 0.0; o["P_k21=0"] = cost(dP, m)
    if FAST: out[m] = o; print(m, {k: round(v, 3) for k, v in o.items()}); continue
    o["nominal"] = {dz: cost(CTRL[f"{m}|{dz}-PID"], m, 0.0) for dz in grid}
    o["dbar_sweep"] = {f"{db:g}": {dz: cost(CTRL[f"{m}|{dz}-PID"], m, db) for dz in grid} for db in [0.05, 0.1, 0.2]}
    out[m] = o; print(m, {k: (round(v, 3) if isinstance(v, float) else '') for k, v in o.items()})
# M3: crossed designs, PID of one grade with the decoupler grade of another (C4 and C1)
cross = {}
for m in ([] if FAST else ["C4", "C1"]):
    tab = {}
    for pid in grid:
        for dec in grid:
            d = copy.deepcopy(CTRL[f"{m}|{pid}-PID"]); s = CTRL[f"{m}|{dec}-PID"]
            for k_ in ["kappa", "n", "d", "desacoplador"]: d[k_] = copy.deepcopy(s[k_])
            tab[f"{pid}|{dec}"] = cost(d, m)
    cross[m] = tab; print(m, "cross done")
out["cross"] = cross
json.dump(out, open(os.path.join(H, "data", f"sim_check_{MODEL}.json"), "w"), indent=1)
