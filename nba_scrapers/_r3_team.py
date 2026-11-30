# -*- coding: utf-8 -*-
"""Round 3: does any detection in v1.6 depend on ignoring dependence through teams? -> data/w5_v15/r3_team.json

16 teams contest the 15 series; the two finalists each appear in 4 series, and the 15 series form a
tree on the 16 teams (the bracket). The paper clusters by series. Wider intervals cannot overturn a
null, so the question is only whether a DETECTION survives when dependence through teams is allowed.

For every detection (and, for reference, the null headline) this script reports
  leave_one_team_out  the series-level test (V.infer, B = 9,999) with every series of one team removed,
                      for each of the 16 teams: effect range, largest P, whether any leave-out stops
                      rejecting at 5%
  team_jackknife      the delete-one-team jackknife SE of the full estimate, as asked (naive: every
                      series is deleted twice, once with each of its teams, so with NO cross-series
                      dependence this SE is already about sqrt(2) times the series jackknife), and the
                      same minus the series jackknife variance (the jackknife analogue of the dyadic
                      estimator below)
  dyadic              the dyadic-robust variance (Fafchamps & Gubert 2007; Cameron & Miller 2014;
                      Aronow, Samii & Assenova 2015): sum over all pairs of series that share a team,
                      including each series with itself, of the product of their score sums. It allows
                      any correlation between two series that share a team. Reported as a ratio to the
                      series CR0 SE (same scores) and applied to the series CR1 SE, with the t statistic
                      and a two-sided P from t(G-1)

Detections (series-level wild cluster bootstrap-t P < .05 in v1.6), in the paper's constructions:
  per-tick paired model differences: v1-stern2, v2-stern2, stern-stern2, v1-stern
  pre-game Elo-only minus market, frozen pre-game price minus market (as _v15_infer.py)
  H3 mean half-life gap, high-information minus other: definition B (and A, and B without free throws;
     as _v15_h3.py); 3-pt minus 2-pt field goals with the target 30, 60, 300 s out (as _v16_extra.h3_blocks)
  2:00-left horizon: v1 minus market, closed form minus market, v1 with the price 10 s later (as _v15_horizons.py)
  the within-game weighting step (games equal at ticks minus 10-s game clock; jackknife t(14), as _v16_extra)
  H4 (part h4): v1 hit rate minus "fair" hit rate where P < .05; closed-form cells meeting the criterion
     with inference (hit rate P < .05 and net-profit interval above zero), in all 4 variants
and the null headline v1 minus market.

Trade sets, thresholds (90th percentiles) and the "fair" hit rates are held at their full-sample values
when a team is left out: only the series are removed.

Usage (repo root):  <venv python> nba_scrapers/_r3_team.py --part core   (then --part h4; each merges into the JSON)
Read-only against every existing file.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

T = V.ROOT / "data/w5_v15"
OUT = T / "r3_team.json"
K4 = ("v1", "v2", "stern", "stern2")


def js(o):
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def teams_of(s):
    return s.split("-")


def incidence(labs):
    teams = sorted({t for s in labs for t in teams_of(s)})
    return teams, np.array([[t in teams_of(s) for s in labs] for t in teams], float)


def meats(u, M):
    """u: per-series score sums. own = sum u_s^2 (series CR0 meat); team = sum_t (sum_{s in t} u_s)^2 (every series counted
    once per team, i.e. twice); dyadic = team - own = own + 2 * sum over unordered pairs of series sharing a team of u_s u_s'."""
    own = float((u ** 2).sum()); team = float(((M @ u) ** 2).sum())
    return own, team, team - own


def jk_se(theta):
    theta = np.asarray(theta, float); k = len(theta)
    return float(np.sqrt((k - 1) / k * ((theta - theta.mean()) ** 2).sum()))


# ------------------------------------------------------------------------------------------------ items
# Each item gives build(keep_rows) -> (values, clusters) for V.infer, and sums(labs) -> f(keep_series) -> (S, n): the series sums of
# the same contributions after the series not kept are removed (for the fast deletion calibration below).
def mean_item(vals, ser):
    vals, ser = np.asarray(vals, float), np.asarray(ser)

    def sums(labs):
        S, n, l = V.csums(vals, ser); assert list(l) == list(labs)
        return lambda k: (S[k], n[k])
    return {"ser": ser, "build": lambda keep: (vals[keep], ser[keep]), "sums": sums}


def two_item(av, acl, bv, bcl):
    av, bv, acl, bcl = np.asarray(av, float), np.asarray(bv, float), np.asarray(acl), np.asarray(bcl)
    na = len(av)

    def sums(labs):
        ga = pd.DataFrame({"v": av, "s": acl}).groupby("s")["v"].agg(["sum", "count"]).reindex(labs).fillna(0.0)
        gb = pd.DataFrame({"v": bv, "s": bcl}).groupby("s")["v"].agg(["sum", "count"]).reindex(labs).fillna(0.0)
        sa, ca, sb, cb = (x.to_numpy(float) for x in (ga["sum"], ga["count"], gb["sum"], gb["count"]))

        def f(k):
            NA, NB = ca[k].sum(), cb[k].sum(); N = NA + NB
            return sa[k] * N / NA - sb[k] * N / NB, ca[k] + cb[k]
        return f
    return {"ser": np.r_[acl, bcl], "build": lambda keep: V.two_group(av[keep[:na]], acl[keep[:na]], bv[keep[na:]], bcl[keep[na:]]), "sums": sums}


