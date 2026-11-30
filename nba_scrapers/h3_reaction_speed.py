"""W5 H3 — non-parametric reaction-speed half-life per scoring event.

For each event: extract the in-play tick window [-60s, +300s], compute two
reference targets (both reported, per the task's explicit "user decision"):
  Ref A (model jump)     = model_p at event+1s
  Ref B (market steady-state) = market_p at event+300s (skip event if no
                                  tick reaches that far)
half_life = seconds from event_time until market_p first reaches/crosses the
midpoint between market_p(event_time) and the target.
max_overshoot = max(market_p in [event, event+60s]) - target_A.
"""
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

W5 = Path("data/w5")
RNG = np.random.default_rng(42)
N_BOOT = 1000

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("h3")


def half_life(g, event_ts, p0, target):
    """g: sorted tick dataframe for one game (timestamp, market_p). Returns
    seconds from event_ts to first tick where market_p crosses/reaches the
    midpoint, or None if never reached within the available window."""
    # 计算市场价首次到达/穿越"事件前价与目标价中点"所需的秒数(半衰期)
    mid = p0 + 0.5 * (target - p0)
    window = g[(g["timestamp"] >= event_ts) & (g["timestamp"] <= event_ts + 300)]
    if len(window) == 0:
        return None
    if target >= p0:
        hit = window[window["market_p"] >= mid]
    else:
        hit = window[window["market_p"] <= mid]
    if len(hit) == 0:
        return None
    return float(hit["timestamp"].iloc[0] - event_ts)


def process_events(inplay_by_game, events):
    # 对每个计分事件：提取前后tick窗口，计算参照目标A/B、半衰期与超调量，汇总成表
    rows = []
    for _, ev in events.iterrows():
        gid = ev["game_id"]
        g = inplay_by_game.get(gid)
        if g is None:
            continue
        event_ts = ev["wallclock_ts"]
        pre = g[(g["timestamp"] >= event_ts - 60) & (g["timestamp"] < event_ts)]
        at_or_after = g[g["timestamp"] >= event_ts]
        if len(at_or_after) == 0:
            continue
        p0 = at_or_after["market_p"].iloc[0]

        # Ref A: model_p at event+1s (nearest tick at/after event_ts+1)
        after_1s = g[g["timestamp"] >= event_ts + 1]
        target_a = after_1s["model_p"].iloc[0] if len(after_1s) else None

        # Ref B: market_p at event+300s -- skip if not reached
        at_300 = g[g["timestamp"] >= event_ts + 300]
        target_b = at_300["market_p"].iloc[0] if len(at_300) else None

        window_60 = g[(g["timestamp"] >= event_ts) & (g["timestamp"] <= event_ts + 60)]
        max_p_60 = window_60["market_p"].max() if len(window_60) else None

        hl_a = half_life(g, event_ts, p0, target_a) if target_a is not None else None
        hl_b = half_life(g, event_ts, p0, target_b) if target_b is not None else None
        overshoot = (max_p_60 - target_a) if (max_p_60 is not None and target_a is not None) else None

        rows.append({
            "game_id": gid, "event_ts": event_ts, "p0": p0,
            "target_a": target_a, "target_b": target_b,
            "half_life_a": hl_a, "half_life_b": hl_b, "max_overshoot": overshoot,
        })
    return pd.DataFrame(rows)


def summarize(df, col, label):
    # 计算某指标列的中位数/分位数，并用 bootstrap 重采样得到中位数的置信区间
    s = df[col].dropna()
    if len(s) == 0:
        return {"label": label, "n": 0}
    boot_medians = np.array([np.median(RNG.choice(s, size=len(s), replace=True)) for _ in range(N_BOOT)])
    out = {
        "label": label, "n": int(len(s)),
        "median": float(s.median()), "p25": float(s.quantile(.25)), "p75": float(s.quantile(.75)),
        "p90": float(s.quantile(.90)),
        "median_ci95": [float(np.percentile(boot_medians, 2.5)), float(np.percentile(boot_medians, 97.5))],
    }
    log.info("%-30s n=%5d median=%.2f [%.2f,%.2f] CI=[%.2f,%.2f]",
              label, out["n"], out["median"], out["p25"], out["p75"], *out["median_ci95"])
    return out


