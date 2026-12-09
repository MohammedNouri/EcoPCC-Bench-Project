#!/usr/bin/env python3
"""EcoPCC-Bench : etude des facteurs de l'energie (un facteur a la fois ; Longdress 1300, 1 coeur sauf etude des threads)."""
import argparse, shutil, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path.home() / "ecopcc-bench/src"))
import runner as R
from plyfile import PlyData, PlyElement

ROOT, BUILD, TMC2 = R.ROOT, R.BUILD, R.TMC2
BASE = ROOT / "data/bin/8iVFBv2/longdress/Ply/longdress_vox10_1300.ply"
GCFG = ROOT / "configs/gpcc/ctc/octree-raht/lossy-geom-lossy-attrs/longdress_vox10_1300/r03"
FIELDS = ["factor", "level", "codec", "phase", "rep", "wall_s", "cpu_s", "ram_mb", "energy_raw_j", "energy_net_j",
          "energy_core_j", "energy_uncore_j", "idle_w", "bg_cpu_pct", "temp_c", "bytes", "pts"]

def subsample(p):
    dst = ROOT / f"data/factors/longdress_1300_p{int(p * 100)}.ply"
    if dst.exists(): return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    v = PlyData.read(BASE)["vertex"].data
    if p < 1: v = v[np.sort(np.random.default_rng(0).choice(len(v), int(len(v) * p), replace=False))]
    PlyData([PlyElement.describe(v, "vertex")], text=False, byte_order="<").write(dst)
    return dst

def cmds(codec, src, wd, nthreads, cl):
    if codec == "gpcc":
        T, bs = BUILD / "tmc3", wd / "s.bin"
        return ([T, f"--config={GCFG}/encoder.cfg", f"--uncompressedDataPath={src}", f"--compressedStreamPath={bs}"],
                [T, f"--config={GCFG}/decoder.cfg", f"--compressedStreamPath={bs}", "--reconstructedDataPath=/dev/shm/ecopcc_fact.ply"], bs)
    if codec == "draco":
        bs = wd / "s.drc"
        return ([BUILD / "draco_encoder", "-point_cloud", "-i", src, "-o", bs, "-qp", 9, "-cl", cl, "--skip", "NORMAL"],
                [BUILD / "draco_decoder", "-i", bs, "-o", "/dev/shm/ecopcc_fact.ply"], bs)
    c, bs = TMC2 / "cfg", wd / "s.bin"; hdr = f"--colorSpaceConversionPath={BUILD / 'HDRConvert'}"
    enc = [TMC2 / "bin/PccAppEncoder", f"--configurationFolder={c}/", f"--config={c}/common/ctc-common.cfg",
           f"--config={c}/condition/ctc-all-intra.cfg", f"--config={c}/sequence/longdress_vox10.cfg",
           f"--config={c}/rate/ctc-r3.cfg", f"--uncompressedDataPath={src}", "--startFrameNumber=0", "--frameCount=1",
           f"--nbThread={nthreads}", "--computeMetrics=0", "--computeChecksum=0", hdr, f"--compressedStreamPath={bs}"]
    dec = [TMC2 / "bin/PccAppDecoder", f"--compressedStreamPath={bs}",
           f"--inverseColorSpaceConversionConfig={c}/hdrconvert/yuv420toyuv444_16bit.cfg", "--startFrameNumber=0",
           f"--nbThread={nthreads}", "--computeMetrics=0", "--computeChecksum=0", hdr]
    return enc, dec, bs

def purge_cell(path, factor, level, codec):
    if not path.exists(): return
    df = pd.read_csv(path)
    k = (df.factor == factor) & (df.level.astype(str) == str(level)) & (df.codec == codec)
    if k.any(): df[~k].to_csv(path, index=False)

def run_cell(res, factor, level, codec, reps, src, nthreads=1, cl=7, core=2):
    wd = res / "raw/work" / factor / str(level) / codec; shutil.rmtree(wd, ignore_errors=True); wd.mkdir(parents=True)
    lg = res / "raw/logs" / factor / str(level) / codec; lg.mkdir(parents=True, exist_ok=True)
    enc, dec, bs = cmds(codec, src, wd, nthreads, cl)
    purge_cell(res / "raw/runs.csv", factor, level, codec)
    R.wait_quiet(core if core is not None else -1)
    pts, p_idle, wenc = R.ply_points(src), R.COMMON_IDLE, 0.0
    if codec in ("gpcc", "draco"):
        R.measured(enc, lg / "warm_enc.log", wd, core); R.measured(dec, lg / "warm_dec.log", wd, core)
    for rep in range(1, reps + 1):
        for phase, cmd in (("enc", enc), ("dec", dec)):
            time.sleep(3)
            w, cpu, ram, e = R.measured(cmd, lg / f"{rep}_{phase}.log", wd, core)
            if phase == "enc": wenc = w
            sub = getattr(R, "LAST_SUB", [0.0, 0.0])
            R.append_csv(res / "raw/runs.csv", FIELDS, dict(
                factor=factor, level=level, codec=codec, phase=phase, rep=rep, wall_s=w, cpu_s=cpu, ram_mb=ram / 1024,
                energy_raw_j=e, energy_net_j=max(e - p_idle * w, 0), energy_core_j=sub[0], energy_uncore_j=sub[1],
                idle_w=p_idle, bg_cpu_pct=R.LAST_BG, temp_c=R.temp_c(), bytes=bs.stat().st_size, pts=pts))
    print(f"   enc {wenc:.2f} s | {pts} points | {bs.stat().st_size} octets", flush=True)

