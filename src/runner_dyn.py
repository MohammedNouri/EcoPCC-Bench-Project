#!/usr/bin/env python3
"""EcoPCC-Bench : sequences dynamiques (V-PCC AI/LD/RA ; G-PCC et Draco image par image).
Temps/energie : sequence entiere, decodage sans ecriture. Qualite : pc_error sur chaque frame, en parallele."""
import argparse, concurrent.futures as cf, hashlib, os, shutil, subprocess, sys, time
from pathlib import Path
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import runner as R

TMC2, BUILD = R.TMC2, R.BUILD
COND = {"vpcc_ai": "ctc-all-intra.cfg", "vpcc_ld": "ctc-low-delay.cfg", "vpcc_ra": "ctc-random-access.cfg"}
SER_FIELDS = ["codec", "content", "rate", "frames", "bytes", "bpp", "pts_src", "D1", "D2", "Y", "U", "V",
              "D1_min", "Y_min", "deterministic", "md5", "idle_w"]
FR_FIELDS = ["codec", "content", "rate", "frame", "D1", "D2", "Y", "U", "V"]

def fr_list(sq, n): return list(range(sq["start"], sq["start"] + n))
def src_of(sq, f): return ROOT / (sq["src"] % f)
def norm_of(sq, f): return ROOT / (sq["norm"] % f)
def gdir(cfg, sq, rate="r01"): return ROOT / cfg["codecs"]["gpcc"]["cfg_root"] / sq["gpcc_seq"] / rate

def commands(cfg, codec, sq, rate, wd, n):
    S = cfg["settings"]; fr = fr_list(sq, n); th = S.get("threads", 1)
    if codec.startswith("vpcc"):
        c = TMC2 / "cfg"; bs = wd / "s.bin"; hdr = f"--colorSpaceConversionPath={BUILD / 'HDRConvert'}"
        enc = [TMC2 / "bin/PccAppEncoder", f"--configurationFolder={c}/", f"--config={c}/common/ctc-common.cfg",
               f"--config={c}/condition/{COND[codec]}", f"--config={c}/sequence/{sq['vpcc_seq']}",
               f"--config={c}/rate/ctc-{rate}.cfg", f"--uncompressedDataPath={ROOT / sq['src']}",
               f"--startFrameNumber={sq['start']}", f"--frameCount={n}", f"--nbThread={th}",
               "--computeMetrics=0", "--computeChecksum=0", hdr, f"--compressedStreamPath={bs}"]
        dec = [TMC2 / "bin/PccAppDecoder", f"--compressedStreamPath={bs}",
               f"--inverseColorSpaceConversionConfig={c}/hdrconvert/yuv420toyuv444_16bit.cfg",
               f"--startFrameNumber={sq['start']}", f"--nbThread={th}", "--computeMetrics=0", "--computeChecksum=0", hdr]
        return enc, dec, dec + [f"--reconstructedDataPath={wd}/frames/dec_%i.ply"], [bs], lambda f: wd / "frames" / f"dec_{f}.ply"
    if codec == "gpcc":
        d, T = gdir(cfg, sq, rate), BUILD / "tmc3"; ext = "bin"
        enc = " && ".join(f"{T} --config={d}/encoder.cfg --uncompressedDataPath={src_of(sq, f)} --compressedStreamPath={wd}/s_{f}.bin" for f in fr)
        dm = " && ".join(f"{T} --config={d}/decoder.cfg --compressedStreamPath={wd}/s_{f}.bin --reconstructedDataPath=/dev/shm/ecopcc_dyn.ply" for f in fr)
        dq = " && ".join(f"{T} --config={d}/decoder.cfg --compressedStreamPath={wd}/s_{f}.bin --reconstructedDataPath={wd}/frames/dec_{f}.ply" for f in fr)
    else:
        qp = sq["depth"] - 4 + int(rate[1:]); ext = "drc"
        enc = " && ".join(f"{BUILD}/draco_encoder -point_cloud -i {src_of(sq, f)} -o {wd}/s_{f}.drc -qp {qp} -cl 7 --skip NORMAL" for f in fr)
        dm = " && ".join(f"{BUILD}/draco_decoder -i {wd}/s_{f}.drc -o /dev/shm/ecopcc_dyn.ply" for f in fr)
        dq = " && ".join(f"{BUILD}/draco_decoder -i {wd}/s_{f}.drc -o {wd}/frames/dec_{f}.ply" for f in fr)
    return (["bash", "-c", enc], ["bash", "-c", dm], ["bash", "-c", dq],
            [wd / f"s_{f}.{ext}" for f in fr], lambda f: wd / "frames" / f"dec_{f}.ply")

