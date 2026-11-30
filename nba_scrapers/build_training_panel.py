"""W4 prep, Phase 3 — build the in-play WP training panel from 5 seasons of
historical PBP, sampled at every scoring event (score jump vs. previous row
within the same game) rather than uniform time steps.

Memory strategy: one season's full PBP parquet loaded at a time, reduced to
scoring-event snapshots immediately, written to an intermediate per-season
parquet, then freed before the next season loads. Final step concatenates
the 5 small intermediate files (each ~a few hundred K rows, not millions).

Features per snapshot row:
    score_diff        = home_score - away_score at that instant
    seconds_remaining  = as computed in W2 (regulation: quarters-left*720 +
                          clock; OT: just that OT period's own clock, never
                          negative -- see change-report for why this
                          convention was kept rather than switched to
                          negative-for-OT)
    elo_diff           = home pre-game rating_before - away pre-game
                          rating_before (constant across all snapshots of
                          one game -- Elo updates once per game, not per
                          event)
    home               = 1 (constant; kept as a column so W4 code can treat
                          it uniformly even though every row is a home-team
                          snapshot by construction)
Target:
    y = home_wins_final (already computed in W2, 1/0, constant per game)

Excludes the 8 exhibition games (All-Star / draft-team / celebrity games)
found and filtered in compute_elo_nba.py -- same REAL_TEAMS whitelist reused
here so the panel and the Elo series stay consistent with each other.
"""
import logging
from pathlib import Path

import pandas as pd

SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25"]
PBP_DIR = Path("data/espn")
ELO_PATH = Path("data/models/nba_elo_series.parquet")
INTERMEDIATE_DIR = Path("data/models/_panel_by_season")
OUT_PATH = Path("data/models/training_panel.parquet")

REAL_TEAMS = {
    "atl", "bos", "bkn", "cha", "chi", "cle", "dal", "den", "det", "gs",
    "hou", "ind", "lac", "lal", "mem", "mia", "mil", "min", "no", "ny",
    "okc", "orl", "phi", "phx", "por", "sac", "sa", "tor", "utah", "wsh",
}

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("panel")


def load_elo_lookup() -> pd.DataFrame:
    """(game_id, team) -> pre-game rating_before, as a small DataFrame for
    vectorized merges (row-wise dict lookups over hundreds of thousands of
    snapshot rows would be far slower). Tiny (12,774 rows), loaded once."""
    return pd.read_parquet(ELO_PATH, columns=["game_id", "team", "rating_before"])


def scoring_event_snapshots(pbp: pd.DataFrame) -> pd.DataFrame:
    """Within each game (sorted by sequence_number), keep only rows where
    home_score or away_score increased vs. the immediately preceding row."""
    pbp = pbp.sort_values(["game_id", "sequence_number"]).reset_index(drop=True)
    prev_home = pbp.groupby("game_id")["home_score"].shift(1)
    prev_away = pbp.groupby("game_id")["away_score"].shift(1)
    is_scoring = (pbp["home_score"] > prev_home.fillna(-1)) | (pbp["away_score"] > prev_away.fillna(-1))
    # first row of each game (no previous score) is not a "jump" -- exclude it,
    # it's the opening tip (score 0-0) and carries no informational content.
    first_row = pbp.groupby("game_id").cumcount() == 0
    return pbp[is_scoring & ~first_row].copy()


def process_season(season: str, elo_lookup: pd.DataFrame) -> Path:
    out_path = INTERMEDIATE_DIR / f"panel_{season}.parquet"
    pbp = pd.read_parquet(
        PBP_DIR / f"historical_pbp_{season}.parquet",
        columns=["game_id", "home_team", "away_team", "sequence_number",
                 "seconds_remaining", "home_score", "away_score", "home_wins_final"],
    )
    n_rows_before = len(pbp)
    pbp = pbp[pbp["home_team"].isin(REAL_TEAMS) & pbp["away_team"].isin(REAL_TEAMS)]
    pbp = pbp.dropna(subset=["seconds_remaining"])

    snaps = scoring_event_snapshots(pbp)
    del pbp

    snaps["score_diff"] = snaps["home_score"] - snaps["away_score"]

    home_elo = elo_lookup.rename(columns={"team": "home_team", "rating_before": "home_rating_before"})
    away_elo = elo_lookup.rename(columns={"team": "away_team", "rating_before": "away_rating_before"})
    snaps = snaps.merge(home_elo, on=["game_id", "home_team"], how="left")
    snaps = snaps.merge(away_elo, on=["game_id", "away_team"], how="left")
    n_missing_elo = snaps["home_rating_before"].isna().sum() + snaps["away_rating_before"].isna().sum()
    if n_missing_elo:
        log.info("  WARNING: %d rows missing an elo lookup (unexpected -- games should all be in the elo series)", n_missing_elo)
    snaps["elo_diff"] = snaps["home_rating_before"].fillna(1500.0) - snaps["away_rating_before"].fillna(1500.0)
    snaps["home"] = 1
    snaps["y"] = snaps["home_wins_final"].astype(int)

    panel = snaps[["game_id", "score_diff", "seconds_remaining", "elo_diff", "home", "y"]].reset_index(drop=True)
    panel.to_parquet(out_path, index=False)
    log.info("%s: %d raw events -> %d scoring-event snapshots (%d games) -> %s",
             season, n_rows_before, len(panel), panel["game_id"].nunique(), out_path)
    del snaps, panel
    return out_path


def main():
    INTERMEDIATE_DIR.mkdir(parents=True, exist_ok=True)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    elo_lookup = load_elo_lookup()
    log.info("loaded elo lookup: %d (game_id, team) entries", len(elo_lookup))

    season_paths = []
    for season in SEASONS:
        season_paths.append(process_season(season, elo_lookup))

    log.info("\nconcatenating %d season panels...", len(season_paths))
    parts = [pd.read_parquet(p) for p in season_paths]
    full = pd.concat(parts, ignore_index=True)
    del parts
    full.to_parquet(OUT_PATH, index=False)
    log.info("wrote %d total rows, %d games -> %s", len(full), full["game_id"].nunique(), OUT_PATH)

    # --- sanity checks ---
    log.info("\n=== score_diff distribution ===")
    log.info(full["score_diff"].describe().to_string())

    log.info("\n=== seconds_remaining distribution ===")
    log.info(full["seconds_remaining"].describe().to_string())

    log.info("\n=== elo_diff distribution ===")
    log.info(full["elo_diff"].describe().to_string())

    log.info("\n=== y (home_wins) balance ===")
    log.info("y=1 fraction: %.4f (%d / %d)", full["y"].mean(), full["y"].sum(), len(full))


if __name__ == "__main__":
    main()
