# -*- coding: utf-8 -*-
"""H3 (reaction speed): the robustness analyses that followed the referee-style read of v1.4.

The pre-specified contrast compares the half-life of the market's response between high-information and
other scoring events. Four objections, each answered here from the same per-event table the pre-specified
result uses (<tree>/v13_h3_events.parquet, written by _v13_supplement.py):

  contrasts     the comparison group is 42% free throws, which are largely priced before they are taken:
                the contrast again with free throws removed, and for 3-point vs 2-point field goals
  paths         mean signed price change around the event (cents) for 3-pointers, 2-point field goals and
                free throws: how much of the move is in the price before the play-by-play stamp (alignment of
                the two clocks; anticipation of free throws)
  normalised    3-point vs 2-point field goals as normalised response paths R(tau) = mean signed change at
                tau / mean signed change at +120 s, with series-cluster bootstrap bands: is the per-event
                half-life contrast a difference in speed, or in the size of the jump relative to noise?
  jump_control  the contrast with the size of the jump held fixed (ex ante, from the closed-form model; and
                realised)
  rmst          definition A with events that never reach the midpoint kept as censored at 300 s
  by_period     the field-goal contrast quarter by quarter

One row per (game, second) for the mean contrasts, as _w8_h234.run_h3 has it; every scoring event for the
price paths. Series-level inference throughout (_v15_lib.infer / wcb_ols, B = 9,999).

Usage (repo root): <venv python> nba_scrapers/_v15_h3.py [--tree data/w5_v15]
Writes <tree>/v15_h3.json.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

OFFS = [-30, -20, -10, -5, -2, 0, 2, 5, 10, 20, 30, 60, 120]
TAU = np.arange(-10, 121)
BASE, END, NBOOT = -60, 120, 1999
KEEP = ("effect", "n", "G", "SE", "SE_cr0", "SE_jack", "t", "p_rad", "p_webb", "ci_wcb", "ci_pct", "MDE80", "MDE80_range_chi2", "effect_over_mde", "clusters_for_80")


def table(tree):
    """Per-event half-lives with points, free-throw flag, period and the game's Elo difference attached by position."""
    T = V.ROOT / tree
    ip, pg, pbp, g2s = V.load(tree)
    per = pd.read_parquet(T / "v13_h3_events.parquet").reset_index(drop=True)
    ev = V.events(tree)
    last = ip.groupby("game_id")["timestamp"].max()
    e = ev[ev["game_id"].isin(last.index) & (ev["event_ts"] <= ev["game_id"].map(last))].reset_index(drop=True)
    assert len(e) == len(per) and (e["event_ts"].to_numpy() == per["event_ts"].to_numpy()).all() and (e["game_id"].to_numpy() == per["game_id"].to_numpy()).all()
    assert (e["is_high_info"].astype(bool).to_numpy() == per["hi"].to_numpy()).all() and e["seconds_remaining"].notna().all()
    for c_new, c_old in (("pts", "pts"), ("sgn", "sgn"), ("is_ft", "is_ft"), ("sd_before", "score_diff_before"), ("sd_after", "score_diff_after"),
                         ("clock", "seconds_remaining"), ("sequence_number", "sequence_number"), ("subtype", "high_info_subtype")):
        per[c_new] = e[c_old].to_numpy()
    per = per.merge(pbp[["game_id", "sequence_number", "period"]].drop_duplicates(["game_id", "sequence_number"]), on=["game_id", "sequence_number"], how="left")
    assert per["period"].notna().all()
    per["elo_diff"] = per["game_id"].map(ip.groupby("game_id")["elo_diff"].first())
    per["is_ft"] = per["is_ft"].astype(bool)
    per["grp"] = np.where(per["hi"], "hi", np.where(per["is_ft"], "other_ft", "other_fg"))
    per["three"] = ~per["is_ft"] & (per["pts"] == 3); per["two"] = ~per["is_ft"] & (per["pts"] == 2); per["ft1"] = per["is_ft"] & (per["pts"] == 1)
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    joint = joint[joint["timestamp_utc"] <= joint["game_id"].map(last)]                 # pre-game and in-play trades; settlement trading after the final buzzer is not a response
    return per, joint, ip


