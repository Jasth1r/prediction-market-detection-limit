# -*- coding: utf-8 -*-
"""Third layer of v1.3 text changes: the benchmark ladder, a shorter abstract, and the corrections
that followed an independent referee-style read of the draft.

Applied after v13_overrides.SUBS and v13_supplement_text.SUBS, so the "old" strings below are the
text as those layers leave it. Internal labels: the ladder is "Table 10"; figures and tables keep
their v1.1 labels and are renumbered at build time.

What the read found that was wrong, and is corrected here:
  * Section 5.2 / Limitation 5 said tick-level significance disappears under game-equal weighting.
    It does not: the p-value quoted was a game-level test (nba_scrapers/_v13_checks.py).
  * Section 5.3 called the model's path in the two Finals games "too flat"; its Brier scores there
    are higher than the market's on the same wrong side, i.e. it was the more extreme forecast.
  * The abstract said tick-level benchmarking is routine, which Sections 1.1 and 2.1 contradict,
    and presented the effect/MDE pattern as a finding although it is close to an identity.
What it found that was missing, and is added: benchmark x inference (Table 10), the H4 hit-rate
caveat, the share of H2 comparison windows that are not event-free, model intercepts, and several
count reconciliations.
"""
from scipy import stats

MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"
c = lambda x: f"{x:,}"


