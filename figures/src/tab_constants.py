"""Table 6 (controller constants run on the kit) and supplementary Table S1 (all 24 hardware designs).
Source: NB08_out/controladores_NB09.json (the file NB09 loads). Writes ../tab_constants.tex (LaTeX rows for
kappa12 = 0.75 and the learned P at each assembly) and data/constantes_kit_S1.csv (all grid designs and P).
Usage: python tab_constants.py [repository root]"""
import os, sys, json, pandas as pd
P = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")  # repository root
H = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(f"{P}/NB08_out/controladores_NB09.json"))
rows = []
for m in ["F", "C4", "C2", "C1"]:
    for dz in ["k12=0", "k12=0.25", "k12=0.5", "k12=0.75", "k12=1", "P"]:
        d = C[f"{m}|{dz}-PID"]; dec = d["desacoplador"]
        for i in range(2):
            j = 1 - i; path = f"{i + 1}{j + 1}"
            rows.append(dict(assembly=m, design=dz.replace("k12=", "kappa12="), loop=i + 1,
                Kp=d["Kp"][i], Ki=d["Ki"][i], Kd=d["Kd"][i], b=d["b"][i], Kt=d["Kt"][i], Tf=d["Tf"][i], c=d["c"][i],
                kappa=d["kappa"][i], k=dec[f"k{path}"], theta=dec[f"theta{path}"], n=d["n"][i], d=d["d"][i]))
S = pd.DataFrame(rows); S.to_csv(os.path.join(H, "data", "constantes_kit_S1.csv"), index=False, float_format="%.6g")
f = lambda x, n=3: f"{x:.{n}g}" if abs(x) < 1000 else f"{x:.0f}"
lines = []
for m in ["F", "C4", "C2", "C1"]:
    for dz, lab in [("kappa12=0.75", r"$\kappa_{12}{=}0.75$"), ("P", "P")]:
        g = S[(S.assembly == m) & (S.design == dz)]
        for _, r in g.iterrows():
            first = r.loop == 1
            dec = (f"{r.kappa:.2f} & {f(r.k)} & {r.theta:.0f} & {f(r.n)} & {f(r.d)}" if r.kappa > 0
                   else r"0 & -- & -- & -- & --")
            lines.append((f"{m} & {lab}" if first else " & ") + f" & {r.loop} & {f(r.Kp)} & {f(r.Ki)} & {f(r.Kd)} & {r.b:.2f} & "
                         f"{f(r.Kt)} & {r.Tf:.1f} & {r.c:.2f} & {dec} \\\\")
        lines.append(r"\addlinespace[1pt]")
open(os.path.join(H, "..", "tab_constants.tex"), "w").write("\n".join(lines[:-1]) + "\n")
print("\n".join(lines))
