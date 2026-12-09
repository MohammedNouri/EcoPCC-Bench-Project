#!/usr/bin/env python3
"""Retire D bits de profondeur geometrique (coordonnees // 2**D) ; fusionne les doublons ;
couleur moyenne ; normales moyennees (signes alignes) puis renormalisees.
Usage: voxelize.py SRC.ply DST.ply DST_n.ply D   (DST : x y z r g b ; DST_n : + nx ny nz)"""
import sys
import numpy as np
from plyfile import PlyData, PlyElement

src, dst, dst_n, d = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
v = PlyData.read(src)['vertex'].data
xyz = np.floor(np.stack([v['x'], v['y'], v['z']], 1) / 2 ** d).astype(np.int64)
assert xyz.min() >= 0 and xyz.max() < (1 << 21), "coordonnees hors plage"
key = (xyz[:, 0] << 42) | (xyz[:, 1] << 21) | xyz[:, 2]
u, first, inv, cnt = np.unique(key, return_index=True, return_inverse=True, return_counts=True)
inv = inv.ravel(); m = len(u)
ux = np.stack([u >> 42, (u >> 21) & ((1 << 21) - 1), u & ((1 << 21) - 1)], 1)
col = np.stack([v['red'], v['green'], v['blue']], 1).astype(np.float64)
mean = np.stack([np.bincount(inv, weights=col[:, i], minlength=m) / cnt for i in range(3)], 1)

nr = np.stack([v['nx'], v['ny'], v['nz']], 1).astype(np.float64)
nr *= np.where((nr * nr[first][inv]).sum(1) < 0, -1.0, 1.0)[:, None]
ns = np.stack([np.bincount(inv, weights=nr[:, i], minlength=m) for i in range(3)], 1)
nn = np.linalg.norm(ns, axis=1); ok = nn > 0
ns[ok] /= nn[ok, None]; ns[~ok] = nr[first][~ok]

def write(path, with_n):
    dt = [('x','f4'),('y','f4'),('z','f4'),('red','u1'),('green','u1'),('blue','u1')]
    if with_n: dt += [('nx','f4'),('ny','f4'),('nz','f4')]
    o = np.empty(m, dtype=dt)
    o['x'], o['y'], o['z'] = ux[:, 0], ux[:, 1], ux[:, 2]
    for i, c in enumerate(('red', 'green', 'blue')): o[c] = np.rint(mean[:, i]).astype(np.uint8)
    if with_n: o['nx'], o['ny'], o['nz'] = ns[:, 0], ns[:, 1], ns[:, 2]
    PlyData([PlyElement.describe(o, 'vertex')], text=False, byte_order='<').write(path)

write(dst, False); write(dst_n, True)
print(f"{src.split('/')[-1]}: {len(v)} -> {m} points (-{d} bits) | voxels fusionnant plusieurs points : {(cnt > 1).sum()} | max {cnt.max()}")
