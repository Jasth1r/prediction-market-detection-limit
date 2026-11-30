# -*- coding: utf-8 -*-
"""Tables of the v1.5 manuscript and its appendix, generated from the result files (never typed).

tables(N, D) -> {id: (caption, headers, rows, note, column widths in inches)}; N and D come from
v15_numbers.numbers(). Captions and notes may carry ⟦keys⟧.
"""
from v15_numbers import sg, pv, ci, c, LABEL, INGAME, DESIGNS

DASH = "—"
f4 = lambda x: DASH if x is None else f"{x:.4f}"


def cell(x, nd=4):
    """estimate (P value)"""
    return f"{sg(x['effect'], nd)} ({pv(x['p_rad'])})"


def need(x):
    v = x["clusters_for_80"]
    return "3 or fewer" if v <= 3.0001 else (c(v) if v < 1e5 else ">100,000")


def _need_from_ratio(r, G=15):
    """Clusters for 80% power when only the ratio estimate/MDE is known (same rule as _v15_lib.clusters_for_power)."""
    from scipy import stats
    mult = lambda g: stats.t.ppf(.975, g - 1) + stats.t.ppf(.80, g - 1)
    g = 1e6
    for _ in range(200):
        g_new = max(3.0, G * (mult(max(g, 3.0)) / (r * mult(G))) ** 2)
        if abs(g_new - g) < 1e-9:
            break
        g = 0.5 * (g + g_new)
    return g


