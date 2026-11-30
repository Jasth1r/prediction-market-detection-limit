"""W5 Phase 2 — market_p(t) time series for the 60 verified playoff games.

`nonusdc_side` in trades is "token1"/"token2" (positional), not home/away.
`sample/nba_ml_market_universe.parquet` has the raw token1/token2 IDs per
market_slug; `data/w5/market_universe.parquet` has the *verified*
home_token_id/away_token_id (Phase 1, via Gamma outcomes text match). Joining
these two gives, per market, whether token1 (or token2) is the home side.

market_p_home = price of the home-side token if the trade's side is "home",
else (1 - price) of the away-side token (binary market: p_home + p_away ~= 1).

Multiple trades in the same second: keep the last one (by transactionHash
tie-break on original row order, which is the on-chain event order already).
Between trades, market_p is piecewise-constant (this table only stores the
tick points; the "constant until next tick" semantics apply when queried).
"""
import logging
from pathlib import Path

import pandas as pd

MODELS = Path("data/models")
W5 = Path("data/w5")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("marketp")


def main():
    trades = pd.read_parquet("sample/nba_moneyline_trades.parquet")
    raw_tokens = pd.read_parquet("sample/nba_ml_market_universe.parquet")[["market_slug", "token1", "token2"]]
    verified = pd.read_parquet(W5 / "market_universe.parquet")[
        ["game_id", "market_slug", "home_token_id", "away_token_id"]
    ]

    universe = raw_tokens.merge(verified, on="market_slug", how="inner")
    # sanity: token1 or token2 must equal home_token_id (exactly one of them)
    universe["token1_is_home"] = universe["token1"] == universe["home_token_id"]
    universe["token2_is_home"] = universe["token2"] == universe["home_token_id"]
    bad = universe[~(universe["token1_is_home"] | universe["token2_is_home"])]
    if len(bad):
        raise RuntimeError(f"STOP: {len(bad)} markets where neither token1 nor token2 matches home_token_id:\n{bad}")
    log.info("token1/token2 <-> home/away mapping verified for all %d markets", len(universe))

    side_map = trades["market_slug"].map(
        universe.set_index("market_slug")["token1_is_home"].to_dict()
    )
    # side_map is True if token1==home for this market's slug; use it per-row
    is_token1 = trades["nonusdc_side"] == "token1"
    trades["is_home_side"] = is_token1 == side_map  # XNOR: (token1&token1_is_home) or (token2&~token1_is_home)

    trades["market_p_home"] = trades["price"].where(trades["is_home_side"], 1 - trades["price"])

    slug_to_gid = verified.set_index("market_slug")["game_id"].to_dict()
    trades["game_id"] = trades["market_slug"].map(slug_to_gid)
    trades = trades[trades["game_id"].notna()].copy()

    # collapse same-second duplicates: keep the LAST trade per (game_id, timestamp),
    # preserving original (on-chain) row order as the tie-break.
    trades = trades.reset_index(drop=True)
    trades["orig_order"] = trades.index
    dedup = trades.sort_values("orig_order").groupby(["game_id", "timestamp"]).tail(1)

    out = dedup[["game_id", "timestamp", "market_p_home", "price", "usd_amount", "is_home_side"]].rename(
        columns={"timestamp": "timestamp_utc", "usd_amount": "size"}
    )
    out["side"] = out["is_home_side"].map({True: "home", False: "away"})
    out = out.drop(columns=["is_home_side"]).sort_values(["game_id", "timestamp_utc"]).reset_index(drop=True)

    out.to_parquet(W5 / "market_p_series.parquet", index=False)
    log.info("wrote %s: %d rows (from %d raw trades, %d same-second collapsed), %d games",
              W5 / "market_p_series.parquet", len(out), len(trades), len(trades) - len(out), out["game_id"].nunique())
    log.info("market_p_home range: [%.4f, %.4f]", out["market_p_home"].min(), out["market_p_home"].max())

    per_game = out.groupby("game_id").size()
    log.info("ticks/game: median=%.0f min=%d max=%d", per_game.median(), per_game.min(), per_game.max())
    log.info("games with < 500 ticks: %d", (per_game < 500).sum())


if __name__ == "__main__":
    main()
