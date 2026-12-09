#!/usr/bin/env python3
"""Analyse des options internes (rapport pratique, section 9.7).

Entrée  : data/options_gpcc.csv et data/options_vpcc.csv (une ligne par variante et point de
          fonctionnement), ou --from-results DIR pour les reconstruire depuis results_options/*/processed/summary.csv.
Sortie  : data/options_ratios.csv (tous les rapports à qualité égale) et figures/*.png.

Méthode (identique à la section 6.2) : énergie nette ramenée au repos unifié de 3,57 W
(E = E_enc + (idle_w - 3,57) * t_enc), plage de qualité commune aux deux variantes comparées,
trois niveaux à 15 / 50 / 85 % de la plage, interpolation linéaire des logarithmes.
"""
import argparse, csv, glob, os
import numpy as np

IDLE_REF = 3.57
LEVELS = (0.15, 0.50, 0.85)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # racine du dépôt


def num(row):
    out = {}
    for k, v in row.items():
        try:
            out[k] = float(v)
        except (TypeError, ValueError):
            out[k] = v
    return out


def read_tidy(path):
    with open(path, newline="") as f:
        rows = [num(r) for r in csv.DictReader(f)]
    data = {}
    for r in rows:
        r["E"] = r["E_enc"] + (r["idle_w"] - IDLE_REF) * r["t_enc"]
        data.setdefault(r["variant"], []).append(r)
    return data


