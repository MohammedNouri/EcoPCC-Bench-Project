#!/usr/bin/env python3
"""EcoPCC-Bench runner : G-PCC (TMC13) et V-PCC (TMC2), contenus statiques.
Par (codec, contenu, point de fonctionnement) : mesure du repos, chauffe (1x/contenu),
N repetitions encodage + decodage SANS ecriture (temps, RAM, energie RAPL), puis 1 run qualite
(decodage AVEC ecriture + pc_error).  Sorties : raw/runs.csv, raw/quality.csv, processed/summary.csv"""
import argparse, csv, hashlib, re, subprocess, sys, tempfile, time
from pathlib import Path
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build"
TMC2 = ROOT / "third_party/mpeg-pcc-tmc2"
RAPL = Path("/sys/class/powercap/intel-rapl:0")
MAXE = int((RAPL / "max_energy_range_uj").read_text())
SUBS = [Path("/sys/class/powercap/intel-rapl:0:0"), Path("/sys/class/powercap/intel-rapl:0:1")]
SUB_MAX = [int((d / "max_energy_range_uj").read_text()) for d in SUBS]

def sub_energy(): return [int((d / "energy_uj").read_text()) for d in SUBS]
RUN_FIELDS = ["codec", "content", "rate", "phase", "rep", "wall_s", "cpu_s", "ram_mb",
              "energy_raw_j", "energy_net_j", "idle_w", "bg_cpu_pct", "temp_c", "energy_core_j", "energy_uncore_j"]
Q_FIELDS = ["codec", "content", "rate", "bytes", "bpp", "pts_src", "pts_dec", "D1", "D2",
            "Y", "U", "V", "deterministic", "md5", "idle_w"]

def energy_uj(): return int((RAPL / "energy_uj").read_text())
def delta_uj(a, b): return b - a if b >= a else b + MAXE - a

def idle_power_w(sec):
    e0, t0 = energy_uj(), time.perf_counter()
    time.sleep(sec)
    return delta_uj(e0, energy_uj()) / 1e6 / (time.perf_counter() - t0)

COMMON_IDLE, CHECK_QUIET, LAST_BG = 5.0, True, 0.0
LAST_SUB = [0.0, 0.0]
TIMEOUT_S = 0

def seq_cfg_path(name):
    own = ROOT / "configs/vpcc/sequence" / name
    return own if own.exists() else TMC2 / "cfg/sequence" / name

def cpu_ticks():
    out = {}
    for l in Path("/proc/stat").read_text().splitlines():
        if l.startswith("cpu") and l[3:4].isdigit():
            v = list(map(int, l.split()[1:]))
            out[int(l.split()[0][3:])] = (sum(v[:8]), v[3] + (v[4] if len(v) > 4 else 0))
    return out

def bg_cpu_pct(a, b, pinned):
    tot = bus = 0
    for c in a:
        if c == pinned or c not in b: continue
        dt, di = b[c][0] - a[c][0], b[c][1] - a[c][1]
        tot += dt; bus += dt - di
    return 100.0 * bus / tot if tot else 0.0

def temp_c():
    v = []
    for p in Path("/sys/class/thermal").glob("thermal_zone*/temp"):
        try: v.append(int(p.read_text()) / 1000)
        except Exception: pass
    return max(v) if v else float("nan")

def wait_quiet(core, thr=2.0, tries=8):
    if not CHECK_QUIET: return
    for _ in range(tries):
        a = cpu_ticks(); time.sleep(5); b = cpu_ticks()
        bg = bg_cpu_pct(a, b, core)
        if bg <= thr: return
        print(f"   machine occupee ({bg:.1f} % sur les autres coeurs) : attente 30 s", flush=True)
        time.sleep(30)
    print("   ATTENTION : machine toujours occupee, serie lancee quand meme", flush=True)

