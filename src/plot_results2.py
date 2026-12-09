#!/usr/bin/env python3
"""EcoPCC-Bench : courbes et comparaisons a qualite egale pour N codecs.
Usage : plot_results2.py --summary S.csv --out DIR [--contents a,b] [--ref gpcc] [--tables-only] [--brief]"""
import argparse
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ORDER = ["gpcc", "vpcc", "draco"]
COL = {"gpcc": "tab:blue", "vpcc": "tab:red", "draco": "tab:green"}
MK = {"gpcc": "o", "vpcc": "s", "draco": "^"}
LAB = {"gpcc": "G-PCC (TMC13 octree+RAHT)", "vpcc": "V-PCC (TMC2 All-Intra)", "draco": "Draco 1.5.9 (cl 7)"}
QUAL = {"D1": "D1 PSNR (dB)", "D2": "D2 PSNR (dB)", "Y": "Y PSNR (dB)"}
COST = [("t_enc", "Temps encodage (s)"), ("E_enc", "Energie nette encodage (J)"),
        ("t_dec", "Temps decodage (s)"), ("E_dec", "Energie nette decodage (J)")]
METRICS = ["bpp", "t_enc", "E_enc", "t_dec", "E_dec"]

def curve(g, codec, q, m):
    d = g[(g.codec == codec) & (g[m] > 0) & np.isfinite(g[q])]
    return d.sort_values(q)

def ratio_eq(g, q, m, ref, c):
    """Rapport c/ref de la metrique m a qualite q egale (interpolation lineaire en log) + BD cubique."""
    a, b = curve(g, ref, q, m), curve(g, c, q, m)
    if len(a) < 2 or len(b) < 2: return np.nan, np.nan, np.nan, np.nan
    lo, hi = max(a[q].min(), b[q].min()), min(a[q].max(), b[q].max())
    if hi <= lo: return np.nan, lo, hi, np.nan
    x = np.linspace(lo, hi, 200)
    r = 10 ** np.mean(np.interp(x, b[q], np.log10(b[m])) - np.interp(x, a[q], np.log10(a[m])))
    bd = np.nan
    if len(a) >= 4 and len(b) >= 4:
        ia = np.polyint(np.polyfit(a[q], np.log10(a[m]), 3)); ib = np.polyint(np.polyfit(b[q], np.log10(b[m]), 3))
        bd = 10 ** (((np.polyval(ib, hi) - np.polyval(ib, lo)) - (np.polyval(ia, hi) - np.polyval(ia, lo))) / (hi - lo))
    return r, lo, hi, bd

def gmean(x):
    x = x.dropna(); x = x[x > 0]
    return float(np.exp(np.log(x).mean())) if len(x) else np.nan

def pareto(g):
    v = g[["bpp", "E_enc", "D1"]].to_numpy(); keep = []
    for p in v:
        dom = np.any((v[:, 0] <= p[0]) & (v[:, 1] <= p[1]) & (v[:, 2] >= p[2]) &
                     ((v[:, 0] < p[0]) | (v[:, 1] < p[1]) | (v[:, 2] > p[2])))
        keep.append(not dom)
    return np.array(keep)

def fig_rd(s, contents, codecs, out):
    n = len(contents); fig, axes = plt.subplots(n, 3, figsize=(15, 3.8 * n), squeeze=False)
    for i, cn in enumerate(contents):
        g = s[s.content == cn]
        for j, (q, ql) in enumerate(QUAL.items()):
            ax = axes[i][j]
            for c in codecs:
                d = curve(g, c, q, "bpp").sort_values("bpp")
                if d.empty: continue
                ax.plot(d.bpp, d[q], marker=MK[c], color=COL[c], label=LAB[c])
                for _, r in d.iterrows(): ax.annotate(r.rate, (r.bpp, r[q]), fontsize=6, xytext=(2, 2), textcoords="offset points")
            ax.set_xscale("log"); ax.set_xlabel("Debit (bits par point source)"); ax.set_ylabel(ql)
            ax.set_title(cn); ax.grid(alpha=.3)
            if i == 0 and j == 0: ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(out / "rd_curves.png", dpi=140); plt.close(fig)