_W = {}


def p_fast(S, nsz, seed=42):
    """The Rademacher wild cluster bootstrap-t P value of V.infer_sums (null 0), same draws, without the interval inversion."""
    G = len(S)
    if G not in _W:
        _W[G] = np.random.default_rng(seed + 1).choice([-1.0, 1.0], size=(V.B, G))
    n = nsz.sum(); ab = S.sum() / n; se0 = np.sqrt(((S - nsz * ab) ** 2).sum()) / n
    tb = V._tstats(_W[G] * S, nsz, n)
    return float((1 + int(np.nansum(np.abs(tb) >= abs(ab / se0)))) / (V.B + 1))


def dependence_test(u, M, loo_fun=None, seed=7, draws=9999):
    """Is there positive dependence between series that share a team? Statistic: C = sum over ordered pairs of series sharing a
    team of u_s u_s' / sum u_s^2 (the dyadic meat is own * (1 + C)). Reference: the same statistic after flipping the sign of
    each series' deviation independently (no dependence between series, same magnitudes). One-sided P for C >= observed.
    loo_fun(e) -> (naive team-jackknife SE, series jackknife SE) for sign patterns e (draws x G): the same reference for the ratio
    of the naive team jackknife to the series jackknife, which is above 1 even without any dependence (each series is deleted twice)."""
    A = M.T @ M; A = A - np.diag(np.diag(A))                                        # line-graph adjacency: series sharing a team
    own = (u ** 2).sum()
    c_obs = float(u @ A @ u / own)
    e = np.random.default_rng(seed).choice([-1.0, 1.0], size=(draws, len(u)))
    eu = e * u
    c_null = np.einsum("bi,ij,bj->b", eu, A, eu) / own
    out = {"C_obs": c_obs, "C_null_median": float(np.median(c_null)), "C_null_p95": float(np.percentile(c_null, 95)),
           "p_one_sided_positive_dependence": float((1 + (c_null >= c_obs - 1e-12).sum()) / (draws + 1)),
           "dyadic_ratio_null_median": float(np.sqrt(max(1 + np.median(c_null), 0.0))), "dyadic_ratio_null_p95": float(np.sqrt(max(1 + np.percentile(c_null, 95), 0.0)))}
    if loo_fun is not None:
        tj0, sj0 = loo_fun(np.ones((1, len(u))))
        tj, sj = loo_fun(e)
        r0, r = float(tj0[0] / sj0[0]), tj / sj
        out.update(naive_team_jk_over_series_jk_obs=r0, naive_team_jk_over_series_jk_null_median=float(np.median(r)),
                   naive_team_jk_over_series_jk_null_p95=float(np.percentile(r, 95)), p_naive_ratio_ge_obs=float((1 + (r >= r0 - 1e-12).sum()) / (draws + 1)))
    return out


def loo_mean(S, n, M):
    """Naive team jackknife and series jackknife SEs of a ratio mean, for sign-flipped deviations (linear in the contributions)."""
    N = n.sum(); ab = S.sum() / N; u = S - n * ab; nt = M @ n

    def f(e):
        Sx = n * ab + e * u; tot = Sx.sum(axis=1, keepdims=True)
        th_t = (tot - Sx @ M.T) / (N - nt); th_s = (tot - Sx) / (N - n)
        sd = lambda th: np.sqrt((th.shape[1] - 1) / th.shape[1] * ((th - th.mean(axis=1, keepdims=True)) ** 2).sum(axis=1))
        return sd(th_t), sd(th_s)
    return f


def loo_ratio_diff(S1, n1, S2, n2, M):
    N1, N2 = n1.sum(), n2.sum(); m1, m2 = S1.sum() / N1, S2.sum() / N2; u1, u2 = S1 - n1 * m1, S2 - n2 * m2; nt1, nt2 = M @ n1, M @ n2

    def f(e):
        A1, A2 = n1 * m1 + e * u1, n2 * m2 + e * u2; t1, t2 = A1.sum(axis=1, keepdims=True), A2.sum(axis=1, keepdims=True)
        th_t = (t1 - A1 @ M.T) / (N1 - nt1) - (t2 - A2 @ M.T) / (N2 - nt2)
        th_s = (t1 - A1) / (N1 - n1) - (t2 - A2) / (N2 - n2)
        sd = lambda th: np.sqrt((th.shape[1] - 1) / th.shape[1] * ((th - th.mean(axis=1, keepdims=True)) ** 2).sum(axis=1))
        return sd(th_t), sd(th_s)
    return f


def calibration(pfun, labs, teams, detected):
    """Is losing significance when one team's series are removed specific to teams? Every deletion of k = 1..4 of the series
    (k = the numbers of series a team played) is run, and the team deletions are placed among the deletions of the same size."""
    import itertools
    G = len(labs); out = {}
    tsets = {t: frozenset(i for i, s in enumerate(labs) if t in teams_of(s)) for t in teams}
    for k in sorted({len(v) for v in tsets.values()}):
        ps = {}
        for c in itertools.combinations(range(G), k):
            keep = np.ones(G, bool); keep[list(c)] = False
            ps[frozenset(c)] = pfun(keep)
        allp = np.array(list(ps.values()))
        flip = (allp >= 0.05) if detected else (allp < 0.05)
        tm = {t: ps[v] for t, v in tsets.items() if len(v) == k}
        out[str(k)] = {"deletions": int(len(allp)), "share_changing_verdict": float(flip.mean()), "p_median": float(np.median(allp)), "p_max": float(allp.max()),
                       "team_deletions": {t: {"p": p, "share_of_deletions_with_p_at_least_this": float((allp >= p - 1e-12).mean())} for t, p in tm.items()},
                       "team_deletions_changing_verdict": [t for t, p in tm.items() if (p >= 0.05 if detected else p < 0.05)]}
    k1 = out.get("1")
    loso = {}
    for i, s in enumerate(labs):
        keep = np.ones(G, bool); keep[i] = False; loso[s] = pfun(keep)
    out["leave_one_series_out"] = {"p_max": max(loso.values()), "p_max_without": max(loso, key=loso.get),
                                   "series_changing_verdict": [s for s, p in loso.items() if (p >= 0.05 if detected else p < 0.05)]}
    return out


