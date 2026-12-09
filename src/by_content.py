"""Cree data/by_content/<contenu>/ avec des liens vers le nuage et ses normales (rien n'est deplace)."""
import glob, os, yaml
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data/by_content")
seen = {}
for f in sorted(glob.glob(os.path.join(ROOT, "configs/experiments*.yaml"))):
    cfg = yaml.safe_load(open(f)) or {}
    for name, c in (cfg.get("contents") or {}).items():
        if not isinstance(c, dict):
            continue
        if not c.get("src"):
            print("sans src (a voir) :", os.path.basename(f), name, list(c.keys())); continue
        d = os.path.join(OUT, name); os.makedirs(d, exist_ok=True)
        for k, rel in (("cloud", c.get("src")), ("normals", c.get("norm"))):
            if not rel: continue
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p):
                print("fichier absent :", name, rel); continue
            dst = os.path.join(d, k + ".ply")
            if os.path.islink(dst): os.remove(dst)
            os.symlink(p, dst); seen.setdefault(name, []).append(k)
print(len(seen), "contenus relies dans", OUT)
