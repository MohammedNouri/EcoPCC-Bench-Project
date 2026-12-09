#!/bin/bash
# Refait tous les tableaux et figures a partir des mesures (results*/raw)
cd "$(dirname "$0")"; [ -f .venv/bin/activate ] && source .venv/bin/activate
python3 src/review_all.py 3.57 | tee results_all/review.txt
python3 src/final_analysis.py | tee results_all/final_analysis.txt
python3 src/energy_factors.py | tee results_all/energy_factors.txt
python3 src/final_figures.py
python3 src/options_analysis.py --from-results results_options
python3 src/modular_stats.py | tee results_all/modular_stats.txt
python3 src/modular_figures.py --draco-sizes 1403681,184927
python3 src/modular_points.py
