#!/usr/bin/env python3
"""Qualité (D1, couleur Y) des essais de l'étude des facteurs : sous-échantillons de Longdress (npts) et niveaux -cl de Draco.
Réutilise les commandes de factors.py (mêmes réglages que les mesures d'énergie) ; décode, puis pc_error.
Écrit data/factors_quality.csv et affiche le tableau.  Usage : python3 src/factors_quality.py [--only npts|cl]"""
import argparse, csv, math, re, shutil, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import factors as F
import runner as R

OUT, TMP = F.ROOT / "data/factors_quality.csv", Path("/tmp/fq")
RE_D1 = re.compile(r"mseF,PSNR \(p2point\)\s*:\s*([0-9.]+)")
RE_Y = re.compile(r"c\[0\],PSNRF\s*:\s*([0-9.]+)")


def sh(cmd, cwd, log):
    with open(log, "w") as f:
        subprocess.run([str(x) for x in cmd], cwd=cwd, stdout=f, stderr=subprocess.STDOUT, check=True)


def one(factor, level, codec, src, cl, flags):
    wd = TMP / f"{factor}_{level}_{codec}"
    shutil.rmtree(wd, ignore_errors=True); wd.mkdir(parents=True)
    enc, dec, bs = F.cmds(codec, src, wd, 1, cl)
    sh(enc, wd, wd / "enc.log")
    if codec == "vpcc":
        dec = dec + [f"--reconstructedDataPath={wd}/dec_%04d.ply"]
        sh(dec, wd, wd / "dec.log"); got = sorted(wd.glob("dec_*.ply"))
        out = got[0] if got else None
    else:
        sh(dec, wd, wd / "dec.log"); out = Path("/dev/shm/ecopcc_fact.ply")
    if out is None or not out.exists():
        raise RuntimeError("nuage décodé introuvable")
    log = wd / "pcerror.log"
    sh([R.BUILD / "pc_error", f"--fileA={src}", f"--fileB={out}", "--color=1"] + list(flags), wd, log)
    txt = log.read_text(); d1, y = RE_D1.search(txt), RE_Y.search(txt)
    if not d1:
        raise RuntimeError(f"D1 absent de {log}")
    return dict(factor=factor, level=level, codec=codec, bytes=bs.stat().st_size, pts=R.ply_points(src),
                D1=float(d1.group(1)), Y=float(y.group(1)) if y else math.nan)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only", default="npts,cl"); a = ap.parse_args()
    flags = R.pcerror_flags(F.GCFG)
    cells = []
    if "npts" in a.only:
        for p in (0.25, 0.5, 0.75, 1.0):
            for codec in ("draco", "gpcc", "vpcc"):
                cells.append(("npts", str(int(p * 100)), codec, F.subsample(p), 7))
    if "cl" in a.only:
        for cl in (0, 3, 5, 7, 10):
            cells.append(("cl", str(cl), "draco", F.BASE, cl))
    rows = []
    for i, (fa, lv, co, src, cl) in enumerate(cells, 1):
        print(f"[{i}/{len(cells)}] {fa}={lv} {co}", flush=True)
        try:
            r = one(fa, lv, co, src, cl, flags); rows.append(r)
            print(f"   {r['bytes']} o | {r['pts']} pts | D1 {r['D1']:.2f} dB | Y {r['Y']:.2f} dB", flush=True)
        except Exception as e:
            print("   ECHEC :", e, flush=True)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["factor", "level", "codec", "bytes", "pts", "D1", "Y"]); w.writeheader(); w.writerows(rows)
    print("\nécrit :", OUT)
    for r in rows:
        print(f"{r['factor']:5s} {r['level']:>3s} {r['codec']:6s} {r['bytes']:>9d} o  {r['pts']:>7d} pts  D1 {r['D1']:6.2f}  Y {r['Y']:6.2f}")


if __name__ == "__main__":
    main()
