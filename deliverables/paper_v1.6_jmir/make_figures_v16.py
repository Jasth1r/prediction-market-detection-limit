# -*- coding: utf-8 -*-
"""Figures of the v1.6 manuscript and its appendix: the v1.5 figure functions, written into this folder.

  <venv python> deliverables/paper_v1.6_jmir/make_figures_v16.py [--tree data/w5_v15]

Main text: forest, per-game differences, power, weightings. Appendix: half-life distributions, scaled price paths.
"""
import argparse, json, sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "paper_v1.5_jmir"))
import make_figures_v15 as M
import v15_numbers as VN

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default="data/w5_v15"); a = ap.parse_args()
    T = ROOT / a.tree
    J = lambda n: json.loads((T / n).read_text())
    M.OUT = M.MF.OUT = HERE / "figures"
    I = J("v15_infer.json")
    M.fig_forest(I)
    M.MF.fig04_05(J("v12_descriptives.json")["v1_merged"]); M.FILES["per_game"] = M.MF.MANIFEST["04"]
    M.MF.fig11(pd.read_parquet(T / "v13_h3_events.parquet")); M.FILES["half_life"] = M.MF.MANIFEST["11"]
    M.fig_estimands(J("v15_estimands.json"))
    M.fig_power(I, VN.power_series(J("v15_power.json")))
    M.fig_paths(VN.path_series(J("v15_h3.json")))
    for f in M.OUT.glob("*.png"):
        if f.name not in M.FILES.values():
            f.unlink()
    (M.OUT / "manifest.json").write_text(json.dumps({"tree": a.tree, "figures": M.FILES}, indent=1))
    print("manifest:", M.FILES)
