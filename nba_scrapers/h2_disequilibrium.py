"""W5 H2 — disequilibrium windows: are |market_p - model_p| > eps ticks more
frequent in the [0,+60s] window after a scoring event than in random windows?
"""
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

W5 = Path("data/w5")
RNG = np.random.default_rng(42)
N_BOOT = 1000
WINDOW_S = 60

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("h2")


def density_in_windows(inplay_by_game, anchors, window_s=WINDOW_S):
    """For each (game_id, anchor_ts), count diseq ticks in [anchor, anchor+window_s)
    and divide by total ticks in that window -> a density per anchor. Returns
    the array of per-anchor densities (skips windows with 0 ticks)."""
    # 对每个锚点，统计其后 window_s 秒内"失衡tick"占比（密度），跳过无数据的窗口
    densities = []
    for gid, ts in anchors:
        g = inplay_by_game.get(gid)
        if g is None:
            continue
        mask = (g["timestamp"] >= ts) & (g["timestamp"] < ts + window_s)
        n = mask.sum()
        if n == 0:
            continue
        densities.append(g.loc[mask, "is_diseq"].mean())
    return np.array(densities)


def bootstrap_mean_diff(a, b, n_boot=N_BOOT):
    # 对两组密度样本(事件后 vs 随机)的均值差做 bootstrap，返回观测差值及置信区间
    obs = a.mean() - b.mean()
    diffs = np.empty(n_boot)
    for i in range(n_boot):
        ra = RNG.choice(a, size=len(a), replace=True)
        rb = RNG.choice(b, size=len(b), replace=True)
        diffs[i] = ra.mean() - rb.mean()
    return float(obs), float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))


def run_for_eps(inplay, events, eps, eps_label):
    # 针对某失衡阈值 eps：对比"计分事件后窗口"与"随机窗口"的失衡密度差异
    inplay = inplay.copy()
    inplay["is_diseq"] = inplay["abs_diff"] > eps
    inplay_by_game = {gid: g.sort_values("timestamp").reset_index(drop=True)
                       for gid, g in inplay.groupby("game_id")}

    event_anchors = list(zip(events["game_id"], events["wallclock_ts"]))
    post_event_density = density_in_windows(inplay_by_game, event_anchors)

    # random anchors: same count per game as that game's events, uniform over its tick range
    random_anchors = []
    RNG2 = np.random.default_rng(123)
    for gid, g in inplay.groupby("game_id"):
        n_events_this_game = (events["game_id"] == gid).sum()
        if n_events_this_game == 0 or len(g) == 0:
            continue
        lo, hi = g["timestamp"].min(), g["timestamp"].max() - WINDOW_S
        if hi <= lo:
            continue
        picks = RNG2.uniform(lo, hi, size=n_events_this_game)
        random_anchors.extend((gid, float(t)) for t in picks)
    random_density = density_in_windows(inplay_by_game, random_anchors)

    obs_diff, lo_ci, hi_ci = bootstrap_mean_diff(post_event_density, random_density)
    result = {
        "eps_label": eps_label, "eps_value": float(eps),
        "n_post_event_windows": len(post_event_density), "n_random_windows": len(random_density),
        "post_event_mean_density": float(post_event_density.mean()) if len(post_event_density) else None,
        "random_mean_density": float(random_density.mean()) if len(random_density) else None,
        "diff": obs_diff, "diff_ci95": [lo_ci, hi_ci],
    }
    log.info("[%s] eps=%.4f post_event_density=%.4f random_density=%.4f diff=%+.4f CI=[%.4f,%.4f]",
              eps_label, eps, result["post_event_mean_density"], result["random_mean_density"],
              obs_diff, lo_ci, hi_ci)
    return result


def main():
    # 主流程：读取盘中数据与计分事件，计算动态失衡阈值，
    # 分别用动态阈值/固定阈值0.05/固定阈值0.10跑失衡窗口检验，写出结果 JSON
    inplay = pd.read_parquet(W5 / "inplay_subset.parquet")
    events = pd.read_parquet(W5 / "events_with_labels.parquet")
    events = events[events["is_scoring"]].copy()
    # pin unit before extracting int64 -- see build_joint_series.py for why
    # a bare astype("int64") // 10**9 breaks under pandas versions that
    # default to non-ns datetime64 precision (e.g. pandas 3.x uses us).
    events["wallclock_ts"] = pd.to_datetime(events["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")

    eps_dynamic = inplay["abs_diff"].quantile(0.90)
    log.info("eps_dynamic (90th pct of |diff|): %.4f", eps_dynamic)

    results = {
        "eps_dynamic": run_for_eps(inplay, events, eps_dynamic, "dynamic_p90"),
        "eps_fixed_05": run_for_eps(inplay, events, 0.05, "fixed_0.05"),
        "eps_fixed_10": run_for_eps(inplay, events, 0.10, "fixed_0.10"),
    }
    with open(W5 / "h2_disequilibrium_results.json", "w") as f:
        json.dump(results, f, indent=2)
    log.info("wrote %s", W5 / "h2_disequilibrium_results.json")


if __name__ == "__main__":
    main()
