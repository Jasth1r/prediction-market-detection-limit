# -*- coding: utf-8 -*-
"""Text of the v1.6 manuscript (JMIR original-paper structure) and of its Multimedia Appendix 1.

v1.6 follows a second referee-style read. Against v1.5: the main text is drawn in to the primary
outcome (unit of resampling, detection limit, benchmark, weighting); claims that the paper's own
appendix contradicted are replaced by the paired tests they needed; H2-H4 are reported as stated in
the requirements document, with the measures and the dates on which each was fixed.

Every sample-dependent figure is a ⟦key⟧ filled by build_v16.py (v16_numbers.numbers, whose asserts
guard each qualitative claim). Citations are written {{key}}.
Blocks: ("h1"|"h2", text)  ("p", text)  ("table", id)  ("figcap", n, figure key, caption)  ("abbr", [...])
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.5_jmir"))
from v15_text import RUNNING, AUTHORS, AFFILIATIONS, CORRESPONDING, KEYWORDS, REFS

TITLE = "The Detection Limit of In-Play Market-Versus-Model Comparisons Under Cluster Dependence: Minimum Detectable Effect Study"

ABSTRACT = [
    ("Background", "Prediction-market prices are routinely benchmarked against statistical models. In-play markets invite doing this on tick-level data, where a price series multiplies "
     "observations without multiplying independent outcomes. How large a difference one postseason of such data can detect has not been reported."),
    ("Objective", "We aimed to quantify how the unit of resampling changes the conclusion of an in-play market-versus-model comparison, how large a difference such a design can "
     "detect, and how the measured market advantage depends on the benchmark model and the weighting of observations."),
    ("Methods", "This retrospective study compared Polymarket in-play prices for all ⟦games⟧ games of the 2026 National Basketball Association playoffs (⟦ticks⟧ price "
     "ticks; 15 series) with a logistic win-probability model specified before price data were retrieved. The outcome was the mean per-tick difference in Brier score (model minus "
     "market), estimated under tick-level bootstrap and under game-level and series-level cluster inference (wild cluster bootstrap-t). We computed the minimum detectable effect "
     "at 80% power, checked the test by simulation, and, in exploratory analyses, repeated the comparison for 7 further benchmarks, 3 weightings, and 5 fixed horizons, with "
     "paired tests between benchmarks. Three hypotheses about price dynamics were secondary outcomes."),
    ("Results", "The market’s Brier advantage over the pre-specified model was ⟦eff4⟧ (tick-level 95% CI ⟦t_lo4⟧ to ⟦t_hi4⟧). The series-level interval was ⟦s_x0⟧ times as wide "
     "(⟦s_lo4⟧ to ⟦s_hi4⟧; ⟦P_s⟧). The series-level minimum detectable effect was ⟦mde3⟧ (⟦mde_loso_lo3⟧ to ⟦mde_loso_hi3⟧ with any 1 series left out), ⟦mde_skill⟧% of the "
     "market’s skill over the base rate (⟦mde_skill_ge⟧% and ⟦mde_skill_gc⟧% under 2 other weightings). Without the test’s symmetry assumption, simulations rejected a true "
     "null in ⟦pw_size_lo⟧% to ⟦pw_size_hi⟧% of replicates (⟦pw_size_stress⟧% in a skewed stress case). Read at the tick level, ⟦ld5_n⟧ in-game benchmarks gave a market advantage "
     "for ⟦ld5_tick_mkt⟧ and a model advantage for ⟦ld5_tick_model⟧. At the series level none could be told apart from the market, but a closed-form model was ahead of the "
     "pre-specified model by ⟦pm_v1_s2⟧ (⟦P_pm_v1_s2⟧). Sampling the game clock evenly instead of at trades moved the pre-specified estimate to ⟦gc_v1⟧. The market’s advantage "
     "over pre-game forecasts was detected (⟦ld_elo_adv⟧; ⟦P_elo⟧). Two silent errors, an unread exchange contract and a game clock that ran through stoppages, moved estimates by "
     "⟦err_contract_w⟧ and more than 2 tick-level interval widths, or ⟦err_contract_se⟧ and ⟦err_clock_se⟧ series-level standard errors."),
    ("Conclusions", "In this sample, the unit of resampling decided significance. Tick-level inference turned the choice of benchmark and of weighting into opposite findings; "
     "series-level inference could rank the models but could not place the market among them. For whole-game comparisons, 1 postseason could detect only a difference of a quarter "
     "to two-fifths of the market’s skill. Reports should state the resampling unit, the number of clusters, the weighting of observations, and the difference the design could "
     "have detected."),
]

INTRO = [
    ("h1", "Introduction"),
    ("p", "Markets that trade on the outcome of an event are widely used as forecasts, and the standard way to judge them is a paired comparison with a reference forecast. Surveys "
          "establish the prior that well-designed markets are hard to beat and that departures from efficiency are small {{wolfers,sauer}}. Bookmaker odds have been compared with "
          "statistical models over football seasons {{forrest}}, with judgmental and model forecasts for American football {{song}}, with prediction markets and tipsters {{spann}}, "
          "and with 11 published tennis models, among which a rating-based model was the most competitive {{kovalchik}}. Scoring market odds as probabilistic forecasts with a proper "
          "scoring rule is established practice {{strumbelj10,gneiting}}."),
    ("p", "These comparisons use 1 observation per event. In-play markets change the arithmetic: a single game produces thousands of prices, and every one of them is scored against "
          "the same final outcome. The observations multiply; the independent outcomes do not. Adjacent literatures have described the cost. Serial dependence inflates the sampling "
          "variance of the Brier score, so that intervals computed under independence are too narrow {{wilks,bradley}}, and the dependence structure of play-by-play data inflates the "
          "variance of win-probability estimators {{brill}}. Tools for inference with few clusters are standard in applied econometrics {{cgm,cm15,mw17}}. The closest published work "
          "on in-play prediction markets held tick-level data and estimated its regressions with 1 observation per match {{angelini}}, which avoids the problem instead of measuring it."),
    ("p", "What we did not find reported is how large a difference such a comparison can detect once the unit of inference is repaired. A confidence interval says which values are "
          "compatible with the data. A minimum detectable effect restates the same standard error as a property of a comparison: the true difference at which a study of this size "
          "would reject with a stated probability {{bloom}}. It adds no evidence about the sample in hand, and using power computed after the fact to interpret a null result is a "
          "known fallacy {{hoenig}}. Its use is prospective. It converts the dependence in tick data into the number of games or series that a comparison needs before it can answer "
          "its question."),
    ("p", "This study began with that error in our own analysis. A first comparison of Polymarket in-play prices with a logistic win-probability model for the 2026 National "
          "Basketball Association (NBA) playoffs resampled price ticks as if they were independent and found a decisive market advantage. Here we report the same comparison under "
          "3 units of resampling. Our objectives were (1) to quantify how the unit of resampling changes the conclusion, (2) to report the size of difference a 1-postseason design "
          "can detect and the sample a better-powered design would need, and (3) to examine how the measured advantage depends on the benchmark model and on how observations are "
          "weighted. Three further hypotheses about price dynamics were secondary outcomes."),
]

METHODS = [
    ("h1", "Methods"),
    ("h2", "Study Design"),
    ("p", "This was a retrospective observational study of 1 postseason, which ended on June 13, 2026. According to the project’s change records, 4 hypotheses (H1 to H4) and the "
          "form of the benchmark model were written into a requirements document on July 8, 2026, before any price data had been retrieved. Later that day, after the number of "
          "trades per market had been seen, the scope was narrowed from the full season to the playoffs. The model was fitted on July 8 and refitted on July 9 after a defect in "
          "the training data was repaired, and the first market-versus-model comparison was computed on the evening of July 9. Nothing was lodged with a public registry, and the "
          "project’s version-control history begins on August 27, 2026, so this timeline cannot be verified independently. We call H1 to H4 and the benchmark model pre-specified "
          "in that limited sense. The hypotheses were stated in words; the measures used for H2 to H4 were fixed in the analysis code on July 9, the day of the first results, and series-level "
          "inference was added on July 31. Everything else is exploratory: clustered inference itself, the other benchmarks, the alternative weightings, the "
          "fixed-horizon tests, the simulations, the paired comparisons, and every added check on H2 to H4. Table 7 lists each departure from the original plan. Every number in "
          "this paper is written into the manuscript by a script from the analysis output files; implementation details and supplementary results are in Multimedia Appendix 1."),
    ("h2", "Data Sources and Sample"),
    ("p", "Market data were the on-chain fills of Polymarket’s NBA game-winner contracts. Polymarket ran 2 generations of its exchange contracts during the 2026 playoffs, and both "
          "were scanned. The merged record held ⟦sc_trades⟧ trades in ⟦sc_markets⟧ playoff markets, of which ⟦games⟧ matched a game that was played; the other ⟦sc_unplayed⟧ "
          "markets were opened for games that a series ended before reaching. ESPN’s schedule lists ⟦espn_n⟧ postseason games between April 18 and June 13, 2026, and all of them "
          "are in the sample. A fill carries the time stamp of its block. The price series records the home-side price of the last fill in every second in which a trade occurred "
          "(⟦mticks⟧ price ticks). Game data were ESPN play-by-play records (⟦pbp⟧ events, of which ⟦scoring⟧ were scoring events)."),
    ("p", "Each tick was matched by wall-clock time to the most recent play-by-play event, which supplied the score and the game clock that the models read. The clock was held at "
          "that event’s value until the next event, a rule that is exact while the ball is dead and too high by at most the game-clock time to the next event otherwise (median "
          "⟦clk_gap_med⟧ seconds; 99th percentile ⟦clk_gap_p99⟧ seconds). The 2 time bases were checked against each other on the price series. After a field goal, ⟦al_fg3_0⟧% "
          "(3-point) and ⟦al_fg2_0⟧% (2-point) of the eventual 2-minute price move was in the price at the time stamp and ⟦al_fg3_10⟧% and ⟦al_fg2_10⟧% 10 seconds later. A model "
          "that reads the score at the stamp therefore runs a few seconds ahead of the price, a head start that sensitivity analyses address."),
    ("p", "The analysis sample was restricted to in-play ticks, that is, ticks after the first play-by-play event of a game and before its end. This left ⟦ticks⟧ ticks "
          "(⟦inplay_pct⟧% of all ticks) in ⟦games⟧ games and 15 best-of-7 series (Table 1). Models were trained on a separate panel of games from "
          "the 2020-21 to 2023-24 seasons (⟦ld_train_games⟧ games), with the 2024-25 season (⟦ld_test_games⟧ games) held out as a test season."),
    ("table", "sample"),
    ("h2", "Benchmark Models"),
    ("p", "The pre-specified benchmark (v1) was a logistic regression of the home team’s win on its lead, the seconds remaining, and the pre-game Elo rating difference. Ratings "
          "were updated game by game from the 2020-21 season through the end of the 2025-26 regular season (K=15; home advantage of 65 points inside the rating update) and were "
          "held at those values for the 2026 playoffs. Because every row is written from the home team’s side, the fitted intercept carries home advantage. The model has no "
          "interaction terms, which was a stated simplification: the value of a lead should grow as time runs out. A variant (v2) adds the single term lead × seconds remaining. "
          "That term was named as the counterfactual for the simplification before the first comparison; the model itself was fitted on July 31, 2026, after the first results."),
    ("p", "The exploratory comparison added 6 benchmarks trained on the same seasons with the same estimator settings: 2 pre-game forecasts (the Elo difference alone and the "
          "market’s own last price before tip-off, held fixed); a model with lead and clock but no Elo; 2 models built on the lead divided by the square root of the time "
          "remaining, the functional form implied by a Brownian-motion model of the score {{stern}}, one with Elo entering as in v1 (the closed-form shape) and one with Elo scaled "
          "by the square root of the time remaining (the closed-form model); and gradient-boosted trees on v1’s 3 inputs, a flexible learner of the kind often used for win "
          "probability {{lock}}. The tree model was left untuned and scored worse than v1 on the test season; it is shown in Table 3 and not counted among the ⟦ld5_n⟧ in-game "
          "benchmarks discussed in the text."),
    ("h2", "Outcomes"),
    ("p", "The primary outcome (H1) was the mean per-tick difference in Brier score {{brier}} between the benchmark and the market (benchmark minus market), so that a positive "
          "value favors the market. The pre-specified estimand weights ticks equally. A tick exists only where a trade occurred, so its weights are set by trading activity; "
          "we therefore report 2 further weightings as exploratory analyses: games weighted equally, and 1 observation for every 10 seconds of regulation game clock, scored with "
          "the last trade price at that moment. A Murphy decomposition {{murphy}} of the primary difference is given in Multimedia Appendix 1."),
    ("p", "The secondary hypotheses were stated as follows. H2 (disequilibrium): moments at which the price and the model differ by more than the 90th percentile of their absolute "
          "difference are more frequent just after key in-game events than at random points of a game. H3 (reaction speed): the price updates continuously while the model updates "
          "only at scoring events, and this asymmetry is the source of the market’s apparent lead and of its overshoot. H4 (tradability): when price and model differ by more than "
          "that threshold, a rule that bets on the price returning toward the model achieves a hit rate above 50% and a positive average profit per trade. The measures fixed in "
          "the analysis code were these. For H2, the share of ticks above the threshold in the 60 seconds after scoring events was compared with the same share in an equal number "
          "of randomly placed windows. For H3, the time for the price to move halfway from its level at a scoring event to a target was contrasted between high-information scoring "
          "events (mostly 3-point field goals) and other scoring events; the target was the model’s probability just after the event (definition A) or the price 300 seconds later "
          "(definition B). For H4, the rule was run under 2 triggers and 4 holding periods, with profit before and after a 0.5% fee."),
    ("h2", "Statistical Analysis"),
    ("p", "Each estimate was evaluated under 3 units of resampling: the tick (a flat bootstrap that treats ticks as independent), the game, and the playoff series. For clustered "
          "inference we used the cluster-robust standard error with the finite-cluster correction (CR1) and the wild cluster bootstrap-t with the null hypothesis imposed {{cgm}}, "
          "with Rademacher weights and, in parallel, 6-point weights {{webb}}, because series of 4 to 7 games give clusters of unequal size {{mw17}}. Analyses of the playoff sample "
          "used 9999 bootstrap replicates. Cluster-level confidence intervals were obtained by inverting the same test, so that an interval and its P value cannot disagree. We "
          "take the series as the primary unit because it is the more conservative of the 2; the game level is reported beside it. The effective number of clusters {{carter}} is "
          "reported under the 2 assumptions that bracket it. As checks on the primary test we enumerated all 32,768 sign patterns, ran a t test on the 15 series means, and "
          "re-estimated with each series and each team left out in turn. Tests were 2-sided at the 5% level with no adjustment for multiple comparisons; the exploratory analyses "
          "involve well over 100 tests, and their P values are descriptive."),
    ("p", "The minimum detectable effect at 80% power was the CR1 standard error multiplied by the sum of the 97.5th and 80th percentiles of the t distribution with G−1 degrees "
          "of freedom, where G is the number of clusters {{bloom}}. For 15 clusters it is ⟦mde_x_half⟧ times the half-width of a t interval and contains nothing the interval "
          "lacks. We use it to state what a comparison of this size could have seen, and we give sample sizes for stated effect sizes, not for the observed estimate {{hoenig}}. "
          "Its own uncertainty is shown in 2 ways: the range implied by a chi-square distribution on G−1 degrees of freedom, which assumes normal cluster totals, and the range "
          "obtained by leaving out each series in turn. It belongs to a comparison, not to a sample: the difference between 2 forecasts is noisier the less alike they are. "
          "Differences between benchmarks were therefore tested directly, as paired differences on the same observations, and differences between weightings as differences "
          "between 2 estimates over the same series (cluster jackknife)."),
    ("p", "The test was checked by simulation in 3 ways (Multimedia Appendix 1): by re-signing each series’ residual at random, which shares the test’s own assumption of "
          "sign symmetry; by resampling games into the real structure of 15 series with an added series effect, which does not, including a deliberately skewed, heavy-tailed "
          "stress case; and on the real series of ⟦hist_n_post⟧ earlier postseasons (⟦hist_series⟧ series), where v1 was compared with the closed-form model and the pooled "
          "difference was treated as the truth."),
    ("p", "In the fixed-horizon analysis the market and 3 models were scored once per game at the end of each of the 3 breaks in regulation, where score and clock are fixed and "
          "the price has had minutes to settle, and at the moments the clock passed 6:00 and 2:00 of the fourth quarter. Each horizon was given a test of the mean Brier "
          "difference in the manner of Diebold and Mariano {{dm}} and a forecast-encompassing regression {{fair}} of the outcome minus the price on the model minus the price, whose "
          "coefficient is 0 if the model adds nothing to the price and 1 if the price adds nothing to the model. For H2, whose comparison windows are a random draw, the estimate "
          "and the test were recomputed over ⟦h2_draws⟧ redraws."),
    ("h2", "Ethical Considerations"),
    ("p", "The study used public blockchain transaction records and public sports statistics. No human participants were recruited, and no individual trader was identified or "
          "profiled."),
]

RESULTS = [
    ("h1", "Results"),
    ("h2", "Primary Outcome Under 3 Units of Resampling"),
    ("p", "Over ⟦ticks⟧ in-play ticks, the market’s Brier score was ⟦mbrier4⟧ and the v1 model’s was ⟦modbrier4⟧, a difference of ⟦eff4⟧. Resampling ticks gave a 95% CI of "
          "⟦t_lo4⟧ to ⟦t_hi4⟧, which excludes zero by a wide margin (Table 2; Figure 1). With games as clusters the interval was ⟦g_x⟧ times as wide and with series ⟦s_x⟧ times "
          "as wide; both include zero (⟦P_g⟧ and ⟦P_s⟧). In terms of variance, the series-level standard error implies a design effect of about ⟦deff_s⟧: for this estimate the "
          "⟦ticks⟧ ticks carry the information of roughly ⟦neq_s⟧ independent ones. The v2 model behaved the same way. The exact test over all sign patterns and the t test on "
          "series means agreed (P=⟦exact_p⟧ and P=⟦im_p⟧)."),
    ("p", "The estimate was the net of ⟦gpos4⟧ from ⟦npos⟧ games in which the market was ahead and ⟦gneg4⟧ from ⟦nneg⟧ games in which the model was ahead (Figure 2; sign test "
          "⟦P_sign⟧). Two games of the Finals carried ⟦top2_w⟧% of the ticks, ⟦top2_gross⟧% of the positive side, and more than the whole net difference. Three series carried "
          "⟦top3_var⟧% of the series-level variance, the Finals alone ⟦fin_var⟧% (Multimedia Appendix 1). With each series left out in turn the estimate ranged from ⟦loso_eff_lo⟧ "
          "to ⟦loso_eff_hi⟧, and with each team left out from ⟦loto_sas⟧ to ⟦loto_hou⟧; no version rejected."),
    ("table", "units"),
    ("figcap", 1, "forest", "Brier score difference between each of the 2 models and the market under tick-level and series-level resampling. Series-level intervals are obtained by "
                            "inverting the wild cluster bootstrap-t. Filled markers show intervals that exclude zero."),
    ("figcap", 2, "per_game", "Per-game Brier score difference (v1 minus market) for the ⟦games⟧ games, sorted. Three games are labeled: the 2 Finals games that account for more than "
                              "the whole net difference, and the game with the largest difference in the model’s favor."),
    ("h2", "Detection Limit"),
    ("p", "At the series level, the minimum detectable effect for the primary outcome was ⟦mde4⟧. Leaving out each series in turn moved it between ⟦mde_loso_lo⟧ and "
          "⟦mde_loso_hi⟧; the normal-theory range was ⟦mde_lo3⟧ to ⟦mde_hi3⟧, and the cluster jackknife standard error gave ⟦mde_jack4⟧. It equals ⟦mde_skill⟧% of the market’s "
          "skill over the base rate (⟦mkt_skill⟧ in Brier units). That fraction belongs to the tick-weighted estimand. Under the 2 other weightings of Table 5, where both the "
          "standard error and the market’s skill differ, it was ⟦mde_skill_ge⟧% and ⟦mde_skill_gc⟧%. For a comparison of the whole game, then, this sample could detect a "
          "difference of a quarter to two-fifths of the market’s skill. On the assumption that the standard error falls with the square root of the number of series, a difference "
          "of 0.010 would need about ⟦need_010⟧ series (roughly ⟦need_010_games⟧ games), a difference of a tenth of the market’s skill (⟦tenpct⟧) about ⟦need_10pct⟧, and a "
          "difference of 0.005 about ⟦need_005⟧."),
    ("p", "Without the symmetry assumption the test kept close to its level (Figure 3; Multimedia Appendix 1). Under no true difference it rejected in ⟦pw_size_lo⟧% to "
          "⟦pw_size_hi⟧% of replicates across the 3 resampling designs and in ⟦hist_size⟧% on the earlier postseasons; in the skewed, heavy-tailed stress case it rejected in "
          "⟦pw_size_stress⟧%. The formula for the minimum detectable effect was mildly optimistic: tested at its own minimum detectable effect, each resampling design rejected in "
          "⟦pw_own_lo⟧% to ⟦pw_own_hi⟧% of replicates instead of 80%, and the earlier postseasons gave ⟦hist_pw_mde⟧%. With games as clusters, the test rejected a true null in "
          "⟦gl_size_ind⟧% of replicates when games were independent, in ⟦gl_size_i⟧% with the estimated series effect (a within-series correlation of ⟦icc_series⟧ that is not itself "
          "detectable; ⟦P_icc⟧), and in ⟦gl_size_cal⟧% with the larger effect needed to reproduce the observed series-level standard error."),
    ("figcap", 3, "power", "Power of the series-level wild cluster bootstrap-t: the analytic curve behind the minimum detectable effect, and simulated rejection rates (10,000 "
                           "replicates per point) under the conditional sign-flip design and under a design with series and game components that imposes no sign symmetry and is "
                           "calibrated to the observed standard error."),
    ("h2", "Dependence on the Benchmark Model"),
    ("p", "Table 3 repeats the comparison for ⟦ld_n⟧ benchmarks. Read as a tick-level analysis would read them, the in-game benchmarks disagree. The market was ahead of "
          "⟦ld5_tick_mkt⟧ of the ⟦ld5_n⟧ with intervals that excluded zero and behind ⟦ld5_tick_model⟧: against the closed-form model the difference was ⟦ld_stern2_adv⟧ "
          "(tick-level 95% CI ⟦ld_stern2_tlo⟧ to ⟦ld_stern2_thi⟧), by that standard as decisive a model advantage as the market’s advantage over v1. At the series level none of "
          "the ⟦ld5_n⟧ could be told apart from the market (P≥⟦ld5_p_min⟧), with minimum detectable effects of ⟦ld5_mde_min⟧ to ⟦ld5_mde_max⟧."),
    ("p", "The benchmarks could, however, be told apart from one another (Table 4). On the same ticks the closed-form model was ahead of v1 by ⟦pm_v1_s2⟧ (95% CI ⟦pm_v1_s2_ci⟧; "
          "⟦P_pm_v1_s2⟧) and of v2 by ⟦pm_v2_s2⟧ (⟦P_pm_v2_s2⟧); v1 and v2 could not be separated (⟦P_pm_v1_v2⟧). Two in-game models are highly correlated forecasts, so the "
          "difference between them is far less noisy than the difference between either and the market: the minimum detectable effects were ⟦pm_v1_s2_mde⟧ and ⟦pm_v2_s2_mde⟧, "
          "against ⟦mde3⟧ for the market and v1. A difference of 0.010 between v1 and the closed-form model would need about ⟦pm_need_010⟧ series, and one of 0.005 about "
          "⟦pm_need_005⟧. The design could therefore rank the models, in the order that their Brier scores on the held-out season had already given (⟦ld_stern2_test⟧ for the "
          "closed-form model, ⟦ld_v2_test⟧ for v2, ⟦ld_v1_test⟧ for v1), and could not place the market among them. Under game-clock weighting the same contrasts were smaller and "
          "none reached the 5% level (closed-form model vs v1: ⟦gc_pm_v1_s2⟧; ⟦P_gc_pm_v1_s2⟧)."),
    ("p", "The design did detect a market advantage when it was large. Against the 2 forecasts that use no in-game information, the market was ahead by ⟦ld_elo_adv⟧ and "
          "⟦ld_pre_adv⟧, and the series-level test rejected both (⟦P_elo⟧ and ⟦P_pre⟧), with minimum detectable effects of ⟦ld_elo_mde⟧ and ⟦ld_pre_mde⟧. The benchmarks that use "
          "the clock interactively depend on how the clock is assigned to a tick. Holding it at the last event and running it down between events, bounded below by the next "
          "event’s clock, err in opposite directions and gave ⟦ld_v2_adv⟧ and ⟦cl_v2⟧ for v2 and ⟦ld_stern2_adv⟧ and ⟦cl_stern2⟧ for the closed-form model. Showing the models "
          "each event 5 seconds late gave ⟦lag_v1⟧ for v1 and ⟦lag_stern2⟧ for the closed-form model; 5 seconds removes only part of the head start, because about two-fifths of "
          "the price move is complete by then."),
    ("table", "benchmarks"),
    ("table", "paired"),
    ("h2", "Dependence on the Weighting of Observations"),
    ("p", "Table 5 repeats the comparison under 3 weightings (Figure 4). Weighting games equally moved the v1 difference from ⟦eff4⟧ to ⟦ge_v1⟧, and sampling the game clock "
          "evenly moved it to ⟦gc_v1⟧, where none of the 4 models was behind the market in point estimate. None of the 12 differences could be told apart from zero (P values "
          "from ⟦est_p_min⟧ to ⟦est_p_max⟧)."),
    ("p", "The 2 steps are different in kind. The step between games was small and was not resolved (⟦w_ge_v1⟧ for v1; t=⟦w_ge_t⟧), although tick counts do follow outcomes. The "
          "pre-game favorite lost ⟦fav_lost_n⟧ of ⟦games⟧ games (⟦fav_lost_g⟧%), and those games carried ⟦fav_lost_t⟧% of the ticks; this is why the frozen pre-game price scores "
          "worse than the base rate over ticks (⟦pre_tick⟧ vs ⟦base_tick⟧) and better over games (⟦pre_game⟧ vs ⟦base_game⟧), and why the 2 pre-game forecasts of Table 3 appear to "
          "have no skill. The step within games was resolved. With games weighted equally in both, sampling at trades instead of at even clock intervals raised the "
          "model-minus-market difference by ⟦w_in_v1⟧ for v1 (⟦P_w_in_v1⟧) and by ⟦w_in_s2⟧ for the closed-form model (⟦P_w_in_s2⟧). Dropping the ticks at which the clock was "
          "stopped did not produce it (⟦w_run_share⟧% of ticks remain; v1 ⟦w_run_v1⟧), and reading the price at the clock marks 5 or 10 seconds later did not remove it (v1 "
          "⟦gcl5_v1⟧ and ⟦gcl10_v1⟧). Trades are concentrated at moments at which the market does relatively better than the models. The 2 steps together moved the v1 estimate by "
          "⟦w_all_v1⟧, a shift that was not itself resolved (t=⟦w_all_t⟧; ⟦P_w_all⟧)."),
    ("table", "estimands"),
    ("figcap", 4, "estimands", "Brier difference from the market for 4 models under 3 weightings of the observations, with series-level 95% intervals obtained by inverting the "
                               "wild cluster bootstrap-t."),
    ("h2", "Fixed-Horizon Comparison"),
    ("p", "Scoring each forecaster once per game gave a detection limit that depended strongly on the horizon (Multimedia Appendix 1). As a share of the market’s skill at the "
          "horizon, the minimum detectable effect was ⟦hzs_q1⟧ at the end of the first-quarter break, ⟦hzs_half⟧ at half-time, ⟦hzs_q3⟧ at the end of the third-quarter break, and "
          "⟦hzs_6⟧ and ⟦hzs_2⟧ with 6:00 and 2:00 left. Early horizons are thus no more sensitive than the whole-game mean, and late ones several times more. At the 3 breaks "
          "none of the 9 Brier differences could be told apart from zero (P values from ⟦hz_brk_p_min⟧ to ⟦hz_brk_p_max⟧), and the weight on the model in the encompassing "
          "regression, ⟦hz_b_lo⟧ to ⟦hz_b_hi⟧, could be told apart from neither 0 nor 1 (P≥⟦hz_brk_enc_p⟧). With 2:00 left, v1 was worse than the market by ⟦hz120_v1⟧ "
          "(⟦P_hz120_v1⟧) and the closed-form model better by ⟦hz120_s2_abs⟧ (⟦P_hz120_s2⟧). Read 10 seconds later, the price was still better than v1 "
          "(⟦hz120l_v1⟧; ⟦P_hz120l_v1⟧) and no longer worse than the closed-form model (⟦hz120l_s2⟧; ⟦P_hz120l_s2⟧). The 2 readings bracket the head start: the first gives the "
          "model a score that the price has not yet absorbed, and the second gives the market 10 seconds of the game. These ⟦hz_n_tests⟧ tests are unadjusted."),
    ("h2", "Secondary Outcomes"),
    ("p", "Table 6 gives the quantities of the 4 hypotheses as measured. H2 was not detected. Over ⟦h2_draws⟧ redraws of the random comparison windows the mean difference was "
          "⟦h2_mean4⟧ and the test rejected in ⟦h2_rej⟧% of redraws, with P values from ⟦p_h2min⟧ to ⟦p_h2max⟧; the single seed fixed in the code gave ⟦P_h2seed⟧ on this sample "
          "and ⟦P_h2seed77⟧ on an earlier sample that lacked 8 games, so a single draw is not a result. Against a comparison that is not drawn at random, all other in-play time "
          "of the same game, the difference was ⟦h2_fix⟧ (95% CI ⟦h2_fix_ci⟧; ⟦P_h2_fix⟧), with a minimum detectable effect of ⟦h2_fix_mde⟧. With the closed-form model as the "
          "reference the mean over redraws was the same (⟦ref_h2_mean⟧) and the share of redraws rejecting was ⟦ref_h2_rej⟧%: the estimate did not change, its precision did."),
    ("p", "H3 as measured was a contrast in half-life, and it was detected under both definitions: ⟦h3a_eff⟧ seconds (⟦P_h3a⟧) and ⟦h3b_eff⟧ seconds (⟦P_h3b⟧), and ⟦h3b_fg⟧ "
          "seconds under definition B with free throws removed (⟦P_h3b_fg⟧). Its size, however, depended on how far away the target was placed. Between 3-point and 2-point field "
          "goals there was no difference with the target 15 seconds after the event (median ⟦tg15_m⟧ seconds for both; ⟦P_tg15⟧), ⟦tg30⟧ seconds with the target at 30 seconds "
          "(⟦P_tg30⟧), ⟦tg60⟧ at 60, and ⟦tg300⟧ at 300. Average price paths scaled by their own 2-minute move told the same story: 3-point field goals were behind at 5 seconds "
          "(⟦path5⟧ of the move; 95% CI ⟦path5_lo⟧ to ⟦path5_hi⟧), ahead by ⟦path15⟧ at 15 seconds with an interval that just included zero (⟦path15_ci⟧), and level by 30 "
          "seconds. The first reaction was equally fast for both kinds of event; the contrast arose later in the path and grew with the window. Definition A measures something "
          "else: its target is the model’s level, from which the price stood ⟦gap_abs⟧ away on average while a score moved it by 2 to 3 cents, so only ⟦h3a_share⟧% of events "
          "reached the midpoint, and with the others kept as censored the contrast was not detected (⟦P_h3a_rmst⟧). On H3 as stated, the timing evidence points the other way: "
          "the price began to move seconds after the time stamp at which the model already had the score."),
    ("p", "H4 as written asks for a hit rate above 50% and a positive average profit. Two of the 8 specifications met it on point estimates after the fee, the event-triggered "
          "rule held for 1 minute and to the next scoring event; neither did when entry was moved from the triggering fill to the next trade, and none did once series-level "
          "inference was applied. The hit rate has no fair value of 0.5. In ⟦h4_ag_e⟧% of event-triggered trades the rule backed the side priced below 0.5, and for the same "
          "entry price, quarter, and holding period the price moved in the rule’s direction from ⟦fair_lo⟧ to ⟦fair_hi⟧ of the time. Hit rates at 5 and 10 minutes did not differ "
          "from that benchmark (P≥⟦P_fair_long⟧), and those at the 2 shortest holds exceeded it (P≤⟦P_fair_short⟧). With the closed-form model as the reference the picture "
          "changed: all ⟦ref_h4_written⟧ specifications met the criterion as written and ⟦ref_h4_met⟧ met it with inference. Two mechanical sources of profit account for this. "
          "A rule that fades price moves collects bid-ask bounce on the triggering fill, and a model that reads the score at the time stamp trades ahead of the price. With entry "
          "at the next trade ⟦ref_h4_next⟧ specifications still met the criterion with inference, with events shown 5 seconds late ⟦ref_h4_met_lag⟧, and with both none, although "
          "net profit stayed above zero in ⟦ref_h4_both_netpos⟧ of the 8 point estimates."),
    ("table", "quantities"),
    ("h2", "Effects of 2 Silent Errors"),
    ("p", "The first collection read only 1 of the 2 exchange contracts. It found ⟦lin_census⟧ of the ⟦games⟧ games, of which ⟦lin_first⟧ had in-play prices and formed the "
          "first analysis sample; the remaining ⟦add_games⟧ games of the postseason, all in the first round, were missing from that sample without any error being raised. On the first ⟦lin_first⟧ games the estimate as "
          "first reported was ⟦orig_eff⟧, and restoring the missing games reduced it to ⟦eff4_old_u⟧. That change is ⟦err_contract_w⟧ times the width of the tick-level interval "
          "and ⟦err_contract_se⟧ series-level standard errors. The second error was in the game clock. ⟦clk_noclock_ev⟧ play-by-play events in ⟦clk_noclock_games⟧ of the "
          "restored games carried no clock, because a clock format used in the last minute of a period was not parsed when those games were added, and a tick that followed such "
          "an event (⟦clk_noclock_pct⟧% of in-play ticks) was treated as if the game had just begun; separately, the clock was run down by wall-clock time between events, so it "
          "kept running through stoppages. Repairing both left v1 where it was (⟦eff4_old⟧ to ⟦eff4⟧) and moved v2 from ⟦v2_old⟧ to ⟦ld_v2_adv⟧ and the closed-form model from "
          "⟦stern2_old⟧ to ⟦ld_stern2_adv⟧: ⟦err_clock_w⟧ to ⟦err_clock_w_hi⟧ tick-level interval widths, and at most ⟦err_clock_se⟧ series-level standard errors. By the "
          "standard that makes the headline comparison look decisive, each error would have changed a finding; by the standard this paper argues for, neither did."),
    ("p", "The restored games differ from the others: the difference was ⟦het_rest⟧ over the ⟦add_games⟧ restored games and ⟦het_orig⟧ over the other ⟦lin_first⟧ (contrast "
          "⟦het_con⟧; ⟦P_het⟧; ⟦P_het_ge⟧ with games weighted equally). The contrast is 1 of ⟦het_n_con⟧ examined and is unadjusted, and contract generation, playoff round, and "
          "date divide the sample in almost the same way, so it cannot be attributed (Multimedia Appendix 1). The trade record reconciled with Polymarket’s published volume to "
          "within ⟦rec_in_tol⟧ in each of the ⟦rec_in_n⟧ markets opened inside the scanned period."),
    ("table", "deviations"),
]

DISCUSSION = [
    ("h1", "Discussion"),
    ("h2", "Principal Findings"),
    ("p", "Four findings stand out, all of them about this sample. First, the unit of resampling decided significance. The same estimate had an interval ⟦s_x0⟧ times as wide "
          "when series instead of ticks were resampled, and the wider interval included zero; most of the widening was already present at the game level (⟦g_x0⟧-fold). Second, "
          "the wider interval is not evidence that the market holds no advantage over the pre-specified model. For a whole-game comparison the design could detect only a "
          "difference of a quarter to two-fifths of the market’s skill, depending on how observations were weighted. That limit is a property of the comparison and the "
          "estimand, not of the sample alone: for late-game horizons it was several times smaller, and for 2 models compared with each other it was less than half as large."),
    ("p", "Third, what the design could and could not rank follows from that. At the tick level the choice among ⟦ld5_n⟧ in-game benchmarks returned a market advantage or a "
          "model advantage, each apparently decisive. At the series level the closed-form model was detectably ahead of the pre-specified model, and the market could not be "
          "placed relative to either. The headline comparison was therefore never able to answer the question put to it, while a question it was not designed for, which model "
          "is better, could be answered. Fourth, the weighting of observations moved the estimate by an amount of the same order as the benchmark did. Within games, "
          "sampling prices at trades instead of at even intervals of game clock raised the measured market advantage by a resolved amount: trades cluster at moments at "
          "which the market does relatively better. An estimand defined on ticks inherits that weighting, and a report should say so."),
    ("p", "The secondary outcomes showed the same pattern at smaller scale: each detection needed as much care as each null. The half-life contrast was real as measured and was "
          "not a difference in the first reaction; the trading rule passed with a better reference model and failed again once 2 mechanical sources of profit were removed; "
          "the disequilibrium test gave opposite answers on different draws of its comparison windows. Three choices in our own pipeline, which exchange contract was read, how "
          "the game clock was assigned to a tick, and where random windows fell, changed tick-level results without any visible sign."),
    ("h2", "Comparison With Prior Work"),
    ("p", "Comparisons of markets with models at the level of the match {{forrest,song,spann,kovalchik}} do not face this problem, and the closest in-play study collapsed its "
          "data to 1 observation per match {{angelini}}. Our results quantify what happens when that step is not taken, and they agree with what adjacent literatures predict: "
          "dependence widens intervals for Brier scores {{wilks}} and for win-probability estimators {{brill}}. The contribution here is the size of the effect in a "
          "market-versus-model comparison and the statement of what such a design can detect, which the few-cluster literature {{cgm,cm15,mw17}} does not address because its "
          "concern is the rejection rate. The validity of the wild bootstrap with this few clusters rests on conditions of homogeneity across clusters {{canay}}, which is why its "
          "rejection rate was checked under data-generating processes that do not assume them. The benchmark comparison is consistent with the Brownian-motion account of score "
          "progress {{stern}}: a model with that functional form was detectably better than the logistic model on this sample, as it had been on the held-out season. Work on "
          "over- and underreaction to in-play events {{choi}} gives a reason to expect the disequilibrium that H2 looked for; our H2 result is a power-limited non-detection, not a "
          "refutation."),
    ("h2", "Limitations"),
    ("p", "The study is retrospective and covers 1 platform, 1 sport, and 1 postseason; every statement about what can be detected is a statement about this sample. The small "
          "sample was a choice: the regular season traded on the same contracts and is recoverable by the same method, and we narrowed the scope to the playoffs before the "
          "analysis began. The pre-specification cannot be verified from version-control history, and series-level inference was not part of it. Everything labeled exploratory "
          "was chosen after results were known; that applies to the results in the abstract on benchmarks, weightings, and paired comparisons as much as to the re-analysis of "
          "H4. Series are not independent clusters: 16 teams contest the 15 series, 7 of which include a finalist, and we did not compute intervals robust to dependence through "
          "teams. Three series carry most of the variance from which the standard error is built, so the minimum detectable effect is itself uncertain, and the simulations "
          "suggest that its formula overstates power by a few percentage points. Those simulations resample this postseason or compare 2 models on earlier ones, whose record "
          "lacks the deciding game of ⟦hist_short⟧ series; neither is an independent replication. Ratings were frozen before the playoffs, which handicaps every benchmark that "
          "uses them."),
    ("p", "Prices are last fills, not midquotes. A Roll-type estimate from the autocovariance of price changes puts the half-spread at about ⟦roll_c⟧ cents, which adds about "
          "⟦roll_add⟧ to the market’s Brier score, small beside the differences reported here; its effect on a rule that fades price moves is larger and is addressed above. The "
          "models read the score at the play-by-play time stamp, which the price follows by several seconds; this favors the models in every tick-level comparison, and the "
          "5-second and 10-second sensitivity analyses bracket the effect without correcting it. The analysis layer was re-implemented for the corrected sample and validated against the published "
          "values of the first sample. One supporting check of the first analysis, a comparison of half-lives within cells of game time and trading density, could not be "
          "reproduced as originally constructed and is not relied on. A logarithmic score was not computed. In 1 game, ⟦leak_ticks⟧ ticks time-stamped after the final buzzer "
          "remain in the sample because of events recorded late; removing them changes no reported digit."),
    ("h2", "Conclusions"),
    ("p", "In this sample, a market-versus-model comparison on in-play data answered 3 questions with 3 different choices. The unit of resampling decided whether a difference "
          "was called significant, and, for a reader of tick-level intervals, the benchmark and the weighting of observations decided how large it was and which way it pointed. With series as the unit, 1 postseason "
          "could rank 2 models and could not say whether the market was better than either; for a whole-game comparison it could detect only a difference of a quarter to "
          "two-fifths of the market’s skill. We recommend that such comparisons report the resampling unit and the number of clusters, the weights their estimand gives to "
          "moments of the game, an interval from a test that is valid for that number of clusters together with the difference the comparison could have detected, the contracts "
          "or feeds that were read and how the clock was assigned, and, where a comparison group is drawn at random, the result across draws."),
]

BACK = [
    ("h2", "Data Availability"),
    ("p", "The market data are public transaction records of the Polymarket exchange contracts on the Polygon blockchain, and the game data are public ESPN play-by-play records. "
          "The analysis code, the scripts that rebuild the sample and regenerate every table and figure, the requirements document and change records on which the "
          "pre-specification statement rests, and the derived result files are provided as a supplementary archive (Multimedia Appendix 2)."),
    ("h2", "Abbreviations"),
    ("abbr", [("CR1", "cluster-robust variance estimator with the finite-cluster correction"), ("H1-H4", "hypotheses 1 to 4"),
              ("MDE", "minimum detectable effect"), ("NBA", "National Basketball Association")]),
    ("h2", "Multimedia Appendix 1"),
    ("p", "Implementation details; checks on the primary test and the contributions of the 15 series; simulation of the test; fixed-horizon comparison; weighting; decomposition "
          "of the primary difference; heterogeneity, lineage of the sample, and completeness of the trade record; the 3 secondary hypotheses in detail; sensitivity to the clock rule."),
    ("h2", "Multimedia Appendix 2"),
    ("p", "Supplementary archive: analysis code, requirements document and change records, and derived result files."),
]

# ====================================================================================================== Multimedia Appendix 1
APPENDIX = [
    ("h2", "Implementation Details"),
    ("p", "Trades. The record is the fills emitted by the 2 generations of Polymarket’s exchange contracts on Polygon, scanned by block range; a fill’s time stamp is the time "
          "stamp of its block. Each match emits a fill for every order it touches, so volume is counted once per match. A fill names the outcome token traded; the home-side "
          "price is the fill price for the home team’s token and 1 minus the fill price for the away team’s token. When several fills fall in the same second, the last in "
          "on-chain order sets the price of that second. No trade-size filter is applied. In the 33 games carried by the older contract at least 99.96% of in-play fills are on "
          "that contract; the other 52 games have none on it."),
    ("p", "Play-by-play. Each ESPN record has a wall-clock time stamp to the second, a period, and a period clock. Seconds remaining are (4 − period) × 720 plus the period "
          "clock in regulation and the period clock itself in overtime. Records are ordered by time stamp and then by ESPN’s sequence number. A tick takes the score and clock of "
          "the last record at or before its second. In-play ticks are those after a game’s first record and before its End Game record."),
    ("p", "Models. All fitted models are logistic regressions on standardized inputs with scikit-learn’s default L2 penalty (C=1), trained on a panel with 1 game state per "
          "scoring event (⟦ld_train_games⟧ training games). Elo ratings start at 1500 in 2020-21 and carry over between seasons. The closed-form inputs are the lead divided by "
          "the square root of the seconds remaining and the Elo difference multiplied by the square root of the seconds remaining over 2880, with seconds remaining floored at 1. "
          "The tree model is a histogram gradient-boosting classifier with 300 iterations, a learning rate of 0.08, and 31 leaves per tree."),
    ("p", "Events. A scoring event was flagged as high information if it was a 3-point field goal, a 2-point field goal followed within 3 records by a shooting foul and a single "
          "free throw, or any score with less than 3 seconds left in a period; ⟦hi_three⟧ of the ⟦hi_scoring⟧ flagged scoring events were 3-point field goals. The same rules "
          "flagged ⟦hi_nonscoring⟧ nonscoring events (free throws missed in the last minute of the fourth quarter or overtime, technical and flagrant fouls, ejections), which "
          "enter no analysis. Comparisons between kinds of event use the ⟦ev_h3⟧ scoring events that have a price at or after them."),
    ("p", "Game-clock marks. The wall-clock moment at which the clock passed a mark is the time stamp of the first record showing a lower clock, less the difference between "
          "the mark and that record’s clock, and not earlier than the previous record. The end of a break is 1 second before the first record of the next period. The price at a "
          "moment is the last trade at or before it."),
    ("p", "H2. The threshold is the 90th percentile of the absolute difference between price and model over in-play ticks. A post-event window runs from a scoring event’s time "
          "stamp to 60 seconds after it, and its density is the share of its ticks above the threshold; windows without a tick are dropped. Random windows are as many per game "
          "as the game has scoring events, with starts drawn uniformly between the game’s first tick and 60 seconds before its last."),
    ("p", "H3. The price level at an event is the first tick at or after its time stamp. The target is the model’s probability at the first tick at least 1 second after the "
          "stamp (definition A) or the price at the first tick at least 300 seconds after it (definition B). The half-life is the time from the stamp to the first tick at or "
          "beyond the midpoint between level and target, within 300 seconds."),
    ("p", "H4. The event trigger takes every tick in the 30 seconds after a scoring event at which price and model differ by more than the H2 threshold; the divergence trigger "
          "takes every in-play tick that does. The rule bets toward the model: it sells the home side when the price is above the model and buys it otherwise. Exit is at the "
          "first tick at least 1, 5, or 10 minutes after entry, or at or after the next scoring event, and at the game’s last tick failing that. A hit is a positive profit "
          "before the fee; the fee is 0.005 per share."),
    ("h2", "Checks on the Primary Test"),
    ("table", "s_series"),
    ("table", "s_robust"),
    ("h2", "Simulation of the Test"),
    ("p", "Table S⟦TS_s_sim⟧ gives the rejection rate of the series-level test under each simulation design. The conditional sign-flip design keeps the 15 series, their tick "
          "counts, and the size of each series’ residual and re-signs the residuals. The resampling designs draw games, with their tick counts, into the real structure of 15 "
          "series and add a normal series effect, set in turn to its estimate, to zero, and to the value that reproduces the observed standard error. Variance components were estimated by a one-way analysis of variance of the "
          "85 game means (method of moments). With those components (a correlation of ⟦icc_series⟧ between game means within a series) the observed standard error lies in the "
          "upper part of the simulated distribution, so the designs that use them have smaller minimum detectable effects of their own, and the design calibrated to the observed "
          "standard error requires a within-series correlation several times the estimate. Of the ⟦hist_n_post⟧ earlier postseasons taken singly, ⟦hist_rej0⟧ rejected a zero "
          "difference between the 2 models (pooled difference ⟦hist_delta⟧); 4 of those postseasons are in the models’ training data."),
    ("table", "s_sim"),
    ("h2", "Fixed-Horizon Comparison"),
    ("table", "s_hz_dm"),
    ("table", "s_hz_enc"),
    ("h2", "Weighting of Observations"),
    ("table", "s_weight"),
    ("h2", "Decomposition of the Primary Difference"),
    ("p", "In the 2 Finals games that account for more than the whole net difference, the market and v1 were on the same wrong side of 0.5 for ⟦wrong_lo⟧% to ⟦wrong_hi⟧% of "
          "ticks, and v1 was the more extreme (Brier ⟦fin4_model⟧ and ⟦fin5_model⟧ vs ⟦fin4_market⟧ and ⟦fin5_market⟧ for the market). The Murphy decomposition placed "
          "most of the difference in resolution (market ⟦mu_res_m⟧ vs v1 ⟦mu_res_v⟧ at 20 equal-width bins) and the rest in reliability (⟦mu_rel_m⟧ vs ⟦mu_rel_v⟧); the share "
          "attributed to resolution varied from ⟦sh_min⟧% to ⟦sh_max⟧% over 10 to 50 bins. In the fourth quarter, with ticks grouped into 8 bands of score difference and "
          "compared with the win rates of the same bands in the training and test seasons, v1’s mean absolute error was ⟦cal_ratio⟧ times the market’s (⟦cal_v1⟧ vs ⟦cal_mk⟧) "
          "and v2’s (⟦cal_v2⟧) ⟦cal_v2r⟧ times. These are tick-level descriptions."),
    ("h2", "Heterogeneity, Lineage of the Sample, and Completeness of the Trade Record"),
    ("p", "The contrast between restored and other games (⟦het_con⟧; 95% CI ⟦het_con_lo⟧ to ⟦het_con_hi⟧) arises mostly because the market scored worse in the restored games "
          "(Brier ⟦het_mk_rest⟧ vs ⟦het_mk_orig⟧; v1 ⟦het_md_rest⟧ vs ⟦het_md_orig⟧). The 2 contrasts that could separate contract generation from playoff round did not reject "
          "(⟦P_het_round⟧ and ⟦P_het_gen⟧). The lowest third of games by trading volume shows a market advantage on its own (Table S⟦TS_s_het⟧), 1 of 12 subsets examined. The "
          "⟦rec_pre_n⟧ markets opened before the scan began fall short of the platform’s reported volume by up to ⟦rec_pre_max⟧%, in step with the days they had been open, as "
          "trading before tip-off outside the scanned period would produce."),
    ("table", "s_het"),
    ("table", "s_het_con"),
    ("table", "s_lineage"),
    ("table", "s_recon"),
    ("h2", "H2 (Disequilibrium)"),
    ("table", "s_h2"),
    ("h2", "H3 (Reaction Speed)"),
    ("p", "With the closed-form model as the reference, the definition A contrast was ⟦ref_h3a⟧ seconds (⟦P_ref_h3a⟧). Controlling for the model-implied size of the event left "
          "⟦h3_jump_fg_lo⟧% (definition A) and ⟦h3_jump_fg_hi⟧% (definition B) of the field-goal contrast (Table S⟦TS_s_h3⟧), so the size of the event in a linear control does not "
          "account for it; Tables S⟦TS_s_h3_tgt⟧ and S⟦TS_s_h3_path⟧ show that it arises after the first reaction."),
    ("table", "s_h3"),
    ("table", "s_h3_tgt"),
    ("table", "s_h3_path"),
    ("table", "s_align"),
    ("figcap", 1, "half_life", "Cumulative distribution of the half-life of the market’s response to scoring events, for high-information and other scoring events, under "
                               "definitions A and B. Dots mark medians."),
    ("figcap", 2, "paths", "Mean price path around 3-point and 2-point field goals, signed toward the scoring team and divided by its own level 120 seconds after the "
                           "play-by-play time stamp. Bands are pointwise 95% intervals from a bootstrap over series."),
    ("h2", "H4 (Tradability)"),
    ("table", "s_h4_v1"),
    ("table", "s_h4_cf"),
    ("table", "s_h4_ctrl"),
    ("h2", "Sensitivity to the Clock Rule"),
    ("table", "s_clock"),
]
