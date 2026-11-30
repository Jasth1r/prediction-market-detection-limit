# -*- coding: utf-8 -*-
"""H2, H3 (definition A) and H4 with the complete closed-form model as the reference instead of v1.

Three of the four pre-specified hypotheses are stated relative to the model: H2 counts the time the market
and the model disagree, H3's definition A uses the model's post-event probability as its target, and H4
trades against the market's divergence from the model. v1 is known to be misspecified (its lead coefficient
cannot change with the clock), so each of them inherits that defect. This script repeats them, unchanged,
with the complete closed-form model (lead/sqrt(t), Elo*sqrt(t); "stern2" of the benchmark ladder) in v1's
place. Exploratory: the pre-specified results are the ones with v1 as the reference.

  build    data/w5_v15_stern2 = data/w5_v15 with model_p replaced by the closed-form probability
           (in-play subset and joint series; diff and abs_diff recomputed; everything else linked)
  run      the unmodified W5 scripts and _w8_h234 on that tree through a shadow root, exactly as
           _pipeline_v15.w5 does, then _h2_clustered_across_anchors (500 redraws, each through the clustered test)
  collect  data/w5_v15/v15_ref.json: both references side by side. The clustered quantities are recomputed
           in-process with _w8_h234's own functions, so that each also carries the v1.5 inference
           (CR1 standard error, interval from inverting the wild cluster bootstrap-t, MDE on CR1); the P values
           must equal the ones the unmodified scripts wrote, and that is asserted.

  lag      H4 again, for both references, with the model shown every play-by-play event 5 s late (the in-play ticks
           of data/w5_v15_lag5; nothing is written there). A fade rule that trades toward the model profits
           mechanically in the seconds between the play-by-play stamp and the market's own reaction to the same
           basket, and a better model makes that head start worth more; the lag removes it. Added to v15_ref.json
           under "h4_model_lagged_5s".

Usage (repo root):
  V15_SHADOW=<scratch dir> <venv python> nba_scrapers/_v15_ref.py [--stage build|run|collect|lag|all]
"""
import argparse, contextlib, io, json, subprocess, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V
import _pipeline_v15 as P

MAIN, REF = "w5_v15", "w5_v15_stern2"
KEEP = ("SE", "SE_cr0", "SE_jack", "t", "ci_wcb", "MDE80", "MDE80_range_chi2", "effect_over_mde", "clusters_for_80", "G_eff_rho1")


def build():
    T, M = P.tree_dir(REF), V.ROOT / "data" / MAIN
    for f in ("market_p_series.parquet", "market_universe.parquet", "playoff_games.parquet", "trades_merged.parquet", "playoff_pbp.parquet"):
        if not (T / f).exists():
            (T / f).symlink_to((M / f).resolve())
    bench = V.Bench()
    for f in ("joint_series.parquet", "inplay_subset.parquet"):
        d = pd.read_parquet(M / f)
        d["model_p"] = bench.predict("stern2", d)
        if "diff" in d.columns:
            d["diff"] = d["market_p"] - d["model_p"]; d["abs_diff"] = d["diff"].abs()
        d.to_parquet(T / f, index=False)
    ip = pd.read_parquet(T / "inplay_subset.parquet")
    y = ip["home_wins_final"].to_numpy(float)
    b = float(((ip["model_p"] - y) ** 2).mean())
    lad = {r["key"]: r for r in json.loads((M / "v13_model_ladder.json").read_text())["rungs"]}
    assert abs(b - lad["stern2"]["brier_playoff"]) < 1e-9, (b, lad["stern2"]["brier_playoff"])      # the same model as the ladder's rung
    print(f"build {REF}: {len(ip):,} in-play ticks; closed-form Brier {b:.6f} = ladder rung; p90 |market - model| {ip['abs_diff'].quantile(.9):.4f}")


def run():
    P.w5(REF)
    print("\n##### _h2_clustered_across_anchors.py", flush=True)
    subprocess.run([P.PY, str(P.SCR / "_h2_clustered_across_anchors.py"), "--tree", f"data/{REF}", "--draws", "500", "--clustered", "500"], cwd=V.ROOT, check=True)