def numbers(N, L, R, CK, DESC, H, word):
    X = {}
    # ---------------------------------------------------------------- benchmark ladder
    rungs = {r["key"]: r for r in L["rungs"]}
    assert L["gate_max_abs_dp"] < 1e-6 and list(rungs) == ["elo", "premkt", "nogame", "v1", "v2", "stern", "stern2", "gbm"]
    for k, m in (("v1", "merged_v1model"), ("v2", "merged_v2model")):       # locked rows: the intervals Tables 1 and 4 print
        assert abs(rungs[k]["advantage"] - R[m]["effect"]) < 1e-12 and rungs[k]["p_rad"] == R[m]["series"]["p_rademacher"]
        rungs[k] = dict(rungs[k], tick_ci95=R[m]["tick"]["ci"], ci95=R[m]["series"]["ci"])
    ingame = ["nogame", "v1", "v2", "stern", "stern2", "gbm"]
    verdict = lambda r: "market" if r["tick_ci95"][0] > 0 else ("model" if r["tick_ci95"][1] < 0 else "tie")
    tv = {k: verdict(rungs[k]) for k in rungs}
    assert [k for k in ingame if tv[k] == "tie"] == ["stern"] and [k for k in ingame if tv[k] == "model"] == ["stern2"]
    assert tv["elo"] == tv["premkt"] == "market"
    assert all(rungs[k]["p_rad"] < 0.05 and rungs[k]["effect_over_mde"] >= 1 for k in ("elo", "premkt"))
    assert all(rungs[k]["p_rad"] > 0.5 for k in ingame)
    fitted = [k for k in rungs if rungs[k]["brier_test"] is not None]
    assert min(fitted, key=lambda k: rungs[k]["brier_test"]) == "stern2"
    assert rungs["stern"]["brier_test"] < min(rungs["v1"]["brier_test"], rungs["v2"]["brier_test"]) and abs(rungs["stern"]["advantage"]) < 0.0005
    assert rungs["gbm"]["brier_test"] > rungs["v1"]["brier_test"] and 0 < rungs["nogame"]["advantage"] < rungs["v1"]["advantage"]
    base = L["base_rate_brier"]
    assert abs(rungs["elo"]["brier_playoff"] - base) < 0.002 and rungs["premkt"]["brier_playoff"] > base   # no meaningful pre-game skill here
    b4 = lambda x: "—" if x is None else f"{x:.4f}"
    civ = lambda v: f"[{sg(v[0], 4)}, {sg(v[1], 4)}]"
    pp = lambda r: f"{r['p_rad']:.4f} / {r['p_webb']:.4f}"
    rows = [["Market", "—", "—", b4(L["market_brier"]), "—", "—", "—", "—", "—"]]
    for r in rungs.values():
        rows.append([r["label"], r["features"], b4(r["brier_test"]), b4(r["brier_playoff"]), sg(r["advantage"], 4), civ(r["tick_ci95"]),
                     civ(r["ci95"]), pp(r), f"{abs(r['effect_over_mde']):.2f}×"])
    skill = base - L["market_brier"]
    X.update(
        ld_rows="[" + ",\n     ".join(repr(r) for r in rows) + "]",
        ld_n=word(len(rungs)), ld_n_ingame=word(len(ingame)), ld_tick_mkt=word(sum(tv[k] == "market" for k in ingame)),
        ld_elo_adv=sg(rungs["elo"]["advantage"], 4), ld_pre_adv=sg(rungs["premkt"]["advantage"], 4),
        ld_elo_p=f"{rungs['elo']['p_rad']:.4f}", ld_pre_p=f"{rungs['premkt']['p_rad']:.4f}",
        ld_elo_ratio=f"{rungs['elo']['effect_over_mde']:.2f}", ld_pre_ratio=f"{rungs['premkt']['effect_over_mde']:.2f}",
        ld_elo_b=b4(rungs["elo"]["brier_playoff"]), ld_pre_b=b4(rungs["premkt"]["brier_playoff"]), ld_base=b4(base),
        ld_stern_adv=sg(rungs["stern"]["advantage"], 4), ld_stern_test=b4(rungs["stern"]["brier_test"]),
        ld_stern2_adv=sg(rungs["stern2"]["advantage"], 4), ld_stern2_test=b4(rungs["stern2"]["brier_test"]),
        ld_stern2_tlo=sg(rungs["stern2"]["tick_ci95"][0], 4), ld_stern2_thi=sg(rungs["stern2"]["tick_ci95"][1], 4),
        ld_v1_test=b4(rungs["v1"]["brier_test"]), ld_v2_test=b4(rungs["v2"]["brier_test"]), ld_gbm_test=b4(rungs["gbm"]["brier_test"]),
        ld_nogame_adv=sg(rungs["nogame"]["advantage"], 4), ld_v1_adv=sg(rungs["v1"]["advantage"], 4),
        ld_max_ratio=f"{max(abs(rungs[k]['effect_over_mde']) for k in ingame):.2f}",
        ld_train_games=c(L["train"]["games"]), ld_test_games=c(L["test"]["games"]))

    # ---------------------------------------------------------------- the MDE on an external scale (Section 5.5)
    mde = R["merged_v1model"]["series"]["MDE80"]
    mult = stats.t.ppf(.975, 14) + stats.t.ppf(.80, 14)
    v2gain = rungs["v1"]["brier_test"] - rungs["v2"]["brier_test"]
    assert f"{mult:.3f}" == "3.013" and f"{v2gain:.4f}" == "0.0044"
    X.update(mkt_skill=f"{skill:.3f}", mde_skill=f"{100 * mde / skill:.0f}", mde_v2x=f"{mde / v2gain:.1f}")

    # ---------------------------------------------------------------- game-equal weighting at the tick level (Section 5.2)
    ge = CK["game_equal"]
    assert ge["v1"]["excludes_zero"] and ge["v2"]["excludes_zero"] and sg(ge["v1"]["estimate"], 6) == N["ge_mean"]
    X.update(ge_tick_lo=sg(ge["v1"]["tick_flat_ci95"][0], 4), ge_tick_hi=sg(ge["v1"]["tick_flat_ci95"][1], 4),
             ge2_tick_lo=sg(ge["v2"]["tick_flat_ci95"][0], 4), ge2_tick_hi=sg(ge["v2"]["tick_flat_ci95"][1], 4))

    # ---------------------------------------------------------------- Finals games: who was more extreme (Section 5.3)
    fin = {g["date"]: g for g in DESC["per_game"] if g["series"] == "nyk-sas"}
    g4, g5 = fin["2026-06-10"], fin["2026-06-13"]
    assert g4["model_brier"] > g4["market_brier"] > 0.25 and g5["model_brier"] > g5["market_brier"] > 0.25
    X.update(fin4_model=f"{g4['model_brier']:.4f}", fin5_model=f"{g5['model_brier']:.4f}")

    # ---------------------------------------------------------------- H4: P/L is the efficiency-relevant quantity (Section 5.7)
    fee = 0.005
    for cell in ("event_5min", "event_10min", "diff_5min", "diff_10min"):
        lo, hi = (v + fee for v in H[f"h4_{cell}_net"]["ci95"])
        assert lo < 0 < hi, cell                                                # gross average P/L interval includes zero
    hs = CK["h4_sides"]
    long_hits = [0.5 + H[f"h4_{cell}_hit"]["effect"] for cell in ("event_5min", "event_10min", "diff_5min", "diff_10min")]
    assert hs["event"]["share_against_favourite"] > 0.75 and hs["diff"]["share_against_favourite"] > 0.75
    assert hs["event"]["mean_price_of_side_backed"] < min(long_hits) and c(hs["event"]["n_trades"]) == N["h4e_n"]
    X.update(h4_ag_e=f"{100 * hs['event']['share_against_favourite']:.0f}", h4_ag_d=f"{100 * hs['diff']['share_against_favourite']:.0f}",
             h4_px_e=f"{hs['event']['mean_price_of_side_backed']:.2f}", h4_long_lo=f"{min(long_hits):.2f}", h4_long_hi=f"{max(long_hits):.2f}")
    assert CK["elo"]["frozen_and_symmetric"]
    above = [k[3:-4] for k in H if k.startswith("h4_") and k.endswith("_net") and H[k]["ci95"][0] + fee > 0]
    assert sorted(above) == ["event_1min", "event_to_next_event"], above           # the two shortest event-triggered holds

    # ---------------------------------------------------------------- H2 comparison windows, H3 coverage, intercepts
    ov = CK["h2_overlap"]
    n_sc = int(N["scoring"].replace(",", ""))
    share = lambda k: f"{100 * int(N[k].replace(',', '')) / n_sc:.0f}"
    X.update(h2_ov=f"{100 * ov['share_of_random_anchors_within_60s_after_a_scoring_event']:.0f}",
             h2_gap_s=f"{ov['mean_seconds_between_scoring_events_wallclock']:.0f}",
             h3a_share=share("h3a_alln"), h3b_share=share("h3b_alln"),
             ic_v1_short=f"{CK['intercepts']['v1']['intercept_original_scale']:.3f}",
             ic_v1=f"{CK['intercepts']['v1']['intercept_original_scale']:.8f}", ic_v2=f"{CK['intercepts']['v2']['intercept_original_scale']:.8f}")
    assert f"{CK['intercepts']['v1']['coefficients_original_scale']['score_diff']:.8f}" == "0.14701339"
    return X


