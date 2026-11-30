# -*- coding: utf-8 -*-
"""H2 measured on game time, and why the two H2 comparisons in v1.6 disagree in sign -> data/w5_v15/r3_h2_time.json

H2 (01_requirements.md): moments at which |price - model| exceeds the 90th percentile of its distribution occur more often in the
[0, +X s] interval after key in-game events than at random points in the game.

  grid         a per-second in-play grid for every game, from its first play-by-play event up to (not including) its End Game
               event: price = last trade at or before the second (joint_series, pre-game trades included), model = the probability
               of the state at the last play-by-play event at or before the second (score and clock as held at that event, elo of
               the game). Checked against the in-play ticks: price and v1 model must reproduce inplay_subset at every tick second.
  time         H2 on time: post-event seconds (within 60 s after a scoring event) against all other in-play seconds of the same
               game; per-window contrast (window share minus the game's share of other seconds) and per-game contrast (share of
               post seconds minus share of other seconds); series inference. v1 as specified, the closed form (stern2) as reference.
               Sensitivities: the per-second 90th percentile as threshold; quarter breaks and halftime removed from both sides;
               the model shown each event 5 s late (as tree data/w5_v15_lag5).
  ticks        the same per-game contrast on ticks (both sides tick-weighted), for comparison.
  attribution  (post side: tick share | time share) x (baseline: random windows | all other in-play ticks / seconds), plus random
               windows that start >= 60 s after the last score ("clean") and random windows with no post-event second at all
               ("outside"), all at the pre-specified threshold. Random windows follow _w8_h234.run_h2 exactly (float anchors uniform
               over the game's tick range, as many as the game's scoring events, windows without a tick dropped on the tick side),
               redrawn 500 times with seeds 10000+i as in h2_anchor_sensitivity.json; seed 123 reproduces the published value.

Read-only against every existing file. Usage (repo root):  <venv python> nba_scrapers/_r3_h2_time.py
"""
import json, os, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

T = V.ROOT / "data/w5_v15"
LAGT = V.ROOT / "data/w5_v15_lag5"
WIN, DRAWS, Q = 60, int(os.environ.get("R3_DRAWS", 500)), 0.90                  # R3_DRAWS only to smoke-test; the file is written with 500
REFS = ("v1", "stern2")
W_RAD = np.random.default_rng(43).choice([-1.0, 1.0], size=(V.B, 15))          # the Rademacher draws V.infer uses (seed 42 + 1)
slim = lambda r: {k: r[k] for k in ("effect", "n", "G", "SE", "SE_jack", "p_rad", "p_webb", "ci_wcb", "MDE80", "effect_over_mde")}


def p_rad(vals, cl):
    """V.infer's p_rad without the interval search (same draws), for the 500 redraws."""
    S, n, _ = V.csums(vals, cl)
    assert len(S) == 15
    N = n.sum(); ab = S.sum() / N; se0 = np.sqrt(((S - n * ab) ** 2).sum()) / N
    tb = V._tstats(W_RAD * S, n, N)
    return (1 + int(np.nansum(np.abs(tb) >= abs(ab / se0)))) / (V.B + 1)


