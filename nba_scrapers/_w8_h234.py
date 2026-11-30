"""Series-level cluster inference for H2/H3/H4 (the W8 layer for those hypotheses).

The W5 scripts report flat bootstrap intervals; the paper's Tables 7-9 report
series-clustered ones. The original W8 code is not on this machine, so this
re-implements the same procedure used in _w8_reimpl.py (Section 4.3 of the paper):
CR0 cluster-robust SE, wild cluster bootstrap-t with the null imposed, Rademacher
and Webb weights, B = 9,999, and MDE(0.80) = (t_.975,G-1 + t_.80,G-1) * SE.

Every quantity is reduced to a per-observation contribution with a series label, so
the same machinery applies:
  H2  per anchor window: post-event indicator minus its game's random-anchor mean
  H3  per event: half-life, contrasted high-information vs other (disjoint)
  H4  per trade: (hit - 0.5), and per-trade P/L gross and net of the 0.5% fee

Run against the shadow root that points data/w5 at data/w5_v1merged, or against the
real root to reproduce the published sample.

Usage:
  cd <root>; poly_data/.venv/bin/python nba_scrapers/_w8_h234.py [--B 9999]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
W5 = Path("data/w5")
PG = Path("data/espn/playoff_games.parquet")


def series_key(slug):
    p = slug.split("-")
    return "-".join(sorted([p[1], p[2]]))


def cluster_infer(a, cid, B, seed, label, two_sided_null=0.0):
    """CR0 SE + percentile cluster CI + wcb-t p (Rademacher/Webb) + MDE for mean(a)."""
    a = np.asarray(a, float)
    keep = ~np.isnan(a)
    a, cid = a[keep], np.asarray(cid)[keep]
    order = np.argsort(cid, kind="stable")
    a, cid = a[order], cid[order]
    idx = np.flatnonzero(np.r_[True, cid[1:] != cid[:-1]])
    S = np.add.reduceat(a, idx)
    nsz = np.diff(np.r_[idx, len(a)]).astype(float)
    n = len(a)
    abar = a.sum() / n
    dev = S - nsz * abar
    se = np.sqrt((dev ** 2).sum()) / n
    G = len(S)
    geff = float(nsz.sum() ** 2 / (nsz ** 2).sum())
    t_obs = (abar - two_sided_null) / se if se > 0 else np.nan

    rng = np.random.default_rng(seed)
    draw = rng.integers(0, G, size=(B, G))
    means = S[draw].sum(axis=1) / nsz[draw].sum(axis=1)
    ci = [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]

    def wcb(kind, sd):
        r = np.random.default_rng(sd)
        if kind == "rad":
            w = r.choice([-1.0, 1.0], size=(B, G))
        else:
            pts = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(.5), np.sqrt(.5), 1.0, np.sqrt(1.5)])
            w = r.choice(pts, size=(B, G))
        res = S - nsz * two_sided_null          # restricted residual sums under H0
        Sw = w * res
        mb = Sw.sum(axis=1) / n
        db = Sw - np.outer(mb, nsz)
        sb = np.sqrt((db ** 2).sum(axis=1)) / n
        tb = np.where(sb > 0, mb / sb, np.nan)
        return (1 + int(np.nansum(np.abs(tb) >= abs(t_obs)))) / (B + 1)

    mde = (stats.t.ppf(.975, G - 1) + stats.t.ppf(.80, G - 1)) * se
    out = {"label": label, "n": int(n), "G": int(G), "G_eff": round(geff, 2),
           "effect": float(abar), "SE": float(se), "ci95": ci,
           "p_rad": wcb("rad", seed + 1), "p_webb": wcb("webb", seed + 2),
           "MDE80": float(mde), "effect_over_mde": float((abar - two_sided_null) / mde)}
    print(f"  {label:34s} n={n:>6d} G={G:>2d} G_eff={geff:>5.2f} eff={abar:+.5f} "
          f"CI=[{ci[0]:+.5f},{ci[1]:+.5f}] p={out['p_rad']:.4f}/{out['p_webb']:.4f} "
          f"MDE={mde:.4f} eff/MDE={out['effect_over_mde']:+.2f}x")
    return out


def load_common():
    inplay = pd.read_parquet(W5 / "inplay_subset.parquet")
    events = pd.read_parquet(W5 / "events_with_labels.parquet")
    events = events[events["is_scoring"]].copy()
    # same unit-pinning as the W5 scripts (see build_joint_series.py)
    events["wallclock_ts"] = (pd.to_datetime(events["wallclock_utc"])
                              .astype("datetime64[s, UTC]").astype("int64"))
    pg = pd.read_parquet(PG)[["game_id", "market_slug"]]
    pg["series"] = pg["market_slug"].map(series_key)
    g2s = dict(zip(pg["game_id"], pg["series"]))
    return inplay, events, g2s


def run_h3(B, seed, res):
    import h3_reaction_speed as H3
    inplay, events, g2s = load_common()
    by_game = {gid: g.sort_values("timestamp") for gid, g in inplay.groupby("game_id")}
    per = H3.process_events(by_game, events)
    ev = events[["game_id", "wallclock_ts", "is_high_info"]].rename(columns={"wallclock_ts": "event_ts"})
    per = per.merge(ev, on=["game_id", "event_ts"], how="left").drop_duplicates(["game_id", "event_ts"])
    per["series"] = per["game_id"].map(g2s)
    print("\n--- H3 reaction speed (disjoint contrast: high-info minus other) ---")
    for col in ("half_life_a", "half_life_b"):
        d = per.dropna(subset=[col, "is_high_info"])
        hi = d[d["is_high_info"].astype(bool)]
        lo = d[~d["is_high_info"].astype(bool)]
        v, c = two_group_contrib(hi[col].to_numpy(), hi["series"].to_numpy(),
                                 lo[col].to_numpy(), lo["series"].to_numpy())
        res[f"h3_{col}_meangap"] = cluster_infer(v, c, B, seed,
                                                 f"H3 {col} mean gap (hi-other)")
        print(f"      medians: all={d[col].median():.1f}s  hi={hi[col].median():.1f}s  "
              f"other={lo[col].median():.1f}s  n_hi={len(hi)} n_other={len(lo)}")


def two_group_contrib(a_vals, a_cl, b_vals, b_cl):
    """Per-observation contributions whose mean equals mean(A) - mean(B),
    so the shared cluster machinery applies to a two-group difference."""
    N = len(a_vals) + len(b_vals)
    v = np.r_[np.asarray(a_vals, float) * N / len(a_vals),
              -np.asarray(b_vals, float) * N / len(b_vals)]
    return v, np.r_[np.asarray(a_cl), np.asarray(b_cl)]


def run_h4(B, seed, res):
    """Trigger construction copied line-for-line from h4_fade_the_move.main()."""
    import h4_fade_the_move as H4
    inplay, events, g2s = load_common()
    by_game = {gid: g.sort_values("timestamp").reset_index(drop=True)
               for gid, g in inplay.groupby("game_id")}
    eps = inplay["abs_diff"].quantile(0.90)
    nxt = {gid: sorted(g["wallclock_ts"].tolist()) for gid, g in events.groupby("game_id")}

    event_trig = []
    for _, ev in events.iterrows():
        gid, ets = ev["game_id"], ev["wallclock_ts"]
        g = by_game.get(gid)
        if g is None:
            continue
        w = g[(g["timestamp"] > ets) & (g["timestamp"] < ets + 30) & (g["abs_diff"] > eps)]
        for _, row in w.iterrows():
            event_trig.append((gid, row["timestamp"], row["market_p"], -1 if row["diff"] > 0 else 1))
    diff_df = inplay[inplay["abs_diff"] > eps]
    diff_trig = [(r.game_id, r.timestamp, r.market_p, (-1 if r.diff > 0 else 1)) for r in diff_df.itertuples()]
    print(f"\n--- H4 fade-the-move (eps={eps:.4f}, fee={H4.FEE}) ---")
    print(f"  triggers: event {len(event_trig):,}  diff {len(diff_trig):,}")

    for tag, trig in (("event", event_trig), ("diff", diff_trig)):
        for period in list(H4.HOLDING_PERIODS) + ["to_next_event"]:
            pnl, cl = [], []
            for gid, ets, entry, direction in trig:
                g = by_game.get(gid)
                if g is None:
                    continue
                if period == "to_next_event":
                    later = [t for t in nxt.get(gid, []) if t > ets]
                    ex = H4.exit_at_next_event(g, ets, min(later) if later else None)
                else:
                    ex = H4.exit_at(g, ets, H4.HOLDING_PERIODS[period])
                if ex is None:
                    continue
                pnl.append(direction * (ex - entry)); cl.append(g2s.get(gid))
            if not pnl:
                continue
            pnl = np.asarray(pnl, float); cl = np.asarray(cl)
            res[f"h4_{tag}_{period}_hit"] = cluster_infer(
                (pnl > 0).astype(float) - 0.5, cl, B, seed, f"H4 {tag}/{period} hit-0.5")
            res[f"h4_{tag}_{period}_net"] = cluster_infer(
                pnl - H4.FEE, cl, B, seed, f"H4 {tag}/{period} net P/L")


def run_h2(B, seed, res):
    """Anchor construction copied from h2_disequilibrium.run_for_eps():
    random anchors are uniform over each game's tick-time range, matched in
    count to that game's scoring events, with the script's own seed 123."""
    inplay, events, g2s = load_common()
    print("\n--- H2 disequilibrium (post-event minus matched random anchors, 60s) ---")
    for lab, eps in (("dynamic_p90", float(inplay["abs_diff"].quantile(.90))),
                     ("fixed_0.05", 0.05), ("fixed_0.10", 0.10)):
        ip = inplay.copy()
        ip["is_diseq"] = ip["abs_diff"] > eps
        by_game = {gid: g.sort_values("timestamp").reset_index(drop=True)
                   for gid, g in ip.groupby("game_id")}
        RNG2 = np.random.default_rng(123)
        ev_anchors = list(zip(events["game_id"], events["wallclock_ts"]))
        rnd_anchors = []
        for gid, g in ip.groupby("game_id"):
            k = int((events["game_id"] == gid).sum())
            if k == 0 or len(g) == 0:
                continue
            lo, hi = g["timestamp"].min(), g["timestamp"].max() - 60
            if hi <= lo:
                continue
            rnd_anchors.extend((gid, float(t)) for t in RNG2.uniform(lo, hi, size=k))

        def dens(anchors):
            vals, cls = [], []
            for gid, ts0 in anchors:
                g = by_game.get(gid)
                if g is None:
                    continue
                m = (g["timestamp"] >= ts0) & (g["timestamp"] < ts0 + 60)
                if m.sum() == 0:
                    continue
                vals.append(float(g.loc[m, "is_diseq"].mean())); cls.append(g2s.get(gid))
            return vals, cls

        pv, pc = dens(ev_anchors); rv, rc = dens(rnd_anchors)
        v, c = two_group_contrib(pv, pc, rv, rc)
        print(f"      windows: post-event {len(pv):,} (mean {np.mean(pv):.4f})  "
              f"random {len(rv):,} (mean {np.mean(rv):.4f})")
        res[f"h2_{lab}"] = cluster_infer(v, c, B, seed, f"H2 density diff {lab}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--B", type=int, default=9999)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--only", default=None, choices=["h2", "h3", "h4"])
    a = ap.parse_args()
    p = W5 / "w8_h234_reimpl.json"
    # merge into any existing results: --only h4 must not wipe H2/H3 (it did, once)
    res = {}
    if p.exists():
        try:
            with open(p) as f:
                res = json.load(f)
        except Exception:
            res = {}
    if a.only in (None, "h3"):
        run_h3(a.B, a.seed, res)
    if a.only in (None, "h2"):
        run_h2(a.B, a.seed, res)
    if a.only in (None, "h4"):
        run_h4(a.B, a.seed, res)
    with open(p, "w") as f:
        json.dump(res, f, indent=2)
    print(f"\nwrote {p} ({len(res)} quantities)")
