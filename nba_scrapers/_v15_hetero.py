# -*- coding: utf-8 -*-
"""Heterogeneity of the H1 difference and the lineage of the sample (v1.5, referee point 7d).

The 54-game estimate was +0.0163 and the 31 restored games carried -0.0170: a gap larger than the
minimum detectable effect. This script asks whether that gap belongs to the round, to the exchange
generation, to how a game entered the sample, or to liquidity - and says where those cannot be told
apart, because they are largely the same partition of the games.

Everything is computed on the clock-corrected tree (data/w5_v15). a_i = (model_p - y)^2 - (market_p - y)^2,
positive = market more accurate. Inference is series-clustered (V.infer / V.two_group, B = 9,999).

How each game is classified
  round        bracket position: series ordered by their first game; a series' round is one more than the
               number of earlier series either of its teams has played. Must come out 8 / 4 / 2 / 1.
  entry step   54 = in the first analysis sample (data/w5/inplay_subset.parquet, V2 contract only);
               77 = added by the September rebuild (data/w5_v1merged); 85 = added by the 18-20 April scan.
  generation   which exchange contract carried the game's in-play fills. trades_merged.parquet has no
               contract column, but it is the V2 file (sample/nba_moneyline_trades.parquet) followed by the
               labelled V1 scan (_rebuild_v1merged.phase_c); the script verifies that its first rows are
               that file, row for row, and takes the rest as V1.
  liquidity    terciles of the game's in-play ticks, and of its in-play taker-side USD volume.

Usage (repo root):
  <venv python> nba_scrapers/_v15_hetero.py [--tree data/w5_v15]
Writes <tree>/v15_hetero.json.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

ROOT = V.ROOT
HOME = Path("/Users/jkb/Desktop/haifeng_2")          # sample/ (the V2 census) is kept with the main checkout, read-only here
V2_FILE = HOME / "sample/nba_moneyline_trades.parquet"
V2_LIQ = HOME / "sample/nba_per_market_liquidity.parquet"
EXCHANGES = {"0xe111180000d2663c0091e4f400237545b87b996b": "CTF Exchange V2",
             "0x4bfb41d5b3570defd03c39a9a4d8de6bd8b8982e": "CTF Exchange V1",
             "0xc5d563a36ae78145c45a50134d48a1215220f80a": "NegRisk CTF Exchange V1"}
MIGRATION = "2026-04-28"
ROUND_NAME = {1: "first round", 2: "second round", 3: "conference finals", 4: "Finals"}
KEEP = ("n", "G", "effect", "SE", "ci_wcb", "p_rad", "p_webb", "MDE80", "effect_over_mde", "G_eff")


def rounds(pg):
    first = pg.groupby("series")["date"].min().sort_values(kind="stable")
    rnd, seen = {}, {}
    for s in first.index:
        a, b = s.split("-")
        rnd[s] = 1 + max(seen.get(a, 0), seen.get(b, 0))
        seen[a] = seen.get(a, 0) + 1; seen[b] = seen.get(b, 0) + 1
    counts = pd.Series(rnd).value_counts().sort_index().to_dict()
    assert counts == {1: 8, 2: 4, 3: 2, 4: 1}, counts
    last = pg.groupby("series")["date"].max()
    for r in (2, 3, 4):                                   # a later round never starts before every series of the round before has ended
        assert min(first[s] for s in rnd if rnd[s] == r) > max(last[s] for s in rnd if rnd[s] == r - 1)
    return rnd, first, last


def slim(r):
    return {k: r[k] for k in KEEP}


def est(a, cl, label):
    """Mean of a with series-clustered inference where the number of clusters allows any."""
    a = np.asarray(a, float); cl = np.asarray(cl)
    G = len(set(cl))
    if G < 3:
        return {"n": int(len(a)), "G": G, "effect": float(a.mean()), "inference": "none: fewer than 3 series"}
    r = slim(V.infer(a, cl, label=label))
    if G < 6:
        r["inference"] = "not informative: with fewer than 6 clusters a Rademacher wild bootstrap cannot reject at 5%"
    return r


def contrast(av, ac, bv, bc, label):
    v, c = V.two_group(av, ac, bv, bc)
    r = est(v, c, label)
    r["n_a"], r["n_b"] = int(len(av)), int(len(bv))
    return r


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--tree", default="data/w5_v15"); A = ap.parse_args()
    t0 = time.time()
    T = ROOT / A.tree
    ip, pg, pbp, g2s = V.load(A.tree)
    y = ip["home_wins_final"].to_numpy(float)
    ip["bm"] = (ip["market_p"] - y) ** 2; ip["bv"] = (ip["model_p"] - y) ** 2; ip["a"] = ip["bv"] - ip["bm"]

    # ------------------------------------------------------------------ per-game table
    rnd, first, last = rounds(pg)
    g = pg.set_index("game_id")[["market_slug", "date", "home_team", "away_team", "series"]].copy()
    g["round"] = g["series"].map(rnd)
    per = ip.groupby("game_id").agg(ticks=("a", "size"), market_brier=("bm", "mean"), model_brier=("bv", "mean"), adv=("a", "mean"),
                                    t_first=("timestamp", "min"), t_last=("timestamp", "max"))
    g = g.join(per)
    g54 = set(pd.read_parquet(ROOT / "data/w5/inplay_subset.parquet", columns=["game_id"])["game_id"])
    g77 = set(pd.read_parquet(ROOT / "data/w5_v1merged/inplay_subset.parquet", columns=["game_id"])["game_id"])
    census = pd.read_parquet(ROOT / "data/w5/market_universe.parquet")
    liq2 = pd.read_parquet(V2_LIQ).set_index("market_slug")
    t54 = pd.read_parquet(ROOT / "data/w5/inplay_subset.parquet", columns=["game_id"]).groupby("game_id").size()
    assert g54 <= g77 <= set(g.index) and len(g54) == 54 and len(g77) == 77 and len(g) == 85
    g["entry_step"] = [54 if i in g54 else 77 if i in g77 else 85 for i in g.index]
    g["in_v2_census"] = g.index.isin(set(census["game_id"]))
    g["v2_trades_in_census"] = g["market_slug"].map(liq2["trade_count"]).fillna(0).astype(int)
    g["ticks_in_54_sample"] = g.index.map(t54).fillna(0).astype(int)

    tr = pl.read_parquet(T / "trades_merged.parquet").with_row_index("row")
    v2 = pl.read_parquet(V2_FILE, columns=["timestamp", "transactionHash", "usd_amount"])
    n2 = v2.height
    head = tr.head(n2)
    v2_rows_verified = bool((head["transactionHash"] == v2["transactionHash"]).all() and (head["timestamp"] == v2["timestamp"]).all()
                            and (head["usd_amount"] == v2["usd_amount"]).all())
    assert v2_rows_verified, "trades_merged does not begin with the V2 file"
    s2g = dict(zip(g["market_slug"], g.index))
    tp = tr.with_columns((pl.col("row") >= n2).alias("is_v1"), pl.col("taker").is_in(list(EXCHANGES)).alias("taker_side"),
                         pl.col("market_slug").replace_strict(s2g, default=None).alias("game_id")).filter(pl.col("game_id").is_not_null()) \
        .select(["game_id", "timestamp", "is_v1", "taker_side", "usd_amount", "token_amount"]).to_pandas()
    tp = tp.merge(g[["t_first", "t_last"]], left_on="game_id", right_index=True)
    tp["inplay"] = (tp["timestamp"] >= tp["t_first"]) & (tp["timestamp"] <= tp["t_last"])
    tp["usd_taker"] = tp["usd_amount"].where(tp["taker_side"], 0.0); tp["tok_taker"] = tp["token_amount"].where(tp["taker_side"], 0.0)
    agg = tp.groupby("game_id").agg(fills=("is_v1", "size"), fills_v1=("is_v1", "sum"), usd_taker=("usd_taker", "sum"), contracts=("tok_taker", "sum"))
    aip = tp[tp["inplay"]].groupby("game_id").agg(fills_inplay=("is_v1", "size"), fills_inplay_v1=("is_v1", "sum"),
                                                   usd_taker_inplay=("usd_taker", "sum"), contracts_inplay=("tok_taker", "sum"))
    g = g.join(agg).join(aip)
    g["v1_share_inplay_fills"] = g["fills_inplay_v1"] / g["fills_inplay"]
    assert ((g["v1_share_inplay_fills"] > 0.999) | (g["v1_share_inplay_fills"] == 0)).all()       # no game's in-play trading is split between the contracts
    g["generation"] = np.where(g["v1_share_inplay_fills"] > 0.5, "V1", "V2")
    assert ((g["generation"] == "V1") == (g["date"] < MIGRATION)).all()                             # the split is the migration date exactly
    g["liq_ticks"] = pd.qcut(g["ticks"].rank(method="first"), 3, labels=["low", "mid", "high"]).astype(str)
    g["liq_usd"] = pd.qcut(g["usd_taker_inplay"].rank(method="first"), 3, labels=["low", "mid", "high"]).astype(str)
    g["entry"] = np.where(g["entry_step"] == 54, "original 54", "restored 31")
    g["round_name"] = g["round"].map(ROUND_NAME)
    g["round2"] = np.where(g["round"] == 1, "first round", "later rounds")
    g["round_x_gen"] = g["round2"] + " / " + g["generation"]

    # ------------------------------------------------------------------ lineage
    by = lambda idx: {"games": int(len(idx)), "date_min": g.loc[idx, "date"].min() if len(idx) else None, "date_max": g.loc[idx, "date"].max() if len(idx) else None,
                      "by_round": {ROUND_NAME[k]: int(v) for k, v in g.loc[idx, "round"].value_counts().sort_index().items()},
                      "by_date": {k: int(v) for k, v in g.loc[idx, "date"].value_counts().sort_index().items()} if len(idx) <= 31 else None}
    i54, i77, i85 = g.index[g["entry_step"] == 54], g.index[g["entry_step"] == 77], g.index[g["entry_step"] == 85]
    no_v2 = g.index[~g["in_v2_census"]]
    census_no_ticks = g.index[g["in_v2_census"] & (g["entry_step"] != 54)]
    one_tick = g.index[(g["entry_step"] == 54) & (g["ticks_in_54_sample"] <= 5)]
    thin = g.index[g["in_v2_census"] & (g["v2_trades_in_census"] < 100)]
    desc = json.loads((ROOT / "data/w5_v1full/v12_descriptives.json").read_text())["v1_merged"]
    assert len(no_v2) == desc["counts"]["games_without_v2_trades"] == 25 and desc["added_games"]["games"] == 31 == len(i77) + len(i85)
    assert len(census_no_ticks) == 6 and set(census_no_ticks) <= set(i77) and set(i85) <= set(no_v2) and len(liq2) - len(census) == 19
    assert (g.loc[no_v2, "round"] == 1).all() and (g.loc[census_no_ticks, "round"] == 1).all()
    lineage = {
        "v2_census": {"markets_with_any_v2_trade": int(len(liq2)), "matched_to_a_played_game": int(len(census)), "unplayed": int(len(liq2) - len(census)),
                      "games_with_at_least_one_inplay_tick": 54, "games_with_no_inplay_tick": int(len(census_no_ticks)),
                      "games_with_fewer_than_100_v2_trades": {"n": int(len(thin)), "v2_trades": {g.loc[i, "market_slug"]: int(g.loc[i, "v2_trades_in_census"]) for i in thin},
                                                              "total_v2_trades": int(g.loc[thin, "v2_trades_in_census"].sum()),
                                                              "ticks_in_54_sample": {g.loc[i, "market_slug"]: int(g.loc[i, "ticks_in_54_sample"]) for i in thin}}},
        "steps": [
            {"step": "first analysis sample (V2 contract only)", "tree": "data/w5", "games_total": 54, "entered": by(i54),
             "of_which_with_one_inplay_tick": {g.loc[i, "market_slug"]: int(g.loc[i, "ticks_in_54_sample"]) for i in one_tick},
             "ticks_now_for_those": {g.loc[i, "market_slug"]: int(g.loc[i, "ticks"]) for i in one_tick}},
            {"step": "September rebuild: V1 scan from 2026-04-21 00:00 UTC merged in", "tree": "data/w5_v1merged", "games_total": 77, "entered": by(i77),
             "of_which_in_v2_census_without_inplay_ticks": int(len(census_no_ticks)), "of_which_without_any_v2_trade": int(len(set(i77) & set(no_v2)))},
            {"step": "November scan of 2026-04-18 to 2026-04-20", "tree": "data/w5_v1full (and data/w5_v15)", "games_total": 85, "entered": by(i85),
             "of_which_without_any_v2_trade": int(len(set(i85) & set(no_v2)))}],
        "reconciliation": {"games_without_any_v2_trade": int(len(no_v2)), "of_which_entered_at_77": int(len(set(i77) & set(no_v2))), "of_which_entered_at_85": int(len(i85)),
                           "games_with_v2_trades_but_no_inplay_tick": int(len(census_no_ticks)), "restored_games": int(len(i77) + len(i85)),
                           "identity": "31 restored = 25 with no V2 trade (17 entered at 77, 8 at 85) + 6 with a few V2 trades and no in-play tick",
                           "all_31_are_first_round": bool((g.loc[list(i77) + list(i85), "round"] == 1).all()),
                           "no_v2_by_date": desc["counts"]["games_without_v2_trades_by_date"]},
        "sources": {"54": "data/w5/inplay_subset.parquet (distinct game_id)", "60 census games": "data/w5/market_universe.parquet",
                    "79 census markets": "sample/nba_per_market_liquidity.parquet", "77": "data/w5_v1merged/inplay_subset.parquet",
                    "85": f"{A.tree}/playoff_games.parquet", "25 / 31": "data/w5_v1full/v12_descriptives.json: counts.games_without_v2_trades, added_games.games",
                    "v2 trade counts": "sample/nba_per_market_liquidity.parquet: trade_count"}}

    # ------------------------------------------------------------------ groups
    ipg = ip.merge(g[["round_name", "round2", "entry", "generation", "liq_ticks", "liq_usd", "round_x_gen", "entry_step"]], left_on="game_id", right_index=True)
    ipg["entry3"] = ipg["entry_step"].map({54: "original 54", 77: "added at 77", 85: "added at 85"})
    g["entry3"] = g["entry_step"].map({54: "original 54", 77: "added at 77", 85: "added at 85"})
    FACTORS = {"round": ("round_name", list(ROUND_NAME.values())), "round2": ("round2", ["first round", "later rounds"]),
               "entry": ("entry", ["original 54", "restored 31"]), "entry3": ("entry3", ["original 54", "added at 77", "added at 85"]),
               "generation": ("generation", ["V1", "V2"]), "round_x_generation": ("round_x_gen", ["first round / V1", "first round / V2", "later rounds / V2"]),
               "liq_ticks": ("liq_ticks", ["low", "mid", "high"]), "liq_usd": ("liq_usd", ["low", "mid", "high"])}
    groups = {}
    for fac, (col, levels) in FACTORS.items():
        groups[fac] = {}
        for lv in levels:
            d, gg = ipg[ipg[col] == lv], g[g[col] == lv]
            groups[fac][lv] = {"games": int(len(gg)), "series": int(gg["series"].nunique()), "ticks": int(len(d)), "tick_share": float(len(d) / len(ipg)),
                               "market_brier": float(d["bm"].mean()), "model_brier": float(d["bv"].mean()),
                               "market_brier_game_equal": float(gg["market_brier"].mean()), "model_brier_game_equal": float(gg["model_brier"].mean()),
                               "ticks_per_game_median": float(gg["ticks"].median()), "usd_taker_inplay_median": float(gg["usd_taker_inplay"].median()),
                               "home_win_rate": float((d.groupby("game_id")["home_wins_final"].first()).mean()),
                               "tick": est(d["a"], d["series"], f"{fac}={lv}"), "game_equal": est(gg["adv"], gg["series"], f"{fac}={lv} (game-equal)")}
            print(f"{fac:20s} {lv:22s} games {len(gg):2d} series {gg['series'].nunique():2d} ticks {len(d):6d}  mkt {d['bm'].mean():.4f} model {d['bv'].mean():.4f} "
                  f"diff {d['a'].mean():+.5f}  game-equal {gg['adv'].mean():+.5f}")

    def con(col, a_lv, b_lv, label, within=None):
        d, gg = (ipg, g) if within is None else (ipg[within(ipg)], g[within(g)])
        A_, B_, GA, GB = d[d[col] == a_lv], d[d[col] == b_lv], gg[gg[col] == a_lv], gg[gg[col] == b_lv]
        out = {"a": a_lv, "b": b_lv, "games_a": int(len(GA)), "games_b": int(len(GB)),
               "tick": contrast(A_["a"], A_["series"], B_["a"], B_["series"], label), "game_equal": contrast(GA["adv"], GA["series"], GB["adv"], GB["series"], label + " (game-equal)"),
               "market_brier_gap": float(A_["bm"].mean() - B_["bm"].mean()), "model_brier_gap": float(A_["bv"].mean() - B_["bv"].mean())}
        print(f"contrast {label:42s} tick {out['tick']['effect']:+.5f} p={out['tick'].get('p_rad', float('nan')):.3f} (G={out['tick']['G']})   "
              f"game-equal {out['game_equal']['effect']:+.5f} p={out['game_equal'].get('p_rad', float('nan')):.3f}")
        return out

    contrasts = {
        "first_round_minus_later": con("round2", "first round", "later rounds", "first round - later rounds"),
        "restored31_minus_original54": con("entry", "restored 31", "original 54", "restored 31 - original 54"),
        "v1_minus_v2": con("generation", "V1", "V2", "V1-carried - V2-carried"),
        "within_first_round_v1_minus_v2": con("generation", "V1", "V2", "first round only: V1 - V2", within=lambda d: d["round2"] == "first round"),
        "within_v2_first_round_minus_later": con("round2", "first round", "later rounds", "V2 only: first round - later", within=lambda d: d["generation"] == "V2"),
        "liq_ticks_high_minus_low": con("liq_ticks", "high", "low", "ticks tercile: high - low"),
        "liq_usd_high_minus_low": con("liq_usd", "high", "low", "in-play USD tercile: high - low"),
    }
    xt = lambda r, c: {str(k): {str(kk): int(vv) for kk, vv in v.items()} for k, v in pd.crosstab(g[r], g[c]).to_dict("index").items()}
    out = {
        "tree": A.tree, "B": V.B, "estimand": "a_i = (model_p - y)^2 - (market_p - y)^2 for the pre-specified v1 model; positive favours the market",
        "inference": "series-clustered: CR1 SE, wild cluster bootstrap-t P values (Rademacher / Webb), interval by inverting that test (_v15_lib.infer); contrasts via two_group",
        "all": {"games": 85, "ticks": int(len(ip)), "market_brier": float(ip["bm"].mean()), "model_brier": float(ip["bv"].mean()), "tick": est(ip["a"], ip["series"], "all"),
                "game_equal": est(g["adv"], g["series"], "all (game-equal)")},
        "classification": {
            "round": "bracket position from series order (asserted 8/4/2/1; no round starts before the previous one has ended)",
            "entry_step": "54 = data/w5 in-play sample; 77 = added in data/w5_v1merged; 85 = added by the 18-20 April scan",
            "generation": {"rule": "share of the game's fills inside its in-play window that come from the V1 scan; trades_merged rows beyond the V2 file are V1",
                           "v2_file_rows": int(n2), "v1_rows": int(tr.height - n2), "first_rows_identical_to_v2_file": v2_rows_verified,
                           "games_v1": int((g["generation"] == "V1").sum()), "games_v2": int((g["generation"] == "V2").sum()),
                           "min_v1_share_among_v1_games": float(g.loc[g["generation"] == "V1", "v1_share_inplay_fills"].min()),
                           "max_v1_share_among_v2_games": float(g.loc[g["generation"] == "V2", "v1_share_inplay_fills"].max()),
                           "equals_date_split_at": MIGRATION,
                           "v2_games_with_pre_game_v1_fills": int(((g["generation"] == "V2") & (g["fills_v1"] > 0)).sum()),
                           "not_determined": "which of the two V1 contracts (CTF Exchange, NegRisk CTF Exchange) emitted a fill; the merged file keeps no contract address, "
                                             "only the taker, and the exchange appears as taker on one fill per match"},
            "liquidity": "terciles (29/28/28 games by rank) of in-play ticks, and of taker-side USD paid inside the in-play window"},
        "rounds": {"series": {s: {"round": int(rnd[s]), "round_name": ROUND_NAME[rnd[s]], "first": first[s], "last": last[s], "games": int((g["series"] == s).sum())} for s in first.index},
                   "counts": {ROUND_NAME[k]: int(v) for k, v in pd.Series(rnd).value_counts().sort_index().items()}},
        "lineage": lineage,
        "confounding": {"statement": "Round, entry group and exchange generation are nearly one partition. Every V1-carried game is a first-round game played before 2026-04-28; "
                                     "the restored 31 are the V1-carried games except two that had one in-play tick each on the V2 record; all later rounds are V2. "
                                     "The only separating cells are first-round games played from 2026-04-28 (V2, first round) and those two games.",
                        "round_x_generation": xt("round_name", "generation"), "entry_x_generation": xt("entry", "generation"), "round_x_entry": xt("round_name", "entry"),
                        "entry3_x_generation": xt("entry3", "generation"), "liq_ticks_x_generation": xt("liq_ticks", "generation"), "liq_usd_x_generation": xt("liq_usd", "generation"),
                        "liq_ticks_x_round2": xt("liq_ticks", "round2")},
        "groups": groups, "contrasts": contrasts,
        "notes": ["Seven contrasts are reported and none is adjusted for the others.",
                  "'original 54' is the set of games of the first analysis sample, scored on their ticks in this tree. Two of them (nba-phx-okc-2026-04-22, nba-nyk-atl-2026-04-23) had "
                  "one in-play tick each on the V2 record and carry their full V1 tick series here, so this group is not the first sample itself and its estimate is not the published 0.0163.",
                  "The 52 V2-carried games are the first sample without those two games.",
                  "Groups with fewer than 6 series carry a P value for completeness only: a Rademacher wild bootstrap on so few clusters cannot reject at 5%.",
                  "A contrast between groups that share series (entry, generation within the first round, liquidity) is clustered on the series; a contrast between rounds has disjoint series."],
        "games": [{"game_id": i, **{k: (r[k].item() if hasattr(r[k], "item") else r[k]) for k in
                                    ("market_slug", "date", "home_team", "away_team", "series", "round", "entry_step", "in_v2_census", "v2_trades_in_census", "ticks_in_54_sample",
                                     "generation", "v1_share_inplay_fills", "fills", "fills_v1", "fills_inplay", "ticks", "usd_taker", "contracts", "usd_taker_inplay",
                                     "contracts_inplay", "liq_ticks", "liq_usd", "market_brier", "model_brier", "adv")}} for i, r in g.sort_values(["date", "market_slug"]).iterrows()],
        "runtime_s": round(time.time() - t0, 1)}
    (T / "v15_hetero.json").write_text(json.dumps(out, indent=1, default=float))
    print(f"\nlineage: 54 + {len(i77)} + {len(i85)} = 85; no V2 trade {len(no_v2)}; census games without in-play ticks {len(census_no_ticks)}; one-tick games in the 54: {len(one_tick)}")
    print("wrote", T / "v15_hetero.json", f"({out['runtime_s']} s)")