def idle_block(res, label, sec=60, cooldown=60):
    print(f"[repos {label}] refroidissement {cooldown} s puis 3 x {sec} s : ne touche a rien", flush=True)
    time.sleep(cooldown)
    vals = [idle_power_w(sec) for _ in range(3)]
    med = sorted(vals)[1]
    append_csv(res / "raw/idle.csv", ["when", "label", "v1", "v2", "v3", "median_w"],
               dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), label=label, v1=vals[0], v2=vals[1], v3=vals[2], median_w=med))
    print(f"[repos {label}] " + ", ".join(f"{v:.2f}" for v in vals) + f" W -> mediane {med:.2f} W", flush=True)
    return med

def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()

def ply_points(p):
    with open(p, "rb") as f:
        for line in f:
            if line.startswith(b"element vertex"): return int(line.split()[2])
            if line.startswith(b"end_header"): break

def pcerror_flags(d):
    out = []
    for l in (d / "pcerror.cfg").read_text().splitlines():
        if l.strip() and not l.startswith("#"):
            k, v = l.split(":", 1); out.append(f"--{k.strip()}={v.strip()}")
    return out

def parse_pcerror(log):
    t = Path(log).read_text()
    def g(pat):
        m = re.search(pat, t)
        if not m: sys.exit(f"pc_error : motif absent ({pat}) -> voir {log}")
        return float(m.group(1))
    return dict(D1=g(r"mseF,PSNR \(p2point\):\s+(\S+)"), D2=g(r"mseF,PSNR \(p2plane\):\s+(\S+)"),
                Y=g(r"c\[0\],PSNRF\s*:\s*(\S+)"), U=g(r"c\[1\],PSNRF\s*:\s*(\S+)"),
                V=g(r"c\[2\],PSNRF\s*:\s*(\S+)"))

def measured(cmd, log, cwd, core):
    """(t_wall, t_cpu, ram_ko, energie_brute_J) ; /usr/bin/time englobe taskset."""
    with tempfile.NamedTemporaryFile("r") as tf:
        full = ["/usr/bin/time", "-f", "%e %U %S %M", "-o", tf.name]
        if core is not None: full += ["taskset", "-c", str(core)]
        if TIMEOUT_S: full += ["timeout", "-k", "10", str(TIMEOUT_S)]
        full += [str(c) for c in cmd]
        s0 = cpu_ticks(); u0 = sub_energy(); e0 = energy_uj()
        with open(log, "w") as f:
            rc = subprocess.run(full, stdout=f, stderr=subprocess.STDOUT, cwd=cwd).returncode
        e1 = energy_uj(); u1 = sub_energy(); s1 = cpu_ticks()
        lines = tf.read().strip().splitlines()
    if rc != 0 or not lines: sys.exit(f"ECHEC rc={rc} : voir {log}")
    last = lines[-1].split()
    global LAST_BG
    LAST_BG = bg_cpu_pct(s0, s1, core)
    global LAST_SUB
    LAST_SUB = [((b - a) if b >= a else b + m - a) / 1e6 for a, b, m in zip(u0, u1, SUB_MAX)]
    return float(last[0]), float(last[1]) + float(last[2]), int(last[3]), delta_uj(e0, e1) / 1e6

def append_csv(path, fields, row):
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        if new: w.writeheader()
        w.writerow(row)

def purge(path, key):
    if not path.exists(): return
    df = pd.read_csv(path)
    k = (df.codec == key[0]) & (df.content == key[1]) & (df.rate == key[2])
    if k.any(): df[~k].to_csv(path, index=False)

def gpcc_dir(cfg, c, rate): return ROOT / cfg["codecs"]["gpcc"]["cfg_root"] / c["gpcc_seq"] / rate

