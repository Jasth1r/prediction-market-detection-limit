"""W4 Phase 7 — apply the trained WP model to all 60 playoff games at EVERY
PBP event (not just scoring events), producing a per-event p_home_win series
for W5's second-level market alignment.

Elo for the playoff games (design decision #4): the 60 games are the 2025-26
playoffs, which are NOT in the Elo series (built from 2020-21..2024-25). So a
game_id join misses all 60. Instead each team's pre-playoff prior is taken as
its most recent rating_after in the series = its end-of-2024-25 rating. This
is STALE by the entire 2025-26 regular season (never scraped -- the training
corpus stops at 2024-25). It is the best available prior; documented as a
known limitation, not silently patched. All 16 playoff teams are present in
the series, so no game is dropped for missing Elo.
"""
import json
import logging
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MODELS = Path("data/models")
PBP_DIR = Path("data/espn")
FINALS_CLOSEOUT_GID = "401859967"  # sa (home) vs ny 2026-06-13, last Finals game played (series ended 5 games; no literal G7). game_id is a string (ESPN event id).

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("apply")


def main():
    model = joblib.load(MODELS / "nba_wp_model.pkl")
    pbp = pd.read_parquet(PBP_DIR / "playoff_pbp.parquet")
    elo = pd.read_parquet(MODELS / "nba_elo_series.parquet")

    # team -> latest rating_after (end of 2024-25), the pre-playoff prior.
    latest = elo.sort_values("date").groupby("team").tail(1).set_index("team")["rating_after"].to_dict()

    n_total = len(pbp)
    pbp = pbp.dropna(subset=["seconds_remaining"]).copy()
    n_dropped = n_total - len(pbp)
    log.info("playoff events: %d total, dropped %d (%.1f%%) with null seconds_remaining, %d usable",
             n_total, n_dropped, n_dropped / n_total * 100, len(pbp))

    pbp["score_diff"] = pbp["home_score"] - pbp["away_score"]
    pbp["elo_diff"] = pbp.apply(
        lambda r: latest.get(r["home_team"], 1500.0) - latest.get(r["away_team"], 1500.0), axis=1
    )
    pbp["home"] = 1

    pbp["p_home_win_model"] = model.predict_proba(pbp[FEATURES])[:, 1]

    # sequence_number is a string ESPN id; sort by its integer value so the
    # per-event series is in true play order for W5's time alignment.
    pbp["seq_int"] = pd.to_numeric(pbp["sequence_number"], errors="coerce")
    pbp = pbp.sort_values(["game_id", "seq_int"]).reset_index(drop=True)

    out_cols = ["game_id", "sequence_number", "seq_int", "wallclock_utc", "period", "home_team", "away_team",
                "home_score", "away_score", "score_diff", "seconds_remaining", "elo_diff", "home",
                "p_home_win_model"]
    out = pbp[out_cols].reset_index(drop=True)
    out.to_parquet(MODELS / "playoff_model_predictions.parquet", index=False)
    log.info("wrote playoff_model_predictions.parquet: %d rows, %d games", len(out), out["game_id"].nunique())

    # --- sanity: coverage ---
    assert out["game_id"].nunique() == 60, f"expected 60 games, got {out['game_id'].nunique()}"
    log.info("coverage check: all 60 games present")
    per_game = out.groupby("game_id").size()
    log.info("events/game: median=%.0f min=%d max=%d", per_game.median(), per_game.min(), per_game.max())
    log.info("p_home_win range: [%.4f, %.4f], mean=%.4f",
             out["p_home_win_model"].min(), out["p_home_win_model"].max(), out["p_home_win_model"].mean())

    # --- sanity: Finals closeout game plot ---
    g = out[out["game_id"] == FINALS_CLOSEOUT_GID].sort_values("seq_int").copy()
    g["t"] = pd.to_datetime(g["wallclock_utc"])
    home_ab, away_ab = g["home_team"].iloc[0], g["away_team"].iloc[0]
    # "last row by seq_int" is unreliable: ESPN's raw feed occasionally has a
    # stray out-of-order event appended after the true close of the game
    # (seen in >=2 games this session). The "End Game" marker is authoritative.
    end_game_row = pbp[(pbp["game_id"] == FINALS_CLOSEOUT_GID) & (pbp["event_type_text"] == "End Game")]
    if len(end_game_row):
        final_home = end_game_row["home_score"].iloc[0]
        final_away = end_game_row["away_score"].iloc[0]
    else:
        final_home, final_away = g["home_score"].iloc[-1], g["away_score"].iloc[-1]
    log.info("\nFinals closeout %s: %s %d - %d %s (home_win=%s)",
             FINALS_CLOSEOUT_GID, home_ab, final_home, final_away, away_ab, final_home > final_away)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True, height_ratios=[3, 1])
    ax1.plot(g["t"], g["p_home_win_model"], color="#2563eb", linewidth=1.2)
    ax1.axhline(0.5, color="#888", linestyle="--", linewidth=0.8)
    ax1.set_ylabel(f"P({home_ab.upper()} win)")
    ax1.set_ylim(0, 1)
    ax1.set_title(f"WP model — Finals closeout {away_ab.upper()}@{home_ab.upper()} 2026-06-13 "
                  f"(final {home_ab.upper()} {final_home}-{final_away} {away_ab.upper()})")
    ax1.grid(alpha=0.3)
    ax2.plot(g["t"], g["score_diff"], color="#dc2626", linewidth=1.0)
    ax2.axhline(0, color="#888", linestyle="--", linewidth=0.8)
    ax2.set_ylabel(f"score diff\n({home_ab.upper()}-{away_ab.upper()})")
    ax2.set_xlabel("wallclock (UTC)")
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(MODELS / "finals_g7_model_p.png", dpi=150)
    log.info("wrote finals_g7_model_p.png")

    # persist the apply-stage facts for the change-report
    apply_meta = {
        "playoff_events_total": int(n_total),
        "playoff_events_dropped_null_seconds": int(n_dropped),
        "playoff_events_usable": int(len(out)),
        "games_covered": int(out["game_id"].nunique()),
        "elo_source": "team latest rating_after (end of 2024-25) — stale by 2025-26 regular season",
        "playoff_games_in_elo_series_by_gameid": 0,
        "finals_closeout_game_id": FINALS_CLOSEOUT_GID,
        "finals_note": "SAS-NYK Finals ended in 5 games; no literal G7 (06-16/06-19 unplayed), used closeout game 06-13",
    }
    with open(MODELS / "apply_meta.json", "w") as f:
        json.dump(apply_meta, f, indent=2)
    log.info("DONE")


if __name__ == "__main__":
    main()
