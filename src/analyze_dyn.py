#!/usr/bin/env python3
"""Analyse du dynamique : rapports a qualite egale par sequence, gain de la prediction temporelle, courbes."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import plot_results2 as P

res = Path.home() / "ecopcc-bench/results_dyn"
s = pd.read_csv(res / "processed/summary.csv")
out = res / "figures"; out.mkdir(exist_ok=True)
P.COL.update({"vpcc_ai": "tab:orange", "vpcc_ra": "tab:red", "vpcc_ld": "tab:purple"})
P.MK.update({"vpcc_ai": "v", "vpcc_ra": "s", "vpcc_ld": "D"})
P.LAB.update({"vpcc_ai": "V-PCC All-Intra", "vpcc_ra": "V-PCC Random-Access", "vpcc_ld": "V-PCC Low-Delay"})
codecs = [c for c in ["gpcc", "draco", "vpcc_ai", "vpcc_ld", "vpcc_ra"] if c in set(s.codec)]
contents = sorted(s.content.unique())
P.fig_rd(s, contents, codecs, out); P.fig_cost(s, contents, codecs, out); P.fig_tradeoff(s, contents, codecs, out)
print("figures dans", out)
pd.set_option("display.width", 220)
def table(ref, others, label):
    rows = []
    for cn in contents:
        g = s[s.content == cn]
        for c in others:
            if c not in set(g.codec) or ref not in set(g.codec): continue
            for q in ("D1", "D2", "Y"):
                for m in ("bpp", "t_enc", "E_enc", "t_dec", "E_dec"):
                    r, lo, hi, _ = P.ratio_eq(g, q, m, ref, c)
                    rows.append(dict(sequence=cn, codec=c, qualite=q, metrique=m, ratio=r, plage=f"{lo:.1f}-{hi:.1f}"))
    d = pd.DataFrame(rows)
    if d.empty: print(f"\n{label} : aucune comparaison possible"); return
    print(f"\n{label} (rapport codec / {ref} a qualite egale ; < 1 : plus petit ou plus rapide)")
    print(d.pivot_table(index=["sequence", "codec", "qualite"], columns="metrique", values="ratio").round(3).to_string())
    print("plages de qualite communes :"); print(d[d.metrique == "bpp"][["sequence", "codec", "qualite", "plage"]].to_string(index=False))
table("gpcc", [c for c in codecs if c != "gpcc"], "Tous les codecs par rapport a G-PCC")
table("vpcc_ai", [c for c in ("vpcc_ld", "vpcc_ra") if c in codecs], "Gain de la prediction temporelle (par rapport a V-PCC All-Intra)")
