# -*- coding: utf-8 -*-
"""Supporting quantities the manuscript still carried from the 54-game V2-only sample («54g»),
and the inputs of Figures 3, 8, 11 and 14.

The original W8 scripts (data/w8/*.json) are not on this machine, so each block is a
re-implementation from the paper's own description. Run it on the V2-only tree first: that run
prints every quantity next to the value the paper published, which is the only validation
available. Blocks:

  h1     wild-bootstrap weight agreement at B = 999; BCa diagnostics (z0, acceleration, fraction below)
  ot     fourth-quarter ticks the clock field cannot separate from overtime
  h3     median-gap intervals (flat vs series-clustered), disjoint contrast, leave-one-series-out,
         leave-one-team-out, CI widths by resampling unit, overshoot intervals, and the
         timing-and-density confound check
  h4     exit-rule audit and leave-one-team-out for the event/to-next-event cell
  test   v2's Brier gain by time slice on the 2024-25 test season (sample-independent; Figure 8)
  power  simulated power of the series-level wild cluster bootstrap-t (Figure 14)

Usage (repo root):
  poly_data/.venv/bin/python nba_scrapers/_v13_supplement.py --tree data/w5 --out data/w5_v1full/v13_supplement_v2only_gate.json
  poly_data/.venv/bin/python nba_scrapers/_v13_supplement.py --tree data/w5_v1full
"""
import argparse, contextlib, io, json, sys
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _w8_h234 as W
import h3_reaction_speed as H3
import h4_fade_the_move as H4

ROOT = Path(__file__).resolve().parent.parent
MODELS = ROOT / "data/models"
B = 9999
PUBLISHED = {   # V2-only values quoted in the manuscript, for the gate printout
    "h1.weights_b999_diff": 0.024, "h1.bca.game": (0.0006, 0.0111, 0.5003), "h1.bca.series": (0.0332, 0.0412, 0.5133),
    "ot.ambiguous_ticks": 4913,
    "h3.a.median_gap_series_ci": ([15, 28], 1.3), "h3.b.median_gap_series_ci": ([12, 21], 1.1),
    "h3.a.disjoint": 26.0, "h3.b.disjoint": 22.0, "h3.a.loso": [18.0, 21.5], "h3.b.loso": [16.0, 18.0],
    "h3.a.loto_pmax": 0.0216, "h3.b.loto_pmax": 0.0045,
    "h3.confound.q4_share_hi_other": (22.8, 25.1), "h3.confound.gap": 2.0, "h3.a.cells": "9/9", "h3.b.cells": "11/11",
    "h3.a.retained": 93, "h3.b.retained": 97, "h3.a.adj_p": "0.0007-0.0008", "h3.b.adj_p": "0.0005-0.0006",
    "h3.overshoot.ratio_range": (2.5, 5.4), "h3.overshoot.upper_max": 0.039,
    "h4.fallback_share": 3.3, "h4.hit_all": 0.5639, "h4.hit_clean": 0.5789, "h4.loto_pmax": 0.0237,
    "test.gain_pct": [2.89, 3.45, 9.14, 17.76, 24.54, 26.98], "test.gain_pct_no_ot_range": (3.19, 33.04), "test.overall": 0.00444,
}


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def sums(a, cid):
    order = np.argsort(cid, kind="stable")
    a, cid = np.asarray(a, float)[order], np.asarray(cid)[order]
    idx = np.flatnonzero(np.r_[True, cid[1:] != cid[:-1]])
    return np.add.reduceat(a, idx), np.diff(np.r_[idx, len(a)]).astype(float), cid[idx]


def teams_of(series):
    return sorted({t for s in set(series) for t in s.split("-")})


