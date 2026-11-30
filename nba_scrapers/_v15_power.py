# -*- coding: utf-8 -*-
"""Size and power of the series-level wild cluster bootstrap-t under designs that do NOT share its
sign-flip assumption (v1.5; the reply to "the power simulation is circular").

The v1.4 simulation kept the fifteen observed series residual sums and re-signed them at random. That is
the test's own null distribution, so its size was right by construction and its power was conditional on
the residual magnitudes that happened to be observed. Two independent checks replace it as evidence:

  Part 1  a data-generating process fitted to the 85 games
          y*_g = delta + u_s + e_g   in the real structure (15 series with their actual numbers of games)
          (e_g, n_g) pairs are resampled with replacement from the observed games, so the dependence between
          a game's tick count and its residual is kept and nothing is symmetric by construction; residuals
          are centred with tick weights, so the tick-weighted null holds exactly at delta = 0; u_s is a series
          effect. The statistic is the tick-weighted mean, the test the series-level wild cluster bootstrap-t
          (null imposed, Rademacher, alpha .05).
            i        series effect N(0, sigma_u^2), sigma_u^2 from a one-way ANOVA of the game means   [main]
            ii       no series effect: games independent, residuals are total deviations
            iii      stress case: the residuals of (i) replaced rank for rank by lognormal(0,1) quantiles,
                     series effects from a centred lognormal(0,1); iii_neg is its mirror image
            iv       as (i) with the series effect scaled up until the typical simulated series-level standard
                     error equals the observed one
          Each design is also tested at its OWN minimum detectable effect (the multiplier times its median
          simulated standard error), which is the direct check of the 80% the formula promises. Plus the size
          of the GAME-level test (85 clusters) under (i), (ii) and (iv), and the v1.4 conditional sign-flip
          design re-run on this tree for comparison.

  Part 2  the playoffs of 2021-2025 (no market data): the event-weighted Brier difference between v1 and the
          complete closed form, v1 minus stern2, in 75 real series (an event is a row of the training panel,
          one game state at each scoring event). Fifteen series are drawn with replacement
          10,000 times; in each draw the test is run for H0: mean = 0 (power at the pooled difference) and for
          H0: mean = pooled difference (size, with nothing symmetric by construction), and against nulls
          shifted by multiples of the median minimum detectable effect (an empirical power curve).

Usage (repo root):
  <venv python> nba_scrapers/_v15_power.py [--tree data/w5_v15] [--reps 10000] [--nb 999]
Writes <tree>/v15_power.json and nothing else.
"""
import argparse, json, sys, time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v15_lib as V

ALPHA = 0.05
SEED = 20261123
# first play-in date of each postseason: everything from here on is play-in or playoffs
PLAYIN_START = {"2020-21": "2021-05-18", "2021-22": "2022-04-12", "2022-23": "2023-04-11", "2023-24": "2024-04-16", "2024-25": "2025-04-15"}
TRAINING_SEASONS = ("2020-21", "2021-22", "2022-23", "2023-24")


def analytic(delta, se, G):
    """Power of a two-sided t test at level ALPHA for a true effect delta and a standard error se (the t
    approximation behind the minimum detectable effect)."""
    nu = G - 1
    tc = stats.t.ppf(1 - ALPHA / 2, nu)
    return float(1 - stats.t.cdf(tc - delta / se, nu) + stats.t.cdf(-tc - delta / se, nu))


