#!/usr/bin/env python3
"""Controle du palier de frequence : puissance du paquet et des coeurs, au repos et avec un coeur charge.
A lancer avec : sudo python3 freqcheck.py   (remet les plafonds de frequence a la fin)"""
import glob, os, subprocess, time

CP = sorted(glob.glob('/sys/devices/system/cpu/cpu[0-9]*/cpufreq'))
PK = '/sys/class/powercap/intel-rapl:0/energy_uj'
CO = '/sys/class/powercap/intel-rapl:0:0/energy_uj'
rd = lambda p: int(open(p).read())
wr = lambda p, v: open(p, 'w').write(str(v))
MX = rd(CP[0] + '/cpuinfo_max_freq')
sib = open('/sys/devices/system/cpu/cpu2/topology/thread_siblings_list').read().strip()
print('cpu2 et son jumeau (hyperthreading) :', sib, '| intel_pstate :', open('/sys/devices/system/cpu/intel_pstate/status').read().strip())


def window(sec, load):
    p = None
    if load:
        p = subprocess.Popen(['taskset', '-c', '2', 'python3', '-c', 'while True: pass'])
        time.sleep(1.5)
    e0 = rd(PK); c0 = rd(CO) if os.path.exists(CO) else None; t0 = time.time(); fr = []
    while time.time() - t0 < sec:
        fr.append(rd('/sys/devices/system/cpu/cpu2/cpufreq/scaling_cur_freq')); time.sleep(0.25)
    dt = time.time() - t0
    e1 = rd(PK); c1 = rd(CO) if c0 is not None else None
    if p:
        p.kill()
    return (e1 - e0) / 1e6 / dt, ((c1 - c0) / 1e6 / dt if c0 is not None else float('nan')), sum(fr) / len(fr) / 1000


try:
    for scope in ('plafond sur cpu2 seulement', 'plafond sur tous les cpus'):
        print('\n' + scope)
        print('%12s | %9s %9s | %9s %9s %10s' % ('plafond MHz', 'repos W', 'coeurs W', 'charge W', 'coeurs W', 'freq cpu2'))
        for f in (1200000, 2000000, 2200000, 4000000):
            for c in CP:
                wr(c + '/scaling_max_freq', MX)
            for c in (CP if 'tous' in scope else ['/sys/devices/system/cpu/cpu2/cpufreq']):
                wr(c + '/scaling_max_freq', f)
            time.sleep(1)
            i = window(5, False); l = window(6, True)
            print('%12d | %9.2f %9.2f | %9.2f %9.2f %8.0f MHz' % (f // 1000, i[0], i[1], l[0], l[1], l[2]))
finally:
    for c in CP:
        wr(c + '/scaling_max_freq', MX)
    print('\nplafonds remis a', MX // 1000, 'MHz')