# ------------------------------------------------------------------------------------------- H1
def h1_block(ip, g2s):
    y = ip["home_wins_final"].to_numpy(float)
    a = (ip["model_p"].to_numpy() - y) ** 2 - (ip["market_p"].to_numpy() - y) ** 2
    ser, gam = ip["game_id"].map(g2s).to_numpy(), ip["game_id"].to_numpy()
    r999 = quiet(W.cluster_infer, a, ser, 999, 42, "h1")
    out = {"weights_b999": {"p_rad": r999["p_rad"], "p_webb": r999["p_webb"], "diff": abs(r999["p_rad"] - r999["p_webb"])}, "bca": {}}
    for lab, cid in (("game", gam), ("series", ser)):
        S, n, _ = sums(a, cid)
        G, N, abar = len(S), n.sum(), S.sum() / n.sum()
        draw = np.random.default_rng(42).integers(0, G, size=(B, G))
        means = S[draw].sum(axis=1) / n[draw].sum(axis=1)
        frac = float((means < abar).mean())
        jk = (S.sum() - S) / (N - n)
        d = jk.mean() - jk
        out["bca"][lab] = {"G": G, "z0": float(stats.norm.ppf(frac)), "acceleration": float((d ** 3).sum() / (6 * (d ** 2).sum() ** 1.5)),
                           "frac_below": frac}
    return out, a, ser


def ot_block(ip, pbp):
    """Ticks whose clock reading is compatible with both the fourth quarter and an overtime period:
    fourth-quarter ticks (fewer than 720 s) of games that reached a fifth period."""
    ot = set(pbp.loc[pbp["period"] >= 5, "game_id"])
    q4 = ip[ip["seconds_remaining"] < 720]
    g = q4["game_id"].isin(ot)
    return {"ot_games": int(len(ot & set(ip["game_id"]))), "q4_ticks": int(len(q4)), "q4_ticks_in_ot_games": int(g.sum()),
            "q4_ticks_in_ot_games_le300": int((g & (q4["seconds_remaining"] <= 300)).sum()),
            "share_of_q4": float(g.mean())}


# ------------------------------------------------------------------------------------------- H3
def h3_events(ip, events, g2s):
    by_game = {gid: g.sort_values("timestamp") for gid, g in ip.groupby("game_id")}
    per = H3.process_events(by_game, events)
    # Labels are attached by position, not by a join on (game, second): several scoring events can share
    # a wallclock second, and a join on that key multiplies rows (the paper's fifth silent defect).
    last = {gid: g["timestamp"].iloc[-1] for gid, g in by_game.items()}
    e = events[events["game_id"].isin(last) & (events["wallclock_ts"] <= events["game_id"].map(last))]
    assert len(e) == len(per) and (e["wallclock_ts"].to_numpy() == per["event_ts"].to_numpy()).all()
    per["is_high_info"], per["secrem"] = e["is_high_info"].to_numpy(), e["seconds_remaining"].to_numpy()
    per["series"] = per["game_id"].map(g2s)
    ts = {gid: g["timestamp"].to_numpy(np.float64) for gid, g in by_game.items()}
    n60, gap60 = [], []
    for gid, t0 in zip(per["game_id"], per["event_ts"]):
        t = ts[gid]
        w = t[np.searchsorted(t, t0, "left"):np.searchsorted(t, t0 + 60, "right")]
        n60.append(len(w)); gap60.append(float(np.median(np.diff(w))) if len(w) > 1 else np.nan)
    per["n60"], per["gap60"] = n60, gap60
    per["hi"] = per["is_high_info"].astype(bool)
    return per


def boot_flat(vals_fn, n, seed, nb=B):
    rng = np.random.default_rng(seed)
    return np.array([vals_fn(rng.integers(0, n, n)) for _ in range(nb)])


def boot_cluster(parts, stat, seed, nb=B):
    """parts: list of per-cluster tuples of arrays; stat(concatenated tuple) -> float."""
    rng, G, k = np.random.default_rng(seed), len(parts), len(parts[0])
    out = np.empty(nb)
    for b in range(nb):
        pick = rng.integers(0, G, G)
        out[b] = stat(tuple(np.concatenate([parts[i][j] for i in pick]) for j in range(k)))
    return out


def ci(x):
    return [float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5))]


