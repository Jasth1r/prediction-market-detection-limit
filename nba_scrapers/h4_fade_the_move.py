"""W5 H4 — fade-the-move backtest.

Trigger (main): a scoring event's post-window [event, event+30s] tick with
|diff| > eps_dynamic. Direction: -1 (short home / long away) if
market_p > model_p (market overpriced home relative to model), else +1 --
i.e. always betting the market reverts toward the model.

Robustness: pure |diff|>eps triggers (any in-play tick, not tied to an
event window).

Friction: reported at 0-fee and at a 0.5% one-side fee (net_pnl = pnl - 0.005
per round-trip trade) -- Polymarket's approximate current fee level.
"""
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

W5 = Path("data/w5")
RNG = np.random.default_rng(42)
N_BOOT = 1000
FEE = 0.005
HOLDING_PERIODS = {"1min": 60, "5min": 300, "10min": 600}

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("h4")


def exit_at(g, entry_ts, holding_s):
    # 按固定持仓时长找出场价格；若比赛在到期前已结束，用最后一个tick价格代替
    after = g[g["timestamp"] >= entry_ts + holding_s]
    if len(after):
        return after["market_p"].iloc[0]
    return g["market_p"].iloc[-1]  # game ended before holding period elapsed -- use last tick


def exit_at_next_event(g, entry_ts, next_event_ts):
    # 以"下一个计分事件发生时"作为出场时点，返回该时刻的市场价
    if next_event_ts is not None:
        after = g[g["timestamp"] >= next_event_ts]
        if len(after):
            return after["market_p"].iloc[0]
    return g["market_p"].iloc[-1]


def backtest(triggers, inplay_by_game, game_next_event, label):
    # 对一批交易信号，按多种持仓期计算胜率/盈亏(含扣0.5%手续费净值)及置信区间，
    # 并标记出胜率最高的持仓期作为主结果
    results_by_period = {}
    for period_label in list(HOLDING_PERIODS.keys()) + ["to_next_event"]:
        trades = []
        for gid, entry_ts, entry_price, direction in triggers:
            g = inplay_by_game.get(gid)
            if g is None:
                continue
            if period_label == "to_next_event":
                next_ev = game_next_event.get(gid, {})
                # find the smallest next-event ts strictly after entry_ts
                later = [t for t in next_ev if t > entry_ts]
                next_ts = min(later) if later else None
                exit_price = exit_at_next_event(g, entry_ts, next_ts)
            else:
                exit_price = exit_at(g, entry_ts, HOLDING_PERIODS[period_label])
            pnl = direction * (exit_price - entry_price)
            trades.append(pnl)

        trades = np.array(trades)
        if len(trades) == 0:
            results_by_period[period_label] = {"n_trades": 0}
            continue
        hit_rate = float((trades > 0).mean())
        avg_pnl = float(trades.mean())
        net_trades = trades - FEE
        net_hit_rate = float((net_trades > 0).mean())
        net_avg_pnl = float(net_trades.mean())

        boot_hr = np.array([(RNG.choice(trades, len(trades), replace=True) > 0).mean() for _ in range(N_BOOT)])
        boot_pnl = np.array([RNG.choice(trades, len(trades), replace=True).mean() for _ in range(N_BOOT)])

        results_by_period[period_label] = {
            "n_trades": int(len(trades)),
            "hit_rate": hit_rate, "hit_rate_ci95": [float(np.percentile(boot_hr, 2.5)), float(np.percentile(boot_hr, 97.5))],
            "avg_pnl": avg_pnl, "avg_pnl_ci95": [float(np.percentile(boot_pnl, 2.5)), float(np.percentile(boot_pnl, 97.5))],
            "net_of_fee_0.5pct": {"hit_rate": net_hit_rate, "avg_pnl": net_avg_pnl},
        }
        log.info("[%s/%s] n=%d hit_rate=%.4f CI=[%.4f,%.4f] avg_pnl=%+.5f CI=[%+.5f,%+.5f] | net(0.5%%fee): hit=%.4f pnl=%+.5f",
                  label, period_label, len(trades), hit_rate, *results_by_period[period_label]["hit_rate_ci95"],
                  avg_pnl, *results_by_period[period_label]["avg_pnl_ci95"], net_hit_rate, net_avg_pnl)

    best = max((p for p in HOLDING_PERIODS if results_by_period[p]["n_trades"] > 0),
               key=lambda p: results_by_period[p]["hit_rate"], default=None)
    if best:
        results_by_period[best]["is_main"] = True
        log.info("  -> best hit_rate period: %s", best)
    return results_by_period


def main():
    # 主流程：构造"事件触发"(主策略)与"纯分歧触发"(稳健性检验)两组交易信号，
    # 分别回测胜率与盈亏，写出结果 JSON
    inplay = pd.read_parquet(W5 / "inplay_subset.parquet")
    events = pd.read_parquet(W5 / "events_with_labels.parquet")
    events = events[events["is_scoring"]].copy()
    # pin unit before extracting int64 -- see build_joint_series.py for why
    # a bare astype("int64") // 10**9 breaks under pandas versions that
    # default to non-ns datetime64 precision (e.g. pandas 3.x uses us).
    events["wallclock_ts"] = pd.to_datetime(events["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")

    eps_dynamic = inplay["abs_diff"].quantile(0.90)
    log.info("eps_dynamic: %.4f", eps_dynamic)

    inplay_by_game = {gid: g.sort_values("timestamp").reset_index(drop=True)
                       for gid, g in inplay.groupby("game_id")}
    game_next_event = {}
    for gid, g in events.groupby("game_id"):
        game_next_event[gid] = sorted(g["wallclock_ts"].tolist())

    # --- main: event-triggered ---
    event_triggers = []
    for _, ev in events.iterrows():
        gid, ets = ev["game_id"], ev["wallclock_ts"]
        g = inplay_by_game.get(gid)
        if g is None:
            continue
        window = g[(g["timestamp"] > ets) & (g["timestamp"] < ets + 30) & (g["abs_diff"] > eps_dynamic)]
        for _, row in window.iterrows():
            direction = -1 if row["diff"] > 0 else 1
            event_triggers.append((gid, row["timestamp"], row["market_p"], direction))
    log.info("event-triggered: %d trigger ticks", len(event_triggers))

    # --- robustness: pure |diff|-triggered (all in-play ticks with abs_diff>eps) ---
    diff_trig_df = inplay[inplay["abs_diff"] > eps_dynamic]
    diff_triggers = [(r.game_id, r.timestamp, r.market_p, (-1 if r.diff > 0 else 1))
                      for r in diff_trig_df.itertuples()]
    log.info("diff-triggered (robustness): %d trigger ticks", len(diff_triggers))

    results = {
        "eps_dynamic": float(eps_dynamic),
        "fee_assumption": FEE,
        "event_triggered_main": backtest(event_triggers, inplay_by_game, game_next_event, "event_triggered"),
        "diff_triggered_robustness": backtest(diff_triggers, inplay_by_game, game_next_event, "diff_triggered"),
    }
    with open(W5 / "h4_backtest_results.json", "w") as f:
        json.dump(results, f, indent=2)
    log.info("wrote %s", W5 / "h4_backtest_results.json")


if __name__ == "__main__":
    main()
