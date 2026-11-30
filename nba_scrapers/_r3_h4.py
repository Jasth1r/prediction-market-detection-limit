# -*- coding: utf-8 -*-
"""Round 3, H4 (tradability): what the data show, what they rule out, what remains open -> data/w5_v15/r3_h4.json.

H4 as written (01_requirements.md): when |price - model| exceeds the threshold, a rule that bets on the price moving toward the
model and holds N minutes achieves a hit rate above 50% and a positive average profit per trade.

The trades are rebuilt exactly as _v16_extra.h4_blocks builds them (same triggers, entries, exits, fee); this script keeps the
per-trade arrays that h4_blocks discards, and checks that it reproduces every published cell of v16_extra.json["h4"].
For each reference model (v1 = pre-specified; stern2 = closed form, exploratory), each version
  as_specified       entry at the triggering fill, model reads the score at the play-by-play stamp
  next_trade_entry   entry at the next fill of the same game (removes the bid-ask bounce collected on the triggering fill)
  events_5s_late     the model is shown each play-by-play event 5 s late (removes most of its head start on the price)
  both               both controls
and each of the 8 specifications (2 triggers x 4 holding rules) it reports net average profit per share after the 0.005 fee with
a series-level 95% interval (inversion of the wild cluster bootstrap-t, V.infer, B = 9999), its MDE80, and the upper bound of the
interval: the largest net edge per share that the data cannot exclude. It also reports gross profit, the fee against the gross
edge, the price gap at the trigger against the gross edge, a pooled estimate over the 8 specifications (trades stacked,
series clusters), and the part of the gross edge removed by each control.

Read-only against every existing file. Usage (repo root):  <venv python> nba_scrapers/_r3_h4.py
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V
import _v16_extra as X

T = V.ROOT / "data/w5_v15"
FEE, HOLDS, LAGT = X.FEE, X.HOLDS, X.LAGT
VERS = {(0, False): "as_specified", (0, True): "next_trade_entry", (5, False): "events_5s_late", (5, True): "both"}
V16KEY = {"as_specified": "as_specified", "next_trade_entry": "as_specified_next_trade_entry",
          "events_5s_late": "events_5s_late", "both": "events_5s_late_next_trade_entry"}
SHORT = ("1min", "to_next_event")
slim = lambda r: {k: r[k] for k in ("effect", "n", "G", "SE", "p_rad", "ci_wcb", "MDE80", "effect_over_mde")}


# ====================================================================================================== trades (as h4_blocks)
def build_trades(ip, events, bench, g2s):
    lag = pd.read_parquet(LAGT / "inplay_subset.parquet")
    assert (lag["game_id"].to_numpy() == ip["game_id"].to_numpy()).all() and (lag["timestamp"].to_numpy() == ip["timestamp"].to_numpy()).all()
    ref_p = {("v1", 0): ip["model_p"].to_numpy(float), ("stern2", 0): bench.predict("stern2", ip),
             ("v1", 5): lag["model_p"].to_numpy(float), ("stern2", 5): bench.predict("stern2", lag)}
    order = np.lexsort((ip["timestamp"].to_numpy(), ip["game_id"].to_numpy()))
    gid = ip["game_id"].to_numpy()[order]; ts = ip["timestamp"].to_numpy()[order]; mp = ip["market_p"].to_numpy(float)[order]
    starts = np.flatnonzero(np.r_[True, gid[1:] != gid[:-1]]); ends = np.r_[starts[1:], len(gid)]
    bounds = {gid[s]: (s, e) for s, e in zip(starts, ends)}
    ev_ts = {g: np.sort(d["event_ts"].to_numpy()) for g, d in events.groupby("game_id")}
    series_of = np.array([g2s[g] for g in gid])

    def exits(entry_idx):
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

    out, eps_of = {}, {}
    for ref in ("v1", "stern2"):
        for lg in (0, 5):
            diff = mp - ref_p[(ref, lg)][order]; ad = np.abs(diff); eps = np.quantile(ad, 0.90)
            trig = {"event": [], "diff": np.flatnonzero(ad > eps)}
            for g, (s, e) in bounds.items():
                for t0 in ev_ts.get(g, []):
                    a, b = s + np.searchsorted(ts[s:e], t0, "right"), s + np.searchsorted(ts[s:e], t0 + 30, "left")
                    w = np.arange(a, b); trig["event"].append(w[ad[w] > eps])
            trig["event"] = np.concatenate(trig["event"]) if len(trig["event"]) else np.array([], int)
            for shift in (False, True):
                ver = VERS[(lg, shift)]; eps_of[(ref, ver)] = float(eps)
                for tag, ti in trig.items():
                    direction = np.where(diff[ti] > 0, -1.0, 1.0)
                    ent, tri, src = ti, ti, np.arange(len(ti))                        # src: position in the trigger list (triggers can repeat)
                    if shift:
                        keep = np.array([i + 1 < bounds[gid[i]][1] for i in ti]); ent, tri, src, direction = ti[keep] + 1, ti[keep], src[keep], direction[keep]
                    ex = exits(ent); cl = series_of[ent]
                    paid = np.where(direction > 0, mp[ent], 1 - mp[ent])                        # price of the side backed
                    for name, xp in ex.items():
                        out[(ref, ver, f"{tag}_{name}")] = {"pnl": direction * (xp - mp[ent]), "cl": cl, "trig": tri, "src": src, "gap": ad[tri],
                                                            "move": np.abs(xp - mp[ent]), "paid": paid}
    return out, eps_of


# ====================================================================================================== statistics
def pos(ci):
    if np.isnan(ci[0]) or np.isnan(ci[1]):
        return "undetermined"
    return "above_zero" if ci[0] > 0 else ("below_zero" if ci[1] < 0 else "straddles_zero")


def cell_stats(t):
    pnl, cl = t["pnl"], t["cl"]
    net, gross = V.infer(pnl - FEE, cl), V.infer(pnl, cl)
    g = gross["effect"]
    return {"n_trades": int(len(pnl)), "hit_rate": float((pnl > 0).mean()),
            "net": slim(net), "net_upper_bound": net["ci_wcb"][1], "net_lower_bound": net["ci_wcb"][0], "net_ci_position": pos(net["ci_wcb"]),
            "gross": slim(gross), "gross_ci_position": pos(gross["ci_wcb"]),
            "fee_over_gross": float(FEE / g) if g > 0 else None,
            "mean_gap_at_trigger": float(t["gap"].mean()), "gross_over_gap": float(g / t["gap"].mean()),
            "mean_abs_price_move": float(t["move"].mean()), "median_abs_price_move": float(np.median(t["move"])),
            "share_moves_below_fee": float((t["move"] < FEE).mean()), "mean_price_paid": float(t["paid"].mean()),
            "fee_over_mean_price_paid": float(FEE / t["paid"].mean()), "net_per_dollar_staked": float((pnl - FEE).sum() / t["paid"].sum())}


def summarize(cells, eps):
    sp = list(cells)
    up = {s: cells[s]["net_upper_bound"] for s in sp}
    short = [s for s in sp if s.endswith(SHORT)]
    gross = np.array([cells[s]["gross"]["effect"] for s in sp]); net = np.array([cells[s]["net"]["effect"] for s in sp])
    pos_g = gross[gross > 0]
    by = lambda p: [s for s in sp if cells[s]["net_ci_position"] == p]
    return {"eps_p90": eps, "n_specs": len(sp),
            "n_ci_above_zero": len(by("above_zero")), "n_ci_below_zero": len(by("below_zero")), "n_ci_straddles_zero": len(by("straddles_zero")),
            "specs_ci_above_zero": by("above_zero"), "specs_ci_below_zero": by("below_zero"),
            "n_net_point_positive": int((net > 0).sum()), "n_gross_point_positive": int((gross > 0).sum()),
            "n_gross_positive_net_not": int(((gross > 0) & (net <= 0)).sum()),
            "largest_upper_bound": {"value": max(up.values()), "spec": max(up, key=up.get)},
            "largest_upper_bound_short_holds": {"value": max(up[s] for s in short), "spec": max(short, key=up.get)},
            "upper_bound_range": [min(up.values()), max(up.values())],
            "MDE80_range": [min(cells[s]["net"]["MDE80"] for s in sp), max(cells[s]["net"]["MDE80"] for s in sp)],
            "MDE80_range_short_holds": [min(cells[s]["net"]["MDE80"] for s in short), max(cells[s]["net"]["MDE80"] for s in short)],
            "net_range": [float(net.min()), float(net.max())], "net_median": float(np.median(net)),
            "gross_range": [float(gross.min()), float(gross.max())], "gross_median": float(np.median(gross)),
            "fee_over_median_positive_gross": float(FEE / np.median(pos_g)) if len(pos_g) else None,
            "gross_median_short_holds": float(np.median([cells[s]["gross"]["effect"] for s in short])),
            "mean_gap_at_trigger": {tg: cells[f"{tg}_1min"]["mean_gap_at_trigger"] for tg in ("event", "diff")},
            "median_abs_price_move_by_hold": {h: float(np.median([cells[s]["median_abs_price_move"] for s in sp if s.endswith(h)])) for h in ("1min", "5min", "10min", "to_next_event")}}


def stack(tr, keys, f=lambda t: t["pnl"]):
    return np.concatenate([f(tr[k]) for k in keys]), np.concatenate([tr[k]["cl"] for k in keys])


def diff_two(A, B):
    """mean(A) - mean(B) with series clusters (two different trade sets over the same series)."""
    v, c = V.two_group(A[0], A[1], B[0], B[1])
    return slim(V.infer(v, c))


def paired_bounce(a, b):
    """Gross profit at the triggering fill minus at the next fill, on the same triggers."""
    ia = b["src"]
    assert (a["trig"][ia] == b["trig"]).all() and (a["cl"][ia] == b["cl"]).all()
    return a["pnl"][ia] - b["pnl"], b["cl"]


# ====================================================================================================== main
def main():
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench(); events = V.events()
    tr, eps_of = build_trades(ip, events, bench, g2s)
    specs = [f"{tg}_{h}" for tg in ("event", "diff") for h in list(HOLDS) + ["to_next_event"]]
    assert set(specs) == {k[2] for k in tr}
    out = {"tree": "data/w5_v15", "fee_per_share": FEE,
           "definitions": {"net": "average profit per share after a fee of 0.005 per share (0.5% of the $1 payout), entry and exit at last-fill prices",
                           "ci": "series-level 95% interval, inversion of the wild cluster bootstrap-t (Rademacher, B = 9999), 15 series",
                           "net_upper_bound": "upper end of that interval: the largest net edge per share the data cannot exclude",
                           "MDE80": "3.013 x CR1 SE: the true edge a 5% test would detect with 80% power in a sample like this one",
                           "gross_over_gap": "gross profit per share divided by the mean |price - reference| at the trigger: the share of the gap the rule captured",
                           "net_per_dollar_staked": "total net profit divided by total price paid for the side backed (return on capital staked)",
                           "pooled_all8": "trades of all 8 specifications stacked (trade-weighted), series clusters; exploratory summary, not a pre-specified test",
                           "decomposition": "bounce = gross at the triggering fill minus gross at the next fill (same triggers, paired); timing = as specified minus events 5 s late; "
                                            "both = as specified minus both controls (different trade sets, V.two_group); shares are of the as-specified gross point estimate"}}

    # ---------------------------------------------------------------- validation against the published cells
    pub = json.loads((T / "v16_extra.json").read_text())["h4"]
    dmax, nchk = {"n": 0, "gross": 0.0, "net_ci": 0.0}, 0
    cells = {}
    for ref in ("v1", "stern2"):
        cells[ref] = {}
        for ver in VERS.values():
            cells[ref][ver] = {}
            for s in specs:
                c = cell_stats(tr[(ref, ver, s)]); cells[ref][ver][s] = c
                p = pub[ref][V16KEY[ver]]["cells"][s]
                dmax["n"] = max(dmax["n"], abs(c["n_trades"] - p["n_trades"]))
                dmax["gross"] = max(dmax["gross"], abs(c["gross"]["effect"] - p["gross_avg_pnl"]))
                dmax["net_ci"] = max(dmax["net_ci"], max(abs(a - b) for a, b in zip(c["net"]["ci_wcb"], p["net_ci"])))
                nchk += 1
    out["validation"] = {"cells_checked": nchk, "max_abs_diff": dmax, "reproduces_v16_extra_h4": bool(dmax["n"] == 0 and dmax["gross"] < 1e-12 and dmax["net_ci"] < 1e-12)}
    assert out["validation"]["reproduces_v16_extra_h4"], dmax
    out["cells"] = cells
    out["summary"] = {ref: {ver: summarize(cells[ref][ver], eps_of[(ref, ver)]) for ver in VERS.values()} for ref in cells}

    # ---------------------------------------------------------------- pooled over the 8 specifications (exploratory)
    pooled = {}
    for ref in cells:
        pooled[ref] = {}
        for ver in VERS.values():
            keys = [(ref, ver, s) for s in specs]; skeys = [k for k in keys if k[2].endswith(SHORT)]
            a, c = stack(tr, keys); a2, c2 = stack(tr, skeys)
            pa, pa2 = V.infer(a - FEE, c), V.infer(a2 - FEE, c2)
            pooled[ref][ver] = {"all8_net": slim(pa), "all8_net_ci_position": pos(pa["ci_wcb"]), "all8_gross": float(a.mean()),
                                "short4_net": slim(pa2), "short4_net_ci_position": pos(pa2["ci_wcb"]), "short4_gross": float(a2.mean())}
    out["pooled"] = pooled

    # ---------------------------------------------------------------- what each control removes from the gross edge
    dec = {}
    for ref in cells:
        dec[ref] = {}
        for s in specs + ["pooled_all8", "pooled_short4"]:
            ks = specs if s == "pooled_all8" else ([k for k in specs if k.endswith(SHORT)] if s == "pooled_short4" else [s])
            A = stack(tr, [(ref, "as_specified", k) for k in ks])
            pb = [paired_bounce(tr[(ref, "as_specified", k)], tr[(ref, "next_trade_entry", k)]) for k in ks]
            bnc = slim(V.infer(np.concatenate([x[0] for x in pb]), np.concatenate([x[1] for x in pb])))
            tim = diff_two(A, stack(tr, [(ref, "events_5s_late", k) for k in ks]))
            both = diff_two(A, stack(tr, [(ref, "both", k) for k in ks]))
            g0 = float(A[0].mean())
            dec[ref][s] = {"gross_as_specified": g0, "bounce": bnc, "timing": tim, "both": both,
                           "share_removed": {k: (float(v["effect"] / g0) if g0 > 0 else None) for k, v in (("bounce", bnc), ("timing", tim), ("both", both))}}
    out["decomposition"] = dec

    (T / "r3_h4.json").write_text(json.dumps(out, indent=1, default=float))
    report(out, specs)


def report(o, specs):
    print(f"validation: {o['validation']}")
    f = lambda x: f"{100 * x:+.2f}"
    for ref, d in o["cells"].items():
        print(f"\n=== reference {ref} (net profit per share, cents; [95% CI]; MDE80)")
        for ver, cs in d.items():
            s = o["summary"][ref][ver]
            print(f" {ver:17s} eps {s['eps_p90']:.3f}  CI above/below/straddle {s['n_ci_above_zero']}/{s['n_ci_below_zero']}/{s['n_ci_straddles_zero']}  "
                  f"net>0 {s['n_net_point_positive']}/8  max upper {f(s['largest_upper_bound']['value'])} ({s['largest_upper_bound']['spec']}), "
                  f"short {f(s['largest_upper_bound_short_holds']['value'])}  MDE {f(s['MDE80_range'][0])}..{f(s['MDE80_range'][1])}  "
                  f"gross median {f(s['gross_median'])} (short {f(s['gross_median_short_holds'])})  fee/median+gross {s['fee_over_median_positive_gross']}")
            print("    " + "  ".join(f"{k}: {f(c['net']['effect'])} [{f(c['net']['ci_wcb'][0])},{f(c['net']['ci_wcb'][1])}] {f(c['net']['MDE80'])}" for k, c in cs.items()))
            p = o["pooled"][ref][ver]
            print(f"    pooled all8 net {f(p['all8_net']['effect'])} [{f(p['all8_net']['ci_wcb'][0])},{f(p['all8_net']['ci_wcb'][1])}] P={p['all8_net']['p_rad']:.3f}; "
                  f"short4 {f(p['short4_net']['effect'])} [{f(p['short4_net']['ci_wcb'][0])},{f(p['short4_net']['ci_wcb'][1])}] P={p['short4_net']['p_rad']:.3f}")
        print(" decomposition of the as-specified gross edge (cents): ")
        for s, v in o["decomposition"][ref].items():
            print(f"    {s:20s} gross {f(v['gross_as_specified'])}  bounce {f(v['bounce']['effect'])} [{f(v['bounce']['ci_wcb'][0])},{f(v['bounce']['ci_wcb'][1])}]  "
                  f"timing {f(v['timing']['effect'])} [{f(v['timing']['ci_wcb'][0])},{f(v['timing']['ci_wcb'][1])}]  both {f(v['both']['effect'])} [{f(v['both']['ci_wcb'][0])},{f(v['both']['ci_wcb'][1])}]")


if __name__ == "__main__":
    main()
