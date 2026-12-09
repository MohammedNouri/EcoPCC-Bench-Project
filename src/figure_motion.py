#!/usr/bin/env python3
"""Figure : gain V-PCC RA/AI (bits à D1 égal) vs mouvement et texture, par séquence.
Usage : python3 src/figure_motion.py [--csv results_all/final/motion_texture.csv]
                                     [--summary results_all/processed/summary_dyn.csv]
                                     [--out results_all/final/figures/gain_vs_mouvement.png]
Entrées : motion_texture.csv (sorti de motion_texture.py) et summary_dyn.csv (vpcc_ai / vpcc_ra).
Le gain et son min-max par niveau sont recalculés ici depuis summary_dyn.csv (interpolation log-linéaire
de ln(octets) en fonction de D1, niveaux 15/50/85 % de la plage commune, moyenne géométrique)."""
import argparse, os
import numpy as np, pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import NullLocator
from scipy.stats import spearmanr

ap = argparse.ArgumentParser()
ap.add_argument('--csv', default='results_all/final/motion_texture.csv')
ap.add_argument('--summary', default='results_all/processed/summary_dyn.csv')
ap.add_argument('--out', default='results_all/final/figures/gain_vs_mouvement.png')
a = ap.parse_args()

mt = pd.read_csv(a.csv).set_index('sequence')
sm = pd.read_csv(a.summary)

def ratio_levels(content):
    def curve(codec):
        d = sm[(sm.codec == codec) & (sm.content == content)].sort_values('D1')
        return d.D1.values, np.log(d.bytes.values)
    xa, ya = curve('vpcc_ai'); xr, yr = curve('vpcc_ra')
    lo, hi = max(xa[0], xr[0]), min(xa[-1], xr[-1])
    qs = [lo + t * (hi - lo) for t in (.15, .5, .85)]
    return np.array([np.exp(np.interp(q, xr, yr) - np.interp(q, xa, ya)) for q in qs])

names = [n for n in ['Soldier', 'Loot', 'Redandblack', 'Longdress'] if n in mt.index]
gain, lo, hi = {}, {}, {}
for n in names:
    r = ratio_levels(n.lower())
    gain[n] = float(np.exp(np.log(r).mean())); lo[n] = r.min(); hi[n] = r.max()
    print(f"{n}: niveaux {np.round(r, 3)} -> gain {gain[n]:.3f}")

x_immob = [100 * mt.loc[n, 'part_immobile'] if mt.loc[n, 'part_immobile'] <= 1 else mt.loc[n, 'part_immobile'] for n in names]
x_dy = [mt.loc[n, 'dY_temporel'] for n in names]
x_tex = [mt.loc[n, 'texture_locale'] for n in names]
g = [gain[n] for n in names]
rho = lambda x: spearmanr(x, g)[0]
fmt = lambda v: f"{v:.2f}".replace('.', ',').replace('-', '−')

plt.rcParams.update({'font.size': 9, 'axes.spines.top': False, 'axes.spines.right': False})
fig, axs = plt.subplots(1, 3, figsize=(7.2, 3.0), sharey=True)
cfg = [(x_immob, "Points immobiles\nentre images (%)", "Plus d'immobilité,\nplus de gain"),
       (x_dy, "Variation de luminance\nentre images (échelle log)", "Même sens avec la\nvariation de couleur"),
       (x_tex, "Texture locale\n(niveaux de luminance)", "Aucun lien avec\nla texture locale")]
col, exc = '#1f4e79', '#d95f02'
for ax, (x, xl, t) in zip(axs, cfg):
    for n, xi in zip(names, x):
        c = exc if n == 'Longdress' else col
        ax.errorbar(xi, gain[n], yerr=[[gain[n] - lo[n]], [hi[n] - gain[n]]], fmt='o', color=c, ms=6, capsize=2, lw=1)
        ax.annotate(n, (xi, gain[n]), xytext=(5, 5), textcoords='offset points', color=c)
    ax.set_xlabel(xl); ax.set_title(t, loc='left', fontsize=9)
    ax.text(0.97, 0.05, f"ρ = {fmt(rho(x))}", transform=ax.transAxes, ha='right')
    ax.margins(0.22)
axs[0].set_ylabel("Gain RA ÷ AI (bits, D1 égal)")
axs[1].set_xscale('log'); axs[1].xaxis.set_minor_locator(NullLocator())
ticks = [2, 5, 10, 16]; axs[1].set_xticks(ticks); axs[1].set_xticklabels([str(t) for t in ticks])
for ax, l in zip(axs, 'abc'):
    ax.text(-0.18, 1.12, l, transform=ax.transAxes, fontweight='bold', fontsize=10)
fig.tight_layout()
os.makedirs(os.path.dirname(a.out) or '.', exist_ok=True)
fig.savefig(a.out, dpi=400, bbox_inches='tight')
pd.DataFrame({'sequence': names, 'gain': g, 'gain_min': [lo[n] for n in names], 'gain_max': [hi[n] for n in names]}) \
  .to_csv(os.path.splitext(a.out)[0] + '_gains.csv', index=False)
print('écrit', a.out)
