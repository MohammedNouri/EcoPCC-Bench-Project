#!/bin/bash
# Etude de la frequence du processeur : plafonne scaling_max_freq, lance factors.py, restaure a la fin.
cd ~/ecopcc-bench && source .venv/bin/activate
MAX=$(cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq)
setmax() { for f in /sys/devices/system/cpu/cpu*/cpufreq/scaling_max_freq; do echo $1 | sudo tee $f > /dev/null; done; }
sudo -v || exit 1
( while true; do sudo -n true; sleep 50; done ) & KEEP=$!
trap 'kill $KEEP 2>/dev/null; setmax $MAX; echo "frequence restauree : $(cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq) kHz"' EXIT
for khz in 1200000 2000000 2800000 $MAX; do
  setmax $khz; sleep 3
  echo "##### plafond de frequence : $(cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq) kHz"
  python3 src/factors.py --only freq --level $khz --results results_factors 2>&1 | grep -E "^\[|ECHEC|repos"
done
python3 src/factors.py --summary-only --results results_factors
