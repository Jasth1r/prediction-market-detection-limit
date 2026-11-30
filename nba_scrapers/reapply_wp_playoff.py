"""Stale-Elo fix, Phase 3 — re-apply the already-trained nba_wp_model.pkl to
the 60 playoff games using the fresh 6-season Elo (which now includes the
2025-26 regular season each playoff team actually played before the
playoffs, instead of a rating frozen at the end of 2024-25).

Does NOT retrain. Only elo_diff changes; score_diff, seconds_remaining, home
are read unchanged from the existing (now-backed-up) predictions file.
"""
import logging
from pathlib import Path

import joblib
import pandas as pd

FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MODELS = Path("data/models")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("reapply")


def main():
    model = joblib.load(MODELS / "nba_wp_model.pkl")
    elo = pd.read_parquet(MODELS / "nba_elo_series.parquet")
    old = pd.read_parquet(MODELS / "playoff_model_predictions.stale.parquet")

    # Each team's latest rating_after -- now that 2025-26 is the last season
    # in the series, this is each team's end-of-2025-26-regular-season
    # rating, i.e. its actual pre-playoff prior.
    latest = elo.sort_values("date").groupby("team").tail(1).set_index("team")["rating_after"].to_dict()

    playoff_teams = set(old["home_team"]) | set(old["away_team"])
    missing = playoff_teams - set(latest.keys())
    if missing:
        raise RuntimeError(f"STOP: teams missing a 2025-26 Elo rating: {missing} — Phase 1 scrape has a gap")
    log.info("all %d playoff teams have a fresh 2025-26 Elo rating: OK", len(playoff_teams))

    new = old.copy()
    new["elo_diff_old"] = old["elo_diff"]
    new["elo_diff"] = new.apply(lambda r: latest[r["home_team"]] - latest[r["away_team"]], axis=1)
    new["p_home_win_model_old"] = old["p_home_win_model"]
    new["p_home_win_model"] = model.predict_proba(new[FEATURES])[:, 1]

    log.info("elo_diff changed for %d/%d rows (unchanged where team pair's rating delta is 0, rare)",
             (new["elo_diff"] != new["elo_diff_old"]).sum(), len(new))

    out_cols = ["game_id", "sequence_number", "seq_int", "wallclock_utc", "period", "home_team", "away_team",
                "home_score", "away_score", "score_diff", "seconds_remaining", "elo_diff", "home",
                "p_home_win_model"]
    new[out_cols].to_parquet(MODELS / "playoff_model_predictions.parquet", index=False)
    log.info("wrote playoff_model_predictions.parquet (v2, fresh 6-season Elo)")

    # keep the comparison columns around for Phase 4 (not part of the delivered schema)
    new.to_parquet(MODELS / "_reapply_comparison_raw.parquet", index=False)
    log.info("DONE")


if __name__ == "__main__":
    main()