def summary(v):
    v = np.asarray(v, float); v = v[~np.isnan(v)]
    return {"n": int(len(v)), "mean": float(v.mean()), "median": float(np.median(v))}


def contrast(d, col, a, b, label):
    """mean(col | a) - mean(col | b) with series-level inference."""
    d = d[d[col].notna()]
    A, Bg = d[a(d)], d[b(d)]
    v, c = V.two_group(A[col], A["series"], Bg[col], Bg["series"])
    r = V.infer(v, c, label=label)
    out = {k: r[k] for k in KEEP}
    out.update(label=label, group_a=summary(A[col]), group_b=summary(Bg[col]))
    return out


CONTRASTS = (("hi_vs_other", lambda d: d["hi"], lambda d: ~d["hi"], "high-information minus all other scoring events"),
             ("hi_vs_other_fg", lambda d: d["hi"], lambda d: d["grp"] == "other_fg", "high-information minus other field goals (free throws removed)"),
             ("three_vs_two", lambda d: d["three"], lambda d: d["two"], "3-point minus 2-point field goals"))


# ------------------------------------------------------------------------------------------------ price paths
def price_matrix(joint, gid, t0, offs):
    """Last trade price at or before t0 + each offset; NaN where the game has no trade that early."""
    offs = np.asarray(offs)
    out = np.full((len(t0), len(offs)), np.nan)
    tk = {g: (d["timestamp_utc"].to_numpy(), d["market_p"].to_numpy()) for g, d in joint.sort_values("timestamp_utc", kind="stable").groupby("game_id")}
    gid, t0 = np.asarray(gid), np.asarray(t0)
    for g in pd.unique(gid):
        rows = np.flatnonzero(gid == g)
        t, p = tk[g]
        j = np.searchsorted(t, t0[rows][:, None] + offs[None, :], side="right") - 1
        out[rows] = np.where(j >= 0, p[np.clip(j, 0, None)], np.nan)
    return out


def signed_paths(per, joint, offs):
    """sign * (price at each offset - price 60 s before the event), one row per scoring event; rows without a baseline are dropped."""
    P = price_matrix(joint, per["game_id"], per["event_ts"], [BASE] + list(offs))
    D = per["sgn"].to_numpy(float)[:, None] * (P[:, 1:] - P[:, :1])
    ok = ~np.isnan(D).any(axis=1) & (per["sgn"].to_numpy() != 0)
    return D, ok


def paths_block(per, joint):
    D, ok = signed_paths(per, joint, OFFS)
    q = per[["game_id", "event_ts"]].copy(); q["t"] = q["event_ts"] + 10                 # the lookup agrees with _v15_lib.price_at
    chk = V.price_at(joint, q)["market_p"].to_numpy()
    mine = price_matrix(joint, per["game_id"], per["event_ts"], [10])[:, 0]
    assert np.allclose(chk, mine, equal_nan=True)
    out = {"offsets_s": OFFS, "baseline_offset_s": BASE, "unit": "cents, signed toward the scoring side", "groups": {}}
    i = {o: k for k, o in enumerate(OFFS)}
    for name, m in (("three", per["three"]), ("two", per["two"]), ("free_throw", per["ft1"])):
        mm = m.to_numpy() & ok
        mean = 100 * D[mm].mean(axis=0)
        out["groups"][name] = {"n": int(mm.sum()), "mean_signed_change": mean.tolist(),
                               "share_of_120s_move": {str(o): float(mean[i[o]] / mean[i[120]]) for o in (-2, 0, 2, 5, 10, 20, 30, 60)}}
    return out