def pc_one(job):
    f, a, b, nrm, flags, log = job
    try:
        with open(log, "w") as fh:
            subprocess.run([str(BUILD / "pc_error"), f"--fileA={a}", f"--fileB={b}", f"--inputNorm={nrm}", "--color=1"] + flags,
                           stdout=fh, stderr=subprocess.STDOUT, check=True)
        return f, R.parse_pcerror(log)
    except BaseException:
        return f, None

def run_series(cfg, res, codec, sname, rate, n, reps, keep):
    S = cfg["settings"]; sq = cfg["sequences"][sname]; core = S.get("cpu_core", 2)
    wd = res / "raw/work" / codec / sname / rate; lg = res / "raw/logs" / codec / sname / rate
    shutil.rmtree(wd, ignore_errors=True); (wd / "frames").mkdir(parents=True); lg.mkdir(parents=True, exist_ok=True)
    enc, dec_m, dec_q, streams, out_of = commands(cfg, codec, sq, rate, wd, n)
    for name in ("runs.csv", "series.csv", "quality_frames.csv"):
        R.purge(res / "raw" / name, (codec, sname, rate))
    (lg / "commands.txt").write_text("\n".join(" ".join(map(str, c)) for c in (enc, dec_m, dec_q)) + "\n")
    R.wait_quiet(core); p_idle = R.COMMON_IDLE
    if codec in ("gpcc", "draco"):
        R.measured(enc, lg / "warm_enc.log", wd, core); R.measured(dec_m, lg / "warm_dec.log", wd, core)
    md5s, walls = set(), []
    for rep in range(1, reps + 1):
        for phase, cmd in (("enc", enc), ("dec", dec_m)):
            time.sleep(S.get("cooldown_s", 3))
            w, cpu, ram, e = R.measured(cmd, lg / f"{rep}_{phase}.log", wd, core)
            if phase == "enc":
                walls.append(w); md5s.add(hashlib.md5("".join(R.md5(p) for p in streams).encode()).hexdigest())
            sub = getattr(R, "LAST_SUB", [0.0, 0.0])
            row = dict(codec=codec, content=sname, rate=rate, phase=phase, rep=rep, wall_s=w, cpu_s=cpu, ram_mb=ram / 1024,
                       energy_raw_j=e, energy_net_j=max(e - p_idle * w, 0), idle_w=p_idle, bg_cpu_pct=R.LAST_BG,
                       temp_c=R.temp_c(), energy_core_j=sub[0], energy_uncore_j=sub[1])
            R.append_csv(res / "raw/runs.csv", R.RUN_FIELDS, {k: row.get(k, "") for k in R.RUN_FIELDS})
    with open(lg / "quality_dec.log", "w") as fh:
        subprocess.run([str(c) for c in dec_q], cwd=wd, stdout=fh, stderr=subprocess.STDOUT, check=True)
    flags = R.pcerror_flags(gdir(cfg, sq))
    fr = fr_list(sq, n)
    jobs = [(f, src_of(sq, f), out_of(f), norm_of(sq, f), flags, lg / f"pcerror_{f}.log") for f in fr]
    with cf.ProcessPoolExecutor(max_workers=min(7, os.cpu_count() or 4)) as ex:
        results = list(ex.map(pc_one, jobs))
    failed = [f for f, q in results if q is None]
    if failed: raise RuntimeError(f"pc_error a echoue sur les frames {failed}")
    df = pd.DataFrame([dict(codec=codec, content=sname, rate=rate, frame=f, **q) for f, q in results])
    for _, r in df.iterrows(): R.append_csv(res / "raw/quality_frames.csv", FR_FIELDS, r.to_dict())
    size = sum(p.stat().st_size for p in streams); pts = sum(R.ply_points(src_of(sq, f)) for f in fr)
    ser = dict(codec=codec, content=sname, rate=rate, frames=n, bytes=size, bpp=size * 8 / pts, pts_src=pts,
               D1=df.D1.mean(), D2=df.D2.mean(), Y=df.Y.mean(), U=df.U.mean(), V=df.V.mean(), D1_min=df.D1.min(),
               Y_min=df.Y.min(), deterministic=(len(md5s) == 1), md5=sorted(md5s)[0], idle_w=p_idle)
    R.append_csv(res / "raw/series.csv", SER_FIELDS, ser)
    if not keep: shutil.rmtree(wd / "frames", ignore_errors=True)
    print(f"   {size} o | {ser['bpp']:.4f} bpp | D1 {ser['D1']:.2f} D2 {ser['D2']:.2f} Y {ser['Y']:.2f} | enc {sorted(walls)[len(walls) // 2]:.1f} s | repos {p_idle:.2f} W"
          + ("" if len(md5s) == 1 else " | FLUX NON DETERMINISTE"), flush=True)

