#!/usr/bin/env python3
"""Validation « hold-out » : trois points (r1, r3, r5) suffisent-ils pour V-PCC ?

On interpole log(grandeur) en fonction de la qualité à partir de r1, r3, r5
(même méthode qu'en section 6.2), on lit la valeur prédite à la qualité mesurée
de r2 et de r4, et on la compare à la valeur mesurée. Erreur = prédit/mesuré - 1.

Usage :
  python3 src/check_three_points.py [--processed results_all/processed]
        [--extra-dyn CSV [CSV ...]]  [--out results_all/final/three_points_check.csv]
--extra-dyn : summary_dyn.csv de la campagne r2/r4 (lignes r2 et r4 ajoutées
              à celles de results_all/processed/summary_dyn.csv).
"""
import argparse, os, sys
import numpy as np, pandas as pd

QUAL = ["D1", "Y"]
QTY = {"bpp": "bits (bpp)", "E_enc": "énergie d'encodage", "t_enc": "temps d'encodage"}

def predict(q3, v3, q):
    """interpolation linéaire de log(v) en fonction de la qualité (r1, r3, r5)."""
    o = np.argsort(q3)
    return float(np.exp(np.interp(q, np.array(q3)[o], np.log(np.array(v3)[o]))))

def holdout(df, label):
    rows = []
    for (codec, content), g in df.groupby(["codec", "content"]):
        g = g.set_index("rate")
        if not {"r1", "r3", "r5"} <= set(g.index):
            continue
        for held in ("r2", "r4"):
            if held not in g.index:
                continue
            for qn in QUAL:
                q3 = [g.loc[r, qn] for r in ("r1", "r3", "r5")]
                if not (min(q3) <= g.loc[held, qn] <= max(q3)):
                    continue  # hors plage : pas d'extrapolation
                for vn in QTY:
                    v3 = [g.loc[r, vn] for r in ("r1", "r3", "r5")]
                    p = predict(q3, v3, g.loc[held, qn])
                    m = g.loc[held, vn]
                    rows.append(dict(jeu=label, codec=codec, content=content, point=held,
                                     qualite=qn, grandeur=vn, predit=p, mesure=m,
                                     erreur_pct=100 * (p / m - 1)))
    return pd.DataFrame(rows)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--processed", default="results_all/processed")
    ap.add_argument("--extra-dyn", nargs="*", default=[])
    ap.add_argument("--out", default="results_all/final/three_points_check.csv")
    a = ap.parse_args()
    st = pd.read_csv(os.path.join(a.processed, "summary_static.csv"))
    st = st[st.codec == "vpcc"]
    dy = pd.read_csv(os.path.join(a.processed, "summary_dyn.csv"))
    dy = dy[dy.codec.str.startswith("vpcc")]
    for f in a.extra_dyn:
        dy = pd.concat([dy, pd.read_csv(f)], ignore_index=True)
    dy = dy.drop_duplicates(["codec", "content", "rate"], keep="last")
    res = pd.concat([holdout(st, "statique"), holdout(dy, "dynamique")], ignore_index=True)
    if res.empty:
        sys.exit("aucun cas exploitable (r1, r3, r5 et r2 ou r4 requis)")
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    res.to_csv(a.out, index=False)
    res["abs"] = res.erreur_pct.abs()
    s = (res.groupby(["jeu", "qualite", "grandeur"]).abs.agg(n="count", mediane="median", max="max").round(1))
    print(s.to_string())
    print("\n(erreur absolue en %, prédit par r1/r3/r5 contre mesuré à r2 et r4)")
    print("écrit :", a.out)

if __name__ == "__main__":
    main()