def normalised_block(per, joint):
    D, ok = signed_paths(per, joint, TAU)
    ser = per["series"].to_numpy(); S = sorted(set(ser)); G = len(S)
    i0, i120 = int(np.flatnonzero(TAU == 0)[0]), int(np.flatnonzero(TAU == END)[0])
    sums, cnt = {}, {}
    for k in ("three", "two"):
        m = per[k].to_numpy() & ok
        sums[k] = np.vstack([D[m & (ser == s)].sum(axis=0) for s in S]); cnt[k] = np.array([(m & (ser == s)).sum() for s in S], float)
    R = lambda Sm, Cn: (Sm / Cn[:, None]) / (Sm[:, i120] / Cn)[:, None]
    point = {k: R(sums[k].sum(axis=0)[None, :], cnt[k].sum()[None])[0] for k in sums}
    draw = np.random.default_rng(15).integers(0, G, size=(NBOOT, G))
    boot = {k: R(sums[k][draw].sum(axis=1), cnt[k][draw].sum(axis=1)) for k in sums}

    def half(Rm):                                                           # first tau >= 0 at which the normalised path reaches one half
        post = Rm[..., i0:] >= 0.5
        return np.where(post.any(axis=-1), TAU[i0:][post.argmax(axis=-1)], np.nan).astype(float)
    pc = lambda x: [float(np.nanpercentile(x, 2.5)), float(np.nanpercentile(x, 97.5))]
    out = {"tau_s": TAU.tolist(), "baseline_offset_s": BASE, "normaliser": f"mean signed change at +{END} s", "draws": NBOOT, "resampling": "series, with replacement",
           "n": {k: int(cnt[k].sum()) for k in cnt}, "move_at_120s_cents": {k: float(100 * sums[k][:, i120].sum() / cnt[k].sum()) for k in sums},
           "R": {k: point[k].tolist() for k in point},
           "band": {k: [np.percentile(boot[k], 2.5, axis=0).tolist(), np.percentile(boot[k], 97.5, axis=0).tolist()] for k in boot},
           "diff_three_minus_two": {}, "aggregate_half_life_s": {}}
    for tau in (2, 5, 10, 20, 30, 60):
        j = int(np.flatnonzero(TAU == tau)[0])
        d = boot["three"][:, j] - boot["two"][:, j]
        out["diff_three_minus_two"][str(tau)] = {"R_three": float(point["three"][j]), "R_two": float(point["two"][j]), "diff": float(point["three"][j] - point["two"][j]),
                                                 "ci95": pc(d), "excludes_zero": bool(pc(d)[0] > 0 or pc(d)[1] < 0)}
    h = {k: float(half(point[k])) for k in point}; hb = {k: half(boot[k]) for k in boot}
    dd = hb["three"] - hb["two"]
    out["aggregate_half_life_s"] = {"three": h["three"], "two": h["two"], "diff": h["three"] - h["two"], "three_ci95": pc(hb["three"]), "two_ci95": pc(hb["two"]),
                                    "diff_ci95": pc(dd), "diff_excludes_zero": bool(pc(dd)[0] > 0 or pc(dd)[1] < 0),
                                    "definition": "first second at or after the event at which the normalised mean path reaches 0.5 (1-s grid)"}
    return out


# ------------------------------------------------------------------------------------------------ jump size, censoring
def jump_block(d1, bench):
    f = lambda sd: bench.predict("stern2", pd.DataFrame({"score_diff": d1[sd].to_numpy(float), "seconds_remaining": d1["clock"].to_numpy(float), "elo_diff": d1["elo_diff"].to_numpy(float)}))
    d1 = d1.copy()
    d1["jump_exante"] = np.abs(f("sd_after") - f("sd_before"))
    out = {"exante_jump_by_group": {g: summary(x["jump_exante"]) for g, x in d1.groupby("grp")},
           "controls": {"none": "intercept only (the mean contrast)", "exante": "|closed-form probability after the event - before it|",
                        "realised": "|target - price at the event|", "both": "ex-ante and realised jump"}}
    for key, col, tgt in (("a", "half_life_a", "target_a"), ("b", "half_life_b", "target_b")):
        out[key] = {}
        for samp, keep in (("all", lambda d: np.ones(len(d), bool)), ("field_goals", lambda d: (d["grp"] != "other_ft").to_numpy())):
            d = d1[d1[col].notna()]; d = d[keep(d)]
            y, x, cl = d[col].to_numpy(float), d["hi"].to_numpy(float), d["series"].to_numpy()
            one, je, jr = np.ones(len(d)), d["jump_exante"].to_numpy(float), np.abs(d[tgt] - d["p0"]).to_numpy(float)
            res = {}
            for ck, Z in (("none", np.c_[one]), ("exante", np.c_[one, je]), ("realised", np.c_[one, jr]), ("both", np.c_[one, je, jr])):
                r = V.wcb_ols(y, x, Z, cl)
                res[ck] = {k: r[k] for k in ("beta", "SE", "t", "p_rad", "p_webb", "n", "G")}
            for ck in res:
                res[ck]["share_of_uncontrolled_retained"] = res[ck]["beta"] / res["none"]["beta"]
            res["corr_hi_exante_jump"] = float(np.corrcoef(x, je)[0, 1]); res["corr_halflife_exante_jump"] = float(np.corrcoef(y, je)[0, 1])
            res["corr_halflife_realised_jump"] = float(np.corrcoef(y, jr)[0, 1])
            out[key][samp] = res
    return out


