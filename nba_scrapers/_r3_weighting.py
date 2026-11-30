# -*- coding: utf-8 -*-
"""Round 3: how good is the pre-specified TICK weighting of the primary outcome, and why does it move the estimate?
-> data/w5_v15/r3_weighting.json

The primary outcome is the mean over in-play ticks of (model - y)^2 - (market - y)^2. v1.6 showed that weighting games
equally moves the v1 estimate little (+0.0049 -> +0.0039) while one observation per 10 s of regulation game clock moves it
to -0.0007: the step is WITHIN games. This script asks where within games trades concentrate and whether that explains it.

  where           tick shares in overtime, in the breaks between periods, while the clock is stopped, in the final five
                  minutes; how concentrated ticks are over the 10-s cells of game clock
  strata          quarter; seconds since the last scoring stamp; |price - 0.5|; |score margin|: tick share, clock-grid share,
                  Brier differences (v1 - market, closed form - market) on the grid and on the ticks
  reweighting     the game-equal clock-grid estimate reweighted to the ticks' stratum shares within each game, games then
                  weighted equally; the share of the within-game step each stratification explains. Also the reverse
                  standardisation (tick stratum means at the grid's shares), since the two orders need not agree
  clock           a tick's model reads the clock HELD at the last play-by-play event; a grid mark's model reads the mark.
                  Ticks with the clock interpolated as the grid does it, and marks with the held clock, separate this
                  measurement difference from weighting
  score_window    the share of ticks in the first 10 s after a scoring stamp; Brier differences there; the signed gap
                  model - price toward the scoring team before and after the stamp (both directions of a timing bias),
                  also with the model shown each event 5 s late (data/w5_v15_lag5)

Inference: series (15 clusters), V.infer (CR1 SE, wild cluster bootstrap-t P, B = 9999). Game-equal quantities are
inferred from per-game values clustered by series. Read-only against every existing file.

Usage (repo root):  <venv python> nba_scrapers/_r3_weighting.py
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

T = V.ROOT / "data/w5_v15"
LAGT = V.ROOT / "data/w5_v15_lag5"
OUT = T / "r3_weighting.json"
KEYS = ("v1", "stern2")
STEP = 10
SINCE = ([0, 10, 30, 60, np.inf], ["0-10", "10-30", "30-60", "60+"])
PRICE = ([0, .1, .2, .3, .4, .5001], ["0-.1", ".1-.2", ".2-.3", ".3-.4", ".4-.5"])
MARGIN = ([0, 4, 7, 11, 16, np.inf], ["0-3", "4-6", "7-10", "11-15", "16+"])
slim = lambda r: {k: r[k] for k in ("effect", "n", "G", "SE", "p_rad", "ci_wcb", "MDE80")}


def cut(x, spec):
    bins, labs = spec
    x = np.asarray(x, float); x = np.where(np.isinf(x), 1e12, x)                     # 'no score yet' falls in the open top bin
    r = pd.cut(x, bins, right=False, labels=labs).astype(str)
    assert not (r == "nan").any()
    return r


def groups(gid):
    return pd.Series(np.arange(len(gid))).groupby(np.asarray(gid)).indices


def score_clock(gid, t, EV):
    """Seconds since the last scoring stamp at or before t and until the next one after t, with the sign (+1 home) of each."""
    n = len(t); since = np.full(n, np.inf); until = np.full(n, np.inf); s_last = np.zeros(n); s_next = np.zeros(n)
    for g, ix in groups(gid).items():
        if g not in EV:
            continue
        et, es = EV[g]; tt = t[ix]
        j = np.searchsorted(et, tt, "right") - 1
        ok = j >= 0
        since[ix[ok]] = tt[ok] - et[j[ok]]; s_last[ix[ok]] = es[j[ok]]
        k = j + 1; ok = k < len(et)
        until[ix[ok]] = et[k[ok]] - tt[ok]; s_next[ix[ok]] = es[k[ok]]
    return since, until, s_last, s_next


def clocks(pbp, gid, t):
    """Regulation clock at wall-clock seconds t. 'held': the (raw) clock of the last event at or before t, as the ticks carry it.
    'interp': the convention of V.clock_marks - held at the last event, assumed to run in the final real seconds before the next."""
    P = {g: (np.minimum.accumulate(d["seconds_remaining"].to_numpy(float)), d["seconds_remaining"].to_numpy(float), d["event_ts"].to_numpy())
         for g, d in pbp[pbp["period"] <= 4].groupby("game_id", sort=False)}
    held = np.full(len(t), np.nan); interp = np.full(len(t), np.nan)
    for g, ix in groups(gid).items():
        c, raw, ts = P[g]; tt = t[ix]
        i = np.searchsorted(ts, tt, "right") - 1; j = i + 1
        ii, jj = np.clip(i, 0, len(c) - 1), np.clip(j, 0, len(c) - 1)
        v = np.maximum(c[jj], np.minimum(c[ii], c[jj] + (ts[jj] - tt)))
        v = np.where(j >= len(c), c[ii], v); v = np.where(i < 0, c[0], v)
        interp[ix] = v; held[ix] = np.where(i < 0, raw[0], raw[ii])
    return held, interp


def kinds(period, sr, next_period, next_sr, next_type):
    """break: between the last event of a period and the first of the next; stopped: the clock does not move before the next event
    (split by whether that next event is a free throw: a pending trip to the line that the score-and-clock models cannot see)."""
    period, sr, next_period, next_sr = (np.asarray(x, float) for x in (period, sr, next_period, next_sr))
    brk = next_period > period
    stopped = ~brk & ~((next_sr < sr) & (next_period == period))
    ft = pd.Series(next_type).fillna("").str.startswith("Free Throw").to_numpy()
    kind = np.where(brk, "break_between_periods", np.where(stopped, np.where(ft, "stopped_next_free_throw", "stopped_other"), "clock_can_run"))
    return brk, stopped, kind


def state_at(pbp, q, tcol):
    """Game state at wall-clock seconds q[tcol] as the ticks carry it: score, (raw) clock and period of the last event at or before."""
    ev = pbp[["game_id", "event_ts", "seconds_remaining", "score_diff", "period"]].sort_values("event_ts", kind="stable")
    q = q.copy(); q["_i"] = np.arange(len(q)); q["_t"] = q[tcol].astype("int64")
    m = pd.merge_asof(q.sort_values("_t", kind="stable"), ev, left_on="_t", right_on="event_ts", by="game_id", direction="backward").sort_values("_i")
    return m.drop(columns=["_i", "_t", "event_ts"]).set_index(q.index)


def ge(df, cols):
    """Per-game means of the given columns."""
    return df.groupby("game_id")[list(cols)].mean()


def reweight(w_df, w_cell, m_df, m_cell, cols):
    """Per game: sum over cells of (share of w_df's rows in the cell) x (mean of m_df's cols in the cell), over cells present in
    m_df for that game, renormalised. Also the share of w_df's weight in cells absent from m_df."""
    W = pd.DataFrame({"game_id": w_df["game_id"].to_numpy(), "c": np.asarray(w_cell)}).groupby(["game_id", "c"]).size().rename("n")
    M = m_df[["game_id"] + list(cols)].assign(c=np.asarray(m_cell)).groupby(["game_id", "c"])[list(cols)].mean()
    J = W.to_frame().join(M, how="left")
    ok = J[cols[0]].notna()
    tot = J["n"].groupby(level=0).sum()
    unmatched = (J["n"] * (~ok)).groupby(level=0).sum() / tot
    Jm = J[ok]
    res = Jm[list(cols)].mul(Jm["n"], axis=0).groupby(level=0).sum().div(Jm["n"].groupby(level=0).sum(), axis=0)
    return res, unmatched, float((J["n"] * (~ok)).sum() / J["n"].sum())


