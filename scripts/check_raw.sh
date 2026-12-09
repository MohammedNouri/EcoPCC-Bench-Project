#!/usr/bin/env bash
cd "$(dirname "$0")/.."
ok=1
for d in results results_ext results_draco results_soldier results_owlii results_rb results_dyn results_factors; do
  for f in raw/runs.csv raw/idle.csv; do [ -f "$d/$f" ] || { echo "MANQUE $d/$f"; ok=0; }; done
  q=raw/quality.csv; [ "$d" = results_dyn ] && q=raw/series.csv
  [ "$d" = results_factors ] || [ -f "$d/$q" ] || { echo "MANQUE $d/$q"; ok=0; }
done
[ $ok = 1 ] && echo "CSV bruts : tous presents" || exit 1