def rmst_block(d1):
    out = {"horizon_s": 300, "rule": "events with a target that do not reach the midpoint within 300 s are kept at 300 s; events without a target are excluded"}
    for key, col, tgt in (("a", "half_life_a", "target_a"), ("b", "half_life_b", "target_b")):
        d = d1[d1[tgt].notna()].copy()
        d["rmst"] = d[col].fillna(300.0).clip(upper=300.0)
        d["reached"] = d[col].notna().astype(float)
        o = {"n_with_target": int(len(d)), "n_without_target": int(d1[tgt].isna().sum()),
             "by_group": {g: {"n": int(len(x)), "share_reaching": float(x["reached"].mean()), "restricted_mean_s": float(x["rmst"].mean()),
                              "mean_if_reached_s": float(x.loc[x["reached"] == 1, col].mean())} for g, x in d.groupby("grp")}}
        o["by_group"]["three"] = {"n": int(d["three"].sum()), "share_reaching": float(d.loc[d["three"], "reached"].mean()), "restricted_mean_s": float(d.loc[d["three"], "rmst"].mean())}
        o["by_group"]["two"] = {"n": int(d["two"].sum()), "share_reaching": float(d.loc[d["two"], "reached"].mean()), "restricted_mean_s": float(d.loc[d["two"], "rmst"].mean())}
        for name, a, b, lab in CONTRASTS:
            o[name] = contrast(d, "rmst", a, b, "restricted mean, " + lab)
            o[name + "_share_reaching"] = contrast(d, "reached", a, b, "share reaching, " + lab)
        out[key] = o
    return out