def main():
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    hw = ip.groupby("game_id")["home_wins_final"].first()
    gser = ip.groupby("game_id")["series"].first()
    ev = V.events()
    ev["seq_int"] = pd.to_numeric(ev["sequence_number"], errors="coerce")
    ev = ev.sort_values(["game_id", "event_ts", "seq_int"], kind="stable")
    EV = {g: (d["event_ts"].to_numpy(), d["sgn"].to_numpy(float)) for g, d in ev.groupby("game_id")}
    out = {"tree": "data/w5_v15", "step_s": STEP, "bins": {"since_score_s": SINCE[1], "abs_price_minus_half": PRICE[1], "abs_margin": MARGIN[1]}}

    # ================================================================= ticks
    tk = ip[["game_id", "series", "timestamp", "market_p", "score_diff", "seconds_remaining", "elo_diff"]].copy()
    tk["timestamp"] = tk["timestamp"].astype("int64")
    tk["y"] = ip["home_wins_final"].to_numpy(float)
    lk = pbp[["game_id", "seq_int", "period"]].assign(next_period=pbp.groupby("game_id")["period"].shift(-1),
                                                      next_sr=pbp.groupby("game_id")["seconds_remaining"].shift(-1),
                                                      next_type=pbp.groupby("game_id")["event_type_text"].shift(-1))
    m = tk.assign(seq_int=pd.to_numeric(ip["last_pbp_event_id"], errors="coerce").to_numpy()).merge(lk, on=["game_id", "seq_int"], how="left", validate="many_to_one")
    assert len(m) == len(tk) and m["period"].notna().all()
    tk["period"] = m["period"].to_numpy().astype(int)
    tk["brk"], tk["stopped"], tk["kind"] = kinds(m["period"], m["seconds_remaining"], m["next_period"], m["next_sr"], m["next_type"])
    tk["reg"] = tk["period"] <= 4
    tk["bm"] = (tk["market_p"] - tk["y"]) ** 2
    lag = pd.read_parquet(LAGT / "inplay_subset.parquet")
    assert (lag["game_id"].to_numpy() == ip["game_id"].to_numpy()).all() and (lag["timestamp"].to_numpy() == ip["timestamp"].to_numpy()).all()
    PT = {"v1": ip["model_p"].to_numpy(float), "stern2": bench.predict("stern2", ip),
          "v1_lag5": lag["model_p"].to_numpy(float), "stern2_lag5": bench.predict("stern2", lag)}
    held_t, interp_t = clocks(pbp, tk["game_id"].to_numpy(), tk["timestamp"].to_numpy())
    reg = tk["reg"].to_numpy()
    ic = tk.assign(seconds_remaining=np.where(reg, interp_t, tk["seconds_remaining"].to_numpy()))
    PT["v1_ic"], PT["stern2_ic"] = bench.predict("v1", ic), bench.predict("stern2", ic)
    for k, p in PT.items():
        tk[f"p_{k}"] = p; tk[f"a_{k}"] = (p - tk["y"]) ** 2 - tk["bm"]
    tk["since"], tk["until"], tk["s_last"], tk["s_next"] = score_clock(tk["game_id"].to_numpy(), tk["timestamp"].to_numpy(), EV)
    dclk = (interp_t - tk["seconds_remaining"].to_numpy())[reg]
    clock_check = {"reg_ticks_interp_below_held_share": float(np.mean(dclk < -1e-9)),
                   "reg_ticks_interp_minus_held_s": {"p10": float(np.quantile(dclk, .1)), "median": float(np.median(dclk)), "mean": float(dclk.mean())},
                   "reg_ticks_held_recomputed_equals_tick_clock": float(np.mean(np.abs(held_t[reg] - tk["seconds_remaining"].to_numpy()[reg]) < 1e-9))}

    # ================================================================= the 10-s game-clock grid (as _v15_estimands / _v16_extra)
    grid = V.clock_marks(pbp, np.arange(2880 - STEP, 0, -STEP)).merge(uni, on="game_id", how="left")
    grid = V.price_at(joint, grid)
    grid["series"] = grid["game_id"].map(g2s); grid["y"] = grid["game_id"].map(hw).astype(float)
    assert grid["market_p"].notna().all() and grid["elo_diff"].notna().all()
    grid["bm"] = (grid["market_p"] - grid["y"]) ** 2
    held_g, interp_g = clocks(pbp, grid["game_id"].to_numpy(), grid["t"].to_numpy())
    gh = grid.assign(seconds_remaining=held_g)
    for k in KEYS:
        grid[f"p_{k}"] = bench.predict(k, grid); grid[f"a_{k}"] = (grid[f"p_{k}"] - grid["y"]) ** 2 - grid["bm"]
        grid[f"a_{k}_h"] = (bench.predict(k, gh) - grid["y"]) ** 2 - grid["bm"]
    clock_check.update(grid_held_minus_mark_s={"median": float(np.median(held_g - grid["mark"])), "mean": float(np.mean(held_g - grid["mark"])), "p90": float(np.quantile(held_g - grid["mark"], .9))},
                       grid_interp_equals_mark_share=float(np.mean(np.abs(interp_g - grid["mark"]) < 0.5)))
    pooled_grid_v1 = float(grid["a_v1"].mean())
    assert abs(pooled_grid_v1 - (-0.0007417604042895499)) < 1e-9, pooled_grid_v1          # reproduces v1.6's game-clock estimate
    grid["since"], grid["until"], grid["s_last"], grid["s_next"] = score_clock(grid["game_id"].to_numpy(), grid["t"].to_numpy(), EV)

    # ================================================================= a WALL-clock grid: one point per 10 s of real time while in play, regulation incl. breaks
    # (a diagnostic, not a proposed estimand: it splits tick -> game-clock into trade intensity vs wall time, and wall time vs game clock)
    chk = state_at(pbp, tk[["game_id", "timestamp"]], "timestamp")
    clock_check["state_at_reproduces_tick_score_and_clock"] = float(((chk["score_diff"].to_numpy() == tk["score_diff"].to_numpy()) &
                                                                    (chk["seconds_remaining"].to_numpy() == tk["seconds_remaining"].to_numpy())).mean())
    span = tk.groupby("game_id")["timestamp"].agg(["min", "max"])
    wg = pd.concat([pd.DataFrame({"game_id": g, "t": np.arange(r["min"], r["max"] + 1, STEP, dtype="int64")}) for g, r in span.iterrows()], ignore_index=True)
    wg = pd.concat([wg, state_at(pbp, wg, "t").drop(columns=["game_id", "t"])], axis=1)
    wg = wg[wg["period"] <= 4].reset_index(drop=True)
    wg = V.price_at(joint, wg).merge(uni, on="game_id", how="left")
    wg["series"] = wg["game_id"].map(g2s); wg["y"] = wg["game_id"].map(hw).astype(float)
    assert wg["market_p"].notna().all() and wg["elo_diff"].notna().all()
    wg["bm"] = (wg["market_p"] - wg["y"]) ** 2
    for k in KEYS:
        wg[f"p_{k}"] = bench.predict(k, wg); wg[f"a_{k}"] = (wg[f"p_{k}"] - wg["y"]) ** 2 - wg["bm"]
    wg["since"], wg["until"], wg["s_last"], wg["s_next"] = score_clock(wg["game_id"].to_numpy(), wg["t"].to_numpy(), EV)
    wg["quarter"] = "Q" + wg["period"].astype(int).astype(str)
    nxt = pbp[["game_id", "event_ts", "seconds_remaining", "period", "event_type_text"]].sort_values("event_ts", kind="stable").rename(
        columns={"event_ts": "next_ts", "seconds_remaining": "next_sr", "period": "next_period", "event_type_text": "next_type"})
    mw = pd.merge_asof(wg[["game_id", "t"]].assign(_i=np.arange(len(wg))).sort_values("t", kind="stable"), nxt, left_on="t", right_on="next_ts", by="game_id",
                       direction="forward", allow_exact_matches=False).sort_values("_i")
    wg["brk"], wg["stopped"], wg["kind"] = kinds(wg["period"], wg["seconds_remaining"], mw["next_period"], mw["next_sr"], mw["next_type"])
    out["clock_check"] = clock_check

    # strata labels on both samples
    tk["quarter"] = np.where(tk["period"] <= 4, "Q" + tk["period"].astype(str), "OT")
    grid["quarter"] = "Q" + np.ceil((2880 - grid["mark"]) / 720).astype(int).astype(str)
    for d in (tk, grid, wg):
        d["since_b"] = cut(d["since"], SINCE)
        d["price_b"] = cut((d["market_p"] - .5).abs(), PRICE)
        d["margin_b"] = cut(d["score_diff"].abs(), MARGIN)
    # each regulation tick's 10-s clock cell: the last grid mark passed at or before it (ticks before the first mark: the first mark)
    gs = grid.reset_index().rename(columns={"index": "gi"}).sort_values(["t", "mark"], ascending=[True, False], kind="stable")
    R = tk.loc[reg, ["game_id", "timestamp"]].reset_index().sort_values("timestamp", kind="stable")
    a = pd.merge_asof(R, gs[["game_id", "t", "gi"]], left_on="timestamp", right_on="t", by="game_id", direction="backward")
    first_gi = gs.groupby("game_id")["gi"].first()
    a["gi"] = a["gi"].fillna(a["game_id"].map(first_gi)).astype(int)
    tk["cell10"] = -1; tk.loc[a["index"].to_numpy(), "cell10"] = a["gi"].to_numpy()
    grid["cell10"] = np.arange(len(grid))
    grid["minute"] = np.minimum((2880 - grid["mark"]) // 60, 47).astype(int)
    tk["minute"] = -1; tk.loc[reg, "minute"] = grid["minute"].to_numpy()[tk.loc[reg, "cell10"].to_numpy()]
    for d in (tk, grid):
        d["q_x_since"] = d["quarter"] + "|" + d["since_b"]
        d["price_x_margin"] = d["price_b"] + "|" + d["margin_b"]
        d["all4"] = d["quarter"] + "|" + d["since_b"] + "|" + d["price_b"] + "|" + d["margin_b"]

    # ================================================================= where ticks fall
    T_r = tk[reg]
    cnt = T_r.groupby(["game_id", "cell10"]).size()
    conc = []
    for g, s in cnt.groupby(level=0):
        ncell = int((grid["game_id"] == g).sum()); v = np.sort(s.to_numpy())[::-1]
        k50 = int(np.searchsorted(np.cumsum(v) / v.sum(), 0.5) + 1); conc.append({"cells_for_half": k50 / ncell, "cells_with_ticks": len(v) / ncell})
    conc = pd.DataFrame(conc)
    last5 = (tk["period"] == 4) & (tk["seconds_remaining"] <= 300)
    gpg = grid.groupby("game_id").size()
    out["where"] = {
        "ticks": int(len(tk)), "regulation_ticks": int(reg.sum()), "grid_points": int(len(grid)),
        "share_overtime": float((~tk["reg"]).mean()), "overtime_games": int(tk.loc[~tk["reg"], "game_id"].nunique()),
        "overtime_share_within_overtime_games": float((~tk["reg"]).groupby(tk["game_id"]).mean()[lambda s: s > 0].mean()),
        "share_breaks_between_periods": float(tk["brk"].mean()),
        "share_clock_stopped_within_period": float(tk["stopped"].mean()), "share_clock_can_run": float(1 - tk["brk"].mean() - tk["stopped"].mean()),
        "share_final_5min_regulation": float(last5.mean()), "grid_share_final_5min_regulation": float((grid["mark"] <= 300).mean()),
        "share_final_5min_regulation_or_ot": float((last5 | ~tk["reg"]).mean()),
        "half_of_a_games_regulation_ticks_fall_in_share_of_its_10s_cells": {"median": float(conc["cells_for_half"].median()), "mean": float(conc["cells_for_half"].mean())},
        "share_of_10s_cells_with_any_tick": {"median": float(conc["cells_with_ticks"].median())},
        "ticks_per_game": {"min": int(tk.groupby("game_id").size().min()), "median": float(tk.groupby("game_id").size().median()), "max": int(tk.groupby("game_id").size().max())},
        "grid_points_per_game": {"min": int(gpg.min()), "median": float(gpg.median()), "max": int(gpg.max())},
        "games_effective_under_tick_weights": float(tk.groupby("game_id").size().sum() ** 2 / (tk.groupby("game_id").size() ** 2).sum()),
        "grid_price_stale_s": {"median": float(grid["stale_s"].median()), "p90": float(grid["stale_s"].quantile(.9))}}
    bk = []
    tsh = T_r.groupby("game_id")["kind"].value_counts(normalize=True).unstack(fill_value=0)
    wsh = wg.groupby("game_id")["kind"].value_counts(normalize=True).unstack(fill_value=0)
    for lab in ("clock_can_run", "stopped_next_free_throw", "stopped_other", "break_between_periods"):
        tt, ww = T_r[T_r["kind"] == lab], wg[wg["kind"] == lab]
        r = {"kind": lab, "regulation_tick_share_game_equal": float(tsh[lab].mean()), "wall_grid_share_game_equal": float(wsh[lab].mean()),
             "ticks_per_wall_10s": float(len(tt) / len(ww)), "market_brier_tick": float(tt["bm"].mean()), "market_brier_wall": float(ww["bm"].mean())}
        for k in KEYS:
            r[f"tick_{k}_minus_market"] = slim(V.infer(tt[f"a_{k}"].to_numpy(), tt["series"].to_numpy()))
            r[f"wall_{k}_minus_market"] = slim(V.infer(ww[f"a_{k}"].to_numpy(), ww["series"].to_numpy()))
        bk.append(r)
    out["where"]["by_kind_regulation"] = {"note": "regulation ticks vs the wall-clock grid (one point per 10 s of real time). The game-clock grid has no points while the clock is stopped "
                                                  "or between periods. Brier differences pooled within kind, series-level inference.", "rows": bk}

    # ================================================================= strata tables
    def table(col, labels):
        rows = []
        tg = tk.groupby("game_id")[col].value_counts(normalize=True).unstack(fill_value=0)
        gg = grid.groupby("game_id")[col].value_counts(normalize=True).unstack(fill_value=0)
        wgg = wg.groupby("game_id")[col].value_counts(normalize=True).unstack(fill_value=0)
        for lab in labels:
            ts_, gs_, ws_ = tk[tk[col] == lab], grid[grid[col] == lab], wg[wg[col] == lab]
            r = {"stratum": lab, "ticks": int(len(ts_)), "tick_share": float(len(ts_) / len(tk)), "tick_share_game_equal": float(tg[lab].mean()) if lab in tg else 0.0,
                 "grid_points": int(len(gs_)), "grid_share": float(len(gs_) / len(grid)), "grid_share_game_equal": float(gg[lab].mean()) if lab in gg else 0.0,
                 "wall_grid_share_game_equal": float(wgg[lab].mean()) if lab in wgg else 0.0,
                 "market_brier_tick": float(ts_["bm"].mean()) if len(ts_) else None, "market_brier_grid": float(gs_["bm"].mean()) if len(gs_) else None}
            r["over_representation_tick_vs_grid"] = r["tick_share_game_equal"] / r["grid_share_game_equal"] if r["grid_share_game_equal"] > 0 else None
            r["over_representation_tick_vs_wall"] = r["tick_share_game_equal"] / r["wall_grid_share_game_equal"] if r["wall_grid_share_game_equal"] > 0 else None
            for k in KEYS:
                r[f"wall_{k}_minus_market"] = float(ws_[f"a_{k}"].mean()) if len(ws_) else None
            for k in KEYS:
                r[f"grid_{k}_minus_market"] = slim(V.infer(gs_[f"a_{k}"].to_numpy(), gs_["series"].to_numpy(), label=f"grid/{col}/{lab}/{k}")) if len(gs_) and gs_["series"].nunique() > 2 else None
                r[f"tick_{k}_minus_market"] = slim(V.infer(ts_[f"a_{k}"].to_numpy(), ts_["series"].to_numpy(), label=f"tick/{col}/{lab}/{k}")) if len(ts_) and ts_["series"].nunique() > 2 else None
            rows.append(r)
        return rows

    out["strata"] = {"quarter": table("quarter", ["Q1", "Q2", "Q3", "Q4", "OT"]), "since_score": table("since_b", SINCE[1]),
                     "abs_price_minus_half": table("price_b", PRICE[1]), "abs_margin": table("margin_b", MARGIN[1])}

    # ================================================================= reweighting the game-equal grid to the ticks' within-game shares
    A = [f"a_{k}" for k in KEYS]; AH = [f"a_{k}_h" for k in KEYS]
    base = {"tick_all": ge(tk, A + ["bm"]), "tick_reg": ge(T_r, A + ["bm"]),
            "tick_reg_interp_clock": ge(T_r, [f"a_{k}_ic" for k in KEYS]).set_axis(A, axis=1),
            "wall_grid": ge(wg, A + ["bm"]), "grid": ge(grid, A + ["bm"]), "grid_held_clock": ge(grid, AH).set_axis(A, axis=1)}
    games = base["grid"].index
    for b in base.values():
        assert list(b.index) == list(games)
    cl = gser.reindex(games).to_numpy()
    inf = lambda v, lab="": slim(V.infer(np.asarray(v, float), cl, label=lab))
    levels = {n: {k: float(b[f"a_{k}"].mean()) for k in KEYS} for n, b in base.items()}
    for n in ("tick_all", "tick_reg", "wall_grid", "grid"):
        levels[n]["market_brier"] = float(base[n]["bm"].mean())
    step_full = {k: levels["tick_all"][k] - levels["grid"][k] for k in KEYS}
    step_reg = {k: levels["tick_reg"][k] - levels["grid"][k] for k in KEYS}
    comp = {}
    for k in KEYS:
        c = f"a_{k}"
        comp[k] = {"full_step_tick_all_minus_grid": inf(base["tick_all"][c] - base["grid"][c]),
                   "overtime_tick_all_minus_tick_reg": inf(base["tick_all"][c] - base["tick_reg"][c]),
                   "regulation_step_tick_reg_minus_grid": inf(base["tick_reg"][c] - base["grid"][c]),
                   "clock_on_ticks_tick_reg_minus_tick_reg_interp": inf(base["tick_reg"][c] - base["tick_reg_interp_clock"][c]),
                   "clock_on_grid_grid_held_minus_grid": inf(base["grid_held_clock"][c] - base["grid"][c]),
                   "tick_reg_interp_minus_grid": inf(base["tick_reg_interp_clock"][c] - base["grid"][c]),
                   "trade_intensity_tick_reg_minus_wall_grid": inf(base["tick_reg"][c] - base["wall_grid"][c]),
                   "stoppage_time_wall_grid_minus_grid": inf(base["wall_grid"][c] - base["grid"][c])}
    strat = {}
    for name in ("quarter", "since_b", "price_b", "margin_b", "q_x_since", "price_x_margin", "all4", "minute", "cell10"):
        rw, um, um_pooled = reweight(T_r, T_r[name], grid, grid[name], A + ["bm"])
        rwh, _, _ = reweight(T_r, T_r[name], grid, grid[name], AH)
        rwh.columns = A
        rev, um_rev, _ = reweight(grid, grid[name], T_r, T_r[name], A + ["bm"])
        rev_ic, _, _ = reweight(grid, grid[name], T_r, T_r[name], [f"a_{k}_ic" for k in KEYS]); rev_ic.columns = A
        for x in (rw, rwh, rev, rev_ic):
            assert list(x.index) == list(games)
        s = {"cells": int(pd.Series(grid[name]).nunique()), "tick_weight_in_cells_without_grid_points": {"pooled": um_pooled, "mean_over_games": float(um.mean()), "max_over_games": float(um.max())},
             "grid_weight_in_cells_without_ticks_mean_over_games": float(um_rev.mean()),
             "market_brier_grid_reweighted": float(rw["bm"].mean()), "market_brier_ticks_at_grid_shares": float(rev["bm"].mean())}
        for k in KEYS:
            c = f"a_{k}"
            s[k] = {"grid_reweighted": float(rw[c].mean()),
                    "explained_rw_minus_grid": inf(rw[c] - base["grid"][c]), "remaining_tick_reg_minus_rw": inf(base["tick_reg"][c] - rw[c]),
                    "share_of_regulation_step": float((rw[c].mean() - levels["grid"][k]) / step_reg[k]),
                    "share_of_full_step": float((rw[c].mean() - levels["grid"][k]) / step_full[k]),
                    "held_clock_grid_reweighted": float(rwh[c].mean()),
                    "held_clock_share_of_regulation_step": float((rwh[c].mean() - levels["grid"][k]) / step_reg[k]),
                    "remaining_tick_reg_minus_held_rw": inf(base["tick_reg"][c] - rwh[c]),
                    "reverse_ticks_at_grid_shares": float(rev[c].mean()),
                    "reverse_explained_tick_reg_minus_rev": inf(base["tick_reg"][c] - rev[c]),
                    "reverse_share_of_regulation_step": float((levels["tick_reg"][k] - rev[c].mean()) / step_reg[k]),
                    "reverse_interp_clock_ticks_at_grid_shares": float(rev_ic[c].mean()),
                    "reverse_interp_share_of_regulation_step": float((levels["tick_reg"][k] - rev_ic[c].mean()) / step_reg[k])}
        strat[name] = s
    # what is left after the 10-s cell reweighting, tick by tick: a_tick - a_grid(its cell), summed by kind of tick within games / regulation ticks, games equal
    kind = T_r["kind"].to_numpy()
    resid = {}
    for k in KEYS:
        dlt = T_r[f"a_{k}"].to_numpy() - grid[f"a_{k}"].to_numpy()[T_r["cell10"].to_numpy()]
        D = pd.DataFrame({"game_id": T_r["game_id"].to_numpy(), "d": dlt, "kind": kind, "since_b": T_r["since_b"].to_numpy()})
        ng = D.groupby("game_id").size()
        r = {"total": inf(D.groupby("game_id")["d"].mean().reindex(games))}
        for col in ("kind", "since_b"):
            for lab in sorted(D[col].unique()):
                contrib = (D["d"].where(D[col] == lab, 0.0)).groupby(D["game_id"]).sum().div(ng).reindex(games)
                r[f"{col}={lab}"] = {"tick_share_game_equal": float((D[col] == lab).groupby(D["game_id"]).mean().mean()), "contribution": inf(contrib)}
        resid[k] = r
    strat["cell10"]["remaining_by_kind_of_tick"] = resid
    out["reweighting"] = {"note": "game-equal throughout: per-game values, games weighted equally, inference on per-game differences clustered by series. "
                                  "tick_reg = regulation ticks (period <= 4, incl. the breaks after periods 1-3); grid = one point per 10 s of regulation clock. "
                                  "Shares are of the regulation step tick_reg - grid (and of the full step tick_all - grid). held_clock: grid marks with the model "
                                  "reading the clock held at the last event, as ticks do. reverse: tick stratum means at the grid's within-game shares.",
                          "levels": levels, "full_step": step_full, "regulation_step": step_reg, "components": comp, "stratifications": strat}

    # ================================================================= the seconds around a scoring stamp
    win = {"after_0_5": (tk["since"] >= 0) & (tk["since"] < 5), "after_5_10": (tk["since"] >= 5) & (tk["since"] < 10), "after_0_10": tk["since"] < 10,
           "after_10_30": (tk["since"] >= 10) & (tk["since"] < 30), "after_30_60": (tk["since"] >= 30) & (tk["since"] < 60),
           "before_0_5": (tk["until"] > 0) & (tk["until"] <= 5), "before_5_10": (tk["until"] > 5) & (tk["until"] <= 10), "before_0_10": (tk["until"] > 0) & (tk["until"] <= 10),
           "before_10_30": (tk["until"] > 10) & (tk["until"] <= 30)}
    sgn_col = lambda w: "s_last" if w.startswith("after") else "s_next"
    models = ("v1", "stern2", "v1_lag5", "stern2_lag5", "v1_ic", "stern2_ic")
    SW = {"note": "after_a_b: a <= s since the last scoring stamp < b; before_a_b: a < s until the next scoring stamp <= b (windows can overlap, e.g. between free throws). "
                  "signed_gap = sign of that scoring event (+1 home) x (model - price): positive = the model is further toward the scoring team than the price. "
                  "_lag5: the model shown each event 5 s late; _ic: the model with the clock interpolated as on the grid.", "windows": {}}
    for wname, w in win.items():
        w = w.to_numpy(); d = tk[w]
        r = {"tick_share": float(w.mean()), "tick_share_game_equal": float(pd.Series(w).groupby(tk["game_id"].to_numpy()).mean().mean()), "ticks": int(w.sum()),
             "market_brier": float(d["bm"].mean())}
        for k in models:
            r[f"brier_{k}_minus_market"] = slim(V.infer(d[f"a_{k}"].to_numpy(), d["series"].to_numpy()))
            r[f"signed_gap_{k}"] = slim(V.infer(d[sgn_col(wname)].to_numpy() * (d[f"p_{k}"].to_numpy() - d["market_p"].to_numpy()), d["series"].to_numpy()))
        SW["windows"][wname] = r
    a10 = (tk["since"] < 10).to_numpy(); ga10 = (grid["since"] < 10).to_numpy()
    SW["first_10s_after_score"] = {
        "tick_share": float(a10.mean()), "tick_share_regulation": float(a10[reg].mean()), "tick_share_game_equal": SW["windows"]["after_0_10"]["tick_share_game_equal"],
        "grid_share": float(ga10.mean()), "wall_grid_share_game_equal": float((wg["since"] < 10).groupby(wg["game_id"]).mean().mean()),
        "grid": {k: slim(V.infer(grid.loc[ga10, f"a_{k}"].to_numpy(), grid.loc[ga10, "series"].to_numpy())) for k in KEYS},
        "grid_signed_gap": {k: slim(V.infer(grid.loc[ga10, "s_last"].to_numpy() * (grid.loc[ga10, f"p_{k}"].to_numpy() - grid.loc[ga10, "market_p"].to_numpy()), grid.loc[ga10, "series"].to_numpy())) for k in KEYS}}
    for k in KEYS + ("v1_lag5", "stern2_lag5"):
        av = tk[f"a_{k}"].to_numpy()
        gm_all = pd.Series(av).groupby(tk["game_id"].to_numpy()).mean()
        gm_ex = pd.Series(av[~a10]).groupby(tk["game_id"].to_numpy()[~a10]).mean()
        SW["first_10s_after_score"][k] = {"tick_estimate": float(av.mean()), "contribution_of_window_to_tick_estimate": float(av[a10].sum() / len(av)),
                                          "tick_estimate_without_window": float(av[~a10].mean()), "game_equal_estimate": float(gm_all.mean()),
                                          "game_equal_estimate_without_window": float(gm_ex.mean()),
                                          "without_window": slim(V.infer(av[~a10], tk["series"].to_numpy()[~a10]))}
    out["score_window"] = SW

    # ================================================================= the three estimands side by side (context for the assessment)
    est = json.loads((T / "v15_estimands.json").read_text())["estimands"]
    out["estimands_context"] = {n: {"v1": est[n]["v1"]["effect"], "stern2": est[n]["stern2"]["effect"], "MDE80_v1": est[n]["v1"]["MDE80"],
                                    "market_skill": est[n]["market_skill_over_base_rate"], "MDE80_v1_over_skill": est[n]["v1"]["MDE80"] / est[n]["market_skill_over_base_rate"],
                                    "G_eff_series": est[n]["v1"]["G_eff"]} for n in ("tick", "game_equal", "game_clock")}

    OUT.write_text(json.dumps(out, indent=1, default=float))
    report(out)


def report(o):
    w = o["where"]
    print(f"WHERE  ticks {w['ticks']:,}: OT {100*w['share_overtime']:.1f}%, breaks between periods {100*w['share_breaks_between_periods']:.1f}%, clock stopped {100*w['share_clock_stopped_within_period']:.1f}%, "
          f"final 5 min of regulation {100*w['share_final_5min_regulation']:.1f}% (grid {100*w['grid_share_final_5min_regulation']:.1f}%); half of a game's regulation ticks in "
          f"{100*w['half_of_a_games_regulation_ticks_fall_in_share_of_its_10s_cells']['median']:.1f}% of its 10-s cells; effective games under tick weights {w['games_effective_under_tick_weights']:.1f}")
    for r in w["by_kind_regulation"]["rows"]:
        print(f"  {r['kind']:24s} ticks {100*r['regulation_tick_share_game_equal']:5.1f}%  wall {100*r['wall_grid_share_game_equal']:5.1f}%  ticks/10s {r['ticks_per_wall_10s']:.2f}  " +
              "  ".join(f"{k}: tick {r[f'tick_{k}_minus_market']['effect']:+.4f} wall {r[f'wall_{k}_minus_market']['effect']:+.4f} (P {r[f'wall_{k}_minus_market']['p_rad']:.3f})" for k in KEYS))
    for name, rows in o["strata"].items():
        print(f"STRATA {name}")
        for r in rows:
            g1, g2 = r["grid_v1_minus_market"], r["grid_stern2_minus_market"]; t1 = r["tick_v1_minus_market"]
            print(f"  {r['stratum']:7s} tick {100*r['tick_share']:5.1f}% (ge {100*r['tick_share_game_equal']:5.1f}%)  grid {100*r['grid_share']:5.1f}%  wall {100*r['wall_grid_share_game_equal']:5.1f}%  " +
                  (f"grid v1 {g1['effect']:+.4f} (P {g1['p_rad']:.3f})  stern2 {g2['effect']:+.4f} (P {g2['p_rad']:.3f})  " if g1 else "grid -  ") +
                  (f"tick v1 {t1['effect']:+.4f}" if t1 else ""))
    R = o["reweighting"]
    print("LEVELS", {n: {k: round(v, 5) for k, v in d.items()} for n, d in R["levels"].items()})
    for k in KEYS:
        print(f"  {k}: full step {R['full_step'][k]:+.5f}, regulation step {R['regulation_step'][k]:+.5f}; " +
              "; ".join(f"{n} {c['effect']:+.5f} (P {c['p_rad']:.3f})" for n, c in R["components"][k].items()))
        for n, s in R["stratifications"].items():
            x = s[k]
            print(f"    {n:15s} explains {100*x['share_of_regulation_step']:6.1f}% (P {x['explained_rw_minus_grid']['p_rad']:.3f}); remaining {x['remaining_tick_reg_minus_rw']['effect']:+.5f} "
                  f"(P {x['remaining_tick_reg_minus_rw']['p_rad']:.3f}); with held clock {100*x['held_clock_share_of_regulation_step']:6.1f}%; reverse {100*x['reverse_share_of_regulation_step']:6.1f}% "
                  f"(interp {100*x['reverse_interp_share_of_regulation_step']:6.1f}%); unmatched {100*s['tick_weight_in_cells_without_grid_points']['pooled']:.1f}%")
    S = o["score_window"]; f = S["first_10s_after_score"]
    for k in KEYS:
        print(f"  {k} cell10 remainder by kind: " + "; ".join(f"{n} {v['contribution']['effect']:+.5f} (share {100*v['tick_share_game_equal']:.0f}%, P {v['contribution']['p_rad']:.3f})"
                                                           for n, v in R["stratifications"]["cell10"]["remaining_by_kind_of_tick"][k].items() if n != "total"))
    print(f"SCORE WINDOW first 10 s: tick share {100*f['tick_share']:.1f}% (ge {100*f['tick_share_game_equal']:.1f}%), wall grid {100*f['wall_grid_share_game_equal']:.1f}%, grid {100*f['grid_share']:.1f}%")
    for k in ("v1", "stern2", "v1_lag5", "stern2_lag5"):
        x = f[k]; print(f"  {k}: tick {x['tick_estimate']:+.5f}, window contributes {x['contribution_of_window_to_tick_estimate']:+.5f}, without window {x['tick_estimate_without_window']:+.5f}")
    for wn, r in S["windows"].items():
        print(f"  {wn:12s} share {100*r['tick_share']:5.1f}%  " + "  ".join(f"{k}: B {r[f'brier_{k}_minus_market']['effect']:+.4f} gap {r[f'signed_gap_{k}']['effect']:+.4f}" for k in ("v1", "stern2", "v1_lag5", "v1_ic")))


if __name__ == "__main__":
    main()
