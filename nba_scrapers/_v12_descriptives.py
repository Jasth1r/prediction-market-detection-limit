# -*- coding: utf-8 -*-
"""Descriptive quantities the v1.2 manuscript needs on the V1-merged sample.

Read-only against data/w5_v1merged/; writes one new file,
data/w5_v1merged/v12_descriptives.json. No bootstrap here: everything is a
deterministic summary of the in-play subset (per-game attribution, concentration,
weighting comparison, sample counts). Clustered inference lives in _w8_reimpl.py.

Validation gate: run with --tag original first; it must reproduce the published
+0.016308, the 49.62% top-2 share and the +0.012725 game-equal mean.
"""
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/w5_v1merged"
MODELS = ROOT / "data/models"
SAMPLES = {
    "original": (ROOT / "data/w5", ROOT / "data/espn/playoff_games.parquet"),
    "v1_merged": (OUT, OUT / "playoff_games.parquet"),
}


def set_tree(rel):
    """Point the corrected-sample block at another tree (e.g. data/w5_v1full, 85 games).
    The block keeps the key "v1_merged" so readers of the JSON work unchanged."""
    global OUT
    OUT = ROOT / rel
    SAMPLES["v1_merged"] = (OUT, OUT / "playoff_games.parquet")


def series_key(slug):
    p = slug.split("-")
    return "-".join(sorted([p[1], p[2]]))


def v2_pred(d):
    m = joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")
    X = d[["score_diff", "seconds_remaining", "elo_diff"]].copy()
    X["home"] = 1
    X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
    cols = getattr(m, "feature_names_in_", None)
    if cols is None:
        cols = getattr(m.steps[0][1], "feature_names_in_", None)
    if cols is not None:
        X = X[list(cols)]
    return m.predict_proba(X)[:, 1]


