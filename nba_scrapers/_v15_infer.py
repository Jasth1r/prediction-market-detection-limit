# -*- coding: utf-8 -*-
"""Every clustered quantity of the manuscript under the v1.5 inference layer -> <tree>/v15_infer.json.

What changes against v1.4 (same estimates, same wild-bootstrap P values):
  * the cluster-robust standard error carries the finite-cluster factor (CR1); CR0 and the cluster
    jackknife are kept beside it
  * the interval is the one obtained by inverting the wild cluster bootstrap-t, so interval and P value
    come from one test (the percentile cluster interval of v1.4 is kept for comparison only)
  * the minimum detectable effect is reported with a range for its own sampling error
  * the design effect and the equivalent number of independent ticks are reported, so that the
    "times as wide" figure is not the only summary of dependence
  * clusters needed for 80% power use the t multiplier of the larger design

H1 and the benchmark ladder are recomputed from ticks; H2-H4 reuse the constructions in _w8_h234.py
unchanged, with its cluster_infer wrapped so that every quantity it tests is also passed to V.infer.

Usage (repo root):  <venv python> nba_scrapers/_v15_infer.py [--tree data/w5_v15]
"""
import argparse, contextlib, io, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V


def tick_block(a, n_game, n_series):
    """Tick-level SE under independence and what dependence does to it."""
    n = len(a)
    return {"n": int(n), "effect": float(a.mean()), "SE_iid": float(a.std(ddof=1) / np.sqrt(n))}


def h1(ip, p_model):
    y = ip["home_wins_final"].to_numpy(float)
    a = (p_model - y) ** 2 - (ip["market_p"].to_numpy(float) - y) ** 2
    out = {"tick": tick_block(a, None, None)}
    for lvl, cid in (("game", ip["game_id"].to_numpy()), ("series", ip["series"].to_numpy())):
        r = V.infer(a, cid, label=lvl)
        deff = (r["SE"] / out["tick"]["SE_iid"]) ** 2
        r.update(design_effect=float(deff), equivalent_independent_ticks=float(len(a) / deff))
        out[lvl] = r
    return out, a


def main(tree):
    T = V.ROOT / tree
    ip, pg, pbp, g2s = V.load(tree)
    y = ip["home_wins_final"].to_numpy(float)
    bm = (ip["market_p"].to_numpy(float) - y) ** 2
    bench = V.Bench()
    out = {"tree": tree, "B": V.B, "ticks": int(len(ip)), "market_brier": float(bm.mean()), "base_rate_brier": float(y.mean() * (1 - y.mean())), "h1": {}, "ladder": {}, "h234": {}}

    # ---- H1: the two pre-specified models
    out["h1"]["v1"], a1 = h1(ip, ip["model_p"].to_numpy(float))
    out["h1"]["v2"], _ = h1(ip, bench.predict("v2", ip))
    R = json.loads((T / "w8_reimpl_results.json").read_text())
    for lab, blk in (("v1", "merged_v1model"), ("v2", "merged_v2model")):
        assert abs(R[blk]["effect"] - out["h1"][lab]["tick"]["effect"]) < 1e-12, lab
        out["h1"][lab]["tick"]["ci_flat"] = R[blk]["tick"]["ci"]
        for lvl in ("game", "series"):
            x = out["h1"][lab][lvl]
            assert abs(x["p_rad"] - R[blk][lvl]["p_rademacher"]) < 3e-4 and abs(x["SE_cr0"] - R[blk][lvl]["SE"]) < 1e-12
            w = R[blk]["tick"]["ci"][1] - R[blk]["tick"]["ci"][0]
            x["width_x_tick"] = float((x["ci_wcb"][1] - x["ci_wcb"][0]) / w)
            x["width_x_tick_pct"] = float((x["ci_pct"][1] - x["ci_pct"][0]) / w)

    # ---- the benchmark ladder at the series level
    L = json.loads((T / "v13_model_ladder.json").read_text())
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    first = ip.groupby("game_id")["timestamp"].min()
    pre = joint[joint["timestamp_utc"] < joint["game_id"].map(first)].sort_values("timestamp_utc").groupby("game_id")["market_p"].last()
    probs = {"premkt": ip["game_id"].map(pre).to_numpy(float), "v1": ip["model_p"].to_numpy(float)}
    for k in ("elo", "nogame", "v2", "stern", "stern2", "gbm"):
        probs[k] = bench.predict(k, ip)
    ser = ip["series"].to_numpy()
    for r in L["rungs"]:
        k = r["key"]
        a = (probs[k] - y) ** 2 - bm
        assert abs(a.mean() - r["advantage"]) < 1e-9, (k, a.mean(), r["advantage"])
        x = V.infer(a, ser, label=k)
        x.update(brier_playoff=float(((probs[k] - y) ** 2).mean()), brier_test=r["brier_test"], tick_ci95=r["tick_ci95"], label=r["label"])
        out["ladder"][k] = x

    # ---- H2-H4: the constructions of _w8_h234.py, every tested quantity also sent through V.infer
    import _w8_h234 as W
    W.W5, W.PG = T, T / "playoff_games.parquet"
    orig, got = W.cluster_infer, {}

    def wrapped(a, cid, B, seed, label, two_sided_null=0.0):
        got[label] = V.infer(a, cid, B, seed, two_sided_null, label)
        return orig(a, cid, B, seed, label, two_sided_null)
    W.cluster_infer = wrapped
    res = {}
    with contextlib.redirect_stdout(io.StringIO()):
        W.run_h3(V.B, 42, res); W.run_h2(V.B, 42, res); W.run_h4(V.B, 42, res)
    H = json.loads((T / "w8_h234_reimpl.json").read_text())
    for key, r in res.items():
        x = got[r["label"]]
        assert abs(x["effect"] - H[key]["effect"]) < 1e-12 and abs(x["p_rad"] - H[key]["p_rad"]) < 3e-4, key
        out["h234"][key] = x
    (T / "v15_infer.json").write_text(json.dumps(out, indent=1))
    s = out["h1"]["v1"]["series"]
    print(f"{tree}: v1 {s['effect']:+.5f}  SE(CR1) {s['SE']:.5f}  wcb CI [{s['ci_wcb'][0]:+.4f}, {s['ci_wcb'][1]:+.4f}]  P {s['p_rad']:.4f}  MDE {s['MDE80']:.4f} "
          f"[{s['MDE80_range_chi2'][0]:.3f}, {s['MDE80_range_chi2'][1]:.3f}]  deff {s['design_effect']:.0f}  n_eq {s['equivalent_independent_ticks']:.0f}")
    for k, x in out["ladder"].items():
        print(f"  {k:8s} {x['effect']:+.5f}  CI [{x['ci_wcb'][0]:+.4f}, {x['ci_wcb'][1]:+.4f}]  P {x['p_rad']:.3f}  MDE {x['MDE80']:.4f}  ratio {x['effect_over_mde']:+.2f}")
    print("wrote", T / "v15_infer.json", f"({len(out['h234'])} H2-H4 quantities)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default=V.MAIN); a = ap.parse_args()
    main(a.tree)