def build_from_results(root, out_dir):
    """Reconstruit les CSV tidy depuis results_options/<variante>/summary.csv."""
    os.makedirs(out_dir, exist_ok=True)
    cols = {"gpcc": ["codec", "variant", "rate", "bpp", "D1", "D2", "Y", "t_enc", "E_enc", "E_dec", "idle_w", "n_enc"],
            "vpcc": ["codec", "variant", "rate", "bytes", "bpp", "D1", "D2", "Y", "t_enc", "t_dec", "E_enc", "E_dec", "idle_w", "n_enc"]}
    rows = {"gpcc": [], "vpcc": []}
    for p in sorted(glob.glob(os.path.join(root, "*", "processed", "summary.csv"))):
        name = os.path.basename(os.path.dirname(os.path.dirname(p)))
        kind = "vpcc" if name.startswith("vpcc_") else "gpcc"
        variant = name[5:] if kind == "vpcc" else name
        with open(p, newline="") as f:
            for r in csv.DictReader(f):
                r["variant"], r["codec"] = variant, kind
                rows[kind].append(r)
    for kind, rs in rows.items():
        with open(os.path.join(out_dir, f"options_{kind}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, cols[kind], extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)


def interp(pts, q, key):
    x = np.array([p[q] for p in pts]); y = np.log([p[key] for p in pts])
    o = np.argsort(x)
    return lambda a: float(np.exp(np.interp(a, x[o], y[o])))


def ratios(data, a, b, q, keys):
    pa, pb = data[a], data[b]
    lo = max(min(p[q] for p in pa), min(p[q] for p in pb))
    hi = min(max(p[q] for p in pa), max(p[q] for p in pb))
    res = []
    for f in LEVELS:
        L = lo + f * (hi - lo)
        res.append((f, L, {k: interp(pa, q, k)(L) / interp(pb, q, k)(L) for k in keys}))
    return (lo, hi), res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join(ROOT, "data"))
    ap.add_argument("--figures", default=os.path.join(ROOT, "figures"))
    ap.add_argument("--from-results", nargs="?", const=os.path.join(ROOT, "results_options"),
                    help="reconstruit les CSV depuis results_options/*/processed/summary.csv (dossier par défaut : results_options/)")
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args()
    if a.from_results:
        build_from_results(a.from_results, a.data)
    G = read_tidy(os.path.join(a.data, "options_gpcc.csv"))
    V = read_tidy(os.path.join(a.data, "options_vpcc.csv"))

    out = []
    def add(codec, num_, den, q, keys, data):
        rng, res = ratios(data, num_, den, q, keys)
        for f, L, r in res:
            for k, v in r.items():
                out.append(dict(codec=codec, comparaison=f"{num_} / {den}", qualite=q, niveau=f"{int(f*100)}%",
                                valeur_qualite=round(L, 2), plage_lo=round(rng[0], 2), plage_hi=round(rng[1], 2),
                                grandeur=k, rapport=v))
    gk = ("bpp", "E", "t_enc", "E_dec")
    for q in ("D1", "D2", "Y"):
        add("gpcc", "trisoup-raht", "octree-raht", q, gk, G)
    add("gpcc", "octree-predlift", "octree-raht", "Y", gk, G)
    add("gpcc", "trisoup-predlift", "trisoup-raht", "Y", gk, G)
    for v in ("depth2", "rdoq_off", "ts_off", "seg256"):
        for q in ("D1", "Y"):
            add("vpcc", v, "base", q, ("bpp", "E", "t_enc", "E_dec"), V)
    with open(os.path.join(a.data, "options_ratios.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows([{**r, "rapport": f"{r['rapport']:.3f}"} for r in out])
    for r in out:
        if r["grandeur"] in ("bpp", "E"):
            print(f'{r["codec"]:5s} {r["comparaison"]:32s} {r["qualite"]:3s} {r["niveau"]:>4s} {r["grandeur"]:4s} x{r["rapport"]:.2f}')
    if not a.no_figures:
        os.makedirs(a.figures, exist_ok=True)
        figures(G, V, a.figures)


def figures(G, V, outdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.alpha": .25, "figure.dpi": 150})
    # --- Figure 1 : G-PCC, énergie d'encodage selon la qualité, 4 configurations
    sty = {"octree-raht": ("#1f4e79", "-", "o", "octree + RAHT"),
           "octree-predlift": ("#1f4e79", "--", "s", "octree + lifting"),
           "trisoup-raht": ("#c0504d", "-", "o", "trisoup + RAHT"),
           "trisoup-predlift": ("#c0504d", "--", "s", "trisoup + lifting")}
    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for v, (c, ls, m, lab) in sty.items():
        for i, q in enumerate(("D1", "Y")):
            pts = sorted(G[v], key=lambda p: p[q])
            ax[i].plot([p[q] for p in pts], [p["E"] for p in pts], color=c, ls=ls, marker=m, ms=4, label=lab)
    ax[0].set_xlabel("Qualité géométrique D1 (dB)"); ax[1].set_xlabel("Qualité de la couleur Y (dB)")
    for x in ax:
        x.set_yscale("log"); x.set_ylabel("Énergie nette d'encodage (J)")
        x.set_yticks([6, 10, 20, 30]); x.set_yticklabels(["6", "10", "20", "30"]); x.minorticks_off()
    ax[0].legend(frameon=False, fontsize=8)
    ax[0].set_title("(a) selon la géométrie", fontsize=10); ax[1].set_title("(b) selon la couleur", fontsize=10)
    fig.tight_layout(); fig.savefig(os.path.join(outdir, "fig_options_gpcc.png")); plt.close(fig)

    # --- Figure 2 : V-PCC, rapports d'énergie et de bits à D1 égal
    opts = [("depth2", "Profondeur de partition 4→2"), ("rdoq_off", "RDOQ coupé"),
            ("ts_off", "Saut de transformée coupé"), ("seg256", "Voisins de segmentation 1024→256")]
    cols = ["#1f4e79", "#c0504d", "#7f7f7f", "#e0a030"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 4), sharey=False)
    w = 0.2
    for j, (key, ttl) in enumerate((("E", "(a) énergie d'encodage"), ("bpp", "(b) débit (bits)"))):
        for i, (v, lab) in enumerate(opts):
            _, res = ratios(V, v, "base", "D1", (key,))
            vals = [r[key] for _, _, r in res]
            ax[j].bar(np.arange(3) + (i - 1.5) * w, vals, w, color=cols[i], label=lab)
            for x, y in zip(np.arange(3) + (i - 1.5) * w, vals):
                ax[j].text(x, y + .01, f"{y:.2f}".replace(".", ","), ha="center", fontsize=6.5)
        ax[j].axhline(1, color="k", lw=.8)
        ax[j].set_xticks(range(3)); ax[j].set_xticklabels(["bas", "moyen", "haut"])
        ax[j].set_xlabel("Niveau de qualité D1 (15 / 50 / 85 % de la plage)")
        ax[j].set_ylabel("Rapport à la configuration CTC (1 = identique)")
        ax[j].set_title(ttl, fontsize=10); ax[j].set_ylim(0, 1.25)
    h, l = ax[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=8, loc="lower center", ncol=4)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); fig.savefig(os.path.join(outdir, "fig_options_vpcc.png")); plt.close(fig)


if __name__ == "__main__":
    main()
