#!/bin/bash
# usage: probe_vpcc.sh nom [timeout_s] : encode 1 frame (r3), affiche rc, temps, RAM, flux, patches, raw points
H=$HOME/ecopcc-bench; TMC2=$H/third_party/mpeg-pcc-tmc2; cf=$TMC2/cfg; n=$1; T=${2:-400}
mkdir -p $H/results/probe/${n}_10 && cd $H/results/probe/${n}_10
/usr/bin/time -f "%e s | %M ko" -o time.txt timeout -k 10 $T taskset -c 2 $TMC2/bin/PccAppEncoder \
 --configurationFolder=$cf/ --config=$cf/common/ctc-common.cfg --config=$cf/condition/ctc-all-intra.cfg \
 --config=$H/configs/vpcc/sequence/${n}_10.cfg --config=$cf/rate/ctc-r3.cfg \
 --uncompressedDataPath=$H/data/bin/ext10/${n}_10.ply --startFrameNumber=0 --frameCount=1 --nbThread=1 \
 --computeMetrics=0 --computeChecksum=0 --colorSpaceConversionPath=$H/build/HDRConvert \
 --compressedStreamPath=s.bin > enc.log 2>&1
rc=$?
echo "[${n}_10] rc=$rc | $(tail -1 time.txt) | flux: $(stat -c %s s.bin 2>/dev/null || echo aucun) | $(grep '# patches' enc.log | tail -1 | xargs) | $(grep '# raw points' enc.log | tail -1 | xargs)"