def wcb_p(S, nsz, nulls, w):
    """Wild cluster bootstrap-t P values, null imposed, for r simulated samples at once.
    S, nsz: r x G cluster sums and sizes; nulls: null values for the mean; w: r x nb x G weights in {-1, +1}.
    Returns P (len(nulls) x r), the estimates (r) and the CR0 standard errors (r).
    With +-1 weights the bootstrap residual sum of squares needs only two weighted sums per draw."""
    N = nsz.sum(axis=1)
    m = S.sum(axis=1) / N
    se0 = np.sqrt(((S - m[:, None] * nsz) ** 2).sum(axis=1)) / N
    Q = (nsz ** 2).sum(axis=1)
    out = np.empty((len(nulls), len(m)))
    with np.errstate(divide="ignore", invalid="ignore"):
        for k, b0 in enumerate(nulls):
            R = S - nsz * b0                                              # restricted residual sums
            mb = np.einsum("rbg,rg->rb", w, R) / N[:, None]
            cross = np.einsum("rbg,rg->rb", w, R * nsz)
            sb = np.sqrt(np.maximum((R ** 2).sum(axis=1)[:, None] - 2 * mb * cross + mb ** 2 * Q[:, None], 0)) / N[:, None]
            tb = np.abs(mb) / sb
            t_obs = np.abs(m - b0) / se0
            out[k] = (1 + (tb >= t_obs[:, None]).sum(axis=1)) / (w.shape[1] + 1)
    return out, m, se0


def weights(rng, r, nb, G):
    return rng.integers(0, 2, size=(r, nb, G)).astype(np.float64) * 2 - 1


def mcse(p, reps):
    return float(np.sqrt(max(p * (1 - p), 1e-12) / reps))


def rows_from(rej, deltas, labels, reps, G, se_obs, mde, se_sim=None, sd_est=None):
    rows = []
    for d, lab, k in zip(deltas, labels, rej):
        p = k / reps
        row = {"delta": float(d), "label": lab, "delta_over_mde": float(d / mde), "power": p, "mc_se": mcse(p, reps),
               "analytic_obs_se": analytic(d, se_obs, G)}
        if se_sim is not None:
            row["analytic_sim_se"] = analytic(d, se_sim, G)
        if sd_est is not None:
            row["analytic_true_sd"] = analytic(d, sd_est, G)
        rows.append(row)
    return rows


# ------------------------------------------------------------------------------------------------ Part 1
def anova(v, grp):
    """One-way random-effects ANOVA (method of moments, unbalanced groups)."""
    d = pd.DataFrame({"v": v, "g": grp})
    k, N = d["g"].nunique(), len(d)
    m = d.groupby("g")["v"].agg(["mean", "size"])
    msb = float((m["size"] * (m["mean"] - d["v"].mean()) ** 2).sum() / (k - 1))
    msw = float(((d["v"] - d["g"].map(m["mean"])) ** 2).sum() / (N - k))
    n0 = float((N - (m["size"] ** 2).sum() / N) / (k - 1))
    su2 = max(0.0, (msb - msw) / n0)
    return {"method": "one-way random-effects ANOVA of the unweighted game means, method of moments (unbalanced n0)",
            "games": int(N), "series": int(k), "MSB": msb, "MSW": msw, "n0": n0, "F": msb / msw, "F_p": float(1 - stats.f.cdf(msb / msw, k - 1, N - k)),
            "sigma_u2": su2, "sigma_e2": msw, "sigma_u": su2 ** 0.5, "sigma_e": msw ** 0.5, "icc_game_means": su2 / (su2 + msw),
            "truncated_at_zero": bool(msb <= msw)}


def describe_pop(e, n):
    return {"sd": float(e.std()), "skewness": float(stats.skew(e)), "excess_kurtosis": float(stats.kurtosis(e)), "min": float(e.min()), "max": float(e.max()),
            "tick_weighted_mean": float((n * e).sum() / n.sum()), "unweighted_mean": float(e.mean()),
            "pearson_n_e": float(np.corrcoef(n, e)[0, 1]), "spearman_n_abs_e": float(stats.spearmanr(n, np.abs(e))[0])}


BLOCK = 250                                                               # replicates per data block; the block index seeds the draws


