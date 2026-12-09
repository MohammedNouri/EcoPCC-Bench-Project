#!/usr/bin/env python3
"""Incertitude de l'énergie par étape : médiane et écart interquartile (Q1 à Q3) de chaque étape.

Lit results_modular/<campagne>/stages.csv (une ligne par répétition et par étape) et écrit
data/modular_stats.csv ; affiche un tableau par campagne. Pour Draco, la part de la couleur est une
différence de deux médianes : on donne aussi la médiane et l'écart interquartile des 'différences
par paires' (chaque répétition complète moins chaque répétition sans couleur).
Usage : python3 src/modular_stats.py [campagne ...]   (par défaut : toutes celles qui existent)
"""
import csv, glob, os, statistics, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RM = os.path.join(ROOT, "results_modular")


def quart(v):
    v = sorted(v)
    if len(v) < 4:
        return v[0], v[-1]
    q = statistics.quantiles(v, n=4, method="inclusive")
    return q[0], q[2]


def load(d):
    rows = list(csv.DictReader(open(os.path.join(RM, d, "stages.csv"))))
    stages = list(dict.fromkeys(r["stage"] for r in rows))
    out = {}
    for s in stages:
        out[s] = dict(t=[float(r["t_s"]) for r in rows if r["stage"] == s],
                      e=[float(r["E_net_J"]) for r in rows if r["stage"] == s])
    return out


def main():
    names = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(RM, "*")) if os.path.exists(os.path.join(p, "stages.csv")))
    out = []
    for d in names:
        S = load(d)
        n = len(S["TOTAL"]["e"])
        print(f"\n{d}  ({n} répétitions)")
        print(f"{'étape':24s} {'temps s (Q1-Q3)':>20s} {'énergie J (Q1-Q3)':>22s} {'IQR/méd.':>9s}")
        for s, v in S.items():
            mt, me = statistics.median(v["t"]), statistics.median(v["e"])
            t1, t3 = quart(v["t"]); e1, e3 = quart(v["e"])
            rel = (e3 - e1) / me if me else float("nan")
            print(f"{s:24s} {mt:7.2f} ({t1:.2f}-{t3:.2f})   {me:8.1f} ({e1:.1f}-{e3:.1f})   {100*rel:7.1f} %")
            out.append(dict(campagne=d, etape=s, n=len(v["e"]), t_med=round(mt, 3), t_q1=round(t1, 3), t_q3=round(t3, 3),
                            E_med=round(me, 3), E_q1=round(e1, 3), E_q3=round(e3, 3)))
    if "draco_rb_full" in names and "draco_rb_geo" in names:
        F, G = load("draco_rb_full")["TOTAL"]["e"], load("draco_rb_geo")["TOTAL"]["e"]
        Ft, Gt = load("draco_rb_full")["TOTAL"]["t"], load("draco_rb_geo")["TOTAL"]["t"]
        de = [f - g for f in F for g in G]
        dt = [f - g for f in Ft for g in Gt]
        part = [100 * (f - g) / f for f in F for g in G]
        q1, q3 = quart(de); p1, p3 = quart(part); t1, t3 = quart(dt)
        print("\nDraco, couleur par différence de toutes les paires (%d paires)" % len(de))
        print(f"  énergie : {statistics.median(de):.2f} J (Q1-Q3 {q1:.2f}-{q3:.2f}) ; temps : {statistics.median(dt):.3f} s (Q1-Q3 {t1:.3f}-{t3:.3f})")
        print(f"  part de l'énergie : {statistics.median(part):.0f} % (Q1-Q3 {p1:.0f}-{p3:.0f} %)")
        out.append(dict(campagne="draco_difference", etape="couleur", n=len(de), t_med=round(statistics.median(dt), 3), t_q1=round(t1, 3),
                        t_q3=round(t3, 3), E_med=round(statistics.median(de), 3), E_q1=round(q1, 3), E_q3=round(q3, 3)))
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    p = os.path.join(ROOT, "data", "modular_stats.csv")
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, list(out[0])); w.writeheader(); w.writerows(out)
    print("\nécrit :", p)


if __name__ == "__main__":
    main()
