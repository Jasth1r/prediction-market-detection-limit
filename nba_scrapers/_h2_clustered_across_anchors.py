# -*- coding: utf-8 -*-
"""H2 across random-anchor redraws, on ONE common draw set.

Supersedes the two September anchor experiments, which used different draw sets and
slightly different window conventions (deliverables/paper_revisions_2026-09-19.md, open
items). Here every draw follows _w8_h234.run_h2 exactly — float anchors uniform over each
game's tick-time range, matched in count to that game's scoring events, window
[t, t+60), windows with no tick dropped — and:

  * the point estimate is recorded for `--draws` redraws (default 500), seeds 10000+i
  * the first `--clustered` of those (default 120) are carried through the full
    series-level test (cluster_infer from _w8_h234: CR0 SE, wild cluster bootstrap-t,
    B = 9,999)

Validation gate: with the analysis code's own seed (123) this must reproduce
h2_dynamic_p90 in <tree>/w8_h234_reimpl.json — effect to 1e-9, p_rad exactly.

Usage (repo root):
  poly_data/.venv/bin/python nba_scrapers/_h2_clustered_across_anchors.py --tree data/w5_v1full
Writes <tree>/h2_anchor_sensitivity.json and <tree>/h2_clustered_across_anchors.json
(block key "v1_merged", the name the September files use for "the corrected sample").
"""
import argparse, contextlib, io, json, sys
from pathlib import Path
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _w8_h234 as W

ROOT = Path(__file__).resolve().parent.parent
WINDOW = 60


