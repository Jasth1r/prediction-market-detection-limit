# -*- coding: utf-8 -*-
"""Tables of the v1.6 manuscript and its appendix, generated from the result files.

tables(N, D) -> {id: (caption, headers, rows, note, column widths in inches)}. Tables that did not
change are taken from v15_tables; the rest are built here. Captions, notes and cells may carry ⟦keys⟧.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.5_jmir"))
import v15_tables as T15
from v15_numbers import sg, pv, ci, c, LABEL, INGAME, DESIGNS

DASH = "—"
f4 = lambda x: DASH if x is None else f"{x:.4f}"
cell = lambda x, nd=4: f"{sg(x['effect'], nd)} ({pv(x['p_rad'])})"
pct = lambda x, nd=0: f"{100 * x:.{nd}f}%"
NAME = {"v1": "v1", "v2": "v2", "stern": "closed-form shape", "stern2": "closed form"}
pt = lambda p: "<.001" if p < 0.001 else pv(p)


def tables(N, D):
    T = T15.tables(N, D)
    I, E, HZ, X, H, REF, H3 = D["I"], D["E"], D["HZ"], D["X"], D["I"]["h234"], D["REF"], D["H3"]

    # ------------------------------------------------------------------ sample (Table 1): event counts made explicit
    cap, hdr, rows, note, w = T["sample"]
    rows = [r for r in rows if not r[0].startswith("Play-by-play events")]
    rows.insert(-1, ["Play-by-play events / scoring events", f"{N['pbp']} / {N['scoring']}"])
    rows.insert(-1, ["Scoring events: 3-point field goals / 2-point field goals / free throws / other", f"{N['ev_fg3']} / {N['ev_fg2']} / {N['ev_ft']} / {N['ev_other']}"])
    rows.insert(-1, ["Scoring events flagged as high information", N["hi_scoring"]])
    T["sample"] = (cap, hdr, rows, note + " Other scoring events are records whose change in score does not match a single field goal or free throw (corrections and merged "
                   "records); they are in every count of scoring events and in no comparison between kinds of event.", w)

    # ------------------------------------------------------------------ benchmarks against the market (Table 3)
    cap, hdr, rows, note, w = T["benchmarks"]
    rows = [r[:-1] for r in rows]                                              # the effect/MDE ratio is a transform of the t statistic and is dropped
    T["benchmarks"] = ("Exploratory comparison of the market with ⟦ld_n⟧ benchmarks under tick-level and series-level inference.", hdr[:-1], rows,
                       note.replace("v1 and v2 are the models as originally fitted, not refits", "v1 and v2 are the fitted models used throughout, not refitted for this table") +
                       " The gradient-boosted model was not tuned and is not counted among the in-game benchmarks in the text.", [1.9, 0.65, 0.65, 0.75, 1.25, 1.25, 0.55, 0.6])

    # ------------------------------------------------------------------ model against model (Table 4)
    pm, pmc = X["paired_models"]["tick"], X["paired_models"]["game_clock"]
    rows = []
    for k in ("v1_minus_v2", "v1_minus_stern", "v1_minus_stern2", "v2_minus_stern", "v2_minus_stern2", "stern_minus_stern2"):
        a_, b_ = k.split("_minus_"); x, y = pm[k], pmc[k]
        rows.append([f"{NAME[a_]} minus {NAME[b_]}", sg(x["effect"], 4), ci(x["ci_wcb"]), pv(x["p_rad"]), f"{x['MDE80']:.4f}", sg(y["effect"], 4), ci(y["ci_wcb"]), pv(y["p_rad"]), f"{y['MDE80']:.4f}"])
    T["paired"] = ("Exploratory paired comparison of the in-game models with one another: Brier difference on the same observations, series-level inference.",
                   ["Pair", "Per tick: difference", "95% CI", "P value", "MDE", "Game clock: difference", "95% CI", "P value", "MDE"], rows,
                   "Not pre-specified. A positive difference means the second model of the pair had the lower Brier score. Intervals invert the wild cluster bootstrap-t with series "
                   "as clusters. MDE: minimum detectable effect at 80% power for that pair. Closed-form shape: lead/√t with Elo as in v1; closed form: lead/√t with Elo·√t.",
                   [1.65, 0.75, 1.25, 0.5, 0.55, 0.8, 1.25, 0.5, 0.55])

    # ------------------------------------------------------------------ three weightings (Table 5), with each row's own detection limit
    names = (("tick", "Per tick (pre-specified)"), ("game_equal", "Games weighted equally"), ("game_clock", "Every 10 s of game clock"))
    rows = []
    for k, lab in names:
        e = E["estimands"][k]; sk = e["market_skill_over_base_rate"]
        rows.append([lab, f"{e['n']:,}", f4(e["market_brier"]), f4(e["base_rate_brier"]), f4(e["pregame_price_brier"])] + [cell(e[m]) for m in ("v1", "v2", "stern", "stern2")] +
                    [f"{e['v1']['MDE80']:.4f}", pct(e["v1"]["MDE80"] / sk)])
    T["estimands"] = ("Exploratory comparison under 3 weightings of the observations: Brier scores, model minus market with its series-level P value, and the detection limit of "
                      "each weighting.", ["Weighting", "Observations", "Market", "Base rate", "Pre-game price", "v1", "v2", "Closed-form shape", "Closed form", "MDE (v1)", "MDE / market skill"],
                      rows, "Not pre-specified except for the first row. Observations are ticks in the first 2 rows (in the second, each game’s ticks are averaged first) and game-clock "
                      "marks in regulation in the third, where the price is the last trade at or before the moment the clock passed the mark. Base rate: the Brier score of the "
                      "sample’s own home-win rate under that weighting. Pre-game price: the market’s last price before tip-off, held fixed. Model columns: Brier difference from "
                      "the market, positive favoring the market, with the series-level wild cluster bootstrap-t P value. MDE: minimum detectable effect at 80% power for the v1 "
                      "column; market skill: base rate minus market Brier score in the same row.", [1.3, 0.65, 0.5, 0.5, 0.55, 0.9, 0.9, 0.9, 0.9, 0.5, 0.55])

    # ------------------------------------------------------------------ pre-specified quantities (Table 6): estimate, interval, P, MDE
    AC, hf = D["AC"], X["h2"]["v1"]
    r1g, r1s = I["h1"]["v1"]["game"], I["h1"]["v1"]["series"]
    rows = [["H1: v1 minus market (game level)", sg(r1g["effect"], 4), ci(r1g["ci_wcb"]), pv(r1g["p_rad"]), f"{r1g['MDE80']:.4f}"],
            ["H1: v1 minus market", sg(r1s["effect"], 4), ci(r1s["ci_wcb"]), pv(r1s["p_rad"]), f"{r1s['MDE80']:.4f}"],
            ["H2: density difference, random comparison windows (⟦h2_draws⟧ redraws)", sg(D["AN"]["mean"], 4), DASH, pv(AC["p_median"]) + " (median); rejects in ⟦h2_rej⟧%", DASH],
            ["H2: density difference, all other in-play time as comparison (added)", sg(hf["effect"], 4), ci(hf["ci_wcb"]), pv(hf["p_rad"]), f"{hf['MDE80']:.4f}"]]
    for k, lab in (("h3_half_life_a_meangap", "H3: mean half-life gap, definition A"), ("h3_half_life_b_meangap", "H3: mean half-life gap, definition B")):
        x = H[k]; rows.append([lab, sg(x["effect"], 1) + " s", ci(x["ci_wcb"], 1), pv(x["p_rad"]), f"{x['MDE80']:.1f} s"])
    for trig, tl in (("event", "event trigger"), ("diff", "divergence trigger")):
        for hk, hl in (("1min", "1 min"), ("5min", "5 min"), ("10min", "10 min"), ("to_next_event", "to next event")):
            x = H[f"h4_{trig}_{hk}_hit"]
            rows.append([f"H4: hit rate minus 0.5, {tl}, {hl}", sg(x["effect"], 3), ci(x["ci_wcb"], 3), pv(x["p_rad"]), f"{x['MDE80']:.3f}"])
    T["quantities"] = ("Quantities of the 4 hypotheses as measured, with series-level inference and minimum detectable effects.",
                       ["Quantity", "Estimate", "95% CI", "P value", "MDE (80%)"], rows,
                       "Series level unless marked. The hypotheses were written before any price data were retrieved; the measures were fixed in the analysis code on the day of the first "
                       "comparison, and series-level inference was added afterward. Intervals invert the wild cluster bootstrap-t. MDE: CR1 standard error times ⟦mde_mult⟧ "
                       "for 15 series; a test at the 5% level rejects when the estimate exceeds about ⟦rej_ratio⟧ of it. For H4 the null value of 0.5 is not the fair value of the "
                       "hit rate (see text), so a P value below .05 marks a hit rate different from 0.5, not support for the hypothesis.", [3.3, 0.9, 1.45, 1.5, 0.8])

    # ------------------------------------------------------------------ departures (Table 7)
    T["deviations"] = ("Departures from the original plan, in order.", ["Change", "Date (2026)", "Before the first market-versus-model result?", "Consequence"], [
        ["Scope narrowed from the 2025-26 season to the 2026 playoffs, after trade counts had been seen", "July 8", "Yes", "Defines the sample"],
        ["Rating input refreshed to the end of the 2025-26 regular season", "July 9", "Yes", "v1 input"],
        ["Clock-format defect repaired in the training data; v1 refitted", "July 9", "Yes", "v1 as analyzed"],
        ["Measures for H2 to H4 fixed in the analysis code", "July 9", "Same day", "Table 6"],
        ["v2: term named July 9; model fitted July 31", "July 9 / July 31", "Named before, fitted after", "Reported as a variant declared in advance"],
        ["Unit of resampling changed from tick to game and series", "July 31", "No", "The subject of this paper"],
        ["Second exchange contract read; sample from ⟦lin_first⟧ to ⟦lin_mid⟧ games", "September 19", "No", "Estimate ⟦orig_eff⟧ to ⟦eff77⟧"],
        ["Analysis layer re-implemented and validated against the first sample", "September 19", "No", "1 supporting check not reproduced (see Limitations)"],
        ["First 3 days of the playoffs scanned; sample from ⟦lin_mid⟧ to ⟦games⟧ games", "November 23", "No", "Estimate ⟦eff77⟧ to ⟦eff4_old_u⟧"],
        ["Comparison across ⟦ld_n⟧ benchmarks", "November 23", "No", "Exploratory"],
        ["Game clock repaired", "November 23", "No", "v1 ⟦eff4_old_u⟧ to ⟦eff4u⟧; closed form ⟦stern2_old⟧ to ⟦ld_stern2_adv⟧"],
        ["CR1 standard errors, intervals by test inversion, alternative weightings, fixed horizons, simulations, paired comparisons, and all added checks on H2 to H4",
         "November 23", "No", "Exploratory"]],
        "The postseason ended on June 13, 2026. The hypotheses were written on July 8, before price data were retrieved, and the first market-versus-model result was computed on "
        "the evening of July 9. Dates are those of the project’s own change records.", [3.2, 0.85, 1.3, 1.95])

    T.update(_appendix(N, D, T))
    return T


def _appendix(N, D, T):
    I, E, HZ, X, REF, H3 = D["I"], D["E"], D["HZ"], D["X"], D["REF"], D["H3"]
    A = {}

    # ---- the 15 series
    S = X["series"]
    rows = [[r["series"].upper().replace("-", " vs "), str(r["games"]), f"{r['ticks']:,}", pct(r["tick_share"], 1), sg(r["mean_difference"], 4), sg(r["contribution"], 4), pct(r["share_of_variance"], 1)]
            for r in sorted(S["rows"], key=lambda r: -r["share_of_variance"])]
    A["s_series"] = ("The 15 series: size, Brier difference (v1 minus market), contribution to the estimate, and share of the series-level variance.",
                     ["Series", "Games", "Ticks", "Share of ticks", "Mean difference", "Contribution", "Share of variance"], rows,
                     "Contribution: the series’ sum of tick differences divided by all ticks; contributions add to ⟦eff4⟧. Share of variance: the series’ squared deviation as a share of "
                     "the sum that the cluster-robust variance is built from. Sorted by that share.", [1.4, 0.6, 0.8, 0.9, 1.0, 1.0, 1.0])
    lo = S["leave_one_series_out"]; im = S["series_means_t_test"]; s = I["h1"]["v1"]["series"]
    A["s_robust"] = ("Checks on the series-level test of the primary outcome.", ["Check", "Result"], [
        ["Wild cluster bootstrap-t, 9999 Rademacher draws: P value", pv(s["p_rad"])],
        ["The same test over all 32,768 sign patterns (exact): P value", pv(S["exact_signflip_p"])],
        ["6-point weights: P value", pv(s["p_webb"])],
        ["t test on the 15 unweighted series means: mean; P value", f"{sg(im['mean'], 4)}; {pv(im['p'])}"],
        ["Standard error: CR0 / CR1 / cluster jackknife", f"{S['SE']['CR0']:.5f} / {S['SE']['CR1']:.5f} / {S['SE']['jackknife']:.5f}"],
        ["Minimum detectable effect: CR1 / cluster jackknife", f"{S['MDE80']['CR1']:.4f} / {S['MDE80']['jackknife']:.4f}"],
        ["Minimum detectable effect, range from a chi-square on 14 degrees of freedom", f"{S['MDE80']['chi2_range'][0]:.4f} to {S['MDE80']['chi2_range'][1]:.4f}"],
        ["Each series left out in turn: estimate", f"{sg(lo['effect_range'][0], 4)} to {sg(lo['effect_range'][1], 4)}"],
        ["Each series left out in turn: minimum detectable effect", f"{lo['mde_range'][0]:.4f} to {lo['mde_range'][1]:.4f}"],
        ["Each series left out in turn: P value", f"{pv(lo['p_range'][0])} to {pv(lo['p_range'][1])}"],
        ["Each team left out in turn: estimate; P value", f"⟦loto_sas⟧ to ⟦loto_hou⟧; ⟦p_loto_min⟧ to ⟦p_loto_max⟧"]],
        "The chi-square range assumes normally distributed series totals, which Table S⟦TS_s_series⟧ does not support; the leave-one-out range does not assume it.", [4.4, 2.2])

    # ---- fixed horizons with the detection limit relative to skill; one regression per cell
    hz = [(m, HZ["horizons"][m]["label"], HZ["horizons"][m]) for m in ("2160", "1440", "720", "360", "120")]
    late = [(m, HZ["in_play_price_10s_later"][m]["label"] + ", price 10 s later", HZ["in_play_price_10s_later"][m]) for m in ("360", "120")]
    allr = hz + late + [("pb", "3 breaks pooled", HZ["pooled_breaks"]), ("p", "5 horizons pooled", HZ["pooled"])]
    K3 = ("v1", "v2", "stern2")
    def sk(o):
        return o["home_win_rate"] * (1 - o["home_win_rate"]) - o["market_brier"]
    rows = [[lab, f4(o["market_brier"]), f"{sk(o):.3f}"] + [f"{cell(o[k]['dm'])}; {o[k]['dm']['MDE80']:.3f}; {pct(o[k]['dm']['MDE80'] / sk(o))}" for k in K3] for _, lab, o in allr]
    A["s_hz_dm"] = ("Fixed-horizon comparison, 1 observation per game: Brier difference from the market (model minus market).",
                    ["Horizon", "Market Brier", "Market skill", "v1", "v2", "Closed form"], rows,
                    "Exploratory. Cell: difference (series-level P value); minimum detectable effect at 80% power; that effect as a share of the market’s skill at the horizon "
                    "(base rate minus market Brier score). 85 games per horizon. At the 3 breaks the price is the last trade before the next period began. At the 2 in-play "
                    "horizons it is the last trade at or before the moment the clock passed the mark; the rows marked “10 s later” score the price 10 seconds after that moment "
                    "against the same model state, which gives the market 10 seconds of the game that the model has not seen. Pooled rows stack the horizons, with horizon "
                    "indicators, and keep series as clusters.", [2.2, 0.6, 0.6, 1.75, 1.75, 1.75])
    enc = lambda o, k: f"{sg(o[k]['model_adds_to_market']['beta'], 2)}; {pv(o[k]['model_adds_to_market']['p_rad'])}; {pv(o[k]['market_adds_to_model']['p_rad'])}"
    rows = [[lab] + [enc(o, k) for k in K3] for _, lab, o in allr]
    A["s_hz_enc"] = ("Fixed-horizon forecast-encompassing regression: weight on the model, with P values against 0 and against 1.",
                     ["Horizon", "v1", "v2", "Closed form"], rows,
                     "Exploratory. The coefficient is b in y − p(market) = a + b[p(model) − p(market)]: b = 0 if the model adds nothing to the price and b = 1 if the price adds "
                     "nothing to the model. Cell: b; P value for b = 0; P value for b = 1, both from the wild cluster bootstrap-t with series as clusters. With ⟦hz_n_tests⟧ tests "
                     "in this table and the previous one and no adjustment, a few small P values are expected by chance.", [2.6, 1.6, 1.6, 1.6])

    # ---- weighting: the steps and the paired differences
    W = X["weighting"]; st = W["steps"]
    order = (("tick", "Per tick (pre-specified)"), ("tick_clock_running", "Per tick, only where the clock runs before the next event"), ("game_equal", "Games weighted equally"),
             ("game_equal_clock_running", "Games weighted equally, only where the clock runs"), ("game_clock", "Every 10 s of game clock"))
    rows = [[lab] + [f"{sg(st[k][n]['effect'], 4)}" for k in ("v1", "v2", "stern", "stern2")] for n, lab in order]
    for l in ("5", "10"):
        rows.append([f"Every 10 s of game clock, price read {l} s later"] + [sg(W["game_clock_price_later"][l][k]["effect"], 4) for k in ("v1", "v2", "stern", "stern2")])
    pr = (("tick_minus_game_equal", "Paired: per tick minus games equal (between games)"), ("game_equal_minus_game_clock", "Paired: games equal minus game clock (within games)"),
          ("tick_minus_game_clock", "Paired: per tick minus game clock (both steps)"))
    for n, lab in pr:
        rows.append([lab] + [f"{sg(W['paired'][k][n]['diff'], 4)} ({pt(W['paired'][k][n]['p_t14'])})" for k in ("v1", "v2", "stern", "stern2")])
    A["s_weight"] = ("From tick weighting to game-clock weighting: Brier difference from the market (model minus market) at each step, and paired differences between weightings.",
                     ["Weighting or contrast", "v1", "v2", "Closed-form shape", "Closed form"], rows,
                     "Exploratory. ⟦w_run_share⟧% of in-play ticks fall between 2 events of the same period whose clocks differ, that is, where the clock runs before the next event. "
                     "Paired rows: difference between the 2 estimates (P value from a t test on 14 degrees of freedom with a cluster jackknife standard error over series).",
                     [3.3, 0.95, 0.95, 0.95, 0.95])

    # ---- H2
    r2 = REF["reference"]; hf = X["h2"]
    col = lambda f: [f("v1"), f("stern2")]
    A["s_h2"] = ("H2 (disequilibrium) under 2 comparators and 2 reference models.", ["Quantity", "Reference: v1 (as specified)", "Reference: closed form"], [
        ["Divergence threshold (90th percentile of |price − reference|)"] + col(lambda k: f"{r2[k]['h2']['eps_p90']:.3f}"),
        ["Random comparison windows: mean difference over ⟦h2_draws⟧ redraws"] + col(lambda k: sg(r2[k]["h2"]["draw_mean"], 4)),
        ["Random comparison windows: range of the difference over redraws"] + col(lambda k: f"{sg(r2[k]['h2']['draw_min'], 4)} to {sg(r2[k]['h2']['draw_max'], 4)}"),
        ["Random comparison windows: P value, median (range) over redraws"] + col(lambda k: f"{pv(r2[k]['h2']['p_median'])} ({pv(r2[k]['h2']['p_min'])} to {pv(r2[k]['h2']['p_max'])})"),
        ["Random comparison windows: share of redraws rejecting"] + col(lambda k: pct(r2[k]["h2"]["frac_reject"])),
        ["All other in-play time as comparison: difference (95% CI)"] + col(lambda k: f"{sg(hf[k]['effect'], 4)} ({ci(hf[k]['ci_wcb'])})"),
        ["All other in-play time as comparison: P value; minimum detectable effect"] + col(lambda k: f"{pv(hf[k]['p_rad'])}; {hf[k]['MDE80']:.4f}")],
        "The quantity is the share of ticks above the threshold in the 60 seconds after a scoring event minus the same share in the comparison. As specified, the comparison "
        "is an equal number of windows placed at random in each game, ⟦h2_ov⟧% of which begin within 60 seconds after a scoring event. The added comparison is every in-play tick "
        "of the same game that is not within 60 seconds after a scoring event; it weights ticks, not windows. Series-level inference throughout.", [3.6, 1.6, 1.6])

    # ---- H3: the contrast as the target moves nearer
    tg = X["h3"]["target_horizon"]; pth = X["h3"]["path_differences"]
    rows = [[f"Target: price {H} s after the event", f"{tg[H]['three_vs_two']['median_a']:.0f} / {tg[H]['three_vs_two']['median_b']:.0f}",
             f"{tg[H]['three_vs_two']['mean_a']:.1f} / {tg[H]['three_vs_two']['mean_b']:.1f}", f"{sg(tg[H]['three_vs_two']['effect'], 1)} ({ci(tg[H]['three_vs_two']['ci_wcb'], 1)})",
             pv(tg[H]["three_vs_two"]["p_rad"]), sg(100 * tg[H]["three_vs_two"]["gap_over_mean_b"], 0) + "%"] for H in ("15", "30", "60", "120", "300")]
    A["s_h3_tgt"] = ("Half-life contrast between 3-point and 2-point field goals as the target is moved nearer the event.",
                     ["Definition", "Median half-life, 3-point / 2-point (s)", "Mean, 3-point / 2-point (s)", "Difference in means (95% CI)", "P value", "Difference / 2-point mean"], rows,
                     "Exploratory. The half-life is computed as under definition B, with the price H seconds after the event in place of the price 300 seconds after it. The last row "
                     "is definition B on field goals. Series-level inference.", [2.0, 1.2, 1.1, 1.6, 0.6, 0.9])
    rows = [[f"+{k} s", f"{pth[k]['R_three']:.2f}", f"{pth[k]['R_two']:.2f}", sg(pth[k]["diff"], 3), ci(pth[k]["ci95"], 3)] for k in ("5", "10", "15", "20", "30", "60")]
    A["s_h3_path"] = ("Scaled average price paths after 3-point and 2-point field goals: share of the 120-second move completed.",
                      ["Time after the stamp", "3-point field goals", "2-point field goals", "Difference", "95% CI"], rows,
                      "Exploratory. Each path is the mean signed price change divided by its own value 120 seconds after the play-by-play time stamp. Intervals are from a bootstrap "
                      "over series (1999 draws).", [1.5, 1.3, 1.3, 1.0, 1.6])

    # ---- H4: every specification, both criteria, the fair hit rate
    H4 = X["h4"]; lab = {"1min": "1 min", "5min": "5 min", "10min": "10 min", "to_next_event": "to next event"}
    def h4rows(ref):
        out = []
        for k, x in H4[ref]["as_specified"]["cells"].items():
            trig, hold = k.split("_", 1); hm = x["hit_minus_fair"]
            out.append([("Event" if trig == "event" else "Divergence") + ", " + lab[hold], f"{x['n_trades']:,}", f"{x['hit_rate']:.3f}", f"{x['fair_hit_rate']:.3f}", pv(hm["p_rad"]),
                        f"{sg(x['net_avg_pnl'], 4)} ({ci(x['net_ci'])})", "Yes" if x["criterion_as_written"] else "No", "Yes" if x["criterion_with_inference"] else "No"])
        return out
    hdr = ["Trigger, holding period", "Trades", "Hit rate", "Fair hit rate", "P value (hit vs fair)", "Net average profit (95% CI)", "Criterion as written", "With inference"]
    note = ("Hit: the price moved in the direction of the bet between entry and exit. Fair hit rate: for the same entry-price decile, quarter, and holding rule, the share of all "
            "in-play ticks from which the price moved in that direction. Net average profit: per share, after a 0.5% fee; interval by inversion of the wild cluster bootstrap-t "
            "with series as clusters. Criterion as written: hit rate above 0.5 and net average profit above zero. With inference: hit rate detectably above 0.5 and the "
            "profit interval above zero. Entry and exit are at last-fill prices.")
    A["s_h4_v1"] = ("H4 (tradability) with v1 as the reference, as specified.", hdr, h4rows("v1"), note, [1.5, 0.6, 0.55, 0.65, 0.75, 1.9, 0.75, 0.7])
    A["s_h4_cf"] = ("H4 (tradability) with the closed-form model as the reference.", hdr, h4rows("stern2"), "Exploratory. " + note, [1.5, 0.6, 0.55, 0.65, 0.75, 1.9, 0.75, 0.7])
    keys = (("as_specified", "As specified"), ("as_specified_next_trade_entry", "Entry at the next trade"), ("events_5s_late", "Events shown to the model 5 s late"),
            ("events_5s_late_next_trade_entry", "Both"))
    rows = [[l] + [f"{H4[r][k]['n_as_written']} of 8" for r in ("v1", "stern2")] + [f"{H4[r][k]['n_with_inference']} of 8" for r in ("v1", "stern2")] +
            [f"{H4[r][k]['n_net_positive']} of 8" for r in ("v1", "stern2")] for k, l in keys]
    A["s_h4_ctrl"] = ("H4 under 2 controls for mechanical profit: specifications meeting the criterion.",
                      ["Version", "As written: v1", "As written: closed form", "With inference: v1", "With inference: closed form", "Net profit above zero: v1", "Net profit above zero: closed form"],
                      rows, "Exploratory. Entry at the next trade replaces the triggering fill’s price by the price of the next fill in the same game, which removes what a rule that "
                      "fades price moves collects from bid-ask bounce on the triggering fill. Showing events 5 seconds late removes most of the head start of a model that reads the "
                      "score at the play-by-play time stamp.", [2.3, 0.75, 0.85, 0.85, 0.95, 0.95, 0.95])

    # ---- corrected or relabelled v1.5 tables
    cap, hdr, rows, note, w = T["s_clock"]
    A["s_clock"] = (cap, [hdr[0], "Clock run down by wall-clock time (as first analyzed)"] + hdr[2:], rows,
                    "As first analyzed, the clock was run down by wall-clock time through stoppages and ⟦clk_noclock_pct⟧% of ticks were treated as if the game had just begun. The "
                    "second and third columns bracket the true clock. All differences are tick-level estimates on the same ⟦ticks⟧ ticks; under each of the last 3 treatments no "
                    "series-level test against the market rejects.", w)
    cap, hdr, rows, note, w = T["s_recon"]
    rows = rows + [["Roll-type half-spread from the autocovariance of price changes: median over games (cents)", "⟦roll_c⟧"], ["What that adds to the market’s Brier score", "⟦roll_add⟧"]]
    A["s_recon"] = ("Checks on the trade record: completeness and bid-ask bounce.", hdr, rows, note, w)
    cap, hdr, rows, note, w = T["s_sim"]
    rows = [[r[0].replace(" (the check in the previous version)", "")] + r[1:] for r in rows]
    A["s_sim"] = (cap, hdr, rows, note.replace("10,000 replicates per cell, 999 bootstrap draws per replicate", "10,000 replicates per cell, each tested with 999 bootstrap draws (the "
                                               "analyses of the playoff sample itself use 9999)"), w)
    return A
