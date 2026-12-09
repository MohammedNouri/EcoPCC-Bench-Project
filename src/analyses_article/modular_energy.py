#!/usr/bin/env python3
"""Énergie par étape (module) d'un codec, sans modifier le codec.

Principe : un échantillonneur lit le compteur RAPL (énergie cumulée du processeur) toutes les ~20 ms pendant
que la commande du codec s'exécute ; chaque ligne du journal du codec est horodatée à sa sortie. Les lignes
« marqueurs » (expressions régulières) délimitent les étapes ; l'énergie d'une étape est la différence du compteur
entre ses bornes (interpolation linéaire). L'énergie nette retire le repos de référence (3,57 W par défaut, comme
le rapport).

Usage :
  # 1) découvrir les lignes du journal avec leur heure (pour choisir les marqueurs)
  python3 src/modular_energy.py --discover --core 2 -- <commande du codec>
  # 2) mesurer (5 répétitions, médiane) avec un fichier de marqueurs
  python3 src/modular_energy.py --markers configs/markers_vpcc.json --reps 5 --core 2 --out results_modular/vpcc_rb_r3 -- <commande>

Fichier de marqueurs (JSON, dans l'ordre d'exécution) :
  [{"name": "segmentation", "regex": "Generating patch"}, {"name": "video_geometrie", "regex": "..."}]
L'étape « debut » va du lancement au premier marqueur ; la dernière étape va jusqu'à la fin du processus.
"""
import argparse, bisect, csv, json, os, re, statistics, subprocess, sys, threading, time

RAPL_DIR = "/sys/class/powercap/intel-rapl:0"


class Sampler(threading.Thread):
    def __init__(self, energy_path, max_uj, period):
        super().__init__(daemon=True)
        self.path, self.max_uj, self.period = energy_path, max_uj, period
        self.t, self.e = [], []
        self._halt = threading.Event()

    def run(self):
        last, acc = None, 0
        while not self._halt.is_set():
            with open(self.path) as f:
                v = int(f.read())
            now = time.monotonic()
            if last is not None:
                d = v - last
                if d < 0:
                    d += self.max_uj
                acc += d
            last = v
            self.t.append(now)
            self.e.append(acc / 1e6)
            time.sleep(self.period)

    def stop(self):
        self._halt.set()
        self.join()

    def at(self, when):
        i = bisect.bisect_left(self.t, when)
        if i <= 0:
            return self.e[0]
        if i >= len(self.t):
            return self.e[-1]
        t0, t1, e0, e1 = self.t[i - 1], self.t[i], self.e[i - 1], self.e[i]
        return e0 if t1 == t0 else e0 + (e1 - e0) * (when - t0) / (t1 - t0)


