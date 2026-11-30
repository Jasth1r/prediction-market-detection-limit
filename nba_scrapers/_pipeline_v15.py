# -*- coding: utf-8 -*-
"""v1.5 sample trees: the complete 85-game sample with the game clock repaired.

Two defects in how a tick was given its game clock were found in a referee-style read of v1.4.
Neither raised an error.

  (1) Missing event clocks. 1,464 play-by-play events in 25 of the games added in the September and
      November rebuilds carried no seconds_remaining: the bare-decimal clock format ESPN uses under
      60 s was parsed for the original 54 games but not in the rebuild. A tick whose last event was
      one of them was treated as if the game had just started (2,880 s minus the wall-clock time since
      that event).
  (2) A clock that kept running. Between events the clock was run down by wall-clock time, so it went
      on running through time-outs, free throws, quarter breaks and half-time.

v1 has no interaction term, so its probability barely depends on the clock; v2, the closed-form
models and the tree model do. Nothing in data/w5, data/w5_v1merged or data/w5_v1full is modified.

Trees written (all under data/):
  w5_v15         clock = the clock of the most recent play-by-play event ("hold"): causal, exact while
                 the ball is dead, too high by at most the game-clock gap to the next event otherwise.
                 This is the analysis sample of v1.5.
  w5_v15_clamp   clock = last event's clock minus wall-clock time since it, never below the clock of
                 the next event ("clamp"): exact in live play, too low by at most the same gap while
                 the ball is dead. Sensitivity; the true clock lies between the two.
  w5_v15_lag5    as w5_v15, but the model is shown every event 5 s late. Sensitivity for the head start
                 a model fed from the play-by-play stamp has over traders watching a delayed picture.

Stages
  build   the three trees: repaired play-by-play, tick join, v1 probabilities, in-play subset, clock audit
  w5      events table + the unmodified W5 scripts (H2, H3, H4) + _w8_h234, via a shadow root   [w5_v15]
  w8      _w8_reimpl, _w8_diagnostics, _h2_clustered_across_anchors, _v12_descriptives          [w5_v15]
  supp    _v13_supplement, _v13_model_ladder, _v13_checks                                       [w5_v15]
  sens    _w8_reimpl + _v13_model_ladder on the two sensitivity trees

Usage (repo root):
  <venv python> nba_scrapers/_pipeline_v15.py --stage all
"""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCR = ROOT / "nba_scrapers"
DATA_HOME = Path(os.environ.get("PMKT_DATA_HOME", "/Users/jkb/Desktop/haifeng_2/data"))   # where sample trees are kept (untracked)
PY = os.environ.get("PMKT_PY", "/Users/jkb/Desktop/haifeng_2/poly_data/.venv/bin/python")
SRC = ROOT / "data/w5_v1full"
MODELS = ROOT / "data/models"
FEATURES = ["score_diff", "seconds_remaining", "elo_diff", "home"]
MAIN, CLAMP, LAG = "w5_v15", "w5_v15_clamp", "w5_v15_lag5"
LAG_S = 5
sys.path.insert(0, str(SCR))


def tree_dir(name):
    """data/<name>, created in the data home and linked into this checkout when the two differ."""
    here, home = ROOT / "data" / name, DATA_HOME / name
    home.mkdir(parents=True, exist_ok=True)
    if not here.exists():
        here.symlink_to(home)
    return here


def fixed_pbp():
    """The play-by-play with every event's seconds_remaining rebuilt from period and clock_display.
    Regulation: (4 - period) * 720 + period clock; overtime: the period clock (the project's convention)."""
    from clock_parser import parse_clock
    pbp = pd.read_parquet(SRC / "playoff_pbp.parquet")
    pc = pbp["clock_display"].apply(parse_clock)
    assert pc.notna().all(), "unparseable clock_display"
    sr = np.where(pbp["period"] <= 4, (4 - pbp["period"]) * 720 + pc, pc).astype(float)
    had = pbp["seconds_remaining"].notna()
    assert float(np.abs(sr[had] - pbp.loc[had, "seconds_remaining"]).max()) == 0.0     # the rule reproduces every clock that was there
    audit = {"events": int(len(pbp)), "events_without_clock": int((~had).sum()), "games_with_such_events": int(pbp.loc[~had, "game_id"].nunique()),
             "all_under_60s_of_a_period": bool((pc[~had] < 60).all())}
    pbp["seconds_remaining"] = sr
    return pbp, audit


