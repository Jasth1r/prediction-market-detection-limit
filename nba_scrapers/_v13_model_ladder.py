# -*- coding: utf-8 -*-
"""A ladder of benchmark models against the market, on the complete playoff sample.

Exploratory, not preregistered: the locked comparison is the market against v1 (and v2 as its
one-term counterfactual). This script asks what the same comparison returns when the benchmark
is a different model class, holding everything else fixed - the same training seasons (2020-21
to 2023-24), the same held-out test season (2024-25), the same playoff ticks, the same
series-level wild cluster bootstrap-t and the same MDE formula.

Rungs
  elo        pre-game only: logit on the Elo differential (no in-game information)
  premkt     pre-game only: the market's own last price before the first in-play tick, held fixed
  nogame     score and clock, no Elo
  v1         the locked model, read from the tick file (not refitted)
  v2         v1 + score x seconds remaining, read from its pickle (not refitted)
  stern      lead / sqrt(seconds remaining) and Elo: the lead term of the Brownian-motion closed
             form in Section 4.1 of the paper, with Elo entering as in v1
  stern2     the complete closed form: lead / sqrt(t) and Elo x sqrt(t / 2880), so that pre-game
             strength fades as the game runs out (seconds remaining are floored at 1)
  gbm        gradient-boosted trees on the three raw features (a flexible, form-free benchmark)

Validation gate: refitting v1's three features with this script's own fitting routine must
reproduce the locked v1 probabilities on the playoff ticks (max abs difference < 1e-6).

Usage (repo root):
  poly_data/.venv/bin/python nba_scrapers/_v13_model_ladder.py --tree data/w5_v1full
Writes <tree>/v13_model_ladder.json.
"""
import argparse, contextlib, io, json, sys, warnings
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _w8_h234 as W

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data/models"
B = 9999


def feats(d):
    X = d[["score_diff", "seconds_remaining", "elo_diff"]].astype(float).copy()
    X["lead_over_sqrt_t"] = X["score_diff"] / np.sqrt(X["seconds_remaining"].clip(lower=1.0))
    X["elo_x_sqrt_t"] = X["elo_diff"] * np.sqrt(X["seconds_remaining"].clip(lower=1.0) / 2880.0)
    return X


def logit(cols, Xtr, ytr):
    # same estimator settings as nba_scrapers/train_wp_model.py, so the rungs differ only in their features
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)).fit(Xtr[cols], ytr)


