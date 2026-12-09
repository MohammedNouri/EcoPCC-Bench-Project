#!/usr/bin/env python3
"""Partie B : de quoi depend l'energie ? Decomposition puissance x temps, modeles du temps, amplitude des facteurs."""
from pathlib import Path
import numpy as np
import pandas as pd
ROOT = Path(__file__).resolve().parent.parent; REF = 3.57
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300)
gm = lambda x: float(np.exp(np.log(x[x > 0]).mean()))
def ols(X, y):
    A = np.column_stack([np.ones(len(y)), X]); b, *_ = np.linalg.lstsq(A, y, rcond=None); res = y - A @ b
    return b, 1 - res.var() / y.var()

def runs(d):
    r = pd.read_csv(ROOT / d / "raw/runs.csv"); r["campagne"] = d; return r
R = pd.concat([runs(d) for d in ["results", "results_ext", "results_draco", "results_soldier", "results_owlii", "results_rb", "results_dyn"]], ignore_index=True)
E = R[(R.phase == "enc") & (R.wall_s > 0.5)].copy()
E["E_ref"] = (E.energy_raw_j - REF * E.wall_s).clip(lower=0); E["P_net"] = E.E_ref / E.wall_s

print("=== 1. Puissance nette pendant l'encodage (W), repos de reference 3,57 W, frequence libre ===")
print(E.groupby("codec").P_net.describe(percentiles=[.05, .5, .95])[["count", "5%", "50%", "95%"]].round(2).to_string())
print("\nmediane de la puissance par contenu (min / mediane / max) :")
print(E.groupby(["codec", "content"]).P_net.median().groupby("codec").agg(["min", "median", "max"]).round(2).to_string())

print("\n=== 2. Energie contre temps (regression log-log, un point par execution) ===")
rows = []
for c, g in E[E.E_ref > 0].groupby("codec"):
    b, r2 = ols(np.log(g.wall_s.to_numpy()), np.log(g.E_ref.to_numpy())); rows.append(dict(codec=c, n=len(g), pente=b[1], R2=r2))
print(pd.DataFrame(rows).round(4).to_string(index=False))

S = pd.read_csv(ROOT / "results_all/processed/summary_static.csv")
S = S[(S.t_enc > 0) & (S.pts_src > 0) & (S.bpp > 0)]
print("\n=== 3. Qu'est-ce qui explique le temps d'encodage ? (statique, log-log ; erreur en laissant un contenu de cote) ===")
rows = []
for c, df in S.groupby("codec"):
    for name, feats in (("points", ["pts_src"]), ("points + debit", ["pts_src", "bpp"])):
        X = np.column_stack([np.log(df[f].to_numpy()) for f in feats]); y = np.log(df.t_enc.to_numpy()); b, r2 = ols(X, y)
        errs = []
        for cn in df.content.unique():
            tr, te = df[df.content != cn], df[df.content == cn]
            bt, _ = ols(np.column_stack([np.log(tr[f].to_numpy()) for f in feats]), np.log(tr.t_enc.to_numpy()))
            pred = bt[0] + np.column_stack([np.log(te[f].to_numpy()) for f in feats]) @ bt[1:]
            errs += list(np.abs(np.exp(pred) / te.t_enc.to_numpy() - 1))
        rows.append(dict(codec=c, modele=name, n=len(df), R2=r2, coefficients=" ".join(f"{v:+.2f}" for v in b[1:]), erreur_LOCO_mediane_pct=100 * np.median(errs)))
print(pd.DataFrame(rows).round(3).to_string(index=False))

print("\n=== 4. Frequence : energie brute du paquet, temps, puissance, energie x temps ===")
F = pd.read_csv(ROOT / "results_factors/raw/runs.csv"); F = F[F.phase == "enc"].copy(); F["E_ref"] = (F.energy_raw_j - REF * F.wall_s).clip(lower=0)
fr = F[F.factor == "freq"].groupby(["codec", "level"]).agg(t=("wall_s", "median"), Eraw=("energy_raw_j", "median"), n=("rep", "count")).reset_index()
fr["P_raw_W"] = fr.Eraw / fr.t; fr["E_x_t"] = fr.Eraw * fr.t; fr["MHz"] = fr.level.astype(int) / 1000
print(fr[["codec", "MHz", "t", "Eraw", "P_raw_W", "E_x_t", "n"]].round(2).to_string(index=False))

print("\n=== 5. Amplitude de chaque facteur sur l'energie d'encodage (rapport max / min) ===")
rows = []
S["rang"] = S.groupby(["codec", "content"]).bpp.rank(method="first")
for c, g in S.groupby("codec"):
    rows.append(dict(facteur="point de fonctionnement (meme contenu)", codec=c, amplitude=g.groupby("content").E_enc.agg(lambda x: x.max() / x.min()).median(), nature="observation"))
    rows.append(dict(facteur="contenu (meme rang de point)", codec=c, amplitude=g.groupby("rang").E_enc.agg(lambda x: x.max() / x.min()).median(), nature="observation"))
cell = lambda f: F[F.factor == f].assign(level=lambda d: d.level.astype(int)).groupby(["codec", "level"]).agg(Eref=("E_ref", "median"), Eraw=("energy_raw_j", "median")).reset_index()
npt = cell("npts")
for c, g in npt.groupby("codec"): rows.append(dict(facteur="nombre de points (x4, sous-echantillon aleatoire)", codec=c, amplitude=g.set_index("level").Eref[100] / g.set_index("level").Eref[25], nature="controle (limite : change aussi la structure)"))
for c, g in cell("freq").groupby("codec"): rows.append(dict(facteur="frequence (energie brute)", codec=c, amplitude=g.Eraw.max() / g.Eraw.min(), nature="controle"))
th = cell("threads"); rows.append(dict(facteur="threads (nbThread 1 a 8)", codec="vpcc", amplitude=th.Eref.max() / th.Eref.min(), nature="controle"))
cl = cell("cl").set_index("level"); rows.append(dict(facteur="niveau -cl (0 a 7)", codec="draco", amplitude=cl.Eref[7] / cl.Eref[0], nature="controle"))
LS = pd.read_csv(ROOT / "results_all/final/levels_static.csv"); LD = pd.read_csv(ROOT / "results_all/final/levels_dyn.csv")
for p, g in LS[(LS.qualite == "D1") & (LS.niveau == "moyen")].groupby("paire"): rows.append(dict(facteur="codec (a D1 egal, niveau moyen)", codec=p, amplitude=gm(g.r_E_enc), nature="observation (moyenne geometrique)"))
g = LD[(LD.paire == "vpcc_ra/vpcc_ai") & (LD.qualite == "D1") & (LD.niveau == "moyen")]; rows.append(dict(facteur="prediction temporelle (RA / AI)", codec="vpcc", amplitude=gm(g.r_E_enc), nature="observation"))
A = pd.DataFrame(rows); A["amplitude"] = A.amplitude.where(A.amplitude >= 1, 1 / A.amplitude)
print(A.sort_values("amplitude", ascending=False).round(2).to_string(index=False))
A.to_csv(ROOT / "results_all/final/factor_amplitudes.csv", index=False); print("\nfichier : results_all/final/factor_amplitudes.csv")
