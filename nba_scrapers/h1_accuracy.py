"""W5 H1 — accuracy (Brier score), overall + stratified, with bootstrap CIs.

market_advantage = model_brier - market_brier (positive => model is WORSE,
i.e. market has the advantage, matching the RQ's H1 framing: market
Brier < model Brier means market wins).
"""
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

W5 = Path("data/w5")
RNG = np.random.default_rng(42)
N_BOOT = 1000

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("h1")


def brier(p, y):
    # 计算 Brier 分数：预测概率 p 与实际结果 y(0/1) 的均方误差，越小越准
    return float(np.mean((p - y) ** 2))


def bootstrap_ci(market_p, model_p, y, n_boot=N_BOOT):
    # 对"模型 Brier - 市场 Brier"差值做 bootstrap 重采样，返回95%置信区间
    n = len(y)
    advs = np.empty(n_boot)
    market_p, model_p, y = np.asarray(market_p), np.asarray(model_p), np.asarray(y)
    for i in range(n_boot):
        idx = RNG.integers(0, n, n)
        advs[i] = brier(model_p[idx], y[idx]) - brier(market_p[idx], y[idx])
    return float(np.percentile(advs, 2.5)), float(np.percentile(advs, 97.5))


def group_stats(df, label):
    # 对给定数据子集计算市场/模型 Brier 分数、市场优势值及其置信区间
    n = len(df)
    if n == 0:
        return {"label": label, "n_ticks": 0}
    mb = brier(df["market_p"], df["home_wins_final"])
    modb = brier(df["model_p"], df["home_wins_final"])
    lo, hi = bootstrap_ci(df["market_p"], df["model_p"], df["home_wins_final"])
    stats = {
        "label": label,
        "n_ticks": n,
        "market_brier": mb,
        "model_brier": modb,
        "market_advantage": modb - mb,
        "market_advantage_ci95": [lo, hi],
    }
    log.info("%-20s n=%7d market_brier=%.4f model_brier=%.4f adv=%+.4f CI=[%.4f,%.4f]",
              label, n, mb, modb, modb - mb, lo, hi)
    return stats


def main():
    # 主流程：读取盘中数据与比赛结果，计算基线 Brier 分数，
    # 按整体/剩余时间区间/赛前实力差分组统计市场优势，写出结果 JSON
    inplay = pd.read_parquet(W5 / "inplay_subset.parquet")
    pg = pd.read_parquet("data/espn/playoff_games.parquet")
    # home_score_final/away_score_final are strings (object dtype) -- must
    # cast to numeric before comparing (see build_inplay_subset.py's fix).
    pg["home_score_final"] = pd.to_numeric(pg["home_score_final"])
    pg["away_score_final"] = pd.to_numeric(pg["away_score_final"])
    home_base_rate = (pg["home_score_final"] > pg["away_score_final"]).mean()

    baseline_naive = brier(np.full(len(inplay), 0.5), inplay["home_wins_final"])
    baseline_home = brier(np.full(len(inplay), home_base_rate), inplay["home_wins_final"])
    log.info("baseline_naive (p=0.5): %.4f", baseline_naive)
    log.info("baseline_home (p=%.4f, measured 60-game home rate): %.4f", home_base_rate, baseline_home)

    results = {"baselines": {"naive_0.5": baseline_naive, "home_base_rate": home_base_rate,
                              "home_base_rate_brier": baseline_home},
               "overall": group_stats(inplay, "overall")}

    bins = [(0, 60), (60, 300), (300, 900), (900, float("inf"))]
    results["by_seconds_remaining"] = []
    for lo, hi in bins:
        sub = inplay[(inplay["seconds_remaining"] >= lo) & (inplay["seconds_remaining"] < hi)]
        label = f"[{lo},{hi if hi != float('inf') else 'inf'})"
        results["by_seconds_remaining"].append(group_stats(sub, label))

    results["by_elo_diff"] = []
    lopsided = inplay[inplay["elo_diff"].abs() > 150]
    close = inplay[inplay["elo_diff"].abs() < 50]
    results["by_elo_diff"].append(group_stats(lopsided, "lopsided (|elo_diff|>150)"))
    results["by_elo_diff"].append(group_stats(close, "close (|elo_diff|<50)"))

    with open(W5 / "h1_accuracy_results.json", "w") as f:
        json.dump(results, f, indent=2)
    log.info("wrote %s", W5 / "h1_accuracy_results.json")


if __name__ == "__main__":
    main()