def period_block(d1):
    out = {}
    for key, col in (("a", "half_life_a"), ("b", "half_life_b")):
        out[key] = {}
        for p, lab in ((1, "Q1"), (2, "Q2"), (3, "Q3"), (4, "Q4")):
            d = d1[d1["period"] == p]
            out[key][lab] = {"hi_vs_other_fg": contrast(d, col, CONTRASTS[1][1], CONTRASTS[1][2], f"{lab} {CONTRASTS[1][3]}"),
                             "three_vs_two": contrast(d, col, CONTRASTS[2][1], CONTRASTS[2][2], f"{lab} {CONTRASTS[2][3]}")}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default=V.MAIN)
    a = ap.parse_args()
    t0 = time.time()
    T = V.ROOT / a.tree
    per, joint, ip = table(a.tree)
    d1 = per.drop_duplicates(["game_id", "event_ts"]).reset_index(drop=True)              # one row per (game, second), as _w8_h234.run_h3
    res = {"tree": a.tree, "B": V.B, "scoring_events": int(len(per)), "game_seconds": int(len(d1)),
           "groups": {**{g: int(n) for g, n in per["grp"].value_counts().items()}, "three": int(per["three"].sum()), "two": int(per["two"].sum()),
                      "free_throw_1pt": int(per["ft1"].sum()), "free_throws_in_other": float((per["grp"] == "other_ft").sum() / (~per["hi"]).sum())},
           "contrasts": {}}
    disk = json.loads((T / "w8_h234_reimpl.json").read_text())
    for key, col in (("a", "half_life_a"), ("b", "half_life_b")):
        res["contrasts"][key] = {name: contrast(d1, col, x, y, lab) for name, x, y, lab in CONTRASTS}
        ref, got = disk[f"h3_{col}_meangap"], res["contrasts"][key]["hi_vs_other"]
        # The pre-specified contrast is reproduced. P values may differ by one bootstrap draw: with 15 clusters the 9,999 Rademacher
        # draws include the observed sign pattern itself, whose statistic ties with the observed one, and rounding decides the tie.
        tol = 1 / (V.B + 1) + 1e-12
        assert abs(ref["effect"] - got["effect"]) < 1e-9 and abs(ref["p_rad"] - got["p_rad"]) <= tol and abs(ref["p_webb"] - got["p_webb"]) <= tol, key
        got["p_rad_w8_h234"], got["p_webb_w8_h234"] = ref["p_rad"], ref["p_webb"]
        res["contrasts"][key]["by_group"] = {g: summary(x[col]) for g, x in d1.groupby("grp")}
    res["gate"] = ("hi_vs_other reproduces w8_h234_reimpl.json for definitions A and B: the effect exactly, both P values to within one bootstrap draw "
                   "(1/10,000; a tie between the observed statistic and the draw that repeats the observed sign pattern)")
    print(f"contrasts done {time.time() - t0:.0f}s", flush=True)
    res["paths"] = paths_block(per, joint)
    res["normalised"] = normalised_block(per, joint)
    print(f"paths done {time.time() - t0:.0f}s", flush=True)
    res["jump_control"] = jump_block(d1, V.Bench())
    print(f"jump control done {time.time() - t0:.0f}s", flush=True)
    res["rmst"] = rmst_block(d1)
    res["by_period"] = period_block(d1)
    res["runtime_s"] = round(time.time() - t0, 1)
    (T / "v15_h3.json").write_text(json.dumps(res, indent=1, default=float))

    f = lambda r: f"{r['effect']:+.1f}s  P {r['p_rad']:.4f}/{r['p_webb']:.4f}  CI [{r['ci_wcb'][0]:+.1f},{r['ci_wcb'][1]:+.1f}]  eff/MDE {r['effect_over_mde']:+.2f}  (n {r['group_a']['n']} vs {r['group_b']['n']}; medians {r['group_a']['median']:.0f} vs {r['group_b']['median']:.0f})"
    for key in ("a", "b"):
        for name, *_ in CONTRASTS:
            print(f"  [{key}] {name:15s} {f(res['contrasts'][key][name])}")
    for g, v in res["paths"]["groups"].items():
        print(f"  path {g:10s} n={v['n']}: " + "  ".join(f"{o:+d}s:{x:+.2f}" for o, x in zip(OFFS, v["mean_signed_change"])) + f" | share at -2/0/+5/+10: " + "/".join(f"{100 * v['share_of_120s_move'][k]:.0f}%" for k in ("-2", "0", "5", "10")))
    nz = res["normalised"]
    for tau, v in nz["diff_three_minus_two"].items():
        print(f"  R(+{tau}s): three {v['R_three']:.3f} two {v['R_two']:.3f} diff {v['diff']:+.3f} CI [{v['ci95'][0]:+.3f},{v['ci95'][1]:+.3f}]")
    print("  aggregate half-life:", {k: v for k, v in nz["aggregate_half_life_s"].items() if k != "definition"})
    for key in ("a", "b"):
        for samp in ("all", "field_goals"):
            r = res["jump_control"][key][samp]
            print(f"  jump [{key}/{samp}] " + "  ".join(f"{ck}: {r[ck]['beta']:+.1f}s (P {r[ck]['p_rad']:.4f}, kept {100 * r[ck]['share_of_uncontrolled_retained']:.0f}%)" for ck in ("none", "exante", "realised", "both")))
        o = res["rmst"][key]
        print(f"  rmst [{key}] reach {dict((g, round(v['share_reaching'], 3)) for g, v in o['by_group'].items())}")
        for name, *_ in CONTRASTS:
            r = o[name]; print(f"       {name:15s} {r['effect']:+.1f}s P {r['p_rad']:.4f} CI [{r['ci_wcb'][0]:+.1f},{r['ci_wcb'][1]:+.1f}] (restricted means {r['group_a']['mean']:.1f} vs {r['group_b']['mean']:.1f}); share reaching diff {o[name + '_share_reaching']['effect']:+.3f} P {o[name + '_share_reaching']['p_rad']:.4f}")
        print(f"  period [{key}] " + "  ".join(f"{q}: {v['hi_vs_other_fg']['effect']:+.1f}s (P {v['hi_vs_other_fg']['p_rad']:.3f})" for q, v in res["by_period"][key].items()))
    print(f"\nwrote {T / 'v15_h3.json'}  ({res['runtime_s']}s)")
