#!/usr/bin/env python3
"""Recalcule summary.csv avec UNE puissance de repos commune (--idle W), a partir des mesures brutes."""
import argparse
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("--idle", type=float, required=True, help="puissance de repos commune (W)")
ap.add_argument("--results", default="results")
a = ap.parse_args()
res = ROOT / a.results
runs, q = pd.read_csv(res / "raw/runs.csv"), pd.read_csv(res / "raw/quality.csv")
runs["energy_net_fixed_j"] = (runs.energy_raw_j - a.idle * runs.wall_s).clip(lower=0)
keys = ["codec", "content", "rate"]
agg = runs.groupby(keys + ["phase"]).agg(
    t=("wall_s", "median"), t_sd=("wall_s", "std"), cpu=("cpu_s", "median"), ram=("ram_mb", "median"),
    E=("energy_net_fixed_j", "median"), E_sd=("energy_net_fixed_j", "std"),
    Eraw=("energy_raw_j", "median"), n=("rep", "count")).unstack("phase")
agg.columns = [f"{x}_{y}" for x, y in agg.columns]
s = q.merge(agg.reset_index(), on=keys).sort_values(keys)
s["idle_fixed_w"] = a.idle
out = res / "processed"
orig = out / "summary.csv"
if orig.exists() and not (out / "summary_per_series_idle.csv").exists():
    orig.rename(out / "summary_per_series_idle.csv")
s.to_csv(out / "summary.csv", index=False)
print(f"repos commun = {a.idle:.2f} W")
print(s[keys + ["bpp", "D1", "t_enc", "Eraw_enc", "E_enc", "E_sd_enc", "t_dec", "Eraw_dec", "E_dec"]]
      .round(2).to_string(index=False))