# ====================================================================================================== data
def build_games(ip, pbp, joint, uni, events, g2s, bench, lag_ip=None):
    e = pbp.merge(uni, on="game_id", how="left")
    assert len(e) == len(pbp) and e["elo_diff"].notna().all()
    for r in REFS:
        e[f"p_{r}"] = bench.predict(r, e)
    tip = uni.assign(score_diff=0.0, seconds_remaining=2880.0)
    tip_p = dict(zip(tip["game_id"], bench.predict("v1", tip)))                     # the state before any event (lag tree)
    J = {g: (d["timestamp_utc"].to_numpy(), d["market_p"].to_numpy(float)) for g, d in joint.groupby("game_id")}
    EV = {g: np.sort(d["event_ts"].to_numpy()) for g, d in events.groupby("game_id")}
    tick_ref = {"v1": ip["model_p"].to_numpy(float), "stern2": bench.predict("stern2", ip)}
    ipx = ip.assign(**{f"m_{r}": v for r, v in tick_ref.items()})
    if lag_ip is not None:
        ipx["m_v1lag"] = lag_ip["model_p"].to_numpy(float)
    IPG = {g: d.sort_values("timestamp") for g, d in ipx.groupby("game_id")}
    games, chk = [], {"price": 0.0, "v1": 0.0, "stern2": 0.0, "v1lag": 0.0, "ticks_in_grid": 0, "ticks_outside_grid": 0, "joint_in_grid_not_inplay": 0}
    for gid, d in e.groupby("game_id", sort=True):                                    # sorted game ids == ip.groupby order
        ets, typ = d["event_ts"].to_numpy(), d["event_type_text"].to_numpy()
        eg = int(ets[np.flatnonzero(typ == "End Game")[0]])
        s = np.arange(ets[0], eg, dtype=np.int64)
        j = np.searchsorted(ets, s, "right") - 1
        assert (j >= 0).all() and (typ[j] != "End Game").all()
        jt, jp = J[gid]
        k = np.searchsorted(jt, s, "right") - 1
        assert (k >= 0).all()
        price, stale = jp[k], s - jt[k]
        model = {r: d[f"p_{r}"].to_numpy()[j] for r in REFS}
        jl = np.searchsorted(ets, s - 5, "right") - 1                                  # the state shown 5 s late
        model["v1lag"] = np.where(jl >= 0, d["p_v1"].to_numpy()[np.clip(jl, 0, None)], tip_p[gid])
        et = EV.get(gid, np.array([], np.int64))
        q = np.searchsorted(et, s, "right") - 1
        post = (q >= 0) & (s < et[np.clip(q, 0, None)] + WIN)
        # break = from a period's End Period record to the first record of the next period (quarter breaks, halftime and
        # the breaks before overtime); the time between the final End Period and the End Game record is not a break
        per = d["period"].to_numpy()
        brk = np.zeros(len(s), bool)
        for i_ep in np.flatnonzero(typ == "End Period"):
            later = np.flatnonzero((per > per[i_ep]) & (np.arange(len(per)) > i_ep))
            if len(later):
                brk |= (s >= ets[i_ep]) & (s < ets[later[0]])
        t = IPG[gid]
        ts = t["timestamp"].to_numpy()
        qt = np.searchsorted(et, ts, "right") - 1
        post_t = (qt >= 0) & (ts < et[np.clip(qt, 0, None)] + WIN)
        inside = ts < eg
        ii = ts[inside] - s[0]
        brk_t = np.zeros(len(ts), bool); brk_t[inside] = brk[ii]
        chk["price"] = max(chk["price"], float(np.abs(price[ii] - t["market_p"].to_numpy()[inside]).max()))
        for r in ("v1", "stern2") + (("v1lag",) if lag_ip is not None else ()):
            chk[r] = max(chk[r], float(np.abs(model[r][ii] - t[f"m_{r}"].to_numpy()[inside]).max()))
        chk["ticks_in_grid"] += int(inside.sum()); chk["ticks_outside_grid"] += int((~inside).sum())
        chk["joint_in_grid_not_inplay"] += int(((jt >= s[0]) & (jt < eg)).sum() - inside.sum())
        games.append({"gid": gid, "series": g2s[gid], "s": s, "price": price, "stale": stale, "model": model, "post": post, "brk": brk,
                      "et": et, "k": len(et), "ts": ts, "tf": ts.astype(np.float64), "post_t": post_t, "mp_t": t["market_p"].to_numpy(float),
                      "tick_model": {c[2:]: t[c].to_numpy(float) for c in t.columns if c.startswith("m_")}, "inside": inside, "brk_t": brk_t,
                      "lo": float(ts.min()), "hi": float(ts.max() - WIN)})
    return games, chk, tick_ref


