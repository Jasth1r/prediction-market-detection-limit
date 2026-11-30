# -*- coding: utf-8 -*-
"""Analyses added for v1.6, after a second referee-style read (of v1.5) -> data/w5_v15/v16_extra.json.

v1.5 held H1 to a series-level standard and then made several new claims on weaker footing. Each block
here supplies the contrast or control that a claim needed:

  paired_models   model-versus-model Brier differences on the same ticks / game-clock marks, series level
                  (v1.5 said one postseason cannot tell reasonable models apart; it can)
  weighting       paired differences between the three weightings, and the path from one to the next
                  (ticks -> ticks while the clock can run -> games weighted equally -> game-clock marks),
                  with the price at the marks read 5 and 10 s later
  series          the 15 series' contributions, leave-one-series-out, an exact sign-flip P value, a t test on
                  series means, the jackknife standard error
  design          series needed to detect stated effect sizes (not the observed estimate)
  h2              H2 against a comparator that is not a random draw: all in-play time outside the 60 s after a score
  h3              the half-life contrast as the target is moved nearer the event; differences between the scaled
                  average price paths at more horizons
  h4              the rule re-implemented in vectorised form (it must reproduce the published trades): the criterion
                  as written (point estimates) and with series-level inference; entry at the next trade; events shown
                  5 s late; both; a matched "fair" hit rate; for v1 and for the closed form as reference
  bounce          a Roll-type estimate of the half-spread from the first-order autocovariance of price changes

Read-only against every existing file. Usage (repo root):  <venv python> nba_scrapers/_v16_extra.py
"""
import itertools, json, sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

T = V.ROOT / "data/w5_v15"
LAGT = V.ROOT / "data/w5_v15_lag5"
K4 = ("v1", "v2", "stern", "stern2")
FEE, HOLDS = 0.005, {"1min": 60, "5min": 300, "10min": 600}
slim = lambda r: {k: r[k] for k in ("effect", "n", "G", "SE", "SE_jack", "p_rad", "p_webb", "ci_wcb", "MDE80", "effect_over_mde")}


def jack(St, nt, S2=None, n2=None):
    """Leave-one-cluster-out SE of a ratio mean, or of the difference of two ratio means over the same clusters."""
    G = len(St)
    f = lambda S, n, i: (S.sum() - S[i]) / (n.sum() - n[i])
    loo = np.array([f(St, nt, i) - (f(S2, n2, i) if S2 is not None else 0.0) for i in range(G)])
    return float(np.sqrt((G - 1) / G * ((loo - loo.mean()) ** 2).sum())), loo