def wcb_ols(y, x, Z, cl, seed):
    """Coefficient on x in y ~ x + Z, CR0 cluster-robust t, wild cluster bootstrap-t with the null imposed."""
    proj = lambda M, v: v - M @ np.linalg.lstsq(M, v, rcond=None)[0]
    xt, yt = proj(Z, x), proj(Z, y)
    sxx = (xt ** 2).sum()
    beta = (xt * yt).sum() / sxx
    order = np.argsort(cl, kind="stable")
    idx = np.flatnonzero(np.r_[True, cl[order][1:] != cl[order][:-1]])
    csum = lambda v: np.add.reduceat(v[order], idx, axis=0)
    se = np.sqrt((csum(xt * (yt - beta * xt)) ** 2).sum()) / sxx
    t_obs = beta / se
    r = yt                                             # restricted residuals: y on Z alone
    gid = np.empty(len(cl), int); gid[order] = np.repeat(np.arange(len(idx)), np.diff(np.r_[idx, len(cl)]))
    ps = {}
    for kind, sd in (("rad", seed + 1), ("webb", seed + 2)):
        rng, ge = np.random.default_rng(sd), 0
        pts = np.array([-1.0, 1.0]) if kind == "rad" else np.array([-np.sqrt(1.5), -1.0, -np.sqrt(.5), np.sqrt(.5), 1.0, np.sqrt(1.5)])
        for lo in range(0, B, 500):
            nb = min(500, B - lo)
            w = rng.choice(pts, size=(nb, len(idx)))[:, gid]            # nb x n
            ys = w * r                                                   # y* minus its Z-fit under H0
            ys = ys - (ys @ Z) @ np.linalg.pinv(Z.T @ Z) @ Z.T           # partial Z out again
            bs = (ys @ xt) / sxx
            u = ys - np.outer(bs, xt)
            sc = np.add.reduceat((u * xt)[:, order], idx, axis=1)
            tb = bs / (np.sqrt((sc ** 2).sum(axis=1)) / sxx)
            ge += int((np.abs(tb) >= abs(t_obs)).sum())
        ps[kind] = (1 + ge) / (B + 1)
    return {"beta": float(beta), "se": float(se), "t": float(t_obs), "p_rad": ps["rad"], "p_webb": ps["webb"]}