def attach(games, key, ref, eps_s, eps_t=None, breaks_out=False):
    """Exceedance flags and cumulative sums for one (reference, threshold, break rule) setting, stored under games[i][key].
    breaks_out: seconds and ticks between a period's End Period record and the next period's first record leave both sides."""
    for g in games:
        m = ~g["brk"] if breaks_out else np.ones(len(g["s"]), bool)
        Ds = (np.abs(g["price"] - g["model"][ref]) > eps_s) & m
        c = {"Ds": Ds, "m": m, "cD": np.r_[0, np.cumsum(Ds)].astype(float), "cN": np.r_[0, np.cumsum(m)].astype(float)}
        if eps_t is not None:
            mt = ~g["brk_t"] if breaks_out else np.ones(len(g["ts"]), bool)
            Dt = ((np.abs(g["mp_t"] - g["tick_model"][ref]) > eps_t) & mt).astype(float)
            c.update(Dt=Dt, mt=mt, cT=np.r_[0.0, np.cumsum(Dt)], cTN=np.r_[0.0, np.cumsum(mt)])
        g[key] = c


def win_time(g, c, a):
    """Share of masked in-play seconds above the threshold in [a, a+60) for each anchor a; windows with no such second dropped."""
    l, r = np.searchsorted(g["s"], a, "left"), np.searchsorted(g["s"], a + WIN, "left")
    n = c["cN"][r] - c["cN"][l]; ok = n > 0
    return (c["cD"][r[ok]] - c["cD"][l[ok]]) / n[ok]


def win_tick(g, c, a):
    """Share of in-play ticks above the threshold in [a, a+60) for each anchor a (the pre-specified density); empty windows dropped."""
    l, r = np.searchsorted(g["tf"], a, "left"), np.searchsorted(g["tf"], a + WIN, "left")
    n = c["cTN"][r] - c["cTN"][l]; ok = n > 0
    return (c["cT"][r[ok]] - c["cT"][l[ok]]) / n[ok]


# ====================================================================================================== the comparisons
def deterministic(games, key, ticks=True):
    """Post-event windows against all other in-play time (and ticks) of the same game; per-window and per-game contrasts."""
    pw_t, pw_tc, pw_s, pw_sc, pg_t, pg_s, gcl = [], [], [], [], [], [], []
    lev = {k: [] for k in ("post_tick_window", "post_time_window", "other_tick_at_windows", "other_time_at_windows")}
    pooled = {k: [0.0, 0.0] for k in ("post_tick", "other_tick", "post_time", "other_time")}
    for g in games:
        c = g[key]; et = g["et"].astype(float)
        m, Ds, post = c["m"], c["Ds"], g["post"]
        base_s = Ds[m & ~post].mean()
        ws = win_time(g, c, et)
        pw_s.append(ws - base_s); pw_sc += [g["series"]] * len(ws)
        lev["post_time_window"].append(ws); lev["other_time_at_windows"].append(np.full(len(ws), base_s))
        pg_s.append(Ds[m & post].mean() - base_s); gcl.append(g["series"])
        pooled["post_time"][0] += Ds[m & post].sum(); pooled["post_time"][1] += (m & post).sum()
        pooled["other_time"][0] += Ds[m & ~post].sum(); pooled["other_time"][1] += (m & ~post).sum()
        if ticks:
            Dt, mt, pt = c["Dt"], c["mt"], g["post_t"]
            base_t = Dt[mt & ~pt].mean()
            wt = win_tick(g, c, et)
            pw_t.append(wt - base_t); pw_tc += [g["series"]] * len(wt)
            lev["post_tick_window"].append(wt); lev["other_tick_at_windows"].append(np.full(len(wt), base_t))
            pg_t.append(Dt[mt & pt].mean() - base_t)
            pooled["post_tick"][0] += Dt[mt & pt].sum(); pooled["post_tick"][1] += (mt & pt).sum()
            pooled["other_tick"][0] += Dt[mt & ~pt].sum(); pooled["other_tick"][1] += (mt & ~pt).sum()
    out = {"time_per_window": slim(V.infer(np.concatenate(pw_s), np.array(pw_sc))), "time_per_game": slim(V.infer(np.array(pg_s), np.array(gcl))),
           "windows_time": int(sum(len(x) for x in pw_s))}
    if ticks:
        out.update(tick_per_window=slim(V.infer(np.concatenate(pw_t), np.array(pw_tc))), tick_per_game=slim(V.infer(np.array(pg_t), np.array(gcl))),
                   windows_tick=int(sum(len(x) for x in pw_t)))
    out["levels"] = {k: float(np.concatenate(v).mean()) for k, v in lev.items() if len(v)}
    out["pooled_shares"] = {k: float(a / b) for k, (a, b) in pooled.items() if b > 0}
    return out


