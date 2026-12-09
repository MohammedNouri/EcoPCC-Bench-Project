#!/usr/bin/env python3
"""Revue : integrite, energie unifiee (repos de reference commun), rapports a qualite egale (statique et dynamique)."""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import plot_results2 as P

ROOT = Path(__file__).resolve().parent.parent
REF = float(sys.argv[1]) if len(sys.argv) > 1 else 3.57
STATIC = ["results", "results_ext", "results_draco", "results_soldier", "results_owlii", "results_rb"]
HUM = ["longdress_1300", "loot_1200", "soldier_0690", "redandblack_1550", "basketball_11", "dancer_11"]
SCAN = ["shiva_10", "facade_10", "arco_10", "unicorn_10", "house_10"]
NAT = ["shiva_12", "facade_12", "arco_12", "unicorn_13", "house_12"]
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 500)

print("=== 1. integrite des campagnes ===")
for d in STATIC + ["results_dyn", "results_factors"]:
    try:
        runs = pd.read_csv(ROOT / d / "raw/runs.csv")
    except FileNotFoundError:
        print(f"{d:16s} ABSENT"); continue
    qf = ROOT / d / ("raw/series.csv" if d == "results_dyn" else "raw/quality.csv")
    ser = pd.read_csv(qf) if qf.exists() else None
    k = [c for c in ("codec", "content", "rate", "factor", "level", "phase") if c in runs.columns]
    g = runs.groupby(k).agg(t=("wall_s", "mean"), cv=("wall_s", lambda x: 100 * x.std() / x.mean()),
                            ecv=("energy_net_j", lambda x: 100 * x.std() / x.mean()), bg=("bg_cpu_pct", "max"),
                            temp=("temp_c", "max"), n=("rep", "count"))
    lg = g[g.t > 1]
    fl = ROOT / d / "raw/failures.csv"; nf = len(pd.read_csv(fl)) if fl.exists() else 0
    det = f"{bool(ser.deterministic.all())}" if ser is not None and "deterministic" in ser else "-"
    print(f"{d:16s} series {len(ser) if ser is not None else len(g):3d} | deterministes {det} | echecs {nf} | n_min {g.n.min()} | "
          f"CV temps max {lg.cv.max():.1f} % | CV energie max {lg.ecv.max():.1f} % | activite max {g.bg.max():.1f} % | T max {g.temp.max():.0f} C")
print("\n=== 2. reperes de repos mesures (W) ===")
for d in STATIC + ["results_dyn", "results_factors"]:
    f = ROOT / d / "raw/idle.csv"
    if f.exists():
        i = pd.read_csv(f); print(f"{d:16s}", " | ".join(f"{r.label} {r.median_w:.2f}" for r in i.itertuples()))

def unify(d):
    base = ROOT / d / "processed"; keep = base / "summary_blockidle.csv"
    cur = pd.read_csv(base / "summary.csv")
    if "idle_ref_w" not in cur.columns: cur.to_csv(keep, index=False)
    s = pd.read_csv(keep); runs = pd.read_csv(ROOT / d / "raw/runs.csv")
    runs["E_ref"] = (runs.energy_raw_j - REF * runs.wall_s).clip(lower=0)
    g = runs.groupby(["codec", "content", "rate", "phase"]).E_ref.agg(["median", "std"]).unstack("phase")
    g.columns = [("E_" if a == "median" else "E_sd_") + b for a, b in g.columns]
    s = s.drop(columns=[c for c in g.columns if c in s.columns]).merge(g.reset_index(), on=["codec", "content", "rate"], how="left")
    s["idle_ref_w"] = REF; s.to_csv(base / "summary.csv", index=False); return s
print(f"\n=== 3. energie unifiee : repos de reference {REF} W pour toutes les campagnes ===")
frames = []
for d in STATIC:
    s = unify(d); s["campagne"] = d; frames.append(s)
S = pd.concat(frames, ignore_index=True)
S = S[~((S.codec == "draco") & S.rate.astype(str).str.startswith("o"))]
print("doublons (codec, contenu, point) :", int(S.duplicated(["codec", "content", "rate"]).sum()), "| lignes :", len(S))
(ROOT / "results_all/processed").mkdir(parents=True, exist_ok=True); S.to_csv(ROOT / "results_all/processed/summary_static.csv", index=False)
DD = unify("results_dyn"); DD.to_csv(ROOT / "results_all/processed/summary_dyn.csv", index=False)

def eqrow(g, c, ref):
    f = lambda q, m: P.ratio_eq(g, q, m, ref, c)[0]
    return dict(bpp_D1=f("D1", "bpp"), bpp_D2=f("D2", "bpp"), bpp_Y=f("Y", "bpp"), Eenc_D1=f("D1", "E_enc"), Edec_D1=f("D1", "E_dec"), tenc_D1=f("D1", "t_enc"))
print("\n=== 4. STATIQUE : rapport a G-PCC a qualite egale (< 1 : plus petit ou plus rapide) ===")
rows = []
for fam, lst in (("humains", HUM), ("scans10", SCAN), ("natifs", NAT)):
    for cn in lst:
        g = S[S.content == cn]
        for c in ("vpcc", "draco"):
            if c in set(g.codec) and "gpcc" in set(g.codec): rows.append(dict(famille=fam, content=cn, codec=c, **eqrow(g, c, "gpcc")))
T = pd.DataFrame(rows); T.to_csv(ROOT / "results_all/processed/static_equal_quality.csv", index=False)
cols = ["bpp_D1", "bpp_D2", "bpp_Y", "Eenc_D1", "Edec_D1", "tenc_D1"]
for c in ("vpcc", "draco"):
    t = T[T.codec == c]; print(f"\n--- {c} / gpcc"); print(t.drop(columns="codec").round(3).to_string(index=False))
    print("moyennes geometriques par famille :"); print(t.groupby("famille")[cols].agg(P.gmean).round(3).to_string())

print("\n=== 5. DYNAMIQUE : rapports a qualite egale ===")
codecs = set(DD.codec); pairs = [("vpcc_ra", "vpcc_ai"), ("vpcc_ld", "vpcc_ai"), ("vpcc_ai", "gpcc"), ("vpcc_ld", "gpcc"), ("vpcc_ra", "gpcc"), ("draco", "gpcc")]
rows = []
for seq in sorted(DD.content.unique()):
    g = DD[DD.content == seq]
    for c, ref in pairs:
        if c in codecs and ref in codecs: rows.append(dict(sequence=seq, paire=f"{c}/{ref}", **eqrow(g, c, ref)))
D = pd.DataFrame(rows); D.to_csv(ROOT / "results_all/processed/dyn_equal_quality.csv", index=False)
print(D.round(3).to_string(index=False))
print("\nmoyennes geometriques sur les sequences :"); print(D.groupby("paire")[cols].agg(P.gmean).round(3).to_string())