def patched():
    """_w8_h234 with cluster_infer wrapped so that every quantity also carries the v1.5 inference."""
    import _w8_h234 as W
    if not hasattr(W.cluster_infer, "__wrapped__"):
        orig = W.cluster_infer

        def both(a, cid, B, seed, label, two_sided_null=0.0):
            r = orig(a, cid, B, seed, label, two_sided_null)
            u = V.infer(a, cid, B, seed, two_sided_null, label)
            tol = 1 / (B + 1) + 1e-12            # one draw: the draw that repeats the observed sign pattern ties with the observed statistic
            assert abs(r["p_rad"] - u["p_rad"]) <= tol and abs(r["p_webb"] - u["p_webb"]) <= tol and abs(r["effect"] - u["effect"]) < 1e-12
            r["v15"] = {k: u[k] for k in KEEP}
            return r
        both.__wrapped__ = orig
        W.cluster_infer = both
    return W


def clustered(tree):
    """_w8_h234's H3, H2 and H4 on a tree, in-process."""
    W = patched()
    T = V.ROOT / "data" / tree
    W.W5, W.PG = T, T / "playoff_games.parquet"
    res = {}
    with contextlib.redirect_stdout(io.StringIO()):
        W.run_h3(V.B, 42, res); W.run_h2(V.B, 42, res); W.run_h4(V.B, 42, res)
    disk = json.loads((T / "w8_h234_reimpl.json").read_text())
    for k, r in res.items():                                                # the unmodified run and this one agree
        assert abs(r["effect"] - disk[k]["effect"]) < 1e-12 and r["p_rad"] == disk[k]["p_rad"], k
    return res, W


def q(r):
    return {"effect": r["effect"], "n": r["n"], "G": r["G"], "p_rad": r["p_rad"], "p_webb": r["p_webb"], "ci95_percentile": r["ci95"], **r["v15"]}


def h4_cells(res, fee, BT=None):
    cells = {}
    shift = lambda v: [v[0] + fee, v[1] + fee]
    for trig, blk in (("event", "event_triggered_main"), ("diff", "diff_triggered_robustness")):
        for per in ("1min", "5min", "10min", "to_next_event"):
            hit, net = res[f"h4_{trig}_{per}_hit"], res[f"h4_{trig}_{per}_net"]
            c = {"n_trades": hit["n"], "hit_rate": hit["effect"] + 0.5, "hit_minus_half": q(hit),
                 "net_avg_pnl": q(net), "gross_avg_pnl": net["effect"] + fee, "gross_ci_wcb": shift(net["v15"]["ci_wcb"]), "gross_ci95_percentile": shift(net["ci95"])}
            if BT is not None:
                c["net_hit_rate_w5"], c["hit_rate_w5"] = BT[blk][per]["net_of_fee_0.5pct"]["hit_rate"], BT[blk][per]["hit_rate"]
            c["hit_above_half_detected"] = bool(hit["effect"] > 0 and hit["p_rad"] < 0.05)
            c["hit_below_half_detected"] = bool(hit["effect"] < 0 and hit["p_rad"] < 0.05)
            c["point_criterion_met"] = bool(hit["effect"] > 0 and net["effect"] > 0)                       # hit rate above 0.5 and positive net average profit, as point estimates
            c["criterion_met"] = bool(c["hit_above_half_detected"] and net["v15"]["ci_wcb"][0] > 0)       # both, with the series-level test / interval
            cells[f"{trig}_{per}"] = c
    return cells


def sides(tree, W):
    """Which side the fade rule backs (as _v13_checks.py): the entry price of the side bought."""
    ip, ev, _ = W.load_common()
    eps = ip["abs_diff"].quantile(0.90)
    by = {gid: d.sort_values("timestamp") for gid, d in ip.groupby("game_id")}
    rows = []
    for gid, ets in zip(ev["game_id"], ev["wallclock_ts"]):
        d = by.get(gid)
        if d is None:
            continue
        w = d[(d["timestamp"] > ets) & (d["timestamp"] < ets + 30) & (d["abs_diff"] > eps)]
        rows += list(zip(w["market_p"], w["diff"]))
    dd = ip[ip["abs_diff"] > eps]
    out = {}
    for k, (p, df) in (("event", map(np.array, zip(*rows))), ("diff", (dd["market_p"].to_numpy(), dd["diff"].to_numpy()))):
        backed = np.where(df <= 0, p, 1 - p)                                # market below model -> the rule buys the home side
        out[k] = {"n_trades": int(len(p)), "share_backing_side_below_half": float((backed < 0.5).mean()), "mean_price_of_side_backed": float(backed.mean())}
    return out