def draw_block(e, n, slot_series, sigma_u, u_kind, lo, r):
    """r simulated postseasons: game values at delta = 0 and tick counts, r x 85. The draws depend only on the
    block, so every variant, pass and cluster level sees the same resampled games and the same series-effect normals."""
    Gs = int(slot_series.max()) + 1
    rd = np.random.default_rng([SEED, 1, lo])
    idx = rd.integers(0, len(slot_series), size=(r, len(slot_series)))
    z = rd.standard_normal((r, Gs))
    if u_kind == "normal":
        u = sigma_u * z
    else:                                                                 # centred, unit-variance lognormal(0,1); the sign is the direction of the skew
        u = sigma_u * (1.0 if u_kind == "lognormal" else -1.0) * (np.exp(z) - np.exp(0.5)) / np.sqrt((np.e - 1) * np.e)
    return e[idx] + u[:, slot_series], n[idx]


def cluster_sums(yy, nn, slot_series, cluster):
    if cluster == "game":
        return nn * yy, nn
    onehot = np.zeros((len(slot_series), int(slot_series.max()) + 1)); onehot[np.arange(len(slot_series)), slot_series] = 1.0
    return (nn * yy) @ onehot, nn @ onehot


def se_pass(e, n, slot_series, sigma_u, u_kind, reps, cluster="series"):
    """Estimates and CR1 standard errors of every replicate, without the bootstrap (they do not depend on delta)."""
    est, se = [], []
    for lo in range(0, reps, BLOCK):
        S0, nsz = cluster_sums(*draw_block(e, n, slot_series, sigma_u, u_kind, lo, min(BLOCK, reps - lo)), slot_series, cluster)
        N = nsz.sum(axis=1); m = S0.sum(axis=1) / N; G = S0.shape[1]
        est.append(m); se.append(np.sqrt(((S0 - m[:, None] * nsz) ** 2).sum(axis=1)) / N * np.sqrt(G / (G - 1)))
    return np.concatenate(est), np.concatenate(se)


def simulate_dgp(e, n, slot_series, sigma_u, u_kind, deltas, reps, nb, tag, cluster="series", sub=250):
    """y*_g = delta + u_s + e_g with (e_g, n_g) pairs resampled into the real series structure."""
    rej, est, se, G = np.zeros(len(deltas), int), [], [], None
    for lo in range(0, reps, BLOCK):
        yy, nn = draw_block(e, n, slot_series, sigma_u, u_kind, lo, min(BLOCK, reps - lo))
        S0, nsz = cluster_sums(yy, nn, slot_series, cluster)
        G = S0.shape[1]
        for a in range(0, len(S0), sub):                                  # the bootstrap in smaller pieces when there are 85 clusters
            sl = slice(a, a + sub)
            w = weights(np.random.default_rng([SEED, 2, lo, G, a]), len(S0[sl]), nb, G)
            p, m, se0 = wcb_p(S0[sl], nsz[sl], [-d for d in deltas], w)                 # H0: mean = 0 when the truth is delta
            rej += (p < ALPHA).sum(axis=1)
            est.append(m); se.append(se0 * np.sqrt(G / (G - 1)))
    est, se = np.concatenate(est), np.concatenate(se)
    print(f"  {tag:34s} [{cluster:6s}] size {rej[0] / reps:.4f}  SE median {np.median(se):.5f}  sd(est) {est.std():.5f}  power by delta {np.round(rej / reps, 3).tolist()}", flush=True)
    return rej, est, se, G