def build_cmds(cfg, codec, c, rate, wd):
    S = cfg["settings"]; bs = wd / "stream.bin"; src = ROOT / c["src"]
    if codec == "gpcc":
        d, T = gpcc_dir(cfg, c, rate), BUILD / "tmc3"
        enc = [T, f"--config={d}/encoder.cfg", f"--uncompressedDataPath={src}", f"--compressedStreamPath={bs}"]
        base = [T, f"--config={d}/decoder.cfg", f"--compressedStreamPath={bs}"]
        dec_m = base if S["gpcc_dec_nowrite"] else base + ["--reconstructedDataPath=/dev/shm/ecopcc_dec.ply"]
        dec_file = wd / "dec.ply"
        return enc, dec_m, base + [f"--reconstructedDataPath={dec_file}"], bs, dec_file
    if codec == "draco":
        qp = c["depth"] - 4 + int(rate[1:])
        cl = cfg["codecs"]["draco"].get("cl", 7)
        dec_file = wd / "dec.ply"
        enc = [BUILD / "draco_encoder", "-point_cloud", "-i", src, "-o", bs, "-qp", qp, "-cl", cl, "--skip", "NORMAL"]
        return (enc, [BUILD / "draco_decoder", "-i", bs, "-o", "/dev/shm/ecopcc_draco_dec.ply"],
                [BUILD / "draco_decoder", "-i", bs, "-o", dec_file], bs, dec_file)
    v, cf, th = c["vpcc"], TMC2 / "cfg", S["threads"]
    hdr = f"--colorSpaceConversionPath={BUILD / 'HDRConvert'}"
    enc = [TMC2 / "bin/PccAppEncoder", f"--configurationFolder={cf}/",
           f"--config={cf}/common/ctc-common.cfg", f"--config={cf}/condition/{cfg['codecs']['vpcc']['condition']}",
           f"--config={seq_cfg_path(v['seq_cfg'])}", f"--config={cf}/rate/ctc-{rate}.cfg", *[f"--config={cf}/{x}" for x in cfg["codecs"]["vpcc"].get("extra_cfgs", [])],
           f"--uncompressedDataPath={ROOT / v['path_tpl']}", f"--startFrameNumber={v['frame']}", "--frameCount=1",
           f"--nbThread={th}", "--computeMetrics=0", "--computeChecksum=0", hdr, f"--compressedStreamPath={bs}"]
    dec = [TMC2 / "bin/PccAppDecoder", f"--compressedStreamPath={bs}",
           f"--inverseColorSpaceConversionConfig={cf}/hdrconvert/yuv420toyuv444_16bit.cfg",
           f"--startFrameNumber={v['frame']}", f"--nbThread={th}", "--computeMetrics=0", "--computeChecksum=0", hdr]
    return enc, dec, dec + [f"--reconstructedDataPath={wd}/dec_%i.ply"], bs, wd / f"dec_{v['frame']}.ply"

def plan(cfg, only):
    out = [(e["codec"], n, r) for e in cfg["experiments"] for n in e["contents"]
           for r in cfg["codecs"][e["codec"]]["rates"]]
    if only:
        parts = only.split(":")
        out = [t for t in out if all(p in ("", x) for p, x in zip(parts, t))]
    return out

def preflight(cfg, todo):
    bad = []
    for b in (BUILD / "tmc3", BUILD / "pc_error", BUILD / "HDRConvert",
              TMC2 / "bin/PccAppEncoder", TMC2 / "bin/PccAppDecoder", BUILD / "draco_encoder", BUILD / "draco_decoder"):
        if not b.exists(): bad.append(f"binaire absent : {b}")
    for codec, n, r in todo:
        c = cfg["contents"][n]
        for p in (ROOT / c["src"], ROOT / c["norm"]):
            if not p.exists(): bad.append(f"fichier absent : {p}")
        gr = r if codec == "gpcc" else cfg["codecs"]["gpcc"]["rates"][0]
        if codec in ("gpcc", "draco") and not gpcc_dir(cfg, c, gr).exists(): bad.append(f"config G-PCC absente : {gpcc_dir(cfg, c, gr)}")
        if codec == "draco" and "depth" not in c: bad.append(f"depth manquante pour {n}")
        if codec == "vpcc":
            for p in (seq_cfg_path(c["vpcc"]["seq_cfg"]), TMC2 / f"cfg/rate/ctc-{r}.cfg"):
                if not p.exists(): bad.append(f"config V-PCC absente : {p}")
    if bad: sys.exit("PREFLIGHT ECHEC :\n  " + "\n  ".join(sorted(set(bad))))
    gov = {p.read_text().strip() for p in Path("/sys/devices/system/cpu").glob("cpu*/cpufreq/scaling_governor")}
    ac = [p.read_text().strip() for p in Path("/sys/class/power_supply").glob("A*/online")]
    print(f"[preflight] governor={gov} | secteur={ac} | coeur={cfg['settings'].get('cpu_core')} | {len(todo)} series")
    if gov != {"performance"}: print("  ATTENTION : governor != performance")
    if ac and "1" not in ac: print("  ATTENTION : portable non branche")

