"""H2's random-anchor draw is an unreported researcher degree of freedom.

h2_disequilibrium.run_for_eps() draws one set of random anchors with a fixed seed
(np.random.default_rng(123)) and reports the resulting post-event-minus-random
density difference as the point estimate. The anchor draw is never averaged over,
and its variance never enters the reported interval.

Adding games to the sample reshuffles that draw for every game (the RNG is consumed
in groupby order), so a sample change and an anchor change are confounded. This
script separates them: the post-event half is deterministic, so only the random half
is redrawn, D times, on each sample.

Vectorised with searchsorted over per-game arrays — a draw is milliseconds, so D can
be large enough to make the Monte-Carlo error on the mean negligible.

Usage:
  poly_data/.venv/bin/python nba_scrapers/_h2_anchor_sensitivity.py [--draws 500]
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/jkb/Desktop/haifeng_2")
WINDOW = 60
SAMPLES = {
    "original": (ROOT / "data/w5", 0.1815),
    "v1_merged": (ROOT / "data/w5_v1merged", 0.1870),
}


def prep(w5, eps):
    ip = pd.read_parquet(w5 / "inplay_subset.parquet")
    ev = pd.read_parquet(w5 / "events_with_labels.parquet")
    ev = ev[ev["is_scoring"]].copy()
    ev["wallclock_ts"] = (pd.to_datetime(ev["wallclock_utc"])
                          .astype("datetime64[s, UTC]").astype("int64"))
    games = {}
    for gid, g in ip.groupby("game_id"):
        g = g.sort_values("timestamp")
        ts = g["timestamp"].to_numpy(np.int64)
        fl = (g["abs_diff"].to_numpy() > eps).astype(np.float64)
        e = ev.loc[ev["game_id"] == gid, "wallclock_ts"].to_numpy(np.int64)
        if len(ts) == 0 or len(e) == 0:
            continue
        lo, hi = ts.min(), ts.max() - WINDOW
        if hi <= lo:
            continue
        games[gid] = {"ts": ts, "cum": np.r_[0.0, np.cumsum(fl)], "ev": e,
                      "lo": float(lo), "hi": float(hi), "k": len(e)}
    return games


def densities(g, anchors):
    """Mean of is_diseq over [a, a+60) for each anchor; windows with no tick dropped."""
    l = np.searchsorted(g["ts"], anchors, side="left")
    r = np.searchsorted(g["ts"], anchors + WINDOW, side="left")
    n = r - l
    ok = n > 0
    if not ok.any():
        return np.empty(0)
    return (g["cum"][r[ok]] - g["cum"][l[ok]]) / n[ok]


def one_draw(games, rng):
    post, rand = [], []
    for g in games.values():
        post.append(densities(g, g["ev"]))
        rand.append(densities(g, rng.uniform(g["lo"], g["hi"], size=g["k"]).astype(np.int64)))
    p = np.concatenate([x for x in post if len(x)])
    r = np.concatenate([x for x in rand if len(x)])
    return p.mean() - r.mean(), len(p), len(r)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--draws", type=int, default=500)
    a = ap.parse_args()
    out = {}
    for tag, (w5, eps) in SAMPLES.items():
        games = prep(w5, eps)
        diffs = np.empty(a.draws)
        for i in range(a.draws):
            diffs[i], npost, nrand = one_draw(games, np.random.default_rng(10_000 + i))
        seed123, _, _ = one_draw(games, np.random.default_rng(123))
        out[tag] = {
            "eps": eps, "games": len(games), "post_windows": int(npost),
            "draws": a.draws,
            "mean": float(diffs.mean()), "sd": float(diffs.std(ddof=1)),
            "p2.5": float(np.percentile(diffs, 2.5)), "p97.5": float(np.percentile(diffs, 97.5)),
            "min": float(diffs.min()), "max": float(diffs.max()),
            "seed123_value": float(seed123),
            "frac_draws_above_seed123": float((diffs > seed123).mean()),
        }
        o = out[tag]
        print(f"\n=== {tag}  (eps {eps}, {o['games']} games, {o['post_windows']:,} post-event windows) ===")
        print(f"  anchor-draw mean   {o['mean']:+.5f}   sd {o['sd']:.5f}")
        print(f"  95% of draws in    [{o['p2.5']:+.5f}, {o['p97.5']:+.5f}]   full range [{o['min']:+.5f}, {o['max']:+.5f}]")
        print(f"  the script's seed 123 gives {o['seed123_value']:+.5f}  "
              f"({o['frac_draws_above_seed123']*100:.1f}% of draws exceed it)")

    a_, b_ = out["original"], out["v1_merged"]
    d = b_["mean"] - a_["mean"]
    se = np.sqrt(a_["sd"] ** 2 + b_["sd"] ** 2)
    print(f"\n=== sample change, net of the anchor draw ===")
    print(f"  merged - original = {d:+.5f}, against an anchor-draw sd of {se:.5f} ({abs(d)/se:.2f} sd)")
    print("  -> the two samples' H2 point estimates are not distinguishable from the anchor noise alone"
          if abs(d) < 2 * se else "  -> the sample change exceeds the anchor noise")
    p = ROOT / "data/w5_v1merged/h2_anchor_sensitivity.json"
    with open(p, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {p}")