def run(tag):
    base, pg_path = SAMPLES[tag]
    ip = pd.read_parquet(base / "inplay_subset.parquet")
    pg = pd.read_parquet(pg_path)
    d = ip.merge(pg[["game_id", "market_slug", "date", "home_team", "away_team"]], on="game_id", how="left")
    y = d["home_wins_final"].to_numpy(float)
    d["bm"] = (d["market_p"] - y) ** 2
    d["b1"] = (d["model_p"] - y) ** 2
    d["b2"] = (v2_pred(d) - y) ** 2
    d["a1"] = d["b1"] - d["bm"]
    d["a2"] = d["b2"] - d["bm"]
    d["series"] = d["market_slug"].map(series_key)
    d["wrong_same"] = ((d["market_p"] - 0.5) * (d["model_p"] - 0.5) > 0) & ((d["market_p"] > 0.5) != (y > 0.5))
    N = len(d)

    g = d.groupby("game_id").agg(
        ticks=("a1", "size"), bm=("bm", "mean"), b1=("b1", "mean"), a1=("a1", "mean"), a2=("a2", "mean"),
        date=("date", "first"), home=("home_team", "first"), away=("away_team", "first"),
        hs=("home_score_final", "first"), as_=("away_score_final", "first"), series=("series", "first"),
        first_secrem=("seconds_remaining", "first"), wrong_same=("wrong_same", "mean"),
    ).reset_index()
    g["contrib"] = g["a1"] * g["ticks"] / N
    g["margin"] = (g["hs"].astype(int) - g["as_"].astype(int)).abs()
    g = g.sort_values("contrib", ascending=False).reset_index(drop=True)

    eff = float(d["a1"].mean())
    pos, neg = float(g.loc[g.contrib > 0, "contrib"].sum()), float(g.loc[g.contrib < 0, "contrib"].sum())
    s = g.groupby("series").agg(games=("game_id", "size"), ticks=("ticks", "sum"), contrib=("contrib", "sum")) \
         .sort_values("contrib", ascending=False)
    byabs = g.reindex(g.contrib.abs().sort_values(ascending=False).index)
    cum = (byabs.contrib.cumsum() / eff).head(5).round(4).tolist()
    top2 = g.head(2)

    def eq(col):
        x = g.loc[g.ticks > 1, col].to_numpy()
        t, p = stats.ttest_1samp(x, 0.0)
        return {"n": int(len(x)), "mean": float(x.mean()), "t": float(t), "p": float(p)}

    gg = g[g.ticks > 1]
    ahead = int((gg.a1 > 0).sum())
    teams = {}
    for k in s.index:
        for t in k.split("-"):
            teams[t] = teams.get(t, 0) + 1

    out = {
        "tag": tag, "ticks": N, "games": int(len(g)), "series": int(len(s)),
        "effect_v1": eff, "effect_v2": float(d["a2"].mean()),
        "market_brier": float(d["bm"].mean()), "model_brier_v1": float(d["b1"].mean()),
        "model_brier_v2": float(d["b2"].mean()),
        "gross_positive": pos, "gross_negative": neg, "neg_over_pos": -neg / pos,
        "n_games_positive": int((g.contrib > 0).sum()), "n_games_negative": int((g.contrib < 0).sum()),
        "series_table": [{"series": k, **{c: (float(v) if c == "contrib" else int(v)) for c, v in r.items()},
                          "share": float(r["contrib"] / eff)} for k, r in s.iterrows()],
        "cum_share_by_abs_contribution_top5": cum,
        "top5_by_abs": [{"game_id": r.game_id, "date": r.date, "home": r.home, "away": r.away,
                         "ticks": int(r.ticks), "adv": float(r.a1), "contrib": float(r.contrib)}
                        for r in byabs.head(5).itertuples()],
        "top2_tick_share": float(top2.ticks.sum() / N), "top2_effect_share": float(top2.contrib.sum() / eff),
        "top2_wrong_same_side": top2.wrong_same.round(4).tolist(),
        "game_equal_v1": eq("a1"), "game_equal_v2": eq("a2"),
        "sign_test": {"ahead": ahead, "n": int(len(gg)),
                      "p": float(stats.binomtest(ahead, len(gg), 0.5).pvalue)},
        "ticks_vs_adv_pearson": float(stats.pearsonr(gg.ticks, gg.a1)[0]),
        "ticks_vs_adv_spearman": float(stats.spearmanr(gg.ticks, gg.a1)[0]),
        "ticks_vs_margin_spearman": float(stats.spearmanr(gg.ticks, gg.margin)[0]),
        "ticks_per_game": {"min": int(g.ticks.min()), "median": float(g.ticks.median()), "max": int(g.ticks.max())},
        "team_series_counts": dict(sorted(teams.items(), key=lambda kv: -kv[1])),
        "games_first_tick_after_tipoff_gt_60s": [
            {"game_id": r.game_id, "date": r.date, "first_seconds_remaining": float(r.first_secrem), "ticks": int(r.ticks)}
            for r in g[g.first_secrem < 2820].sort_values("first_secrem").itertuples()],
        "per_game": [{"rank": i + 1, "game_id": r.game_id, "date": r.date, "home": r.home, "away": r.away,
                      "final": f"{r.hs}-{r.as_}", "ticks": int(r.ticks), "market_brier": float(r.bm),
                      "model_brier": float(r.b1), "adv": float(r.a1), "contrib": float(r.contrib),
                      "series": r.series} for i, r in enumerate(g.itertuples())],
    }
    if tag == "v1_merged":
        old = set(pd.read_parquet(ROOT / "data/w5/inplay_subset.parquet")["game_id"].unique())
        new = d[~d.game_id.isin(old)]
        out["added_games"] = {"games": int(new.game_id.nunique()), "ticks": int(len(new)),
                              "market_brier": float(new.bm.mean()), "model_brier": float(new.b1.mean()),
                              "adv": float(new.a1.mean())}
        m77 = ROOT / "data/w5_v1merged/inplay_subset.parquet"
        if OUT != ROOT / "data/w5_v1merged" and m77.exists():      # what the 18-20 April scan added
            prev = pd.read_parquet(m77, columns=["game_id", "timestamp"])
            n77 = d[~d.game_id.isin(set(prev.game_id.unique()))]
            cnt77 = prev.groupby("game_id").size()
            grew = {g: (int(cnt77[g]), int(n)) for g, n in d.groupby("game_id").size().items()
                    if g in cnt77.index and int(n) != int(cnt77[g])}
            out["added_vs_77"] = {"games": int(n77.game_id.nunique()), "ticks": int(len(n77)),
                                  "market_brier": float(n77.bm.mean()), "model_brier": float(n77.b1.mean()),
                                  "adv": float(n77.a1.mean()),
                                  "games_whose_tick_count_changed": grew}
        mp = pd.read_parquet(OUT / "market_p_series.parquet")
        ev = pd.read_parquet(OUT / "events_with_labels.parquet")
        pbp = pd.read_parquet(OUT / "playoff_pbp.parquet")
        mu = pd.read_parquet(OUT / "market_universe.parquet")
        hi = ev[ev.is_high_info]
        out["counts"] = {
            "market_ticks": int(len(mp)), "inplay_share": N / len(mp),
            "pbp_events": int(len(pbp)), "labelled_events": int(len(ev)),
            "scoring_events": int(ev.is_scoring.sum()), "non_scoring_labelled": int((~ev.is_scoring).sum()),
            "high_info": int(len(hi)), "high_info_subtypes": hi.high_info_subtype.value_counts().to_dict(),
            "trades_per_game": {"min": int(mu.n_trades.min()), "median": float(mu.n_trades.median()),
                                "max": int(mu.n_trades.max()), "total": int(mu.n_trades.sum())},
            "date_min": str(pg.date.min()), "date_max": str(pg.date.max()),
        }
        tm = pd.read_parquet(OUT / "trades_merged.parquet", columns=["market_slug"])
        tc = tm.market_slug.value_counts()
        per = pg.market_slug.map(tc).fillna(0).astype(int)
        ot = set(pbp.loc[pbp.period >= 5, "game_id"])
        q4 = d[d.seconds_remaining < 720]
        out["counts"].update({
            "trades_merged_total": int(len(tm)), "markets_with_trades": int(tc.size),
            "markets_unplayed_with_trades": int(tc.size - pg.market_slug.isin(tc.index).sum()),
            "trades_per_played_game": {"min": int(per.min()), "median": float(per.median()),
                                       "max": int(per.max()), "total": int(per.sum())},
            "q4_ticks": int(len(q4)), "q4_ot_share": float(q4.game_id.isin(ot).mean()),
            "ot_games": int(len(ot & set(d.game_id))),
            "games_without_v2_trades": int((mu.set_index("game_id").n_trades.reindex(pg.game_id).fillna(0) == 0).sum()),
            "games_without_v2_trades_by_date": {k: int(v) for k, v in pg.assign(
                z=pg.game_id.map(mu.set_index("game_id").n_trades).fillna(0) == 0).query("z").groupby("date").size().items()},
        })
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="both")
    ap.add_argument("--tree", default="data/w5_v1merged", help="corrected-sample tree, relative to the repo root")
    a = ap.parse_args()
    set_tree(a.tree)
    res = {t: run(t) for t in (["original", "v1_merged"] if a.tag == "both" else [a.tag])}
    (OUT / "v12_descriptives.json").write_text(json.dumps(res, indent=1, default=str))
    for t, r in res.items():
        print(f"\n== {t}: {r['games']} games, {r['ticks']:,} ticks, {r['series']} series")
        for k, v in r.items():
            if k not in ("per_game", "series_table", "tag"):
                print(f"  {k}: {json.dumps(v, default=str)[:420]}")
        for row in r["series_table"]:
            print("   ", row)
