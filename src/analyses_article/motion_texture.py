#!/usr/bin/env python3
"""Mesure mouvement et variation de texture par séquence (16 images) pour expliquer le gain RA/AI.
Usage: python3 src/motion_texture.py NOM=dossier_frames [NOM=dossier ...] [--gain gains.csv] [--out out.csv]
  dossier_frames : PLY ASCII ou binaires, triés par nom (16 premiers utilisés)
  gains.csv      : colonnes sequence,gain  (rapport bits RA/AI à D1 égal)
Dépend de numpy, scipy ; lecture PLY via plyfile (pip install plyfile)."""
import sys, glob, os, csv, numpy as np
from scipy.spatial import cKDTree
from plyfile import PlyData

def load(p):
    v = PlyData.read(p)['vertex']
    xyz = np.c_[v['x'], v['y'], v['z']].astype(float)
    rgb = np.c_[v['red'], v['green'], v['blue']].astype(float)
    y = 0.299*rgb[:, 0] + 0.587*rgb[:, 1] + 0.114*rgb[:, 2]
    return xyz, y

def stats(files):
    mot, dy, still, tex = [], [], [], []
    prev = None
    for f in files:
        xyz, y = load(f)
        tr = cKDTree(xyz)
        d, j = tr.query(xyz, k=7)
        tex.append(np.mean(np.abs(y[:, None] - y[j[:, 1:]])))   # texture spatiale locale
        if prev is not None:
            pxyz, py, ptr = prev
            d1, i1 = ptr.query(xyz)                              # image courante -> précédente
            mot.append(d1.mean())                                # déplacement moyen (unités voxel)
            still.append((d1 <= 1.0).mean())                     # part des points "immobiles"
            dy.append(np.mean(np.abs(y - py[i1])))               # variation de luminance aux points appariés
        prev = (xyz, y, tr)
    return np.mean(mot), np.mean(still), np.mean(dy), np.mean(tex)

args = [a for a in sys.argv[1:] if '=' in a and not a.startswith('--')]
gain = {}
if '--gain' in sys.argv:
    for r in csv.DictReader(open(sys.argv[sys.argv.index('--gain')+1])):
        gain[r['sequence']] = float(r['gain'])
rows = []
for a in args:
    name, d = a.split('=', 1)
    files = sorted(glob.glob(os.path.join(d, '*.ply')))[:16]
    m, s, dy, t = stats(files)
    rows.append((name, m, s, dy, t, gain.get(name, '')))
    print(f"{name}: déplacement {m:.3f} | immobiles {s:.1%} | dY temporel {dy:.2f} | texture locale {t:.2f} | gain {gain.get(name,'?')}")
out = sys.argv[sys.argv.index('--out')+1] if '--out' in sys.argv else 'results_all/final/motion_texture.csv'
os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
with open(out, 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['sequence', 'deplacement', 'part_immobile', 'dY_temporel', 'texture_locale', 'gain']); w.writerows(rows)
g = [(r[1], r[2], r[3], r[4], r[5]) for r in rows if r[5] != '']
if len(g) >= 4:
    from scipy.stats import spearmanr
    a = np.array(g, float)
    for k, nm in enumerate(['déplacement', 'part immobile', 'dY temporel', 'texture locale']):
        rho, p = spearmanr(a[:, k], a[:, 4]); print(f"Spearman gain vs {nm}: rho={rho:.2f} (p={p:.2f}, n={len(g)})")
