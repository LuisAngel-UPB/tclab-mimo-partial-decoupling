"""Builds data/kit_runs.csv (one row per closed-loop run of the NB09 hardware campaign, 9 Dec 2026).
Sources: NB09_out/<assembly>/metricas_<assembly>_por_corrida.csv (cost ell of each run, pesos A) and the raw run files in
NB09_out/<assembly>/corridas/ (transient IAE = sum over both outputs and the three steps of |r-T| in the first 400 s).
Usage: python build_kit_data.py [repository root]"""
import sys, os, re, pandas as pd
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
MOUNTS = ["C4", "C2", "C1", "F"]
# lambda11 measured in the campaign condition (NB05): F 3 Dec, C4 20 Nov, C2 30 Nov (remount), C1 30 Nov (remount)
LAM = {"F": 1.22, "C4": 1.98, "C2": 2.83, "C1": 3.10}
kp = pd.read_csv(f"{P}/NB08_out/kappa_por_montaje.csv").set_index("montaje")
kg = pd.read_csv(f"{P}/NB08_out/kappa12_rejilla_por_montaje.csv").set_index("montaje")
ELLP_SIM = {"F": 1.383, "C4": 2.04, "C2": 2.124, "C1": 1.931}  # NB08 learned P-PID (Table 4)
rows = []
for m in MOUNTS:
    met = pd.read_csv(f"{P}/NB09_out/{m}/metricas_{m}_por_corrida.csv")
    if m == "C4":
        met = met.rename(columns={"b": "bloque", "dis": "diseno"})
    runs_dir = os.path.join(P, "NB09_out", m, "corridas")
    for _, r in met.iterrows():
        dis = r.diseno.split("|")[-1]
        fn = [n for n in sorted(os.listdir(runs_dir)) if re.match(rf"{int(r.id):02d}_{m}_", n)][0]
        d = pd.read_csv(os.path.join(runs_dir, fn))
        tr = 0.0
        for st in ["r1+1", "r2+1", "ambas+2"]:
            g = d[d.fase == st].iloc[:400]
            tr += (g.r1 - g.T1).abs().sum() + (g.r2 - g.T2).abs().sum()
        if dis == "P-PID":
            k12, k21, es = kp.loc[m, "kappa12_P"], kp.loc[m, "kappa21_P"], ELLP_SIM[m]
        else:
            k12 = float(dis.split("=")[1].split("-")[0]); k21 = 0.0
            es = kg.loc[m, f"ell(κ12={k12:g})"] if f"ell(κ12={k12:g})" in kg.columns else kg.loc[m, f"ell(κ12={k12})"]
        exc = isinstance(r.get("excluida", None), str)
        ses = ("A" if r.id <= 5 else "B") if m == "F" else str(min(int(r.bloque), 2))  # C2 run 12 (27 Nov, evening) repeats the excluded run 06 of block 2
        rows.append(dict(montaje=m, lambda11=LAM[m], id=int(r.id), bloque=int(r.bloque), sesion=ses, diseno=dis,
                         kappa12=round(k12, 3), kappa21=round(k21, 3), ell=round(r.ell, 3), ell_sim=round(es, 4),
                         IAE_tr=round(tr, 1), excluida=exc))
out = pd.DataFrame(rows)
out.to_csv(os.path.join(H, "data", "kit_runs.csv"), index=False)
print(out.to_string())
