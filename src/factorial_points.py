"""Influence de chaque parametre d'un point de fonctionnement (plan factoriel 3x3).
Redandblack 1550. Lignes = param1, colonnes = param2, valeurs = moyennes des campagnes
results_factorial_gpcc / results_factorial_vpcc (cellules s{i}q{j} et g{i}a{j})."""
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

OUT = Path("results_all/final"); (OUT / "figures").mkdir(parents=True, exist_ok=True)

DATA = {
 "G-PCC": dict(p1="échelle de position", p2="QP couleur",
   E_enc=[6.029,6.072,6.078, 12.124,12.082,12.102, 25.016,25.068,25.142],
   t_enc=[0.51,0.51,0.52, 0.99,0.99,0.99, 2.05,2.05,2.06],
   bpp=[0.0249,0.0300,0.0935, 0.2468,0.2875,0.7862, 0.7705,0.8542,1.8369],
   D1=[52.798]*3+[63.212]*3+[70.386]*3,
   Y=[22.954,26.645,30.192, 26.895,30.939,36.601, 28.611,32.762,40.794]),
 "V-PCC": dict(p1="QP géométrie", p2="QP couleur",
   E_enc=[475.182,484.785,508.010, 494.917,506.465,536.699, 529.899,538.114,572.537],
   t_enc=[41.02,41.50,43.85, 42.69,43.41,46.31, 45.55,46.45,49.43],
   bpp=[0.1619,0.3027,0.8339, 0.2071,0.3523,0.8987, 0.3446,0.4926,1.0528],
   D1=[65.751]*3+[68.885]*3+[70.753]*3,
   Y=[32.270,35.763,39.271, 32.297,36.160,40.212, 32.279,36.305,40.970])}
LOGS = {"E_enc", "t_enc", "bpp"}
LAB = {"E_enc": "Énergie", "t_enc": "Temps", "bpp": "Débit (bpp)", "D1": "D1", "Y": "Y"}

def decompose(M):
    g = M.mean(); a = M.mean(1); b = M.mean(0)
    ssa = 3 * ((a - g) ** 2).sum(); ssb = 3 * ((b - g) ** 2).sum(); sst = ((M - g) ** 2).sum()
    sh = 100 * np.array([ssa, ssb, sst - ssa - ssb]) / sst
    return sh, a[2] - a[0], b[2] - b[0]

rows = []
for codec, d in DATA.items():
    for k in LAB:
        M = np.array(d[k], float).reshape(3, 3)
        if k in LOGS: M = np.log(M)
        sh, ea, eb = decompose(M)
        if k in LOGS: ea, eb = np.exp(ea), np.exp(eb)
        rows.append(dict(codec=codec, grandeur=k, param1=d["p1"], param2=d["p2"],
                         part_p1=round(max(sh[0], 0), 1), part_p2=round(max(sh[1], 0), 1),
                         part_interaction=round(max(sh[2], 0), 1),
                         effet_p1_extremes=round(ea, 3), effet_p2_extremes=round(eb, 3),
                         unite="facteur" if k in LOGS else "dB"))
df = pd.DataFrame(rows)
df.to_csv(OUT / "facteurs_points.csv", index=False)
print(df.to_string(index=False))

C = ["#1f77b4", "#ff7f0e", "#9e9e9e"]
fig, axes = plt.subplots(1, 2, figsize=(11, 4), sharey=True)
for ax, (codec, d) in zip(axes, DATA.items()):
    sub = df[df.codec == codec].reset_index(drop=True)
    y = np.arange(len(sub))[::-1]
    left = np.zeros(len(sub))
    for col, c, lab in [("part_p1", C[0], d["p1"]), ("part_p2", C[1], d["p2"]),
                        ("part_interaction", C[2], "interaction")]:
        ax.barh(y, sub[col], left=left, color=c, label=lab)
        for yi, l, v in zip(y, left, sub[col]):
            if v >= 8: ax.text(l + v / 2, yi, f"{v:.0f} %", ha="center", va="center",
                               color="white", fontsize=9)
        left += sub[col].values
    ax.set_yticks(y); ax.set_yticklabels([LAB[k] for k in sub.grandeur])
    ax.set_xlim(0, 100); ax.set_xlabel("part de la variance (%)")
    ax.set_title(f"{codec} : influence de chaque paramètre", fontsize=10)
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, -0.38), ncol=3, frameon=False, fontsize=8)
    for s in ("top", "right"): ax.spines[s].set_visible(False)
fig.tight_layout()
fig.savefig(OUT / "figures" / "fig_facteurs_points.png", dpi=200, bbox_inches="tight")
print("OK ->", OUT / "figures" / "fig_facteurs_points.png")
