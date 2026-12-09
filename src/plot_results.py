#!/usr/bin/env python3
"""Courbes EcoPCC-Bench a partir de results/processed/summary.csv.
Sorties : <out>/rd_curves.png, cost_curves.png, tradeoff.png et processed/comparison_equal_quality.csv"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
COL = {"gpcc": "tab:blue", "vpcc": "tab:red"}
LAB = {"gpcc": "G-PCC (TMC13, octree+RAHT)", "vpcc": "V-PCC (TMC2, All-Intra)"}
QUAL = {"D1": "D1 PSNR (dB)", "D2": "D2 PSNR (dB)", "Y": "Y PSNR (dB)"}
COST = [("t_enc", "Temps encodage (s)"), ("E_enc", "Energie nette encodage (J)"),
        ("t_dec", "Temps decodage (s)"), ("E_dec", "Energie nette decodage (J)")]

def pareto_mask(g):
    """Non domine : bpp bas, energie d'encodage basse, D1 haut (tous codecs confondus)."""
    m = []
    for i, p in g.iterrows():
        dom = ((g.bpp <= p.bpp) & (g.E_enc <= p.E_enc) & (g.D1 >= p.D1) &
               ((g.bpp < p.bpp) | (g.E_enc < p.E_enc) | (g.D1 > p.D1))).any()
        m.append(not dom)
    return np.array(m)

def equal_quality(g, q, metric):
    """Rapport V-PCC / G-PCC de `metric` a qualite egale (interpolation lineaire en log)."""
    ab = {}
    for c in ("gpcc", "vpcc"):
        d = g[(g.codec == c) & (g[metric] > 0)].sort_values(q)
        ab[c] = d
    if len(ab["gpcc"]) < 2 or len(ab["vpcc"]) < 2:
        return np.nan, np.nan, np.nan
    lo = max(ab["gpcc"][q].min(), ab["vpcc"][q].min())
    hi = min(ab["gpcc"][q].max(), ab["vpcc"][q].max())
    if hi <= lo:
        return np.nan, lo, hi
    x = np.linspace(lo, hi, 200)
    la = np.interp(x, ab["gpcc"][q], np.log10(ab["gpcc"][metric]))
    lb = np.interp(x, ab["vpcc"][q], np.log10(ab["vpcc"][metric]))
    return 10 ** np.mean(lb - la), lo, hi

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", default=str(ROOT / "results/processed/summary.csv"))
    ap.add_argument("--out", default=str(ROOT / "results/figures"))
    ap.add_argument("--contents", default="", help="liste de contenus separes par des virgules")
    a = ap.parse_args()
    s = pd.read_csv(a.summary)
    if a.contents: s = s[s.content.isin(a.contents.split(","))]
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    contents = sorted(s.content.unique()); n = len(contents)
    print(f"{len(s)} lignes | contenus : {contents} | codecs : {sorted(s.codec.unique())}")
    if "n_enc" in s and (s.n_enc < 5).any():
        print("ATTENTION : certaines series ont moins de 5 repetitions")
    if "deterministic" in s and not s.deterministic.all():
        print("ATTENTION : flux non deterministe sur au moins une serie")

    # 1. Debit-distorsion
    fig, axes = plt.subplots(n, 3, figsize=(15, 4 * n), squeeze=False)
    for i, cn in enumerate(contents):
        g = s[s.content == cn]
        for j, (q, ql) in enumerate(QUAL.items()):
            ax = axes[i][j]
            for c in ("gpcc", "vpcc"):
                d = g[g.codec == c].sort_values("bpp")
                if d.empty: continue
                ax.plot(d.bpp, d[q], "o-", color=COL[c], label=LAB[c])
                for _, r in d.iterrows():
                    ax.annotate(r.rate, (r.bpp, r[q]), fontsize=7, xytext=(3, 3), textcoords="offset points")
            ax.set_xscale("log"); ax.set_xlabel("Debit (bits par point source)"); ax.set_ylabel(ql)
            ax.set_title(cn); ax.grid(alpha=.3)
            if i == 0 and j == 0: ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "rd_curves.png", dpi=150); plt.close(fig)

    # 2. Couts en fonction de la qualite (D1)
    fig, axes = plt.subplots(n, 4, figsize=(18, 3.8 * n), squeeze=False)
    for i, cn in enumerate(contents):
        g = s[s.content == cn]
        for j, (m, ml) in enumerate(COST):
            ax = axes[i][j]
            for c in ("gpcc", "vpcc"):
                d = g[(g.codec == c) & (g[m] > 0)].sort_values("D1")
                if d.empty: continue
                sd = d[f"E_sd_{m[-3:]}"].fillna(0) if m.startswith("E_") and f"E_sd_{m[-3:]}" in d else None
                ax.errorbar(d.D1, d[m], yerr=sd, fmt="o-", color=COL[c], capsize=3, label=LAB[c])
            ax.set_yscale("log"); ax.set_xlabel("D1 PSNR (dB)"); ax.set_ylabel(ml)
            ax.set_title(cn); ax.grid(alpha=.3, which="both")
            if i == 0 and j == 0: ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "cost_curves.png", dpi=150); plt.close(fig)

    # 3. Compromis debit / energie, points non domines cerclés
    fig, axes = plt.subplots(1, n, figsize=(6 * n, 4.8), squeeze=False)
    for j, cn in enumerate(contents):
        ax, g = axes[0][j], s[(s.content == cn) & (s.E_enc > 0)].reset_index(drop=True)
        if g.empty: continue
        pm = pareto_mask(g)
        for c in ("gpcc", "vpcc"):
            d = g[g.codec == c]
            ax.scatter(d.bpp, d.E_enc, color=COL[c], label=LAB[c], s=45)
        for k, r in g.iterrows():
            ax.annotate(f"{r.rate}\n{r.D1:.0f} dB", (r.bpp, r.E_enc), fontsize=6, xytext=(3, 3), textcoords="offset points")
            if pm[k]: ax.scatter([r.bpp], [r.E_enc], s=140, facecolors="none", edgecolors="k", linewidths=1.5)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.grid(alpha=.3, which="both")
        ax.set_xlabel("Debit (bpp)"); ax.set_ylabel("Energie nette encodage (J)")
        ax.set_title(f"{cn} (cercle noir = non domine)")
        if j == 0: ax.legend(fontsize=8)
    fig.tight_layout(); fig.savefig(out / "tradeoff.png", dpi=150); plt.close(fig)

    # 4. Comparaison a qualite egale
    rows = []
    for cn in contents:
        g = s[s.content == cn]
        for q in QUAL:
            for m in ("bpp", "t_enc", "E_enc", "t_dec", "E_dec"):
                if m not in g: continue
                ratio, lo, hi = equal_quality(g, q, m)
                rows.append(dict(content=cn, qualite=q, metrique=m, ratio_vpcc_sur_gpcc=ratio,
                                 plage_commune_min=lo, plage_commune_max=hi))
    comp = pd.DataFrame(rows)
    comp.to_csv(out / "comparison_equal_quality.csv", index=False)
    print("\nRapport V-PCC / G-PCC a qualite egale (<1 : V-PCC plus petit/plus rapide) :")
    print(comp.pivot_table(index=["content", "qualite"], columns="metrique",
                           values="ratio_vpcc_sur_gpcc").round(3).to_string())
    print(f"\nFigures dans {out}")

if __name__ == "__main__":
    main()