def team_test(item, paper=None, note=""):
    ser = item["ser"]; codes, uniq = pd.factorize(ser)
    v, c = item["build"](np.ones(len(ser), bool))
    full = V.infer(v, c)
    S, n, labs = V.csums(v, c); N = n.sum(); u = S - n * (S.sum() / N)
    teams, M = incidence(labs)
    G = len(labs)
    rows = []
    for t in teams:
        drop = np.array([t in teams_of(s) for s in uniq])
        r = V.infer(*item["build"](~drop[codes]))
        rows.append({"team": t, "series_dropped": int(drop.sum()), "G": r["G"], "effect": r["effect"], "SE": r["SE"],
                     "p_rad": r["p_rad"], "p_webb": r["p_webb"], "ci_wcb": r["ci_wcb"]})
    eff = np.array([r["effect"] for r in rows]); pr = np.array([r["p_rad"] for r in rows]); pw = np.array([r["p_webb"] for r in rows])
    detected = full["p_rad"] < 0.05
    own, team, dy = meats(u, M)
    assert abs(np.sqrt(own) / N - full["SE_cr0"]) < 1e-12 * max(1.0, abs(full["SE_cr0"])) + 1e-15
    ratio = float(np.sqrt(max(dy, 0.0)) / np.sqrt(own))
    se_dy = full["SE"] * ratio
    t_dy = full["effect"] / se_dy if se_dy > 0 else float("nan")
    t_cons = full["effect"] / (full["SE"] * max(ratio, 1.0))
    se_tj = jk_se(eff)
    var_corr = se_tj ** 2 - full["SE_jack"] ** 2
    f = item["sums"](labs)
    for r in rows[:3]:                                                                  # the fast P reproduces V.infer
        kk = np.array([r["team"] not in teams_of(s) for s in labs]); assert abs(p_fast(*f(kk)) - r["p_rad"]) < 3e-4
    assert abs(p_fast(*f(np.ones(G, bool))) - full["p_rad"]) < 3e-4
    cal = calibration(lambda k: p_fast(*f(k)), list(labs), teams, detected)
    dep = dependence_test(u, M, loo_mean(S, n, M))
    out = {"note": note, "paper": paper, "detected_series_level": bool(detected),
           "full": {k: full[k] for k in ("effect", "n", "G", "SE_cr0", "SE", "SE_jack", "t", "p_rad", "p_webb", "ci_wcb", "MDE80")},
           "leave_one_team_out": {
               "rows": rows,
               "effect_min": float(eff.min()), "effect_min_without": teams[int(eff.argmin())],
               "effect_max": float(eff.max()), "effect_max_without": teams[int(eff.argmax())],
               "p_rad_max": float(pr.max()), "p_rad_max_without": teams[int(pr.argmax())], "p_rad_min": float(pr.min()),
               "p_webb_max": float(pw.max()), "p_webb_max_without": teams[int(pw.argmax())],
               "sign_changes": [rows[i]["team"] for i in range(len(rows)) if np.sign(eff[i]) != np.sign(full["effect"])],
               "teams_not_rejecting_5pct_rad": [r["team"] for r in rows if r["p_rad"] >= 0.05],
               "teams_not_rejecting_5pct_webb": [r["team"] for r in rows if r["p_webb"] >= 0.05],
               "teams_rejecting_5pct_rad": [r["team"] for r in rows if r["p_rad"] < 0.05],
               "any_leave_out_loses_5pct_rad": bool(detected and (pr >= 0.05).any()),
               "any_leave_out_gains_5pct_rad": bool((not detected) and (pr < 0.05).any())},
           "team_jackknife": {
               "SE_naive": se_tj, "t_naive": float(full["effect"] / se_tj), "p_t14_naive": float(2 * stats.t.sf(abs(full["effect"] / se_tj), G - 1)),
               "ratio_to_series_CR1": float(se_tj / full["SE"]), "ratio_to_series_jackknife": float(se_tj / full["SE_jack"]),
               "SE_minus_series_jackknife": float(np.sqrt(max(var_corr, 0.0))), "variance_minus_series_jackknife_variance": float(var_corr),
               "note": "naive: each series is deleted twice; the 'minus series jackknife' variance is a noisy difference of two jackknives, reported, not used"},
           "dyadic": {
               "SE_cr0": float(np.sqrt(max(dy, 0.0)) / N), "ratio_to_series": ratio, "SE_cr1_scaled": float(se_dy), "t": float(t_dy),
               "p_t14": float(2 * stats.t.sf(abs(t_dy), G - 1)) if np.isfinite(t_dy) else None, "p_normal": float(2 * stats.norm.sf(abs(t_dy))) if np.isfinite(t_dy) else None,
               "meat_not_positive": bool(dy <= 0), "cross_term_share_of_series_meat": float((dy - own) / own),
               "t_never_narrower": float(t_cons), "p_t14_never_narrower": float(2 * stats.t.sf(abs(t_cons), G - 1)),
               "team_cluster_meat_ratio_SE": float(np.sqrt(team / own))},
           "dependence_test": dep,
           "deletion_calibration": cal}
    return out