def fig_cost(s, contents, codecs, out):
    n = len(contents); fig, axes = plt.subplots(n, 4, figsize=(18, 3.6 * n), squeeze=False)
    for i, cn in enumerate(contents):
        g = s[s.content == cn]
        for j, (m, ml) in enumerate(COST):
            ax = axes[i][j]
            for c in codecs:
                d = curve(g, c, "D1", m)
                if d.empty: continue
                sd = d[f"E_sd_{m[-3:]}"].fillna(0) if m.startswith("E_") and f"E_sd_{m[-3:]}" in d else None
                ax.errorbar(d.D1, d[m], yerr=sd, fmt=MK[c] + "-", color=COL[c], capsize=2, label=LAB[c])
            ax.set_yscale("log"); ax.set_xlabel("D1 PSNR (dB)"); ax.set_ylabel(ml); ax.set_title(cn); ax.grid(alpha=.3, which="both")
            if i == 0 and j == 0: ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(out / "cost_curves.png", dpi=140); plt.close(fig)

def fig_tradeoff(s, contents, codecs, out):
    n = len(contents); fig, axes = plt.subplots(1, n, figsize=(5.5 * n, 4.8), squeeze=False)
    for j, cn in enumerate(contents):
        ax = axes[0][j]
        g = s[(s.content == cn) & s.codec.isin(codecs) & (s.E_enc > 0) & np.isfinite(s.D1)].reset_index(drop=True)
        if g.empty: continue
        pm = pareto(g)
        for c in codecs:
            d = g[g.codec == c]; ax.scatter(d.bpp, d.E_enc, color=COL[c], marker=MK[c], s=40, label=LAB[c])
        for k, r in g.iterrows():
            if pm[k]: ax.scatter([r.bpp], [r.E_enc], s=130, facecolors="none", edgecolors="k", linewidths=1.4)
        ax.set_xscale("log"); ax.set_yscale("log"); ax.grid(alpha=.3, which="both")
        ax.set_xlabel("Debit (bpp)"); ax.set_ylabel("Energie nette encodage (J)"); ax.set_title(f"{cn} (cercle noir = non domine)")
        if j == 0: ax.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(out / "tradeoff.png", dpi=140); plt.close(fig)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summary", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--contents", default=""); ap.add_argument("--ref", default="gpcc")
    ap.add_argument("--tables-only", action="store_true"); ap.add_argument("--brief", action="store_true")
    a = ap.parse_args()
    s = pd.read_csv(a.summary)
    if a.contents: s = s[s.content.isin(a.contents.split(","))]
    codecs = [c for c in ORDER if c in set(s.codec)]; contents = sorted(s.content.unique())
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220); pd.set_option("display.max_rows", 500)
    print(f"{len(s)} lignes | {len(contents)} contenus | codecs : {codecs} | reference : {a.ref}")
    if "n_enc" in s and (s.n_enc < 3).any(): print("ATTENTION : certaines series ont moins de 3 repetitions")
    if "deterministic" in s and not s.deterministic.all(): print("ATTENTION : flux non deterministe")
    if not a.tables_only:
        fig_rd(s, contents, codecs, out); fig_cost(s, contents, codecs, out); fig_tradeoff(s, contents, codecs, out)
        print("figures dans", out)
    rows = []
    for cn in contents:
        g = s[s.content == cn]
        for c in codecs:
            if c == a.ref or a.ref not in set(g.codec) or c not in set(g.codec): continue
            for q in QUAL:
                for m in METRICS:
                    if m in g:
                        r, lo, hi, bd = ratio_eq(g, q, m, a.ref, c)
                        rows.append(dict(content=cn, codec=c, qualite=q, metrique=m, ratio=r, ratio_bd_cubique=bd, plage_min=lo, plage_max=hi))
    comp = pd.DataFrame(rows); comp.to_csv(out / "comparison_equal_quality.csv", index=False)
    if comp.empty: print("aucune comparaison possible"); return
    print(f"\nRapport codec / {a.ref} a qualite egale (< 1 : le codec est plus petit ou plus rapide)")
    if not a.brief:
        for c in [x for x in codecs if x != a.ref]:
            print(f"\n--- {c} / {a.ref}"); print(comp[comp.codec == c].pivot_table(index=["content", "qualite"], columns="metrique", values="ratio").round(3).to_string())
    summ = comp.groupby(["codec", "qualite", "metrique"]).ratio.agg(moy_geo=gmean, n=lambda x: int(x.notna().sum())).reset_index()
    print("\nMoyenne geometrique sur les contenus (n = nombre de contenus)")
    print(summ.pivot_table(index=["codec", "qualite"], columns="metrique", values="moy_geo").round(3).to_string())
    print("n contenus par codec :", summ.groupby("codec").n.max().to_dict())

if __name__ == "__main__":
    main()
