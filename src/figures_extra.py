#!/usr/bin/env python3
"""Figures supplementaires du compte rendu pratique.
Usage: python3 src/figures_extra.py perf cl     (ou une seule des deux)"""
import os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "results_all/final/figures"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})
BLEU, ROUGE, GRIS, OR = "#1f4e79", "#c0504d", "#bfbfbf", "#d9a33c"

def barres(ax, items, xmax):
    ax.barh([x[0] for x in items][::-1], [x[1] for x in items][::-1], color=[x[2] for x in items][::-1])
    for i, x in enumerate(items[::-1]):
        ax.text(x[1] + 0.8, i, f"{x[1]:g} %", va="center")
    ax.set_xlabel("Part des échantillons perf (%)"); ax.set_xlim(0, xmax)

def perf():
    """Profil perf : parts d'echantillons (valeurs du rapport, sections 9.9 et 9.10)."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 3.6))
    g = [("Construction arbre kd (nanoflann)", 12.5, ROUGE), ("Recherche voisins (nanoflann)", 29.9, ROUGE),
         ("recolourColour", 9.6, ROUGE), ("RAHT et voisins associés", 9.0, BLEU)]
    g.append(("Autres", round(100 - sum(x[1] for x in g), 1), GRIS))
    barres(a, g, 60)
    a.set_title("(a) G-PCC octree r03 : la recoloration pèse 52 %\n(74 % de la fenêtre de l'étape couleur)", fontsize=10)
    d = [("DynamicIntegerPointsKdTreeEncoder", 58, BLEU), ("KdTreeAttributesEncoder", 9, BLEU),
         ("PlyReader + PlyDecoder", 3, OR)]
    d.append(("Autres", 100 - sum(x[1] for x in d), GRIS))
    barres(b, d, 75)
    b.set_title("(b) Draco qp 9 : positions et couleur\ndans un même arbre kd", fontsize=10)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig_perf_profils.png"); plt.close(fig)

def cl():
    """Draco -cl : taille du flux et temps d'encodage (valeurs du rapport, section 9.3, Longdress)."""
    lev = [1, 2, 3, 4, 5, 6, 7, 10]
    size = {1: 1982517, 2: 1982517, 3: 1982517, 4: 1973626, 5: 1973626, 6: 1960199, 7: 1960199, 10: 1960199}
    tlo = {1: 0.26, 2: 0.28, 3: 0.28, 4: 0.28, 5: 0.28, 6: 0.44, 7: 0.44, 10: 0.44}
    thi = {1: 0.26, 2: 0.29, 3: 0.29, 4: 0.29, 5: 0.29, 6: 0.44, 7: 0.44, 10: 0.44}
    mesure = {3, 5, 7, 10}
    x = list(range(len(lev)))
    mid = [(tlo[l] + thi[l]) / 2 for l in lev]
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 3.8))
    a.plot(x, [size[l] / 1e6 for l in lev], "s-", color="black")
    a.set_ylabel("Taille du flux (Mo)")
    a.set_title("(a) Taille : trois valeurs (écart total 1,1 %), identique de -cl 6 à 10", fontsize=10)
    b.bar(x, mid, yerr=[[m - tlo[l] for m, l in zip(mid, lev)], [thi[l] - m for m, l in zip(mid, lev)]],
          color=[ROUGE if l in mesure else GRIS for l in lev], capsize=3)
    b.set_ylabel("Temps d'encodage (s)")
    b.set_title("(b) Temps : 0,26 s à -cl 1, 0,28–0,29 s de 2 à 5, 0,44 s dès 6", fontsize=10)
    for ax in (a, b):
        ax.set_xticks(x); ax.set_xticklabels([str(l) for l in lev]); ax.set_xlabel("Niveau -cl de Draco")
    b.text(0.02, 0.95, "rouge : énergie mesurée", transform=b.transAxes,
           va="top", fontsize=9, color=ROUGE)
    fig.tight_layout(); fig.savefig(f"{OUT}/fig_draco_cl_taille_temps.png"); plt.close(fig)

if __name__ == "__main__":
    for k in (sys.argv[1:] or ["perf", "cl"]):
        globals()[k]()
    print("ok ->", OUT)
