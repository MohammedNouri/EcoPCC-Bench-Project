#!/usr/bin/env bash
# Relance l'énergie par étape de V-PCC (Redandblack 1550, All-Intra, 1 cœur) avec le marqueur corrigé
# (preparation_texture = "Attribute Coding starts"). Écrit dans results_modular/<nom>_v2 ; anciennes mesures intactes.
# Usage : bash src/run_vpcc_stages_v2.sh   (depuis ~/ecopcc-bench ; ~16 min ; ne rien lancer d'autre pendant ce temps)
set -euo pipefail
cd "$(dirname "$0")/.."
CORE=2; T=$PWD/third_party/mpeg-pcc-tmc2; B=$PWD/build
S=configs/vpcc/sequence/redandblack_1f.cfg
PLY=$PWD/data/bin/8iVFBv2/redandblack/Ply/redandblack_vox10_1550.ply
M=configs/markers_vpcc_v2.json
mkdir -p /tmp/vpcc_mod
for R in 1 3 5; do
  [ -f "$T/cfg/rate/ctc-r$R.cfg" ] || { echo "manque $T/cfg/rate/ctc-r$R.cfg"; exit 1; }
done
[ -f "$T/cfg/eco/v_depth2.cfg" ] || { echo "manque $T/cfg/eco/v_depth2.cfg"; exit 1; }

mk() {  # $1 = rate (1|3|5)
  CMD=($T/bin/PccAppEncoder --configurationFolder=$T/cfg/ --config=$T/cfg/common/ctc-common.cfg
       --config=$T/cfg/condition/ctc-all-intra.cfg --config=$S --config=$T/cfg/rate/ctc-r$1.cfg
       --uncompressedDataPath=$PLY --startFrameNumber=0 --frameCount=1 --nbThread=1
       --computeMetrics=0 --computeChecksum=0 --colorSpaceConversionPath=$B/HDRConvert
       --compressedStreamPath=/tmp/vpcc_mod/stream.bin)
}
for R in 1 3 5; do
  mk $R
  python3 src/modular_energy.py --markers $M --reps 5 --core $CORE --period 0.02 \
    --out results_modular/vpcc_rb_r${R}_v2 -- "${CMD[@]}"
done
mk 3
CMD2=("${CMD[@]}" --config=$T/cfg/eco/v_depth2.cfg --compressedStreamPath=/tmp/vpcc_mod/stream_d2.bin)
python3 src/modular_energy.py --markers $M --reps 5 --core $CORE --period 0.02 \
  --out results_modular/vpcc_rb_r3_depth2_v2 -- "${CMD2[@]}"

python3 - <<'EOF'
import csv, statistics as st, os
def med(d):
    f = os.path.join('results_modular', d, 'stages.csv')
    if not os.path.exists(f): return {}
    rows = list(csv.DictReader(open(f))); out = {}
    for n in dict.fromkeys(r['stage'] for r in rows):
        out[n] = (st.median(float(r['E_net_J']) for r in rows if r['stage'] == n),
                  st.median(float(r['t_s']) for r in rows if r['stage'] == n))
    return out
for d in ['vpcc_rb_r1', 'vpcc_rb_r3', 'vpcc_rb_r5', 'vpcc_rb_r3_depth2']:
    a, b = med(d), med(d + '_v2')
    print(f"\n== {d} : énergie nette (J) / temps (s), ancien -> v2")
    for n in dict.fromkeys(list(a) + list(b)):
        x, y = a.get(n), b.get(n)
        fx = f"{x[0]:7.1f} J {x[1]:6.2f} s" if x else "      -         "
        fy = f"{y[0]:7.1f} J {y[1]:6.2f} s" if y else "      -         "
        print(f"{n:24s} {fx}  ->  {fy}")
EOF
