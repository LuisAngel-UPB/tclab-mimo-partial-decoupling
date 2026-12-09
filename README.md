# tclab-mimo-partial-decoupling

Data and code for the paper

> L. Angel, *Learning how much to decouple: joint gradient tuning of a partial inverted decoupler and PID-type controllers through physics-informed surrogates*, submitted to ISA Transactions.

The repository contains every measurement taken on the hardware (open-loop identification and closed-loop campaign), the identified surrogates, the tuned controllers, the four Jupyter notebooks that produced them, and the scripts that rebuild the figures and tables of the paper from those files.

## What the work does

A two-input two-output temperature control laboratory (TCLab) is controlled with two 2-DOF PID loops and a partial inverted decoupler whose grade on each cross path, κ12 and κ21 ∈ [0, 1], is tuned jointly with the PID constants by gradient descent through a differentiable closed loop of a grey-box surrogate. The surrogate is identified with a physics-informed network, and its coupling enters as a pad conductance. The thermal coupling of the kit is set physically, which gives four coupling levels. The two-pad assembly is not used for training and serves as an out-of-sample test. On hardware, a grid over κ12 at the four assemblies locates the grade that minimizes the closed-loop cost.

## Hardware

* **TCLab**: Arduino Leonardo, firmware 2.0.1, Python package `tclab` 1.0.0. Two transistor heaters (inputs `Q1`, `Q2`, 0–100 %) and two temperature sensors (`T1`, `T2`, °C), sampled at 1 s.
* **Safety**: any temperature above 85 °C switches both heaters off (sensor adhesive limit). The heater supply goes to the heater connector, never to the Arduino jack. The transistor tabs share the heater supply line, so the electrical checks in section 0 of NB05 (tab to heat sink and heat sink to ground must be open) must be repeated after every change of pads.
* **Assemblies** (coupling levels). λ11 is the steady-state relative gain from open-loop steps.

| Label | Assembly | Pads per tab | λ11 (Table of levels) | λ11 (closed-loop campaign) |
|---|---|---|---|---|
| F | Factory kit, one heat sink per transistor | – | 1.16 (`factory_ref/`, 6 Nov 2026) | 1.22 (`NB05_out/F_factory`, 3 Dec) |
| C4 | Common finned aluminium heat sink, 3 cm long | 4 | 1.98 (`NB05_out/C4_4pads`, 20 Nov) | 1.98 (same) |
| C2 | Common heat sink, 3 cm (unseen assembly) | 2 | 2.87 (`NB05_out/C2_2pads`, 18 Nov) | 2.83 (`NB05_out/C2_2pads_remount`, 30 Nov) |
| C1 | Common heat sink, 3 cm | 1 | 3.24 (`NB05_out/C1_1pad`, 17 Nov) | 3.10 (`NB05_out/C1_1pad_remount`, 30 Nov) |

`NB05_out/C4_4pads_repeat` repeats the C4 steps without remounting (repeatability of the gains). Photos of the assemblies are in `figures/src/photos/`.

## Repository layout

The notebooks use paths relative to the repository root, so they run from there without changes.

```
NB05_caracterizacion_acoplamiento.ipynb   open-loop tests E1/E2/E3 on the kit, FOPDT 2x2, λ11, physical models
NB07_sustitutos_MIMO.ipynb                identification ablation: FOPDT, OE (integer/fractional), PINN, fPINN (CPU only)
NB08_sintonia_kappa.ipynb                 joint gradient tuning of κ and 2-DOF PID / FOPID on the surrogates (CPU only)
NB09_kappa_kit.ipynb                      closed-loop campaign on the kit: κ12 grid and learned P-PID per assembly

factory_ref/        factory kit, open-loop experiments A, B (steps) and C (validation), 6 Nov 2026
NB05_out/<assembly>/  E1.csv, E2.csv, E3.csv (raw), metadatos.json, tabla_fopdt.csv, comparacion_*.csv,
                      modelo_fisico.json, modelo_3nodos.json, tabla_fraccionario.csv, validacion_E3.csv, veredicto.*
NB07_out/           tabla_identificacion.csv, resultados_identificacion.csv, sustitutos/*.json (surrogates loaded by NB08)
NB08_out/           controladores_NB09.json (all designs run on the kit), referencias_B0.json, tabla_disenos.csv,
                    kappa_por_montaje.csv, kappa12_rejilla_por_montaje.csv, barrido_kappa_lambda.csv,
                    ablacion_kappa.csv, resultados_sintonia.json, cadenas/ (optimization chains, used to resume)
NB09_out/<F|C4|C2|C1>/
    corridas/NN_<assembly>_<design>.csv   raw closed-loop runs (one file per controller run)
    verificacion/                         assembly check before each session (verif_<date>.csv/.json, verificaciones.csv,
                                          referencia.json)
    plan.json, costos_corridas.csv, kappa12_kit.json, metricas_<assembly>_por_corrida.csv
figures/src/        scripts for the figures and tables, their input data (data/) and photos (photos/)
supplementary/      S1_controller_constants_kit.csv (constants of the 24 designs run on the kit)
```

