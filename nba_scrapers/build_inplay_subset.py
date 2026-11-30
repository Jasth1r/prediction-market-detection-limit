"""W5 H1-H4 Phase 0 — lock the in-play tick subset used by every later phase.

in-play = has a preceding PBP event (not pre-tip-off) AND that event is not
the terminal "End Game" marker (not post-game settlement trading) -- see
the alignment session's change-report for why both exclusions are needed.
"""
import logging
from pathlib import Path

import pandas as pd

W5 = Path("data/w5")
logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("inplay")


def main():
    joint = pd.read_parquet(W5 / "joint_series.parquet")
    pg = pd.read_parquet("data/espn/playoff_games.parquet")[
        ["game_id", "home_score_final", "away_score_final"]
    ]
    # home_score_final/away_score_final are stored as strings (object dtype) --
    # '126' > '97' is lexicographic (False!) unless cast to numeric first.
    pg["home_score_final"] = pd.to_numeric(pg["home_score_final"])
    pg["away_score_final"] = pd.to_numeric(pg["away_score_final"])
    pg["home_wins_final"] = (pg["home_score_final"] > pg["away_score_final"]).astype(int)

    inplay = joint[
        joint["last_pbp_event_id"].notna() & (joint["last_pbp_event_type"] != "End Game")
    ].copy()
    log.info("Total ticks: %s", f"{len(joint):,}")
    log.info("In-play ticks: %s (%.1f%%)", f"{len(inplay):,}", len(inplay) / len(joint) * 100)
    if not (0.30 <= len(inplay) / len(joint) <= 0.35):
        raise RuntimeError("STOP: in-play fraction outside [30%,35%] -- investigate before proceeding")

    inplay = inplay.merge(pg, on="game_id", how="left")
    assert inplay["home_wins_final"].isna().sum() == 0, "STOP: missing home_wins_final for some game"

    inplay["diff"] = inplay["market_p"] - inplay["model_p"]
    inplay["abs_diff"] = inplay["diff"].abs()

    inplay = inplay.rename(columns={"timestamp_utc": "timestamp"})
    inplay.to_parquet(W5 / "inplay_subset.parquet", index=False)
    log.info("wrote %s (%d rows, %d games)", W5 / "inplay_subset.parquet", len(inplay), inplay["game_id"].nunique())

    home_rate = pg["home_wins_final"].mean()
    log.info("home win rate across 60 games (measured, not assumed): %.4f", home_rate)
    log.info("(general regular-season NBA baseline is ~0.55-0.58; this playoff sample's true rate diverges -- use the measured value)")


if __name__ == "__main__":
    main()