def main():
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    hw = ip.groupby("game_id")["home_wins_final"].first()
    y = ip["home_wins_final"].to_numpy(float)
    bm = (ip["market_p"].to_numpy(float) - y) ** 2
    P = {k: (ip["model_p"].to_numpy(float) if k == "v1" else bench.predict(k, ip)) for k in K4}
    ser = ip["series"].to_numpy()
    out = {"tree": "data/w5_v15"}

    grid = V.clock_marks(pbp, np.arange(2870, 0, -10)).merge(uni, on="game_id", how="left")
    grid["series"] = grid["game_id"].map(g2s); grid["y"] = grid["game_id"].map(hw).astype(float)
    PG = {k: bench.predict(k, grid) for k in K4}
    g0 = V.price_at(joint, grid); yg = g0["y"].to_numpy(); bmg = (g0["market_p"].to_numpy() - yg) ** 2; serg = g0["series"].to_numpy()

    # ------------------------------------------------------------------ model versus model
    pm = {"tick": {}, "game_clock": {}}
    for a_, b_ in itertools.combinations(K4, 2):
        pm["tick"][f"{a_}_minus_{b_}"] = slim(V.infer((P[a_] - y) ** 2 - (P[b_] - y) ** 2, ser))
        pm["game_clock"][f"{a_}_minus_{b_}"] = slim(V.infer((PG[a_] - yg) ** 2 - (PG[b_] - yg) ** 2, serg))
    out["paired_models"] = pm

    # ------------------------------------------------------------------ weighting: which ticks, and paired differences
    ev = pbp[["game_id", "event_ts", "seconds_remaining", "period"]].sort_values("event_ts", kind="stable")
    L = ip[["game_id", "timestamp"]].sort_values("timestamp", kind="stable").reset_index()
    nx = pd.merge_asof(L, ev.rename(columns={"seconds_remaining": "sr_next", "period": "per_next", "event_ts": "ts_next"}), left_on="timestamp", right_on="ts_next",
                       by="game_id", direction="forward", allow_exact_matches=False).set_index("index").reindex(ip.index)
    pv = pd.merge_asof(L, ev.rename(columns={"period": "per_prev", "event_ts": "ts_prev"}), left_on="timestamp", right_on="ts_prev", by="game_id", direction="backward").set_index("index").reindex(ip.index)
    run = ((nx["sr_next"] < ip["seconds_remaining"]) & (nx["per_next"] == pv["per_prev"])).to_numpy()        # the clock moves before the next event, same period
    gid = ip["game_id"].to_numpy()
    game_ser = ip.groupby("game_id")["series"].first()

    def sums(a, mask=None, per_game=False):
        d = pd.DataFrame({"a": a, "g": gid, "s": ser})
        if mask is not None:
            d = d[mask]
        if per_game:
            gm = d.groupby("g")["a"].mean()
            return V.csums(gm.to_numpy(), game_ser.reindex(gm.index).to_numpy())
        return V.csums(d["a"].to_numpy(), d["s"].to_numpy())

    rng = np.random.default_rng(16)
    idx = rng.integers(0, 15, size=(9999, 15))
    W = {"share_of_ticks_while_clock_can_run": float(run.mean()), "steps": {}, "paired": {}, "game_clock_price_later": {}}
    for k in K4:
        a = (P[k] - y) ** 2 - bm; ag = (PG[k] - yg) ** 2 - bmg
        S = {"tick": sums(a), "tick_clock_running": sums(a, run), "game_equal": sums(a, per_game=True), "game_equal_clock_running": sums(a, run, True), "game_clock": V.csums(ag, serg)}
        assert all(list(v[2]) == list(S["tick"][2]) for v in S.values())
        W["steps"][k] = {n: {"effect": float(v[0].sum() / v[1].sum()), "SE_jack": jack(v[0], v[1])[0], "n": int(v[1].sum())} for n, v in S.items()}
        W["paired"][k] = {}
        for a_, b_ in (("tick", "game_equal"), ("tick", "game_clock"), ("game_equal", "game_clock"), ("tick", "tick_clock_running"), ("tick_clock_running", "game_clock")):
            (S1, n1, _), (S2, n2, _) = S[a_], S[b_]
            d = S1.sum() / n1.sum() - S2.sum() / n2.sum()
            se, _ = jack(S1, n1, S2, n2)
            db = S1[idx].sum(1) / n1[idx].sum(1) - S2[idx].sum(1) / n2[idx].sum(1)
            W["paired"][k][f"{a_}_minus_{b_}"] = {"diff": float(d), "SE_jack": se, "t": float(d / se), "p_t14": float(2 * stats.t.sf(abs(d / se), 14)),
                                                 "ci_pairs_boot": [float(np.percentile(db, 2.5)), float(np.percentile(db, 97.5))]}
    for lag in (5, 10):
        gl = V.price_at(joint, grid.assign(t=grid["t"] + lag)); bl = (gl["market_p"].to_numpy() - yg) ** 2
        W["game_clock_price_later"][str(lag)] = {k: slim(V.infer((PG[k] - yg) ** 2 - bl, serg)) for k in K4}
    out["weighting"] = W

    # ------------------------------------------------------------------ the 15 series; robustness of the primary test
    a1 = (P["v1"] - y) ** 2 - bm
    S, n, lab = V.csums(a1, ser); N = n.sum(); ab = S.sum() / N; dev = S - n * ab
    full = V.infer_sums(S, n)
    games = ip.groupby("series")["game_id"].nunique().reindex(lab)
    rows = [{"series": str(lab[i]), "games": int(games.iloc[i]), "ticks": int(n[i]), "tick_share": float(n[i] / N), "mean_difference": float(S[i] / n[i]),
             "contribution": float(S[i] / N), "share_of_variance": float(dev[i] ** 2 / (dev ** 2).sum())} for i in range(len(S))]
    loso = []
    for i in range(len(S)):
        m = np.ones(len(S), bool); m[i] = False
        r = V.infer_sums(S[m], n[m]); loso.append({"dropped": str(lab[i]), "effect": r["effect"], "SE": r["SE"], "MDE80": r["MDE80"], "p_rad": r["p_rad"]})
    signs = np.array(list(itertools.product([-1.0, 1.0], repeat=len(S))))                 # all 32,768 sign patterns: the exact wild (Rademacher) bootstrap-t
    tb = V._tstats(signs * S, n, N); t_obs = ab / (np.sqrt((dev ** 2).sum()) / N)
    means = S / n; G = len(S)
    im_t = means.mean() / (means.std(ddof=1) / np.sqrt(G))
    top3 = sorted(rows, key=lambda r: -r["share_of_variance"])[:3]
    out["series"] = {"rows": rows, "top3_share_of_variance": float(sum(r["share_of_variance"] for r in top3)), "top3": [r["series"] for r in top3],
                     "leave_one_series_out": {"rows": loso, "effect_range": [min(r["effect"] for r in loso), max(r["effect"] for r in loso)],
                                              "mde_range": [min(r["MDE80"] for r in loso), max(r["MDE80"] for r in loso)], "p_range": [min(r["p_rad"] for r in loso), max(r["p_rad"] for r in loso)],
                                              "mde_min_without": min(loso, key=lambda r: r["MDE80"])["dropped"], "mde_max_without": max(loso, key=lambda r: r["MDE80"])["dropped"]},
                     "exact_signflip_p": float((np.abs(tb) >= abs(t_obs) - 1e-12).mean()), "sign_patterns": int(len(signs)),
                     "series_means_t_test": {"mean": float(means.mean()), "t": float(im_t), "p": float(2 * stats.t.sf(abs(im_t), G - 1))},
                     "SE": {"CR0": full["SE_cr0"], "CR1": full["SE"], "jackknife": full["SE_jack"]}, "MDE80": {"CR1": full["MDE80"], "jackknife": full["MDE80_jack"], "chi2_range": full["MDE80_range_chi2"]},
                     "p_rad": full["p_rad"]}

    # ------------------------------------------------------------------ series needed for stated effect sizes
    skill = float(y.mean() * (1 - y.mean()) - bm.mean())
    se_pair = pm["tick"]["v1_minus_stern2"]["SE"]
    effects = {"0.005": 0.005, "0.010": 0.010, "10pct_of_skill": 0.10 * skill, "25pct_of_skill": 0.25 * skill}
    out["design"] = {"market_skill_tick": skill, "games_per_series": float(ip["game_id"].nunique() / 15),
                     "market_vs_v1": {k: V.clusters_for_power(15, full["SE"], e) for k, e in effects.items()},
                     "v1_vs_closed_form": {k: V.clusters_for_power(15, se_pair, e) for k, e in effects.items()}, "effects": effects}

    # ------------------------------------------------------------------ H2 against a fixed comparator, H3 targets, H4, bounce
    events = V.events()
    out["h2"] = h2_fixed(ip, events, bench, ser)
    out["h3"] = h3_blocks(ip, joint, events, g2s)
    out["h4"] = h4_blocks(ip, events, bench, g2s)
    out["bounce"] = bounce(ip, bm)
    (T / "v16_extra.json").write_text(json.dumps(out, indent=1, default=float))
    report(out)