def series(cfg, res, codec, cname, rate, reps, warm):
    S, c = cfg["settings"], cfg["contents"][cname]; core = S.get("cpu_core")
    wd = res / "raw/work" / codec / cname / rate; wd.mkdir(parents=True, exist_ok=True)
    lg = res / "raw/logs" / codec / cname / rate; lg.mkdir(parents=True, exist_ok=True)
    enc, dec_m, dec_q, bs, dec_file = build_cmds(cfg, codec, c, rate, wd)
    purge(res / "raw/runs.csv", (codec, cname, rate))
    (lg / "commands.txt").write_text("\n".join(" ".join(map(str, x)) for x in (enc, dec_m, dec_q)) + "\n")
    wait_quiet(core)
    p_idle = COMMON_IDLE
    if warm:
        measured(enc, lg / "warm_enc.log", wd, core); measured(dec_m, lg / "warm_dec.log", wd, core)
    md5s = set()
    for rep in range(1, reps + 1):
        for phase, cmd in (("enc", enc), ("dec", dec_m)):
            time.sleep(S["cooldown_s"])
            w, cpu, ram, e = measured(cmd, lg / f"{rep}_{phase}.log", wd, core)
            if phase == "enc": md5s.add(md5(bs))
            append_csv(res / "raw/runs.csv", RUN_FIELDS, dict(
                codec=codec, content=cname, rate=rate, phase=phase, rep=rep, wall_s=w, cpu_s=cpu,
                ram_mb=ram / 1024, energy_raw_j=e, energy_net_j=max(e - p_idle * w, 0), idle_w=p_idle,
                bg_cpu_pct=LAST_BG, temp_c=temp_c(),
                energy_core_j=LAST_SUB[0], energy_uncore_j=LAST_SUB[1]))
    with open(lg / "quality_dec.log", "w") as f:
        subprocess.run([str(x) for x in dec_q], cwd=wd, stdout=f, stderr=subprocess.STDOUT, check=True)
    flags = pcerror_flags(gpcc_dir(cfg, c, cfg["codecs"]["gpcc"]["rates"][0]))
    with open(lg / "pcerror.log", "w") as f:
        subprocess.run([str(BUILD / "pc_error"), f"--fileA={ROOT / c['src']}", f"--fileB={dec_file}",
                        f"--inputNorm={ROOT / c['norm']}", "--color=1"] + flags,
                       stdout=f, stderr=subprocess.STDOUT, check=True)
    q = parse_pcerror(lg / "pcerror.log")
    n_src, n_dec, size = ply_points(ROOT / c["src"]), ply_points(dec_file), bs.stat().st_size
    if not n_dec: sys.exit(f"nuage decode vide : {dec_file}")
    append_csv(res / "raw/quality.csv", Q_FIELDS, dict(
        codec=codec, content=cname, rate=rate, bytes=size, bpp=size * 8 / n_src, pts_src=n_src, pts_dec=n_dec,
        deterministic=(len(md5s) == 1), md5=sorted(md5s)[0], idle_w=p_idle, **q))
    dec_file.unlink(missing_ok=True)
    print(f"   {size} o | {size * 8 / n_src:.4f} bpp | D1 {q['D1']:.2f} D2 {q['D2']:.2f} Y {q['Y']:.2f} | repos {p_idle:.2f} W"
          + ("" if len(md5s) == 1 else " | FLUX NON DETERMINISTE"))

