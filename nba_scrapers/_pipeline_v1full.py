# -*- coding: utf-8 -*-
"""Full 2026 playoff sample (85 games): V2 + V1 overlap (21-28 Apr) + V1 18-20 Apr.

The September rebuild (data/w5_v1merged/, 77 games) started its V1 scan at
2026-04-21 00:00 UTC, so the eight first-round openers of 18-19 April and the first
half of one 20 April game were still missing. This driver repeats the whole chain on
the extended V1 record and writes ONLY into data/w5_v1full/ (plus one combined CSV in
poly_data/data/). Nothing in data/w5/, data/w5_v1merged/, data/espn/ or sample/ is
modified, and no September script is edited: each is reused either by import with
its path constants re-pointed, or by running its source with the tree name swapped.

JSON block names are kept as the September ones ("v1_merged", "merged_v1model") so
every reader works unchanged; inside data/w5_v1full/ they mean the 85-game sample.

Stages (run in order; each prints what it wrote):
  combine   concatenate the two V1 CSVs
  rebuild   _rebuild_v1merged phases A-E on the combined record, seeded from the 77-game tree
  w5        events table + the unmodified W5 scripts (H2, H3, H4) + _w8_h234, via a shadow root
  w8        _w8_reimpl, _w8_diagnostics, _h2_clustered_across_anchors, _v12_descriptives
  counts    scope counts quoted in the manuscript (markets, fills, the eight openers)
  supp      _v13_supplement: BCa, H3/H4 supporting quantities, confound check, test-season slices, power simulation

Usage (repo root):
  poly_data/.venv/bin/python nba_scrapers/_pipeline_v1full.py --stage all
"""
import argparse, os, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = str(ROOT / "poly_data/.venv/bin/python")
SCR = ROOT / "nba_scrapers"
TREE77, TREE85 = ROOT / "data/w5_v1merged", ROOT / "data/w5_v1full"
CSV_PRE = ROOT / "poly_data/data/orderFilled_v1_nba_nba_pre0421.csv"
CSV_OVL = ROOT / "poly_data/data/orderFilled_v1_nba_overlap.csv"
CSV_ALL = ROOT / "poly_data/data/orderFilled_v1_nba_full.csv"
FIRST_PLAYOFF_DATE = "2026-04-18"          # play-in games (14-17 April) are outside the locked scope


def combine():
    with open(CSV_PRE) as a, open(CSV_OVL) as b, open(CSV_ALL, "w") as out:
        ha, hb = a.readline(), b.readline()
        assert ha == hb, "CSV headers differ"
        out.write(ha)
        na = nb = 0
        for line in a: out.write(line); na += 1
        for line in b: out.write(line); nb += 1
    print(f"combine: {na:,} (18-20 Apr) + {nb:,} (21-28 Apr) = {na + nb:,} V1 NBA fills -> {CSV_ALL.name}")


def stable_event_sort(R):
    """Phase E sorts the play-by-play by (game, second, sequence number) and then re-sorts it by
    second alone with pandas' default quicksort, which is not stable: among events sharing a
    wallclock second, which one the as-of join treats as "last" then depends on the row order of
    the whole table, so appending games changed the joined score for ~0.4% of the ticks of games
    that were already there (54 -> 77 in September, 77 -> 85 here). Making that one re-sort stable
    keeps the sequence order, so the last event of a second is the last by sequence number and a
    game's ticks no longer depend on which other games are in the table. The September script is
    not edited; the sort is made stable from here."""
    orig = R.pd.DataFrame.sort_values

    def sort_values(self, by=None, *a, **k):
        if isinstance(by, str) and by == "event_ts":
            k.setdefault("kind", "stable")
        return orig(self, by, *a, **k)
    R.pd.DataFrame.sort_values = sort_values


def rebuild(force, phases="ABCDE"):
    sys.path.insert(0, str(SCR))
    import polars as pl
    import _rebuild_v1merged as R
    R.OUT, R.V1_CSV = TREE85, CSV_ALL
    R.ESPN = TREE77                        # phase A seeds from the 77-game pbp/games tables (same file names)
    R.W5 = TREE77                          # phase B seeds from the 77 verified token maps
    orig = R.v1_markets

    def v1_markets():
        v1, counts = orig()
        keep = counts.filter(pl.col("market_slug").is_not_null()
                             & (pl.col("market_slug").str.slice(-10) >= FIRST_PLAYOFF_DATE))
        dropped = counts.height - keep.height
        if dropped:
            R.log.info("   (ignoring %d markets dated before %s or unmapped)", dropped, FIRST_PLAYOFF_DATE)
        return v1, keep
    R.v1_markets = v1_markets
    stable_event_sort(R)
    TREE85.mkdir(parents=True, exist_ok=True)
    for k in phases:
        R.log.info("=== PHASE %s ===", k)
        R.PHASES[k](force=force)


