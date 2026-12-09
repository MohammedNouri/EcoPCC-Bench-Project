#!/bin/bash
# usage: probe_dyn.sh ai|ld|ra NFRAMES [TIMEOUT_S]   (Longdress, a partir de la frame 1051, point r3, 1 coeur)
H=$HOME/ecopcc-bench; TMC2=$H/third_party/mpeg-pcc-tmc2; cf=$TMC2/cfg; cond=$1; N=$2; T=${3:-1500}; S=1051
case $cond in ai) C=ctc-all-intra.cfg;; ld) C=ctc-low-delay.cfg;; ra) C=ctc-random-access.cfg;; *) echo "condition inconnue"; exit 1;; esac
W=$H/results/probe_dyn/${cond}_$N; rm -rf $W; mkdir -p $W; cd $W
B=$H/data/bin/8iVFBv2/longdress/Ply
/usr/bin/time -f "%e s | %M ko" -o enc_time.txt timeout -k 10 $T taskset -c 2 $TMC2/bin/PccAppEncoder \
  --configurationFolder=$cf/ --config=$cf/common/ctc-common.cfg --config=$cf/condition/$C \
  --config=$cf/sequence/longdress_vox10.cfg --config=$cf/rate/ctc-r3.cfg \
  --uncompressedDataPath=$B/longdress_vox10_%i.ply --startFrameNumber=$S --frameCount=$N --nbThread=1 \
  --computeMetrics=0 --computeChecksum=0 --colorSpaceConversionPath=$H/build/HDRConvert --compressedStreamPath=s.bin > enc.log 2>&1
rc=$?
echo "[$cond, $N frames] encodage : rc=$rc | $(tail -1 enc_time.txt) | flux : $(stat -c %s s.bin 2>/dev/null || echo aucun) octets"
if [ $rc -ne 0 ]; then tail -4 enc.log | cut -c1-200; exit 0; fi
/usr/bin/time -f "%e s | %M ko" -o dec_time.txt taskset -c 2 $TMC2/bin/PccAppDecoder --compressedStreamPath=s.bin \
  --reconstructedDataPath=dec_%i.ply --inverseColorSpaceConversionConfig=$cf/hdrconvert/yuv420toyuv444_16bit.cfg \
  --startFrameNumber=$S --nbThread=1 --computeMetrics=0 --computeChecksum=0 --colorSpaceConversionPath=$H/build/HDRConvert > dec.log 2>&1
echo "   decodage : rc=$? | $(tail -1 dec_time.txt) | frames ecrites : $(ls dec_*.ply 2>/dev/null | wc -l)"
tot=0; for f in $(seq $S $((S+N-1))); do n=$(head -c 600 $B/longdress_vox10_$f.ply | grep -a -m1 "element vertex" | awk '{print $3}'); tot=$((tot+n)); done
echo "   points sources : $tot | debit : $(stat -c %s s.bin | awk -v t=$tot '{printf "%.4f", $1*8/t}') bpp"
for f in $S $((S+N-1)); do
  echo "   frame $f : $($H/build/pc_error --fileA=$B/longdress_vox10_$f.ply --fileB=dec_$f.ply --color=1 --resolution=1023 --dropdups=2 --neighborsProc=1 2>&1 | grep -E 'mseF,PSNR \(p2point\)|c\[0\],PSNRF' | tr -s ' ' | tr '\n' ' ')"
done
