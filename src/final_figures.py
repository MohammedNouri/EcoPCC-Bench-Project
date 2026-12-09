#!/usr/bin/env python3
"""Figures finales EcoPCC-Bench -> results_all/final/figures"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import plot_results2 as P
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent; FIG = ROOT / "results_all/final/figures"; FIG.mkdir(parents=True, exist_ok=True); REF = 3.57
S = pd.read_csv(ROOT / "results_all/processed/summary_static.csv"); D = pd.read_csv(ROOT / "results_all/processed/summary_dyn.csv")
LS = pd.read_csv(ROOT / "results_all/final/levels_static.csv"); LD = pd.read_csv(ROOT / "results_all/final/levels_dyn.csv")
P.COL.update({"vpcc_ai": "tab:orange", "vpcc_ra": "tab:red", "vpcc_ld": "tab:purple"}); P.MK.update({"vpcc_ai": "v", "vpcc_ra": "s", "vpcc_ld": "D"})
P.LAB.update({"vpcc_ai": "V-PCC All-Intra", "vpcc_ra": "V-PCC Random-Access", "vpcc_ld": "V-PCC Low-Delay"})

(FIG / "rd_static").mkdir(exist_ok=True); (FIG / "rd_dyn").mkdir(exist_ok=True)
P.fig_rd(S, ["longdress_1300", "basketball_11", "shiva_10", "arco_10"], ["gpcc", "vpcc", "draco"], FIG / "rd_static")
P.fig_rd(D, ["longdress", "soldier", "loot", "redandblack"], ["gpcc", "draco", "vpcc_ai", "vpcc_ld", "vpcc_ra"], FIG / "rd_dyn")

def grouped(ax, T, paire, qual, metric, title):
    g = T[(T.paire == paire) & (T.qualite == qual)].groupby(["famille", "niveau"])[metric].agg(P.gmean).unstack("niveau")
    g = g[[c for c in ("bas", "moyen", "haut") if c in g.columns]]; x = np.arange(len(g)); w = 0.26
    for i, c in enumerate(g.columns): ax.bar(x + (i - 1) * w, g[c], w, label=c)
    ax.set_xticks(x); ax.set_xticklabels([f.replace(" (", "\n(") for f in g.index], fontsize=7); ax.set_yscale("log")
    ax.axhline(1, c="k", lw=.8); ax.set_title(title, fontsize=9); ax.grid(alpha=.3, axis="y", which="both")
fig, axes = plt.subplots(2, 2, figsize=(12, 8))
for j, p in enumerate(("vpcc/gpcc", "draco/gpcc")):
    grouped(axes[0][j], LS, p, "D1", "r_bpp", f"Bits : {p}, a D1 egal"); grouped(axes[1][j], LS, p, "D1", "r_E_enc", f"Energie d'encodage : {p}, a D1 egal")
axes[0][0].legend(title="niveau de qualite", fontsize=7); fig.tight_layout(); fig.savefig(FIG / "levels_bars.png", dpi=150); plt.close(fig)

X = LD[(LD.qualite == "D1") & (LD.niveau == "moyen") & LD.paire.isin(["vpcc_ra/vpcc_ai", "vpcc_ld/vpcc_ai"])]
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
for ax, m, t in ((axes[0], "r_bpp", "Bits a D1 egal (niveau moyen) : < 1 = moins de bits"), (axes[1], "r_E_enc", "Energie d'encodage : > 1 = plus d'energie")):
    g = X.pivot_table(index="content", columns="paire", values=m); x = np.arange(len(g))
    for i, c in enumerate(g.columns): ax.bar(x + (i - .5) * .38, g[c], .38, label=c.split("/")[0])
    ax.set_xticks(x); ax.set_xticklabels(g.index); ax.axhline(1, c="k", lw=.8); ax.set_title(t, fontsize=9); ax.grid(alpha=.3, axis="y")
axes[0].legend(title="par rapport a All-Intra"); fig.tight_layout(); fig.savefig(FIG / "dyn_temporal_gain.png", dpi=150); plt.close(fig)

parts = []
for d in ["results", "results_ext", "results_draco", "results_soldier", "results_owlii", "results_rb", "results_dyn"]:
    r = pd.read_csv(ROOT / d / "raw/runs.csv"); parts.append(r[(r.phase == "enc") & (r.wall_s > 0.3)][["codec", "wall_s", "energy_raw_j"]])
A = pd.concat(parts); A["E"] = (A.energy_raw_j - REF * A.wall_s).clip(lower=0.01); A["grp"] = A.codec.str.replace(r"_.*", "", regex=True)
fig, ax = plt.subplots(figsize=(7, 5.5))
for c, col in (("draco", "tab:green"), ("gpcc", "tab:blue"), ("vpcc", "tab:red")):
    g = A[A.grp == c]; ax.scatter(g.wall_s, g.E, s=6, c=col, alpha=.5, label=f"{c} ({len(g)} executions)")
tt = np.logspace(-0.5, 3.6, 10)
for w in (10, 12, 13): ax.plot(tt, w * tt, "k--", lw=.7)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Temps d'encodage (s)"); ax.set_ylabel("Energie nette du paquet (J), repos 3,57 W"); ax.grid(alpha=.3, which="both")
ax.set_title("Energie = puissance x temps (lignes : 10, 12 et 13 W)"); ax.legend(); fig.tight_layout(); fig.savefig(FIG / "energy_vs_time.png", dpi=150); plt.close(fig)

F = pd.read_csv(ROOT / "results_factors/raw/runs.csv"); F = F[F.phase == "enc"].copy(); F["E"] = (F.energy_raw_j - REF * F.wall_s).clip(lower=0)
CC = (("draco", "tab:green"), ("gpcc", "tab:blue"), ("vpcc", "tab:red"))
fig, axes = plt.subplots(2, 2, figsize=(12, 8.5))
ax = axes[0][0]; n = F[F.factor == "npts"].groupby(["codec", "level"]).agg(E=("E", "median"), pts=("pts", "first")).reset_index()
for c, col in CC:
    d = n[n.codec == c].sort_values("pts"); ax.plot(d.pts / 1e6, d.E, "o-", c=col, label=c)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlabel("Millions de points (sous-echantillon aleatoire de Longdress)"); ax.set_ylabel("Energie nette d'encodage (J)")
ax.set_title("(a) Nombre de points", fontsize=9); ax.legend(); ax.grid(alpha=.3, which="both")
ax = axes[0][1]; fr = F[F.factor == "freq"].copy(); fr["MHz"] = fr.level.astype(int) / 1000; g = fr.groupby(["codec", "MHz"]).energy_raw_j.median().reset_index()
for c, col in CC:
    d = g[g.codec == c]; ax.plot(d.MHz, d.energy_raw_j / d.energy_raw_j.max(), "o-", c=col, label=c)
ax.set_xlabel("Plafond de frequence (MHz)"); ax.set_ylabel("Energie brute du paquet / valeur au maximum"); ax.set_title("(b) Frequence : minimum vers 2,0 GHz", fontsize=9); ax.legend(); ax.grid(alpha=.3)
FC = np.array([[800, 3.53, 3.52, .25], [1200, 3.53, 3.52, .26], [1600, 3.52, 3.55, .28], [2000, 3.52, 3.58, .31], [2200, 3.54, 6.33, 3.05], [2400, 3.55, 6.72, 3.43],
               [2600, 3.58, 7.26, 3.97], [2800, 3.57, 8.10, 4.80], [3200, 3.60, 9.25, 5.93], [3600, 3.63, 12.30, 8.97], [4000, 3.65, 16.37, 13.00]])
ax = axes[1][0]
ax.plot(FC[:, 0], FC[:, 2], "o-", c="tab:red", label="paquet (1 coeur sature)"); ax.plot(FC[:, 0], FC[:, 3], "s-", c="tab:orange", label="coeurs"); ax.plot(FC[:, 0], FC[:, 1], "--", c="gray", label="repos")
ax.set_xlabel("Frequence mesuree du coeur (MHz)"); ax.set_ylabel("Puissance (W)"); ax.set_title("(c) Test sans codec : palier entre 2,0 et 2,2 GHz", fontsize=9); ax.legend(); ax.grid(alpha=.3)
ax = axes[1][1]; c = F[F.factor == "cl"].groupby("level").agg(E=("E", "median"), by=("bytes", "first")).reset_index().sort_values("level")
ax.plot(c.level, c.E, "o-", c="tab:green"); ax.set_xlabel("Niveau -cl de Draco"); ax.set_ylabel("Energie nette d'encodage (J)", color="tab:green")
ax2 = ax.twinx(); ax2.plot(c.level, c.by / 1e6, "s--", c="k"); ax2.set_ylabel("Flux (Mo)"); ax.set_title("(d) Niveau de compression de Draco", fontsize=9); ax.grid(alpha=.3)
fig.tight_layout(); fig.savefig(FIG / "energy_factors.png", dpi=150); plt.close(fig)
print(sorted(f"{p.parent.name}/{p.name}" for p in FIG.rglob("*.png")))