def v2_cols(d):
    X = d[["score_diff", "seconds_remaining", "elo_diff"]].astype(float).copy()
    X["home"] = 1
    X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
    return X


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1full")
    a = ap.parse_args()
    tree = ROOT / a.tree

    panel = pd.read_parquet(MODELS / "training_panel.parquet")
    panel["game_id"] = panel["game_id"].astype(str)
    test_ids = set(pd.read_parquet(ROOT / "data/espn/historical_pbp_2024-25.parquet", columns=["game_id"])["game_id"].astype(str))
    tr, te = panel[~panel["game_id"].isin(test_ids)], panel[panel["game_id"].isin(test_ids)]
    split = json.loads((MODELS / "validation_metrics.json").read_text())["split"]
    assert (tr["game_id"].nunique(), te["game_id"].nunique(), len(tr), len(te)) == (split["train_games"], split["test_games"], split["train_rows"], split["test_rows"])

    ip = pd.read_parquet(tree / "inplay_subset.parquet")
    pg = pd.read_parquet(tree / "playoff_games.parquet")
    ser = ip["game_id"].map(dict(zip(pg["game_id"], pg["market_slug"].map(W.series_key)))).to_numpy()
    y, yte, ytr = ip["home_wins_final"].to_numpy(float), te["y"].to_numpy(float), tr["y"].to_numpy()
    Xtr, Xte, Xip = feats(tr), feats(te), feats(ip)

    m1 = joblib.load(MODELS / "nba_wp_model.pkl")
    m2 = joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")
    c2 = getattr(m2, "feature_names_in_", None)
    if c2 is None:
        c2 = m2.steps[0][1].feature_names_in_
    v1c = ["score_diff", "seconds_remaining", "elo_diff", "home"]
    p1_te = m1.predict_proba(v2_cols(te)[v1c])[:, 1]

    # ---- gate: this script's fitting routine reproduces the locked v1
    refit = logit(["score_diff", "seconds_remaining", "elo_diff"], Xtr, ytr)
    d_ip = float(np.abs(refit.predict_proba(Xip[["score_diff", "seconds_remaining", "elo_diff"]])[:, 1] - ip["model_p"].to_numpy()).max())
    d_te = float(np.abs(refit.predict_proba(Xte[["score_diff", "seconds_remaining", "elo_diff"]])[:, 1] - p1_te).max())
    print(f"gate: refit of v1 vs locked v1, max |dp| playoff {d_ip:.2e}, test season {d_te:.2e} -> {'PASS' if max(d_ip, d_te) < 1e-6 else 'FAIL'}")
    if max(d_ip, d_te) >= 1e-6:
        sys.exit("validation gate failed: the fitting routine does not reproduce v1")

    rungs = []                                                  # (key, label, features, playoff p, test-season p)
    m = logit(["elo_diff"], Xtr, ytr)
    rungs.append(("elo", "Pre-game Elo only", "Elo differential", m.predict_proba(Xip[["elo_diff"]])[:, 1], m.predict_proba(Xte[["elo_diff"]])[:, 1]))
    c = ["score_diff", "seconds_remaining"]; m = logit(c, Xtr, ytr)
    joint = pd.read_parquet(tree / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    first = ip.groupby("game_id")["timestamp"].min()
    pre = joint[joint["timestamp_utc"] < joint["game_id"].map(first)].sort_values("timestamp_utc").groupby("game_id")["market_p"].last()
    assert pre.index.nunique() == ip["game_id"].nunique()
    rungs.append(("premkt", "Pre-game market price, frozen", "last price before tip-off", ip["game_id"].map(pre).to_numpy(), None))
    rungs.append(("nogame", "Score and clock, no Elo", "lead, seconds remaining", m.predict_proba(Xip[c])[:, 1], m.predict_proba(Xte[c])[:, 1]))
    rungs.append(("v1", "v1 (locked)", "lead, seconds remaining, Elo", ip["model_p"].to_numpy(), p1_te))
    rungs.append(("v2", "v2 (v1 + lead × seconds)", "v1 + one interaction", m2.predict_proba(v2_cols(ip)[list(c2)])[:, 1], m2.predict_proba(v2_cols(te)[list(c2)])[:, 1]))
    c = ["lead_over_sqrt_t", "elo_diff"]; m = logit(c, Xtr, ytr)
    stern_coef = dict(zip(c, (m.steps[1][1].coef_[0] / m.steps[0][1].scale_).tolist()))
    rungs.append(("stern", "Closed-form shape: lead/√t, Elo", "lead/√(seconds remaining), Elo", m.predict_proba(Xip[c])[:, 1], m.predict_proba(Xte[c])[:, 1]))
    c = ["lead_over_sqrt_t", "elo_x_sqrt_t"]; m = logit(c, Xtr, ytr)
    rungs.append(("stern2", "Closed form: lead/√t, Elo·√t", "lead/√t, Elo × √(t/2880)", m.predict_proba(Xip[c])[:, 1], m.predict_proba(Xte[c])[:, 1]))
    c = ["score_diff", "seconds_remaining", "elo_diff"]
    m = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=31, random_state=0).fit(Xtr[c], ytr)
    rungs.append(("gbm", "Gradient-boosted trees", "lead, seconds remaining, Elo (no form imposed)", m.predict_proba(Xip[c])[:, 1], m.predict_proba(Xte[c])[:, 1]))

    bm = (ip["market_p"].to_numpy() - y) ** 2
    # tick-level flat bootstrap, the same resamples for every rung
    D = np.vstack([(p_ip - y) ** 2 - bm for _, _, _, p_ip, _ in rungs])
    rng, n, bs = np.random.default_rng(42), len(y), np.empty((B, len(rungs)))
    for b_ in range(B):
        bs[b_] = D @ np.bincount(rng.integers(0, n, n), minlength=n) / n
    tick_ci = np.percentile(bs, [2.5, 97.5], axis=0).T
    gap1 = float(((ip["model_p"].to_numpy() - y) ** 2 - bm).mean())
    out = {"tree": a.tree, "B": B, "ticks": int(len(ip)), "market_brier": float(bm.mean()), "base_rate_brier": float(y.mean() * (1 - y.mean())), "gate_max_abs_dp": max(d_ip, d_te),
           "gbm_settings": "HistGradientBoostingClassifier(max_iter=300, learning_rate=0.08, max_leaf_nodes=31), untuned",
           "train": {"games": int(tr["game_id"].nunique()), "rows": int(len(tr))}, "test": {"games": int(te["game_id"].nunique()), "rows": int(len(te))},
           "stern_coefficients_original_scale": stern_coef, "rungs": []}
    print(f"\n{'model':34s} {'test Brier':>10s} {'playoff':>8s} {'- market':>9s} {'series CI':>22s} {'p (Rad/Webb)':>15s} {'eff/MDE':>8s} {'gap removed':>12s}")
    for i_, (key, lab, ft, p_ip, p_te) in enumerate(rungs):
        b = (p_ip - y) ** 2
        with contextlib.redirect_stdout(io.StringIO()):
            r = W.cluster_infer(b - bm, ser, B, 42, key)
        row = {"key": key, "label": lab, "features": ft, "brier_test": None if p_te is None else float(((p_te - yte) ** 2).mean()), "brier_playoff": float(b.mean()),
               "advantage": r["effect"], "tick_ci95": tick_ci[i_].tolist(), "ci95": r["ci95"], "p_rad": r["p_rad"], "p_webb": r["p_webb"], "MDE80": r["MDE80"],
               "effect_over_mde": r["effect_over_mde"], "share_of_v1_gap_removed": float(1 - r["effect"] / gap1)}
        out["rungs"].append(row)
        print(f"{lab:34s} {row['brier_test'] or float('nan'):10.5f} {row['brier_playoff']:8.5f} {r['effect']:+9.5f} tick[{tick_ci[i_][0]:+.5f},{tick_ci[i_][1]:+.5f}] [{r['ci95'][0]:+.5f},{r['ci95'][1]:+.5f}] "
              f"{r['p_rad']:7.4f}/{r['p_webb']:.4f} {r['effect_over_mde']:+7.2f}x {100 * row['share_of_v1_gap_removed']:11.1f}%")
    (tree / "v13_model_ladder.json").write_text(json.dumps(out, indent=1))
    print("\nwrote", tree / "v13_model_ladder.json")