def anchors(g, rng, kind):
    """kind 'random': as _w8_h234.run_h2 (consumes rng exactly as it does); 'clean': start >= 60 s after the last score;
    'outside': no post-event second in [a, a+60), i.e. no score in (a-60, a+60)."""
    if kind == "random":
        return rng.uniform(g["lo"], g["hi"], size=g["k"])
    et, got = g["et"], []
    while sum(len(x) for x in got) < g["k"]:
        a = rng.uniform(g["lo"], g["hi"], size=50 * g["k"])
        q = np.searchsorted(et, a, "right")
        ok = (q == 0) | (a - et[np.clip(q - 1, 0, None)] >= WIN)
        if kind == "outside":
            ok &= (q >= len(et)) | (et[np.clip(q, None, len(et) - 1)] >= a + WIN)
        got.append(a[ok])
    return np.concatenate(got)[:g["k"]]


def redraws(games, key, seeds, kinds=("random", "clean", "outside"), full=False):
    """Post windows (fixed) against random-window baselines; tick and time sides on the same anchors."""
    post = {"tick": [], "time": []}; pcl = {"tick": [], "time": []}
    for g in games:
        c = g[key]; et = g["et"].astype(float)
        for side, f in (("tick", win_tick), ("time", win_time)):
            v = f(g, c, et); post[side].append(v); pcl[side] += [g["series"]] * len(v)
    post = {s: np.concatenate(v) for s, v in post.items()}; pcl = {s: np.array(v) for s, v in pcl.items()}
    res = {}
    for kind in kinds:
        rows = []
        for sd in seeds:
            rng = np.random.default_rng(sd + {"random": 0, "clean": 10000, "outside": 20000}[kind])
            rv = {"tick": [], "time": []}; rc = {"tick": [], "time": []}; near = []; inbrk = []
            for g in games:                                                            # game order == run_h2's
                if not (g["k"] > 0 and g["hi"] > g["lo"]):
                    continue
                a = anchors(g, rng, kind)
                q = np.searchsorted(g["et"], a, "right") - 1
                near.append((q >= 0) & (a < g["et"][np.clip(q, 0, None)] + WIN))
                i0 = np.searchsorted(g["s"], a, "left"); okb = i0 < len(g["s"])
                inbrk.append(np.where(okb, g["brk"][np.clip(i0, 0, len(g["s"]) - 1)], False))
                for side, f in (("tick", win_tick), ("time", win_time)):
                    v = f(g, g[key], a); rv[side].append(v); rc[side] += [g["series"]] * len(v)
            row = {"seed": sd, "share_start_within_60s_after_score": float(np.concatenate(near).mean()), "share_start_in_break": float(np.concatenate(inbrk).mean())}
            for side in ("tick", "time"):
                r_ = np.concatenate(rv[side]); c_ = np.array(rc[side])
                v, cl = V.two_group(post[side], pcl[side], r_, c_)
                row[side] = {"post": float(post[side].mean()), "base": float(r_.mean()), "effect": float(post[side].mean() - r_.mean()), "p_rad": p_rad(v, cl), "n_random": int(len(r_))}
                if full:
                    row[side]["infer"] = slim(V.infer(v, cl))
            rows.append(row)
        res[kind] = rows
    return res