ABSTRACT = (
    "P('Prediction-market prices are routinely benchmarked against statistical models, and in-play markets invite doing so on tick-level data. We compare Polymarket’s in-play prices "
    "for the 2026 NBA playoffs (⟦ticks⟧ ticks, ⟦games⟧ games, 15 series) with a preregistered win-probability model. A tick-level bootstrap gives the market a decisive Brier "
    "advantage (⟦eff3⟧, 95% CI [⟦t_lo4⟧, ⟦t_hi4⟧]). Resampling series instead of ticks widens that interval ⟦s_x_word⟧-fold (wild cluster bootstrap-t, p = ⟦s_p2⟧) — not because "
    "the advantage vanishes but because the design cannot see it: the series-level minimum detectable effect is ⟦mde3⟧, ⟦inv_ratio⟧ times the estimate and ⟦mde_skill⟧ per cent of "
    "the market’s entire skill over the base rate. Magnitude, meanwhile, is set by the benchmark. One preregistered interaction term removes ⟦v2_rem_word⟧ of the gap; across "
    "⟦ld_n_ingame⟧ in-game benchmarks in an exploratory ladder, the tick-level bootstrap returns a decisive market advantage for ⟦ld_tick_mkt⟧, a tie for one and a decisive model "
    "advantage for one, while at the series level none can be told apart from the market. What the design does detect is large: the market’s advantage over pre-game forecasts, and "
    "its faster absorption of high-information events. Auditing our own pipeline found two more unreported choices of the same kind: which exchange contract the collector read, whose "
    "correction cut the estimate from +0.016 to ⟦eff3⟧, and the random draw of comparison anchors, across which one clustered p-value ranges from ⟦h2_pmin3⟧ to ⟦h2_pmax⟧. The "
    "resampling unit is an unreported researcher degree of freedom; it manufactures precision that one postseason of data does not possess.')"
)

