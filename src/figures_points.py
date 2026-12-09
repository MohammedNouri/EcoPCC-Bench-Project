#!/usr/bin/env python3
"""Influence du point de fonctionnement : D1, debit, temps, energie (statique), puis energie vs debit.
Usage: python3 src/figures_points.py"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "results_all/final/figures"; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})
COL = {"gpcc": "#1f4e79", "vpcc": "#c0504d", "draco": "#d9a33c"}
NOM = {"gpcc": "G-PCC", "vpcc": "V-PCC", "draco": "Draco"}

s = pd.read_csv("results_all/processed/summary_static.csv")
print("colonnes :", list(s.columns))
need = {"codec", "content", "rate", "bpp", "D1", "t_enc", "E_enc"}
if not need <= set(s.columns): raise SystemExit(f"colonnes manquantes : {need - set(s.columns)}")
s["codec"] = s.codec.str.lower()
inf = s[~np.isfinite(s.D1)]
print("D1 infini (exclu de la moyenne) :", inf[["codec","content","rate"]].values.tolist())
s["D1"] = s.D1.replace([np.inf, -np.inf], np.nan)
s["k"] = s.groupby(["codec", "content"]).rate.rank(method="dense").astype(int)   # 1 = debit le plus faible
print(s.groupby("codec").agg(n_points=("k", "max"), contenus=("content", "nunique")))

def gm(x): return float(np.exp(np.log(x).mean()))
agg = s.groupby(["codec", "k"]).agg(D1=("D1", "mean"), bpp=("bpp", gm), t=("t_enc", gm), E=("E_enc", gm)).reset_index()
print(agg.round(3).to_string(index=False))
agg.to_csv("results_all/final/points_fonctionnement.csv", index=False)

# figure A : quatre grandeurs selon le point
fig, axs = plt.subplots(2, 2, figsize=(8.5, 6.2), sharex=False)
for ax, (col, ylab, log) in zip(axs.flat, [("D1", "D1 (dB)", False), ("bpp", "Débit (bits par point source)", True),
                                           ("t_enc", "Temps d'encodage (s)", True), ("E_enc", "Énergie nette d'encodage (J)", True)]):
    for c, g in s.groupby("codec"):
        for _, h in g.groupby("content"):
            ax.plot(h.sort_values("k").k, h.sort_values("k")[col], "-", color=COL[c], alpha=0.18, lw=0.8)
        m = {"D1": "D1", "bpp": "bpp", "t_enc": "t", "E_enc": "E"}[col]
        a = agg[agg.codec == c]
        ax.plot(a.k, a[m], "o-", color=COL[c], lw=2, ms=4, label=NOM[c])
    ax.set_xlabel("Point de fonctionnement (1 = débit le plus faible)"); ax.set_ylabel(ylab)
    if log: ax.set_yscale("log")
    ax.set_xticks(sorted(s.k.unique()))
axs[0, 0].legend(frameon=False)
fig.suptitle("Influence du point de fonctionnement (statique ; trait épais : moyenne, traits fins : contenus)", fontsize=10)
fig.tight_layout(); fig.savefig(f"{OUT}/fig_points_quatre_grandeurs.png"); plt.close(fig)

# figure B : energie contre debit le long des points
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for c in agg.codec.unique():
    a = agg[agg.codec == c]
    ax.plot(a.bpp, a.E, "o-", color=COL[c], label=NOM[c])
    for _, r in a.iterrows(): ax.annotate(int(r.k), (r.bpp, r.E), textcoords="offset points", xytext=((0, 8) if int(r.k) % 2 else (0, -14)), ha="center", fontsize=8, color=COL[c])
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("Débit (bits par point source, moyenne géométrique)"); ax.set_ylabel("Énergie nette d'encodage (J)")
ax.legend(frameon=False); ax.set_title("Énergie contre débit le long des points de fonctionnement", fontsize=10)
fig.savefig(f"{OUT}/fig_points_energie_debit.png"); plt.close(fig)
print("ok ->", OUT)
