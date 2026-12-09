#!/usr/bin/env python3
"""Normales par PCA (Open3D, k voisins) -> PLY binaire x y z [red green blue] nx ny nz.
Usage: make_normals.py SRC.ply DST_n.ply [k]"""
import sys
import numpy as np
import open3d as o3d
from plyfile import PlyData, PlyElement

src, dst = sys.argv[1], sys.argv[2]
k = int(sys.argv[3]) if len(sys.argv) > 3 else 16
v = PlyData.read(src)['vertex'].data
xyz = np.stack([v['x'], v['y'], v['z']], axis=1).astype(np.float64)
pcd = o3d.geometry.PointCloud(); pcd.points = o3d.utility.Vector3dVector(xyz)
pcd.estimate_normals(o3d.geometry.KDTreeSearchParamKNN(knn=k))
n = np.asarray(pcd.normals).astype(np.float32)
col = all(c in v.dtype.names for c in ('red', 'green', 'blue'))
dt = [('x', 'f4'), ('y', 'f4'), ('z', 'f4')] + ([('red', 'u1'), ('green', 'u1'), ('blue', 'u1')] if col else []) \
     + [('nx', 'f4'), ('ny', 'f4'), ('nz', 'f4')]
out = np.empty(len(v), dtype=dt)
for c in ('x', 'y', 'z') + (('red', 'green', 'blue') if col else ()): out[c] = v[c]
out['nx'], out['ny'], out['nz'] = n[:, 0], n[:, 1], n[:, 2]
PlyData([PlyElement.describe(out, 'vertex')], text=False, byte_order='<').write(dst)
print(dst, len(out), "points, k =", k, "| couleur :", col)
