#!/usr/bin/env python3
"""Figures supplementaires 3 : energie vs points decodes (trisoup), octets positions/couleur G-PCC.
Usage: python3 src/figures_extra3.py trisoup gpcc_bytes"""
import glob, os, re, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = "results_all/final/figures"
os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.dpi": 200, "savefig.bbox": "tight"})
BLEU, ROUGE, GRIS, OR, VERT = "#1f4e79", "#c0504d", "#7f7f7f", "#d9a33c", "#4f9d4f"

def fit(x, y):
    b, a = np.polyfit(x, y, 1)
    r2 = 1 - np.sum((y - (a + b * x)) ** 2) / np.sum((y - y.mean()) ** 2)
    return a, b, r2

def trisoup():
    """Energie d'encodage selon le nombre de points decodes, options G-PCC (octree et trisoup)."""
    cfg = {"octree-predlift": (BLEU, "o"), "octree-raht": (BLEU, "s"),
           "trisoup-predlift": (ROUGE, "o"), "trisoup-raht": (ROUGE, "s")}
    d = []
    for k in cfg:
        t = pd.read_csv(f"results_options/{k}/processed/summary.csv")
        t["option"] = k; d.append(t)
    d = pd.concat(d)
    d["kpts"] = d.pts_dec / 1e3
    for col in ("E_enc", "E_dec"):
        for nom, m in (("tous", d.option.notna()), ("RAHT", d.option.str.endswith("raht")),
                       ("PredLift", d.option.str.endswith("predlift"))):
            s = d[m]; a, b, r2 = fit(s.kpts.values, s[col].values)
            print(f"{col} ~ pts_dec [{nom}] n={len(s)} : {a:.2f} J + {b:.4f} J/kpt, R2={r2:.3f}")
    s = d[d.option.str.endswith("raht")]
    a, b, r2 = fit(s.kpts.values, s.E_enc.values)
    fig, ax = plt.subplots(figsize=(6.4, 4))
    for k, (c, m) in cfg.items():
        e = d[d.option == k]
        ax.plot(e.kpts, e.E_enc, m, color=c, alpha=0.7, ms=4, label=k)
    xx = np.linspace(0, d.kpts.max() * 1.03, 50)
    ax.plot(xx, a + b * xx, "--", color=GRIS, label=f"RAHT : {a:.1f} + {b:.3f} J/kpt, R² = {r2:.2f}")
    ax.set_xlabel("Points décodés (milliers)"); ax.set_ylabel("Énergie nette d'encodage (J)")
    ax.legend(frameon=False, fontsize=8); ax.set_title("G-PCC : l'énergie suit le nombre de points décodés", fontsize=10)
    fig.savefig(f"{OUT}/fig_trisoup_energie_points.png"); plt.close(fig)

def gpcc_bytes():
    """Octets de positions et de couleur de G-PCC selon le nombre de points (facteur npts)."""
    s = pd.read_csv("results_factors/processed/summary.csv")
    s = s[(s.factor == "npts") & (s.codec == "gpcc")].set_index("level").pts_enc
    rows = []
    for lv in sorted(os.listdir("results_factors/raw/logs/npts"), key=int):
        for f in glob.glob(f"results_factors/raw/logs/npts/{lv}/gpcc/[0-9]*_enc.log"):
            txt = open(f, errors="ignore").read()
            p = re.search(r"positions bitstream size (\d+) B", txt, re.I)
            c = re.search(r"(?:colou?rs|attributes) bitstream size (\d+) B", txt, re.I)
            if p and c: rows.append((int(lv), int(p.group(1)), int(c.group(1))))
            else: print("lignes absentes dans", f, "|", [l for l in txt.splitlines() if "bitstream" in l.lower()][:4])
    d = pd.DataFrame(rows, columns=["level", "pos", "col"]).groupby("level").median()
    d["pts"] = [s[int(l)] for l in d.index]
    d["part_pos"] = 100 * d.pos / (d.pos + d.col)
    print(d.to_string())
    fig, ax = plt.subplots(figsize=(6.4, 4))
    ax.plot(d.pts / 1e3, d.pos / 1e3, "o-", color=BLEU, label="positions")
    ax.plot(d.pts / 1e3, d.col / 1e3, "s-", color=ROUGE, label="couleur")
    ax.set_xlabel("Points du nuage (milliers)"); ax.set_ylabel("Taille du flux (ko)")
    ax.set_ylim(0, None); ax.legend(frameon=False); ax.set_title("G-PCC : octets de positions et de couleur", fontsize=10)
    fig.savefig(f"{OUT}/fig_gpcc_octets_pos_couleur.png"); plt.close(fig)

if __name__ == "__main__":
    for k in (sys.argv[1:] or ["trisoup", "gpcc_bytes"]):
        globals()[k]()
    print("ok ->", OUT)