Variable names, column names and comments inside the notebooks are in Spanish. The main terms are: *montaje* = assembly, *corrida* = run, *bloque* = repetition block, *diseño* = design, *fábrica* = factory, *rejilla* = grid, *sustituto* = surrogate, *desacoplador* = decoupler.

## Data dictionary

**Open-loop runs** (`factory_ref/exp*.csv`, `NB05_out/*/E*.csv`): `time` (s), `Q1`, `Q2` (heater inputs, %), `T1`, `T2` (°C), `t_real` (wall-clock time from the start, s), and, in `NB05_out`, `fase` (phase: `calienta` = heating, `enfria` = cooling). In `factory_ref/`, A and B are staircases of steps (0, 15, 35, 55 %) on heater 1 and heater 2 respectively (45 min each), and C is a 60-min validation sequence on heater 1 whose plan is in `plan_expC.csv`. Each experiment starts from thermal equilibrium with the ambient. E1 steps heater 1 with heater 2 off and then records the cooling. E2 does the same with heater 2. E3 applies simultaneous, uncorrelated APRBS to both heaters.

**Closed-loop runs** (`NB09_out/*/corridas/*.csv`): `t` (s), `fase`, `r1`, `r2` (references, °C), `T1`, `T2` (°C), `Q1`, `Q2` (%). The phases are `asienta` (settling at 50 °C), `r1+1`, `r2+1`, `ambas+2` (steps of +1 °C in r1, +1 °C in r2 and +2 °C in both, 1200 s each), and `vuelta_*` (600 s back to the base, not used in the cost). The file name gives the run id, the assembly and the design: `k12=<grade>-PID` is the grid design with κ21 = 0, and `P-PID` is the design with both grades learned.

**Per-run metrics** (`metricas_<assembly>_por_corrida.csv`): run id, block, design, grades, settling flag, surrogate cost `ell_sim`, IAE per output and step, hardware cost `ell`, sensor noise floor `e_piso`, and an `excluida` column. At C2, run 06 was disturbed externally on 27 Nov and is excluded. Run 12 repeats that design, so C2 has 13 run files and 12 runs enter the analysis (48 in total over the four assemblies).

## Reproducing the figures and tables

Install the requirements (`pip install -r requirements.txt`) and run the scripts from any folder. Each one finds the repository root by itself, or takes it as its first argument. The figures are written to `figures/`.

