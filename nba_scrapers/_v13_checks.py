# -*- coding: utf-8 -*-
"""Three small checks behind statements in the v1.3 manuscript -> <tree>/v13_checks.json.

  game_equal   flat tick-level bootstrap of the GAME-EQUAL estimator (mean of per-game mean
               advantages): does the tick-level interval still exclude zero when games are
               weighted equally? (Section 5.2 / Limitation 5)
  h2_overlap   share of H2's uniformly drawn comparison anchors that fall inside a 60-second
               post-event window, i.e. how event-free the "random" windows are (Limitation 6)
  intercepts   v1 and v2 intercepts on the original feature scale (Appendix Table A2)
  h4_sides     which side the fade rule backs: share of trades that bet against the side priced
               above 0.5, and the mean entry price of the side backed (Section 5.7)
  elo          is the Elo input frozen across a playoff series and symmetric between the teams?

Usage (repo root): poly_data/.venv/bin/python nba_scrapers/_v13_checks.py --tree data/w5_v1full
"""
import argparse, json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _h2_clustered_across_anchors as A

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data/models"
B = 9999

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default="data/w5_v1full"); a = ap.parse_args()
    tree = ROOT / a.tree
    ip = pd.read_parquet(tree / "inplay_subset.parquet")
    y = ip["home_wins_final"].to_numpy(float)
    bm = (ip["market_p"].to_numpy() - y) ** 2
    m2 = joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")
    X = ip[["score_diff", "seconds_remaining", "elo_diff"]].astype(float).copy(); X["home"] = 1; X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
    adv = {"v1": (ip["model_p"].to_numpy() - y) ** 2 - bm, "v2": (m2.predict_proba(X[list(m2.steps[0][1].feature_names_in_)])[:, 1] - y) ** 2 - bm}
    g = pd.factorize(ip["game_id"])[0]; G, n = g.max() + 1, len(g)
    out = {"tree": a.tree, "B": B, "game_equal": {}}
    rng = np.random.default_rng(42)
    boot = {k: np.empty(B) for k in adv}
    for b in range(B):
        w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)          # one flat resample of ticks
        den = np.bincount(g, weights=w, minlength=G)
        for k, v in adv.items():
            boot[k][b] = np.mean(np.bincount(g, weights=w * v, minlength=G) / den)
    for k, v in adv.items():
        est = float(np.mean(np.bincount(g, weights=v, minlength=G) / np.bincount(g, minlength=G)))
        ci = [float(np.percentile(boot[k], 2.5)), float(np.percentile(boot[k], 97.5))]
        out["game_equal"][k] = {"estimate": est, "tick_flat_ci95": ci, "excludes_zero": bool(ci[0] > 0 or ci[1] < 0)}

    games, _ = A.prep(tree)
    inside = tot = 0
    for i in range(200):                                                         # anchors drawn exactly as the H2 test draws them
        r = np.random.default_rng(10_000 + i)
        for gm in games:
            if not gm["draws_random"]:
                continue
            t = r.uniform(gm["lo"], gm["hi"], size=gm["k"]); e = np.sort(gm["ev"])
            j = np.searchsorted(e, t, side="right") - 1                         # last scoring event at or before the anchor
            inside += int(((j >= 0) & (t - e[np.clip(j, 0, None)] < 60)).sum()); tot += len(t)
    ev_per_game = float(np.mean([gm["k"] for gm in games])); span = float(np.mean([gm["hi"] + 60 - gm["lo"] for gm in games]))
    out["h2_overlap"] = {"draws": 200, "share_of_random_anchors_within_60s_after_a_scoring_event": inside / tot,
                         "scoring_events_per_game": ev_per_game, "mean_seconds_between_scoring_events_wallclock": span / ev_per_game}

    out["intercepts"] = {}
    for k, f in (("v1", "nba_wp_model.pkl"), ("v2", "nba_wp_model_v2_interaction.pkl")):
        m = joblib.load(MODELS / f); sc, lr = m.steps[0][1], m.steps[1][1]
        coef = lr.coef_[0] / np.where(sc.scale_ == 0, 1, sc.scale_)
        out["intercepts"][k] = {"intercept_original_scale": float(lr.intercept_[0] - (coef * sc.mean_).sum()),
                                "coefficients_original_scale": dict(zip(map(str, sc.feature_names_in_), coef.tolist()))}
    # ---- H4: which side the fade rule backs (triggers built as in _w8_h234.run_h4)
    import _w8_h234 as W
    W.W5, W.PG = tree, tree / "playoff_games.parquet"
    ip2, ev, _ = W.load_common()
    eps = ip2["abs_diff"].quantile(0.90)
    by = {gid: d.sort_values("timestamp") for gid, d in ip2.groupby("game_id")}
    rows = []
    for gid, ets in zip(ev["game_id"], ev["wallclock_ts"]):
        d = by.get(gid)
        if d is None:
            continue
        w = d[(d["timestamp"] > ets) & (d["timestamp"] < ets + 30) & (d["abs_diff"] > eps)]
        rows += list(zip(w["market_p"], w["diff"]))
    dd = ip2[ip2["abs_diff"] > eps]
    out["h4_sides"] = {}
    for k, (p, df) in (("event", map(np.array, zip(*rows))), ("diff", (dd["market_p"].to_numpy(), dd["diff"].to_numpy()))):
        long_home = df <= 0                                   # market below model -> the rule buys the home side
        backed = np.where(long_home, p, 1 - p)                # entry price of the side the rule backs
        out["h4_sides"][k] = {"n_trades": int(len(p)), "share_against_favourite": float((backed < 0.5).mean()), "mean_price_of_side_backed": float(backed.mean())}

    # ---- Elo input across a playoff series
    mu = pd.read_parquet(tree / "market_universe.parquet")
    pair = mu["market_slug"].map(lambda s_: "-".join(sorted(s_.split("-")[1:3])))
    vals = mu.groupby(pair)["elo_diff"].agg(lambda v: sorted(set(np.round(v, 6))))
    out["elo"] = {"series": int(len(vals)), "frozen_and_symmetric": bool(all(len(v) <= 2 and abs(sum(v)) < 1e-6 or len(v) == 1 for v in vals)),
                  "distinct_values_per_series_max": int(max(len(v) for v in vals))}
    (tree / "v13_checks.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ('h2_overlap', 'h4_sides', 'elo', 'intercepts')}, indent=1)[:1400])