def h3_block(per, events, min_cell=20):
    out, teams = {}, teams_of(per["series"])
    eq4, ehi = (events["seconds_remaining"] < 720).to_numpy(), events["is_high_info"].astype(bool).to_numpy()
    for key, col in (("a", "half_life_a"), ("b", "half_life_b")):
        # medians: every scoring event, as h3_reaction_speed.py summarises them (same-second events kept)
        full = per.dropna(subset=[col]).reset_index(drop=True)
        v, hi, ser = full[col].to_numpy(float), full["hi"].to_numpy(), full["series"].to_numpy()
        gap = lambda vv, hh: float(np.median(vv) - np.median(vv[hh]))
        o = {"n": int(len(full)), "n_hi": int(hi.sum()), "median_all": float(np.median(v)), "median_hi": float(np.median(v[hi])),
             "median_other": float(np.median(v[~hi])), "median_gap_all_minus_hi": gap(v, hi),
             "median_gap_disjoint": float(np.median(v[~hi]) - np.median(v[hi]))}
        flat = boot_flat(lambda i: gap(v[i], hi[i]), len(v), 11)
        parts = [(v[ser == s], hi[ser == s]) for s in sorted(set(ser))]
        clus = boot_cluster(parts, lambda t: gap(t[0], t[1].astype(bool)), 12)
        o["median_gap_flat_ci"], o["median_gap_series_ci"] = ci(flat), ci(clus)
        o["median_gap_width_ratio"] = float(np.diff(ci(clus))[0] / np.diff(ci(flat))[0])
        loso = [gap(v[ser != s], hi[ser != s]) for s in sorted(set(ser))]
        o["loso_median_gap_range"] = [float(min(loso)), float(max(loso))]
        # mean-gap contrast and the confound check: one row per (game, second), as _w8_h234.run_h3 does
        d = full.drop_duplicates(["game_id", "event_ts"]).reset_index(drop=True)
        v, hi, ser, gam = d[col].to_numpy(float), d["hi"].to_numpy(), d["series"].to_numpy(), d["game_id"].to_numpy()
        o["n_mean_contrast"] = int(len(d))
        loto = {}
        for t in teams:
            m = np.array([t not in s.split("-") for s in ser])
            c, cc = W.two_group_contrib(v[m & hi], ser[m & hi], v[m & ~hi], ser[m & ~hi])
            r = quiet(W.cluster_infer, c, cc, B, 42, "loto")
            loto[t] = {"effect": r["effect"], "p_rad": r["p_rad"], "p_webb": r["p_webb"], "G": r["G"]}
        o["loto"] = loto
        o["loto_pmax"] = float(max(max(x["p_rad"], x["p_webb"]) for x in loto.values()))
        # CI width of the mean gap by resampling unit (Figure 3, right panel)
        c, cc_ser = W.two_group_contrib(v[hi], ser[hi], v[~hi], ser[~hi])
        cc_gam = np.r_[gam[hi], gam[~hi]]
        fl = boot_flat(lambda i: float(c[i].mean()), len(c), 13, nb=2000)
        rg, rs = quiet(W.cluster_infer, c, cc_gam, B, 42, "g"), quiet(W.cluster_infer, c, cc_ser, B, 42, "s")
        o["mean_gap"] = {"effect": rs["effect"], "ci_event": ci(fl), "ci_game": rg["ci95"], "ci_series": rs["ci95"],
                         "p_game": [rg["p_rad"], rg["p_webb"]], "p_series": [rs["p_rad"], rs["p_webb"]]}
        # ---- timing-and-density confound check
        q4 = d["secrem"].to_numpy() < 720
        cf = {"q4_share_events_hi": float(100 * eq4[ehi].mean()), "q4_share_events_all": float(100 * eq4.mean()), "n_scoring_events": int(len(eq4)),
              "q4_share_hi": float(100 * q4[hi].mean()), "q4_share_other": float(100 * q4[~hi].mean()), "q4_share_all": float(100 * q4.mean()),
              "median_gap60_hi": float(np.nanmedian(d["gap60"].to_numpy()[hi])), "median_gap60_other": float(np.nanmedian(d["gap60"].to_numpy()[~hi]))}
        tb = np.digitize(d["secrem"].to_numpy(), [720, 1440, 2160])                    # 0 = Q4/OT ... 3 = Q1
        dens = pd.qcut(d["n60"], 3, labels=False, duplicates="drop").to_numpy()
        cells = []
        for a_ in range(4):
            for b_ in sorted(set(dens)):
                m = (tb == a_) & (dens == b_)
                nh, no = int((m & hi).sum()), int((m & ~hi).sum())
                if min(nh, no) >= min_cell:
                    cells.append({"time_bin": int(a_), "density_tercile": int(b_), "n_hi": nh, "n_other": no,
                                  "median_hi": float(np.median(v[m & hi])), "median_other": float(np.median(v[m & ~hi]))})
        cf["cells_usable"] = len(cells); cf["cells_hi_faster"] = sum(c_["median_hi"] < c_["median_other"] for c_ in cells)
        cf["cells"] = cells; cf["min_cell"] = min_cell
        ok = ~np.isnan(d["gap60"].to_numpy())
        yy, xx, cl = v[ok], hi[ok].astype(float), ser[ok]
        one = np.ones(ok.sum())
        Z = np.column_stack([one] + [(tb[ok] == k).astype(float) for k in (1, 2, 3)] + [np.log(d["gap60"].to_numpy()[ok]), d["n60"].to_numpy(float)[ok]])
        raw, adj = wcb_ols(yy, xx, one[:, None], cl, 42), wcb_ols(yy, xx, Z, cl, 42)
        cf.update(n_regression=int(ok.sum()), beta_raw=raw["beta"], beta_adjusted=adj["beta"], retained_pct=float(100 * adj["beta"] / raw["beta"]),
                  raw_p=[raw["p_rad"], raw["p_webb"]], adjusted_p=[adj["p_rad"], adj["p_webb"]])
        o["confound"] = cf
        out[key] = o
    # ---- overshoot: flat vs clustered intervals on the median
    d = per.dropna(subset=["max_overshoot"])
    os_ = {}
    for lab, dd in (("all", d), ("hi", d[d["hi"]])):
        v = dd["max_overshoot"].to_numpy(float)
        flat = ci(boot_flat(lambda i: float(np.median(v[i])), len(v), 21))
        e = {"n": int(len(v)), "median": float(np.median(v)), "flat_ci": flat}
        for lev in ("game_id", "series"):
            k = dd[lev].to_numpy()
            cc = ci(boot_cluster([(v[k == s],) for s in sorted(set(k))], lambda t: float(np.median(t[0])), 22))
            e[lev.replace("_id", "") + "_ci"] = cc
            e[lev.replace("_id", "") + "_width_ratio"] = float(np.diff(cc)[0] / np.diff(flat)[0])
        os_[lab] = e
    out["overshoot"] = os_
    return out


