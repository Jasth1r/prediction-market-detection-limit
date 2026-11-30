# -*- coding: utf-8 -*-
"""Is the trade record complete? Three checks that do not rest on the scan's own outputs (v1.5, referee point 7e).

  1. Volume against Polymarket's own figure. For each of the 85 played markets the Gamma API's
     `volume` is compared with the volume in trades_merged.parquet. The on-chain record counts every
     match twice - one OrderFilled per maker order and one more for the taker order, on which the
     exchange contract appears as `taker` - so the two are put on one definition first: one-sided
     contracts = the token amount of the taker-side fills. The script verifies that convention
     (taker-side fills = distinct transactions; token amount of all fills = twice the taker side)
     instead of assuming it. Gamma's schema gives `volume`, `volumeNum` and `volumeClob` a type and
     no definition (docs.polymarket.com/api-reference/markets/list-markets); that they are one-sided
     contracts, not dollars, is established here by which on-chain measure they equal.
     The V1 scan starts on 2026-04-18 00:00 UTC. A market opened before then may have traded before
     the record begins, so markets are split by Gamma's own start date: the comparison is a test of
     completeness only for markets that opened inside the scanned period.
  2. Continuity inside each game. The longest stretch without a fill between a game's first
     play-by-play event and its end, where in the game it fell (break between periods, dead ball,
     live play), and the share of in-play seconds with at least one fill.
  3. The endpoint cross-check already on file (2,000 blocks re-scanned through a second RPC endpoint),
     copied here so the manuscript has one source. No chain scan is started.

Requests carry a market slug and nothing else; at most one request every 0.6 s.

Usage (repo root):
  <venv python> nba_scrapers/_v15_reconcile.py [--tree data/w5_v15] [--reuse]
  --reuse   take the Gamma fields from an existing v15_reconcile.json instead of the network
Writes <tree>/v15_reconcile.json.
"""
import argparse, datetime as dt, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

ROOT = V.ROOT
V2_FILE = Path("/Users/jkb/Desktop/haifeng_2/sample/nba_moneyline_trades.parquet")
GAMMA = "https://gamma-api.polymarket.com/markets"
UA = {"User-Agent": "research-reconciliation-script (python-requests)"}
EXCHANGES = {"0xe111180000d2663c0091e4f400237545b87b996b": "CTF Exchange V2",
             "0x4bfb41d5b3570defd03c39a9a4d8de6bd8b8982e": "CTF Exchange V1",
             "0xc5d563a36ae78145c45a50134d48a1215220f80a": "NegRisk CTF Exchange V1"}
FIELDS = ("volume", "volumeNum", "volumeClob", "createdAt", "startDate", "gameStartTime", "endDate", "closedTime", "closed", "negRisk", "conditionId", "slug")
GAP_S = 120
iso = lambda t: dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
qs = lambda s: {k: float(np.quantile(s, q)) for k, q in (("min", 0), ("p05", .05), ("p25", .25), ("median", .5), ("p75", .75), ("p95", .95), ("max", 1))}


def fetch(slugs, sleep):
    out, last = {}, 0.0
    for i, slug in enumerate(slugs):
        w = sleep - (time.monotonic() - last)
        if w > 0:
            time.sleep(w)
        rec = {"http": None, "n_returned": 0, "error": None}
        try:
            r = requests.get(GAMMA, params={"slug": slug, "closed": "true"}, headers=UA, timeout=25)
            last = time.monotonic(); rec["http"] = r.status_code
            js = r.json() if r.status_code == 200 else []
            rec["n_returned"] = len(js)
            if js:
                rec.update({k: js[0].get(k) for k in FIELDS})
        except Exception as e:                                   # recorded, never papered over
            last = time.monotonic(); rec["error"] = f"{type(e).__name__}: {str(e)[:160]}"
        out[slug] = rec
        if (i + 1) % 20 == 0:
            print(f"  gamma {i + 1}/{len(slugs)}", flush=True)
    return out