def _events(pbp, shift=0):
    e = pbp[["game_id", "sequence_number", "wallclock_utc", "home_score", "away_score", "seconds_remaining", "event_type_text", "period"]].copy()
    e["event_ts"] = pd.to_datetime(e["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64") + shift
    e["seq_int"] = pd.to_numeric(e["sequence_number"], errors="coerce")
    e = e.sort_values(["game_id", "event_ts", "seq_int"], kind="stable")
    return e.sort_values("event_ts", kind="stable").reset_index(drop=True)          # stable: the last event of a second is the last by sequence


def build(name, clock="hold", lag=0):
    T = tree_dir(name)
    for f in ("market_p_series.parquet", "market_universe.parquet", "playoff_games.parquet", "trades_merged.parquet"):
        if not (T / f).exists():
            (T / f).symlink_to((SRC / f).resolve())
    for f in ("v13_scope_counts.json", "v13_endpoint_crosscheck.json", "v13_supplement_v2only_gate.json"):
        shutil.copyfile(SRC / f, T / f)                           # scope counts, the endpoint cross-check and the V2-only gate do not depend on the clock
    pbp, audit = fixed_pbp()
    pbp.to_parquet(T / "playoff_pbp.parquet", index=False)

    mp = pd.read_parquet(SRC / "market_p_series.parquet").sort_values("timestamp_utc", kind="stable")
    uni = pd.read_parquet(SRC / "market_universe.parquet")[["game_id", "elo_diff"]]
    ev = _events(pbp)
    cols = ["game_id", "event_ts", "home_score", "away_score", "seconds_remaining", "sequence_number", "event_type_text", "period"]
    seen = pd.merge_asof(mp, ev[cols], left_on="timestamp_utc", right_on="event_ts", by="game_id", direction="backward")       # what has happened (defines in-play)
    info = seen if lag == 0 else pd.merge_asof(mp, _events(pbp, lag)[cols], left_on="timestamp_utc", right_on="event_ts", by="game_id", direction="backward")
    nxt = pd.merge_asof(mp, ev[["game_id", "event_ts", "seconds_remaining", "period"]].rename(columns={"seconds_remaining": "sr_next", "event_ts": "ts_next", "period": "per_next"}),
                        left_on="timestamp_utc", right_on="ts_next", by="game_id", direction="forward", allow_exact_matches=False)
    j = mp.copy()
    j["home_score"] = pd.to_numeric(info["home_score"]).fillna(0).to_numpy()
    j["away_score"] = pd.to_numeric(info["away_score"]).fillna(0).to_numpy()
    j["score_diff"] = j["home_score"] - j["away_score"]
    prev = info["seconds_remaining"].fillna(2880).to_numpy()                            # no event yet: tip-off state
    elapsed = (j["timestamp_utc"].to_numpy() - info["event_ts"].fillna(j["timestamp_utc"]).to_numpy()).clip(min=0)
    if clock == "hold":
        sr = prev
    elif clock == "clamp":
        sr = np.clip(prev - elapsed, 0, None)
        has = nxt["sr_next"].notna().to_numpy()
        sr = np.where(has, np.maximum(sr, nxt["sr_next"].fillna(0).to_numpy()), sr)
    else:
        raise ValueError(clock)
    j["seconds_remaining"] = sr
    j = j.merge(uni, on="game_id", how="left")
    assert j["elo_diff"].notna().all()
    j["home"] = 1
    j["model_p"] = joblib.load(MODELS / "nba_wp_model.pkl").predict_proba(j[FEATURES])[:, 1]
    j["last_pbp_event_id"] = seen["sequence_number"].to_numpy(); j["last_pbp_event_type"] = seen["event_type_text"].to_numpy()
    joint = j.rename(columns={"market_p_home": "market_p"})[["game_id", "timestamp_utc", "market_p", "model_p", "score_diff", "seconds_remaining",
                                                             "elo_diff", "last_pbp_event_id", "last_pbp_event_type"]]
    joint.to_parquet(T / "joint_series.parquet", index=False)

    pg = pd.read_parquet(SRC / "playoff_games.parquet")[["game_id", "home_score_final", "away_score_final"]]
    pg["home_score_final"] = pd.to_numeric(pg["home_score_final"]); pg["away_score_final"] = pd.to_numeric(pg["away_score_final"])
    pg["home_wins_final"] = (pg["home_score_final"] > pg["away_score_final"]).astype(int)
    keep = (joint["last_pbp_event_id"].notna() & (joint["last_pbp_event_type"] != "End Game")).to_numpy()
    ip = joint[keep].merge(pg, on="game_id", how="left")
    assert ip["home_wins_final"].notna().all()
    ip["diff"] = ip["market_p"] - ip["model_p"]; ip["abs_diff"] = ip["diff"].abs()
    ip = ip.rename(columns={"timestamp_utc": "timestamp"})
    ip.to_parquet(T / "inplay_subset.parquet", index=False)

    # ---- the sample is the same ticks as v1.4; only the model's clock (and so its probability) differs
    old = pd.read_parquet(SRC / "inplay_subset.parquet")
    k = ["game_id", "timestamp"]
    m = old.merge(ip, on=k, how="outer", suffixes=("_old", ""), indicator=True)
    assert (m["_merge"] == "both").all() and len(m) == len(old) == len(ip) and (m["market_p_old"] == m["market_p"]).all()
    y = m["home_wins_final"].to_numpy(float)
    h1 = lambda c: float(((m[c] - y) ** 2 - (m["market_p"] - y) ** 2).mean())
    out = {"tree": name, "clock": clock, "lag_s": lag, "ticks": int(len(ip)), "pbp": audit, "h1_v1_before": h1("model_p_old"), "h1_v1_after": h1("model_p"),
           "model_p_abs_change": {"mean": float((m["model_p"] - m["model_p_old"]).abs().mean()), "p99": float((m["model_p"] - m["model_p_old"]).abs().quantile(.99)),
                                  "max": float((m["model_p"] - m["model_p_old"]).abs().max())}}
    if name == MAIN:                                              # how wrong the clock fed to the models in v1.4 was, tick by tick
        s = seen[keep].reset_index(drop=True); n = nxt[keep].reset_index(drop=True); t = joint[keep].reset_index(drop=True)
        o = old.set_index(k).loc[list(zip(t["game_id"], t["timestamp_utc"]))]["seconds_remaining"].to_numpy()
        low = n["sr_next"].to_numpy() - o                         # > 0: the old clock was below even the next event's clock
        noclock = pd.read_parquet(SRC / "playoff_pbp.parquet").assign(k=lambda d: d["game_id"] + "/" + d["sequence_number"].astype(str))
        nok = set(noclock.loc[noclock["seconds_remaining"].isna(), "k"])
        last_no = (s["game_id"] + "/" + s["sequence_number"].astype(str)).isin(nok).to_numpy()
        ht = ((s["period"] == 2) & (n["per_next"] == 3)).to_numpy()
        fin = np.isfinite(low)
        out["old_clock"] = {
            "share_last_event_without_clock": float(last_no.mean()),
            "share_below_next_event_by_more_than": {str(x): float((low[fin] > x).mean() * fin.mean()) for x in (5, 30, 60, 120, 300)},
            "max_below_next_event_s": float(np.nanmax(low)),
            "share_clipped_to_zero": float((o == 0).mean()),
            "halftime": {"share_of_ticks": float(ht.mean()), "old_clock_median": float(np.median(o[ht])), "old_clock_min": float(o[ht].min()), "true_clock": 1440},
            "share_changed_by_more_than_60s": float((np.abs(t["seconds_remaining"].to_numpy() - o) > 60).mean()),
            "gap_to_next_event_s": {q: float(np.nanquantile((s["seconds_remaining"] - n["sr_next"]).where(n["per_next"] <= 4).to_numpy(), p)) for q, p in (("median", .5), ("p90", .9), ("p99", .99))}}
    (T / "v15_clock.json").write_text(json.dumps(out, indent=1))
    print(f"build {name}: clock={clock} lag={lag}s  {len(ip):,} in-play ticks; H1 (v1) {out['h1_v1_before']:+.6f} -> {out['h1_v1_after']:+.6f}; "
          f"|dp| mean {out['model_p_abs_change']['mean']:.5f} max {out['model_p_abs_change']['max']:.4f}")
    if name == MAIN:
        print(json.dumps(out["pbp"]), json.dumps(out["old_clock"], indent=1))


def shadow_root(T):
    """A throwaway root whose data/w5 and data/espn/playoff_* point at tree T, so the W5 scripts
    (which hard-code relative paths) run byte-unmodified."""
    sh = Path(os.environ.get("V15_SHADOW") or tempfile.mkdtemp(prefix="v15_shadow_"))
    if sh.exists():
        shutil.rmtree(sh)
    (sh / "data/espn").mkdir(parents=True)
    (sh / "nba_scrapers").symlink_to(SCR)
    (sh / "data/w5").symlink_to(T.resolve())
    (sh / "data/models").symlink_to(MODELS.resolve())
    for f in (ROOT / "data/espn").resolve().iterdir():
        if f.name not in ("playoff_pbp.parquet", "playoff_games.parquet"):
            (sh / "data/espn" / f.name).symlink_to(f)
    for n in ("playoff_pbp.parquet", "playoff_games.parquet"):
        (sh / "data/espn" / n).symlink_to((T / n).resolve())
    return sh


def w5(name=MAIN, scripts=("build_events_with_labels.py", "h2_disequilibrium.py", "h3_reaction_speed.py", "h4_fade_the_move.py", "_w8_h234.py")):
    sh = shadow_root(tree_dir(name))
    for s in scripts:
        print(f"\n##### {s} (cwd = shadow root -> {name})", flush=True)
        subprocess.run([PY, f"nba_scrapers/{s}"], cwd=sh, check=True)
    shutil.rmtree(sh)


def run_swapped(script, name, argv=()):
    """Run a September script with every 'data/w5_v1merged' re-pointed at data/<name>."""
    path = str(SCR / script)
    code = ("import sys; p=%r; s=open(p).read(); n=s.count('data/w5_v1merged'); assert n, 'nothing to swap'; "
            "s=s.replace('data/w5_v1merged','data/%s'); sys.argv=[p]+%r; "
            "exec(compile(s,p,'exec'),{'__name__':'__main__','__file__':p})") % (path, name, list(argv))
    print(f"\n##### {script} (tree -> {name})", flush=True)
    subprocess.run([PY, "-c", code], cwd=ROOT, check=True)


def w8(name=MAIN):
    run_swapped("_w8_reimpl.py", name)
    run_swapped("_w8_diagnostics.py", name)
    for s, extra in (("_h2_clustered_across_anchors.py", ["--draws", "500", "--clustered", "500"]), ("_v12_descriptives.py", [])):
        print(f"\n##### {s}", flush=True)
        subprocess.run([PY, str(SCR / s), "--tree", f"data/{name}"] + extra, cwd=ROOT, check=True)


def supp(name=MAIN):
    for s in ("_v13_supplement.py", "_v13_model_ladder.py", "_v13_checks.py"):
        print(f"\n##### {s}", flush=True)
        subprocess.run([PY, str(SCR / s), "--tree", f"data/{name}"], cwd=ROOT, check=True)


def sens():
    for name in (CLAMP, LAG):
        run_swapped("_w8_reimpl.py", name)
        print(f"\n##### _v13_model_ladder.py ({name})", flush=True)
        subprocess.run([PY, str(SCR / "_v13_model_ladder.py"), "--tree", f"data/{name}"], cwd=ROOT, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["build", "w5", "w8", "supp", "sens", "all"])
    a = ap.parse_args()
    if a.stage in ("build", "all"):
        build(MAIN, "hold"); build(CLAMP, "clamp"); build(LAG, "hold", LAG_S)
    if a.stage in ("w5", "all"): w5()
    if a.stage in ("w8", "all"): w8()
    if a.stage in ("supp", "all"): supp()
    if a.stage in ("sens", "all"): sens()
    print("\nDONE", a.stage)