# ------------------------------------------------------------------------------------------- H4
def h4_block(ip, events, g2s):
    by_game = {gid: g.sort_values("timestamp").reset_index(drop=True) for gid, g in ip.groupby("game_id")}
    eps = ip["abs_diff"].quantile(0.90)
    nxt = {gid: np.array(sorted(g["wallclock_ts"].tolist()), float) for gid, g in events.groupby("game_id")}
    pnl, cl, fb = [], [], []
    for gid, ets in zip(events["game_id"], events["wallclock_ts"]):          # trigger construction as in _w8_h234.run_h4
        g = by_game.get(gid)
        if g is None:
            continue
        w = g[(g["timestamp"] > ets) & (g["timestamp"] < ets + 30) & (g["abs_diff"] > eps)]
        last_t = g["timestamp"].iloc[-1]
        for t0, p0, df in zip(w["timestamp"], w["market_p"], w["diff"]):
            later = nxt[gid][nxt[gid] > t0]
            nx = later.min() if len(later) else None
            ex = H4.exit_at_next_event(g, t0, nx)
            pnl.append((-1 if df > 0 else 1) * (ex - p0)); cl.append(g2s.get(gid))
            fb.append(nx is None or not (nx <= last_t))                      # the rule fell back to the game's final tick
    pnl, cl, fb = np.array(pnl), np.array(cl), np.array(fb)
    hit = (pnl > 0).astype(float)
    out = {"n_trades": int(len(pnl)), "fallback_share_pct": float(100 * fb.mean()), "n_fallback": int(fb.sum()),
           "hit_all": float(hit.mean()), "hit_clean": float(hit[~fb].mean()), "hit_fallback": float(hit[fb].mean()) if fb.any() else None}
    full = quiet(W.cluster_infer, hit - 0.5, cl, B, 42, "h4")
    clean = quiet(W.cluster_infer, hit[~fb] - 0.5, cl[~fb], B, 42, "h4")
    out["full"] = {k: full[k] for k in ("effect", "ci95", "p_rad", "p_webb")}
    out["clean"] = {k: clean[k] for k in ("effect", "ci95", "p_rad", "p_webb")}
    loto = {}
    for t in teams_of(cl):
        m = np.array([t not in s.split("-") for s in cl])
        r = quiet(W.cluster_infer, hit[m] - 0.5, cl[m], B, 42, "loto")
        loto[t] = {"hit": float(hit[m].mean()), "p_rad": r["p_rad"], "p_webb": r["p_webb"], "G": r["G"]}
    out["loto"] = loto
    out["loto_pmax"] = float(max(max(x["p_rad"], x["p_webb"]) for x in loto.values()))
    return out


# ------------------------------------------------------------------------------------------- test season
def test_block():
    panel = pd.read_parquet(MODELS / "training_panel.parquet")
    pbp = pd.read_parquet(ROOT / "data/espn/historical_pbp_2024-25.parquet", columns=["game_id", "period"])
    panel["game_id"], pbp["game_id"] = panel["game_id"].astype(str), pbp["game_id"].astype(str)
    te = panel[panel["game_id"].isin(set(pbp["game_id"]))].copy()
    ot = set(pbp.loc[pbp["period"] >= 5, "game_id"])
    m1, m2 = joblib.load(MODELS / "nba_wp_model.pkl"), joblib.load(MODELS / "nba_wp_model_v2_interaction.pkl")
    X = te[["score_diff", "seconds_remaining", "elo_diff", "home"]].copy()
    p1 = m1.predict_proba(X)[:, 1]
    X["sd_x_secrem"] = X["score_diff"] * X["seconds_remaining"]
    p2 = m2.predict_proba(X)[:, 1]
    y = te["y"].to_numpy(float)
    te["b1"], te["b2"] = (p1 - y) ** 2, (p2 - y) ** 2
    out = {"test_games": int(te["game_id"].nunique()), "test_rows": int(len(te)), "ot_games": int(te["game_id"].isin(ot).groupby(te["game_id"]).first().sum()),
           "brier_v1": float(te["b1"].mean()), "brier_v2": float(te["b2"].mean()), "overall_gain": float(te["b1"].mean() - te["b2"].mean()), "slices": {}}
    for tag, sub in (("with_ot", te), ("no_ot", te[~te["game_id"].isin(ot)])):
        rows = []
        for lab, lim in (("full game", 1e9), ("final 24 min", 1440), ("final 12 min", 720), ("final 5 min", 300), ("final 2 min", 120), ("final 1 min", 60)):
            s = sub[sub["seconds_remaining"] < lim]
            g = s.groupby("game_id")[["b1", "b2"]].sum().to_numpy()
            rng = np.random.default_rng(42)
            dr = rng.integers(0, len(g), size=(1000, len(g)))
            bs = g[dr].sum(axis=1)
            pct = 100 * (bs[:, 0] - bs[:, 1]) / bs[:, 0]
            rows.append({"slice": lab, "n": int(len(s)), "games": int(len(g)), "brier_v1": float(s["b1"].mean()), "brier_v2": float(s["b2"].mean()),
                         "gain_pct": float(100 * (s["b1"].mean() - s["b2"].mean()) / s["b1"].mean()), "gain_pct_ci": ci(pct)})
        out["slices"][tag] = rows
    return out


