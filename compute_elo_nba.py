"""
W4 prep, Phase 2 — compute a simple sequential Elo rating series from
data/espn/historical_pbp_{season}.parquet (6 seasons, 2020-21 .. 2025-26).

Same formula as compute_elo.py (EPL), K/home-advantage per RQ v1.1 (locked):
    expected_home = 1 / (1 + 10 ** ((rating_away - rating_home - HOME_ADVANTAGE) / 400))
    actual_home   = 1.0 win / 0.0 loss  (NBA has no draws, unlike EPL)
    rating_home  += K * (actual_home - expected_home)
    rating_away  += K * ((1 - actual_home) - (1 - expected_home))

Games are processed in chronological order across ALL seasons combined
(Elo is path dependent — ratings must carry over season to season, not
reset). Game-level results are derived from the PBP files by taking each
game's last row (max sequence_number) for the final score, one season file
at a time so the full 5-season PBP (~3M rows) is never all in memory at
once — only the reduced ~6,395-row game-level table accumulates.

Writes data/models/nba_elo_series.parquet:
    [team, date, game_id, rating_before, rating_after]
    (2 rows per game: home + away)
"""
import logging
from pathlib import Path

import pandas as pd

K = 15
HOME_ADVANTAGE = 65
INITIAL_RATING = 1500

SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]
PBP_DIR = Path("data/espn")
OUT_PATH = Path("data/models/nba_elo_series.parquet")

# The 30 real NBA franchises, per ESPN's own /teams endpoint (authoritative
# abbreviations, confirmed during W2 -- some differ from Polymarket's codes,
# e.g. NY not NYK, SA not SAS, GS not GSW). Anything outside this set is an
# exhibition game that leaked into the scoreboard as "completed" (All-Star
# draft-team games, Rising Stars, celebrity games) and must be excluded --
# it has no real Elo meaning and would corrupt real teams' ratings.
REAL_TEAMS = {
    "atl", "bos", "bkn", "cha", "chi", "cle", "dal", "den", "det", "gs",
    "hou", "ind", "lac", "lal", "mem", "mia", "mil", "min", "no", "ny",
    "okc", "orl", "phi", "phx", "por", "sac", "sa", "tor", "utah", "wsh",
}

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("elo_nba")


def expected_score(rating_a: float, rating_b: float, home_advantage: float = 0.0) -> float:
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a - home_advantage) / 400))


def load_game_level_results() -> pd.DataFrame:
    """One row per game: final score + season/date/teams, taken from each
    game's last PBP row (max sequence_number). Processes one season parquet
    at a time and discards the full-resolution PBP before loading the next."""
    game_rows = []
    for season in SEASONS:
        path = PBP_DIR / f"historical_pbp_{season}.parquet"
        pbp = pd.read_parquet(
            path, columns=["game_id", "season", "date", "home_team", "away_team",
                            "sequence_number", "home_score", "away_score"]
        )
        pbp["sequence_number"] = pd.to_numeric(pbp["sequence_number"], errors="coerce")
        last = pbp.sort_values("sequence_number").groupby("game_id").tail(1)
        n_before = len(last)
        last = last[last["home_team"].isin(REAL_TEAMS) & last["away_team"].isin(REAL_TEAMS)]
        n_excluded = n_before - len(last)
        game_rows.append(last[["game_id", "season", "date", "home_team", "away_team",
                                "home_score", "away_score"]])
        log.info("%s: %d games loaded (%d exhibition games excluded)", season, len(last), n_excluded)
        del pbp, last

    games = pd.concat(game_rows, ignore_index=True)
    games["date"] = pd.to_datetime(games["date"])
    games["home_score"] = pd.to_numeric(games["home_score"])
    games["away_score"] = pd.to_numeric(games["away_score"])
    return games.sort_values("date").reset_index(drop=True)


def main():
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    games = load_game_level_results()
    log.info("total games across all %d seasons: %d (chronological start %s)",
              len(SEASONS), len(games), games["date"].min())

    ratings: dict[str, float] = {}
    rows = []

    for _, g in games.iterrows():
        home, away = g["home_team"], g["away_team"]
        r_home = ratings.get(home, INITIAL_RATING)
        r_away = ratings.get(away, INITIAL_RATING)

        # NBA games always have a winner (no draws) -- overtime resolves ties.
        actual_home = 1.0 if g["home_score"] > g["away_score"] else 0.0

        expected_home = expected_score(r_home, r_away, HOME_ADVANTAGE)

        new_r_home = r_home + K * (actual_home - expected_home)
        new_r_away = r_away + K * ((1 - actual_home) - (1 - expected_home))

        rows.append({"team": home, "date": g["date"], "game_id": g["game_id"],
                     "rating_before": r_home, "rating_after": new_r_home})
        rows.append({"team": away, "date": g["date"], "game_id": g["game_id"],
                     "rating_before": r_away, "rating_after": new_r_away})

        ratings[home] = new_r_home
        ratings[away] = new_r_away

    out = pd.DataFrame(rows)
    out.to_parquet(OUT_PATH)
    log.info("wrote %d team-game ratings -> %s", len(out), OUT_PATH)

    # --- sanity checks ---
    log.info("\n=== rating distribution (all-time final rating per team) ===")
    all_final = out.sort_values("date").groupby("team").tail(1)
    log.info("mean=%.1f  std=%.1f  min=%.1f  median=%.1f  max=%.1f",
             all_final["rating_after"].mean(), all_final["rating_after"].std(),
             all_final["rating_after"].min(), all_final["rating_after"].median(),
             all_final["rating_after"].max())

    log.info("\n=== per-season top-5 / bottom-5 (rating at last game of season) ===")
    out2 = out.merge(games[["game_id", "season"]], on="game_id")
    for season, g in out2.groupby("season"):
        last = g.sort_values("date").groupby("team").tail(1).sort_values("rating_after", ascending=False)
        log.info("--- %s ---", season)
        log.info("TOP5:\n%s", last.head(5)[["team", "rating_after"]].to_string(index=False))
        log.info("BOTTOM5:\n%s", last.tail(5)[["team", "rating_after"]].to_string(index=False))


if __name__ == "__main__":
    main()
