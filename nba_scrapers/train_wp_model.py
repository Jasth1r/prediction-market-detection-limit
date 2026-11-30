"""W4 Phases 2-6 — train in-play WP logistic, temporal validation, calibration,
scenario sanity. Saves model + metrics + calibration plot.

Design decisions (see change-report):
- Temporal split (train 2020-21..2023-24, test 2024-25), NOT random: the RQ is
  about forecasting *future* games, and a random split would leak snapshots from
  the same game across train/test (807K rows but only 6,387 games -- ~126
  correlated rows per game). By-season split mirrors real deployment.
- No feature interactions in v1 (simple, reproducible). A linear model cannot
  express "a lead matters more late in the game" (that needs score_diff x
  seconds_remaining) -- deferred to v2 robustness.
"""
import json
import logging
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MODELS = Path("data/models")
PBP_DIR = Path("data/espn")
SEASONS = ["2020-21", "2021-22", "2022-23", "2023-24", "2024-25"]
TEST_SEASON = "2024-25"

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("wp")


def season_map() -> pd.DataFrame:
    maps = []
    for s in SEASONS:
        df = pd.read_parquet(PBP_DIR / f"historical_pbp_{s}.parquet", columns=["game_id", "season"])
        maps.append(df.drop_duplicates("game_id"))
    return pd.concat(maps, ignore_index=True)


def main():
    panel = pd.read_parquet(MODELS / "training_panel.parquet")
    panel = panel.merge(season_map(), on="game_id", how="left")
    assert panel["season"].isna().sum() == 0, "some games have no season"

    train = panel[panel["season"] != TEST_SEASON]
    test = panel[panel["season"] == TEST_SEASON]
    X_train, y_train = train[FEATURES], train["y"].to_numpy()
    X_test, y_test = test[FEATURES], test["y"].to_numpy()
    log.info("TRAIN %d rows / %d games, y=%.4f", len(train), train["game_id"].nunique(), y_train.mean())
    log.info("TEST  %d rows / %d games, y=%.4f", len(test), test["game_id"].nunique(), y_test.mean())

    # --- Phase 3: train ---
    model = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(max_iter=1000, random_state=42)),
    ])
    model.fit(X_train, y_train)

    scaler = model.named_steps["scaler"]
    lr = model.named_steps["lr"]
    # Recover per-unit (original-scale) coefficients: coef_scaled / scale_.
    coef_orig = lr.coef_[0] / scaler.scale_
    log.info("\n=== original-scale coefficients (log-odds per unit) ===")
    for f, c_std, c_orig, sc in zip(FEATURES, lr.coef_[0], coef_orig, scaler.scale_):
        log.info("  %-18s scaled=%+.4f  orig=%+.6f  (scale_=%.4f)", f, c_std, c_orig, sc)
    log.info("  intercept (scaled space): %+.4f", lr.intercept_[0])

    # --- Phase 4: test metrics + baselines ---
    p_test = model.predict_proba(X_test)[:, 1]
    p_train = model.predict_proba(X_train)[:, 1]
    brier_model = brier_score_loss(y_test, p_test)
    brier_train = brier_score_loss(y_train, p_train)
    brier_naive = brier_score_loss(y_test, np.full(len(y_test), 0.5))
    brier_home = brier_score_loss(y_test, np.full(len(y_test), y_train.mean()))
    ll_model = log_loss(y_test, p_test)
    ll_naive = log_loss(y_test, np.full(len(y_test), 0.5))
    log.info("\n=== test-set metrics ===")
    log.info("  Brier model (test):  %.5f", brier_model)
    log.info("  Brier model (train): %.5f", brier_train)
    log.info("  Brier home-rate:     %.5f  (const p=%.4f)", brier_home, y_train.mean())
    log.info("  Brier naive 0.5:     %.5f", brier_naive)
    log.info("  LogLoss model:       %.5f", ll_model)
    log.info("  LogLoss naive 0.5:   %.5f", ll_naive)
    log.info("  ordering brier_model<brier_home<brier_naive: %s",
             brier_model < brier_home < brier_naive)

    # --- Phase 5: calibration ---
    frac_pos, mean_pred = calibration_curve(y_test, p_test, n_bins=10, strategy="quantile")
    max_dev = float(np.max(np.abs(frac_pos - mean_pred)))
    log.info("\n=== calibration (quantile, 10 bins) ===")
    log.info("  max deviation from diagonal: %.4f", max_dev)
    fig, ax = plt.subplots(figsize=(6, 6))
    ax.plot([0, 1], [0, 1], "--", color="#888", label="perfect")
    ax.plot(mean_pred, frac_pos, "o-", color="#2563eb", label="model")
    ax.set_xlabel("mean predicted P(home win)")
    ax.set_ylabel("observed fraction home win")
    ax.set_title(f"Calibration — test 2024-25\nmax dev {max_dev:.3f}")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(MODELS / "calibration_plot.png", dpi=150)
    log.info("  wrote calibration_plot.png")

    # --- Phase 6: scenario sanity ---
    scenarios = pd.DataFrame([
        {"score_diff": 0,   "seconds_remaining": 2880, "elo_diff": 0,   "home": 1, "expect": "~0.55 baseline"},
        {"score_diff": 20,  "seconds_remaining": 120,  "elo_diff": 0,   "home": 1, "expect": ">0.95"},
        {"score_diff": -20, "seconds_remaining": 120,  "elo_diff": 0,   "home": 1, "expect": "<0.05"},
        {"score_diff": 0,   "seconds_remaining": 300,  "elo_diff": 150, "home": 1, "expect": ">0.65"},
        {"score_diff": 5,   "seconds_remaining": 30,   "elo_diff": 0,   "home": 1, "expect": ">0.75"},
    ])
    scenarios["p_home_win"] = model.predict_proba(scenarios[FEATURES])[:, 1]
    log.info("\n=== scenario sanity ===")
    for _, r in scenarios.iterrows():
        log.info("  sd=%+3d sec=%4d elo=%+4d -> p=%.4f  (expect %s)",
                 r["score_diff"], r["seconds_remaining"], r["elo_diff"], r["p_home_win"], r["expect"])

    # --- save artifacts ---
    joblib.dump(model, MODELS / "nba_wp_model.pkl")
    metrics = {
        "features": FEATURES,
        "split": {"train_seasons": ["2020-21", "2021-22", "2022-23", "2023-24"],
                   "test_season": TEST_SEASON,
                   "train_rows": int(len(train)), "test_rows": int(len(test)),
                   "train_games": int(train["game_id"].nunique()), "test_games": int(test["game_id"].nunique())},
        "coefficients_original_scale": {f: float(c) for f, c in zip(FEATURES, coef_orig)},
        "coefficients_scaled": {f: float(c) for f, c in zip(FEATURES, lr.coef_[0])},
        "intercept_scaled": float(lr.intercept_[0]),
        "brier_model_test": float(brier_model),
        "brier_model_train": float(brier_train),
        "brier_home_rate": float(brier_home),
        "brier_naive_0.5": float(brier_naive),
        "logloss_model_test": float(ll_model),
        "logloss_naive_0.5": float(ll_naive),
        "home_rate_train": float(y_train.mean()),
        "calibration_max_dev": max_dev,
        "scenarios": scenarios.to_dict(orient="records"),
    }
    with open(MODELS / "validation_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    log.info("\nwrote nba_wp_model.pkl + validation_metrics.json")
    log.info("DONE")


if __name__ == "__main__":
    main()