def summarise(rows):
    out = {k: float(np.mean([r[k] for r in rows])) for k in ("share_start_within_60s_after_score", "share_start_in_break")}
    for side in ("tick", "time"):
        eff = np.array([r[side]["effect"] for r in rows]); p = np.array([r[side]["p_rad"] for r in rows]); base = np.array([r[side]["base"] for r in rows])
        out[side] = {"effect_mean": float(eff.mean()), "effect_sd": float(eff.std(ddof=1)) if len(eff) > 1 else None,
                     "effect_p2.5": float(np.percentile(eff, 2.5)), "effect_p97.5": float(np.percentile(eff, 97.5)),
                     "share_effect_negative": float((eff < 0).mean()), "post_mean": rows[0][side]["post"], "baseline_mean": float(base.mean()),
                     "p_median": float(np.median(p)), "frac_reject_05": float((p < 0.05).mean()), "n_random_windows_mean": float(np.mean([r[side]["n_random"] for r in rows]))}
    return out


# ====================================================================================================== main
def main():
    t0 = time.time()
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    events = V.events()
    lag = pd.read_parquet(LAGT / "inplay_subset.parquet")
    assert (lag["game_id"].to_numpy() == ip["game_id"].to_numpy()).all() and (lag["timestamp"].to_numpy() == ip["timestamp"].to_numpy()).all()
    games, chk, tick_ref = build_games(ip, pbp, joint, uni, events, g2s, bench, lag_ip=lag)
    out = {"tree": "data/w5_v15", "window_s": WIN, "draws": DRAWS, "B": V.B, "games": len(games)}

    # ---------------------------------------------------------------- the grid and its check against the ticks
    S_all = np.concatenate([g["s"] for g in games]); post_all = np.concatenate([g["post"] for g in games])
    stale_all = np.concatenate([g["stale"] for g in games]); brk_all = np.concatenate([g["brk"] for g in games])
    pt_all = np.concatenate([g["post_t"] for g in games]); pt_in = np.concatenate([g["post_t"][g["inside"]] for g in games])
    nwin_empty = sum(int((np.searchsorted(g["ts"], g["et"], "left") == np.searchsorted(g["ts"], g["et"] + WIN, "left")).sum()) for g in games)
    out["grid"] = {"seconds": int(len(S_all)), "ticks_in_grid": chk["ticks_in_grid"], "ticks_outside_grid": chk["ticks_outside_grid"],
                   "ticks_outside_grid_note": "game 401873202: a Coach's Challenge event 443 s after End Game makes 59 later ticks in-play by the tick rule; the grid stops at End Game",
                   "check_max_abs_diff_at_ticks": {"price": chk["price"], "v1_model": chk["v1"], "stern2_model": chk["stern2"], "v1_model_5s_late_vs_lag5_tree": chk["v1lag"]},
                   "joint_ticks_in_grid_not_in_inplay": chk["joint_in_grid_not_inplay"],
                   "share_seconds_post": float(post_all.mean()), "share_ticks_post": float(pt_all.mean()),
                   "ticks_per_second": {"post": float(pt_in.sum() / post_all.sum()), "other": float((~pt_in).sum() / (~post_all).sum())},
                   "stale_s": {"post_median": float(np.median(stale_all[post_all])), "other_median": float(np.median(stale_all[~post_all])),
                               "post_mean": float(stale_all[post_all].mean()), "other_mean": float(stale_all[~post_all].mean())},
                   "share_seconds_in_breaks": float(brk_all.mean()), "share_other_seconds_in_breaks": float(brk_all[~post_all].mean()),
                   "scoring_events": int(sum(g["k"] for g in games)), "post_windows_without_ticks": nwin_empty}
    assert chk["price"] == 0.0 and chk["v1"] < 1e-9, chk

    # ---------------------------------------------------------------- thresholds
    thr = {}
    for r in REFS:
        ad_t = np.abs(ip["market_p"].to_numpy(float) - tick_ref[r]); eps_t = float(np.quantile(ad_t, Q))
        ad_s = np.concatenate([np.abs(g["price"] - g["model"][r]) for g in games])
        thr[r] = {"p90_ticks": eps_t, "p90_seconds": float(np.quantile(ad_s, Q)), "share_seconds_above_p90_ticks": float((ad_s > eps_t).mean()),
                  "share_ticks_above_p90_ticks": float((ad_t > eps_t).mean())}
    eps_lag = float(np.quantile(np.abs(lag["market_p"].to_numpy(float) - lag["model_p"].to_numpy(float)), Q))
    thr["v1_5s_late"] = {"p90_ticks": eps_lag}
    out["thresholds"] = thr

    # ---------------------------------------------------------------- H2 on time (and ticks), against all other in-play time
    out["deterministic"] = {}
    for r in REFS:
        attach(games, f"{r}_tick", r, thr[r]["p90_ticks"], thr[r]["p90_ticks"])
        out["deterministic"][r] = deterministic(games, f"{r}_tick")
    attach(games, "v1_secq", "v1", thr["v1"]["p90_seconds"])
    attach(games, "v1_nobreak", "v1", thr["v1"]["p90_ticks"], thr["v1"]["p90_ticks"], breaks_out=True)
    attach(games, "stern2_nobreak", "stern2", thr["stern2"]["p90_ticks"], thr["stern2"]["p90_ticks"], breaks_out=True)
    attach(games, "v1_lag", "v1lag", eps_lag, eps_lag)
    out["time_sensitivity_v1"] = {"threshold_p90_seconds": deterministic(games, "v1_secq", ticks=False),
                                  "breaks_removed": deterministic(games, "v1_nobreak"),
                                  "model_5s_late": deterministic(games, "v1_lag")}
    out["time_sensitivity_stern2"] = {"breaks_removed": deterministic(games, "stern2_nobreak")}

    # where the exceedances sit (pre-specified threshold), pooled over games: post-event, other live play, other time in breaks
    bt_in = np.concatenate([g["brk_t"][g["inside"]] for g in games])
    ph_s = {"post": post_all, "other_live": ~post_all & ~brk_all, "other_breaks": ~post_all & brk_all}
    ph_t = {"post": pt_in, "other_live": ~pt_in & ~bt_in, "other_breaks": ~pt_in & bt_in}
    out["exceedance_by_phase"] = {"seconds": {k: int(v.sum()) for k, v in ph_s.items()}, "ticks": {k: int(v.sum()) for k, v in ph_t.items()},
                                  "ticks_per_second": {k: float(ph_t[k].sum() / ph_s[k].sum()) for k in ph_s}}
    for r in REFS:
        Ds = np.concatenate([g[f"{r}_tick"]["Ds"] for g in games]); Dt_in = np.concatenate([g[f"{r}_tick"]["Dt"][g["inside"]] for g in games])
        out["exceedance_by_phase"][r] = {"share_seconds_above": {k: float(Ds[v].mean()) for k, v in ph_s.items()},
                                         "share_ticks_above": {k: float(Dt_in[v].mean()) for k, v in ph_t.items()}}
    gate_fixed = out["deterministic"]["v1"]["tick_per_window"]["effect"]
    print(f"[{time.time() - t0:.0f}s] deterministic done; tick per-window (must equal v16_extra h2.v1 -0.0017779) {gate_fixed:+.7f}", flush=True)

    # ---------------------------------------------------------------- attribution: random-window baselines, 500 redraws
    seeds = [10000 + i for i in range(DRAWS)]
    out["attribution"] = {}
    for r in REFS:
        key = f"{r}_tick"
        rd = redraws(games, key, seeds)
        s123 = redraws(games, key, [123], kinds=("random",), full=True)["random"][0]
        d0 = {k: redraws(games, key, [10000], kinds=(k,), full=True)[k][0] for k in ("clean", "outside")}
        det = out["deterministic"][r]
        out["attribution"][r] = {
            "random": summarise(rd["random"]), "clean": summarise(rd["clean"]), "outside": summarise(rd["outside"]),
            "seed123_random": {s: s123[s] for s in ("share_start_within_60s_after_score", "share_start_in_break", "tick", "time")},
            "first_draw_clean": {s: d0["clean"][s] for s in ("tick", "time")}, "first_draw_outside": {s: d0["outside"][s] for s in ("tick", "time")},
            "all_other": {"tick": {"effect": det["tick_per_window"]["effect"], "p_rad": det["tick_per_window"]["p_rad"], "post_mean": det["levels"]["post_tick_window"],
                                   "baseline_mean": det["levels"]["other_tick_at_windows"]},
                          "time": {"effect": det["time_per_window"]["effect"], "p_rad": det["time_per_window"]["p_rad"], "post_mean": det["levels"]["post_time_window"],
                                   "baseline_mean": det["levels"]["other_time_at_windows"]}}}
        a = out["attribution"][r]
        b = {f"{k}_{s}": a[k][s]["baseline_mean"] for k in ("random", "clean", "outside", "all_other") for s in ("tick", "time")}
        a["sign_flip"] = {
            "pre_specified_effect_mean_over_draws": a["random"]["tick"]["effect_mean"], "v16_all_other_ticks_effect": a["all_other"]["tick"]["effect"],
            "post_side": {"tick_share_window_mean": a["random"]["tick"]["post_mean"], "time_share_window_mean": a["random"]["time"]["post_mean"]},
            "baselines": b,
            "gap_total_all_other_tick_minus_random_tick": b["all_other_tick"] - b["random_tick"],
            "steps": {"all_other: ticks pooled minus seconds pooled (weighting)": b["all_other_tick"] - b["all_other_time"],
                      "seconds: all other minus random windows (random windows include post time; composition)": b["all_other_time"] - b["random_time"],
                      "random windows: time share minus tick share": b["random_time"] - b["random_tick"]},
            "contamination: random minus clean (time side)": b["random_time"] - b["clean_time"]}
        print(f"[{time.time() - t0:.0f}s] attribution {r} done", flush=True)

    # ---------------------------------------------------------------- validation gates against files on disk
    w8 = json.loads((T / "w8_h234_reimpl.json").read_text())["h2_dynamic_p90"]
    an = json.loads((T / "h2_anchor_sensitivity.json").read_text())["v1_merged"]
    v16 = json.loads((T / "v16_extra.json").read_text())["h2"]
    a1 = out["attribution"]["v1"]
    out["validation"] = {"seed123_effect": a1["seed123_random"]["tick"]["effect"], "seed123_effect_on_disk": w8["effect"],
                         "seed123_p_rad": a1["seed123_random"]["tick"]["infer"]["p_rad"], "seed123_p_rad_on_disk": w8["p_rad"],
                         "redraw_mean": a1["random"]["tick"]["effect_mean"], "redraw_mean_on_disk": an["mean"],
                         "v16_fixed_v1": out["deterministic"]["v1"]["tick_per_window"]["effect"], "v16_fixed_v1_on_disk": v16["v1"]["effect"],
                         "v16_fixed_stern2": out["deterministic"]["stern2"]["tick_per_window"]["effect"], "v16_fixed_stern2_on_disk": v16["stern2"]["effect"],
                         "eps_v1": thr["v1"]["p90_ticks"], "eps_v1_on_disk": v16["v1"]["eps_p90"]}
    vv = out["validation"]
    vv["pass"] = bool(abs(vv["seed123_effect"] - vv["seed123_effect_on_disk"]) < 1e-9 and vv["seed123_p_rad"] == vv["seed123_p_rad_on_disk"]
                      and abs(vv["redraw_mean"] - vv["redraw_mean_on_disk"]) < 1e-9 and abs(vv["v16_fixed_v1"] - vv["v16_fixed_v1_on_disk"]) < 1e-9
                      and abs(vv["v16_fixed_stern2"] - vv["v16_fixed_stern2_on_disk"]) < 1e-9)
    (T / "r3_h2_time.json").write_text(json.dumps(out, indent=1, default=float))
    report(out)
    print(f"wrote {T / 'r3_h2_time.json'} in {time.time() - t0:.0f}s")