def to_ts(s):
    return None if not s else pd.Timestamp(s).tz_convert("UTC").timestamp() if pd.Timestamp(s).tzinfo else pd.Timestamp(s, tz="UTC").timestamp()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v15"); ap.add_argument("--reuse", action="store_true"); ap.add_argument("--sleep", type=float, default=0.6)
    A = ap.parse_args()
    t0 = time.time()
    T = ROOT / A.tree
    ip, pg, pbp, g2s = V.load(A.tree)
    uni = pd.read_parquet(T / "market_universe.parquet").set_index("market_slug")
    SC = json.loads((T / "v13_scope_counts.json").read_text())
    scan_start = SC["scans"]["apr18_20"]["first_ts"]                     # the V1 record begins here; the V2 record begins at that contract's first fill
    slugs = sorted(pg["market_slug"])

    # ------------------------------------------------------------------ the on-chain side, per market
    tr = pl.read_parquet(T / "trades_merged.parquet").with_row_index("row")
    n2 = pl.read_parquet(V2_FILE, columns=["timestamp"]).height
    tr = tr.with_columns((pl.col("row") >= n2).alias("is_v1"), pl.col("taker").is_in(list(EXCHANGES)).alias("taker_side"))
    played = tr.filter(pl.col("market_slug").is_in(slugs))
    per = played.group_by("market_slug").agg(
        pl.len().alias("fills"), pl.col("transactionHash").n_unique().alias("tx"), pl.col("taker_side").sum().alias("taker_fills"), pl.col("is_v1").sum().alias("fills_v1"),
        pl.col("token_amount").sum().alias("tokens_all"), pl.col("usd_amount").sum().alias("usd_all"),
        (pl.col("token_amount") * pl.col("taker_side")).sum().alias("tokens_taker"), (pl.col("usd_amount") * pl.col("taker_side")).sum().alias("usd_taker"),
        pl.col("timestamp").min().alias("first_ts"), pl.col("timestamp").max().alias("last_ts"),
        pl.col("timestamp").filter(pl.col("is_v1")).min().alias("first_v1_ts")).to_pandas().set_index("market_slug").loc[slugs]
    txs = played.group_by(["market_slug", "transactionHash"]).agg(pl.col("taker_side").sum().alias("k"), pl.len().alias("m"))
    ex_use = played.filter(pl.col("taker_side")).group_by("taker").len().to_pandas()
    conv = {"exchange_addresses": EXCHANGES,
            "taker_side_fills_by_exchange": {EXCHANGES[a]: int(n) for a, n in zip(ex_use["taker"], ex_use["len"])},
            "fills": int(per["fills"].sum()), "transactions": int(per["tx"].sum()), "taker_side_fills": int(per["taker_fills"].sum()),
            "transactions_with_exactly_one_taker_side_fill": float((txs["k"] == 1).mean()),
            "transactions_with_none": int((txs["k"] == 0).sum()), "transactions_with_more_than_one": int((txs["k"] > 1).sum()),
            "max_rel_gap_tokens_all_vs_twice_taker_side": float((per["tokens_all"] / (2 * per["tokens_taker"]) - 1).abs().max()),
            "rows_identical_to_another_row": int(played.height - played.unique(subset=[c for c in played.columns if c not in ("row", "is_v1", "taker_side")]).height),
            "identical_rows_are_distinct_fills": "the token amounts of the maker-side fills of every market sum to its taker-side fills to within rounding, "
                                                 "so rows that repeat another row are separate fills of equal size, not a fill recorded twice",
            "reading": "every match is in the record twice: once per maker order and once for the taker order, with the exchange as its counterparty"}

    # ------------------------------------------------------------------ Gamma
    old = T / "v15_reconcile.json"
    if A.reuse and old.exists():
        prev = json.loads(old.read_text()); gm = {r["market_slug"]: r["gamma"] for r in prev["volume"]["per_market"]}; fetched = prev["gamma"]["fetched_at_utc"]
    else:
        print(f"fetching {len(slugs)} markets from Gamma ...", flush=True)
        gm = fetch(slugs, A.sleep); fetched = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    rows, errors = [], []
    for slug in slugs:
        g, p = gm[slug], per.loc[slug]
        row = {"market_slug": slug, "date": slug[-10:], "gamma": g, "fills": int(p["fills"]), "fills_v1": int(p["fills_v1"]), "transactions": int(p["tx"]),
               "first_fill_utc": iso(p["first_ts"]), "last_fill_utc": iso(p["last_ts"]),
               "onchain": {"contracts_one_sided": float(p["tokens_taker"]), "usd_taker_side": float(p["usd_taker"]), "usd_all_fills": float(p["usd_all"]), "tokens_all_fills": float(p["tokens_all"])}}
        if not g.get("n_returned") or g.get("volumeNum") in (None, 0):
            errors.append(slug); row["status"] = "no usable Gamma record"; rows.append(row); continue
        vol = float(g["volumeNum"])
        start = to_ts(g.get("startDate") or g.get("createdAt"))
        row.update(condition_id_matches=(g.get("conditionId") == uni.loc[slug, "condition_id"]),
                   gamma_fields_equal=bool(abs(float(g["volume"]) - vol) < 1e-6 and abs(float(g.get("volumeClob") or vol) - vol) < 1e-6),
                   opened_before_scan_start=bool(start < scan_start), days_open_before_scan_start=float(max(0.0, (scan_start - start) / 86400)),
                   ratio={"contracts_one_sided": float(p["tokens_taker"] / vol), "usd_taker_side": float(p["usd_taker"] / vol), "usd_all_fills": float(p["usd_all"] / vol),
                          "tokens_all_fills": float(p["tokens_all"] / vol)},
                   shortfall_contracts=float(vol - p["tokens_taker"]), status="ok")
        rows.append(row)
    ok = [r for r in rows if r["status"] == "ok"]
    summ = {}
    if ok:
        R = pd.DataFrame([{"slug": r["market_slug"], "date": r["date"], "before": r["opened_before_scan_start"], "fills_v1": r["fills_v1"], **r["ratio"],
                           "short": r["shortfall_contracts"], "gamma": float(r["gamma"]["volumeNum"])} for r in ok])
        which = {k: float((R[k] - 1).abs().median()) for k in ("contracts_one_sided", "usd_taker_side", "usd_all_fills", "tokens_all_fills")}
        for nm, d in (("opened_inside_scanned_period", R[~R["before"]]), ("opened_before_scan_start", R[R["before"]]), ("all", R)):
            if len(d):
                x = d["contracts_one_sided"]
                summ[nm] = {"markets": int(len(d)), "date_min": d["date"].min(), "date_max": d["date"].max(), "ratio_contracts": qs(x),
                            "within_0.01pct": int(((x - 1).abs() < 1e-4).sum()), "within_0.1pct": int(((x - 1).abs() < 1e-3).sum()), "within_1pct": int(((x - 1).abs() < 1e-2).sum()),
                            "off_by_more_than_3pct": int(((x - 1).abs() > 3e-2).sum()),
                            "total_onchain_over_total_gamma": float((d["contracts_one_sided"] * d["gamma"]).sum() / d["gamma"].sum()),
                            "ratio_usd_taker_side": qs(d["usd_taker_side"]), "ratio_usd_all_fills": qs(d["usd_all_fills"])}
        out_rows = R[(R["contracts_one_sided"] - 1).abs() > 1e-2].sort_values("contracts_one_sided")
        summ["median_abs_gap_by_definition"] = which
        summ["definition_that_matches"] = min(which, key=which.get)
        summ["markets_off_by_more_than_1pct"] = [{"market_slug": r.slug, "date": r.date, "ratio_contracts": float(r.contracts_one_sided), "shortfall_contracts": float(r.short),
                                                 "opened_before_scan_start": bool(r.before), "gamma_start": gm[r.slug].get("startDate"), "first_fill_utc": iso(per.loc[r.slug, "first_ts"])}
                                                for r in out_rows.itertuples()]
        summ["all_condition_ids_match"] = bool(all(r["condition_id_matches"] for r in ok)); summ["all_three_gamma_fields_equal"] = bool(all(r["gamma_fields_equal"] for r in ok))
        ex = R[R["contracts_one_sided"] > 1 + 1e-6].sort_values("contracts_one_sided", ascending=False)
        summ["onchain_above_gamma"] = {"markets_above_by_1e-6": int(len(ex)), "markets_above_by_0.01pct": int((ex["contracts_one_sided"] > 1 + 1e-4).sum()),
                                       "largest": [{"market_slug": r.slug, "ratio_contracts": float(r.contracts_one_sided), "excess_contracts": float(-r.short), "fills_v1": int(r.fills_v1)}
                                                   for r in ex.head(6).itertuples()],
                                       "reading": "unexplained and small; the direction is the record holding more than Gamma reports, not less"}
        pre = R[R["before"]]
        if len(pre) > 3:
            dopen = pd.Series({r["market_slug"]: r["days_open_before_scan_start"] for r in ok}).loc[pre["slug"]].to_numpy()
            summ["opened_before_scan_start"]["spearman_days_open_before_scan_vs_shortfall_share"] = float(pd.Series(dopen).corr(pd.Series((1 - pre["contracts_one_sided"]).to_numpy()), method="spearman"))

    # ------------------------------------------------------------------ continuity inside each game
    ts_by = {s: np.unique(d["timestamp"].to_numpy()) for s, d in played.select(["market_slug", "timestamp"]).to_pandas().groupby("market_slug")}
    ticks = ip.groupby("game_id").size()
    games = []
    for r in pg.sort_values(["date", "market_slug"]).itertuples():
        e = pbp[pbp["game_id"] == r.game_id]
        endg = e[e["event_type_text"] == "End Game"]
        w0, w1 = int(e["event_ts"].iloc[0]), int(endg["event_ts"].iloc[0] if len(endg) else e["event_ts"].iloc[-1])
        f = ts_by[r.market_slug]; f = f[(f >= w0) & (f <= w1)]
        edges = np.r_[w0, f, w1]
        gaps = np.diff(edges)
        ets, per_, clk, typ = e["event_ts"].to_numpy(), e["period"].to_numpy(), e["seconds_remaining"].to_numpy(float), e["event_type_text"].to_numpy()
        sdf = e["score_diff"].to_numpy(float)
        endp = ets[typ == "End Period"]
        brk = []                                                    # [end of a period, first event of the next]
        for t_end in endp:
            nxt = ets[(ets > t_end) & (per_ > per_[np.searchsorted(ets, t_end, side="right") - 1])]
            if len(nxt):
                brk.append((int(t_end), int(nxt[0])))
        long = []
        for i in np.flatnonzero(gaps > GAP_S):
            a, b = int(edges[i]), int(edges[i + 1])
            ia, ib = max(np.searchsorted(ets, a, side="right") - 1, 0), max(np.searchsorted(ets, b, side="right") - 1, 0)
            ov = sum(max(0, min(b, y) - max(a, x)) for x, y in brk)
            same_scale = per_[ia] == per_[ib] or (per_[ia] <= 4 and per_[ib] <= 4)      # regulation clocks are total seconds remaining; overtime restarts at 300
            ran = float(clk[ia] - clk[ib]) if same_scale else float("nan")
            kind = "break between periods" if ov >= 0.5 * (b - a) else "dead ball (game clock did not run)" if ran <= 5 else "game clock ran"
            long.append({"from_utc": iso(a), "seconds": int(b - a), "kind": kind, "period": int(per_[ia]), "clock_at_start": float(clk[ia]), "game_clock_ran_s": ran,
                         "in_break_s": int(ov), "last_event_before": str(typ[ia]), "abs_margin_at_start": float(abs(sdf[ia]))})
        n_tick = int(ticks.get(r.game_id, 0))
        tk = ip.loc[ip["game_id"] == r.game_id, "timestamp"].to_numpy()
        after_end = int((tk > w1).sum())                           # in-play ticks stamped after the End Game event
        late_events = int((ets > w1).sum())
        k = int(np.argmax(gaps))
        games.append({"game_id": r.game_id, "market_slug": r.market_slug, "date": r.date, "window_s": int(w1 - w0), "seconds_with_a_fill": int(len(f)),
                      "share_of_seconds_with_a_fill": float(len(f) / (w1 - w0 + 1)), "inplay_ticks": n_tick, "ticks_equal_fill_seconds": bool(abs(n_tick - len(f)) <= 2),
                      "inplay_ticks_after_end_game": after_end, "events_stamped_after_end_game": late_events,
                      "longest_gap_s": int(gaps[k]), "longest_gap_kind": next((x["kind"] for x in long if x["seconds"] == int(gaps[k])), "under threshold"),
                      "gaps_over_threshold": long})
    G = pd.DataFrame(games)
    allgaps = [dict(market_slug=g["market_slug"], date=g["date"], **x) for g in games for x in g["gaps_over_threshold"]]
    kinds = pd.Series([x["kind"] for x in allgaps]).value_counts().to_dict() if allgaps else {}
    live = sorted([x for x in allgaps if x["kind"] == "game clock ran"], key=lambda x: -x["seconds"])
    late = G[G["inplay_ticks_after_end_game"] > 0]
    cont = {"threshold_s": GAP_S, "window": "first play-by-play event to the End Game event, wall clock; a fill second is a second with at least one fill on the game's market",
            "games": int(len(G)), "longest_gap_s": qs(G["longest_gap_s"]), "share_of_seconds_with_a_fill": qs(G["share_of_seconds_with_a_fill"]),
            "games_with_a_gap_over_threshold": int((G["gaps_over_threshold"].map(len) > 0).sum()), "gaps_over_threshold": int(len(allgaps)), "by_kind": {k: int(v) for k, v in kinds.items()},
            "kinds": "break between periods = at least half the gap lies between an End Period event and the next period's first event; dead ball = the game clock "
                     "moved 5 s or less; game clock ran = anything else (the gap includes live play)",
            "games_with_a_gap_while_the_clock_ran": int(len({x["market_slug"] for x in live})), "gaps_while_the_clock_ran": live[:40],
            "of_those_in_the_fourth_quarter": int(sum(x["period"] >= 4 for x in live)), "median_abs_margin_at_start": float(np.median([x["abs_margin_at_start"] for x in live])) if live else None,
            "inplay_ticks_after_end_game": {"games": int(len(late)), "ticks": int(late["inplay_ticks_after_end_game"].sum()),
                                            "detail": late[["market_slug", "date", "inplay_ticks_after_end_game", "events_stamped_after_end_game"]].to_dict("records"),
                                            "reading": "the in-play filter drops a tick only when the last event before it is End Game; events stamped after End Game put later ticks back in"},
            "longest_gap_overall": max(allgaps, key=lambda x: x["seconds"]) if allgaps else None,
            "ticks_equal_fill_seconds_in_all_games": bool(G["ticks_equal_fill_seconds"].all()),
            "sparsest_games": G.nsmallest(5, "share_of_seconds_with_a_fill")[["market_slug", "date", "share_of_seconds_with_a_fill", "inplay_ticks", "longest_gap_s", "longest_gap_kind"]].to_dict("records")}

    out = {"tree": A.tree,
           "gamma": {"endpoint": GAMMA, "params": "slug=<market_slug>&closed=true", "fetched_at_utc": fetched, "markets_requested": len(slugs), "markets_usable": len(ok), "unusable": errors,
                     "fields_recorded": list(FIELDS),
                     "documented_meaning": "The published OpenAPI schema (docs.polymarket.com/api-reference/markets/list-markets) lists volume (string), volumeNum (number) and "
                                           "volumeClob (number) with types only and no definition. Their meaning is inferred here from which on-chain measure they equal."},
           "convention": conv,
           "coverage": {"v1_scan_starts_utc": iso(scan_start), "v2_first_fill_utc": iso(tr.filter(~pl.col("is_v1"))["timestamp"].min()),
                        "last_v1_fill_utc": iso(tr.filter(pl.col("is_v1"))["timestamp"].max()),
                        "note": "a market opened before the V1 scan starts can have traded before the record begins; that trading precedes every playoff tip-off and is not in-play"},
           "volume": {"definition": "one-sided contracts: token amount summed over taker-side fills (taker = an exchange contract)", "summary": summ, "per_market": rows},
           "continuity": {"summary": cont, "per_game": games},
           "endpoint_crosscheck": json.loads((T / "v13_endpoint_crosscheck.json").read_text()),
           "scans": {**SC["scans"], "apr18_20_longest_gap": SC.get("apr18_20_longest_gap")},
           "runtime_s": round(time.time() - t0, 1)}
    (T / "v15_reconcile.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({"convention": {k: v for k, v in conv.items() if k not in ("exchange_addresses", "reading")},
                      "volume": {k: v for k, v in summ.items() if k in ("definition_that_matches", "median_abs_gap_by_definition", "onchain_above_gamma")},
                      "continuity": {k: v for k, v in cont.items() if k not in ("gaps_while_the_clock_ran",)}, "gaps": [(x["market_slug"], x["seconds"], x["period"], x["game_clock_ran_s"], x["abs_margin_at_start"]) for x in cont["gaps_while_the_clock_ran"]]}, indent=1, default=float))
    print("wrote", T / "v15_reconcile.json", f"({out['runtime_s']} s)")
