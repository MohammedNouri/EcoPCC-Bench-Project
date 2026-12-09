#!/usr/bin/env bash
# Relance r5 et depth2 avec les regex d'origine (markers_vpcc_r5.json, markers_vpcc_any.json),
# en ne corrigeant que le marqueur preparation_texture -> "Attribute Coding starts".
# Usage : bash src/run_vpcc_stages_v2b.sh   (depuis ~/ecopcc-bench ; ~7 min ; rien d'autre en parallèle)
set -euo pipefail
cd "$(dirname "$0")/.."
python3 - <<'EOF'
import json
for src, dst in [('configs/markers_vpcc_r5.json', 'configs/markers_vpcc_r5_v2.json'),
                 ('configs/markers_vpcc_any.json', 'configs/markers_vpcc_any_v2.json')]:
    m = json.load(open(src)); n = 0
    for x in m:
        if x['name'] == 'preparation_texture':
            x['regex'] = 'Attribute Coding starts'; n += 1
    assert n == 1, src
    json.dump(m, open(dst, 'w'), indent=1, ensure_ascii=False)
    print('écrit', dst)
EOF
CORE=2; T=$PWD/third_party/mpeg-pcc-tmc2; B=$PWD/build
S=configs/vpcc/sequence/redandblack_1f.cfg
PLY=$PWD/data/bin/8iVFBv2/redandblack/Ply/redandblack_vox10_1550.ply
mkdir -p /tmp/vpcc_mod
mk() {
  CMD=($T/bin/PccAppEncoder --configurationFolder=$T/cfg/ --config=$T/cfg/common/ctc-common.cfg
       --config=$T/cfg/condition/ctc-all-intra.cfg --config=$S --config=$T/cfg/rate/ctc-r$1.cfg
       --uncompressedDataPath=$PLY --startFrameNumber=0 --frameCount=1 --nbThread=1
       --computeMetrics=0 --computeChecksum=0 --colorSpaceConversionPath=$B/HDRConvert
       --compressedStreamPath=/tmp/vpcc_mod/stream.bin)
}
mk 5
python3 src/modular_energy.py --markers configs/markers_vpcc_r5_v2.json --reps 5 --core $CORE --period 0.02 \
  --out results_modular/vpcc_rb_r5_v2 -- "${CMD[@]}"
mk 3
CMD2=("${CMD[@]}" --config=$T/cfg/eco/v_depth2.cfg --compressedStreamPath=/tmp/vpcc_mod/stream_d2.bin)
python3 src/modular_energy.py --markers configs/markers_vpcc_any_v2.json --reps 5 --core $CORE --period 0.02 \
  --out results_modular/vpcc_rb_r3_depth2_v2 -- "${CMD2[@]}"
python3 - <<'EOF'
import csv, statistics as st, os
def med(d):
    f = os.path.join('results_modular', d, 'stages.csv')
    rows = list(csv.DictReader(open(f))); out = {}
    for n in dict.fromkeys(r['stage'] for r in rows):
        out[n] = (st.median(float(r['E_net_J']) for r in rows if r['stage'] == n),
                  st.median(float(r['t_s']) for r in rows if r['stage'] == n))
    return out
for d in ['vpcc_rb_r5', 'vpcc_rb_r3_depth2']:
    a, b = med(d), med(d + '_v2')
    print(f"\n== {d} : énergie nette (J) / temps (s), ancien -> v2")
    for n in dict.fromkeys(list(a) + list(b)):
        x, y = a.get(n), b.get(n)
        fx = f"{x[0]:7.1f} J {x[1]:6.2f} s" if x else "      -         "
        fy = f"{y[0]:7.1f} J {y[1]:6.2f} s" if y else "      -         "
        print(f"{n:24s} {fx}  ->  {fy}")
EOF
