#!/usr/bin/env python3
"""Tableau par étape (médianes, parts, puissance nette, IQR du total) pour les mesures V-PCC _v2.
Usage : python3 src/stages_table_v2.py  (depuis ~/ecopcc-bench) ; écrit data/vpcc_stages_v2.csv"""
import csv, os, statistics as st
names = ['vpcc_rb_r1_v2', 'vpcc_rb_r3_v2', 'vpcc_rb_r5_v2', 'vpcc_rb_r3_depth2_v2']
out = []
for n in names:
    rows = list(csv.DictReader(open(os.path.join('results_modular', n, 'stages.csv'))))
    stages = list(dict.fromkeys(r['stage'] for r in rows))
    med = {s: (st.median(float(r['t_s']) for r in rows if r['stage'] == s),
               st.median(float(r['E_net_J']) for r in rows if r['stage'] == s)) for s in stages}
    tot_t, tot_e = med['TOTAL']
    tot_vals = sorted(float(r['E_net_J']) for r in rows if r['stage'] == 'TOTAL')
    q1, q3 = st.quantiles(tot_vals, n=4, method='inclusive')[0], st.quantiles(tot_vals, n=4, method='inclusive')[2]
    print(f"\n== {n} : {len(tot_vals)} répétitions, total {tot_e:.1f} J en {tot_t:.2f} s, IQR {q1:.1f}-{q3:.1f} J ({100*(q3-q1)/tot_e:.1f} %)")
    print(f"{'étape':24s} {'t(s)':>6s} {'%t':>4s} {'E(J)':>7s} {'%E':>4s} {'P(W)':>5s}  IQR% E")
    for s in stages:
        t, e = med[s]
        v = sorted(float(r['E_net_J']) for r in rows if r['stage'] == s)
        a, b = st.quantiles(v, n=4, method='inclusive')[0], st.quantiles(v, n=4, method='inclusive')[2]
        iq = 100 * (b - a) / e if e else 0
        print(f"{s:24s} {t:6.2f} {100*t/tot_t:3.0f}% {e:7.1f} {100*e/tot_e:3.0f}% {e/t if t else 0:5.1f}  {iq:5.1f}")
        out.append([n, s, round(t, 3), round(e, 2), round(100 * t / tot_t, 1), round(100 * e / tot_e, 1), round(e / t, 2) if t else '', round(iq, 1)])
os.makedirs('data', exist_ok=True)
with open('data/vpcc_stages_v2.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['mesure', 'etape', 't_s', 'E_net_J', 'part_temps_pct', 'part_energie_pct', 'puissance_W', 'iqr_pct']); w.writerows(out)
print('\nécrit data/vpcc_stages_v2.csv')
