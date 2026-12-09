#!/usr/bin/env python3
"""Figures de l'énergie par étape (rapport pratique, sections 9.8 à 9.11).

Lit results_modular/<campagne>/stages.csv (colonnes rep, stage, t_s, E_raw_J, E_net_J), prend la médiane des
répétitions de chaque étape, et écrit dans figures/ :
  fig_modular_vpcc.png     V-PCC : énergie par étape, configuration des CTC et profondeur de partition 2
  fig_modular_gpcc.png     G-PCC : énergie par étape et part des bits contre part de l'énergie
  fig_modular_draco.png    Draco : couleur obtenue par différence (avec et sans couleur)
  fig_modular_synthese.png part de la couleur dans les bits et dans l'énergie, pour les trois codecs
Les tailles de flux viennent des journaux rep1.log (V-PCC, G-PCC) et de --draco-sizes (Draco).
Usage : python3 src/modular_figures.py [--out DIR]
"""
import argparse, csv, os, re, statistics
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RM = os.path.join(ROOT, "results_modular")
C_SEG, C_OCC, C_GEO, C_TEX, C_OTH = "#8c8c8c", "#d9a441", "#1f4e79", "#c0504d", "#cfcfcf"
C_BITS, C_EN = "#9ab8d4", "#1f4e79"
LAB = {"debut": "Démarrage", "calcul_normales": "Calcul des normales", "segmentation_initiale": "Segmentation",
       "patchs_emballage": "Patchs et emballage", "video_occupation": "Vidéo d'occupation",
       "video_geometrie": "Vidéo de géométrie", "preparation_texture": "Préparation de la texture",
       "video_texture": "Vidéo de texture", "post_traitement": "Post-traitement"}
GROUPS = [("Segmentation et patchs", ["debut", "calcul_normales", "segmentation_initiale", "patchs_emballage"], C_SEG),
          ("Vidéo d'occupation", ["video_occupation"], C_OCC),
          ("Vidéo de géométrie", ["video_geometrie"], C_GEO),
          ("Vidéo de texture", ["video_texture"], C_TEX),
          ("Autres (texture, écriture)", ["preparation_texture", "post_traitement"], C_OTH)]


def style():
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


def medians(d):
    rows = list(csv.DictReader(open(os.path.join(RM, d, "stages.csv"))))
    return {s: {k: statistics.median(float(r[k]) for r in rows if r["stage"] == s) for k in ("t_s", "E_net_J")}
            for s in dict.fromkeys(r["stage"] for r in rows)}


def log_int(d, pattern):
    return int(re.search(pattern, open(os.path.join(RM, d, "rep1.log")).read()).group(1))


def share_panel(ax, cats, bits, en, title, note=None):
    x = range(len(cats))
    ax.bar([i - 0.19 for i in x], bits, 0.36, color=C_BITS, label="Part des bits")
    ax.bar([i + 0.19 for i in x], en, 0.36, color=C_EN, label="Part de l'énergie")
    for i in x:
        ax.text(i - 0.19, bits[i] + 1.5, f"{bits[i]:.0f} %", ha="center", fontsize=9)
        ax.text(i + 0.19, en[i] + 1.5, f"{en[i]:.0f} %", ha="center", fontsize=9)
    ax.set_xticks(list(x)); ax.set_xticklabels(cats); ax.set_ylim(0, 120); ax.set_yticks([0, 20, 40, 60, 80, 100]); ax.set_ylabel("Part du total (%)")
    ax.set_title(title, fontsize=10)
    ax.legend(frameon=False, fontsize=8, loc="upper center", ncol=2)
    if note:
        ax.text(0.5, -0.2, note, transform=ax.transAxes, ha="center", fontsize=8)