def side_of(tree):
    T = V.ROOT / "data" / tree
    J = lambda n: json.loads((T / n).read_text())
    res, W = clustered(tree)
    ip = pd.read_parquet(T / "inplay_subset.parquet")
    y = ip["home_wins_final"].to_numpy(float)
    ev = pd.read_parquet(T / "events_with_labels.parquet"); n_sc = int(ev["is_scoring"].sum())
    AN, AC = J("h2_anchor_sensitivity.json")["v1_merged"], J("h2_clustered_across_anchors.json")["v1_merged"]
    H3R, BT, H2R = J("h3_reaction_results.json"), J("h4_backtest_results.json"), J("h2_disequilibrium_results.json")
    o = {"tree": f"data/{tree}",
         "h1": {"market_brier": float(((ip["market_p"] - y) ** 2).mean()), "model_brier": float(((ip["model_p"] - y) ** 2).mean()),
                "advantage": float(((ip["model_p"] - y) ** 2 - (ip["market_p"] - y) ** 2).mean()),
                "mean_abs_market_minus_model": float(ip["abs_diff"].mean())},
         "h2": {"eps_p90": float(ip["abs_diff"].quantile(.90)), "post_windows": AN["post_windows"], "draws": AN["draws"],
                "draw_mean": AN["mean"], "draw_sd": AN["sd"], "draw_min": AN["min"], "draw_max": AN["max"],
                "clustered_draws": AC["draws"], "p_median": AC["p_median"], "p_min": AC["p_min"], "p_max": AC["p_max"], "frac_reject": AC["frac_reject"],
                "ratio_median": AC["ratio_median"], "mde_median_cr0": AC["mde_median"],
                "post_event_density_seed": H2R["eps_dynamic"]["post_event_mean_density"], "random_density_seed": H2R["eps_dynamic"]["random_mean_density"],
                "seed123": q(res["h2_dynamic_p90"]), "fixed_0.05_seed123": q(res["h2_fixed_0.05"]), "fixed_0.10_seed123": q(res["h2_fixed_0.10"])},
         "h3": {}, "h4": {"eps_p90": BT["eps_dynamic"], "fee": BT["fee_assumption"], "cells": {}, "sides": sides(tree, W)}}
    for d, col in (("a", "half_life_a"), ("b", "half_life_b")):
        al, hi = H3R["all_scoring"][col], H3R["high_info"][col]
        o["h3"][d] = {"mean_gap": q(res[f"h3_{col}_meangap"]), "n_all": al["n"], "n_hi": hi["n"], "median_all": al["median"], "median_hi": hi["median"],
                      "scoring_events": n_sc, "share_reaching": al["n"] / n_sc}
    o["h4"]["cells"] = h4_cells(res, BT["fee_assumption"], BT)
    o["h4"]["n_point_criterion_met"] = sum(c["point_criterion_met"] for c in o["h4"]["cells"].values())
    o["h4"]["n_criterion_met"] = sum(c["criterion_met"] for c in o["h4"]["cells"].values())
    return o


def collect():
    out = {"B": V.B, "note": "reference = the model H2, H3 definition A and H4 are stated against; v1 is the pre-specified reference, stern2 "
                             "(lead/sqrt(t), Elo*sqrt(t/2880)) the exploratory one. Fields SE, t, ci_wcb, MDE80, effect_over_mde, clusters_for_80 are the "
                             "v1.5 inference (CR1; interval from inverting the wild cluster bootstrap-t); ci95_percentile is the v1.4 percentile cluster interval.",
           "reference": {"v1": side_of(MAIN), "stern2": side_of(REF)}}
    a, b = out["reference"]["v1"]["h3"]["b"]["mean_gap"], out["reference"]["stern2"]["h3"]["b"]["mean_gap"]
    assert abs(a["effect"] - b["effect"]) < 1e-12 and a["p_rad"] == b["p_rad"]          # definition B does not use the model: identical under both references
    p = V.ROOT / "data" / MAIN / "v15_ref.json"
    p.write_text(json.dumps(out, indent=1, default=float))
    for k, o in out["reference"].items():
        h2, h3 = o["h2"], o["h3"]["a"]
        print(f"\n[{k}] H1 advantage {o['h1']['advantage']:+.5f}; mean |mkt-model| {o['h1']['mean_abs_market_minus_model']:.4f}")
        print(f"  H2 eps {h2['eps_p90']:.4f}; draw mean {h2['draw_mean']:+.5f} (sd {h2['draw_sd']:.5f}); median P {h2['p_median']:.3f}; rejecting {100 * h2['frac_reject']:.0f}%; seed P {h2['seed123']['p_rad']:.3f}")
        print(f"  H3-A gap {h3['mean_gap']['effect']:+.2f}s P {h3['mean_gap']['p_rad']:.4f} ratio {h3['mean_gap']['effect_over_mde']:+.2f}; reaching {100 * h3['share_reaching']:.1f}%; medians all/hi {h3['median_all']:.0f}/{h3['median_hi']:.0f}")
        for c, v in o["h4"]["cells"].items():
            print(f"  H4 {c:20s} hit {v['hit_rate']:.4f} P {v['hit_minus_half']['p_rad']:.4f}  gross {v['gross_avg_pnl']:+.4f} [{v['gross_ci_wcb'][0]:+.4f},{v['gross_ci_wcb'][1]:+.4f}]  "
                  f"net {v['net_avg_pnl']['effect']:+.4f} [{v['net_avg_pnl']['ci_wcb'][0]:+.4f},{v['net_avg_pnl']['ci_wcb'][1]:+.4f}]")
        print(f"  H4 sides {json.dumps(o['h4']['sides'])}; criterion met {o['h4']['n_criterion_met']}/8 (point estimates {o['h4']['n_point_criterion_met']}/8)")
    print("\nwrote", p)