LADDER = (
    "P('One further comparison was not preregistered and is reported as exploratory. Table 10 holds the playoff sample, the training seasons, the estimator settings and the inference "
    "fixed, and changes only the benchmark; for each benchmark it reports both rows of Table 1, the tick-level flat bootstrap and the series-level test. Read down the tick column, the "
    "benchmark decides the finding: the market is decisively ahead of ⟦ld_tick_mkt⟧ in-game benchmarks, indistinguishable from one, and decisively behind another, the complete closed "
    "form of Section 4.1 (⟦ld_stern2_adv⟧, tick-level 95% CI [⟦ld_stern2_tlo⟧, ⟦ld_stern2_thi⟧]). Read down the series column, none of the ⟦ld_n_ingame⟧ in-game benchmarks can be told "
    "apart from the market, and at this sample size none could be: each sits at or below ⟦ld_max_ratio⟧× its minimum detectable effect. This is Table 1 with ⟦ld_n⟧ rows instead of "
    "two, and it is the identification boundary restated across model classes: the size, and here the sign, of the market’s advantage is set by the benchmark’s specification, and "
    "the design can no more rank these benchmarks against the market than it can rank v1.')\n"
    "P('Three readings of the rungs, with their limits. First, the estimand can detect a market advantage when one is large. Against forecasts that use no in-game information — the "
    "pre-game Elo differential, or the market’s own last price before tip-off held fixed — the market is ahead by ⟦ld_elo_adv⟧ and ⟦ld_pre_adv⟧, and the series-level test rejects "
    "both (p = ⟦ld_elo_p⟧ and ⟦ld_pre_p⟧). That is a positive control on H1’s own estimand, but its scale should be read with it: neither pre-game forecast has meaningful skill on "
    "this sample (Brier ⟦ld_elo_b⟧ and ⟦ld_pre_b⟧ against a base rate of ⟦ld_base⟧), so what the design detects, at ⟦ld_elo_ratio⟧× and ⟦ld_pre_ratio⟧× its minimum detectable effect, "
    "is the whole of the market’s in-play skill and little less. Second, the advantage over v1 is a statement about v1’s functional form rather than about in-game information as such. "
    "The lead divided by the square root of the time remaining is the shape the closed form of Section 4.1 prescribes. With Elo added as in v1 it has a lower Brier score on the "
    "held-out 2024-25 season than v1 or v2 (⟦ld_stern_test⟧ against ⟦ld_v1_test⟧ and ⟦ld_v2_test⟧) and leaves a playoff gap of ⟦ld_stern_adv⟧; with Elo scaled by the square root "
    "of the time remaining, as the closed form also prescribes, it is the best fitted benchmark on the test season (⟦ld_stern2_test⟧). Nothing on the playoff sample selected these "
    "forms: they come from Section 4.1 and their ranking from the test season. Third, Elo is doing little for v1 here. A benchmark with no Elo input sits closer to the market on the "
    "playoffs than v1 does (⟦ld_nogame_adv⟧ against ⟦ld_v1_adv⟧), which is what ratings frozen at the end of the regular season would produce (Section 4.1). The gradient-boosted rung "
    "is reported for completeness and supports no conclusion: it was not tuned, and it scores worse than v1 on the test season (⟦ld_gbm_test⟧).')\n"
    "CAP('Table 10 — Benchmark ladder (exploratory; not preregistered). Each fitted benchmark is trained on the same ⟦ld_train_games⟧ games (2020-21 to 2023-24) with v1’s estimator "
    "settings and scored on the ⟦ld_test_games⟧ games of the 2024-25 test season and on the playoff sample; v1 and v2 are the locked models, not refits, and refitting v1 with this "
    "script reproduces its probabilities exactly. Tick-level interval: flat bootstrap. Series level: percentile cluster interval and wild cluster bootstrap-t p (Rademacher / Webb). "
    "B = 9,999 throughout. Seconds remaining are floored at 1 in the closed-form inputs; the gradient-boosted model is scikit-learn’s HistGradientBoostingClassifier (300 iterations, "
    "learning rate 0.08, 31 leaves), untuned. Test-season and playoff Brier scores are not comparable in level: the panel is sampled from play-by-play events, the playoff sample at "
    "trade ticks. Source: data/w5_v1full/v13_model_ladder.json (nba_scrapers/_v13_model_ladder.py).')\n"
    "TBL(['Benchmark', 'Inputs', 'Test-season Brier', 'Playoff Brier', 'Benchmark − market', 'Tick-level 95% CI', 'Series 95% CI', 'Series p (Rad / Webb)', 'Effect/MDE'],\n"
    "    ⟦ld_rows⟧,\n"
    "    widths=[1500, 1400, 720, 720, 820, 1400, 1400, 900, 500], size=7)\n"
)