def part1(tree, reps, nb):
    ip, _pg, _pbp, _g2s = V.load(tree)
    y = ip["home_wins_final"].to_numpy(float)
    ip["a"] = (ip["model_p"].to_numpy() - y) ** 2 - (ip["market_p"].to_numpy() - y) ** 2
    obs = V.infer(ip["a"].to_numpy(), ip["series"].to_numpy(), label="H1 v1 series")
    obs_g = V.infer(ip["a"].to_numpy(), ip["game_id"].to_numpy(), label="H1 v1 game")
    g = ip.groupby("game_id", sort=True).agg(n=("a", "size"), a=("a", "mean"), series=("series", "first")).reset_index()
    codes, names = pd.factorize(g["series"], sort=True)
    n, a = g["n"].to_numpy(float), g["a"].to_numpy(float)
    vc = anova(a, g["series"].to_numpy())
    vc["series_cr1_se_over_game_cr1_se_squared"] = float((obs["SE"] / obs_g["SE"]) ** 2)

    # ---- residual populations (each centred with tick weights: the tick-weighted null is exact at delta = 0)
    tw_centre = lambda e: e - (n * e).sum() / n.sum()
    m_s = pd.Series(a).groupby(codes).transform("size").to_numpy(float)
    e_i = tw_centre((a - pd.Series(a).groupby(codes).transform("mean").to_numpy()) * np.sqrt(m_s / (m_s - 1)))      # within-series residuals, inflated to their sampling scale
    e_ii = tw_centre(a.copy())                                                                                       # total deviations
    q = np.exp(stats.norm.ppf((stats.rankdata(e_i, method="ordinal") - 0.5) / len(e_i)))                            # rank for rank: lognormal(0,1) quantiles
    e_iii = tw_centre((q - q.mean()) / q.std() * e_i.std())
    e_iii_neg = tw_centre(-e_iii)
    for e in (e_i, e_ii, e_iii, e_iii_neg):
        assert abs((n * e).sum() / n.sum()) < 1e-15

    se_obs, mde, eff = obs["SE"], obs["MDE80"], obs["effect"]
    deltas = [0.0, eff, 0.005, 0.010, 0.016, mde, 0.040]
    labels = ["null", "observed", "0.005", "0.010", "0.016", "mde80", "0.040"]
    # (iv) the series effect scaled up until the typical simulated series-level SE equals the observed one
    med = lambda su: float(np.median(se_pass(e_i, n, codes, su, "normal", reps)[1]))
    lo_s, hi_s = 0.0, 0.2
    assert med(lo_s) < se_obs < med(hi_s)
    for _ in range(40):
        mid = 0.5 * (lo_s + hi_s)
        lo_s, hi_s = (mid, hi_s) if med(mid) < se_obs else (lo_s, mid)
    su_cal = 0.5 * (lo_s + hi_s)
    variants = (("i_series_plus_game", e_i, vc["sigma_u"], "normal",
                 "series effect N(0, sigma_u^2) + game residual; residuals are the within-series deviations of the game means times sqrt(m/(m-1)), resampled as (residual, tick count) pairs"),
                ("ii_games_independent", e_ii, 0.0, "normal",
                 "no series effect; residuals are the total deviations of the game means from their tick-weighted mean, resampled as (residual, tick count) pairs"),
                ("iii_skewed_heavy_tailed", e_iii, vc["sigma_u"], "lognormal",
                 "stress case: the residuals of (i) replaced rank for rank by the quantiles of a lognormal(0,1), rescaled to the SD of (i) and re-centred with tick weights "
                 "(the pairing with tick counts is kept); series effects from a centred unit-variance lognormal(0,1) scaled to sigma_u; long tail on the side of the tested effect"),
                ("iii_neg_mirror", e_iii_neg, vc["sigma_u"], "lognormal_neg",
                 "the mirror image of (iii): residuals and series effects with the long tail on the side opposite to the tested effect"),
                ("iv_series_effect_calibrated", e_i, su_cal, "normal",
                 "as (i), with the series effect scaled up until the median simulated series-level CR1 standard error equals the observed one"))
    out_var, pops, game_size, cmp_cols = {}, {}, {}, {}
    print("Part 1: DGP designs", flush=True)
    for key, e, su, uk, desc in variants:
        est0, se_all = se_pass(e, n, codes, su, uk, reps)
        mde_sim = float(V.mde_mult(15) * np.median(se_all))               # the design's own minimum detectable effect, from its typical SE
        rej, est, se, G = simulate_dgp(e, n, codes, su, uk, deltas + [mde_sim], reps, nb, key)
        assert np.allclose(se, se_all) and np.allclose(est, est0)
        pops[key] = describe_pop(e, n)
        rows = rows_from(rej, deltas + [mde_sim], labels + ["mde80_sim"], reps, G, se_obs, mde, float(np.median(se)), float(est.std()))
        out_var[key] = {"description": desc, "sigma_u": float(su), "icc_game_means": float(su ** 2 / (su ** 2 + vc["sigma_e2"])), "series_effect": uk,
                        "se_sim": {"mean": float(se.mean()), "median": float(np.median(se)), "p10": float(np.quantile(se, .1)), "p90": float(np.quantile(se, .9))},
                        "observed_se_percentile_in_sim": float((se < se_obs).mean()),
                        "mde_sim_median": mde_sim, "power_at_own_mde": rows[-1]["power"], "power_at_own_mde_mc_se": rows[-1]["mc_se"],
                        "sd_of_estimate": float(est.std()), "mean_estimate_at_null": float(est.mean()), "mean_se_over_sd_of_estimate": float(se.mean() / est.std()),
                        "rows": rows}
        cmp_cols[key] = [r["power"] for r in rows[:len(deltas)]]
        if key in ("i_series_plus_game", "ii_games_independent", "iv_series_effect_calibrated"):      # what clustering on the game costs with and without a series component
            rj, est_g, se_g, Gg = simulate_dgp(e, n, codes, su, uk, [0.0], reps, nb, key, cluster="game", sub=125)
            game_size[key] = {"size": rj[0] / reps, "mc_se": mcse(rj[0] / reps, reps), "clusters": int(Gg), "reps": reps, "B": nb, "sigma_u": float(su),
                              "se_sim_median": float(np.median(se_g)), "sd_of_estimate": float(est_g.std()), "mean_se_over_sd_of_estimate": float(se_g.mean() / est_g.std()),
                              "series_level_size_same_design": rej[0] / reps}

    # ---- the v1.4 design on this tree: observed series residual sums, re-signed
    S, nsz, _ = V.csums(ip["a"].to_numpy(), ip["series"].to_numpy())
    resid = S - nsz * (S.sum() / nsz.sum())
    G = len(S); rej = np.zeros(len(deltas), int)
    for lo in range(0, reps, 250):
        r = min(250, reps - lo)
        sg = np.random.default_rng([SEED, 3, lo]).integers(0, 2, size=(r, G)) * 2.0 - 1
        p, _, _ = wcb_p(sg * resid, np.tile(nsz, (r, 1)), [-d for d in deltas], weights(np.random.default_rng([SEED, 4, lo]), r, nb, G))
        rej += (p < ALPHA).sum(axis=1)
    signflip = {"design": "v1.4 design: the fifteen observed series residual sums re-signed at random at fixed series sizes (the test's own null distribution); kept for comparison only",
                "rows": rows_from(rej, deltas, labels, reps, G, se_obs, mde)}
    print(f"  {'conditional sign-flip (v1.4)':34s} [series] size {rej[0] / reps:.4f}  power by delta {np.round(rej / reps, 3).tolist()}", flush=True)

    table = [{"delta": float(d), "label": lab, "delta_over_mde": float(d / mde), "analytic": analytic(d, se_obs, G), "signflip": signflip["rows"][k]["power"],
              **{key: cmp_cols[key][k] for key in cmp_cols}} for k, (d, lab) in enumerate(zip(deltas, labels))]
    observed = {"effect": eff, "SE_cr1": se_obs, "SE_cr0": obs["SE_cr0"], "MDE80_cr1": mde, "G": obs["G"], "ticks": obs["n"], "games": int(len(g)),
                "game_level": {"SE_cr1": obs_g["SE"], "MDE80_cr1": obs_g["MDE80"], "G": obs_g["G"], "p_rad": obs_g["p_rad"]}, "p_rad": obs["p_rad"],
                "series_sizes_games": {str(s): int(k) for s, k in zip(names, np.bincount(codes))}}
    return {"observed": observed,
            "dgp": {"variance_components": vc, "residual_populations": pops, "variants": out_var,
                    "construction": "each replicate fills the 85 game slots of the 15 real series with (residual, tick count) pairs drawn with replacement from the 85 observed games, "
                                    "adds a series effect and delta, and tests H0: tick-weighted mean = 0 with the series-level wild cluster bootstrap-t (null imposed, Rademacher)"},
            "game_level_size": game_size, "signflip": signflip, "comparison_table": table}