def report(o):
    f = lambda r: f"{r['effect']:+.5f} [{r['ci_wcb'][0]:+.4f},{r['ci_wcb'][1]:+.4f}] P={r['p_rad']:.3f} MDE={r['MDE80']:.4f}"
    g = o["grid"]
    print(f"grid: {g['seconds']:,} s; ticks in grid {g['ticks_in_grid']:,} (+{g['ticks_outside_grid']} outside); check {g['check_max_abs_diff_at_ticks']}; joint-not-inplay {g['joint_ticks_in_grid_not_in_inplay']}")
    print(f"  post share: seconds {g['share_seconds_post']:.3f} ticks {g['share_ticks_post']:.3f}; ticks/s post {g['ticks_per_second']['post']:.3f} other {g['ticks_per_second']['other']:.3f}; "
          f"stale median post {g['stale_s']['post_median']:.0f}s other {g['stale_s']['other_median']:.0f}s; breaks {g['share_other_seconds_in_breaks']:.3f} of other seconds")
    print("thresholds:", {k: {a: round(b, 4) for a, b in v.items()} for k, v in o["thresholds"].items()})
    for r, d in o["deterministic"].items():
        print(f"{r}: time/window {f(d['time_per_window'])} | time/game {f(d['time_per_game'])}")
        print(f"     tick/window {f(d['tick_per_window'])} | tick/game {f(d['tick_per_game'])}")
        print(f"     levels {({k: round(v, 4) for k, v in d['levels'].items()})}  pooled {({k: round(v, 4) for k, v in d['pooled_shares'].items()})}")
    for ref in ("v1", "stern2"):
        for k, d in o[f"time_sensitivity_{ref}"].items():
            print(f"{ref} time, {k}: window {f(d['time_per_window'])} | game {f(d['time_per_game'])}" + (f" | tick/game {f(d['tick_per_game'])}" if "tick_per_game" in d else ""))
    e = o["exceedance_by_phase"]
    print(f"phases: seconds {e['seconds']} ticks/s { {k: round(v, 3) for k, v in e['ticks_per_second'].items()} }")
    for ref in ("v1", "stern2"):
        print(f"   {ref}: share of seconds above { {k: round(v, 4) for k, v in e[ref]['share_seconds_above'].items()} }; of ticks { {k: round(v, 4) for k, v in e[ref]['share_ticks_above'].items()} }")
    for r, a in o["attribution"].items():
        print(f"attribution {r} (post side x baseline: effect mean over draws, baseline level, median P, share rejecting, share negative):")
        for b in ("random", "clean", "outside"):
            for s in ("tick", "time"):
                x = a[b][s]
                print(f"   {s:4s} x {b:8s} {x['effect_mean']:+.5f}  post {x['post_mean']:.4f} base {x['baseline_mean']:.4f}  P med {x['p_median']:.3f} rej {x['frac_reject_05']:.2f} neg {x['share_effect_negative']:.2f}")
            print(f"            share of {b} windows starting within 60 s after a score: {a[b]['share_start_within_60s_after_score']:.3f}; starting in a break: {a[b]['share_start_in_break']:.3f}")
        for s in ("tick", "time"):
            x = a["all_other"][s]
            print(f"   {s:4s} x all_other {x['effect']:+.5f}  post {x['post_mean']:.4f} base {x['baseline_mean']:.4f}  P {x['p_rad']:.3f}")
    print("validation:", o["validation"])


if __name__ == "__main__":
    main()
