"""
Phase 3 — compute a simple sequential Elo rating series from
data/espn/epl_matches.parquet.

Formula (as specified):
    expected_home = 1 / (1 + 10 ** ((rating_away - rating_home - HOME_ADVANTAGE) / 400))
    actual_home   = 1.0 win / 0.5 draw / 0.0 loss
    rating_home  += K * (actual_home - expected_home)
    rating_away  += K * ((1 - actual_home) - (1 - expected_home))

Writes data/espn/epl_elo_series.parquet:
    [team, date_utc, match_id, rating_before, rating_after]
    (2 rows per match: home + away)

Matches are processed in chronological order (critical — Elo is path
dependent). Season string sorts correctly here since all 12 seasons are
"YYYY-YYYY" with equal-width years.
"""
import logging
from pathlib import Path

import pandas as pd

K = 20
HOME_ADVANTAGE = 100
INITIAL_RATING = 1500

MATCHES_PATH = Path("data/espn/epl_matches.parquet")
OUT_PATH = Path("data/espn/epl_elo_series.parquet")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("elo")


def expected_score(rating_a: float, rating_b: float, home_advantage: float = 0.0) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a - home_advantage) / 400))


def main():
    matches = pd.read_parquet(MATCHES_PATH)
    matches["date_utc"] = pd.to_datetime(matches["date_utc"])
    matches["home_score"] = pd.to_numeric(matches["home_score"])
    matches["away_score"] = pd.to_numeric(matches["away_score"])
    matches = matches.sort_values("date_utc").reset_index(drop=True)

    ratings: dict[str, float] = {}
    rows = []

    for _, m in matches.iterrows():
        home, away = m["home_team"], m["away_team"]
        r_home = ratings.get(home, INITIAL_RATING)
        r_away = ratings.get(away, INITIAL_RATING)

        if m["home_score"] > m["away_score"]:
            actual_home = 1.0
        elif m["home_score"] < m["away_score"]:
            actual_home = 0.0
        else:
            actual_home = 0.5

        expected_home = expected_score(r_home, r_away, HOME_ADVANTAGE)

        new_r_home = r_home + K * (actual_home - expected_home)
        new_r_away = r_away + K * ((1 - actual_home) - (1 - expected_home))

        rows.append({"team": home, "date_utc": m["date_utc"], "match_id": m["match_id"],
                     "rating_before": r_home, "rating_after": new_r_home})
        rows.append({"team": away, "date_utc": m["date_utc"], "match_id": m["match_id"],
                     "rating_before": r_away, "rating_after": new_r_away})

        ratings[home] = new_r_home
        ratings[away] = new_r_away

    out = pd.DataFrame(rows)
    out.to_parquet(OUT_PATH)
    log.info("wrote %d team-match ratings -> %s", len(out), OUT_PATH)

    # --- sanity checks ---
    log.info("\n=== rating distribution ===")
    all_final = out.sort_values("date_utc").groupby("team").tail(1)
    log.info("mean=%.1f  std=%.1f  min=%.1f  median=%.1f  max=%.1f",
             all_final["rating_after"].mean(), all_final["rating_after"].std(),
             all_final["rating_after"].min(), all_final["rating_after"].median(),
             all_final["rating_after"].max())

    log.info("\n=== per-season top-10 / bottom-10 (rating at last match of season) ===")
    out2 = out.merge(matches[["match_id", "season"]], on="match_id")
    for season, g in out2.groupby("season"):
        last = g.sort_values("date_utc").groupby("team").tail(1).sort_values("rating_after", ascending=False)
        log.info("--- %s ---", season)
        log.info("TOP5:\n%s", last.head(5)[["team", "rating_after"]].to_string(index=False))
        log.info("BOTTOM5:\n%s", last.tail(5)[["team", "rating_after"]].to_string(index=False))


if __name__ == "__main__":
    main()