| Paper item | Script | Inputs |
|---|---|---|
| Fig. 1, proposed scheme | `figures/src/fig_scheme.tex` (standalone TikZ, `pdflatex fig_scheme.tex`) | – |
| Fig. 2, apparent RGA vs κ | `figures/src/fig_rga_kappa.py` | gains written in the script (from `factory_ref/` and `NB05_out/*/tabla_fopdt.csv`) |
| Fig. 3, assemblies | `figures/src/fig_setup.py` | `figures/src/photos/` |
| Fig. 4, open-loop validation on E3 | `figures/src/fig_id.py` | `figures/src/data/E3_*.csv`, `fopdt_*.csv` (copies from `NB05_out/`), `OE_entero_S3.json` (from `NB07_out/sustitutos/`) |
| Fig. 5, optimal grades vs λ11 | `figures/src/fig_kappa.py` | `data/barrido_kappa_lambda.csv`, `data/kappa_por_montaje.csv` (copies from `NB08_out/`), `data/kit_runs.csv` |
| Fig. 6, hardware cost vs κ12 | `figures/src/fig_kit_kappa.py` | `data/kit_runs.csv` |
| Figs. 7 and 8, closed-loop responses and inputs | `figures/src/fig_time.py`, `fig_time_u.py` | `NB09_out/*/corridas/` |
| Table of controller constants and supplementary S1 | `figures/src/tab_constants.py` (writes `figures/tab_constants.tex` and `data/constantes_kit_S1.csv` = `supplementary/S1_controller_constants_kit.csv`) | `NB08_out/controladores_NB09.json` |
| Table of hardware results (optimal grade per assembly) | `figures/src/build_kit_data.py`, then `kit_summary.py` (writes `data/kit_summary.csv`) | `NB09_out/*/metricas_*`, `NB09_out/*/corridas/`, `NB08_out/kappa*.csv` |
| Table of coupling levels | NB05 outputs | `NB05_out/*/tabla_fopdt.csv`, `comparacion_acoplamiento.csv` |
| Tables of surrogate parameters and identification ablation | NB07 outputs | `NB07_out/sustitutos/*.json`, `NB07_out/tabla_identificacion.csv` |
| Table of learned grades and cost on the surrogates | NB08 outputs | `NB08_out/kappa_por_montaje.csv`, `tabla_disenos.csv`, `ablacion_kappa.csv` |

`figures/src/fig_cl.py` draws an extra figure (C1 detail, step in r1) that is not in the paper.

Order: `build_kit_data.py` → `kit_summary.py` → the remaining scripts. Running `build_kit_data.py`, `kit_summary.py` and `tab_constants.py` on this repository reproduces `data/kit_runs.csv`, `data/kit_summary.csv`, `data/constantes_kit_S1.csv` and the table of constants exactly.

## Re-running the notebooks

Run Jupyter from the repository root.

* **NB05** (kit). `ACQUIRE = False` and `CONFIG = '<assembly folder>'` re-analyse the stored CSV files without the kit. `HW = 'sim'` runs everything on a simulated kit. On the kit, set `PORT` (for example `'COM3'` on Windows, `'/dev/ttyACM0'` on Linux, or `None` for auto-detection) and set `CHECK_ELECTRICO = True` only after the checks in section 0.
* **NB07** (CPU, PyTorch). `MODE = 'quick'` checks that it runs in a few minutes, and `MODE = 'full'` is the paper run (about 40 min on 4 cores). It reads `factory_ref/` and `NB05_out/{C4_4pads, C2_2pads, C1_1pad}` and writes `NB07_out/`.
* **NB08** (CPU, PyTorch). It reads `NB07_out/sustitutos/` and writes `NB08_out/`. `MODE = 'full'` takes about 2–3 h on 4 cores. Chains already stored in `NB08_out/cadenas/` are reused, so a full run on this repository only rebuilds the tables.
* **NB09** (kit). It reads `NB08_out/controladores_NB09.json` and `referencias_B0.json`. With `ACQUIRE = False` it re-analyses the runs stored in `NB09_out/<MONTAJE>/`. To run a new campaign on the kit, move or rename the existing `NB09_out/<MONTAJE>/` first, because the notebook resumes the stored `plan.json`. `HW = 'sim'` tests it without the kit.

On Windows with Anaconda and PyTorch, the notebooks set `KMP_DUPLICATE_LIB_OK=TRUE` before importing torch.

## Requirements

Python ≥ 3.9. See `requirements.txt`. `torch` is needed only for NB07 and NB08, and `tclab` only for NB05 and NB09 on the kit.

## License

* Code (notebooks and scripts): MIT, see `LICENSE`.
* Data (all CSV and JSON files, photos and figures): Creative Commons Attribution 4.0 International (CC BY 4.0), see `LICENSE-DATA`.

## Citation

If you use the data or code, please cite the paper (reference to be added on publication) and this repository (`CITATION.cff`).

Author: Luis Angel, Universidad Pontificia Bolivariana, Bucaramanga, Colombia. ORCID [0000-0002-9156-9547](https://orcid.org/0000-0002-9156-9547).