SUBS = [
    ("span", "P('Prediction-market prices are routinely benchmarked against statistical models", "that a season of data does not possess.')", ABSTRACT),
    # ---- contributions, conclusion, limitation 7: the ladder
    ("sub", "is retained as a methodological note in Section 4.3 rather than as a contribution.",
     "is retained as a methodological note in Section 4.3 rather than as a contribution. An exploratory ladder of ⟦ld_n⟧ benchmarks (Section 5.4, Table 10) extends the point about "
     "specification from one interaction term to the model class."),
    ("sub", "one preregistered interaction term removes ⟦v2_rem⟧ per cent of the effect and is consistent",
     "one preregistered interaction term removes ⟦v2_rem⟧ per cent of the effect, exploratory benchmarks with the closed-form shape remove all of it (Table 10), and both are consistent"),
    ("sub", "Piecewise, logarithmic and Elo-interacted variants were never estimated.",
     "Piecewise, logarithmic and Elo-interacted variants were never estimated; the exploratory ladder of Section 5.4 estimates the closed-form shape itself, which removes the whole "
     "measured advantage, and it was not preregistered."),
    # ---- Section 5.5: the effect/MDE pattern is close to an identity; what the MDE means on an external scale
    ("sub", "and the single-draw H2 row at ⟦h2_10_ratio⟧× rejects.)",
     "and the single-draw H2 row at ⟦h2_10_ratio⟧× rejects.) The pattern is close to arithmetic and is offered as a reading aid, not as a finding: effect/MDE is the absolute "
     "t-statistic divided by 3.013, so a ratio of one is a t-statistic of three, which any test at the 5 per cent level rejects, and a non-rejection cannot sit much above 0.712×. "
     "What the ratio adds is a scale, and the scale can be read in Brier units. The series-level MDE of ⟦mde4⟧ is ⟦mde_skill⟧ per cent of the market’s whole skill over the base rate "
     "(⟦mkt_skill⟧) and ⟦mde_v2x⟧ times the test-season gain that separates v2 from v1 (0.0044): differences between reasonable in-game benchmarks are several times smaller than "
     "anything one postseason can resolve."),
    # ---- Section 5.2 / Limitation 5: game-equal weighting does not remove the tick-level finding
    ("span", "The disclosure: under game-equal weighting even the tick-level significance disappears", "and we flag it as such (Figure 10).",
     "The disclosure concerns what the game-equal figure is. Its p-value treats each game as one observation, so it is a game-level test and agrees with the game row of Table 4 for "
     "that reason; it is not evidence that weighting removes the tick-level finding. Resampling ticks while weighting games equally still excludes zero (flat-bootstrap 95% CI "
     "[⟦ge_tick_lo⟧, ⟦ge_tick_hi⟧] for v1 and [⟦ge2_tick_lo⟧, ⟦ge2_tick_hi⟧] for v2): the choice of estimand moves the point estimate, and only the resampling unit moves the verdict "
     "(Figure 10)."),
    ("span", "but it is a research-design decision, and under game-equal weighting the tick-level significance", "The 2×2’s tick-row findings exist only under tick weighting.",
     "but it is a research-design decision that moves the point estimate (⟦eff6⟧ tick-weighted, ⟦ge_mean⟧ game-equal). It does not move the verdict: a flat tick bootstrap of the "
     "game-equal estimator still excludes zero, and the game-equal p-values of Section 5.2 (⟦ge_p⟧ for v1, ⟦ge2_p⟧ for v2) are game-level tests."),
    # ---- Section 5.3: in the Finals games the model was the more extreme forecast, not the flatter one
    ("span", "Finally, in the two Finals games the market and the model sat on the same wrong side", "which is the resolution deficit again.",
     "Finally, in the two Finals games the market and the model sat on the same wrong side of 0.5 for 85–89 per cent of ticks (Figure 9), and the model was the more extreme of the "
     "two (Brier ⟦fin4_model⟧ and ⟦fin5_model⟧ against the market’s 0.6227 and 0.4476): it priced a mid-game lead as nearly decisive. The disagreement is in reaction strength, not "
     "direction, and here the error is over-reaction to an early lead — what a lead coefficient that cannot shrink early and grow late produces, and what the interaction term of "
     "Section 5.4 is there to repair."),
    # ---- Section 5.7: counts, and what a hit rate against 0.5 does and does not test
    ("sub", "threshold-triggered set: ⟦h4d_n⟧ trades, G_eff ⟦h4d_geff⟧).",
     "threshold-triggered set: ⟦h4d_n⟧ trades, G_eff ⟦h4d_geff⟧). A trade opens at every tick in the 30 seconds after a scoring event at which the divergence exceeds the threshold, "
     "so one event can open several trades and the trade count exceeds the event count."),
    ("sub", "— short-horizon reversion giving way to longer-horizon momentum, a description of the price path rather than a trading claim, since no horizon survives costs.",
     "— a pattern in hit rates that should not be read as reversion giving way to momentum. The hit rate is tested against 0.5 because the preregistered criterion names it, but 0.5 "
     "is the fair-game benchmark only for a bet entered at a price of 0.5. The rule fades the market toward the model, and in ⟦h4_ag_e⟧ per cent of event-triggered trades "
     "(⟦h4_ag_d⟧ per cent of threshold-triggered ones) that is a bet against the side priced above 0.5, at a mean price of ⟦h4_px_e⟧ for the side backed. A fairly priced bet at that "
     "price, held to the end of the game, wins about that share of the time, so hit rates of ⟦h4_long_lo⟧–⟦h4_long_hi⟧ at 5–10 minutes are what a fair price would show. The "
     "efficiency-relevant quantity is average P/L, and in all four of these cells the gross P/L interval includes zero. The two "
     "cells whose gross P/L interval lies above zero are the two shortest event-triggered holds, where prices are last fills and bid–ask bounce alone could produce the edge; no "
     "horizon survives costs."),
    ("sub", "Gross = before fees; net = after a 0.5% one-side fee (a constant per-trade subtraction — no modelling choice).",
     "Gross = before fees; net = after a 0.5% one-side fee (a constant per-trade subtraction — no modelling choice). Intervals are percentile cluster-bootstrap intervals, shown for "
     "their width; verdicts are read from the wild cluster bootstrap-t p-values (Section 4.3), so an interval can exclude 0.5 where the test does not reject."),
    ("sub", "CAP('Table 4 — H1 (v1) under three resampling units. B = 9,999.",
     "CAP('Table 4 — H1 (v1) under three resampling units. B = 9,999. The game and series intervals are percentile cluster-bootstrap intervals, reported for their width; the verdict "
     "is the wild cluster bootstrap-t p-value."),
    ("sub", "⟦h2_post⟧ event windows, ⟦h2_rand⟧ random windows;",
     "⟦h2_post⟧ event windows, ⟦h2_rand⟧ random windows (anchors are matched in count; a window containing no tick is dropped, so the totals differ);"),
    # ---- Limitation 6: the comparison windows are not event-free
    ("sub", "Both the point estimate and the clustered test now come from one common set of draws (nba_scrapers/_h2_clustered_across_anchors.py).",
     "Both the point estimate and the clustered test now come from one common set of draws (nba_scrapers/_h2_clustered_across_anchors.py). A further limit is built into the "
     "preregistered design: the comparison windows are not event-free. A scoring event occurs about every ⟦h2_gap_s⟧ seconds of wall-clock time, so ⟦h2_ov⟧ per cent of uniformly drawn "
     "anchors fall within 60 seconds after one, which pulls the contrast toward zero; a control restricted to event-free time would be a different test from the one specified in advance."),
    # ---- H3: a contrast between kinds of event, with selection under definition A
    ("sub", "the market’s reaction-speed advantage is ⟦h3a_ratio⟧× its MDE", "the market’s faster absorption of high-information events is ⟦h3a_ratio⟧× its MDE"),
    ("sub", "the market’s reaction-speed advantage — ⟦h3a_ratio⟧ times", "the market’s faster absorption of high-information events — ⟦h3a_ratio⟧ times"),
    ("sub", "and it is a re-implementation that does not reproduce the published check’s cell construction (item 11).",
     "and it is a re-implementation that does not reproduce the published check’s cell construction (item 11). Two further limits apply to the speed result itself. It is a contrast "
     "between two kinds of event inside the market, not a comparison of the market with anything else, and a larger price jump reaches a midpoint sooner, so faster may partly mean "
     "bigger. And definition A counts only the events whose price reaches the midpoint within 300 seconds — ⟦h3a_share⟧ per cent of scoring events — and discards the rest instead of "
     "treating them as censored; definition B, which covers ⟦h3b_share⟧ per cent, is the safer of the two."),
    # ---- small slips
    ("sub", "A sixteenth-team diagnostic completes the picture", "A leave-one-team-out diagnostic completes the picture"),
    ("sub", "that re-ran the same test printed values within about 1.5", "re-ran the same test printed values within about 1.5"),
    ("sub", "and Figure 7 marks that bucket (Figure 7).", "and Figure 7 marks that bucket."),
]

