#!/usr/bin/env python3
"""Analyse finale (partie A) : rapports a trois niveaux de qualite fixes, controle BD cubique, carte bits/energie."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import plot_results2 as P
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent; OUT = ROOT / "results_all/final"; OUT.mkdir(parents=True, exist_ok=True)
S = pd.read_csv(ROOT / "results_all/processed/summary_static.csv")
D = pd.read_csv(ROOT / "results_all/processed/summary_dyn.csv")
FAM = {**{c: "8i (4 corps, 10 bits)" for c in ["longdress_1300", "loot_1200", "soldier_0690", "redandblack_1550"]},
       **{c: "Owlii (2 corps, 11 bits)" for c in ["basketball_11", "dancer_11"]},
       **{c: "scans 10 bits" for c in ["shiva_10", "facade_10", "arco_10", "unicorn_10", "house_10"]},
       **{c: "natifs 12/13 bits" for c in ["shiva_12", "facade_12", "arco_12", "unicorn_13", "house_12"]}}
LEVELS = {"bas": 0.15, "moyen": 0.50, "haut": 0.85}
METR = {"bpp": "bpp", "E_enc": "E_enc", "E_dec": "E_dec", "t_enc": "t_enc"}
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)

def at(g, c, q, m, qv):
    d = P.curve(g, c, q, m)
    return float(10 ** np.interp(qv, d[q].to_numpy(), np.log10(d[m].to_numpy())))

def table(X, pairs, fam):
    rows = []
    for cn in sorted(X.content.unique()):
        g = X[X.content == cn]
        for c, ref in pairs:
            if c not in set(g.codec) or ref not in set(g.codec): continue
            for q in ("D1", "D2", "Y"):
                a, b = P.curve(g, ref, q, "bpp"), P.curve(g, c, q, "bpp")
                if len(a) < 2 or len(b) < 2: continue
                lo, hi = max(a[q].min(), b[q].min()), min(a[q].max(), b[q].max())
                if hi <= lo: continue
                for lv, f in LEVELS.items():
                    qv = lo + f * (hi - lo)
                    row = dict(famille=fam(cn), content=cn, paire=f"{c}/{ref}", qualite=q, niveau=lv, q_value=qv)
                    for k, m in METR.items(): row["r_" + k] = at(g, c, q, m, qv) / at(g, ref, q, m, qv)
                    rows.append(row)
    T = pd.DataFrame(rows); T["niveau"] = pd.Categorical(T.niveau, list(LEVELS), ordered=True); return T

def show(T, title, qs=("D1", "Y")):
    t = T[T.qualite.isin(qs)].groupby(["paire", "famille", "qualite", "niveau"], observed=True).agg(
        n=("content", "nunique"), bits=("r_bpp", P.gmean), E_enc=("r_E_enc", P.gmean), E_dec=("r_E_dec", P.gmean), t_enc=("r_t_enc", P.gmean))
    print(f"\n=== {title} (moyennes geometriques ; < 1 : le codec est plus petit ou plus economique) ==="); print(t.round(3).to_string())

TS = table(S, [("vpcc", "gpcc"), ("draco", "gpcc")], lambda c: FAM[c]); TS.to_csv(OUT / "levels_static.csv", index=False)
TD = table(D, [("vpcc_ai", "gpcc"), ("vpcc_ld", "gpcc"), ("vpcc_ra", "gpcc"), ("draco", "gpcc"), ("vpcc_ra", "vpcc_ai"), ("vpcc_ld", "vpcc_ai")],
           lambda c: "dynamique"); TD.to_csv(OUT / "levels_dyn.csv", index=False)
show(TS, "STATIQUE, trois niveaux de qualite"); show(TD, "DYNAMIQUE, trois niveaux de qualite")

m = TS[(TS.qualite == "D1") & (TS.niveau == "moyen")][["famille", "content", "paire", "r_bpp", "r_E_enc", "r_E_dec", "r_t_enc"]]
print("\n=== STATIQUE par contenu, D1, niveau moyen ==="); print(m.round(3).to_string(index=False))

rows = []
for cn in sorted(S.content.unique()):
    g = S[S.content == cn]
    for c in ("vpcc", "draco"):
        if c not in set(g.codec): continue
        for q in ("D1", "D2", "Y"):
            r, lo, hi, bd = P.ratio_eq(g, q, "bpp", "gpcc", c)
            if np.isfinite(r) and np.isfinite(bd): rows.append(dict(content=cn, codec=c, qualite=q, lineaire=r, cubique=bd, ecart_pct=100 * (bd / r - 1)))
B = pd.DataFrame(rows); B.to_csv(OUT / "bd_check.csv", index=False)
print(f"\n=== CONTROLE : BD cubique contre interpolation lineaire ({len(B)} comparaisons) ===")
print("ecart relatif : mediane %.1f %% | 90e percentile de |ecart| %.1f %% | max |ecart| %.1f %%" % (
    B.ecart_pct.median(), np.percentile(B.ecart_pct.abs(), 90), B.ecart_pct.abs().max()))
print(B.assign(a=B.ecart_pct.abs()).sort_values("a", ascending=False).head(5).drop(columns="a").round(3).to_string(index=False))

fig, ax = plt.subplots(figsize=(9, 6.5))
col = {"vpcc": "tab:red", "draco": "tab:green", "vpcc_ra": "tab:red", "vpcc_ai": "tab:orange", "vpcc_ld": "tab:purple"}
mk = {"8i (4 corps, 10 bits)": "o", "Owlii (2 corps, 11 bits)": "s", "scans 10 bits": "^", "natifs 12/13 bits": "D"}
T1 = TS[(TS.qualite == "D1") & (TS.niveau == "moyen")].copy(); T1["codec"] = T1.paire.str.split("/").str[0]
for (c, f), g in T1.groupby(["codec", "famille"]):
    ax.scatter(g.r_bpp, g.r_E_enc, c=col[c], marker=mk[f], s=55, alpha=.8, label=f"statique : {c} - {f}")
T2 = TD[(TD.qualite == "D1") & (TD.niveau == "moyen") & TD.paire.str.endswith("/gpcc")].copy(); T2["codec"] = T2.paire.str.split("/").str[0]
for c, g in T2.groupby("codec"): ax.scatter(g.r_bpp, g.r_E_enc, c=col[c], marker="*", s=130, edgecolors="k", label=f"dynamique : {c}")
ax.axvline(1, c="gray", lw=.8, ls="--"); ax.axhline(1, c="gray", lw=.8, ls="--"); ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("Bits par rapport a G-PCC, a D1 egal (< 1 : moins de bits)"); ax.set_ylabel("Energie d'encodage par rapport a G-PCC (< 1 : moins d'energie)")
ax.set_title("Carte bits / energie : un point par contenu (G-PCC = point (1, 1))"); ax.grid(alpha=.3, which="both"); ax.legend(fontsize=6.5, loc="best")
fig.tight_layout(); fig.savefig(OUT / "tradeoff_map.png", dpi=150); plt.close(fig)
print("\nfichiers dans", OUT)
