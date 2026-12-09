#!/usr/bin/env python3
"""Figures supplementaires 2 : cout fixe V-PCC, plateau de frequence, validation a trois points.
Usage: python3 src/figures_extra2.py fixe palier valid   (ou une seule)"""
import os, re, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "results_all/final/figures"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})
BLEU, ROUGE, GRIS, OR, VERT = "#1f4e79", "#c0504d", "#7f7f7f", "#d9a33c", "#4f9d4f"
IDLE = 3.57
LAB = {"tous les CPU plafonnes": "tous les CPU plafonnés",
       "seul cpu2 plafonne": "seul cpu2 plafonné (1 essai)",
       "seul cpu2 plafonne, 3 repetitions": "seul cpu2 plafonné (3 répétitions)",
       "cpu2 plafonne a 2,0 GHz ; echantillonneur sur cpu3 NON plafonne": "échantillonneur sur cpu3 non plafonné",
       "cpu2 plafonne ; echantillonneur sur cpu3 plafonne a 2,0 GHz": "échantillonneur sur cpu3 plafonné à 2,0 GHz"}

def fixe():
    """V-PCC : energie d'encodage nette selon le nombre de points, droite et ordonnee a l'origine (cout fixe)."""
    s = pd.read_csv("results_factors/processed/summary.csv")
    v = s[(s.factor == "npts") & (s.codec == "vpcc")].sort_values("pts_enc")
    x, y = v.pts_enc.values / 1e6, v.E_enc.values
    (b, a), cov = np.polyfit(x, y, 1, cov=True) if len(x) > 2 else (np.polyfit(x, y, 1), np.zeros((2, 2)))
    ea = float(np.sqrt(cov[1, 1])) if cov.any() else float("nan")
    print(v[["level", "pts_enc", "E_enc"]].to_string(index=False))
    print(f"E = {a:.1f} (+/- {ea:.1f}) J + {b:.1f} J/Mpt x N ; part fixe a pleine taille = {100*a/y[-1]:.1f} %")
    fig, ax = plt.subplots(figsize=(6.4, 4))
    xx = np.linspace(0, x.max() * 1.05, 50)
    ax.plot(xx, a + b * xx, "--", color=GRIS, label="ajustement linéaire")
    ax.plot(x, y, "o", color=ROUGE, label="mesures (médianes)")
    ax.axhline(a, color=BLEU, lw=1); ax.text(0.01, a - 35, f"coût fixe ≈ {a:.0f} J ({100*a/y[-1]:.0f} % à pleine taille)", color=BLEU)
    ax.set_xlim(0, x.max() * 1.05); ax.set_ylim(0, y.max() * 1.15)
    ax.set_xlabel("Millions de points (sous-échantillonnage de Longdress)"); ax.set_ylabel("Énergie nette d'encodage (J)")
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("V-PCC : l'énergie est surtout fixe", fontsize=10)
    fig.savefig(f"{OUT}/fig_vpcc_cout_fixe.png"); plt.close(fig)

def lire_palier(path):
    """-> {section: {cap_MHz: [paquet_W, ...]}}, seulement les lignes sous charge."""
    sec, out = "?", {}
    for l in open(path, encoding="utf-8"):
        if l.startswith("=="): sec = l.strip("= \n"); continue
        m = re.search(r"charge=(\d) cap=(\d+)MHz .*paquet=([\d.]+)W", l)
        if m and m.group(1) == "1":
            out.setdefault(sec, {}).setdefault(int(m.group(2)), []).append(float(m.group(3)))
    return out

def palier():
    """Puissance du paquet selon le plafond de frequence, quatre configurations (fichiers palier_*.txt)."""
    d = "results_all/final/"
    cfg = []
    for f, couleur in (("palier_rapl_domaines.txt", BLEU), ("palier_cpu2_seul.txt", VERT), ("palier_echantillonneur.txt", ROUGE)):
        for sec, vals in lire_palier(d + f).items():
            cfg.append((f, sec, vals))
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    cols = [BLEU, VERT, ROUGE, OR, GRIS, "black"]
    for (f, sec, vals), c in zip(cfg, cols):
        caps = sorted(vals); m = [np.mean(vals[k]) for k in caps]
        print(f"{f} | {sec}: " + ", ".join(f"{k} MHz {x:.2f} W (n={len(vals[k])})" for k, x in zip(caps, m)))
        ax.plot(caps, m, "o-", color=c, label=LAB.get(sec, sec))
    ax.axhline(IDLE, color="black", ls=":", lw=1); ax.text(2900, IDLE + 0.15, "repos 3,57 W", fontsize=9)
    ax.set_xlabel("Plafond de fréquence appliqué (MHz)"); ax.set_ylabel("Puissance du paquet sous charge (W)")
    ax.legend(frameon=False, fontsize=8, loc="upper left"); ax.set_title("Puissance sous charge selon le plafond de fréquence", fontsize=10)
    fig.savefig(f"{OUT}/fig_palier_frequence.png"); plt.close(fig)

def valid():
    """Validation a trois points : erreur signee de l'interpolation (r2, r4 predits depuis r1, r3, r5)."""
    t = pd.read_csv("results_all/final/three_points_check.csv")
    groupes = [("E_enc", None, "Énergie\nd'encodage"), ("t_enc", None, "Temps\nd'encodage"),
               ("bpp", "D1", "Bits à\nD1 égal"), ("bpp", "Y", "Bits à\nY égal")]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    pos, lab = [], []
    rng = np.random.default_rng(0)
    for i, (g, q, nom) in enumerate(groupes):
        for j, (jeu, c) in enumerate((("statique", BLEU), ("dynamique", ROUGE))):
            e = t[(t.grandeur == g) & (t.jeu == jeu)]
            if q: e = e[e.qualite == q]
            x = i * 3 + j
            ax.plot(x + rng.uniform(-0.15, 0.15, len(e)), e.erreur_pct, "o", color=c, alpha=0.6, ms=4,
                    label=jeu if i == 0 else None)
            if len(e): ax.hlines(e.erreur_pct.median(), x - 0.3, x + 0.3, color="black", lw=2)
            print(f"{g} {q or ''} {jeu}: n={len(e)} médiane {e.erreur_pct.median():+.1f} % | |erreur| médiane {e.erreur_pct.abs().median():.1f} % max {e.erreur_pct.abs().max():.1f} %")
        pos.append(i * 3 + 0.5); lab.append(nom)
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xticks(pos); ax.set_xticklabels(lab); ax.set_ylabel("Erreur de l'interpolation (%, + : surestimation)")
    ax.legend(frameon=False); ax.set_title("Validation à trois points : erreur de l'interpolation (trait noir : médiane signée)", fontsize=10)
    fig.savefig(f"{OUT}/fig_validation_trois_points.png"); plt.close(fig)

if __name__ == "__main__":
    for k in (sys.argv[1:] or ["fixe", "palier", "valid"]):
        globals()[k]()
    print("ok ->", OUT)