BASE_OPS = [
    ["before", "CAP('Figure 2 — Empirical win rate for a +5 lead", LADDER],
    ["st", "says the market is fast (Section 5.8)", "says the market absorbs high-information events faster than other scoring events (Section 5.8)"],
    ["st", "short-horizon reversion giving way to momentum with a crossover under a minute.",
     "a pattern in hit rates, not evidence of reversion or momentum: a bet placed mostly against the favourite is not a fair coin, and the gross P/L intervals of those cells "
     "include zero (Section 5.7)."],
    ["st", "uses each team’s most recent rating strictly before that date.",
     "uses each team’s most recent rating strictly before that date. For a playoff game that is the rating at the end of the regular season: ratings are not updated from one playoff "
     "game to the next, a handicap for every benchmark that uses Elo (Section 5.4)."],
    ["st", "Home-court advantage is not lost; it enters through the Elo differential, whose recursion carries a home-court advantage of +65 rating points.",
     "Home-court advantage is not lost, but it does not reach the model through the Elo input: the differential the model sees is the raw rating gap, which is symmetric between the "
     "two teams, and the +65 points act only inside the rating recursion. Because every row is written from the home side, the fitted intercept (⟦ic_v1_short⟧ on the logit scale) and "
     "the clock term carry it."],
    ["before", "     ['score_diff × seconds_remaining', '—', '−0.00008725']]", "     ['intercept', '⟦ic_v1⟧', '⟦ic_v2⟧'],\n"],
    ["st", "home is identically 1 in the panel (Section 4.1).", "home is identically 1 in the panel (Section 4.1). The intercept is on the same original scale (nba_scrapers/_v13_checks.py)."],
]
