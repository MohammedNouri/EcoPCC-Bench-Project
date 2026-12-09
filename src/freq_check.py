#!/usr/bin/env python3
"""Controle sans codec : puissance du paquet (RAPL) avec 1 coeur sature par une boucle, a chaque plafond de frequence."""
import subprocess, time
from pathlib import Path
R = Path("/sys/class/powercap/intel-rapl:0"); C = Path("/sys/class/powercap/intel-rapl:0:0")
MAXE = int((R / "max_energy_range_uj").read_text())
e = lambda p: int((p / "energy_uj").read_text())
def power(sec):
    a, c0, t0 = e(R), e(C), time.perf_counter(); time.sleep(sec)
    b, c1, t1 = e(R), e(C), time.perf_counter()
    f = lambda x, y: ((y - x) if y >= x else y + MAXE - x) / 1e6 / (t1 - t0)
    return f(a, b), f(c0, c1)
def mhz(cpu):
    for blk in Path("/proc/cpuinfo").read_text().split("\n\n"):
        if f"processor\t: {cpu}\n" in blk + "\n":
            for l in blk.splitlines():
                if l.startswith("cpu MHz"): return float(l.split(":")[1])
    return float("nan")
def setmax(khz):
    subprocess.run("echo %d | sudo tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq > /dev/null" % khz, shell=True, check=True)
MAX = int(Path("/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq").read_text())
levels = [800000, 1200000, 1600000, 2000000, 2200000, 2400000, 2600000, 2800000, 3200000, 3600000, MAX]
print(f"{'plafond MHz':>11} | {'repos W':>7} | {'paquet W':>8} {'coeurs W':>8} | {'freq mesuree':>12} | surcout du paquet (W)", flush=True)
try:
    for k in levels:
        setmax(k); time.sleep(4)
        idle = power(8)[0]
        p = subprocess.Popen(["taskset", "-c", "2", "timeout", "14", "sh", "-c", "while :; do :; done"]); time.sleep(3)
        w, wc = power(8); f = mhz(2); p.wait(); time.sleep(2)
        print(f"{k / 1000:11.0f} | {idle:7.2f} | {w:8.2f} {wc:8.2f} | {f:12.0f} | {w - idle:6.2f}", flush=True)
finally:
    setmax(MAX); print("restaure :", Path("/sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq").read_text().strip(), "kHz")