def prep(tree, thresholds=None):
    ip = pd.read_parquet(tree / "inplay_subset.parquet")
    ev = pd.read_parquet(tree / "events_with_labels.parquet")
    ev = ev[ev["is_scoring"]].copy()
    ev["wallclock_ts"] = pd.to_datetime(ev["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")
    pg = pd.read_parquet(tree / "playoff_games.parquet")[["game_id", "market_slug"]]
    g2s = dict(zip(pg["game_id"], pg["market_slug"].map(W.series_key)))
    eps = float(ip["abs_diff"].quantile(.90))
    games = []                                    # groupby order == _w8_h234's iteration order
    for gid, g in ip.groupby("game_id"):
        g = g.sort_values("timestamp")
        ts = g["timestamp"].to_numpy(np.float64)
        e = ev.loc[ev["game_id"] == gid, "wallclock_ts"].to_numpy(np.float64)
        lo, hi = ts.min(), ts.max() - WINDOW
        games.append({"gid": gid, "series": g2s.get(gid), "ts": ts, "ev": e, "k": len(e),
                      "lo": lo, "hi": hi, "draws_random": len(e) > 0 and hi > lo,
                      "cum": np.r_[0.0, np.cumsum((g["abs_diff"].to_numpy() > eps).astype(np.float64))]})
    return games, eps


def dens(g, anchors):
    l = np.searchsorted(g["ts"], anchors, side="left")
    r = np.searchsorted(g["ts"], anchors + WINDOW, side="left")
    n = r - l
    ok = n > 0
    return (g["cum"][r[ok]] - g["cum"][l[ok]]) / n[ok]


def one_draw(games, rng):
    pv, pc, rv, rc = [], [], [], []
    for g in games:                               # random anchors first, in game order, like run_h2
        if g["draws_random"]:
            d = dens(g, rng.uniform(g["lo"], g["hi"], size=g["k"]))
            rv.append(d); rc.append(np.full(len(d), g["series"], dtype=object))
    for g in games:
        d = dens(g, g["ev"])
        pv.append(d); pc.append(np.full(len(d), g["series"], dtype=object))
    return np.concatenate(pv), np.concatenate(pc), np.concatenate(rv), np.concatenate(rc)


def clustered(pv, pc, rv, rc, B, seed):
    v, c = W.two_group_contrib(pv, pc, rv, rc)
    with contextlib.redirect_stdout(io.StringIO()):
        return W.cluster_infer(v, c, B, seed, "h2")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1merged")
    ap.add_argument("--draws", type=int, default=500)
    ap.add_argument("--clustered", type=int, default=120)
    ap.add_argument("--B", type=int, default=9999)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--suffix", default="", help="appended to both output names, e.g. _commonset, to leave existing files alone")
    a = ap.parse_args()
    tree = ROOT / a.tree
    games, eps = prep(tree)

    # ---- validation gate against the single-draw result already on disk
    ref = json.loads((tree / "w8_h234_reimpl.json").read_text())["h2_dynamic_p90"]
    pv, pc, rv, rc = one_draw(games, np.random.default_rng(123))
    seed_res = clustered(pv, pc, rv, rc, a.B, a.seed)
    d_eff, same_p = abs(seed_res["effect"] - ref["effect"]), seed_res["p_rad"] == ref["p_rad"]
    print(f"eps (p90) = {eps:.5f}; windows post {len(pv):,} / random {len(rv):,}")
    print(f"gate: seed-123 effect {seed_res['effect']:+.6f} vs on-disk {ref['effect']:+.6f} (|d|={d_eff:.1e}); "
          f"p_rad {seed_res['p_rad']} vs {ref['p_rad']} -> {'PASS' if d_eff < 1e-9 and same_p else 'FAIL'}")
    if not (d_eff < 1e-9 and same_p):
        sys.exit("validation gate failed: this script does not reproduce _w8_h234.run_h2")

    diffs, tests = np.empty(a.draws), []
    for i in range(a.draws):
        pv, pc, rv, rc = one_draw(games, np.random.default_rng(10_000 + i))
        diffs[i] = pv.mean() - rv.mean()
        if i < a.clustered:
            tests.append(clustered(pv, pc, rv, rc, a.B, a.seed))
            if (i + 1) % 20 == 0:
                print(f"  clustered draw {i + 1}/{a.clustered}: median p so far {np.median([t['p_rad'] for t in tests]):.3f}")
    p = np.array([t["p_rad"] for t in tests]); ratio = np.array([t["effect_over_mde"] for t in tests])
    sens = {"eps": eps, "games": len(games), "post_windows": int(len(pv)), "draws": a.draws,
            "mean": float(diffs.mean()), "sd": float(diffs.std(ddof=1)),
            "p2.5": float(np.percentile(diffs, 2.5)), "p97.5": float(np.percentile(diffs, 97.5)),
            "min": float(diffs.min()), "max": float(diffs.max()),
            "seed123_value": float(seed_res["effect"]),
            "frac_draws_above_seed123": float((diffs > seed_res["effect"]).mean()),
            "convention": "float anchors, identical to _w8_h234.run_h2; seeds 10000+i"}
    across = {"draws": len(tests), "B": a.B, "eff_mean": float(np.mean([t["effect"] for t in tests])),
              "p_median": float(np.median(p)), "p_min": float(p.min()), "p_max": float(p.max()),
              "frac_reject": float((p < 0.05).mean()), "ratio_median": float(np.median(np.abs(ratio))),
              "ratio_median_signed": float(np.median(ratio)),
              "mde_median": float(np.median([t["MDE80"] for t in tests])),
              "seed123": {k: seed_res[k] for k in ("effect", "ci95", "p_rad", "p_webb", "MDE80", "effect_over_mde")},
              "draw_set": "first %d of the %d point-estimate draws" % (len(tests), a.draws)}
    (tree / f"h2_anchor_sensitivity{a.suffix}.json").write_text(json.dumps({"v1_merged": sens}, indent=2))
    (tree / f"h2_clustered_across_anchors{a.suffix}.json").write_text(json.dumps({"v1_merged": across}, indent=2))
    print(f"\npoint estimate over {a.draws} draws: mean {sens['mean']:+.5f} sd {sens['sd']:.5f} "
          f"range [{sens['min']:+.5f}, {sens['max']:+.5f}]; seed-123 {sens['seed123_value']:+.5f} "
          f"(exceeded by {sens['frac_draws_above_seed123'] * 100:.1f}%)")
    print(f"clustered over {len(tests)} draws: p median {across['p_median']:.3f} range [{across['p_min']:.4f}, "
          f"{across['p_max']:.3f}]; {across['frac_reject'] * 100:.1f}% reject; |effect/MDE| median {across['ratio_median']:.2f}")
