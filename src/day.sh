#!/bin/bash
cd ~/ecopcc-bench && source .venv/bin/activate
MAX=$(cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq)
echo "DEBUT $(date)" > logs/campagnes/results_day_progress.txt
bash src/factors_freq.sh 2>&1 | tee logs/campagnes/results_factors_freq.log
echo "freq termine $(date) | plafond actuel : $(cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq)" >> logs/campagnes/results_day_progress.txt
if [ "$(cat /sys/devices/system/cpu/cpu2/cpufreq/scaling_max_freq)" != "$MAX" ]; then echo "ARRET : frequence non restauree" | tee -a logs/campagnes/results_day_progress.txt; exit 1; fi
python3 src/runner_dyn.py --only vpcc_ra:loot,vpcc_ai:loot,gpcc:loot,draco:loot 2>&1 | tee logs/campagnes/results_dyn_loot.log
echo "loot RA/AI/G-PCC/Draco termine $(date)" >> logs/campagnes/results_day_progress.txt
python3 src/runner_dyn.py --only vpcc_ld:loot 2>&1 | tee logs/campagnes/results_dyn_ld_loot.log
echo "loot LD termine $(date)" >> logs/campagnes/results_day_progress.txt
echo "JOURNEE TERMINEE $(date)" | tee logs/campagnes/results_day_done.txt