# ====================================================================================================== H2
def h2_fixed(ip, events, bench, ser):
    """Share of ticks with |price - reference| above the 90th percentile, in the 60 s after each scoring event, against the same
    game's share over all in-play ticks that are not within 60 s after any scoring event."""
    res = {}
    ts_by = {g: np.sort(d["event_ts"].to_numpy()) for g, d in events.groupby("game_id")}
    for ref in ("v1", "stern2"):
        mp = ip["model_p"].to_numpy(float) if ref == "v1" else bench.predict("stern2", ip)
        ad = np.abs(ip["market_p"].to_numpy() - mp); eps = float(np.quantile(ad, 0.90))
        vals, cls, post_share = [], [], []
        for g, d in ip.assign(dq=(ad > eps)).groupby("game_id", sort=False):
            d = d.sort_values("timestamp"); t = d["timestamp"].to_numpy(); dq = d["dq"].to_numpy(float); et = ts_by.get(g, np.array([]))
            if not len(et):
                continue
            j = np.searchsorted(et, t, "right") - 1                              # last scoring event at or before the tick
            post = (j >= 0) & (t < et[np.clip(j, 0, None)] + 60)
            if post.all() or not post.any():
                continue
            base = dq[~post].mean(); post_share.append(post.mean())
            lo, hi = np.searchsorted(t, et, "left"), np.searchsorted(t, et + 60, "left")
            cs = np.r_[0.0, np.cumsum(dq)]
            ok = hi > lo
            vals.extend(((cs[hi[ok]] - cs[lo[ok]]) / (hi[ok] - lo[ok]) - base).tolist()); cls.extend([d["series"].iloc[0]] * int(ok.sum()))
        r = slim(V.infer(np.array(vals), np.array(cls)))
        r.update(eps_p90=eps, windows=len(vals), mean_share_of_ticks_in_post_windows=float(np.mean(post_share)))
        res[ref] = r
    return res