def run_once(cmd, a, markers):
    maxf = os.path.join(a.rapl, "max_energy_range_uj")
    max_uj = int(open(maxf).read()) if os.path.exists(maxf) else 2 ** 32
    if a.sampler_core is not None:
        os.sched_setaffinity(0, {a.sampler_core})
    full = ["stdbuf", "-oL", "-eL"] + cmd
    if a.core is not None:
        full = ["taskset", "-c", str(a.core)] + full
    smp = Sampler(os.path.join(a.rapl, "energy_uj"), max_uj, a.period)
    smp.start()
    time.sleep(0.3)
    t0 = time.monotonic()
    p = subprocess.Popen(full, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    lines = [(time.monotonic(), l.rstrip("\n")) for l in p.stdout]
    rc = p.wait()
    t1 = time.monotonic()
    time.sleep(0.3)
    smp.stop()
    # bornes des étapes
    starts, idx = [("debut", t0)], 0
    for line_t, text in lines:
        if idx < len(markers) and re.search(markers[idx]["regex"], text):
            starts.append((markers[idx]["name"], line_t))
            idx += 1
    missing = [m["name"] for m in markers[idx:]]
    stages = []
    for i, (name, ts) in enumerate(starts):
        te = starts[i + 1][1] if i + 1 < len(starts) else t1
        dt = te - ts
        er = smp.at(te) - smp.at(ts)
        stages.append(dict(stage=name, t_s=dt, E_raw_J=er, E_net_J=er - a.idle_w * dt))
    tot_dt = t1 - t0
    tot = smp.at(t1) - smp.at(t0)
    return dict(rc=rc, lines=lines, t0=t0, stages=stages, missing=missing,
                total=dict(stage="TOTAL", t_s=tot_dt, E_raw_J=tot, E_net_J=tot - a.idle_w * tot_dt))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--markers", help="fichier JSON des marqueurs")
    ap.add_argument("--discover", action="store_true", help="affiche les lignes du journal avec leur heure, sans mesurer")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--core", type=int, default=None, help="cœur du codec (taskset), ex. 2")
    ap.add_argument("--sampler-core", type=int, default=0, help="cœur de l'échantillonneur (différent du codec)")
    ap.add_argument("--period", type=float, default=0.02, help="période d'échantillonnage (s)")
    ap.add_argument("--idle-w", type=float, default=3.57, help="repos de référence (W)")
    ap.add_argument("--rapl", default=RAPL_DIR)
    ap.add_argument("--out", default="results_modular/run")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
    if not cmd:
        ap.error("commande du codec manquante (après --)")

    if a.discover:
        r = run_once(cmd, a, [])
        print(f"code de sortie {r['rc']} ; durée {r['total']['t_s']:.1f} s ; {len(r['lines'])} lignes")
        for t, text in r["lines"]:
            print(f"{t - r['t0']:8.2f}  {text[:150]}")
        return

    markers = json.load(open(a.markers)) if a.markers else []
    os.makedirs(a.out, exist_ok=True)
    rows = []
    for k in range(1, a.reps + 1):
        r = run_once(cmd, a, markers)
        if r["rc"] != 0:
            print(f"rep {k} : le codec a échoué (code {r['rc']}), répétition ignorée", file=sys.stderr)
            continue
        if r["missing"]:
            print(f"rep {k} : marqueurs introuvables : {r['missing']}", file=sys.stderr)
        with open(os.path.join(a.out, f"rep{k}.log"), "w") as f:
            f.writelines(f"{t - r['t0']:.3f}\t{text}\n" for t, text in r["lines"])
        for s in r["stages"] + [r["total"]]:
            rows.append(dict(rep=k, **s))
        somme = sum(s["E_raw_J"] for s in r["stages"])
        print(f"rep {k} : {r['total']['t_s']:.1f} s, {r['total']['E_raw_J']:.1f} J bruts (somme des étapes {somme:.1f} J)")
    if not rows:
        sys.exit("aucune répétition valide")
    with open(os.path.join(a.out, "stages.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, ["rep", "stage", "t_s", "E_raw_J", "E_net_J"])
        w.writeheader()
        w.writerows({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()} for r in rows)
    names = list(dict.fromkeys(r["stage"] for r in rows))
    med = {n: {k: statistics.median(r[k] for r in rows if r["stage"] == n) for k in ("t_s", "E_raw_J", "E_net_J")} for n in names}
    tot = med["TOTAL"]
    print(f"\nMédiane de {len({r['rep'] for r in rows})} répétitions (énergie nette = brute − {a.idle_w} W × durée)")
    print(f"{'étape':22s} {'temps s':>8s} {'part':>6s} {'E nette J':>10s} {'part':>6s} {'puissance nette W':>18s}")
    for n in names:
        m = med[n]
        print(f"{n:22s} {m['t_s']:8.2f} {100*m['t_s']/tot['t_s']:5.0f}% {m['E_net_J']:10.1f} {100*m['E_net_J']/tot['E_net_J']:5.0f}% {m['E_net_J']/m['t_s']:18.1f}")
    print(f"\nrésultats : {a.out}/stages.csv")


if __name__ == "__main__":
    main()