def shadow_root():
    """A throwaway root whose data/w5 and data/espn/playoff_* point at the 85-game tree,
    so the W5 scripts (which hard-code relative paths) run byte-unmodified."""
    sh = Path(os.environ.get("V1FULL_SHADOW", "/private/tmp/v1full_shadow"))
    if sh.exists():
        shutil.rmtree(sh)
    (sh / "data/espn").mkdir(parents=True)
    (sh / "nba_scrapers").symlink_to(SCR)
    (sh / "data/w5").symlink_to(TREE85)
    (sh / "data/models").symlink_to(ROOT / "data/models")
    for f in (ROOT / "data/espn").iterdir():
        if f.name not in ("playoff_pbp.parquet", "playoff_games.parquet"):
            (sh / "data/espn" / f.name).symlink_to(f)
    for n in ("playoff_pbp.parquet", "playoff_games.parquet"):
        (sh / "data/espn" / n).symlink_to(TREE85 / n)
    return sh


def w5():
    sh = shadow_root()
    for s in ("build_events_with_labels.py", "h2_disequilibrium.py", "h3_reaction_speed.py",
              "h4_fade_the_move.py", "_w8_h234.py"):
        print(f"\n##### {s} (cwd = shadow root)", flush=True)
        subprocess.run([PY, f"nba_scrapers/{s}"], cwd=sh, check=True)
    shutil.rmtree(sh)


def run_swapped(script, argv=()):
    """Run a September script with every 'data/w5_v1merged' re-pointed at the 85-game tree."""
    path = str(SCR / script)
    code = ("import sys; p=%r; s=open(p).read(); n=s.count('data/w5_v1merged'); assert n, 'nothing to swap'; "
            "s=s.replace('data/w5_v1merged','data/w5_v1full'); sys.argv=[p]+%r; "
            "exec(compile(s,p,'exec'),{'__name__':'__main__','__file__':p})") % (path, list(argv))
    print(f"\n##### {script} (tree swapped)", flush=True)
    subprocess.run([PY, "-c", code], cwd=ROOT, check=True)


def w8():
    run_swapped("_w8_reimpl.py")
    run_swapped("_w8_diagnostics.py")
    print("\n##### _h2_clustered_across_anchors.py", flush=True)
    subprocess.run([PY, str(SCR / "_h2_clustered_across_anchors.py"), "--tree", "data/w5_v1full",
                    "--draws", "500", "--clustered", "500"], cwd=ROOT, check=True)
    print("\n##### _v12_descriptives.py", flush=True)
    subprocess.run([PY, str(SCR / "_v12_descriptives.py"), "--tree", "data/w5_v1full"], cwd=ROOT, check=True)


