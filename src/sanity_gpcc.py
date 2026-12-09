#!/usr/bin/env python3
"""Sanity G-PCC (TMC13 octree-RAHT) : Shiva r01..r06 -> CSV."""
import csv, re, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TMC3, PCERR = ROOT / "build/tmc3", ROOT / "build/pc_error"
CFG = ROOT / "configs/gpcc/ctc/octree-raht/lossy-geom-lossy-attrs"
SEQ = "shiva_00035_vox12"
SRC = ROOT / "data/bin/static/Shiva_00035_vox12.ply"
OUT = ROOT / "results/test"
RAPL = Path("/sys/class/powercap/intel-rapl:0")
MAXE = int((RAPL / "max_energy_range_uj").read_text())

def energy_uj(): return int((RAPL / "energy_uj").read_text())
def delta_uj(e0, e1): return e1 - e0 if e1 >= e0 else e1 + MAXE - e0

def idle_power_w(seconds=10):
    e0, t0 = energy_uj(), time.perf_counter()
    time.sleep(seconds)
    return delta_uj(e0, energy_uj()) / 1e6 / (time.perf_counter() - t0)

def measured(cmd, log):
    """Retourne (t_wall_s, t_cpu_s, ram_ko, energie_brute_J)."""
    with tempfile.NamedTemporaryFile("r") as tf:
        full = ["/usr/bin/time", "-f", "%e %U %S %M", "-o", tf.name] + [str(c) for c in cmd]
        e0 = energy_uj()
        with open(log, "w") as f:
            rc = subprocess.run(full, stdout=f, stderr=subprocess.STDOUT).returncode
        e1 = energy_uj()
        last = tf.read().strip().splitlines()[-1].split()
    if rc != 0:
        sys.exit(f"ECHEC ({rc}) : voir {log}")
    return float(last[0]), float(last[1]) + float(last[2]), int(last[3]), delta_uj(e0, e1) / 1e6

def ply_points(p):
    with open(p, "rb") as f:
        for line in f:
            if line.startswith(b"element vertex"): return int(line.split()[2])
            if line.startswith(b"end_header"): break

def pcerror_flags(d):
    flags = []
    for l in (d / "pcerror.cfg").read_text().splitlines():
        if l.strip() and not l.startswith("#"):
            k, v = l.split(":", 1); flags.append(f"--{k.strip()}={v.strip()}")
    return flags

def parse(log):
    t = Path(log).read_text()
    g = lambda pat: float(re.search(pat, t).group(1))
    return dict(D1=g(r"mseF,PSNR \(p2point\):\s+(\S+)"), D2=g(r"mseF,PSNR \(p2plane\):\s+(\S+)"),
                Y=g(r"c\[0\],PSNRF\s*:\s*(\S+)"), U=g(r"c\[1\],PSNRF\s*:\s*(\S+)"),
                V=g(r"c\[2\],PSNRF\s*:\s*(\S+)"))

OUT.mkdir(parents=True, exist_ok=True)
n_in = ply_points(SRC)
p_idle = idle_power_w(10)
print(f"Repos : {p_idle:.2f} W | points source : {n_in}")
rows = []
for r in ["r01", "r02", "r03", "r04", "r05", "r06"]:
    d = CFG / SEQ / r
    bs, dec = OUT / f"{SEQ}_{r}.bin", OUT / f"{SEQ}_{r}_dec.ply"
    te = measured([TMC3, f"--config={d}/encoder.cfg", f"--uncompressedDataPath={SRC}",
                   f"--compressedStreamPath={bs}"], OUT / f"{r}_enc.log")
    td = measured([TMC3, f"--config={d}/decoder.cfg", f"--compressedStreamPath={bs}",
                   f"--reconstructedDataPath={dec}"], OUT / f"{r}_dec.log")
    with open(OUT / f"{r}_pcerror.log", "w") as f:
        subprocess.run([PCERR, f"--fileA={SRC}", f"--fileB={dec}", f"--inputNorm={SRC}",
                        "--color=1"] + pcerror_flags(d), stdout=f, stderr=subprocess.STDOUT, check=True)
    q = parse(OUT / f"{r}_pcerror.log")
    size = bs.stat().st_size
    rows.append(dict(rate=r, bytes=size, bpp=size * 8 / n_in, pts_dec=ply_points(dec), **q,
                     t_enc=te[0], t_dec=td[0], ram_enc_mb=te[2] / 1024, ram_dec_mb=td[2] / 1024,
                     E_enc_J=max(te[3] - p_idle * te[0], 0), E_dec_J=max(td[3] - p_idle * td[0], 0)))
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in rows[-1].items()})

with open(OUT / f"{SEQ}_gpcc_octree_raht.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)

mono = lambda k: all(a < b for a, b in zip([x[k] for x in rows], [x[k] for x in rows][1:]))
print("Monotonie r01->r06 | bpp:", mono("bpp"), "| D1:", mono("D1"), "| D2:", mono("D2"), "| Y:", mono("Y"))