def lag():
    """H4 for both references with the model shown each event 5 s late. In memory only."""
    W = patched()
    M, Lg = V.ROOT / "data" / MAIN, V.ROOT / "data/w5_v15_lag5"
    W.W5, W.PG = M, M / "playoff_games.parquet"
    load_common = W.load_common
    _, events, g2s = load_common()                                          # the events and series of the analysis sample
    fee = json.loads((M / "h4_backtest_results.json").read_text())["fee_assumption"]
    bench, out = V.Bench(), {"lag_s": json.loads((Lg / "v15_clock.json").read_text())["lag_s"], "tree": "data/w5_v15_lag5",
                             "note": "same ticks and events as the analysis sample; the model's score and clock are those of the play-by-play 5 s earlier"}
    try:
        for ref in ("v1", "stern2"):
            ip = pd.read_parquet(Lg / "inplay_subset.parquet")
            if ref == "stern2":
                ip["model_p"] = bench.predict("stern2", ip)
                ip["diff"] = ip["market_p"] - ip["model_p"]; ip["abs_diff"] = ip["diff"].abs()
            y = ip["home_wins_final"].to_numpy(float)
            W.load_common = lambda ip=ip: (ip, events, g2s)
            res = {}
            with contextlib.redirect_stdout(io.StringIO()):
                W.run_h4(V.B, 42, res)
            cells = h4_cells(res, fee)
            out[ref] = {"h1_advantage": float(((ip["model_p"] - y) ** 2 - (ip["market_p"] - y) ** 2).mean()), "eps_p90": float(ip["abs_diff"].quantile(.90)), "cells": cells,
                        "n_point_criterion_met": sum(c["point_criterion_met"] for c in cells.values()), "n_criterion_met": sum(c["criterion_met"] for c in cells.values())}
    finally:
        W.load_common = load_common
    p = V.ROOT / "data" / MAIN / "v15_ref.json"
    full = json.loads(p.read_text()); full["h4_model_lagged_5s"] = out
    p.write_text(json.dumps(full, indent=1, default=float))
    for ref in ("v1", "stern2"):
        o = out[ref]
        print(f"\n[{ref}, model lagged {out['lag_s']} s] H1 advantage {o['h1_advantage']:+.5f}; eps {o['eps_p90']:.4f}; criterion met {o['n_criterion_met']}/8 (point estimates {o['n_point_criterion_met']}/8)")
        for c, v in o["cells"].items():
            print(f"  H4 {c:20s} n {v['n_trades']:>6d} hit {v['hit_rate']:.4f} P {v['hit_minus_half']['p_rad']:.4f}  gross {v['gross_avg_pnl']:+.4f} [{v['gross_ci_wcb'][0]:+.4f},{v['gross_ci_wcb'][1]:+.4f}]  "
                  f"net {v['net_avg_pnl']['effect']:+.4f} [{v['net_avg_pnl']['ci_wcb'][0]:+.4f},{v['net_avg_pnl']['ci_wcb'][1]:+.4f}]")
    print("\nupdated", p)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["build", "run", "collect", "lag", "all"])
    a = ap.parse_args()
    if a.stage in ("build", "all"): build()
    if a.stage in ("run", "all"): run()
    if a.stage in ("collect", "all"): collect()
    if a.stage in ("lag", "all"): lag()
    print("\nDONE", a.stage)