def ratio_diff_test(S1, n1, S2, n2, labs, paper=None, note=""):
    """Difference of two ratio means over the same series (the weighting step of _v16_extra): series jackknife t(G-1)."""
    def stat(k):
        return S1[k].sum() / n1[k].sum() - S2[k].sum() / n2[k].sum()

    def jack(k):
        idx = np.flatnonzero(k); G = len(idx)
        loo = np.array([stat(k & (np.arange(len(k)) != i)) for i in idx])
        return float(np.sqrt((G - 1) / G * ((loo - loo.mean()) ** 2).sum()))
    allk = np.ones(len(labs), bool); G = len(labs)
    d, se = stat(allk), jack(allk)
    teams, M = incidence(labs)
    rows = []
    for t in teams:
        k = np.array([t not in teams_of(s) for s in labs])
        dd, ss = stat(k), jack(k); g = int(k.sum())
        rows.append({"team": t, "G": g, "diff": float(dd), "SE_jack": ss, "t": float(dd / ss), "p_t": float(2 * stats.t.sf(abs(dd / ss), g - 1))})
    eff = np.array([r["diff"] for r in rows]); pr = np.array([r["p_t"] for r in rows])
    m1, m2 = S1.sum() / n1.sum(), S2.sum() / n2.sum()
    u = (S1 - n1 * m1) / n1.sum() - (S2 - n2 * m2) / n2.sum()                       # linearised series scores of the difference
    own, team, dy = meats(u, M)
    ratio = float(np.sqrt(max(dy, 0.0)) / np.sqrt(own))
    se_tj = jk_se(eff); var_corr = se_tj ** 2 - se ** 2
    p_full = float(2 * stats.t.sf(abs(d / se), G - 1))

    def pfun(k):
        g = int(k.sum()); return float(2 * stats.t.sf(abs(stat(k) / jack(k)), g - 1))
    cal = calibration(pfun, list(labs), teams, p_full < 0.05)
    t_cons = d / (se * max(ratio, 1.0))
    return {"note": note, "paper": paper, "detected_series_level": bool(p_full < 0.05),
            "full": {"diff": float(d), "SE_jack": se, "t": float(d / se), "p_t14": p_full, "SE_lin_cr1": float(np.sqrt(own * G / (G - 1)))},
            "leave_one_team_out": {"rows": rows, "effect_min": float(eff.min()), "effect_min_without": teams[int(eff.argmin())],
                                   "effect_max": float(eff.max()), "effect_max_without": teams[int(eff.argmax())],
                                   "p_max": float(pr.max()), "p_max_without": teams[int(pr.argmax())],
                                   "teams_not_rejecting_5pct": [r["team"] for r in rows if r["p_t"] >= 0.05],
                                   "any_leave_out_loses_5pct": bool(p_full < 0.05 and (pr >= 0.05).any())},
            "team_jackknife": {"SE_naive": se_tj, "t_naive": float(d / se_tj), "p_t14_naive": float(2 * stats.t.sf(abs(d / se_tj), G - 1)),
                               "ratio_to_series_jackknife": float(se_tj / se), "SE_minus_series_jackknife": float(np.sqrt(max(var_corr, 0.0)))},
            "dyadic": {"ratio_to_series": ratio, "SE_jack_scaled": float(se * ratio), "t": float(d / (se * ratio)) if ratio > 0 else None,
                       "p_t14": float(2 * stats.t.sf(abs(d / (se * ratio)), G - 1)) if ratio > 0 else None, "meat_not_positive": bool(dy <= 0),
                       "cross_term_share_of_series_meat": float((dy - own) / own),
                       "t_never_narrower": float(t_cons), "p_t14_never_narrower": float(2 * stats.t.sf(abs(t_cons), G - 1))},
            "dependence_test": dependence_test(u, M, loo_ratio_diff(S1, n1, S2, n2, M)),
            "deletion_calibration": cal}


