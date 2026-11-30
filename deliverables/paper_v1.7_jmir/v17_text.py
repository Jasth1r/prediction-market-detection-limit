# -*- coding: utf-8 -*-
"""Text of the v1.7 manuscript: a language-only revision of v1.6.

Structure, tables, figures, numbers, citations, and every claim are those of v1.6. Only the prose was
rewritten, toward the register of the author's own English (TOEFL 100, GRE Analytical Writing 3.0):
shorter sentences with one idea each, common academic words instead of idioms ("told apart",
"in hand", "bracket"), no semicolon or colon used for rhetorical effect outside the statistics in
parentheses, and no aphoristic contrasts. check_v17.py verifies that every ⟦key⟧ and {{cite}} of
v1.6 is still present in the same section. Table captions and notes (v16_tables.py) are unchanged.
Blocks: ("h1"|"h2", text)  ("p", text)  ("table", id)  ("figcap", n, figure key, caption)  ("abbr", [...])
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.6_jmir"))
from v16_text import RUNNING, AUTHORS, AFFILIATIONS, CORRESPONDING, KEYWORDS, REFS, TITLE   # noqa: F401  (unchanged)

ABSTRACT = [
    ("Background", "Prediction-market prices are often compared with statistical models. In-play markets allow this with tick-level data, but a price series adds "
     "observations without adding independent outcomes. We found no report of how large a difference 1 postseason of such data can detect."),
    ("Objective", "We aimed to measure how the unit of resampling changes the result of an in-play market-versus-model comparison, how large a difference such a design "
     "can detect, and how the measured market advantage depends on the benchmark model and the weighting of observations."),
    ("Methods", "This retrospective study compared Polymarket in-play prices for all ⟦games⟧ games of the 2026 National Basketball Association playoffs (⟦ticks⟧ "
     "price ticks; 15 series) with a logistic win-probability model specified before we retrieved price data. The outcome was the mean per-tick difference in Brier score "
     "(model minus market). We estimated it with a tick-level bootstrap and with game-level and series-level cluster inference (wild cluster bootstrap-t). We computed the "
     "minimum detectable effect at 80% power and checked the test by simulation. Exploratory analyses repeated the comparison for 7 other benchmarks, 3 weightings, "
     "and 5 fixed horizons, with paired tests between benchmarks. Three hypotheses about price dynamics were secondary outcomes."),
    ("Results", "The market’s Brier advantage over the pre-specified model was ⟦eff4⟧ (tick-level 95% CI ⟦t_lo4⟧ to ⟦t_hi4⟧). The series-level interval was ⟦s_x0⟧ times "
     "as wide (⟦s_lo4⟧ to ⟦s_hi4⟧; ⟦P_s⟧). The series-level minimum detectable effect was ⟦mde3⟧ (⟦mde_loso_lo3⟧ to ⟦mde_loso_hi3⟧ with any 1 series left out), or "
     "⟦mde_skill⟧% of the market’s skill over the base rate (⟦mde_skill_ge⟧% and ⟦mde_skill_gc⟧% under 2 other weightings). In simulations without the symmetry "
     "assumption, the test rejected a true null in ⟦pw_size_lo⟧% to ⟦pw_size_hi⟧% of replicates (⟦pw_size_stress⟧% in a skewed stress case). At the tick level, the market "
     "was ahead of ⟦ld5_tick_mkt⟧ of ⟦ld5_n⟧ in-game benchmarks and behind ⟦ld5_tick_model⟧. At the series level, none differed significantly from the market, "
     "but a closed-form model was better than the pre-specified model by ⟦pm_v1_s2⟧ (⟦P_pm_v1_s2⟧). Sampling the game clock evenly instead of at trades moved the "
     "pre-specified estimate to ⟦gc_v1⟧. The market’s advantage over pre-game forecasts was detected (⟦ld_elo_adv⟧; ⟦P_elo⟧). Two silent errors, an unread exchange "
     "contract and a game clock that ran through stoppages, moved estimates by ⟦err_contract_w⟧ and more than 2 tick-level interval widths, or ⟦err_contract_se⟧ "
     "and ⟦err_clock_se⟧ series-level standard errors."),
    ("Conclusions", "In this sample, the unit of resampling decided significance. With tick-level inference, different benchmarks and weightings gave opposite findings. "
     "With series-level inference, we could rank the models but could not place the market among them. For whole-game comparisons, 1 postseason could detect only a "
     "difference of one-quarter to two-fifths of the market’s skill. Reports should state the resampling unit, the number of clusters, the weighting of observations, and "
     "the difference the design could have detected."),
]

INTRO = [
    ("h1", "Introduction"),
    ("p", "Markets that trade on the outcome of an event are widely used as forecasts. The usual way to judge them is to compare them with a reference forecast on the same "
          "events. Reviews suggest that well-designed markets are hard to beat and that their departures from efficiency are small {{wolfers,sauer}}. Bookmaker odds have been "
          "compared with statistical models over football seasons {{forrest}}, with judgmental and model forecasts for American football {{song}}, with prediction markets and "
          "tipsters {{spann}}, and with 11 published tennis models, among which a rating-based model was the most competitive {{kovalchik}}. It is also common practice to treat "
          "market odds as probabilistic forecasts and to score them with a proper scoring rule {{strumbelj10,gneiting}}."),
    ("p", "These studies use 1 observation per event. In-play markets are different. A single game produces thousands of prices, and every price is scored against the same "
          "final outcome. The number of observations grows, but the number of independent outcomes stays the same. Related fields have described the cost of this. Serial "
          "dependence increases the sampling variance of the Brier score, so intervals computed under independence are too narrow {{wilks,bradley}}. The dependence in "
          "play-by-play data also increases the variance of win-probability estimators {{brill}}. Methods for inference with few clusters are standard in applied econometrics "
          "{{cgm,cm15,mw17}}. The closest published study of in-play prediction markets had tick-level data, but it estimated its regressions with 1 observation per match "
          "{{angelini}}. This avoids the problem, but it does not measure it."),
    ("p", "We did not find any report of how large a difference such a comparison can detect after the unit of inference is corrected. A confidence interval shows which "
          "values are compatible with the data. A minimum detectable effect expresses the same standard error as a property of the comparison. It is the true difference at which a study of "
          "this size would reject the null hypothesis with a given probability {{bloom}}. It adds no evidence about the current sample, and using power calculated after the "
          "study to explain a null result is a known mistake {{hoenig}}. It is a tool for planning. It turns the dependence in tick data into the number of games or series "
          "that a comparison needs before it can answer its question."),
    ("p", "This study started from the same problem in our own analysis. Our first comparison of Polymarket in-play prices with a logistic win-probability model for the "
          "2026 National Basketball Association (NBA) playoffs resampled price ticks as if they were independent, and it found a clear market advantage. In this paper, we "
          "report the same comparison under 3 units of resampling. Our objectives were (1) to measure how the unit of resampling changes the conclusion, (2) to report the "
          "size of difference that a 1-postseason design can detect and the sample that a design with more power would need, and (3) to examine how the measured advantage "
          "depends on the benchmark model and on the weighting of observations. Three other hypotheses about price dynamics were secondary outcomes."),
]

METHODS = [
    ("h1", "Methods"),
    ("h2", "Study Design"),
    ("p", "This was a retrospective observational study of 1 postseason, which ended on June 13, 2026. According to the project’s change records, 4 hypotheses (H1 to H4) and "
          "the form of the benchmark model were written into a requirements document on July 8, 2026, before any price data were retrieved. Later that day, after we had seen "
          "the number of trades per market, we narrowed the scope from the full season to the playoffs. The model was fitted on July 8. It was refitted on July 9 after we "
          "fixed a problem in the training data, and the first market-versus-model comparison was computed on the evening of July 9. The study was not registered with a public "
          "registry, and the project’s version-control history starts on August 27, 2026. Therefore, this timeline cannot be verified independently. We call H1 to H4 and the "
          "benchmark model pre-specified only in this limited sense. The hypotheses were stated in words. The measures for H2 to H4 were fixed in the analysis code on July 9, "
          "the day of the first results, and series-level inference was added on July 31. Everything else is exploratory. This includes clustered inference itself, the "
          "other benchmarks, the alternative weightings, the fixed-horizon tests, the simulations, the paired comparisons, and every added check on H2 to H4. Table 7 lists "
          "each change from the original plan. A script writes every number in this paper into the manuscript from the analysis output files. Implementation details and "
          "supplementary results are in Multimedia Appendix 1."),
    ("h2", "Data Sources and Sample"),
    ("p", "Market data were the on-chain fills of Polymarket’s NBA game-winner contracts. Polymarket used 2 generations of its exchange contracts during the 2026 playoffs, "
          "and we scanned both. The merged record had ⟦sc_trades⟧ trades in ⟦sc_markets⟧ playoff markets. Of these markets, ⟦games⟧ matched a game that was played. The other "
          "⟦sc_unplayed⟧ markets were opened for games that were never played because the series had already ended. ESPN’s schedule lists ⟦espn_n⟧ postseason games between "
          "April 18 and June 13, 2026, and all of them are in the sample. Each fill has the time stamp of its block. The price series records the home-side price of the last "
          "fill in every second in which a trade happened (⟦mticks⟧ price ticks). Game data were ESPN play-by-play records (⟦pbp⟧ events, of which ⟦scoring⟧ were scoring "
          "events)."),
    ("p", "We matched each tick by wall-clock time to the most recent play-by-play event. This event gave the score and the game clock that the models used. The clock was "
          "held at that event’s value until the next event. This rule is exact when the ball is dead. Otherwise, the clock is too high by at most the game-clock time until "
          "the next event (median ⟦clk_gap_med⟧ seconds; 99th percentile ⟦clk_gap_p99⟧ seconds). We checked the 2 time bases against each other with the price series. After "
          "a field goal, ⟦al_fg3_0⟧% (3-point) and ⟦al_fg2_0⟧% (2-point) of the price move measured 2 minutes later were already in the price at the time stamp. "
          "Ten seconds later, these shares were ⟦al_fg3_10⟧% and ⟦al_fg2_10⟧%. This means that a model that reads the score at the time stamp is a few seconds ahead of the "
          "price. Our sensitivity analyses address this head start."),
    ("p", "The analysis sample included only in-play ticks, that is, ticks after the first play-by-play event of a game and before its end. This left ⟦ticks⟧ ticks "
          "(⟦inplay_pct⟧% of all ticks) in ⟦games⟧ games and 15 best-of-7 series (Table 1). Models were trained on a separate set of games from the 2020-21 to 2023-24 "
          "seasons (⟦ld_train_games⟧ games). The 2024-25 season (⟦ld_test_games⟧ games) was held out as a test season."),
    ("table", "sample"),
    ("h2", "Benchmark Models"),
    ("p", "The pre-specified benchmark (v1) was a logistic regression of the home team’s win on its lead, the seconds remaining, and the pre-game Elo rating difference. "
          "Ratings were updated game by game from the 2020-21 season to the end of the 2025-26 regular season (K=15; home advantage of 65 points inside the rating update). "
          "They were then held at those values for the 2026 playoffs. Every row is written from the home team’s side, so the fitted intercept includes home advantage. The "
          "model has no interaction terms. This was a stated simplification, because the value of a lead should increase as time runs out. A variant (v2) adds 1 term, "
          "lead × seconds remaining. We named this term as the alternative to the simplification before the first comparison. However, the model itself was fitted on July 31, "
          "2026, after the first results."),
    ("p", "For the exploratory comparison, we added 6 benchmarks. They were trained on the same seasons with the same estimator settings. Two were pre-game forecasts: the "
          "Elo difference alone and the market’s own last price before tip-off, held fixed. One used lead and clock but no Elo. Two were built on the lead divided by the "
          "square root of the time remaining, which is the functional form implied by a Brownian-motion model of the score {{stern}}. In the first of these, Elo entered as "
          "in v1 (the closed-form shape). In the second, Elo was scaled by the square root of the time remaining (the closed-form model). The last benchmark was "
          "gradient-boosted trees on the 3 inputs of v1, a flexible method that is often used for win probability {{lock}}. We did not tune the tree model, and it scored "
          "worse than v1 on the test season. It is shown in Table 3, but it is not counted among the ⟦ld5_n⟧ in-game benchmarks discussed in the text."),
    ("h2", "Outcomes"),
    ("p", "The primary outcome (H1) was the mean per-tick difference in Brier score {{brier}} between the benchmark and the market (benchmark minus market). A positive value "
          "favors the market. The pre-specified estimand gives every tick the same weight. However, a tick exists only when a trade happens, so the weights depend on trading "
          "activity. For this reason, we report 2 other weightings as exploratory analyses. In the first, games are weighted equally. In the second, there is 1 observation "
          "for every 10 seconds of regulation game clock, scored with the last trade price at that moment. A Murphy decomposition {{murphy}} of the primary difference is "
          "given in Multimedia Appendix 1."),
    ("p", "The secondary hypotheses were as follows. H2 (disequilibrium): moments when the price and the model differ by more than the 90th percentile of their absolute "
          "difference happen more often just after key in-game events than at random points in a game. H3 (reaction speed): the price updates continuously, but the model "
          "updates only at scoring events, and this difference explains the market’s apparent lead and its overshoot. H4 (tradability): when the price and the model differ "
          "by more than that threshold, a rule that bets on the price moving back toward the model has a hit rate above 50% and a positive average profit per trade. The "
          "measures fixed in the analysis code were as follows. For H2, we compared the share of ticks above the threshold in the 60 seconds after scoring events with the "
          "same share in an equal number of randomly placed windows. For H3, we measured the time the price needed to move halfway from its level at a scoring event to a "
          "target. We compared this time between high-information scoring events (mostly 3-point field goals) and other scoring events. The target was the model’s "
          "probability just after the event (definition A) or the price 300 seconds later (definition B). For H4, we ran the rule under 2 triggers and 4 holding periods, "
          "and we calculated profit before and after a 0.5% fee."),
    ("h2", "Statistical Analysis"),
    ("p", "We evaluated each estimate under 3 units of resampling: the tick (an ordinary bootstrap that treats ticks as independent), the game, and the playoff series. For "
          "clustered inference, we used the cluster-robust standard error with the finite-cluster correction (CR1) and the wild cluster bootstrap-t with the null hypothesis "
          "imposed {{cgm}}. We used Rademacher weights and, in parallel, 6-point weights {{webb}}, because series of 4 to 7 games give clusters of different sizes {{mw17}}. "
          "Analyses of the playoff sample used 9999 bootstrap replicates. We obtained cluster-level confidence intervals by inverting the same test, so an interval and its "
          "P value always agree. We use the series as the primary unit because it is the more conservative of the 2 cluster units. The game level is reported next to it. "
          "We report the effective number of clusters {{carter}} under the 2 assumptions that give its lower and upper limits. To check the primary test, we enumerated all "
          "32,768 sign patterns, ran a t test on the 15 series means, and re-estimated the result with each series and each team left out in turn. Tests were 2-sided at the "
          "5% level with no adjustment for multiple comparisons. The exploratory analyses include well over 100 tests, so their P values are only descriptive."),
    ("p", "The minimum detectable effect at 80% power was the CR1 standard error multiplied by the sum of the 97.5th and 80th percentiles of the t distribution with G−1 "
          "degrees of freedom, where G is the number of clusters {{bloom}}. For 15 clusters, it is ⟦mde_x_half⟧ times the half-width of a t interval, so it contains no "
          "information that the interval does not have. We use it to describe what a comparison of this size could have detected. We give sample sizes for stated effect "
          "sizes, not for the observed estimate {{hoenig}}. We show the uncertainty of the minimum detectable effect in 2 ways. The first is the range implied by a "
          "chi-square distribution on G−1 degrees of freedom, which assumes normal cluster totals. The second is the range we get when each series is left out in turn. "
          "The minimum detectable effect belongs to a comparison, not to a sample, because the difference between 2 forecasts has more noise when the forecasts are "
          "less similar. Therefore, we tested differences between benchmarks directly, as paired differences on the same observations. We tested differences between "
          "weightings as differences between 2 estimates over the same series (cluster jackknife)."),
    ("p", "We checked the test by simulation in 3 ways (Multimedia Appendix 1). First, we randomly changed the sign of each series’ residual. This method shares the test’s "
          "own assumption of sign symmetry. Second, we resampled games into the real structure of 15 series and added a series effect. This method does not assume symmetry, "
          "and it included a skewed, heavy-tailed stress case on purpose. Third, we used the real series of ⟦hist_n_post⟧ earlier postseasons (⟦hist_series⟧ series). "
          "There, we compared v1 with the closed-form model and treated the pooled difference as the truth."),
    ("p", "In the fixed-horizon analysis, we scored the market and 3 models once per game at 5 moments. Three were the ends of the 3 breaks in regulation, when the score and "
          "clock do not change and the price has had minutes to settle. The other 2 were the moments when the clock passed 6:00 and 2:00 in the fourth quarter. At each "
          "horizon, we tested the mean Brier difference with the method of Diebold and Mariano {{dm}}. We also ran a forecast-encompassing regression {{fair}} of the outcome "
          "minus the price on the model minus the price. Its coefficient is 0 if the model adds nothing to the price and 1 if the price adds nothing to the model. For H2, "
          "the comparison windows are a random draw, so we recomputed the estimate and the test over ⟦h2_draws⟧ redraws."),
    ("h2", "Ethical Considerations"),
    ("p", "The study used public blockchain transaction records and public sports statistics. We did not recruit human participants, and we did not identify or profile any "
          "individual trader."),
]

RESULTS = [
    ("h1", "Results"),
    ("h2", "Primary Outcome Under 3 Units of Resampling"),
    ("p", "Over ⟦ticks⟧ in-play ticks, the market’s Brier score was ⟦mbrier4⟧ and the v1 model’s was ⟦modbrier4⟧, a difference of ⟦eff4⟧. Resampling ticks gave a 95% CI of "
          "⟦t_lo4⟧ to ⟦t_hi4⟧, which clearly excludes zero (Table 2; Figure 1). With games as clusters, the interval was ⟦g_x⟧ times as wide, and with series it was ⟦s_x⟧ "
          "times as wide. Both intervals include zero (⟦P_g⟧ and ⟦P_s⟧). In terms of variance, the series-level standard error implies a design effect of about ⟦deff_s⟧. "
          "In other words, for this estimate the ⟦ticks⟧ ticks have about the same information as ⟦neq_s⟧ independent ticks. The v2 model showed the same pattern. The exact "
          "test over all sign patterns and the t test on series means agreed (P=⟦exact_p⟧ and P=⟦im_p⟧)."),
    ("p", "The estimate was the net result of ⟦gpos4⟧ from ⟦npos⟧ games in which the market was ahead and ⟦gneg4⟧ from ⟦nneg⟧ games in which the model was ahead (Figure 2; "
          "sign test ⟦P_sign⟧). Two games of the Finals had ⟦top2_w⟧% of the ticks and ⟦top2_gross⟧% of the positive side. Together, these 2 games contributed more than the "
          "whole net difference. Three series accounted for ⟦top3_var⟧% of the series-level variance, and the Finals alone accounted for ⟦fin_var⟧% (Multimedia Appendix 1). "
          "When each series was left out in turn, the estimate ranged from ⟦loso_eff_lo⟧ to ⟦loso_eff_hi⟧. When each team was left out, it ranged from ⟦loto_sas⟧ to "
          "⟦loto_hou⟧. None of these versions rejected the null hypothesis."),
    ("table", "units"),
    ("figcap", 1, "forest", "Brier score difference between each of the 2 models and the market under tick-level and series-level resampling. Series-level intervals were "
                            "obtained by inverting the wild cluster bootstrap-t. Filled markers show intervals that exclude zero."),
    ("figcap", 2, "per_game", "Per-game Brier score difference (v1 minus market) for the ⟦games⟧ games, sorted. Three games are labeled: the 2 Finals games that together "
                              "contribute more than the whole net difference, and the game with the largest difference in favor of the model."),
    ("h2", "Detection Limit"),
    ("p", "At the series level, the minimum detectable effect for the primary outcome was ⟦mde4⟧, which equals ⟦mde_skill⟧% of the market’s skill over the base rate "
          "(⟦mkt_skill⟧ in Brier units). This percentage applies to the tick-weighted estimand. Under the 2 other weightings in Table 5, both the standard error and the "
          "market’s skill are different, and the percentage was ⟦mde_skill_ge⟧% and ⟦mde_skill_gc⟧%. So, for a whole-game comparison, this sample could detect a difference "
          "of one-quarter to two-fifths of the market’s skill. When each series was left out in turn, the minimum detectable effect ranged from ⟦mde_loso_lo⟧ to "
          "⟦mde_loso_hi⟧. The normal-theory range was ⟦mde_lo3⟧ to ⟦mde_hi3⟧, and with the cluster jackknife standard error it was ⟦mde_jack4⟧. If the standard error falls with the square root of the number of series, a "
          "difference of 0.010 would need about ⟦need_010⟧ series (roughly ⟦need_010_games⟧ games). A difference of one-tenth of the market’s skill (⟦tenpct⟧) would need "
          "about ⟦need_10pct⟧ series, and a difference of 0.005 would need about ⟦need_005⟧."),
    ("p", "Without the symmetry assumption, the test stayed close to its nominal level (Figure 3; Multimedia Appendix 1). When there was no true difference, it rejected in "
          "⟦pw_size_lo⟧% to ⟦pw_size_hi⟧% of replicates across the 3 resampling designs and in ⟦hist_size⟧% on the earlier postseasons. In the skewed, heavy-tailed stress "
          "case, it rejected in ⟦pw_size_stress⟧%. The formula for the minimum detectable effect was slightly optimistic. When the true difference was set at each design’s "
          "own minimum detectable effect, the resampling designs rejected in ⟦pw_own_lo⟧% to ⟦pw_own_hi⟧% of replicates instead of 80%, and the earlier postseasons gave "
          "⟦hist_pw_mde⟧%. With games as clusters, the test rejected a true null in ⟦gl_size_ind⟧% of replicates when games were independent. It rejected in ⟦gl_size_i⟧% "
          "with the estimated series effect (a within-series correlation of ⟦icc_series⟧, which is not itself detectable; ⟦P_icc⟧), and in ⟦gl_size_cal⟧% with the larger "
          "effect needed to reproduce the observed series-level standard error."),
    ("figcap", 3, "power", "Power of the series-level wild cluster bootstrap-t. The figure shows the analytic curve behind the minimum detectable effect and simulated "
                           "rejection rates (10,000 replicates per point) under 2 designs: the conditional sign-flip design, and a design with series and game components that "
                           "does not assume sign symmetry and is calibrated to the observed standard error."),
    ("h2", "Dependence on the Benchmark Model"),
    ("p", "Table 3 repeats the comparison for ⟦ld_n⟧ benchmarks. If we read them as a tick-level analysis would, the in-game benchmarks disagree. Of the ⟦ld5_n⟧, the market "
          "was ahead of ⟦ld5_tick_mkt⟧ and behind ⟦ld5_tick_model⟧, all with tick-level intervals that excluded zero. Against the closed-form model, the difference was "
          "⟦ld_stern2_adv⟧ (tick-level 95% CI ⟦ld_stern2_tlo⟧ to ⟦ld_stern2_thi⟧). By the tick-level standard, this model advantage is as clear as the market’s advantage "
          "over v1. At the series level, none of the ⟦ld5_n⟧ differed significantly from the market (P≥⟦ld5_p_min⟧), and their minimum detectable effects were "
          "⟦ld5_mde_min⟧ to ⟦ld5_mde_max⟧."),
    ("p", "However, the benchmarks could be distinguished from each other (Table 4). On the same ticks, the closed-form model was better than v1 by ⟦pm_v1_s2⟧ (95% CI "
          "⟦pm_v1_s2_ci⟧; ⟦P_pm_v1_s2⟧) and better than v2 by ⟦pm_v2_s2⟧ (⟦P_pm_v2_s2⟧). The difference between v1 and v2 was not significant (⟦P_pm_v1_v2⟧). Two in-game "
          "models give highly correlated forecasts. Because of this, the difference between them has much less noise than the difference between either model and the "
          "market. Their minimum detectable effects were ⟦pm_v1_s2_mde⟧ and ⟦pm_v2_s2_mde⟧, compared with ⟦mde3⟧ for the market and v1. A difference of 0.010 between v1 "
          "and the closed-form model would need about ⟦pm_need_010⟧ series, and a difference of 0.005 would need about ⟦pm_need_005⟧. So this design could rank the models, "
          "but it could not place the market among them. The ranking was the same as the order of their Brier scores on the held-out season (⟦ld_stern2_test⟧ for the "
          "closed-form model, ⟦ld_v2_test⟧ for v2, and ⟦ld_v1_test⟧ for v1). Under game-clock weighting, the same differences were smaller, and none reached the 5% level "
          "(closed-form model vs v1: ⟦gc_pm_v1_s2⟧; ⟦P_gc_pm_v1_s2⟧)."),
    ("p", "The design did detect a market advantage when the advantage was large. Against the 2 forecasts that use no in-game information, the market was ahead by "
          "⟦ld_elo_adv⟧ and ⟦ld_pre_adv⟧. The series-level test rejected both (⟦P_elo⟧ and ⟦P_pre⟧), with minimum detectable effects of ⟦ld_elo_mde⟧ and ⟦ld_pre_mde⟧. The "
          "benchmarks in which the clock interacts with other inputs, such as v2 and the closed-form model, depend on how the clock is assigned to a tick. We used 2 rules. The first holds the clock at the last event. "
          "The second runs it down between events but does not let it go below the next event’s clock. These 2 rules make errors in opposite directions. They gave "
          "⟦ld_v2_adv⟧ and ⟦cl_v2⟧ for v2, and ⟦ld_stern2_adv⟧ and ⟦cl_stern2⟧ for the closed-form model. When we showed the models each event 5 seconds late, the results "
          "were ⟦lag_v1⟧ for v1 and ⟦lag_stern2⟧ for the closed-form model. A 5-second delay removes only part of the head start, because about two-fifths of the price "
          "move is complete by then."),
    ("table", "benchmarks"),
    ("table", "paired"),
    ("h2", "Dependence on the Weighting of Observations"),
    ("p", "Table 5 repeats the comparison under 3 weightings (Figure 4). When games were weighted equally, the v1 difference moved from ⟦eff4⟧ to ⟦ge_v1⟧. When the game "
          "clock was sampled evenly, it moved to ⟦gc_v1⟧, and none of the 4 models was behind the market in point estimate. None of the 12 differences was significantly "
          "different from zero (P values from ⟦est_p_min⟧ to ⟦est_p_max⟧)."),
    ("p", "The 2 steps are different in kind. The step between games was small and was not significant (⟦w_ge_v1⟧ for v1; t=⟦w_ge_t⟧), although tick counts do follow outcomes. "
          "The pre-game favorite lost ⟦fav_lost_n⟧ of ⟦games⟧ games (⟦fav_lost_g⟧%), and those games had ⟦fav_lost_t⟧% of the ticks. This is why the fixed pre-game price "
          "scores worse than the base rate over ticks (⟦pre_tick⟧ vs ⟦base_tick⟧) but better over games (⟦pre_game⟧ vs ⟦base_game⟧). It is also why the 2 pre-game "
          "forecasts in Table 3 seem to have no skill. The step within games was significant. With games weighted equally in both cases, sampling at trades instead of at "
          "even clock intervals increased the model-minus-market difference by ⟦w_in_v1⟧ for v1 (⟦P_w_in_v1⟧) and by ⟦w_in_s2⟧ for the closed-form model (⟦P_w_in_s2⟧). "
          "Dropping the ticks at which the clock was stopped did not remove this effect (⟦w_run_share⟧% of ticks remain; v1 ⟦w_run_v1⟧). Reading the price 5 or 10 "
          "seconds after the clock marks did not remove it either (v1 ⟦gcl5_v1⟧ and ⟦gcl10_v1⟧). Trades happen more often at moments when the market does relatively "
          "better than the models. Together, the 2 steps moved the v1 estimate by ⟦w_all_v1⟧, but this total shift was not significant (t=⟦w_all_t⟧; ⟦P_w_all⟧)."),
    ("table", "estimands"),
    ("figcap", 4, "estimands", "Brier difference from the market for 4 models under 3 weightings of the observations, with series-level 95% intervals obtained by "
                               "inverting the wild cluster bootstrap-t."),
    ("h2", "Fixed-Horizon Comparison"),
    ("p", "When we scored each forecaster once per game, the detection limit depended strongly on the horizon (Multimedia Appendix 1). As a share of the market’s skill at "
          "each horizon, the minimum detectable effect was ⟦hzs_q1⟧ at the end of the first-quarter break, ⟦hzs_half⟧ at half-time, ⟦hzs_q3⟧ at the end of the "
          "third-quarter break, and ⟦hzs_6⟧ and ⟦hzs_2⟧ with 6:00 and 2:00 left. So early horizons are not more sensitive than the whole-game mean, but late horizons are "
          "several times more sensitive. At the 3 breaks, none of the 9 Brier differences was significantly different from zero (P values from ⟦hz_brk_p_min⟧ to "
          "⟦hz_brk_p_max⟧). In the encompassing regression, the weight on the model was ⟦hz_b_lo⟧ to ⟦hz_b_hi⟧, and it was not significantly different from either 0 or 1 "
          "(P≥⟦hz_brk_enc_p⟧). With 2:00 left, v1 was worse than the market by ⟦hz120_v1⟧ (⟦P_hz120_v1⟧), and the closed-form model was better than the market by "
          "⟦hz120_s2_abs⟧ (⟦P_hz120_s2⟧). When the price was read 10 seconds later, it was still better than v1 (⟦hz120l_v1⟧; ⟦P_hz120l_v1⟧), and it was no longer worse "
          "than the closed-form model (⟦hz120l_s2⟧; ⟦P_hz120l_s2⟧). A fair comparison lies between these 2 readings. The first gives the model a score "
          "that the price has not yet absorbed. The second gives the market 10 seconds of the game. These ⟦hz_n_tests⟧ tests are not adjusted for multiple comparisons."),
    ("h2", "Secondary Outcomes"),
    ("p", "Table 6 shows the quantities for the 4 hypotheses as they were measured. H2 was not detected. Over ⟦h2_draws⟧ redraws of the random comparison windows, the mean "
          "difference was ⟦h2_mean4⟧. The test rejected in ⟦h2_rej⟧% of redraws, with P values from ⟦p_h2min⟧ to ⟦p_h2max⟧. The single seed fixed in the code gave "
          "⟦P_h2seed⟧ on this sample and ⟦P_h2seed77⟧ on an earlier sample that was missing 8 games. Therefore, a single draw should not be treated as a result. We also used "
          "a comparison that is not drawn at random, namely all other in-play time of the same game. Against it, the difference was ⟦h2_fix⟧ (95% CI ⟦h2_fix_ci⟧; "
          "⟦P_h2_fix⟧), with a minimum detectable effect of ⟦h2_fix_mde⟧. With the closed-form model as the reference, the mean over redraws was the same "
          "(⟦ref_h2_mean⟧), and ⟦ref_h2_rej⟧% of redraws rejected. In other words, the estimate did not change, but its precision did."),
    ("p", "H3 as measured was a difference in half-life, and it was detected under both definitions: ⟦h3a_eff⟧ seconds (⟦P_h3a⟧) and ⟦h3b_eff⟧ seconds (⟦P_h3b⟧). Under "
          "definition B with free throws removed, it was ⟦h3b_fg⟧ seconds (⟦P_h3b_fg⟧). However, its size depended on how far away the target was placed. Between 3-point "
          "and 2-point field goals, there was no difference when the target was 15 seconds after the event (median ⟦tg15_m⟧ seconds for both; ⟦P_tg15⟧). The difference was "
          "⟦tg30⟧ seconds with the target at 30 seconds (⟦P_tg30⟧), ⟦tg60⟧ at 60 seconds, and ⟦tg300⟧ at 300 seconds. Average price paths, each scaled by its own 2-minute "
          "move, showed the same result. Three-point field goals were behind at 5 seconds (⟦path5⟧ of the move; 95% CI ⟦path5_lo⟧ to ⟦path5_hi⟧). They were ahead by "
          "⟦path15⟧ at 15 seconds, with an interval that just included zero (⟦path15_ci⟧), and the 2 paths were at the same level by 30 seconds. So the first reaction was "
          "equally fast for both kinds of event. The difference appeared later in the path, and it became larger with a longer window. Definition A measures something "
          "different. Its target is the model’s level, and the price was ⟦gap_abs⟧ away from that level on average, while a score moved the price by only 2 to 3 cents. As a "
          "result, only ⟦h3a_share⟧% of events reached the midpoint. When we kept the other events as censored, the difference was not detected (⟦P_h3a_rmst⟧). For H3 as "
          "stated, the timing evidence suggests the opposite. The price started to move several seconds after the time stamp, when the model already had the score."),
    ("p", "H4 as written requires a hit rate above 50% and a positive average profit. Two of the 8 specifications met this requirement on point estimates after the fee. "
          "Both used the event trigger, one with a 1-minute hold and one held to the next scoring event. Neither met it when entry was moved from the triggering fill to the "
          "next trade, and none met it after we applied series-level inference. However, 0.5 is not the fair value of the hit rate. In ⟦h4_ag_e⟧% of event-triggered trades, "
          "the rule bet on the side priced below 0.5. For the same entry price, quarter, and holding period, the price moved in the rule’s direction ⟦fair_lo⟧ to "
          "⟦fair_hi⟧ of the time. Hit rates at 5 and 10 minutes were not different from this benchmark (P≥⟦P_fair_long⟧), and hit rates at the 2 shortest holds were higher "
          "than it (P≤⟦P_fair_short⟧). With the closed-form model as the reference, the result changed. All ⟦ref_h4_written⟧ specifications met the criterion as written, "
          "and ⟦ref_h4_met⟧ met it with inference. Two mechanical sources of profit explain this. A rule that bets against price moves collects bid-ask bounce on the "
          "triggering fill. Also, a model that reads the score at the time stamp trades ahead of the price. With entry at the next trade, ⟦ref_h4_next⟧ specifications still "
          "met the criterion with inference. With events shown 5 seconds late, ⟦ref_h4_met_lag⟧ did. With both changes, none did, although net profit stayed above zero in "
          "⟦ref_h4_both_netpos⟧ of the 8 point estimates."),
    ("table", "quantities"),
    ("h2", "Effects of 2 Silent Errors"),
    ("p", "The first data collection read only 1 of the 2 exchange contracts. It found ⟦lin_census⟧ of the ⟦games⟧ games. Of these, ⟦lin_first⟧ had in-play prices and "
          "formed the first analysis sample. The other ⟦add_games⟧ games of the postseason, all in the first round, were missing from that sample, and no error was raised. "
          "On the first ⟦lin_first⟧ games, the estimate as first reported was ⟦orig_eff⟧. Adding back the missing games reduced it to ⟦eff4_old_u⟧. This change is "
          "⟦err_contract_w⟧ times the width of the tick-level interval and ⟦err_contract_se⟧ series-level standard errors. The second error was in the game clock. In "
          "⟦clk_noclock_games⟧ of the restored games, ⟦clk_noclock_ev⟧ play-by-play events had no clock value. This happened because a clock format used in the last minute "
          "of a period was not parsed when those games were added. A tick that followed such an event (⟦clk_noclock_pct⟧% of in-play ticks) was treated as if the game had "
          "just started. In addition, the clock was run down by wall-clock time between events, so it kept running during stoppages. Fixing both clock problems left v1 where it "
          "was (⟦eff4_old⟧ to ⟦eff4⟧). It moved v2 from ⟦v2_old⟧ to ⟦ld_v2_adv⟧ and the closed-form model from ⟦stern2_old⟧ to ⟦ld_stern2_adv⟧. These changes are "
          "⟦err_clock_w⟧ to ⟦err_clock_w_hi⟧ tick-level interval widths and at most ⟦err_clock_se⟧ series-level standard errors. Under the tick-level standard, which "
          "makes the main comparison look decisive, each error would have changed a finding. Under the series-level standard that we recommend in this paper, neither error "
          "changed a finding."),
    ("p", "The restored games were different from the others. The difference was ⟦het_rest⟧ over the ⟦add_games⟧ restored games and ⟦het_orig⟧ over the other "
          "⟦lin_first⟧ (contrast ⟦het_con⟧; ⟦P_het⟧; ⟦P_het_ge⟧ with games weighted equally). This contrast is 1 of ⟦het_n_con⟧ that we examined, and it is not adjusted. "
          "Contract generation, playoff round, and date divide the sample in almost the same way, so the contrast cannot be attributed to any one of them (Multimedia Appendix 1). The "
          "trade record matched Polymarket’s published volume to within ⟦rec_in_tol⟧ in each of the ⟦rec_in_n⟧ markets that opened inside the scanned period."),
    ("table", "deviations"),
]

DISCUSSION = [
    ("h1", "Discussion"),
    ("h2", "Principal Findings"),
    ("p", "We found 4 main results, and all of them are about this sample. First, the unit of resampling decided significance. When we resampled series instead of ticks, "
          "the interval for the same estimate was ⟦s_x0⟧ times as wide, and the wider interval included zero. Most of this widening was already present at the game level "
          "(⟦g_x0⟧-fold). Second, the wider interval is not evidence that the market has no advantage over the pre-specified model. For a whole-game comparison, the design "
          "could detect only a difference of one-quarter to two-fifths of the market’s skill, depending on how observations were weighted. This limit depends on the "
          "comparison and the estimand, not only on the sample. For late-game horizons it was several times smaller, and for 2 models compared with each other it was less "
          "than half as large."),
    ("p", "Third, the second result explains what the design could and could not rank. At the tick level, the choice among ⟦ld5_n⟧ in-game benchmarks gave either a market "
          "advantage or a model advantage, and each one looked decisive. At the series level, the closed-form model was significantly better than the pre-specified model, "
          "but the market could not be placed relative to either of them. So the main comparison could never answer the question it was designed for. However, the same "
          "data could answer another question that the study was not designed for, namely which model is better. Fourth, the weighting of observations moved the estimate by "
          "an amount of similar size to the choice of benchmark. Within games, sampling prices at trades instead of at even intervals of game clock increased the measured "
          "market advantage, and the increase was statistically significant. This is because trades happen more often at moments when the market does relatively better. An estimand defined on ticks has this weighting built in, and a report should "
          "say so."),
    ("p", "The secondary outcomes showed the same pattern on a smaller scale. Each detection needed as much care as each null result. The half-life difference was real as "
          "measured, but it was not a difference in the first reaction. The trading rule passed with a better reference model, and it failed again after we removed 2 "
          "mechanical sources of profit. The disequilibrium test gave opposite answers on different draws of its comparison windows. Three choices in our own pipeline changed "
          "tick-level results without any visible sign. These were which exchange contract was read, how the game clock was assigned to a tick, and where the random windows "
          "fell."),
    ("h2", "Comparison With Prior Work"),
    ("p", "Studies that compare markets with models at the match level {{forrest,song,spann,kovalchik}} do not have this problem, and the closest in-play study reduced its "
          "data to 1 observation per match {{angelini}}. Our results measure what happens when this step is not taken. They agree with related fields, which predict "
          "that dependence widens intervals for Brier scores {{wilks}} and for win-probability estimators {{brill}}. Our contribution is the size of the effect in a "
          "market-versus-model comparison and a statement of what such a design can detect. The literature on few clusters {{cgm,cm15,mw17}} does not address this, because "
          "it focuses on the rejection rate. The validity of the wild bootstrap with this few clusters depends on homogeneity conditions across clusters {{canay}}. For this "
          "reason, we checked its rejection rate under data-generating processes that do not assume these conditions. The benchmark comparison is consistent with the "
          "Brownian-motion model of score progress {{stern}}. A model with that functional form was significantly better than the logistic model on this sample, and it "
          "also had the better Brier score on the held-out season. Work on over- and underreaction to in-play events {{choi}} gives a reason to expect the disequilibrium that H2 tested. Our H2 "
          "result is a non-detection limited by power, and it does not refute the hypothesis."),
    ("h2", "Limitations"),
    ("p", "The study is retrospective and covers 1 platform, 1 sport, and 1 postseason. Every statement about what can be detected is a statement about this sample. The "
          "small sample was our choice. The regular season traded on the same contracts and can be recovered with the same method, but we narrowed the scope to the playoffs "
          "before the analysis started. The pre-specification cannot be verified from version-control history, and series-level inference was not part of it. Everything "
          "labeled exploratory was chosen after the results were known. This applies to the results in the abstract on benchmarks, weightings, and paired comparisons as "
          "much as to the re-analysis of H4. Series are not independent clusters. Sixteen teams play in the 15 series, and 7 of the series include a finalist, but we did not "
          "compute intervals that are robust to dependence through teams. Three series contribute most of the variance used to build the standard error. Therefore, the "
          "minimum detectable effect is itself uncertain, and the simulations suggest that its formula overstates power by a few percentage points. These simulations "
          "resample this postseason or compare 2 models on earlier postseasons, and the earlier record lacks the deciding game of ⟦hist_short⟧ series. Neither is an "
          "independent replication. Ratings were fixed before the playoffs, which is a disadvantage for every benchmark that uses them."),
    ("p", "Prices are last fills, not midquotes. A Roll-type estimate from the autocovariance of price changes puts the half-spread at about ⟦roll_c⟧ cents. This adds about "
          "⟦roll_add⟧ to the market’s Brier score, which is small compared with the differences reported here. Its effect on a rule that bets against price moves is larger, "
          "and we addressed it above. The models read the score at the play-by-play time stamp, and the price follows it by several seconds. This favors the models in every "
          "tick-level comparison. The 5-second and 10-second sensitivity analyses give limits for this effect, but they do not correct it. We re-implemented the analysis "
          "code for the corrected sample and validated it against the published values of the first sample. One supporting check in the first analysis, a comparison of "
          "half-lives within cells of game time and trading density, could not be reproduced in its original form, and we do not rely on it. We did not compute a "
          "logarithmic score. In 1 game, ⟦leak_ticks⟧ ticks with time stamps after the final buzzer remain in the sample because some events were recorded late. Removing "
          "them does not change any reported digit."),
    ("h2", "Conclusions"),
    ("p", "In this sample, 3 analysis choices decided the answers that a market-versus-model comparison on in-play data gave. The unit of resampling decided whether a difference "
          "was called significant. For a reader of tick-level intervals, the benchmark and the weighting of observations decided how large the difference was and which "
          "direction it pointed. With series as the unit, 1 postseason could rank 2 models, but it could not say whether the market was better than either of them. For a "
          "whole-game comparison, it could detect only a difference of one-quarter to two-fifths of the market’s skill. We recommend that such comparisons report (1) the "
          "resampling unit and the number of clusters, (2) the weights that the estimand gives to different moments of the game, (3) an interval from a test that is valid "
          "for that number of clusters, together with the difference that the comparison could have detected, (4) the contracts or data feeds that were read and how the "
          "clock was assigned, and (5) the result across draws when a comparison group is drawn at random."),
]

BACK = [
    ("h2", "Data Availability"),
    ("p", "The market data are public transaction records of the Polymarket exchange contracts on the Polygon blockchain, and the game data are public ESPN play-by-play "
          "records. The supplementary archive (Multimedia Appendix 2) contains the analysis code, the scripts that rebuild the sample and regenerate every table and figure, "
          "the requirements document and change records that support the pre-specification statement, and the derived result files."),
    ("h2", "Abbreviations"),
    ("abbr", [("CR1", "cluster-robust variance estimator with the finite-cluster correction"), ("H1-H4", "hypotheses 1 to 4"),
              ("MDE", "minimum detectable effect"), ("NBA", "National Basketball Association")]),
    ("h2", "Multimedia Appendix 1"),
    ("p", "Implementation details; checks on the primary test and the contributions of the 15 series; simulation of the test; fixed-horizon comparison; weighting; "
          "decomposition of the primary difference; heterogeneity, lineage of the sample, and completeness of the trade record; the 3 secondary hypotheses in detail; "
          "sensitivity to the clock rule."),
    ("h2", "Multimedia Appendix 2"),
    ("p", "Supplementary archive: analysis code, requirements document and change records, and derived result files."),
]

# ====================================================================================================== Multimedia Appendix 1
APPENDIX = [
    ("h2", "Implementation Details"),
    ("p", "Trades. The record contains the fills from the 2 generations of Polymarket’s exchange contracts on Polygon, scanned by block range. A fill’s time stamp is the "
          "time stamp of its block. Each match creates a fill for every order it touches, so we count volume once per match. A fill names the outcome token that was traded. "
          "The home-side price is the fill price for the home team’s token, or 1 minus the fill price for the away team’s token. When several fills happen in the same "
          "second, the last one in on-chain order sets the price for that second. We did not apply a trade-size filter. In the 33 games carried by the older contract, at "
          "least 99.96% of in-play fills are on that contract. The other 52 games have no fills on it."),
    ("p", "Play-by-play. Each ESPN record has a wall-clock time stamp to the second, a period, and a period clock. Seconds remaining are (4 − period) × 720 plus the period "
          "clock in regulation, and the period clock itself in overtime. Records are sorted by time stamp and then by ESPN’s sequence number. A tick takes the score and "
          "clock of the last record at or before its second. In-play ticks are the ticks after a game’s first record and before its End Game record."),
    ("p", "Models. All fitted models are logistic regressions on standardized inputs with the default L2 penalty of scikit-learn (C=1). They were trained on a panel with 1 "
          "game state per scoring event (⟦ld_train_games⟧ training games). Elo ratings start at 1500 in 2020-21 and carry over between seasons. The closed-form inputs are "
          "(1) the lead divided by the square root of the seconds remaining and (2) the Elo difference multiplied by the square root of the seconds remaining over 2880. "
          "Seconds remaining are floored at 1. The tree model is a histogram gradient-boosting classifier with 300 iterations, a learning rate of 0.08, and 31 leaves per "
          "tree."),
    ("p", "Events. A scoring event was flagged as high information if it was (1) a 3-point field goal, (2) a 2-point field goal followed within 3 records by a shooting foul "
          "and a single free throw, or (3) any score with less than 3 seconds left in a period. Of the ⟦hi_scoring⟧ flagged scoring events, ⟦hi_three⟧ were 3-point field "
          "goals. The same rules flagged ⟦hi_nonscoring⟧ nonscoring events (free throws missed in the last minute of the fourth quarter or overtime, technical and flagrant "
          "fouls, and ejections). These events are not used in any analysis. Comparisons between kinds of event use the ⟦ev_h3⟧ scoring events that have a price at or "
          "after them."),
    ("p", "Game-clock marks. We found the wall-clock moment at which the clock passed a mark in the following way. We took the time stamp of the first record that shows a "
          "lower clock and subtracted the difference between the mark and that record’s clock. If the result was earlier than the previous record’s time stamp, we used "
          "that time stamp instead. The end of a break is "
          "1 second before the first record of the next period. The price at a moment is the last trade at or before that moment."),
    ("p", "H2. The threshold is the 90th percentile of the absolute difference between price and model over in-play ticks. A post-event window runs from a scoring event’s "
          "time stamp to 60 seconds after it. Its density is the share of its ticks above the threshold, and windows without a tick are dropped. Each game gets as many "
          "random windows as it has scoring events. Their start times are drawn uniformly between the game’s first tick and 60 seconds before its last tick."),
    ("p", "H3. The price level at an event is the first tick at or after its time stamp. The target is the model’s probability at the first tick at least 1 second after the "
          "time stamp (definition A), or the price at the first tick at least 300 seconds after it (definition B). The half-life is the time from the time stamp to the first "
          "tick at or beyond the midpoint between the level and the target, within 300 seconds."),
    ("p", "H4. The event trigger takes every tick in the 30 seconds after a scoring event at which the price and the model differ by more than the H2 threshold. The "
          "divergence trigger takes every in-play tick that meets this condition. The rule bets toward the model. It sells the home side when the price is above the model "
          "and buys it otherwise. The rule exits at the first tick at least 1, 5, or 10 minutes after entry, or at or after the next scoring event. If neither happens, it "
          "exits at the game’s last tick. A hit is a positive profit before the fee, and the fee is 0.005 per share."),
    ("h2", "Checks on the Primary Test"),
    ("table", "s_series"),
    ("table", "s_robust"),
    ("h2", "Simulation of the Test"),
    ("p", "Table S⟦TS_s_sim⟧ gives the rejection rate of the series-level test under each simulation design. The conditional sign-flip design keeps the 15 series, their "
          "tick counts, and the size of each series’ residual, and it changes the signs of the residuals at random. The resampling designs draw games, with their tick counts, "
          "into the real structure of 15 series. They add a normal series effect, which is set in turn to its estimate, to zero, and to the value that reproduces the "
          "observed standard error. We estimated the variance components with a one-way analysis of variance of the 85 game means (method of moments). With these components "
          "(a correlation of ⟦icc_series⟧ between game means within a series), the observed standard error is in the upper part of the simulated distribution. So the "
          "designs that use these components have smaller minimum detectable effects of their own. The design calibrated to the observed standard error needs a "
          "within-series correlation several times larger than the estimate. Of the ⟦hist_n_post⟧ earlier postseasons taken one at a time, ⟦hist_rej0⟧ rejected a zero "
          "difference between the 2 models (pooled difference ⟦hist_delta⟧). Four of those postseasons are in the training data of the models."),
    ("table", "s_sim"),
    ("h2", "Fixed-Horizon Comparison"),
    ("table", "s_hz_dm"),
    ("table", "s_hz_enc"),
    ("h2", "Weighting of Observations"),
    ("table", "s_weight"),
    ("h2", "Decomposition of the Primary Difference"),
    ("p", "In the 2 Finals games that contribute more than the whole net difference, the market and v1 were on the same wrong side of 0.5 for ⟦wrong_lo⟧% to ⟦wrong_hi⟧% "
          "of ticks, and v1 was more extreme (Brier ⟦fin4_model⟧ and ⟦fin5_model⟧ vs ⟦fin4_market⟧ and ⟦fin5_market⟧ for the market). The Murphy decomposition put most "
          "of the difference in resolution (market ⟦mu_res_m⟧ vs v1 ⟦mu_res_v⟧ at 20 equal-width bins) and the rest in reliability (⟦mu_rel_m⟧ vs ⟦mu_rel_v⟧). The share "
          "attributed to resolution ranged from ⟦sh_min⟧% to ⟦sh_max⟧% over 10 to 50 bins. In the fourth quarter, we grouped ticks into 8 bands of score difference and "
          "compared them with the win rates of the same bands in the training and test seasons. The mean absolute error of v1 was ⟦cal_ratio⟧ times that of the market "
          "(⟦cal_v1⟧ vs ⟦cal_mk⟧), and the mean absolute error of v2 (⟦cal_v2⟧) was ⟦cal_v2r⟧ times that of the market. These are tick-level descriptions."),
    ("h2", "Heterogeneity, Lineage of the Sample, and Completeness of the Trade Record"),
    ("p", "The contrast between restored and other games (⟦het_con⟧; 95% CI ⟦het_con_lo⟧ to ⟦het_con_hi⟧) comes mostly from the market scoring worse in the restored games "
          "(Brier ⟦het_mk_rest⟧ vs ⟦het_mk_orig⟧; v1 ⟦het_md_rest⟧ vs ⟦het_md_orig⟧). The 2 contrasts that could separate contract generation from playoff round did not "
          "reject (⟦P_het_round⟧ and ⟦P_het_gen⟧). The lowest third of games by trading volume shows a market advantage on its own (Table S⟦TS_s_het⟧). This is 1 of 12 "
          "subsets that we examined. For the ⟦rec_pre_n⟧ markets that opened before the scan began, the recorded volume is up to ⟦rec_pre_max⟧% below the volume "
          "reported by the platform. The shortfall grows with the number of days that a market had been open, which is what trading before tip-off outside the scanned period would produce."),
    ("table", "s_het"),
    ("table", "s_het_con"),
    ("table", "s_lineage"),
    ("table", "s_recon"),
    ("h2", "H2 (Disequilibrium)"),
    ("table", "s_h2"),
    ("h2", "H3 (Reaction Speed)"),
    ("p", "With the closed-form model as the reference, the definition A contrast was ⟦ref_h3a⟧ seconds (⟦P_ref_h3a⟧). After we controlled for the model-implied size of the "
          "event, ⟦h3_jump_fg_lo⟧% (definition A) and ⟦h3_jump_fg_hi⟧% (definition B) of the field-goal contrast remained (Table S⟦TS_s_h3⟧). So the size of the event, "
          "used as a linear control, does not explain the contrast. Tables S⟦TS_s_h3_tgt⟧ and S⟦TS_s_h3_path⟧ show that it appears after the first reaction."),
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
