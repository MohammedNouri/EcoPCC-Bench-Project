#!/usr/bin/env python3
"""Figure des facteurs de l'énergie, reprise après la relecture du prof (rapport, section 9).
  (a)  énergie d'encodage selon le nombre de points (sous-échantillons aléatoires de Longdress) ; (a') qualité D1 correspondante
  (b)  énergie brute selon le plafond de fréquence, normalisée au maximum, médiane et min-max des répétitions ;
       zone grisée = puissance du paquet égale au repos ; (b') puissance moyenne du paquet pendant l'encodage
  (d)  Draco, niveau -cl : énergie et taille du flux normalisées (0 à 1) et leur croisement ; (d') qualité D1 (indépendante de -cl)
Lit results_factors/processed/summary.csv, results_factors/raw/runs.csv et data/factors_quality.csv.
Usage : python3 src/figure_factors.py [--results results_factors] [--quality data/factors_quality.csv] [--out figures]"""
import argparse, os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
COL = {"draco": "#2ca02c", "gpcc": "#1f77b4", "vpcc": "#d62728"}
fr = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default=os.path.join(ROOT, "results_factors"))
    ap.add_argument("--quality", default=os.path.join(ROOT, "data/factors_quality.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "figures"))
    a = ap.parse_args()
    S = pd.read_csv(os.path.join(a.results, "processed/summary.csv"))
    Rn = pd.read_csv(os.path.join(a.results, "raw/runs.csv"))
    Q = pd.read_csv(a.quality)
    for d in (S, Rn, Q):
        d["level"] = d["level"].astype(int)
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(2, 3, figsize=(15, 8.2), gridspec_kw={"height_ratios": [1.5, 1]})

    # (a) énergie contre nombre de points + (a') qualité
    for c in ("draco", "gpcc", "vpcc"):
        s = S[(S.factor == "npts") & (S.codec == c)].sort_values("level")
        ax[0, 0].plot(s.pts_enc / 1e6, s.E_enc, "o-", color=COL[c], label=c)
        q = Q[(Q.factor == "npts") & (Q.codec == c)].sort_values("level")
        ax[1, 0].plot(q.pts / 1e6, q.D1, "o-", color=COL[c], label=c)
    ax[0, 0].set_xscale("log"); ax[0, 0].set_yscale("log")
    ax[0, 0].set_ylabel("Énergie nette d'encodage (J)"); ax[0, 0].legend(frameon=False)
    ax[0, 0].set_title("(a) Énergie selon le nombre de points", fontsize=10)
    ax[1, 0].set_xscale("log"); ax[1, 0].set_xlabel("Millions de points (sous-échantillon aléatoire de Longdress)")
    ax[1, 0].set_ylabel("Qualité D1 (dB)"); ax[1, 0].set_title("(a') Qualité des mêmes points", fontsize=10)
    ax[1, 0].grid(alpha=.3); ax[0, 0].grid(alpha=.3, which="both")
    ax[0, 0].set_xticks([]); ax[0, 0].set_xticks([], minor=True)
    ax[0, 0].tick_params(axis="x", labelbottom=False)

    # (b) énergie brute normalisée + (b') puissance
    fz = Rn[(Rn.factor == "freq") & (Rn.phase == "enc")].copy()
    fz["MHz"] = fz.level / 1000; fz["P"] = fz.energy_raw_j / fz.wall_s
    mx = fz.MHz.max()
    ax[0, 1].axvspan(1000, 2050, color="#e8e8e8", zorder=0)
    ax[1, 1].axvspan(1000, 2050, color="#e8e8e8", zorder=0)
    for c in ("draco", "gpcc", "vpcc"):
        g = fz[fz.codec == c]; ref = g[g.MHz == mx].energy_raw_j.median()
        st = g.groupby("MHz").energy_raw_j.agg(["median", "min", "max"]) / ref
        ax[0, 1].errorbar(st.index, st["median"], yerr=[st["median"] - st["min"], st["max"] - st["median"]], fmt="o-", color=COL[c], capsize=3, label=c)
        p = g.groupby("MHz").P.agg(["median", "min", "max"])
        ax[1, 1].errorbar(p.index, p["median"], yerr=[p["median"] - p["min"], p["max"] - p["median"]], fmt="o-", color=COL[c], capsize=3, label=c)
    ax[0, 1].set_ylabel("Énergie brute du paquet / valeur au maximum"); ax[0, 1].legend(frameon=False, loc="upper left")
    ax[0, 1].set_title("(b) Énergie brute selon le plafond de fréquence", fontsize=10)
    ax[0, 1].text(1030, 0.03, "puissance = repos :\nénergie ≈ repos × durée", fontsize=8, color="#555555")
    ax[0, 1].set_ylim(0, 1.1); ax[0, 1].tick_params(axis="x", labelbottom=False)
    ax[1, 1].set_xlabel("Plafond de fréquence appliqué à tous les CPU (MHz)"); ax[1, 1].set_ylabel("Puissance du paquet (W)")
    ax[1, 1].set_title("(b') Puissance brute moyenne (repos ≈ 3,6 W)", fontsize=10)
    ax[1, 1].axhline(3.6, ls="--", color="gray", lw=1)
    for k in (0, 1):
        ax[k, 1].grid(alpha=.3); ax[k, 1].set_xlim(1000, 4400)

    # (d) Draco -cl : énergie et taille normalisées, croisement ; (d') qualité
    s = S[(S.factor == "cl") & (S.codec == "draco")].sort_values("level")
    cl = s.level.values.astype(float); E = s.E_enc.values; B = s.by_enc.values.astype(float)
    En = (E - E.min()) / (E.max() - E.min()); Bn = (B - B.min()) / (B.max() - B.min())
    x = np.linspace(cl.min(), cl.max(), 20001); d = np.interp(x, cl, En) - np.interp(x, cl, Bn)
    i = np.where(np.diff(np.sign(d)))[0][0]; xc = x[i]
    ax[0, 2].plot(cl, En, "o-", color="#2ca02c", label="Énergie d'encodage")
    ax[0, 2].plot(cl, Bn, "s--", color="black", label="Taille du flux")
    ax[0, 2].axvline(xc, color="gray", ls=":"); ax[0, 2].plot([xc], [np.interp(xc, cl, En)], "o", color="#c0504d", ms=9, zorder=5)
    k3 = list(cl).index(3.0)
    ax[0, 2].annotate(f"croisement ≈ -cl {fr(xc, 1)}\n(entier le plus proche : 2 ou 3)", (xc, np.interp(xc, cl, En)), (3.6, 0.78), fontsize=8.5, arrowprops=dict(arrowstyle="-", color="gray"))
    ax[0, 2].annotate(f"-cl 3 : {fr(E[k3], 2)} J, {fr(B[k3] / 1e6, 2)} Mo", (3, En[k3]), (4.2, 0.30), fontsize=8.5, arrowprops=dict(arrowstyle="-", color="gray"))
    ax[0, 2].set_ylabel("Valeur normalisée (0 = minimum, 1 = maximum)"); ax[0, 2].legend(frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.62))
    ax[0, 2].set_title("(d) Draco : énergie et taille selon le niveau -cl", fontsize=10)
    ax[0, 2].tick_params(axis="x", labelbottom=False); ax[0, 2].grid(alpha=.3)
    q = Q[(Q.factor == "cl") & (Q.codec == "draco")].sort_values("level")
    ax[1, 2].plot(q.level, q.D1, "o-", color="#2ca02c", label="D1")
    ax[1, 2].set_ylim(q.D1.min() - 2, q.D1.max() + 2)
    ax[1, 2].text(0.5, 0.18, f"D1 = {fr(q.D1.iloc[0], 2)} dB, couleur Y = {fr(q.Y.iloc[0], 2)} dB\nidentiques pour tous les niveaux -cl", transform=ax[1, 2].transAxes, ha="center", fontsize=9)
    ax[1, 2].set_xlabel("Niveau -cl de Draco"); ax[1, 2].set_ylabel("Qualité D1 (dB)"); ax[1, 2].set_title("(d') Qualité au point d'énergie correspondant", fontsize=10); ax[1, 2].grid(alpha=.3)

    fig.tight_layout(); os.makedirs(a.out, exist_ok=True)
    p = os.path.join(a.out, "fig_factors_revu.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)
    print("croisement -cl", round(xc, 2), "| E", round(float(np.interp(xc, cl, E)), 2), "J | octets", round(float(np.interp(xc, cl, B))))


if __name__ == "__main__":
    main()