# ------------------------------------------------------------------------------------------- power
def power_block(a, ser, reps=10000, nb=999, grid=(0.0, 0.005, 0.010, 0.016, 0.025, 0.040)):
    """Simulated rejection rate of the series-level wild cluster bootstrap-t at fixed cluster
    structure. Each replicate keeps the fifteen series, their tick counts and the size of each
    series' residual sum, re-signs the residual sums at random (so the null distribution is the
    one the data imply) and adds a true per-tick effect delta."""
    S, n, _ = sums(a, ser)
    N, G = n.sum(), len(S)
    abar = S.sum() / N
    e = S - n * abar
    se = np.sqrt((e ** 2).sum()) / N
    nu = G - 1
    tc, t80 = stats.t.ppf(.975, nu), stats.t.ppf(.80, nu)
    mde = (tc + t80) * se
    deltas = sorted(set(grid) | {round(float(abar), 6), round(float(mde), 6)})
    V, rows = np.random.default_rng(7).choice([-1.0, 1.0], size=(reps, G)), []       # common random numbers across delta
    for dlt in deltas:
        rej = 0
        for lo in range(0, reps, 250):
            r = min(250, reps - lo)
            rng = np.random.default_rng(1000 + lo)
            Ss = n * dlt + V[lo:lo + r] * e                                             # r x G simulated cluster sums
            m = Ss.sum(axis=1) / N
            t_obs = m / (np.sqrt(((Ss - np.outer(m, n)) ** 2).sum(axis=1)) / N)
            w = rng.choice([-1.0, 1.0], size=(r, nb, G))
            Sw = w * Ss[:, None, :]                                                     # null imposed: residual sums are Ss
            mb = Sw.sum(axis=2) / N
            sb = np.sqrt(((Sw - mb[:, :, None] * n) ** 2).sum(axis=2)) / N
            p = (1 + (np.abs(mb / sb) >= np.abs(t_obs)[:, None]).sum(axis=1)) / (nb + 1)
            rej += int((p < 0.05).sum())
        rows.append({"delta": float(dlt), "delta_over_mde": float(dlt / mde), "power_simulated": rej / reps,
                     "power_analytic": float(1 - stats.t.cdf(tc - dlt / se, nu) + stats.t.cdf(-tc - dlt / se, nu)),
                     "mc_se": float(np.sqrt(max(rej / reps * (1 - rej / reps), 1e-12) / reps))})
    return {"G": int(G), "se": float(se), "mde80": float(mde), "effect": float(abar), "reps": reps, "B": nb, "rows": rows,
            "design": "wild (Rademacher) re-signing of series residual sums at fixed series sizes; test = wcb-t, null imposed, alpha 0.05"}


