#!/usr/bin/env python3
"""Figures de l'énergie par étape à plusieurs points de fonctionnement et pour le trisoup (rapport, 9.8 et 9.9).

Lit results_modular/<campagne>/stages.csv (rep, stage, t_s, E_raw_J, E_net_J) et écrit dans figures/ :
  fig_modular_points.png   (a) V-PCC r1, r3, r5 ; (b) G-PCC octree r01, r03, r06 : énergie par étape (médiane),
                           trait noir = écart interquartile (Q1 à Q3) de l'énergie totale
  fig_modular_trisoup.png  (a) G-PCC r03, octree contre trisoup, énergie par étape ; (b) part du surcoût de chaque étape
Usage : python3 src/modular_points.py [--out DIR] [--results DIR]
"""
import argparse, csv, os, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import modular_figures as mf

C_START, C_GEO, C_COL, C_END = "#cfcfcf", "#1f4e79", "#c0504d", "#8c8c8c"


def stats(d, stage):
    rows = [float(r["E_net_J"]) for r in csv.DictReader(open(os.path.join(mf.RM, d, "stages.csv"))) if r["stage"] == stage]
    q = statistics.quantiles(sorted(rows), n=4, method="inclusive")
    return statistics.median(rows), q[0], q[2]


def med(d):
    return mf.medians(d)


def bars(ax, rows, groups, xmax, title):
    """rows : [(étiquette, campagne)] ; groups : [(libellé, [étapes], couleur)]"""
    for y, (lab, d) in enumerate(rows):
        M = med(d)
        left = 0
        for name, stages, c in groups:
            v = sum(M[s]["E_net_J"] for s in stages if s in M)
            ax.barh(y, v, left=left, color=c, edgecolor="white", height=0.55, label=name if y == 0 else None)
            if v > xmax * 0.06:
                ax.text(left + v / 2, y, f"{v:.0f}" if xmax > 100 else f"{v:.1f}", ha="center", va="center", fontsize=9,
                        color="black" if c == C_START or c == mf.C_OTH else "white")
            left += v
        m, q1, q3 = stats(d, "TOTAL")
        ax.plot([q1, q3], [y, y], color="black", lw=1.2, solid_capstyle="butt")
        ax.plot([q1, q1], [y - 0.1, y + 0.1], color="black", lw=1.2); ax.plot([q3, q3], [y - 0.1, y + 0.1], color="black", lw=1.2)
        ax.text(max(left, q3) + xmax * 0.015, y, f"{m:.1f} J" if xmax < 100 else f"{m:.0f} J", va="center", fontsize=9.5)
    ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlim(0, xmax); ax.set_xlabel("Énergie nette d'encodage (J)"); ax.set_title(title, fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)


def fig_points(out):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.2), gridspec_kw={"width_ratios": [1.15, 1]})
    bars(a1, [("r1", "vpcc_rb_r1_v2"), ("r3", "vpcc_rb_r3_v2"), ("r5", "vpcc_rb_r5_v2")], mf.GROUPS, 700,
         "(a) V-PCC (All-Intra) : le codage vidéo grossit avec le débit")
    g = [("Démarrage et lecture", ["debut"], C_START), ("Géométrie", ["geometrie"], C_GEO),
         ("Couleur (calcul et codage)", ["couleur"], C_COL), ("Écriture finale", ["fin"], C_END)]
    bars(a2, [("r01", "gpcc_rb_r01"), ("r03", "gpcc_rb_r03"), ("r06", "gpcc_rb_r06")], g, 36,
         "(b) G-PCC (octree + RAHT) : la couleur reste à 75–78 %")
    fig.tight_layout(); p = os.path.join(out, "fig_modular_points.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)


def fig_trisoup(out):
    O, T = med("gpcc_rb_r03"), med("gpcc_rb_tri_r01")
    parts = {"Démarrage et lecture": (["debut"], ["debut"], C_START), "Géométrie": (["geometrie"], ["partition", "boucle_trisoup"], C_GEO),
             "Couleur (calcul et codage)": (["couleur"], ["couleur"], C_COL), "Écriture finale": (["fin"], ["fin"], C_END)}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={"width_ratios": [1.15, 1]})
    for y, (lab, key, M) in enumerate((("Octree + RAHT", 0, O), ("Trisoup + RAHT", 1, T))):
        left = 0
        for name, (so, st, c) in parts.items():
            v = sum(M[s]["E_net_J"] for s in (so, st)[key])
            a1.barh(y, v, left=left, color=c, edgecolor="white", height=0.55, label=name if y == 0 else None)
            if v > 1.8:
                a1.text(left + v / 2, y, f"{v:.1f}", ha="center", va="center", fontsize=9.5, color="black" if c == C_START else "white")
            left += v
        d = "gpcc_rb_r03" if key == 0 else "gpcc_rb_tri_r01"
        m, q1, q3 = stats(d, "TOTAL")
        a1.plot([q1, q3], [y, y], color="black", lw=1.2)
        a1.text(max(left, q3) + 0.5, y, f"{m:.1f} J ({M['TOTAL']['t_s']:.2f} s)", va="center", fontsize=9.5)
    a1.set_yticks([0, 1]); a1.set_yticklabels(["Octree + RAHT", "Trisoup + RAHT"]); a1.invert_yaxis(); a1.set_xlim(0, 38)
    a1.set_xlabel("Énergie nette d'encodage (J) : octree r03 et trisoup r01 (Y ≈ 30,9 dB)"); a1.set_title("(a) Où va l'énergie", fontsize=10)
    a1.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2)
    dlt = {n: sum(T[s]["E_net_J"] for s in st) - sum(O[s]["E_net_J"] for s in so) for n, (so, st, c) in parts.items()}
    tot = O["TOTAL"]["E_net_J"]; tt = T["TOTAL"]["E_net_J"] - tot
    names = list(parts); vals = [100 * dlt[n] / tt for n in names]
    a2.barh(range(4), vals, color=[parts[n][2] for n in names], edgecolor="white", height=0.55)
    for i, (n, v) in enumerate(zip(names, vals)):
        a2.text(max(v, 0) + 1.5, i, f"{v:.0f} %  (+{dlt[n]:.1f} J)", va="center", fontsize=9.5)
    a2.set_yticks(range(4)); a2.set_yticklabels(names, fontsize=9); a2.invert_yaxis(); a2.set_xlim(0, 105)
    a2.set_xlabel(f"Part du surcoût du trisoup (+{tt:.1f} J)"); a2.set_title("(b) D'où vient le surcoût", fontsize=10)
    fig.tight_layout(); p = os.path.join(out, "fig_modular_trisoup.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(mf.ROOT, "figures"))
    ap.add_argument("--results", default=None, help="dossier results_modular (défaut : celui du dépôt)")
    a = ap.parse_args()
    if a.results:
        mf.RM = a.results
    os.makedirs(a.out, exist_ok=True)
    mf.style()
    fig_points(a.out); fig_trisoup(a.out)


if __name__ == "__main__":
    main()