# ====================================================================================================== H3
def h3_blocks(ip, joint, events, g2s):
    G = {g: (d["timestamp"].to_numpy(), d["market_p"].to_numpy()) for g, d in ip.sort_values("timestamp").groupby("game_id")}
    fg = events[(~events["is_ft"]) & events["pts"].isin([2, 3])]
    rows = []
    for g, ets, pts, hi in zip(fg["game_id"], fg["event_ts"], fg["pts"], fg["is_high_info"]):
        ts, p = G[g]; i0 = np.searchsorted(ts, ets, "left")
        if i0 >= len(ts):
            continue
        r = {"series": g2s[g], "three": pts == 3, "hi": bool(hi)}
        for H in (15, 30, 60, 120, 300):
            iH = np.searchsorted(ts, ets + H, "left")
            if iH >= len(ts):
                r[H] = np.nan; continue
            p0, tg = p[i0], p[iH]; mid = p0 + 0.5 * (tg - p0)
            w = p[i0:np.searchsorted(ts, ets + H, "right")]
            hit = np.flatnonzero(w >= mid) if tg >= p0 else np.flatnonzero(w <= mid)
            r[H] = float(ts[i0 + hit[0]] - ets) if len(hit) else np.nan
        rows.append(r)
    d = pd.DataFrame(rows)
    tgt = {}
    for H in (15, 30, 60, 120, 300):
        x = d.dropna(subset=[H]); tgt[str(H)] = {}
        for name, flag in (("three_vs_two", "three"), ("hi_vs_other_fg", "hi")):
            a, b = x[x[flag]], x[~x[flag]]
            v, c = V.two_group(a[H].to_numpy(), a["series"].to_numpy(), b[H].to_numpy(), b["series"].to_numpy())
            r = slim(V.infer(v, c))
            r.update(n_a=len(a), n_b=len(b), median_a=float(a[H].median()), median_b=float(b[H].median()), mean_a=float(a[H].mean()), mean_b=float(b[H].mean()),
                     gap_over_mean_b=float(r["effect"] / b[H].mean()))
            tgt[str(H)][name] = r
    # scaled average price paths, 3-point vs 2-point field goals (baseline: last trade at or before 60 s ahead of the stamp; no post-game trades)
    last = ip.groupby("game_id")["timestamp"].max()
    jj = joint[joint["timestamp_utc"] <= joint["game_id"].map(last)]
    offs = [-60, 5, 10, 15, 20, 30, 60, 120]
    q = fg[["game_id", "event_ts", "pts", "sgn"]].reset_index(drop=True)
    px = np.column_stack([V.price_at(jj, q.assign(t=q["event_ts"] + o))["market_p"].to_numpy() for o in offs])
    ok = ~np.isnan(px).any(axis=1)
    ch = (px[ok, 1:] - px[ok, :1]) * q.loc[ok, "sgn"].to_numpy()[:, None]
    s_ = q.loc[ok, "game_id"].map(g2s).to_numpy(); three = (q.loc[ok, "pts"] == 3).to_numpy()
    labs = np.unique(s_)
    def csum(mask):
        return np.vstack([ch[mask & (s_ == l)].sum(axis=0) for l in labs]), np.array([(mask & (s_ == l)).sum() for l in labs], float)
    (S3, n3), (S2, n2) = csum(three), csum(~three)
    R = lambda S, n: (S.sum(0) / n.sum())[:-1] / (S.sum(0) / n.sum())[-1]
    d_obs = R(S3, n3) - R(S2, n2)
    rng = np.random.default_rng(3); bs = []
    for _ in range(1999):
        i = rng.integers(0, len(labs), len(labs)); bs.append(R(S3[i], n3[i]) - R(S2[i], n2[i]))
    bs = np.array(bs)
    paths = {str(o): {"R_three": float(R(S3, n3)[k]), "R_two": float(R(S2, n2)[k]), "diff": float(d_obs[k]), "ci95": [float(np.percentile(bs[:, k], 2.5)), float(np.percentile(bs[:, k], 97.5))]}
             for k, o in enumerate(offs[1:-1])}
    return {"target_horizon": tgt, "path_differences": paths, "n_three": int(three.sum()), "n_two": int((~three).sum())}