def main():
    # 主流程：跑全部计分事件与高信息量子集两组半衰期/超调统计，写出结果 JSON，
    # 并生成事件窗口聚合曲线图(市场价/模型价随事件相对时间变化的均值曲线)
    inplay = pd.read_parquet(W5 / "inplay_subset.parquet")
    events = pd.read_parquet(W5 / "events_with_labels.parquet")
    events = events[events["is_scoring"]].copy()
    # pin unit before extracting int64 -- see build_joint_series.py for why
    # a bare astype("int64") // 10**9 breaks under pandas versions that
    # default to non-ns datetime64 precision (e.g. pandas 3.x uses us).
    events["wallclock_ts"] = pd.to_datetime(events["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")

    inplay_by_game = {gid: g.sort_values("timestamp").reset_index(drop=True)
                       for gid, g in inplay.groupby("game_id")}

    log.info("=== all scoring events ===")
    df_all = process_events(inplay_by_game, events)
    log.info("events with a usable in-play window: %d / %d", len(df_all), len(events))

    log.info("\n=== high_info subset ===")
    hi_events = events[events["is_high_info"]]
    df_hi = process_events(inplay_by_game, hi_events)
    log.info("high_info events with a usable in-play window: %d / %d", len(df_hi), len(hi_events))

    results = {
        "all_scoring": {
            "half_life_a": summarize(df_all, "half_life_a", "all/half_life_a"),
            "half_life_b": summarize(df_all, "half_life_b", "all/half_life_b"),
            "max_overshoot": summarize(df_all, "max_overshoot", "all/max_overshoot"),
        },
        "high_info": {
            "half_life_a": summarize(df_hi, "half_life_a", "hi/half_life_a"),
            "half_life_b": summarize(df_hi, "half_life_b", "hi/half_life_b"),
            "max_overshoot": summarize(df_hi, "max_overshoot", "hi/max_overshoot"),
        },
    }
    with open(W5 / "h3_reaction_results.json", "w") as f:
        json.dump(results, f, indent=2)
    log.info("wrote %s", W5 / "h3_reaction_results.json")

    # --- aggregated event-window plot: mean market_p / model_p over [-60,+300] ---
    log.info("\nbuilding aggregated event-window plot...")
    grid = np.arange(-60, 301, 5)
    mkt_curves, mdl_curves = [], []
    for _, ev in events.iterrows():
        gid, ets = ev["game_id"], ev["wallclock_ts"]
        g = inplay_by_game.get(gid)
        if g is None:
            continue
        rel = g["timestamp"] - ets
        window = g[(rel >= -60) & (rel <= 300)]
        if len(window) < 3:
            continue
        rel_w = (window["timestamp"] - ets).to_numpy()
        mkt_curves.append(np.interp(grid, rel_w, window["market_p"].to_numpy(), left=np.nan, right=np.nan))
        mdl_curves.append(np.interp(grid, rel_w, window["model_p"].to_numpy(), left=np.nan, right=np.nan))

    mkt_mean = np.nanmean(np.array(mkt_curves), axis=0)
    mdl_mean = np.nanmean(np.array(mdl_curves), axis=0)
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(grid, mkt_mean, color="#2563eb", linewidth=1.8, label="mean market_p")
    ax.plot(grid, mdl_mean, color="#dc2626", linewidth=1.8, label="mean model_p")
    ax.axvline(0, color="#888", linestyle="--", linewidth=0.8)
    ax.set_xlabel("seconds relative to scoring event")
    ax.set_ylabel("probability")
    ax.set_title(f"Aggregated event window (n={len(mkt_curves)} scoring events)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(W5 / "h3_aggregated_window.png", dpi=130)
    log.info("wrote %s (n=%d events plotted)", W5 / "h3_aggregated_window.png", len(mkt_curves))


if __name__ == "__main__":
    main()
