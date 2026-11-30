"""W5 Phase 3 — model_p at every market_p tick timestamp, fully vectorized
via pd.merge_asof (per-game, backward join to the most recent preceding PBP
event). No iterrows.

seconds_remaining at the tick = the preceding PBP event's seconds_remaining
minus elapsed wallclock time since that event (clock runs down linearly
between events). Clipped to 0 if it would go negative (period boundary
crossed with no new PBP event yet) -- consistent with the non-negative OT
convention already used throughout this project.
"""
import logging
from pathlib import Path

import joblib
import pandas as pd

FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MODELS = Path("data/models")
W5 = Path("data/w5")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("joint")


def main():
    market_p = pd.read_parquet(W5 / "market_p_series.parquet")
    pbp = pd.read_parquet(
        "data/espn/playoff_pbp.parquet",
        columns=["game_id", "sequence_number", "wallclock_utc", "home_score", "away_score",
                 "seconds_remaining", "event_type_text"],
    )
    universe = pd.read_parquet(W5 / "market_universe.parquet")[["game_id", "elo_diff"]]

    # .astype("datetime64[s, UTC]") pins the unit before extracting int64 --
    # pandas >=2.0 can parse wallclock_utc at us/ns precision depending on
    # version, and a bare astype("int64") // 10**9 silently divides by the
    # wrong factor when the source unit isn't ns (e.g. pandas 3.x defaults to us).
    pbp["event_ts"] = pd.to_datetime(pbp["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")  # unix seconds
    pbp["seq_int"] = pd.to_numeric(pbp["sequence_number"], errors="coerce")
    pbp = pbp.sort_values(["game_id", "event_ts", "seq_int"]).reset_index(drop=True)

    market_p = market_p.sort_values(["game_id", "timestamp_utc"]).reset_index(drop=True)

    # merge_asof requires the "on" column sorted within the whole frame (not just
    # per group) when using "by" -- pandas handles this internally per-group as
    # long as the global frame is sorted by the "on" key.
    joined = pd.merge_asof(
        market_p.sort_values("timestamp_utc"),
        pbp.sort_values("event_ts")[["game_id", "event_ts", "home_score", "away_score",
                                       "seconds_remaining", "sequence_number", "event_type_text"]],
        left_on="timestamp_utc", right_on="event_ts",
        by="game_id", direction="backward",
    )

    n_no_prior_event = joined["event_ts"].isna().sum()
    log.info("ticks with no preceding PBP event (before tip-off, e.g. pre-game trades): %d / %d",
              n_no_prior_event, len(joined))
    # these ticks predate any recorded event -- treat as tip-off state (0-0, full time, no elo change)
    joined["home_score"] = joined["home_score"].fillna(0)
    joined["away_score"] = joined["away_score"].fillna(0)
    joined["seconds_remaining"] = joined["seconds_remaining"].fillna(2880)
    joined["event_ts"] = joined["event_ts"].fillna(joined["timestamp_utc"])

    joined["score_diff"] = joined["home_score"] - joined["away_score"]
    elapsed = (joined["timestamp_utc"] - joined["event_ts"]).clip(lower=0)
    joined["seconds_remaining"] = (joined["seconds_remaining"] - elapsed).clip(lower=0)

    joined = joined.merge(universe, on="game_id", how="left")
    assert joined["elo_diff"].isna().sum() == 0, "STOP: missing elo_diff for some game"
    joined["home"] = 1

    model = joblib.load(MODELS / "nba_wp_model.pkl")
    joined["model_p"] = model.predict_proba(joined[FEATURES])[:, 1]

    out = joined.rename(columns={
        "sequence_number": "last_pbp_event_id",
        "event_type_text": "last_pbp_event_type",
        "market_p_home": "market_p",
    })[["game_id", "timestamp_utc", "market_p", "model_p", "score_diff", "seconds_remaining",
        "elo_diff", "last_pbp_event_id", "last_pbp_event_type"]]

    out.to_parquet(W5 / "joint_series.parquet", index=False)
    log.info("wrote %s: %d rows, %d games", W5 / "joint_series.parquet", len(out), out["game_id"].nunique())
    log.info("market_p range: [%.4f, %.4f]", out["market_p"].min(), out["market_p"].max())
    log.info("model_p range: [%.4f, %.4f], mean=%.4f", out["model_p"].min(), out["model_p"].max(), out["model_p"].mean())
    log.info("correlation(market_p, model_p): %.4f", out["market_p"].corr(out["model_p"]))


if __name__ == "__main__":
    main()