def summarize(res):
    try:
        runs, ser = pd.read_csv(res / "raw/runs.csv"), pd.read_csv(res / "raw/series.csv")
    except FileNotFoundError:
        print("aucun resultat a resumer"); return
    keys = ["codec", "content", "rate"]
    agg = runs.groupby(keys + ["phase"]).agg(t=("wall_s", "median"), cpu=("cpu_s", "median"), ram=("ram_mb", "median"),
        E=("energy_net_j", "median"), E_sd=("energy_net_j", "std"), Eraw=("energy_raw_j", "median"),
        Ecore=("energy_core_j", "median"), bg=("bg_cpu_pct", "max"), temp=("temp_c", "max"), n=("rep", "count")).unstack("phase")
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    s = ser.merge(agg.reset_index(), on=keys).sort_values(keys)
    (res / "processed").mkdir(parents=True, exist_ok=True); s.to_csv(res / "processed/summary.csv", index=False)
    print(s[keys + ["frames", "bpp", "D1", "D2", "Y", "t_enc", "t_dec", "E_enc", "E_dec", "ram_enc"]].round(3).to_string(index=False))
    if not s.deterministic.all(): print("ALERTE : flux non deterministe sur au moins une serie")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs/experiments_dyn.yaml"))
    ap.add_argument("--only", default="", help="selecteurs codec[:sequence[:rate]] separes par des virgules")
    ap.add_argument("--frames", type=int); ap.add_argument("--reps", type=int)
    ap.add_argument("--results", default="results_dyn"); ap.add_argument("--idle", type=float, default=None)
    ap.add_argument("--max-idle", type=float, default=6.0); ap.add_argument("--keep-frames", action="store_true")
    ap.add_argument("--summary-only", action="store_true")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config)); res = ROOT / a.results
    (res / "raw").mkdir(parents=True, exist_ok=True)
    if a.summary_only: return summarize(res)
    n = a.frames or cfg["settings"]["frames"]
    plan = [(e["codec"], s, r) for e in cfg["experiments"] for s in e["sequences"] for r in e["rates"]]
    if a.only:
        sels = [o.split(":") for o in a.only.split(",")]
        plan = [t for t in plan if any(all(p in ("", x) for p, x in zip(s, t)) for s in sels)]
    bad = []
    for b in (BUILD / "tmc3", BUILD / "pc_error", BUILD / "HDRConvert", BUILD / "draco_encoder", BUILD / "draco_decoder",
              TMC2 / "bin/PccAppEncoder", TMC2 / "bin/PccAppDecoder"):
        if not b.exists(): bad.append(f"binaire absent : {b}")
    for sname in {s for _, s, _ in plan}:
        sq = cfg["sequences"][sname]
        for f in fr_list(sq, n):
            for p in (src_of(sq, f), norm_of(sq, f)):
                if not p.exists(): bad.append(f"fichier absent : {p}")
        if not gdir(cfg, sq).exists(): bad.append(f"config G-PCC absente : {gdir(cfg, sq)}")
    if bad: sys.exit("PREFLIGHT ECHEC :\n  " + "\n  ".join(sorted(set(bad))[:15]))
    gov = {p.read_text().strip() for p in Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_governor")}
    print(f"[preflight] {len(plan)} series | {n} frames | governor={gov}", flush=True)
    R.TIMEOUT_S = cfg["settings"].get("timeout", 3600)
    if a.idle is not None: R.COMMON_IDLE, R.CHECK_QUIET = a.idle, False
    else:
        R.COMMON_IDLE = R.idle_block(res, "debut")
        if R.COMMON_IDLE > a.max_idle: sys.exit(f"ARRET : repos {R.COMMON_IDLE:.2f} W > {a.max_idle} W")
    sp = res / "raw/series.csv"; done = set()
    if sp.exists(): q = pd.read_csv(sp); done = set(zip(q.codec, q.content, q.rate))
    t0, badpairs = time.time(), set()
    for i, (codec, sname, rate) in enumerate(plan, 1):
        if (codec, sname, rate) in done: print(f"[{i}/{len(plan)}] deja fait : {codec} {sname} {rate}", flush=True); continue
        if (codec, sname) in badpairs: print(f"[{i}/{len(plan)}] saute (echec precedent) : {codec} {sname} {rate}", flush=True); continue
        print(f"[{i}/{len(plan)}] {codec} {sname} {rate}  (t={time.time() - t0:.0f}s)", flush=True)
        reps = a.reps or cfg["settings"]["reps"][codec]
        try:
            run_series(cfg, res, codec, sname, rate, n, reps, a.keep_frames)
        except (SystemExit, Exception) as e:
            print(f"   ECHEC, serie abandonnee : {e}", flush=True)
            R.append_csv(res / "raw/failures.csv", ["when", "codec", "content", "rate", "error"],
                         dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), codec=codec, content=sname, rate=rate, error=str(e)[:300]))
            badpairs.add((codec, sname))
    if a.idle is None: R.idle_block(res, "fin")
    summarize(res)

if __name__ == "__main__":
    main()