# ------------------------------------------------------------------------------------------------ Part 2
def playoff_series():
    """Playoff games of 2021-2025 grouped into series. From the first play-in date on, a pair of teams that meets at
    least four times is a playoff series; a pair that meets once is a play-in game."""
    games, check = [], {}
    for season, start in PLAYIN_START.items():
        h = pd.read_parquet(V.ROOT / f"data/espn/historical_pbp_{season}.parquet", columns=["game_id", "season", "date", "home_team", "away_team", "home_wins_final"])
        h = h.drop_duplicates("game_id")
        w = h[h["date"] >= start].copy()
        w["pair"] = ["-".join(sorted(p)) for p in zip(w["home_team"], w["away_team"])]
        cnt = w.groupby("pair")["game_id"].transform("size")
        po = w[cnt >= 4].copy()
        po["winner"] = np.where(po["home_wins_final"], po["home_team"], po["away_team"])
        wins = po.groupby(["pair", "winner"]).size().unstack(fill_value=0)
        short = wins[wins.max(axis=1) < 4]                                 # series whose deciding game is not in the play-by-play record
        check[season] = {"games_from_first_play_in_date": int(len(w)), "series": int(po["pair"].nunique()), "playoff_games": int(len(po)),
                         "single_game_pairs_play_in": int((w.groupby("pair").size() == 1).sum()), "pairs_with_2_or_3_games": int(w.groupby("pair").size().between(2, 3).sum()),
                         "series_ending_at_four_wins": int((wins.max(axis=1) == 4).sum()),
                         "series_short_of_four_wins_in_record": {k: {t: int(v) for t, v in r.items() if v} for k, r in short.iterrows()},
                         "first_playoff_date": str(po["date"].min()), "last_playoff_date": str(po["date"].max())}
        assert check[season]["series"] == 15 and check[season]["pairs_with_2_or_3_games"] == 0 and check[season]["single_game_pairs_play_in"] == 6, (season, check[season])
        assert (wins.max(axis=1) <= 4).all() and (wins.sum(axis=1) <= 7).all() and (wins.min(axis=1) <= 3).all(), (season, wins)
        po["series"] = season + ":" + po["pair"]
        games.append(po[["game_id", "season", "series"]])
    g = pd.concat(games, ignore_index=True)
    g["game_id"] = g["game_id"].astype(str)
    return g, check