def gate(res):
    g = lambda *k: __import__("functools").reduce(lambda d, x: d[x], k, res)
    f = lambda x: [round(float(v), 4) for v in x] if isinstance(x, (list, tuple)) else round(float(x), 4)
    rows = [("h1.weights_b999_diff", f(g("h1", "weights_b999", "diff")))]
    for lev in ("game", "series"):
        b = g("h1", "bca", lev); rows.append((f"h1.bca.{lev}", f((b["z0"], b["acceleration"], b["frac_below"]))))
    rows.append(("ot.ambiguous_ticks", (g("ot", "q4_ticks_in_ot_games"), g("ot", "q4_ticks_in_ot_games_le300"))))
    for k in ("a", "b"):
        h = g("h3", k)
        rows += [(f"h3.{k}.median_gap_series_ci", (f(h["median_gap_series_ci"]), round(h["median_gap_width_ratio"], 2))),
                 (f"h3.{k}.disjoint", h["median_gap_disjoint"]), (f"h3.{k}.loso", f(h["loso_median_gap_range"])), (f"h3.{k}.loto_pmax", h["loto_pmax"]),
                 (f"h3.{k}.cells", f"{h['confound']['cells_hi_faster']}/{h['confound']['cells_usable']}"),
                 (f"h3.{k}.retained", round(h["confound"]["retained_pct"], 1)), (f"h3.{k}.adj_p", h["confound"]["adjusted_p"])]
    c = g("h3", "a", "confound")
    rows += [("h3.confound.q4_share_hi_other", (round(c["q4_share_events_hi"], 1), round(c["q4_share_events_all"], 1))),
             ("h3.confound.gap", (c["median_gap60_hi"], c["median_gap60_other"]))]
    o = g("h3", "overshoot"); rat = [o[a_][b_] for a_ in ("all", "hi") for b_ in ("game_width_ratio", "series_width_ratio")]
    rows += [("h3.overshoot.ratio_range", (round(min(rat), 2), round(max(rat), 2))),
             ("h3.overshoot.upper_max", round(max(o[a_][b_][1] for a_ in ("all", "hi") for b_ in ("game_ci", "series_ci")), 4))]
    h = g("h4")
    rows += [("h4.fallback_share", round(h["fallback_share_pct"], 2)), ("h4.hit_all", round(h["hit_all"], 4)), ("h4.hit_clean", round(h["hit_clean"], 4)), ("h4.loto_pmax", h["loto_pmax"])]
    if "test" in res:
        t = g("test")
        rows += [("test.gain_pct", [round(r["gain_pct"], 2) for r in t["slices"]["with_ot"]]),
                 ("test.gain_pct_no_ot_range", (round(t["slices"]["no_ot"][0]["gain_pct"], 2), round(t["slices"]["no_ot"][-1]["gain_pct"], 2))), ("test.overall", round(t["overall_gain"], 5))]
    print("\n%-34s %-46s %s" % ("quantity", "this run", "published (V2-only)"))
    for k, v in rows:
        print("%-34s %-46s %s" % (k, v, PUBLISHED.get(k, "")))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1full")
    ap.add_argument("--out", default=None)
    ap.add_argument("--min-cell", type=int, default=20)
    a = ap.parse_args()
    tree = ROOT / a.tree
    v2only = a.tree.rstrip("/") == "data/w5"
    W.W5 = tree
    W.PG = ROOT / "data/espn/playoff_games.parquet" if v2only else tree / "playoff_games.parquet"
    pbp = pd.read_parquet(ROOT / "data/espn/playoff_pbp.parquet" if v2only else tree / "playoff_pbp.parquet", columns=["game_id", "period"])
    ip, events, g2s = W.load_common()
    res = {"tree": a.tree, "games": int(ip["game_id"].nunique()), "ticks": int(len(ip)), "B": B}
    res["h1"], adv, ser = h1_block(ip, g2s); print("h1 done", flush=True)
    res["ot"] = ot_block(ip, pbp)
    per = h3_events(ip, events, g2s); print("h3 events", len(per), flush=True)
    if not v2only:
        per.drop(columns=["is_high_info"]).to_parquet(tree / "v13_h3_events.parquet", index=False)
    res["h3"] = h3_block(per, events, a.min_cell); print("h3 done", flush=True)
    res["h4"] = h4_block(ip, events, g2s); print("h4 done", flush=True)
    if not v2only:
        res["test"] = test_block(); print("test season done", flush=True)
    res["power"] = power_block(adv, ser); print("power done", flush=True)
    out = ROOT / (a.out or f"{a.tree}/v13_supplement.json")
    out.write_text(json.dumps(res, indent=1, default=float))
    gate(res)
    print("\npower:", [(r["delta"], round(r["power_simulated"], 3), round(r["power_analytic"], 3)) for r in res["power"]["rows"]])
    print("wrote", out)
