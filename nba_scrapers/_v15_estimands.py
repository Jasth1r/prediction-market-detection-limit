# -*- coding: utf-8 -*-
"""Three estimands for the same market-versus-model question -> <tree>/v15_estimands.json.

The pre-specified estimand averages over price ticks, and a tick exists where a trade happened: the
weights are set by trading activity, which is itself an outcome of the game. This script puts beside it
  game-equal   the mean of per-game tick means (already a sensitivity analysis in v1.4)
  game-clock   one observation every 10 s of regulation game clock, the last trade price at that moment
               ("a random moment of play" rather than "a random trade")
with the same series-level inference for each, and reports how the tick weights relate to the outcome.

Usage (repo root):  <venv python> nba_scrapers/_v15_estimands.py [--tree data/w5_v15]
"""
import argparse, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

KEYS = ("v1", "v2", "stern", "stern2")
STEP = 10


def main(tree):
    T = V.ROOT / tree
    ip, pg, pbp, g2s = V.load(tree)
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    hw = ip.groupby("game_id")["home_wins_final"].first()
    first = ip.groupby("game_id")["timestamp"].min()
    pre = joint[joint["timestamp_utc"] < joint["game_id"].map(first)].sort_values("timestamp_utc").groupby("game_id")["market_p"].last()

    # ---- the three samples as frames with: game_id, series, y, market_p, pre, and one probability column per benchmark
    tick = ip[["game_id", "series", "score_diff", "seconds_remaining", "elo_diff", "market_p"]].copy()
    tick["y"] = ip["home_wins_final"].to_numpy(float)
    grid = V.clock_marks(pbp, np.arange(2880 - STEP, 0, -STEP))
    grid = V.price_at(joint, grid).merge(uni, on="game_id", how="left")
    grid["series"] = grid["game_id"].map(g2s); grid["y"] = grid["game_id"].map(hw).astype(float)
    assert grid["market_p"].notna().all() and grid["elo_diff"].notna().all()
    for d in (tick, grid):
        d["pre"] = d["game_id"].map(pre).astype(float)
        for k in KEYS:
            d[k] = tick_v1(ip) if (k == "v1" and d is tick) else bench.predict(k, d)

    def block(d, name, per_game=False):
        y = d["y"].to_numpy()
        bm = (d["market_p"].to_numpy() - y) ** 2
        o = {"n": int(len(d)), "games": int(d["game_id"].nunique())}
        w = None
        if per_game:                                              # mean of game means, each game one observation
            g = d.assign(bm=bm, **{f"b_{k}": (d[k].to_numpy() - y) ** 2 for k in KEYS}, bpre=(d["pre"].to_numpy() - y) ** 2).groupby("game_id").agg(
                series=("series", "first"), y=("y", "first"), bm=("bm", "mean"), bpre=("bpre", "mean"), **{f"b_{k}": (f"b_{k}", "mean") for k in KEYS})
            ybar = g["y"].mean()
            o.update(market_brier=float(g["bm"].mean()), pregame_price_brier=float(g["bpre"].mean()), base_rate_brier=float(ybar * (1 - ybar)), home_win_rate=float(ybar))
            for k in KEYS:
                o[k] = V.infer((g[f"b_{k}"] - g["bm"]).to_numpy(), g["series"].to_numpy(), label=f"{name}/{k}")
            o["pregame_price"] = V.infer((g["bpre"] - g["bm"]).to_numpy(), g["series"].to_numpy(), label=f"{name}/pre")
        else:
            ybar = y.mean()
            o.update(market_brier=float(bm.mean()), pregame_price_brier=float(((d["pre"].to_numpy() - y) ** 2).mean()), base_rate_brier=float(ybar * (1 - ybar)), home_win_rate=float(ybar))
            for k in KEYS:
                o[k] = V.infer((d[k].to_numpy() - y) ** 2 - bm, d["series"].to_numpy(), label=f"{name}/{k}")
            o["pregame_price"] = V.infer((d["pre"].to_numpy() - y) ** 2 - bm, d["series"].to_numpy(), label=f"{name}/pre")
        o["market_skill_over_base_rate"] = o["base_rate_brier"] - o["market_brier"]
        return o

    out = {"tree": tree, "step_s": STEP, "estimands": {
        "tick": block(tick, "tick"), "game_equal": block(tick, "game_equal", per_game=True), "game_clock": block(grid, "game_clock")}}
    gs = grid.groupby("game_id").size()
    out["estimands"]["game_clock"].update(points_per_game={"min": int(gs.min()), "median": float(gs.median()), "max": int(gs.max())},
                                          stale_s={q: float(grid["stale_s"].quantile(p)) for q, p in (("median", .5), ("p90", .9), ("p99", .99))},
                                          note="regulation only; one point per 10 s of game clock, price = last trade at or before the moment the clock passed the mark")

    # ---- how the tick weights relate to the outcome
    g = tick.assign(bpre=(tick["pre"] - tick["y"]) ** 2, a=(tick["v1"] - tick["y"]) ** 2 - (tick["market_p"] - tick["y"]) ** 2).groupby("game_id").agg(
        n=("y", "size"), y=("y", "first"), pre=("pre", "first"), bpre=("bpre", "first"), a=("a", "mean"))
    g["fav_lost"] = np.where(g["pre"] >= .5, 1 - g["y"], g["y"])
    sp = lambda u, v: [float(x) for x in stats.spearmanr(u, v)]
    out["tick_weights"] = {
        "games": int(len(g)), "favourite_lost_games": int(g["fav_lost"].sum()), "favourite_lost_share_of_games": float(g["fav_lost"].mean()),
        "favourite_lost_share_of_ticks": float((g["n"] * g["fav_lost"]).sum() / g["n"].sum()),
        "mean_ticks_favourite_lost": float(g.loc[g["fav_lost"] == 1, "n"].mean()), "mean_ticks_favourite_won": float(g.loc[g["fav_lost"] == 0, "n"].mean()),
        "spearman_ticks_vs_pregame_brier": sp(g["n"], g["bpre"]), "spearman_ticks_vs_abs_v1_difference": sp(g["n"], g["a"].abs()),
        "mean_favourite_price": float(np.where(g["pre"] >= .5, g["pre"], 1 - g["pre"]).mean())}
    pe = pd.Series(bench.predict("elo", uni.assign(score_diff=0.0, seconds_remaining=2880.0)), index=uni["game_id"]).reindex(g.index)
    out["tick_weights"].update(rating_favourite_won_share_of_games=float(np.where(pe >= .5, g["y"], 1 - g["y"]).mean()),
                               rating_favourite_won_share_of_ticks=float((g["n"] * np.where(pe >= .5, g["y"], 1 - g["y"])).sum() / g["n"].sum()),
                               price_favourite_won_share_of_ticks=float(1 - (g["n"] * g["fav_lost"]).sum() / g["n"].sum()))
    (T / "v15_estimands.json").write_text(json.dumps(out, indent=1))
    for name, o in out["estimands"].items():
        print(f"{name:11s} n={o['n']:>7,}  market {o['market_brier']:.4f}  base {o['base_rate_brier']:.4f}  pre-game price {o['pregame_price_brier']:.4f}  | " +
              "  ".join(f"{k} {o[k]['effect']:+.4f} (P {o[k]['p_rad']:.2f}, MDE {o[k]['MDE80']:.4f})" for k in KEYS))
    print(json.dumps(out["tick_weights"], indent=1))


def tick_v1(ip):
    return ip["model_p"].to_numpy(float)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default=V.MAIN); a = ap.parse_args()
    main(a.tree)