def part2(reps, nb):
    print("Part 2: historical playoffs", flush=True)
    g, check = playoff_series()
    bench = V.Bench()
    panel = bench.panel[bench.panel["game_id"].isin(set(g["game_id"]))].copy()
    missing = sorted(set(g["game_id"]) - set(panel["game_id"]))
    yv = panel["y"].to_numpy(float)
    p1, p2 = bench.predict("v1", panel), bench.predict("stern2", panel)
    panel["d"] = (p1 - yv) ** 2 - (p2 - yv) ** 2                       # v1 minus stern2: positive when the closed form is the more accurate
    panel = panel.merge(g, on="game_id", how="left")
    by = panel.groupby("series", sort=True).agg(S=("d", "sum"), n=("d", "size"), season=("season", "first"), games=("game_id", "nunique")).reset_index()
    S_all, n_all = by["S"].to_numpy(float), by["n"].to_numpy(float)
    delta = float(S_all.sum() / n_all.sum())
    K, G = len(by), 15
    brier = {"v1": float(((p1 - yv) ** 2).mean()), "stern2": float(((p2 - yv) ** 2).mean())}

    ks = [0.25, 0.5, 0.75, 1.0, 1.25, 1.5]
    pilot = np.random.default_rng([SEED, 5]).integers(0, K, size=(reps, G))                 # the same draws the simulation uses
    Sp, np_ = S_all[pilot], n_all[pilot]
    mp_ = Sp.sum(axis=1) / np_.sum(axis=1)
    se_all = np.sqrt(((Sp - mp_[:, None] * np_) ** 2).sum(axis=1)) / np_.sum(axis=1) * np.sqrt(G / (G - 1))
    se_med = float(np.median(se_all)); mde_med = float(V.mde_mult(G) * se_med)
    nulls = [0.0, delta] + [delta - k * mde_med for k in ks]                                # testing mean = delta - x is testing 0 when the truth is x
    rej = np.zeros(len(nulls), int)
    for lo in range(0, reps, 250):
        idx = pilot[lo:lo + 250]
        p, _, _ = wcb_p(S_all[idx], n_all[idx], nulls, weights(np.random.default_rng([SEED, 6, lo]), len(idx), nb, G))
        rej += (p < ALPHA).sum(axis=1)
    pw, sz = rej[0] / reps, rej[1] / reps
    print(f"  delta_hist {delta:+.6f}  SE median {se_med:.6f}  MDE median {mde_med:.6f}  delta/MDE {delta / mde_med:.2f}  power {pw:.4f}  size {sz:.4f}", flush=True)

    per = []
    for season, d in by.groupby("season", sort=True):
        r0 = V.infer_sums(d["S"].to_numpy(float), d["n"].to_numpy(float), label=season)
        r1 = V.infer_sums(d["S"].to_numpy(float), d["n"].to_numpy(float), null=delta, label=season)
        per.append({"season": season, "in_training_seasons": season in TRAINING_SEASONS, "series": int(len(d)), "games": int(d["games"].sum()), "events": int(d["n"].sum()),
                    "effect": r0["effect"], "SE_cr1": r0["SE"], "MDE80": r0["MDE80"], "effect_over_mde": r0["effect_over_mde"], "p_rad": r0["p_rad"], "p_webb": r0["p_webb"],
                    "ci_wcb": r0["ci_wcb"], "rejects_zero": bool(r0["p_rad"] < ALPHA), "p_rad_vs_pooled": r1["p_rad"], "rejects_pooled": bool(r1["p_rad"] < ALPHA)})
        print(f"  {season}: effect {r0['effect']:+.6f}  SE {r0['SE']:.6f}  p {r0['p_rad']:.4f}  p vs pooled {r1['p_rad']:.4f}", flush=True)
    return {"quantity": "event-weighted Brier difference, v1 minus the complete closed form (stern2); positive = closed form more accurate",
            "unit": "an 'event' is a row of the training panel: one game state at each scoring event of a game",
            "counts": {"postseasons": len(PLAYIN_START), "series": int(K), "games": int(by["games"].sum()), "events": int(n_all.sum()),
                       "playoff_games_missing_from_panel": len(missing), "by_postseason": check,
                       "series_short_of_four_wins_in_record": int(sum(len(c["series_short_of_four_wins_in_record"]) for c in check.values())),
                       "games_per_series": {"min": int(by["games"].min()), "median": float(by["games"].median()), "max": int(by["games"].max())},
                       "events_per_series": {"min": int(n_all.min()), "median": float(np.median(n_all)), "max": int(n_all.max())},
                       "effective_series_of_75": float(n_all.sum() ** 2 / (n_all ** 2).sum())},
            "brier_playoff_events": brier, "delta_hist": delta,
            "resampling": {"design": "15 of the 75 series drawn with replacement; series-level wild cluster bootstrap-t, null imposed, Rademacher", "reps": reps, "B": nb,
                           "mean_estimate": float(mp_.mean()), "sd_of_estimate": float(mp_.std()), "mean_se_over_sd_of_estimate": float(se_all.mean() / mp_.std())},
            "se_median": se_med, "se_mean": float(se_all.mean()), "se_p10_p90": [float(np.quantile(se_all, .1)), float(np.quantile(se_all, .9))],
            "mde_median": mde_med, "delta_over_mde": delta / mde_med,
            "power": {"rejection_rate_H0_zero": pw, "mc_se": mcse(pw, reps), "analytic_from_median_se": analytic(delta, se_med, G), "analytic_from_sd_of_estimate": analytic(delta, float(mp_.std()), G)},
            "size": {"rejection_rate_H0_pooled": sz, "mc_se": mcse(sz, reps), "nominal": ALPHA},
            "power_curve": [{"effect_over_median_mde": k, "effect": k * mde_med, "power": rej[2 + i] / reps, "mc_se": mcse(rej[2 + i] / reps, reps),
                             "analytic_from_median_se": analytic(k * mde_med, se_med, G)} for i, k in enumerate(ks)],
            "per_postseason": per,
            "per_postseason_summary": {"rejects_zero": int(sum(r["rejects_zero"] for r in per)), "rejects_pooled": int(sum(r["rejects_pooled"] for r in per)), "of": len(per)}}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v15")
    ap.add_argument("--reps", type=int, default=10000)
    ap.add_argument("--nb", type=int, default=999)
    ap.add_argument("--out", default=None, help="default <tree>/v15_power.json")
    a = ap.parse_args()
    t0 = time.time()
    res = {"tree": a.tree, "design": {"reps": a.reps, "B": a.nb, "alpha": ALPHA, "seed": SEED, "test": "series-level wild cluster bootstrap-t, null imposed, Rademacher weights",
                                      "standard_error_for_analytic_power": "CR1", "analytic": "two-sided t test with G-1 degrees of freedom, central-t shift approximation"}}
    res.update(part1(a.tree, a.reps, a.nb))
    res["historical"] = part2(a.reps, a.nb)
    res["notes"] = [
        "Part 1 resamples the 85 observed games, so it inherits their dispersion; it removes the sign-flip symmetry and the conditioning on observed series residual sums, not the dependence on this one postseason.",
        "Rows labelled mde80 use the observed minimum detectable effect (CR1); rows labelled mde80_sim use each design's own, the multiplier times its median simulated standard error. "
        "A design whose typical standard error is below the observed one has more than 80% power at the observed value for that reason alone; observed_se_percentile_in_sim says where the observed standard error sits.",
        "The historical play-by-play record lacks the deciding game of a few series (counts.series_short_of_four_wins_in_record); those series enter with the games that are in the record.",
        "In Part 1 every replicate has its own standard error; analytic_obs_se uses the observed CR1 standard error, analytic_sim_se the median simulated one, analytic_true_sd the standard deviation of the estimate across replicates.",
        "Variance components come from the unweighted game means; the test statistic is tick-weighted.",
        "Part 2: v1 and the closed-form model were fitted on four of the five seasons whose playoffs are used (2020-21 to 2023-24); only the 2025 postseason is out of sample.",
        "Part 2 scores the rows of the training panel (one game state at each scoring event), not trade ticks, and compares two models, not a model with the market; "
        "the difference between two models is far less variable than a market-versus-model difference, so its standard error and minimum detectable effect are several times smaller.",
        "Part 2 treats the 75 series as the population: drawing 15 with replacement mixes postseasons and ignores that teams recur across series.",
        "Wild-bootstrap P values inside the simulations use 999 draws per replicate; the Monte-Carlo standard error of a rejection rate is given with each rate.",
    ]
    res["runtime_s"] = round(time.time() - t0, 1)
    out = Path(a.out) if a.out else V.ROOT / a.tree / "v15_power.json"
    out.write_text(json.dumps(res, indent=1, default=float))
    print(f"\nwrote {out}  ({res['runtime_s']} s)")