def counts():
    """Scope counts the manuscript quotes (Section 3.1, Tables 3 and A3) -> data/w5_v1full/v13_scope_counts.json.
    'In scope' = markets dated on or after the first playoff date; the 18-20 April scan also returns the
    two play-in markets of 17 April, whose games ended after midnight UTC."""
    import json
    sys.path.insert(0, str(SCR))
    import polars as pl
    import _rebuild_v1merged as R
    pg = pl.read_parquet(TREE85 / "playoff_games.parquet")
    played = set(pg["market_slug"].to_list())
    out, per = {"first_playoff_date": FIRST_PLAYOFF_DATE, "scans": {}}, {}
    for tag, csv, stats in (("apr18_20", CSV_PRE, "v1_scan_stats_nba_pre0421.json"),
                            ("apr21_28", CSV_OVL, "v1_scan_stats_overlap.json")):
        st = json.loads((ROOT / "poly_data/data" / stats).read_text())
        R.V1_CSV = csv
        _, c = R.v1_markets()
        assert c["market_slug"].null_count() == 0 and c["v1_fills"].sum() == st["nba_rows"]
        per[tag] = dict(zip(c["market_slug"].to_list(), c["v1_fills"].to_list()))
        out["scans"][tag] = {"from_block": st["from_block"], "to_block": st["to_block"], "first_ts": st["first_ts"],
                             "last_ts": st["last_ts"], "v1_fills_platform": st["v1_fills_total"], "nba_fills": st["nba_rows"],
                             "markets": c.height, "rpc": st["rpc"], "transient_retries": st["transient_retries"]}
    allm = set(per["apr18_20"]) | set(per["apr21_28"])
    fills = {m: per["apr18_20"].get(m, 0) + per["apr21_28"].get(m, 0) for m in allm}
    pre = sorted(m for m in allm if m[-10:] < FIRST_PLAYOFF_DATE)
    out["v1"] = {"fills_platform": sum(s["v1_fills_platform"] for s in out["scans"].values()),
                 "nba_fills": sum(fills.values()), "markets": len(allm), "markets_in_both_scans": len(set(per["apr18_20"]) & set(per["apr21_28"])),
                 "out_of_scope_markets": pre, "out_of_scope_fills": sum(fills[m] for m in pre),
                 "nba_fills_in_scope": sum(v for m, v in fills.items() if m not in pre), "markets_in_scope": len(allm) - len(pre)}
    tm = pl.read_parquet(TREE85 / "trades_merged.parquet", columns=["market_slug"])
    tc = tm.group_by("market_slug").len()
    sc = tc.filter(pl.col("market_slug").str.slice(-10) >= FIRST_PLAYOFF_DATE)
    n_played = sum(1 for m in sc["market_slug"].to_list() if m in played)
    out["merged"] = {"trades_all": tm.height, "markets_all": tc.height, "trades_in_scope": int(sc["len"].sum()),
                     "markets_in_scope": sc.height, "played": n_played, "unplayed": sc.height - n_played}
    assert n_played == pg.height == len(played)
    ip = pl.read_parquet(TREE85 / "inplay_subset.parquet", columns=["game_id", "seconds_remaining"])
    ticks = dict(ip.group_by("game_id").len().iter_rows())
    op = pg.filter(pl.col("date") < "2026-04-20")
    out["openers"] = {"games": op.height, "dates": sorted(set(op["date"].to_list())),
                      "v1_fills": {m: fills.get(m, 0) for m in sorted(op["market_slug"].to_list())},
                      "inplay_ticks": {m: int(ticks[g]) for g, m in zip(op["game_id"].to_list(), op["market_slug"].to_list())}}
    g20 = pg.filter(pl.col("date") == "2026-04-20")
    pbp = pl.read_parquet(TREE85 / "playoff_pbp.parquet", columns=["game_id", "wallclock_utc"])
    first = pbp.filter(pl.col("game_id").is_in(g20["game_id"].to_list()))["wallclock_utc"].min()
    out["apr20"] = {"games": g20.height, "first_pbp_event_utc": str(first),
                    "split_game": {m: {"fills_before_apr21": per["apr18_20"].get(m, 0), "fills_from_apr21": per["apr21_28"].get(m, 0)}
                                   for m in g20["market_slug"].to_list()}}
    # ---- the sample against the schedule (not against its own earlier outputs)
    import datetime as dt
    d, end, sched = dt.date(2026, 4, 18), dt.date(2026, 6, 13), {}
    while d <= end:
        for e in R.get(f"{R.BASE}/scoreboard", {"dates": d.strftime("%Y%m%d")}).get("events", []):
            comp = (e.get("competitions") or [{}])[0]
            sched[e["id"]] = {"date": d.isoformat(), "season": (e.get("season") or {}).get("slug"),
                              "completed": bool(((comp.get("status") or {}).get("type") or {}).get("completed")),
                              "note": ((comp.get("notes") or [{}])[0] or {}).get("headline", "")}
        d += dt.timedelta(days=1)
    post = {k for k, v in sched.items() if v["season"] == "post-season" and v["completed"]}
    mine = set(pg["game_id"].to_list())
    out["schedule"] = {"espn_events_in_window": len(sched), "season_slugs": sorted({str(v["season"]) for v in sched.values()}),
                       "espn_post_season_completed": len(post), "in_sample": len(mine),
                       "on_schedule_not_in_sample": sorted(post - mine), "in_sample_not_on_schedule": sorted(mine - post)}
    w = pg.with_columns((pl.col("home_score_final").cast(pl.Int64) > pl.col("away_score_final").cast(pl.Int64)).alias("hw"))
    wins = {}
    for r in w.iter_rows(named=True):
        a, b = r["market_slug"].split("-")[1:3]
        key = "-".join(sorted([a, b]))
        win = r["home_team"] if r["hw"] else r["away_team"]
        wins.setdefault(key, {}); wins[key][win] = wins[key].get(win, 0) + 1
    out["schedule"]["series_results"] = {k: dict(sorted(v.items(), key=lambda kv: -kv[1])) for k, v in sorted(wins.items())}
    out["schedule"]["every_series_ends_at_four_wins"] = all(max(v.values()) == 4 and sum(v.values()) <= 7 for v in wins.values())

    # ---- what the stable tie-break changed on the ticks the 77-game build already had
    a, b = pl.read_parquet(TREE77 / "inplay_subset.parquet"), pl.read_parquet(TREE85 / "inplay_subset.parquet")
    m = a.join(b, on=["game_id", "timestamp"], how="inner", suffix="_n")
    y = m["home_wins_final"].cast(pl.Float64)
    h1 = lambda col: float((((m[col] - y) ** 2) - ((m["market_p"] - y) ** 2)).mean())
    out["tiebreak"] = {"ticks_77_build": a.height, "common_ticks": m.height,
                       "market_p_identical": bool((m["market_p"] == m["market_p_n"]).all()),
                       "model_p_changed": int(((m["model_p"] - m["model_p_n"]).abs() > 1e-12).sum()),
                       "h1_before": h1("model_p"), "h1_after": h1("model_p_n")}

    # ---- the longest silence in the 18-20 April NBA fills
    ts = pl.read_csv(CSV_PRE, columns=["timestamp"])["timestamp"].sort()
    gap = ts.diff().fill_null(0)
    i = int(gap.arg_max())
    f = lambda t: dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    out["apr18_20_longest_gap"] = {"last_fill_before_utc": f(ts[i - 1]), "first_fill_after_utc": f(ts[i]), "seconds": int(gap[i])}
    (TREE85 / "v13_scope_counts.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ('v1', 'merged', 'schedule', 'tiebreak', 'apr18_20_longest_gap')}, indent=1, default=str))


def xcheck():
    """The two parts of the V1 scan went through different public endpoints. A slice of the earlier
    (drpc) window was re-scanned through the later one (Tenderly):
      cd poly_data && .venv/bin/python _v1_rpc_scan.py --from-block 85847000 --to-block 85848999 \\
         --rpc https://gateway.tenderly.co/public/polygon --chunk 50 --sleep 0.3 --tag _xcheck_tenderly --fresh
    Compare it, row for row, with the same seconds of the original scan."""
    import json
    import polars as pl
    ov = {"makerAssetId": pl.Utf8, "takerAssetId": pl.Utf8, "makerAmountFilled": pl.Utf8, "takerAmountFilled": pl.Utf8}
    x = pl.read_csv(ROOT / "poly_data/data/orderFilled_v1_nba_xcheck_tenderly.csv", schema_overrides=ov)
    st = json.loads((ROOT / "poly_data/data/v1_scan_stats_xcheck_tenderly.json").read_text())
    o = pl.read_csv(CSV_OVL, schema_overrides=ov).filter(pl.col("timestamp").is_between(st["first_ts"], st["last_ts"]))
    key = x.columns
    cnt = lambda d: d.group_by(key).len().sort(key)
    out = {"from_block": st["from_block"], "to_block": st["to_block"], "blocks": st["to_block"] - st["from_block"] + 1,
           "first_ts": st["first_ts"], "last_ts": st["last_ts"], "rpc_new": st["rpc"], "rpc_original": "https://polygon.drpc.org",
           "rows_new_endpoint": x.height, "rows_original_scan": o.height, "identical": bool(cnt(x).equals(cnt(o)))}
    (TREE85 / "v13_endpoint_crosscheck.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


def supp():
    """Supporting quantities and figure inputs (formerly «54g»): first on the V2-only tree as a gate
    against the published values, then on the complete sample."""
    print("\n##### _v13_supplement.py (V2-only gate)", flush=True)
    subprocess.run([PY, str(SCR / "_v13_supplement.py"), "--tree", "data/w5", "--out", "data/w5_v1full/v13_supplement_v2only_gate.json"], cwd=ROOT, check=True)
    print("\n##### _v13_supplement.py (complete sample)", flush=True)
    subprocess.run([PY, str(SCR / "_v13_supplement.py"), "--tree", "data/w5_v1full"], cwd=ROOT, check=True)
    print("\n##### _v13_model_ladder.py (exploratory benchmark ladder)", flush=True)
    subprocess.run([PY, str(SCR / "_v13_model_ladder.py"), "--tree", "data/w5_v1full"], cwd=ROOT, check=True)
    print("\n##### _v13_checks.py (game-equal tick bootstrap, H2 window overlap, intercepts, H4 sides, Elo)", flush=True)
    subprocess.run([PY, str(SCR / "_v13_checks.py"), "--tree", "data/w5_v1full"], cwd=ROOT, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", default="all", choices=["combine", "rebuild", "w5", "w8", "counts", "supp", "xcheck", "all"])
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--phases", default="ABCDE", help="rebuild phases to run, e.g. E")
    a = ap.parse_args()
    if a.stage in ("combine", "all"): combine()
    if a.stage in ("rebuild", "all"): rebuild(a.force, a.phases)
    if a.stage in ("w5", "all"): w5()
    if a.stage in ("w8", "all"): w8()
    if a.stage in ("counts", "all"): counts()
    if a.stage in ("supp", "all"): supp()
    if a.stage == "xcheck": xcheck()
    print("\nDONE", a.stage)
