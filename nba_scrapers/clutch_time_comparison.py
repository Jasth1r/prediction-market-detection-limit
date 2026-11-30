"""Phase 7 — clutch-time stratified Brier comparison: old (pre-clockfix)
model+data vs new (clock-fixed) model+data, on each panel's own 2024-25 test
split. This is the core empirical evidence for the clock-parse fix's impact
on H3 (reaction-speed / clutch-time analysis).

Bin [0, 60) is the whole point: under the old parser, every sub-60s event
had seconds_remaining=None and was dropped before scoring-event sampling
even ran -- the old panel has essentially zero rows there by construction,
not just "few". That's not a bug in this comparison; it's the finding.
"""
import json
import logging
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import brier_score_loss

FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MODELS = Path("data/models")
PBP_DIR = Path("data/espn")
TEST_SEASON = "2024-25"
BINS = [(0, 60), (60, 300), (300, 900), (900, 2880)]

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("clutch")


def season_map(suffix=""):
    maps = []
    for s in ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25"]:
        path = PBP_DIR / f"historical_pbp_{s}{suffix}.parquet"
        df = pd.read_parquet(path, columns=["game_id", "season"])
        maps.append(df.drop_duplicates("game_id"))
    return pd.concat(maps, ignore_index=True)


def main():
    old_model = joblib.load(MODELS / "nba_wp_model.pre_clockfix.pkl")
    new_model = joblib.load(MODELS / "nba_wp_model.pkl")

    old_panel = pd.read_parquet(MODELS / "training_panel.pre_clockfix.parquet").merge(
        season_map(suffix=".pre_clockfix"), on="game_id", how="left"
    )
    new_panel = pd.read_parquet(MODELS / "training_panel.parquet").merge(
        season_map(), on="game_id", how="left"
    )

    old_test = old_panel[old_panel["season"] == TEST_SEASON]
    new_test = new_panel[new_panel["season"] == TEST_SEASON]
    log.info("OLD test (pre-clockfix, %s): %d rows, %d games", TEST_SEASON, len(old_test), old_test["game_id"].nunique())
    log.info("NEW test (clock-fixed, %s):  %d rows, %d games", TEST_SEASON, len(new_test), new_test["game_id"].nunique())
    log.info("OLD test seconds_remaining min: %.1f (expect ~60, i.e. NO sub-60s rows exist)", old_test["seconds_remaining"].min())
    log.info("NEW test seconds_remaining min: %.1f (expect 0)", new_test["seconds_remaining"].min())

    results = []
    log.info("\n%-12s %10s %10s %12s %12s %10s", "bin(s)", "n_old", "n_new", "brier_old", "brier_new", "delta")
    for lo, hi in BINS:
        old_bin = old_test[(old_test["seconds_remaining"] >= lo) & (old_test["seconds_remaining"] < hi)]
        new_bin = new_test[(new_test["seconds_remaining"] >= lo) & (new_test["seconds_remaining"] < hi)]

        brier_old = None
        if len(old_bin) >= 30:  # lower bar than the task's >100 so we can report the near-empty [0,60) bin honestly
            p_old = old_model.predict_proba(old_bin[FEATURES])[:, 1]
            brier_old = brier_score_loss(old_bin["y"], p_old)

        brier_new = None
        if len(new_bin) >= 30:
            p_new = new_model.predict_proba(new_bin[FEATURES])[:, 1]
            brier_new = brier_score_loss(new_bin["y"], p_new)

        delta = (brier_new - brier_old) if (brier_old is not None and brier_new is not None) else None
        log.info("[%4d,%4d) %10d %10d %12s %12s %10s",
                  lo, hi, len(old_bin), len(new_bin),
                  f"{brier_old:.4f}" if brier_old is not None else "n/a (n<30)",
                  f"{brier_new:.4f}" if brier_new is not None else "n/a (n<30)",
                  f"{delta:+.4f}" if delta is not None else "n/a")
        results.append({
            "bin_lo": lo, "bin_hi": hi,
            "n_old": int(len(old_bin)), "n_new": int(len(new_bin)),
            "brier_old": brier_old, "brier_new": brier_new,
            "delta": delta,
        })

    # bonus: old MODEL evaluated on the NEW (complete, correct) test data --
    # isolates "does training WITHOUT clutch data hurt clutch predictions"
    # holding the evaluation set (ground truth) constant.
    log.info("\n=== bonus: old model evaluated on NEW test data (same eval set as new model) ===")
    log.info("%-12s %10s %14s %14s %10s", "bin(s)", "n", "brier_oldmodel", "brier_newmodel", "delta")
    bonus = []
    for lo, hi in BINS:
        new_bin = new_test[(new_test["seconds_remaining"] >= lo) & (new_test["seconds_remaining"] < hi)]
        if len(new_bin) < 30:
            continue
        p_oldmodel_on_new = old_model.predict_proba(new_bin[FEATURES])[:, 1]
        p_newmodel_on_new = new_model.predict_proba(new_bin[FEATURES])[:, 1]
        b_old = brier_score_loss(new_bin["y"], p_oldmodel_on_new)
        b_new = brier_score_loss(new_bin["y"], p_newmodel_on_new)
        log.info("[%4d,%4d) %10d %14.4f %14.4f %+10.4f", lo, hi, len(new_bin), b_old, b_new, b_new - b_old)
        bonus.append({"bin_lo": lo, "bin_hi": hi, "n": int(len(new_bin)),
                       "brier_oldmodel_on_newdata": b_old, "brier_newmodel_on_newdata": b_new})

    with open(MODELS / "clutch_time_comparison.json", "w") as f:
        json.dump({"same_panel_comparison": results, "cross_eval_bonus": bonus}, f, indent=2)
    log.info("\nwrote clutch_time_comparison.json")
    log.info("DONE")


if __name__ == "__main__":
    main()
