#!/usr/bin/env python3
"""PLY ASCII -> PLY binaire little-endian (element 'vertex' seul).
Usage: to_binary.py RAW_DIR OUT_DIR fichier...   (continue apres un echec et les liste a la fin)"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from plyfile import PlyData, PlyElement

TYPES = {"float": "f4", "float32": "f4", "double": "f8", "float64": "f8", "uchar": "u1", "uint8": "u1",
         "char": "i1", "int8": "i1", "ushort": "u2", "uint16": "u2", "short": "i2", "int16": "i2",
         "uint": "u4", "uint32": "u4", "int": "i4", "int32": "i4"}

def manual_vertex(path):
    props, n, skip, section = [], None, 0, None
    with open(path, "rb") as f:
        for line in f:
            skip += 1
            t = line.decode("ascii", "replace").split()
            if not t: continue
            if t[0] == "format" and t[1] != "ascii": raise ValueError("fichier non ASCII")
            if t[0] == "element":
                section = t[1]
                if section == "vertex": n = int(t[2])
            elif t[0] == "property" and section == "vertex":
                if t[1] == "list": raise ValueError("liste dans vertex")
                props.append((t[2], TYPES[t[1]]))
            elif t[0] == "end_header": break
    df = pd.read_csv(path, sep=r"\s+", header=None, skiprows=skip, nrows=n, usecols=range(len(props)))
    if len(df) != n: raise ValueError(f"{len(df)} lignes lues, {n} attendues")
    arr = np.empty(n, dtype=props)
    for i, (name, _) in enumerate(props): arr[name] = df.iloc[:, i].to_numpy()
    return arr

raw, out, failed = Path(sys.argv[1]), Path(sys.argv[2]), []
for f in sys.argv[3:]:
    src, dst = raw / f, out / f
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists(): print("deja converti:", f); continue
    try:
        try:
            p = PlyData.read(src); a = p['vertex'].data; how = "plyfile"
            PlyData([p['vertex']], text=False, byte_order='<', comments=p.comments).write(dst)
        except Exception as e:
            print(f"  plyfile a echoue ({str(e)[:60]}) : lecture manuelle", flush=True)
            a = manual_vertex(src); how = "manuel"
            PlyData([PlyElement.describe(a, 'vertex')], text=False, byte_order='<').write(dst)
        b = PlyData.read(dst)['vertex'].data
        ok = len(a) == len(b) and all(np.array_equal(a[k], b[k]) for k in a.dtype.names)
        print(f, len(a), "identique" if ok else "ECART", f"({how})", "champs:", a.dtype.names)
        if not ok: dst.unlink(); failed.append(f)
    except Exception as e:
        failed.append(f); print("ECHEC", f, ":", e)
if failed: print("\nECHECS :", failed); sys.exit(1)