# ------------------------------------------------------------------------------------------------ part: core
def part_core():
    t0 = time.time()
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench()
    joint = pd.read_parquet(T / "joint_series.parquet", columns=["game_id", "timestamp_utc", "market_p"])
    uni = pd.read_parquet(T / "market_universe.parquet")[["game_id", "elo_diff"]]
    y = ip["home_wins_final"].to_numpy(float); bm = (ip["market_p"].to_numpy(float) - y) ** 2; ser = ip["series"].to_numpy()
    P = {k: (ip["model_p"].to_numpy(float) if k == "v1" else bench.predict(k, ip)) for k in K4}
    first = ip.groupby("game_id")["timestamp"].min()
    pre = joint[joint["timestamp_utc"] < joint["game_id"].map(first)].sort_values("timestamp_utc").groupby("game_id")["market_p"].last()
    P["elo"] = bench.predict("elo", ip); P["premkt"] = ip["game_id"].map(pre).to_numpy(float)
    labs = sorted(set(ser)); teams, M = incidence(labs)
    deg = dict(zip(teams, M.sum(axis=1).astype(int).tolist()))
    out = {"tree": "data/w5_v15", "B": V.B,
           "structure": {"series": labs, "teams": teams, "series_per_team": deg, "finalists": sorted(set(teams_of("nyk-sas"))),
                         "series_with_a_finalist": int(sum(("nyk" in s) or ("sas" in s) for s in labs)),
                         "pairs_of_series_sharing_a_team": int(sum(d * (d - 1) // 2 for d in deg.values())), "pairs_of_series": 105,
                         "is_tree": "16 teams, 15 series, connected: the bracket is a spanning tree, so no partition of series by team exists"},
           "detections": {}, "reference": {}}
    D = out["detections"]

    # ---- per-tick paired model differences (v16_extra paired_models.tick)
    E = json.loads((T / "v16_extra.json").read_text())["paired_models"]["tick"]
    for a_, b_ in (("v1", "stern2"), ("v2", "stern2"), ("stern", "stern2"), ("v1", "stern")):
        key = f"{a_}_minus_{b_}"
        r = team_test(mean_item((P[a_] - y) ** 2 - (P[b_] - y) ** 2, ser), paper={"effect": E[key]["effect"], "p_rad": E[key]["p_rad"]},
                      note="per-tick Brier difference, same ticks (Table 4)")
        assert abs(r["full"]["effect"] - E[key]["effect"]) < 1e-12 and abs(r["full"]["p_rad"] - E[key]["p_rad"]) < 3e-4, key
        D[f"paired_{key}"] = r
    print(f"paired done {time.time() - t0:.0f}s", flush=True)

    # ---- the two pre-game forecasts and the null headline (v15_infer ladder / h1)
    L = json.loads((T / "v15_infer.json").read_text())
    for k, lab in (("elo", "pregame_elo_minus_market"), ("premkt", "pregame_price_minus_market"), ("v1", "v1_minus_market_HEADLINE_NULL")):
        ref = L["ladder"][k]
        r = team_test(mean_item((P[k] - y) ** 2 - bm, ser), paper={"effect": ref["effect"], "p_rad": ref["p_rad"]}, note=ref["label"] + " minus market, per tick (Table 3)")
        assert abs(r["full"]["effect"] - ref["effect"]) < 1e-12 and abs(r["full"]["p_rad"] - ref["p_rad"]) < 3e-4, k
        (out["reference"] if k == "v1" else D)[lab] = r
    print(f"ladder done {time.time() - t0:.0f}s", flush=True)

    # ---- H3, pre-specified contrast and its field-goal variant (v15_h3 contrasts)
    import _v15_h3 as H3
    per, _, _ = H3.table(V.MAIN)
    d1 = per.drop_duplicates(["game_id", "event_ts"]).reset_index(drop=True)
    Hj = json.loads((T / "v15_h3.json").read_text())["contrasts"]
    for key, col, name in (("b", "half_life_b", "hi_vs_other"), ("a", "half_life_a", "hi_vs_other"), ("b", "half_life_b", "hi_vs_other_fg")):
        _, fa, fb, lab = next(c for c in H3.CONTRASTS if c[0] == name)
        d = d1[d1[col].notna()]; A, Bg = d[fa(d)], d[fb(d)]
        r = team_test(two_item(A[col], A["series"], Bg[col], Bg["series"]), paper={"effect": Hj[key][name]["effect"], "p_rad": Hj[key][name]["p_rad"]},
                      note=f"H3 definition {key.upper()}: mean half-life, {lab}")
        assert abs(r["full"]["effect"] - Hj[key][name]["effect"]) < 1e-9 and abs(r["full"]["p_rad"] - Hj[key][name]["p_rad"]) < 3e-4, (key, name)
        D[f"h3_def{key.upper()}_{name}"] = r
    print(f"h3 contrasts done {time.time() - t0:.0f}s", flush=True)

    # ---- H3 with the target moved (v16_extra.h3_blocks): capture the two_group inputs, rebuild per team
    import _v16_extra as X
    cap, orig = {}, V.two_group

    def wrap(av, acl, bv, bcl):
        fr = sys._getframe(1)
        if fr.f_code.co_name == "h3_blocks":
            Lc = fr.f_locals
            cap[(int(Lc["H"]), Lc["name"])] = (np.asarray(av, float).copy(), np.asarray(acl).copy(), np.asarray(bv, float).copy(), np.asarray(bcl).copy())
        return orig(av, acl, bv, bcl)
    V.two_group = wrap
    try:
        h3b = X.h3_blocks(ip, joint, V.events(), g2s)
    finally:
        V.two_group = orig
    Eh = json.loads((T / "v16_extra.json").read_text())["h3"]["target_horizon"]
    for H in (30, 60, 300):
        for name in ("three_vs_two", "hi_vs_other_fg"):
            ref = Eh[str(H)][name]
            assert abs(h3b["target_horizon"][str(H)][name]["effect"] - ref["effect"]) < 1e-9
            r = team_test(two_item(*cap[(H, name)]), paper={"effect": ref["effect"], "p_rad": ref["p_rad"]},
                          note=f"H3 half-life with the target the price {H} s after the event, field goals, {name}")
            assert abs(r["full"]["effect"] - ref["effect"]) < 1e-9 and abs(r["full"]["p_rad"] - ref["p_rad"]) < 3e-4, (H, name)
            D[f"h3_target{H}s_{name}"] = r
    print(f"h3 targets done {time.time() - t0:.0f}s", flush=True)

    # ---- 2:00 left (v15_horizons): one observation per game
    hw = ip.groupby("game_id")["home_wins_final"].first()
    Hz = json.loads((T / "v15_horizons.json").read_text())
    q = V.clock_marks(pbp, [120])
    for lag, src in ((0, Hz["horizons"]["120"]), (10, Hz["in_play_price_10s_later"]["120"])):
        x = V.price_at(joint, q.assign(t=q["t"] + lag)).merge(uni, on="game_id", how="left")
        x["series"] = x["game_id"].map(g2s); yy = x["game_id"].map(hw).astype(float).to_numpy(); pm = x["market_p"].to_numpy()
        for k in (("v1", "stern2") if lag == 0 else ("v1",)):
            ref = src[k]["dm"]
            r = team_test(mean_item((bench.predict(k, x) - yy) ** 2 - (pm - yy) ** 2, x["series"].to_numpy()), paper={"effect": ref["effect"], "p_rad": ref["p_rad"]},
                          note=f"{k} minus market when the game clock passes 2:00 of the fourth quarter" + (", price read 10 s later" if lag else ""))
            assert abs(r["full"]["effect"] - ref["effect"]) < 1e-12 and abs(r["full"]["p_rad"] - ref["p_rad"]) < 3e-4, (lag, k)
            D[f"horizon_2min_{k}_minus_market" + ("_price10s_later" if lag else "")] = r
    print(f"horizons done {time.time() - t0:.0f}s", flush=True)

    # ---- the within-game weighting step (v16_extra weighting.paired, game_equal minus game_clock)
    grid = V.clock_marks(pbp, np.arange(2870, 0, -10)).merge(uni, on="game_id", how="left")
    grid["series"] = grid["game_id"].map(g2s); grid["y"] = grid["game_id"].map(hw).astype(float)
    g0 = V.price_at(joint, grid); yg = g0["y"].to_numpy(); bmg = (g0["market_p"].to_numpy() - yg) ** 2; serg = g0["series"].to_numpy()
    game_ser = ip.groupby("game_id")["series"].first()
    W = json.loads((T / "v16_extra.json").read_text())["weighting"]["paired"]
    for k in ("v1", "stern2"):
        a = (P[k] - y) ** 2 - bm
        gm = pd.DataFrame({"a": a, "g": ip["game_id"].to_numpy()}).groupby("g")["a"].mean()
        S1, n1, l1 = V.csums(gm.to_numpy(), game_ser.reindex(gm.index).to_numpy())
        S2, n2, l2 = V.csums((bench.predict(k, grid) - yg) ** 2 - bmg, serg)
        assert list(l1) == list(l2)
        ref = W[k]["game_equal_minus_game_clock"]
        r = ratio_diff_test(S1, n1, S2, n2, list(l1), paper={"diff": ref["diff"], "p_t14": ref["p_t14"]},
                            note=f"{k}: games weighted equally at trade ticks minus every 10 s of game clock (the within-game weighting step)")
        assert abs(r["full"]["diff"] - ref["diff"]) < 1e-12 and abs(r["full"]["SE_jack"] - ref["SE_jack"]) < 1e-12, k
        D[f"weighting_within_game_step_{k}"] = r
    print(f"weighting done {time.time() - t0:.0f}s", flush=True)
    out["runtime_core_s"] = round(time.time() - t0, 1)
    return out


# ------------------------------------------------------------------------------------------------ part: h4
def part_h4():
    t0 = time.time()
    ip, pg, pbp, g2s = V.load()
    bench = V.Bench()
    import _v16_extra as X
    cap, orig = {}, V.infer

    def wrap(a, cid, *args, **kw):
        fr = sys._getframe(1)
        if fr.f_code.co_name == "h4_blocks":
            Lc = fr.f_locals
            cap.setdefault((Lc["ref"], int(Lc["lg"]), bool(Lc["shift"]), Lc["tag"], Lc["name"]), []).append((np.asarray(a, float).copy(), np.asarray(cid).copy()))
        return orig(a, cid, *args, **kw)
    V.infer = wrap
    try:
        h4 = X.h4_blocks(ip, V.events(), bench, g2s)
    finally:
        V.infer = orig
    print(f"h4_blocks rerun {time.time() - t0:.0f}s", flush=True)
    E = json.loads((T / "v16_extra.json").read_text())["h4"]
    variant = lambda lg, sh: ("events_5s_late" if lg else "as_specified") + ("_next_trade_entry" if sh else "")
    for ref in E:
        for key in E[ref]:
            for c, x in E[ref][key]["cells"].items():
                y_ = h4[ref][key]["cells"][c]
                assert y_["n_trades"] == x["n_trades"] and abs(y_["hit_p"] - x["hit_p"]) < 3e-4 and y_["criterion_with_inference"] == x["criterion_with_inference"], (ref, key, c)
    res = {"note": "trade sets, the 90th-percentile thresholds and the fair hit rates are those of the full sample; leaving a team out removes its series' trades",
           "hit_minus_fair_v1": {}, "criterion_with_inference_closed_form": {}}
    crit = stats.t.ppf(0.975, 14)
    for (ref, lg, sh, tag, name), calls in cap.items():
        cell = f"{tag}_{name}"; key = variant(lg, sh); x = E[ref][key]["cells"][cell]
        if ref == "v1" and not lg and not sh and x["hit_minus_fair"]["p_rad"] < 0.05:
            a, cl = calls[2]
            r = team_test(mean_item(a, cl), paper={"effect": x["hit_minus_fair"]["effect"], "p_rad": x["hit_minus_fair"]["p_rad"]},
                          note=f"H4, v1 reference, {cell}: hit rate minus the fair hit rate for the same entry price, quarter and hold")
            assert abs(r["full"]["p_rad"] - x["hit_minus_fair"]["p_rad"]) < 3e-4
            res["hit_minus_fair_v1"][cell] = r
        if ref == "stern2" and x["criterion_with_inference"]:
            (ah, cl), (an, cl2) = calls[0], calls[1]
            assert (cl == cl2).all()
            codes, uniq = pd.factorize(cl)
            hit, net = team_test(mean_item(ah, cl)), team_test(mean_item(an, cl))
            rows = []
            for t in sorted({tt for s in uniq for tt in teams_of(s)}):
                keep = ~np.array([t in teams_of(s) for s in uniq])[codes]
                h_, n_ = V.infer(ah[keep], cl[keep]), V.infer(an[keep], cl[keep])
                rows.append({"team": t, "G": h_["G"], "hit_minus_half": h_["effect"], "hit_p": h_["p_rad"], "net_pnl": n_["effect"], "net_ci_wcb": n_["ci_wcb"],
                             "meets": bool(h_["effect"] > 0 and h_["p_rad"] < 0.05 and n_["ci_wcb"][0] > 0)})
            res["criterion_with_inference_closed_form"][f"{key}/{cell}"] = {
                "paper": {"hit_rate": x["hit_rate"], "hit_p": x["hit_p"], "net_ci": x["net_ci"]},
                "leave_one_team_out": {"rows": rows, "teams_failing": [r["team"] for r in rows if not r["meets"]], "hit_p_max": max(r["hit_p"] for r in rows),
                                       "net_ci_low_min": min(r["net_ci_wcb"][0] for r in rows)},
                "hit_dyadic_t": hit["dyadic"]["t"], "net_dyadic_t": net["dyadic"]["t"], "hit_dyadic_ratio": hit["dyadic"]["ratio_to_series"], "net_dyadic_ratio": net["dyadic"]["ratio_to_series"],
                "hit_dyadic_t_never_narrower": hit["dyadic"]["t_never_narrower"], "net_dyadic_t_never_narrower": net["dyadic"]["t_never_narrower"],
                "meets_with_dyadic_t14": bool(hit["full"]["effect"] > 0 and hit["dyadic"]["t_never_narrower"] > crit and net["dyadic"]["t_never_narrower"] > crit),
                "hit_random_deletions_by_size": {k: v["share_changing_verdict"] for k, v in hit["deletion_calibration"].items() if k != "leave_one_series_out"},
                "hit_team_jackknife_t_naive": hit["team_jackknife"]["t_naive"], "net_team_jackknife_t_naive": net["team_jackknife"]["t_naive"]}
    res["closed_form_cells_meeting_per_variant"] = {k: sum(1 for c in res["criterion_with_inference_closed_form"] if c.startswith(k + "/")) for k in E["stern2"]}
    res["runtime_h4_s"] = round(time.time() - t0, 1)
    return res


# ------------------------------------------------------------------------------------------------ verdict and summary
def summary_row(k, r):
    lo, cal, dy = r["leave_one_team_out"], r["deletion_calibration"], r["dyadic"]
    tick = "p_rad_max" in lo
    worst = lo["p_rad_max_without"] if tick else lo["p_max_without"]
    kk = str(r["structure_k"][worst]) if "structure_k" in r else None
    loses = lo["teams_not_rejecting_5pct_rad"] if tick else lo["teams_not_rejecting_5pct"]
    by_k = {kx: {"share_of_all_deletions_changing_verdict": v["share_changing_verdict"], "teams_changing_verdict": v["team_deletions_changing_verdict"]}
            for kx, v in cal.items() if kx != "leave_one_series_out"}
    return {"detection": k, "effect": r["full"]["effect"] if tick else r["full"]["diff"], "p": r["full"]["p_rad"] if tick else r["full"]["p_t14"],
            "loto_effect": [lo["effect_min"], lo["effect_max"]], "loto_p_max": lo["p_rad_max"] if tick else lo["p_max"], "loto_p_max_without": worst,
            "teams_whose_removal_loses_5pct": loses, "teams_whose_removal_loses_5pct_webb": lo.get("teams_not_rejecting_5pct_webb"),
            "SE_series": r["full"]["SE"] if tick else r["full"]["SE_jack"], "SE_series_kind": "CR1" if tick else "series jackknife",
            "team_jackknife_SE_naive": r["team_jackknife"]["SE_naive"], "team_jackknife_t_naive": r["team_jackknife"]["t_naive"], "team_jackknife_p_t14_naive": r["team_jackknife"]["p_t14_naive"],
            "dyadic_ratio": dy["ratio_to_series"], "dyadic_t": dy["t"], "dyadic_p_t14": dy["p_t14"], "dyadic_p_t14_never_narrower": dy["p_t14_never_narrower"],
            "team_dependence_C": r["dependence_test"]["C_obs"], "team_dependence_p_one_sided": r["dependence_test"]["p_one_sided_positive_dependence"],
            "naive_jk_ratio_obs": r["dependence_test"]["naive_team_jk_over_series_jk_obs"], "naive_jk_ratio_null_median": r["dependence_test"]["naive_team_jk_over_series_jk_null_median"],
            "naive_jk_ratio_p": r["dependence_test"]["p_naive_ratio_ge_obs"],
            "loso_p_max": cal["leave_one_series_out"]["p_max"], "loso_p_max_without": cal["leave_one_series_out"]["p_max_without"],
            "series_whose_removal_loses_5pct": cal["leave_one_series_out"]["series_changing_verdict"], "random_deletions_by_size": by_k}


def verdict(o):
    D = o["detections"]
    deg = o["structure"]["series_per_team"]
    for r in D.values():
        r["structure_k"] = deg
    rows = [summary_row(k, r) for k, r in D.items()]
    for r in D.values():
        r.pop("structure_k", None)
    o["summary_rows"] = rows
    o["detections_losing_5pct_under_some_team_leave_out"] = [r["detection"] for r in rows if r["teams_whose_removal_loses_5pct"]]
    o["detections_losing_5pct_under_some_series_leave_out"] = [r["detection"] for r in rows if r["series_whose_removal_loses_5pct"]]
    o["detections_with_dyadic_p_ge_05_never_narrower"] = [r["detection"] for r in rows if r["dyadic_p_t14_never_narrower"] >= 0.05]
    o["detections_with_naive_team_jackknife_p_ge_05"] = [r["detection"] for r in rows if r["team_jackknife_p_t14_naive"] >= 0.05]


def report(o):
    f = lambda x, fmt: (format(x, fmt) if isinstance(x, (int, float)) and x == x else "  n/a")
    print(f"\n{'detection':40s} {'effect':>9s} {'P':>6s} | {'LOTO effect range':>21s} {'Pmax':>6s} {'w/o':>4s} | {'LOSO Pmax':>9s} | {'t_jk':>6s} | {'dy/s':>5s} {'P_dy':>6s} | random-deletion share losing k=1/2/3/4")
    for r in o["summary_rows"]:
        rk = r["random_deletions_by_size"]
        print(f"{r['detection'][:40]:40s} {r['effect']:+9.5f} {r['p']:6.4f} | [{r['loto_effect'][0]:+9.5f},{r['loto_effect'][1]:+9.5f}] {r['loto_p_max']:6.4f} {r['loto_p_max_without']:>4s} | "
              f"{r['loso_p_max']:6.4f} {r['loso_p_max_without'][:7]:>7s} | {r['team_jackknife_t_naive']:+6.2f} | {r['dyadic_ratio']:5.2f} {r['dyadic_p_t14_never_narrower']:6.4f} | "
              + "/".join(f"{rk[k]['share_of_all_deletions_changing_verdict']:.2f}" for k in sorted(rk))
              + f" | dep C {r['team_dependence_C']:+.2f} P {r['team_dependence_p_one_sided']:.2f}; jk ratio {r['naive_jk_ratio_obs']:.2f} (null {r['naive_jk_ratio_null_median']:.2f}, P {r['naive_jk_ratio_p']:.2f})"
              + (f"  team-loses: {r['teams_whose_removal_loses_5pct']}" if r["teams_whose_removal_loses_5pct"] else ""))
    h = o["reference"].get("v1_minus_market_HEADLINE_NULL")
    if h:
        lo = h["leave_one_team_out"]
        print(f"headline null v1-market {h['full']['effect']:+.5f} P {h['full']['p_rad']:.4f}: LOTO [{lo['effect_min']:+.4f} w/o {lo['effect_min_without']}, {lo['effect_max']:+.4f} w/o {lo['effect_max_without']}], "
              f"P {lo['p_rad_min']:.2f}-{lo['p_rad_max']:.2f}, gains significance: {lo['any_leave_out_gains_5pct_rad']}; dyadic ratio {h['dyadic']['ratio_to_series']:.2f}")
    if "h4" in o:
        for c, r in o["h4"]["hit_minus_fair_v1"].items():
            lo, dy = r["leave_one_team_out"], r["dyadic"]
            print(f"H4 v1 hit-fair {c:22s} {r['full']['effect']:+.3f} P {r['full']['p_rad']:.4f} | LOTO Pmax {lo['p_rad_max']:.4f} w/o {lo['p_rad_max_without']} lose {lo['teams_not_rejecting_5pct_rad']} | dyad ratio {dy['ratio_to_series']:.2f} P {dy['p_t14_never_narrower']:.4f}")
        for c, r in o["h4"]["criterion_with_inference_closed_form"].items():
            lo = r["leave_one_team_out"]
            print(f"H4 closed-form {c:42s} fail w/o {lo['teams_failing']} | hit P max {lo['hit_p_max']:.4f}, net CI low min {lo['net_ci_low_min']:+.4f} | dyad t hit {f(r['hit_dyadic_t'], '+.2f')} net {f(r['net_dyadic_t'], '+.2f')} meets {r['meets_with_dyadic_t14']}")
    print("detections losing 5% under some team leave-out:", o.get("detections_losing_5pct_under_some_team_leave_out"))
    print("detections losing 5% under some single-series leave-out:", o.get("detections_losing_5pct_under_some_series_leave_out"))
    print("detections with dyadic P >= .05 (SE never narrower than series):", o.get("detections_with_dyadic_p_ge_05_never_narrower"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--part", choices=("core", "h4", "report"), default="core"); a = ap.parse_args()
    o = json.loads(OUT.read_text()) if OUT.exists() else {}
    if a.part == "core":
        o.update(part_core())
    elif a.part == "h4":
        o["h4"] = part_h4()
    if "detections" in o:
        verdict(o)
    OUT.write_text(json.dumps(o, indent=1, default=js))
    report(o)
    print("wrote", OUT)
