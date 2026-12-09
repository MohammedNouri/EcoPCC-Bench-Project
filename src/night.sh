#!/bin/bash
cd ~/ecopcc-bench && source .venv/bin/activate
echo "DEBUT $(date)" > logs/campagnes/results_night_progress.txt
python3 src/runner_dyn.py --only vpcc_ld:longdress,vpcc_ld:soldier 2>&1 | tee logs/campagnes/results_dyn_ld.log
echo "A termine $(date)" >> logs/campagnes/results_night_progress.txt
python3 src/runner_dyn.py --only vpcc_ra:redandblack,vpcc_ai:redandblack,gpcc:redandblack,draco:redandblack 2>&1 | tee logs/campagnes/results_dyn_rb.log
echo "B termine $(date)" >> logs/campagnes/results_night_progress.txt
python3 src/factors.py --only npts,threads,cl --reps 5 2>&1 | tee logs/campagnes/results_factors.log
echo "C termine $(date)" >> logs/campagnes/results_night_progress.txt
python3 src/runner.py --config configs/experiments_owlii.yaml --results results_owlii 2>&1 | tee logs/campagnes/results_owlii.log
echo "D termine $(date)" >> logs/campagnes/results_night_progress.txt
python3 src/runner.py --config configs/experiments_rb.yaml --results results_rb 2>&1 | tee logs/campagnes/results_rb.log
echo "E termine $(date)" >> logs/campagnes/results_night_progress.txt
python3 src/runner_dyn.py --only vpcc_ld:redandblack 2>&1 | tee logs/campagnes/results_dyn_ld_rb.log
echo "F termine $(date)" >> logs/campagnes/results_night_progress.txt
echo "NUIT TERMINEE $(date)" | tee logs/campagnes/results_night_done.txt