def tables(N, D):
    I, E, HZ, PW, H, HET, REC = D["I"], D["E"], D["HZ"], D["PW"], D["I"]["h234"], D["HET"], D["REC"]
    T = {}

    # ------------------------------------------------------------------ Table 1: sample
    T["sample"] = ("Sample description.", ["Item", "Count"], [
        ["Playoff markets with any trade", N["sc_markets"]], ["Trades in those markets", N["sc_trades"]],
        ["Games played and matched (of " + N["espn_n"] + " on the schedule)", N["games"]], ["Playoff series", "15"],
        ["Price ticks", N["mticks"]], ["In-play ticks (analysis sample)", N["ticks"]],
        ["In-play ticks per game: minimum / median / maximum", f"{N['tpg_min']} / {N['tpg_med']} / {N['tpg_max']}"],
        ["Effective clusters, game level: no / complete within-cluster correlation", f"{N['geff_g']} / {N['geff_g1']}"],
        ["Effective clusters, series level: no / complete within-cluster correlation", f"{N['geff_s']} / {N['geff_s1']}"],
        ["Play-by-play events / scoring events / high-information scoring events", f"{N['pbp']} / {N['scoring']} / {N['hi_scoring']}"],
        ["Training games (2020-21 to 2023-24) / test games (2024-25)", f"{N['ld_train_games']} / {N['ld_test_games']}"]],
        "Effective clusters are computed from cluster tick counts n: (Σn)²/Σn² if ticks within a cluster are uncorrelated and (Σn²)²/Σn⁴ if they are perfectly "
        "correlated. Both equal the nominal count when clusters are of equal size.", [4.3, 1.6])

    # ------------------------------------------------------------------ Table 2: three units of resampling
    rows = []
    for lab in ("v1", "v2"):
        x = I["h1"][lab]; t = x["tick"]
        rows.append([f"{lab}: tick", f"{t['n']:,}", sg(t["effect"], 4), f"{t['SE_iid']:.5f}", ci(t["ci_flat"]), "1.0", DASH])
        for lev in ("game", "series"):
            g = x[lev]
            rows.append([f"{lab}: {lev}", str(g["G"]), sg(t["effect"], 4), f"{g['SE']:.5f}", ci(g["ci_wcb"]), f"{g['width_x_tick']:.1f}", f"{pv(g['p_rad'])} / {pv(g['p_webb'])}"])
    T["units"] = ("Brier score difference (model minus market) for the 2 models under 3 units of resampling.",
                  ["Model: unit", "Units", "Difference", "Standard error", "95% CI", "Width vs tick", "P value (Rademacher / Webb)"], rows,
                  "Positive values favor the market. Tick level: standard error under independence and flat bootstrap interval. Game and series level: CR1 standard error, "
                  "interval obtained by inverting the wild cluster bootstrap-t, and its P value under 2 weight schemes (9999 replicates).", [1.0, 0.7, 0.8, 0.9, 1.6, 0.7, 1.3])

    # ------------------------------------------------------------------ Table 3: three weightings
    names = (("tick", "Per tick (pre-specified)"), ("game_equal", "Games weighted equally"), ("game_clock", "Every 10 s of game clock"))
    rows = []
    for k, lab in names:
        e = E["estimands"][k]
        rows.append([lab, f"{e['n']:,}", f4(e["market_brier"]), f4(e["base_rate_brier"]), f4(e["pregame_price_brier"])] + [cell(e[m]) for m in ("v1", "v2", "stern", "stern2")] + [f"{e['v1']['MDE80']:.4f}"])
    T["estimands"] = ("Exploratory comparison under 3 weightings of the observations: Brier scores, and model minus market with its series-level P value.",
                      ["Weighting", "Observations", "Market", "Base rate", "Pre-game price", "v1", "v2", "Closed-form shape", "Closed form", "MDE (v1)"], rows,
                      "Not pre-specified except for the first row. Observations are ticks in the first 2 rows (in the second, each game’s ticks are averaged first) and "
                      "game-clock marks in regulation in the third, where the price is the last trade at or before the moment the clock passed the mark. Base rate: the Brier "
                      "score of the sample’s own home-win rate under that weighting. Pre-game price: the market’s last price before tip-off, held fixed. Model columns: Brier "
                      "difference from the market, positive favoring the market, with the series-level wild cluster bootstrap-t P value. MDE: minimum detectable effect at 80% "
                      "power for the v1 column.", [1.35, 0.7, 0.55, 0.55, 0.6, 0.95, 0.95, 0.95, 0.95, 0.55])

    # ------------------------------------------------------------------ Table 4: benchmarks
    rows = [["Market", DASH, f4(I["market_brier"]), DASH, DASH, DASH, DASH, DASH, DASH]]
    for k, x in I["ladder"].items():
        rows.append([LABEL[k], f4(x["brier_test"]), f4(x["brier_playoff"]), sg(x["effect"], 4), ci(x["tick_ci95"]), ci(x["ci_wcb"]), pv(x["p_rad"]), f"{x['MDE80']:.4f}", f"{abs(x['effect_over_mde']):.2f}"])
    T["benchmarks"] = ("Exploratory comparison of the market with ⟦ld_n⟧ benchmarks under tick-level and series-level inference.",
                       ["Benchmark", "Test-season Brier", "Playoff Brier", "Benchmark minus market", "Tick-level 95% CI", "Series-level 95% CI", "Series P value", "MDE", "Effect/MDE"], rows,
                       "Not pre-specified. All fitted benchmarks were trained on the 2020-21 to 2023-24 seasons with the estimator settings of v1; v1 and v2 are the models as "
                       "originally fitted, not refits. Test-season and playoff Brier scores are not comparable in level, because the panel is sampled from play-by-play events and "
                       "the playoff sample at trade ticks. Series-level intervals invert the wild cluster bootstrap-t (Rademacher weights). MDE: minimum detectable effect at 80% "
                       "power, from the CR1 standard error of that row’s difference. Elo: rating difference; t: seconds remaining.", [1.75, 0.6, 0.6, 0.7, 1.2, 1.2, 0.5, 0.55, 0.5])

    # ------------------------------------------------------------------ Table 5: pre-specified quantities
    AC = D["AC"]
    r1g, r1s, r2s = I["h1"]["v1"]["game"], I["h1"]["v1"]["series"], I["h1"]["v2"]["series"]
    cr = (14 / 15) ** 0.5                                         # the across-draw ratio was computed on the CR0 standard error
    h2_ratio = AC["ratio_median"] * cr
    rows = [["H1: v1 minus market (game level)", sg(r1g["effect"], 4), ci(r1g["ci_wcb"]), pv(r1g["p_rad"]), f"{r1g['MDE80']:.4f}", f"{r1g['effect_over_mde']:.2f}", need(r1g) + " games"],
            ["H1: v1 minus market", sg(r1s["effect"], 4), ci(r1s["ci_wcb"]), pv(r1s["p_rad"]), f"{r1s['MDE80']:.4f}", f"{r1s['effect_over_mde']:.2f}", need(r1s)],
            ["v2 minus market", sg(r2s["effect"], 4), ci(r2s["ci_wcb"]), pv(r2s["p_rad"]), f"{r2s['MDE80']:.4f}", f"{r2s['effect_over_mde']:.2f}", need(r2s)],
            ["H2: density difference (across redraws)", sg(D["AN"]["mean"], 4), DASH, pv(AC["p_median"]) + " (median)", DASH, f"{h2_ratio:.2f} (median)", c(_need_from_ratio(h2_ratio))]]
    for k, lab, nd, unit in (("h3_half_life_a_meangap", "H3: mean half-life gap, definition A", 1, " s"), ("h3_half_life_b_meangap", "H3: mean half-life gap, definition B", 1, " s")):
        x = H[k]; rows.append([lab, sg(x["effect"], nd) + unit, ci(x["ci_wcb"], nd), pv(x["p_rad"]), f"{x['MDE80']:.1f}" + unit, f"{abs(x['effect_over_mde']):.2f}", need(x)])
    for trig, tl in (("event", "event trigger"), ("diff", "divergence trigger")):
        for hk, hl in (("1min", "1 min"), ("5min", "5 min"), ("10min", "10 min"), ("to_next_event", "to next event")):
            x = H[f"h4_{trig}_{hk}_hit"]
            rows.append([f"H4: hit rate minus 0.5, {tl}, {hl}", sg(x["effect"], 3), ci(x["ci_wcb"], 3), pv(x["p_rad"]), f"{x['MDE80']:.3f}", f"{abs(x['effect_over_mde']):.2f}", need(x)])
    T["quantities"] = ("Pre-specified quantities with series-level inference and their minimum detectable effects.",
                       ["Quantity", "Estimate", "95% CI", "P value", "MDE (80%)", "|Estimate|/MDE", "Series for 80% power"], rows,
                       "Series level unless marked. Intervals invert the wild cluster bootstrap-t; MDE is the CR1 standard error times ⟦mde_mult⟧ for 15 series, so a test rejects "
                       "when the ratio exceeds about ⟦rej_ratio⟧, not 1. Series for 80% power assume the estimate is the true value and that the standard error falls with the "
                       "square root of the number of series. H2 is summarized across ⟦h2_draws⟧ redraws of its comparison windows. For H4 the null value of 0.5 is the fair value "
                       "only for bets entered at a price of 0.5, so a P value below .05 marks a hit rate different from 0.5 and is not support for the hypothesis; negative "
                       "estimates are hit rates below 0.5.", [2.6, 0.8, 1.35, 0.75, 0.7, 0.75, 0.8])

    # ------------------------------------------------------------------ Table 6: departures from the plan
    T["deviations"] = ("Departures from the original plan, in order.", ["Change", "Date (2026)", "Before the first market-versus-model result?", "Consequence"], [
        ["Scope narrowed from the 2025-26 season to the 2026 playoffs", "July 8", "Yes", "Defines the sample"],
        ["Rating input refreshed to the end of the 2025-26 regular season", "July 9", "Yes", "v1 input"],
        ["Clock-format defect repaired in the training data; v1 refitted", "July 9", "Yes", "v1 as analyzed"],
        ["v2: term named July 9; model fitted July 31", "July 9 / July 31", "Named before, fitted after", "Reported as a variant declared in advance"],
        ["Unit of resampling changed from tick to game and series", "July 31", "No", "The subject of this paper"],
        ["Second exchange contract read; sample from ⟦lin_first⟧ to ⟦lin_mid⟧ games", "September 19", "No", "Estimate ⟦orig_eff⟧ to ⟦eff77⟧"],
        ["Analysis layer re-implemented and validated against the first sample", "September 19", "No", "1 supporting check not reproduced (see Limitations)"],
        ["First 3 days of the playoffs scanned; sample from ⟦lin_mid⟧ to ⟦games⟧ games", "November 23", "No", "Estimate ⟦eff77⟧ to ⟦eff4_old_u⟧"],
        ["Comparison across ⟦ld_n⟧ benchmarks", "November 23", "No", "Exploratory"],
        ["Game clock repaired", "November 23", "No", "v1 ⟦eff4_old_u⟧ to ⟦eff4u⟧; closed form ⟦stern2_old⟧ to ⟦ld_stern2_adv⟧"],
        ["CR1 standard errors, intervals by test inversion, range for the minimum detectable effect; alternative weightings; fixed horizons; simulations; "
         "added checks on H2 to H4", "November 23", "No", "Exploratory"]],
        "The first market-versus-model result was computed on the evening of July 9, 2026. Dates are those of the project’s own change records.", [3.0, 0.9, 1.3, 2.1])

    # ================================================================== appendix
    T.update(_appendix(N, D))
    return T


