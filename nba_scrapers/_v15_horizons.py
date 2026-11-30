# -*- coding: utf-8 -*-
"""Fixed-horizon comparison, one observation per game -> <tree>/v15_horizons.json.  Exploratory.

The standard design for comparing two forecasters scores each once per event at a fixed horizon. Five
horizons: the end of the first-quarter break, of half-time and of the third-quarter break (score and
clock are fixed throughout a break and the price has had minutes to settle), and the moments the game
clock passes 6:00 and 2:00 of the fourth quarter. At each, and pooled:
  * a Diebold-Mariano-type test of the mean Brier difference (benchmark minus market), series clusters
  * two encompassing regressions (linear, in probabilities), wild cluster bootstrap-t by series:
      y - p_market = a + b (p_model - p_market)     b = 0: the model adds nothing to the market
      y - p_model  = a + c (p_market - p_model)     c = 0: the market adds nothing to the model
Each test comes with its own minimum detectable effect, so that "one postseason cannot tell" is checked
for an estimator other than the tick mean.

Usage (repo root):  <venv python> nba_scrapers/_v15_horizons.py [--tree data/w5_v15]
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

KEYS = ("v1", "v2", "stern2")
NAMES = {2160.0: "End of first-quarter break", 1440.0: "End of half-time", 720.0: "End of third-quarter break", 360.0: "6:00 left, fourth quarter", 120.0: "2:00 left, fourth quarter"}


def main(tree):
    T = V.ROOT / tree
    ip, pg, pbp, g2s = V.load(tree)
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    hw = ip.groupby("game_id")["home_wins_final"].first()
    br = V.break_marks(pbp)
    d = pd.concat([br.drop(columns=["break_s"]), V.clock_marks(pbp, [360, 120])], ignore_index=True)
    d = V.price_at(joint, d).merge(uni, on="game_id", how="left")
    d["series"] = d["game_id"].map(g2s); d["y"] = d["game_id"].map(hw).astype(float)
    for k in KEYS:
        d[k] = bench.predict(k, d)
    assert d[["market_p", "elo_diff", "y"]].notna().all().all()

    def tests(x, pooled=False):
        y, pm, ser = x["y"].to_numpy(), x["market_p"].to_numpy(), x["series"].to_numpy()
        Z = pd.get_dummies(x["mark"]).to_numpy(float) if pooled else np.ones((len(x), 1))
        o = {"n": int(len(x)), "games": int(x["game_id"].nunique()), "market_brier": float(((pm - y) ** 2).mean()),
             "home_win_rate": float(y.mean()), "stale_s_median": float(x["stale_s"].median()), "stale_s_p90": float(x["stale_s"].quantile(.9))}
        for k in KEYS:
            p = x[k].to_numpy()
            o[k] = {"brier": float(((p - y) ** 2).mean()),
                    "dm": V.infer((p - y) ** 2 - (pm - y) ** 2, ser, label=f"dm/{k}"),
                    "model_adds_to_market": V.wcb_ols(y - pm, p - pm, Z, ser),
                    "market_adds_to_model": V.wcb_ols(y - p, pm - p, Z, ser),
                    "mean_abs_gap": float(np.abs(p - pm).mean())}
        return o

    out = {"tree": tree, "horizons": {}, "break_seconds_median": {str(int(m)): float(g["break_s"].median()) for m, g in br.groupby("mark")}}
    for m in (2160.0, 1440.0, 720.0, 360.0, 120.0):
        o = tests(d[d["mark"] == m]); o["label"] = NAMES[m]
        out["horizons"][str(int(m))] = o
    out["pooled"] = tests(d, pooled=True)
    out["pooled_breaks"] = tests(d[d["mark"] >= 720], pooled=True)
    # At the two in-play horizons the model reads the score at the play-by-play stamp, and the price takes a few seconds to
    # follow a score (Methods). Scoring the price 10 s later, against the same model state, bounds that head start from the
    # other side: the truth lies between the two versions.
    late = V.price_at(joint, d[d["mark"] < 720].drop(columns=["market_p", "stale_s"]).assign(t=lambda x: x["t"] + 10))
    out["in_play_price_10s_later"] = {str(int(m)): dict(tests(late[late["mark"] == m]), label=NAMES[m]) for m in (360.0, 120.0)}
    (T / "v15_horizons.json").write_text(json.dumps(out, indent=1))
    for m, o in list(out["horizons"].items()) + [("pooled", out["pooled"]), ("breaks", out["pooled_breaks"])] + [(k + "+10", v) for k, v in out["in_play_price_10s_later"].items()]:
        print(f"{m:>6s} n={o['n']:>3d} mkt {o['market_brier']:.4f} | " + " | ".join(
            f"{k}: dBrier {o[k]['dm']['effect']:+.4f} (P {o[k]['dm']['p_rad']:.2f}, MDE {o[k]['dm']['MDE80']:.3f}); model->mkt b {o[k]['model_adds_to_market']['beta']:+.2f} (P {o[k]['model_adds_to_market']['p_rad']:.2f}); "
            f"mkt->model c {o[k]['market_adds_to_model']['beta']:+.2f} (P {o[k]['market_adds_to_model']['p_rad']:.3f})" for k in KEYS))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default=V.MAIN); a = ap.parse_args()
    main(a.tree)