def summarize(res):
    runs, q = pd.read_csv(res / "raw/runs.csv"), pd.read_csv(res / "raw/quality.csv")
    keys = ["codec", "content", "rate"]
    agg = runs.groupby(keys + ["phase"]).agg(t=("wall_s", "median"), cpu=("cpu_s", "median"), ram=("ram_mb", "median"),
                                             E=("energy_net_j", "median"), E_sd=("energy_net_j", "std"), Eraw=("energy_raw_j", "median"), Ecore=("energy_core_j", "median"), bg=("bg_cpu_pct", "max"), temp=("temp_c", "max"),
                                             n=("rep", "count")).unstack("phase")
    agg.columns = [f"{a}_{b}" for a, b in agg.columns]
    s = q.merge(agg.reset_index(), on=keys).sort_values(keys)
    (res / "processed").mkdir(exist_ok=True)
    s.to_csv(res / "processed/summary.csv", index=False)
    cols = keys + ["bpp", "D1", "D2", "Y", "t_enc", "t_dec", "E_enc", "E_dec", "ram_enc"]
    print(s[cols].round(3).to_string(index=False))
    for (codec, content), g in s.groupby(["codec", "content"]):
        for m in ("bpp", "D1", "D2", "Y"):
            if len(g) > 1 and not (g[m].diff().dropna() > 0).all():
                print(f"ALERTE monotonie : {codec}/{content} : {m} ne croit pas avec le point de fonctionnement")
    if not s.deterministic.all(): print("ALERTE : flux non deterministe sur au moins une serie")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "configs/experiments.yaml"))
    ap.add_argument("--only", default="", help="codec[:contenu[:rate]]")
    ap.add_argument("--reps", type=int); ap.add_argument("--results", default="results")
    ap.add_argument("--summary-only", action="store_true")
    ap.add_argument("--timeout", type=int, default=1800, help="duree max (s) d une commande codec ; 0 = illimite")
    ap.add_argument("--max-idle", type=float, default=6.0, help="arret si le repos de depart depasse cette valeur (W)")
    ap.add_argument("--idle", type=float, default=None, help="repos commun (W) ; sinon mesure debut et fin")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config)); res = ROOT / a.results
    (res / "raw").mkdir(parents=True, exist_ok=True); (res / "processed").mkdir(parents=True, exist_ok=True)
    if a.summary_only: return summarize(res)
    todo = plan(cfg, a.only); preflight(cfg, todo)
    global COMMON_IDLE, CHECK_QUIET, TIMEOUT_S
    TIMEOUT_S = a.timeout
    if a.idle is not None:
        COMMON_IDLE, CHECK_QUIET = a.idle, False
    else:
        COMMON_IDLE = idle_block(res, "debut")
        if COMMON_IDLE > a.max_idle:
            sys.exit(f"ARRET : repos {COMMON_IDLE:.2f} W > {a.max_idle} W : la machine n est pas calme. Ferme les applications et relance.")
    qp = res / "raw/quality.csv"; done = set()
    if qp.exists(): q = pd.read_csv(qp); done = set(zip(q.codec, q.content, q.rate))
    warmed, t0, bad = set(), time.time(), set()
    for i, (codec, cname, rate) in enumerate(todo, 1):
        if (codec, cname, rate) in done: print(f"[{i}/{len(todo)}] deja fait : {codec} {cname} {rate}"); continue
        if (codec, cname) in bad:
            print(f"[{i}/{len(todo)}] saute (echec precedent) : {codec} {cname} {rate}", flush=True); continue
        print(f"[{i}/{len(todo)}] {codec} {cname} {rate}  (t={time.time() - t0:.0f}s)", flush=True)
        try:
            series(cfg, res, codec, cname, rate, a.reps or cfg["settings"]["reps"], (codec, cname) not in warmed)
        except (SystemExit, Exception) as e:
            print(f"   ECHEC, serie abandonnee : {e}", flush=True)
            append_csv(res / "raw/failures.csv", ["when", "codec", "content", "rate", "error"],
                       dict(when=time.strftime("%Y-%m-%d %H:%M:%S"), codec=codec, content=cname, rate=rate, error=str(e)[:300]))
            bad.add((codec, cname)); continue
        warmed.add((codec, cname))
    if a.idle is None:
        idle_block(res, "fin")
    summarize(res)

if __name__ == "__main__": main()