# ====================================================================================================== H4
def h4_blocks(ip, events, bench, g2s):
    lag = pd.read_parquet(LAGT / "inplay_subset.parquet")
    assert (lag["game_id"].to_numpy() == ip["game_id"].to_numpy()).all() and (lag["timestamp"].to_numpy() == ip["timestamp"].to_numpy()).all()
    ref_p = {("v1", 0): ip["model_p"].to_numpy(float), ("stern2", 0): bench.predict("stern2", ip), ("v1", 5): lag["model_p"].to_numpy(float), ("stern2", 5): bench.predict("stern2", lag)}
    order = np.lexsort((ip["timestamp"].to_numpy(), ip["game_id"].to_numpy()))
    gid = ip["game_id"].to_numpy()[order]; ts = ip["timestamp"].to_numpy()[order]; mp = ip["market_p"].to_numpy(float)[order]; sr = ip["seconds_remaining"].to_numpy(float)[order]
    starts = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]]); ends = np.r_[starts[1:], len(gid)]
    bounds = {gid[s]: (s, e) for s, e in zip(starts, ends)}
    ev_ts = {g: np.sort(d["event_ts"].to_numpy()) for g, d in events.groupby("game_id")}
    series_of = np.array([g2s[g] for g in gid])

    def exits(entry_idx):
        """Exit prices of trades entered at global tick indices entry_idx, for the four holding rules (as h4_fade_the_move)."""
        res = {}
        g_of = gid[entry_idx]
        lo = np.array([bounds[g][0] for g in g_of]); hi = np.array([bounds[g][1] for g in g_of])
        for name, h in HOLDS.items():
            j = np.array([s + np.searchsorted(ts[s:e], ts[i] + h, "left") for i, s, e in zip(entry_idx, lo, hi)])
            res[name] = mp[np.minimum(j, hi - 1)]
        j = []
        for i, s, e, g in zip(entry_idx, lo, hi, g_of):
            et = ev_ts.get(g, np.array([])); k = np.searchsorted(et, ts[i], "right")
            j.append(s + np.searchsorted(ts[s:e], et[k], "left") if k < len(et) else e - 1)
        res["to_next_event"] = mp[np.minimum(np.array(j), hi - 1)]
        return res

    # a "fair" hit rate: how often the price moves up (down) over each holding rule from ANY in-play tick, by entry price and quarter
    all_idx = np.arange(len(gid)); ex_all = exits(all_idx)
    pbin = np.clip((mp * 10).astype(int), 0, 9); qbin = np.clip((sr // 720).astype(int), 0, 3)
    cell = pbin * 4 + qbin
    fair = {}
    for name, ex in ex_all.items():
        up = pd.Series((ex > mp).astype(float)).groupby(cell).mean().reindex(range(40)).to_numpy(); dn = pd.Series((ex < mp).astype(float)).groupby(cell).mean().reindex(range(40)).to_numpy()
        fair[name] = (up, dn)

    res = {}
    for ref in ("v1", "stern2"):
        res[ref] = {}
        for lg in (0, 5):
            diff = mp - ref_p[(ref, lg)][order]; ad = np.abs(diff); eps = np.quantile(ad, 0.90)
            trig = {"event": [], "diff": np.flatnonzero(ad > eps)}
            for g, (s, e) in bounds.items():
                for t0 in ev_ts.get(g, []):
                    a, b = s + np.searchsorted(ts[s:e], t0, "right"), s + np.searchsorted(ts[s:e], t0 + 30, "left")
                    w = np.arange(a, b); trig["event"].append(w[ad[w] > eps])
            trig["event"] = np.concatenate(trig["event"]) if len(trig["event"]) else np.array([], int)
            for shift in (False, True):
                cells = {}
                for tag, ti in trig.items():
                    direction = np.where(diff[ti] > 0, -1.0, 1.0)
                    ent = ti
                    if shift:                                                  # enter at the next trade of the same game
                        keep = np.array([i + 1 < bounds[gid[i]][1] for i in ti]); ent, direction = ti[keep] + 1, direction[keep]
                    ex = exits(ent); cl = series_of[ent]
                    for name, xp in ex.items():
                        pnl = direction * (xp - mp[ent]); hit = (pnl > 0).astype(float)
                        h_, n_ = V.infer(hit - 0.5, cl), V.infer(pnl - FEE, cl)
                        c = {"n_trades": int(len(pnl)), "hit_rate": float(hit.mean()), "gross_avg_pnl": float(pnl.mean()), "net_avg_pnl": float(pnl.mean() - FEE),
                             "hit_p": h_["p_rad"], "hit_ci": [0.5 + v for v in h_["ci_wcb"]], "net_ci": n_["ci_wcb"], "net_p": n_["p_rad"],
                             "criterion_as_written": bool(hit.mean() > 0.5 and pnl.mean() - FEE > 0),
                             "criterion_gross_as_written": bool(hit.mean() > 0.5 and pnl.mean() > 0),
                             "criterion_with_inference": bool(h_["effect"] > 0 and h_["p_rad"] < 0.05 and n_["ci_wcb"][0] > 0)}
                        if not shift and lg == 0:
                            up, dn = fair[name]; ce = cell[ent]
                            fh = np.where(direction > 0, up[ce], dn[ce]); x = V.infer(hit - fh, cl)
                            c.update(fair_hit_rate=float(np.nanmean(fh)), hit_minus_fair=slim(x), share_backing_side_below_half=float(np.mean(np.where(direction > 0, mp[ent], 1 - mp[ent]) < 0.5)),
                                     mean_price_of_side_backed=float(np.mean(np.where(direction > 0, mp[ent], 1 - mp[ent]))))
                        cells[f"{tag}_{name}"] = c
                key = ("events_5s_late" if lg else "as_specified") + ("_next_trade_entry" if shift else "")
                res[ref][key] = {"eps_p90": float(eps), "cells": cells, "n_as_written": sum(c["criterion_as_written"] for c in cells.values()),
                                 "n_gross_as_written": sum(c["criterion_gross_as_written"] for c in cells.values()),
                                 "n_with_inference": sum(c["criterion_with_inference"] for c in cells.values()),
                                 "n_net_positive": sum(c["net_avg_pnl"] > 0 for c in cells.values())}
    return res


# ====================================================================================================== bounce
def bounce(ip, bm):
    """Roll-type half-spread per game: sqrt(-cov(dp_t, dp_{t-1})) on consecutive in-play ticks; its square is what bounce adds to a Brier score."""
    rows = []
    for g, d in ip.sort_values("timestamp").groupby("game_id"):
        dp = np.diff(d["market_p"].to_numpy())
        if len(dp) < 50:
            continue
        cov = float(np.cov(dp[1:], dp[:-1])[0, 1])
        rows.append({"game_id": g, "ticks": len(d), "autocov": cov, "half_spread": float(np.sqrt(-cov)) if cov < 0 else 0.0})
    r = pd.DataFrame(rows); w = r["ticks"] / r["ticks"].sum()
    return {"games": int(len(r)), "games_with_negative_autocovariance": int((r["autocov"] < 0).sum()), "half_spread_cents": {"median": float(100 * r["half_spread"].median()), "p25": float(100 * r["half_spread"].quantile(.25)),
            "p75": float(100 * r["half_spread"].quantile(.75)), "max": float(100 * r["half_spread"].max())},
            "added_to_market_brier_tick_weighted": float((w * r["half_spread"] ** 2).sum()), "market_brier": float(bm.mean())}


def report(o):
    f = lambda r: f"{r['effect']:+.5f} [{r['ci_wcb'][0]:+.4f},{r['ci_wcb'][1]:+.4f}] P={r['p_rad']:.3f} MDE={r['MDE80']:.4f}"
    print("paired models (ticks):"); [print(f"  {k:18s} {f(v)}") for k, v in o["paired_models"]["tick"].items()]
    print("paired models (game clock):"); [print(f"  {k:18s} {f(v)}") for k, v in o["paired_models"]["game_clock"].items()]
    w = o["weighting"]; print(f"weighting: {100 * w['share_of_ticks_while_clock_can_run']:.1f}% of ticks fall where the clock runs before the next event")
    for k in ("v1", "stern2"):
        print(f"  {k}: " + " -> ".join(f"{n} {v['effect']:+.5f}" for n, v in w["steps"][k].items()))
        print("     " + "; ".join(f"{n}: {v['diff']:+.5f} (t {v['t']:.2f}, P {v['p_t14']:.2f})" for n, v in w["paired"][k].items()))
    s = o["series"]; print(f"series: top3 {s['top3']} carry {100 * s['top3_share_of_variance']:.0f}% of variance; LOSO effect {s['leave_one_series_out']['effect_range']}, MDE {s['leave_one_series_out']['mde_range']}; "
                           f"exact P {s['exact_signflip_p']:.4f} (wild {s['p_rad']}); series-means t {s['series_means_t_test']}")
    print("design:", {k: {a: round(b) for a, b in v.items()} for k, v in o["design"].items() if isinstance(v, dict) and k != "effects"})
    print("H2 fixed comparator:", {k: f(v) for k, v in o["h2"].items()})
    print("H3 target horizon:", {H: {n: (round(v["effect"], 2), round(v["p_rad"], 4), v["median_a"], v["median_b"]) for n, v in d.items()} for H, d in o["h3"]["target_horizon"].items()})
    print("H3 path differences:", {k: (round(v["diff"], 3), [round(x, 3) for x in v["ci95"]]) for k, v in o["h3"]["path_differences"].items()})
    for ref, d in o["h4"].items():
        for key, v in d.items():
            print(f"H4 {ref:6s} {key:34s} as written {v['n_as_written']}/8 (gross {v['n_gross_as_written']}/8), with inference {v['n_with_inference']}/8, net>0 {v['n_net_positive']}/8")
        c = d["as_specified"]["cells"]
        print("   hit vs fair:", {k: (round(x["hit_rate"], 3), round(x["fair_hit_rate"], 3), round(x["hit_minus_fair"]["p_rad"], 3), x["n_trades"]) for k, x in c.items()})
    print("bounce:", o["bounce"])


if __name__ == "__main__":
    main()