def stacked(ax, segs, total_label, xmax, light=()):
    left = 0
    for lab, v, c in segs:
        ax.barh(0, v, left=left, color=c, edgecolor="white", height=0.5, label=lab)
        if v > xmax * 0.05:
            ax.text(left + v / 2, 0, f"{v:.1f}", ha="center", va="center", fontsize=10,
                    color="black" if c in light else "white")
        left += v
    ax.text(left + xmax * 0.012, 0, total_label, va="center", fontsize=10)
    ax.set_yticks([]); ax.set_xlim(0, xmax); ax.set_ylim(-0.6, 0.6)
    ax.set_xlabel("Énergie nette d'encodage (J), valeurs dans les segments")
    ax.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.28), ncol=2)


def fig_vpcc(out):
    B, V = medians("vpcc_rb_r3_v2"), medians("vpcc_rb_r3_depth2_v2")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.0), gridspec_kw={"width_ratios": [1.05, 1]})
    for y, (lab, D) in enumerate((("Configuration des CTC", B), ("Profondeur de partition 2", V))):
        left = 0
        for name, stages, c in GROUPS:
            v = sum(D[s]["E_net_J"] for s in stages)
            ax1.barh(y, v, left=left, color=c, edgecolor="white", height=0.55, label=name if y == 0 else None)
            if v > 40:
                ax1.text(left + v / 2, y, f"{v:.0f}", ha="center", va="center", fontsize=9,
                         color="white" if c in (C_GEO, C_TEX, C_SEG) else "black")
            left += v
        ax1.text(left + 6, y, f"{D['TOTAL']['E_net_J']:.0f} J  ({D['TOTAL']['t_s']:.1f} s)", va="center", fontsize=10)
    ax1.set_yticks([0, 1]); ax1.set_yticklabels(["Configuration\ndes CTC", "Profondeur de\npartition 2"])
    ax1.invert_yaxis(); ax1.set_xlim(0, 640)
    ax1.set_xlabel("Énergie nette d'encodage (J), valeurs dans les segments")
    ax1.set_title("(a) Où va l'énergie, avec et sans réduction de la profondeur", fontsize=10)
    ax1.legend(frameon=False, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=3)
    names = [s for s in B if s != "TOTAL"]
    tt, te = B["TOTAL"]["t_s"], B["TOTAL"]["E_net_J"]
    ys = list(range(len(names)))
    ax2.barh([y - 0.18 for y in ys], [100 * B[s]["t_s"] / tt for s in names], height=0.34, color=C_BITS, label="Part du temps")
    ax2.barh([y + 0.18 for y in ys], [100 * B[s]["E_net_J"] / te for s in names], height=0.34, color=C_EN, label="Part de l'énergie")
    for y, s in zip(ys, names):
        ax2.text(100 * B[s]["E_net_J"] / te + 0.8, y + 0.18, f"{100*B[s]['E_net_J']/te:.0f} %", va="center", fontsize=8)
    ax2.set_yticks(ys); ax2.set_yticklabels([LAB.get(s, s) for s in names], fontsize=9); ax2.invert_yaxis()
    ax2.set_xlabel("Part du total (%)"); ax2.set_xlim(0, 45)
    ax2.set_title("(b) Détail par étape : la part d'énergie suit la part de temps", fontsize=10)
    ax2.legend(frameon=False, fontsize=8, loc="upper right")
    fig.tight_layout(); p = os.path.join(out, "fig_modular_vpcc.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)


def gpcc_shares():
    G = medians("gpcc_rb_r03")
    gb = log_int("gpcc_rb_r03", r"positions bitstream size (\d+) B")
    cb = log_int("gpcc_rb_r03", r"colors bitstream size (\d+) B")
    tot = log_int("gpcc_rb_r03", r"Total bitstream size (\d+) B")
    te = G["TOTAL"]["E_net_J"]
    return G, gb, cb, tot, te


def fig_gpcc(out):
    G, gb, cb, tot, te = gpcc_shares()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 3.9), gridspec_kw={"width_ratios": [1.1, 1]})
    stacked(ax1, [("Démarrage et lecture", G["debut"]["E_net_J"], C_OTH), ("Géométrie", G["geometrie"]["E_net_J"], C_GEO),
                  ("Couleur (calcul et codage)", G["couleur"]["E_net_J"], C_TEX), ("Écriture finale", G["fin"]["E_net_J"], C_SEG)],
            f"{te:.1f} J  ({G['TOTAL']['t_s']:.2f} s)", 16.5, light=(C_OTH,))
    ax1.set_title("(a) Où va l'énergie (G-PCC, octree + RAHT, r03)", fontsize=10)
    share_panel(ax2, ["Géométrie", "Couleur"], [100 * gb / tot, 100 * cb / tot],
                [100 * G["geometrie"]["E_net_J"] / te, 100 * G["couleur"]["E_net_J"] / te],
                "(b) La couleur : peu de bits, beaucoup d'énergie",
                "Le démarrage (%.0f %% de l'énergie) n'a pas de bits." % (100 * G["debut"]["E_net_J"] / te))
    fig.tight_layout(); p = os.path.join(out, "fig_modular_gpcc.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)


def draco_shares(sizes):
    F, Go = medians("draco_rb_full")["TOTAL"], medians("draco_rb_geo")["TOTAL"]
    full_b, geo_b = sizes
    return F, Go, full_b, geo_b


def fig_draco(out, sizes):
    F, Go, full_b, geo_b = draco_shares(sizes)
    col = F["E_net_J"] - Go["E_net_J"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 3.6), gridspec_kw={"width_ratios": [1.1, 1]})
    stacked(ax1, [("Positions (dont démarrage et lecture)", Go["E_net_J"], C_GEO), ("Couleurs (par différence)", col, C_TEX)],
            f"{F['E_net_J']:.1f} J  ({F['t_s']:.2f} s)", 5.6)
    ax1.set_title("(a) Où va l'énergie (Draco, Redandblack, qp 9)", fontsize=10)
    share_panel(ax2, ["Positions", "Couleurs"], [100 * geo_b / full_b, 100 * (full_b - geo_b) / full_b],
                [100 * Go["E_net_J"] / F["E_net_J"], 100 * col / F["E_net_J"]],
                "(b) La couleur : 87 % des bits, 64 % de l'énergie".replace("87", "%.0f" % (100 * (full_b - geo_b) / full_b)).replace("64", "%.0f" % (100 * col / F["E_net_J"])))
    fig.tight_layout(); p = os.path.join(out, "fig_modular_draco.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)


def fig_synthese(out, sizes):
    G, gb, cb, tot, te = gpcc_shares()
    F, Go, full_b, geo_b = draco_shares(sizes)
    V = medians("vpcc_rb_r3_v2")
    va = log_int("vpcc_rb_r3_v2", r"TotalAttribute:\s+(\d+) B")
    vt = log_int("vpcc_rb_r3_v2", r"Total bitstream size (\d+) B")
    cats = ["G-PCC", "Draco", "V-PCC"]
    bits = [100 * cb / tot, 100 * (full_b - geo_b) / full_b, 100 * va / vt]
    en = [100 * G["couleur"]["E_net_J"] / te, 100 * (F["E_net_J"] - Go["E_net_J"]) / F["E_net_J"],
          100 * V["video_texture"]["E_net_J"] / V["TOTAL"]["E_net_J"]]
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    share_panel(ax, cats, bits, en, "Part de la couleur dans les bits et dans l'énergie d'encodage",
                "V-PCC : énergie de la vidéo de texture ; G-PCC : étape couleur ; Draco : différence avec et sans couleur.")
    fig.tight_layout(); p = os.path.join(out, "fig_modular_synthese.png"); fig.savefig(p, dpi=150); plt.close(fig); print(p)
    print("synthèse (bits %, énergie %) :", {c: (round(b), round(e)) for c, b, e in zip(cats, bits, en)})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "figures"))
    ap.add_argument("--draco-sizes", default="1403681,184927",
                    help="tailles des flux Draco en octets : complet,positions seules (défaut : valeurs mesurées)")
    a = ap.parse_args()
    sizes = tuple(int(x) for x in a.draco_sizes.split(","))
    os.makedirs(a.out, exist_ok=True)
    style()
    fig_vpcc(a.out); fig_gpcc(a.out); fig_draco(a.out, sizes); fig_synthese(a.out, sizes)


if __name__ == "__main__":
    main()