def idle_quick(res, label):
    time.sleep(30)
    v = sorted(R.idle_power_w(30) for _ in range(3)); med = v[1]
    R.append_csv(res / "raw/idle.csv", ["when", "label", "v1", "v2", "v3", "median_w"],
                 dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), label=label, v1=v[0], v2=v[1], v3=v[2], median_w=med))
    print(f"[repos {label}] {v[0]:.2f}, {v[1]:.2f}, {v[2]:.2f} W -> mediane {med:.2f} W", flush=True)
    return med

def summarize(res):
    r = pd.read_csv(res / "raw/runs.csv"); keys = ["factor", "level", "codec"]
    g = r.groupby(keys + ["phase"]).agg(t=("wall_s", "median"), cpu=("cpu_s", "median"), E=("energy_net_j", "median"),
        Eraw=("energy_raw_j", "median"), Ecore=("energy_core_j", "median"), Eun=("energy_uncore_j", "median"),
        ram=("ram_mb", "median"), by=("bytes", "first"), pts=("pts", "first"), idle=("idle_w", "first"),
        n=("rep", "count")).unstack("phase")
    g.columns = [f"{a}_{b}" for a, b in g.columns]; s = g.reset_index()
    s["P_enc_w"] = s.E_enc / s.t_enc; s["E_enc_par_Mpt"] = s.E_enc / (s.pts_enc / 1e6)
    (res / "processed").mkdir(parents=True, exist_ok=True); s.to_csv(res / "processed/summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(s[keys + ["pts_enc", "by_enc", "t_enc", "cpu_enc", "E_enc", "Eraw_enc", "Ecore_enc", "P_enc_w", "t_dec", "E_dec", "ram_enc", "idle_enc"]].round(3).to_string(index=False))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="npts,threads,cl"); ap.add_argument("--level", default=None)
    ap.add_argument("--reps", type=int, default=3); ap.add_argument("--results", default="results_factors")
    ap.add_argument("--idle", type=float, default=None); ap.add_argument("--max-idle", type=float, default=6.0)
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args(); res = ROOT / a.results; (res / "raw").mkdir(parents=True, exist_ok=True)
    if a.summary_only: return summarize(res)
    R.TIMEOUT_S = 600; fs = a.only.split(",")
    for b in (BUILD / "tmc3", BUILD / "draco_encoder", BUILD / "HDRConvert", TMC2 / "bin/PccAppEncoder"):
        if not b.exists(): sys.exit(f"binaire absent : {b}")
    cells = []
    if "npts" in fs:
        for p in (0.25, 0.5, 0.75, 1.0):
            for codec in ("gpcc", "draco", "vpcc"): cells.append(("npts", str(int(p * 100)), codec, dict(src=subsample(p))))
    if "threads" in fs:
        for k in (1, 2, 4, 8): cells.append(("threads", str(k), "vpcc", dict(src=BASE, nthreads=k, core=2 if k == 1 else None)))
    if "cl" in fs:
        for cl in (0, 3, 5, 7, 10): cells.append(("cl", str(cl), "draco", dict(src=BASE, cl=cl)))
    if "freq" in fs:
        for codec in ("gpcc", "draco", "vpcc"): cells.append(("freq", str(a.level), codec, dict(src=BASE)))
    if a.idle is not None: R.COMMON_IDLE, R.CHECK_QUIET = a.idle, False
    elif "freq" in fs: R.COMMON_IDLE = idle_quick(res, f"freq_{a.level}")
    else:
        R.COMMON_IDLE = R.idle_block(res, "debut")
        if R.COMMON_IDLE > a.max_idle: sys.exit(f"ARRET : repos {R.COMMON_IDLE:.2f} W > {a.max_idle} W")
    for i, (factor, level, codec, kw) in enumerate(cells, 1):
        print(f"[{i}/{len(cells)}] {factor}={level} {codec}", flush=True)
        try: run_cell(res, factor, level, codec, a.reps, **kw)
        except (SystemExit, Exception) as e:
            print(f"   ECHEC : {e}", flush=True)
            R.append_csv(res / "raw/failures.csv", ["when", "factor", "level", "codec", "error"],
                         dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), factor=factor, level=level, codec=codec, error=str(e)[:300]))
    if a.idle is None and "freq" not in fs: R.idle_block(res, "fin")
    summarize(res)

if __name__ == "__main__":
    main()