def _appendix(N, D):
    I, HZ, PW, HET, REC = D["I"], D["HZ"], D["PW"], D["HET"], D["REC"]
    T = {}
    pc = lambda x, nd=1: f"{100 * x:.{nd}f}"

    # ---- S1 simulation
    V = PW["dgp"]["variants"]; sf = {r["label"]: r for r in PW["signflip"]["rows"]}
    rows = [["Analytic approximation", "5.0", "80.0", f"{I['h1']['v1']['series']['MDE80']:.4f}", "80.0"],
            [DESIGNS[0][1], pc(sf["null"]["power"]), pc(sf["mde80"]["power"]), f"{I['h1']['v1']['series']['MDE80']:.4f}", pc(sf["mde80"]["power"])]]
    for k, lab in DESIGNS[1:]:
        v = V[k]; r = {x["label"]: x for x in v["rows"]}
        rows.append([lab, pc(r["null"]["power"]), pc(r["mde80"]["power"]), f"{v['mde_sim_median']:.4f}", pc(v["power_at_own_mde"])])
    hist = PW["historical"]; hc = {r["effect_over_median_mde"]: r for r in hist["power_curve"]}
    rows.append([f"Historical postseasons 2021-2025 (model vs model; {hist['counts']['series']} series resampled 15 at a time)", pc(hist["size"]["rejection_rate_H0_pooled"]), DASH, f"{hist['mde_median']:.4f}", pc(hc[1.0]["power"])])
    T["s_sim"] = ("Rejection rate of the series-level wild cluster bootstrap-t at the 5% level, under no true difference and at the minimum detectable effect (%).",
                  ["Design", "Size", "Power at the observed MDE", "Design’s own MDE", "Power at its own MDE"], rows,
                  "10,000 replicates per cell, 999 bootstrap draws per replicate; Monte Carlo standard errors are about 0.2 points for size and 0.4 for power. The conditional "
                  "sign-flip design keeps each series’ observed residual and re-signs it, the assumption the test itself makes. The other designs resample games, with their tick "
                  "counts, into the real structure of 15 series and add a normal series effect; they differ in the size of that effect and, in the stress case, in a residual "
                  "distribution replaced rank for rank by a lognormal one. A design whose typical standard error is below the observed one has more than 80% power at the observed "
                  "MDE for that reason alone, so the last column tests each design at its own. The historical row compares v1 with the complete closed form on play-by-play "
                  "states of 5 earlier postseasons, where the pooled difference serves as the true value; no symmetry is imposed there.", [3.1, 0.6, 1.0, 0.9, 1.0])

    # ---- S2 / S3 fixed horizons
    hz = [(m, HZ["horizons"][m]["label"], HZ["horizons"][m]) for m in ("2160", "1440", "720", "360", "120")]
    late = [(m, HZ["in_play_price_10s_later"][m]["label"] + ", price 10 s later", HZ["in_play_price_10s_later"][m]) for m in ("360", "120")]
    allr = hz + late + [("pb", "3 breaks pooled", HZ["pooled_breaks"]), ("p", "5 horizons pooled", HZ["pooled"])]
    K3 = ("v1", "v2", "stern2")
    rows = [[lab, str(o["n"]), f4(o["market_brier"])] + [f"{cell(o[k]['dm'])}; {o[k]['dm']['MDE80']:.3f}" for k in K3] for _, lab, o in allr]
    T["s_hz_dm"] = ("Fixed-horizon comparison, 1 observation per game: Brier difference from the market (model minus market), with its series-level P value and minimum detectable effect.",
                    ["Horizon", "Observations", "Market Brier", "v1", "v2", "Closed form"], rows,
                    "Exploratory. Cell: difference (P value); minimum detectable effect at 80% power. At the 3 breaks the price is the last trade before the next period began, "
                    "and score and clock are fixed. At the 2 in-play horizons the price is the last trade at or before the moment the clock passed the mark; the rows marked "
                    "“10 s later” score the price 10 seconds after that moment against the same model state. Pooled rows stack the horizons, with horizon indicators, and keep "
                    "series as clusters.", [2.3, 0.75, 0.75, 1.55, 1.55, 1.55])
    enc = lambda o, k, w: f"{o[k][w]['beta']:+.2f} ({pv(o[k][w]['p_rad'])})".replace("-", "−")
    rows = [[lab] + [enc(o, k, w) for k in K3 for w in ("model_adds_to_market", "market_adds_to_model")] for _, lab, o in allr]
    T["s_hz_enc"] = ("Fixed-horizon forecast-encompassing regressions: coefficient and series-level P value.",
                     ["Horizon", "v1 adds to price", "Price adds to v1", "v2 adds to price", "Price adds to v2", "Closed form adds to price", "Price adds to closed form"], rows,
                     "Exploratory. “Model adds to price” is b in y − p(market) = a + b[p(model) − p(market)]; “price adds to model” is c in y − p(model) = a + c[p(market) − "
                     "p(model)]. P values are from the wild cluster bootstrap-t with series as clusters and test a zero coefficient. With 9 model-horizon pairs, 2 regressions "
                     "each, and no adjustment, a few small P values are expected by chance.", [2.0, 0.95, 0.95, 0.95, 0.95, 1.0, 1.0])

    # ---- S4 heterogeneity
    G, C = HET["groups"], HET["contrasts"]
    def grow(lab, x):
        tk = x["tick"]; lo, hi = tk.get("ci_wcb") or (float("nan"), float("nan"))
        ok = x["series"] >= 6 and lo == lo and hi == hi and "p_rad" in tk
        return [lab, str(x["games"]), str(x["series"]), f4(x["market_brier"]), f4(x["model_brier"]), sg(tk["effect"], 4), ci([lo, hi]) if ok else DASH, pv(tk["p_rad"]) if ok else DASH,
                sg(x["game_equal"]["effect"], 4)]
    rows = [grow("All games", dict(HET["all"], series=15) if "tick" in HET["all"] else {"games": 85, "series": 15, "market_brier": I["market_brier"], "model_brier": I["market_brier"] + I["h1"]["v1"]["tick"]["effect"],
                                                                                         "tick": I["h1"]["v1"]["series"], "game_equal": D["E"]["estimands"]["game_equal"]["v1"]})]
    for grp, names in (("round", (("first round", "First round"), ("second round", "Second round"), ("conference finals", "Conference finals"), ("Finals", "Finals"))),
                       ("entry", (("original 54", "In the first collection"), ("restored 31", "Restored later"))),
                       ("round_x_generation", (("first round / V1", "First round, older contract"), ("first round / V2", "First round, newer contract"), ("later rounds / V2", "Later rounds, newer contract"))),
                       ("liq_usd", (("low", "Trading volume: lowest third"), ("mid", "Trading volume: middle third"), ("high", "Trading volume: highest third")))):
        rows += [grow(lab, G[grp][k]) for k, lab in names]
    T["s_het"] = ("Heterogeneity of the primary outcome (v1 minus market) across subsets of games.",
                  ["Subset", "Games", "Series", "Market Brier", "v1 Brier", "Difference (tick weighted)", "95% CI", "P value", "Difference (games equal)"], rows,
                  "Exploratory. Series-level inference within each subset; intervals and P values are omitted where a subset holds fewer than 6 series. Subsets overlap: every game "
                  "carried by the older exchange contract is a first-round game, and the games restored later are those games less 2. Trading volume is in-play US dollars.",
                  [2.1, 0.5, 0.5, 0.7, 0.7, 0.9, 1.4, 0.6, 0.9])
    names = (("restored31_minus_original54", "Restored later minus first collection"), ("v1_minus_v2", "Older minus newer exchange contract"), ("first_round_minus_later", "First round minus later rounds"),
             ("within_first_round_v1_minus_v2", "Within the first round: older minus newer contract"), ("within_v2_first_round_minus_later", "Within the newer contract: first round minus later"),
             ("liq_ticks_high_minus_low", "Ticks per game: highest minus lowest third"), ("liq_usd_high_minus_low", "Trading volume: highest minus lowest third"))
    rows = [[lab, f"{x['games_a']} / {x['games_b']}", sg(x["tick"]["effect"], 4), ci(x["tick"]["ci_wcb"]), pv(x["tick"]["p_rad"]), sg(x["game_equal"]["effect"], 4), pv(x["game_equal"]["p_rad"]),
             sg(x["market_brier_gap"], 4), sg(x["model_brier_gap"], 4)] for k, lab in names for x in (C[k],)]
    T["s_het_con"] = ("Contrasts between subsets of games in the primary outcome.",
                      ["Contrast", "Games", "Tick weighted", "95% CI", "P value", "Games equal", "P value", "Gap in market Brier", "Gap in v1 Brier"], rows,
                      "Exploratory; 7 contrasts, unadjusted. Series-level wild cluster bootstrap-t. The first 3 contrasts are nearly the same partition of the sample; the fourth "
                      "and fifth are the only ones that separate contract generation from playoff round.", [2.6, 0.7, 0.75, 1.4, 0.55, 0.75, 0.55, 0.8, 0.8])

    # ---- S5 lineage
    L = HET["lineage"]; cen = L["v2_census"]; st = L["steps"]; rec = L["reconciliation"]
    rows = [["Markets with any trade on the first contract read", str(cen["markets_with_any_v2_trade"])],
            ["of which matched to a game that was played", str(cen["matched_to_a_played_game"])],
            ["of which with at least 1 in-play tick: the first analysis sample", str(cen["games_with_at_least_one_inplay_tick"])],
            ["of which with no in-play tick (2 to 28 trades each)", str(cen["games_with_no_inplay_tick"])],
            [f"Entered with the second contract, scanned from April 21 (games of April {st[1]['entered']['date_min'][-2:]} to {st[1]['entered']['date_max'][-2:]})", str(st[1]["entered"]["games"])],
            ["of which had no trade on the first contract", str(st[1]["of_which_without_any_v2_trade"])],
            [f"Entered with the scan of April 18 to 20 (games of April {st[2]['entered']['date_min'][-2:]} and {st[2]['entered']['date_max'][-2:]})", str(st[2]["entered"]["games"])],
            ["Games restored in all", str(rec["restored_games"])],
            ["of which had no trade at all on the first contract", str(rec["games_without_any_v2_trade"])],
            ["Final sample, equal to the schedule", N["games"]]]
    T["s_lineage"] = ("Lineage of the sample.", ["Step", "Games"], rows,
                      "All restored games are first-round games. Two games of the first analysis sample had 1 in-play tick each on the first contract and have "
                      "more than 1,700 each in the final sample.", [5.0, 1.0])

    # ---- S6 reconciliation
    vs = REC["volume"]["summary"]; ins, pre = vs["opened_inside_scanned_period"], vs["opened_before_scan_start"]; co = REC["continuity"]["summary"]; xc = REC["endpoint_crosscheck"]
    rows = [["Markets opened inside the scanned period", str(ins["markets"])],
            ["on-chain volume / platform-reported volume: median; minimum; maximum", f"{ins['ratio_contracts']['median']:.4f}; {ins['ratio_contracts']['min']:.4f}; {ins['ratio_contracts']['max']:.4f}"],
            ["of which within 0.01% / within 1%", f"{ins['within_0.01pct']} / {ins['within_1pct']}"],
            ["Markets opened before the scan began (games of April 18 to 23)", str(pre["markets"])],
            ["on-chain volume / platform-reported volume: median; minimum", f"{pre['ratio_contracts']['median']:.4f}; {pre['ratio_contracts']['min']:.4f}"],
            ["of which short by more than 3%", str(pre["off_by_more_than_3pct"])],
            ["Longest interval without a fill during a game: median; 95th percentile; maximum (s)", f"{co['longest_gap_s']['median']:.0f}; {co['longest_gap_s']['p95']:.0f}; {co['longest_gap_s']['max']:.0f}"],
            ["Intervals over 120 s / games in which they occur", f"{co['gaps_over_threshold']} / {co['games_with_a_gap_over_threshold']}"],
            ["Share of in-play seconds with at least 1 fill, per game: median (range)", f"{co['share_of_seconds_with_a_fill']['median']:.2f} ({co['share_of_seconds_with_a_fill']['min']:.2f} to {co['share_of_seconds_with_a_fill']['max']:.2f})"],
            ["Blocks re-scanned through a second endpoint / fills returned / identical row for row", f"{xc['blocks']:,} / {xc['rows_new_endpoint']:,} / {'yes' if xc['identical'] else 'no'}"]]
    T["s_recon"] = ("Checks on the completeness of the trade record.", ["Check", "Result"], rows,
                    "Platform-reported volume is the volume field of Polymarket’s public market listing, which the comparison shows to be contracts counted once per match; on-chain "
                    "volume is put on the same definition. A market opened before the scan began can have traded before the record starts; that trading precedes every tip-off. "
                    "The intervals over 120 s all contain running game clock; 13 of the 15 are in fourth quarters with a median margin of 40 points.", [4.6, 1.9])

    # ---- S7 / S8 reaction-speed contrast
    H3 = D["H3"]; C, J, RM, PG = H3["contrasts"], H3["jump_control"], H3["rmst"], H3["paths"]["groups"]
    inf = lambda x: f"{sg(x['effect'], 1)} ({ci(x['ci_wcb'], 1)}); {pv(x['p_rad'])}"
    reg = lambda x: f"{sg(x['beta'], 1)}; {pv(x['p_rad'])}"
    rows = [["High-information vs all other scoring events (as specified)", inf(C["a"]["hi_vs_other"]), inf(C["b"]["hi_vs_other"])],
            ["High-information vs other field goals (free throws removed)", inf(C["a"]["hi_vs_other_fg"]), inf(C["b"]["hi_vs_other_fg"])],
            ["3-point vs 2-point field goals", inf(C["a"]["three_vs_two"]), inf(C["b"]["three_vs_two"])],
            ["High-information vs other field goals, controlling for the model-implied size of the event", reg(J["a"]["field_goals"]["exante"]), reg(J["b"]["field_goals"]["exante"])],
            ["High-information vs other field goals, controlling for the realized size of the move", reg(J["a"]["field_goals"]["realised"]), reg(J["b"]["field_goals"]["realised"])],
            ["High-information vs other field goals, events that did not reach the midpoint censored at 300 s", inf(RM["a"]["hi_vs_other_fg"]), inf(RM["b"]["hi_vs_other_fg"])],
            ["Share of events with a target that reached the midpoint within 300 s: high-information / other field goals / free throws",
             " / ".join(f"{100 * RM['a']['by_group'][g]['share_reaching']:.0f}%" for g in ("hi", "other_fg", "other_ft")),
             " / ".join(f"{100 * RM['b']['by_group'][g]['share_reaching']:.1f}%" for g in ("hi", "other_fg", "other_ft"))]]
    T["s_h3"] = ("Robustness of the reaction-speed contrast (H3): difference in mean half-life in seconds, with series-level inference.",
                 ["Contrast", "Definition A", "Definition B"], rows,
                 "Exploratory except for the first row. Cells with an interval: difference in means (95% CI by inversion of the wild cluster bootstrap-t); P value. Cells without: "
                 "coefficient of the high-information indicator in a regression with the covariate named; wild cluster bootstrap-t P value. The model-implied size of an event is "
                 "the absolute change it makes to the closed-form win probability. A negative difference is a shorter half-life for the first group.", [3.6, 1.55, 1.55])
    pct = lambda g, k: (lambda v: "0" if v == 0 else (str(v) if v > 0 else "−" + str(-v)))(int(round(100 * PG[g]['share_of_120s_move'][k])))
    rows = [[lab, f"{PG[g]['n']:,}", f"{PG[g]['mean_signed_change'][-1]:.2f}"] + [pct(g, k) for k in ("-2", "0", "5", "10", "30", "60")]
            for g, lab in (("three", "3-point field goals"), ("two", "2-point field goals"), ("free_throw", "Free throws"))]
    T["s_align"] = ("Mean signed price move around scoring events, as a share (%) of the move after 120 seconds.",
                    ["Event", "Events", "Move after 120 s (cents)", "−2 s", "0 s", "+5 s", "+10 s", "+30 s", "+60 s"], rows,
                    "Time is measured from the play-by-play time stamp of the score. The move is signed toward the scoring team and measured from the last trade at or before 60 "
                    "seconds ahead of the stamp. Field goals show no move before the stamp, which is the check that the 2 time bases agree; free throws are largely in the price "
                    "already, because they follow a foul.", [1.6, 0.7, 1.0, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6])

    # ---- reference model
    R = D["REF"]["reference"]; LG = D["REF"]["h4_model_lagged_5s"]
    hr = lambda cells: f"{min(x['hit_rate'] for x in cells.values()):.2f} to {max(x['hit_rate'] for x in cells.values()):.2f}"
    met = lambda cells: [k for k, x in cells.items() if x["criterion_met"]]
    def pnl(cells):
        m = met(cells)
        return DASH if not m else f"{min(cells[k]['net_avg_pnl']['effect'] for k in m):.3f} to {max(cells[k]['net_avg_pnl']['effect'] for k in m):.3f}"
    col = lambda f: [f(R["v1"]), f(R["stern2"])]
    rows = [["H1: reference minus market, Brier"] + col(lambda r: sg(r["h1"]["advantage"], 4)) + [DASH],
            ["Mean absolute difference between price and reference"] + col(lambda r: f"{r['h1']['mean_abs_market_minus_model']:.3f}") + [DASH],
            ["H2: divergence threshold (90th percentile)"] + col(lambda r: f"{r['h2']['eps_p90']:.3f}") + [DASH],
            ["H2: density difference, mean over redraws"] + col(lambda r: sg(r["h2"]["draw_mean"], 4)) + [DASH],
            ["H2: P value, median over redraws"] + col(lambda r: pv(r["h2"]["p_median"])) + [DASH],
            ["H2: share of redraws rejecting"] + col(lambda r: f"{100 * r['h2']['frac_reject']:.0f}%") + [DASH],
            ["H3, definition A: mean half-life gap (s); P value"] + col(lambda r: f"{sg(r['h3']['a']['mean_gap']['effect'], 1)}; {pv(r['h3']['a']['mean_gap']['p_rad'])}") + [DASH],
            ["H3, definition A: share of events reaching the midpoint"] + col(lambda r: f"{100 * r['h3']['a']['share_reaching']:.0f}%") + [DASH],
            ["H4: hit rates across the 8 specifications"] + col(lambda r: hr(r["h4"]["cells"])) + [hr(LG["stern2"]["cells"])],
            ["H4: specifications meeting the criterion"] + col(lambda r: f"{len(met(r['h4']['cells']))} of 8") + [f"{len(met(LG['stern2']['cells']))} of 8"],
            ["H4: net average profit per share where the criterion is met"] + col(lambda r: pnl(r["h4"]["cells"])) + [pnl(LG["stern2"]["cells"])],
            ["H4: event-triggered trades backing the side priced below 0.5"] + col(lambda r: f"{100 * r['h4']['sides']['event']['share_backing_side_below_half']:.0f}%") + [DASH]]
    T["s_ref"] = ("Secondary outcomes with v1 and with the complete closed-form model as the reference.",
                  ["Quantity", "Reference: v1 (as specified)", "Reference: closed form", "Closed form, events shown 5 s late"], rows,
                  "Exploratory except for the v1 column. The H4 criterion is a hit rate detectably above 0.5 together with a net average profit, after a 0.5% fee, whose "
                  "series-level interval lies above zero. Entry and exit are at last-fill prices. With v1 as the reference and events shown 5 seconds late, no specification "
                  "meets the criterion. Definition B of H3 does not involve the reference.", [2.9, 1.3, 1.3, 1.3])

    # ---- S9 clock rule
    rr = lambda LL: {r["key"]: r for r in LL["rungs"]}
    cols = (rr(D["L_old"]), {k: {"advantage": I["ladder"][k]["effect"]} for k in I["ladder"]}, rr(D["L_clamp"]), rr(D["L_lag"]))
    rows = [[LABEL[k]] + [sg(col[k]["advantage"], 4) for col in cols] for k in INGAME]
    T["s_clock"] = ("Brier difference from the market (benchmark minus market, per tick) under 4 treatments of the game clock.",
                    ["Benchmark", "Clock as in the previous version", "Held at the last event (this paper)", "Run down, bounded by the next event", "Held; events shown 5 s late"], rows,
                    "The previous version ran the clock down by wall-clock time through stoppages and treated ⟦clk_noclock_pct⟧% of ticks as if the game had just begun. The second "
                    "and third columns bracket the true clock. All differences are tick-level estimates on the same ⟦ticks⟧ ticks; under each of the last 3 treatments every "
                    "tick-level interval excludes zero and no series-level test rejects.", [2.2, 1.2, 1.2, 1.2, 1.2])
    return T
