# -*- coding: utf-8 -*-
"""Text of the v1.5 manuscript (JMIR original-paper structure) and of its Multimedia Appendix 1.

v1.5 is the revision that followed a referee-style read of v1.4. Every sample-dependent figure is a
⟦key⟧ filled by build_v15.py from the result files of the clock-corrected tree (v15_numbers.numbers,
whose asserts guard the qualitative claims made here). Citations are written {{key}} and numbered in
order of first appearance.
Blocks: ("h1"|"h2", text)  ("p", text)  ("table", id)  ("figcap", n, figure key, caption)  ("abbr", [...])
"""

TITLE = "The Detection Limit of In-Play Market-Versus-Model Comparisons Under Cluster Dependence: Minimum Detectable Effect Study"
RUNNING = "Zhang"
AUTHORS = [("Jinlai Zhang", "1", "")]
AFFILIATIONS = ["Informatics (Data Science Track), Information School, University of Washington, Seattle, US"]
CORRESPONDING = ["Jinlai Zhang", "", "Informatics (Data Science Track)", "Information School", "University of Washington", "Seattle", "US", "Email: jinlaiz@outlook.com"]

ABSTRACT = [
    ("Background", "Prediction-market prices are routinely benchmarked against statistical models. In-play markets invite doing this on tick-level data, where a price series multiplies "
     "observations without multiplying independent outcomes. How much precision such data carry, and how large a difference one postseason can detect, has not been reported."),
    ("Objective", "We aimed to quantify how the unit of resampling changes the conclusion of an in-play market-versus-model comparison, to report how large a difference such a design "
     "can detect, and to examine how the measured market advantage depends on the benchmark model and the weighting of observations."),
    ("Methods", "We compared Polymarket in-play prices for all ⟦games⟧ games of the 2026 National Basketball Association playoffs (⟦ticks⟧ in-play price ticks; 15 series) with a "
     "pre-specified logistic win-probability model and a 1-term variant declared in advance. The outcome was the mean per-tick difference in Brier score (model minus market), "
     "estimated under tick-level bootstrap and under game-level and series-level cluster inference (wild cluster bootstrap-t; intervals by inverting the test). We "
     "computed the minimum detectable effect at 80% power with a range for its sampling error, checked the test by simulation, and repeated the comparison for ⟦ld_n⟧ "
     "benchmarks, 3 weightings, and 5 fixed horizons in exploratory analyses. Three further pre-specified hypotheses about price dynamics were secondary "
     "outcomes."),
    ("Results", "⟦T_ABSTRACT_RESULTS⟧"),
    ("Conclusions", "In in-play comparisons, the unit of resampling decides significance, and the benchmark’s specification and the weighting of observations decide the size and even "
     "the sign of the measured advantage. One postseason can detect a difference only if it is a large fraction of the market’s skill. Reports should state the resampling "
     "unit, the number of clusters, how observations are weighted, and the size of difference the design could have detected."),
]
KEYWORDS = "prediction markets; forecasting; sports analytics; basketball; statistical power; cluster analysis; bootstrap; Brier score; reproducibility of results"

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
          "compatible with the data. A minimum detectable effect restates the same standard error as a property of the design: the true difference at which a study of this size "
          "would reject with a stated probability {{bloom}}. It adds no evidence about the sample in hand, and using power computed after the fact to interpret a null result is a "
          "known fallacy {{hoenig}}. Its use is prospective. It converts the dependence in tick data into the number of games or series that a comparison needs before it can answer "
          "its question."),
    ("p", "This study began with that error in our own analysis. A first comparison of Polymarket in-play prices with a logistic win-probability model for the 2026 National "
          "Basketball Association (NBA) playoffs resampled price ticks as if they were independent and found a decisive market advantage. Here we report the same comparison under "
          "3 units of resampling. Our objectives were (1) to quantify how the unit of resampling changes the conclusion, (2) to report the size of difference a 1-postseason design "
          "can detect and the sample a better-powered design would need, and (3) to examine how the measured advantage depends on the benchmark model and on how observations are "
          "weighted. Three further pre-specified hypotheses about price dynamics serve as secondary outcomes and show which kinds of effect the same design can and cannot detect."),
]

METHODS = [
    ("h1", "Methods"),
    ("h2", "Study Design"),
    ("p", "This was an observational forecast-comparison study of 1 postseason. Four hypotheses (H1 to H4) and the benchmark model were written down in a dated requirements "
          "document and in the project’s source code on July 8 and 9, 2026, before the first market-versus-model result was computed on the evening of July 9. They were not lodged "
          "with a public registry, and the project’s version-control history begins on August 27, 2026, so this timing rests on the project’s own dated records and cannot be "
          "verified independently. We describe these elements as pre-specified in that limited sense. Everything else was decided after results were known and is reported as "
          "exploratory: clustered inference itself, the benchmark comparison, the alternative weightings, the fixed-horizon tests, and the simulations. Table 6 lists every "
          "departure from the original plan. Every number in this paper is written into the manuscript by a script from the analysis output files; supplementary tables and "
          "figures are in Multimedia Appendix 1."),
    ("h2", "Data Sources and Sample"),
    ("p", "Market data were the on-chain fills of Polymarket’s NBA game-winner contracts. Polymarket ran 2 generations of its exchange contracts during the 2026 playoffs, and both "
          "were scanned. The merged record held ⟦sc_trades⟧ trades in ⟦sc_markets⟧ playoff markets, of which ⟦games⟧ matched a game that was played; the other ⟦sc_unplayed⟧ "
          "markets were opened for games that a series ended before reaching. ESPN’s schedule lists ⟦espn_n⟧ postseason games between April 18 and June 13, 2026, and all of them "
          "are in the sample. The price series records the home-side price at every second in which a trade occurred (⟦mticks⟧ price ticks). Game data were ESPN play-by-play "
          "records (⟦pbp⟧ events, of which ⟦scoring⟧ were scoring events). Pre-specified rules flagged ⟦hi_scoring⟧ scoring events as high information, ⟦three_pct⟧% of them 3-point "
          "shots; the same rules flagged ⟦hi_nonscoring⟧ nonscoring events, which enter no analysis reported here."),
    ("p", "Each tick was matched by wall-clock time to the most recent play-by-play event, which supplied the score and the game clock that the models read. The clock was held at "
          "that event’s value until the next event, a rule that is exact while the ball is dead and too high by at most the game-clock time to the next event otherwise (median "
          "⟦clk_gap_med⟧ seconds; 99th percentile ⟦clk_gap_p99⟧ seconds). The 2 time bases were checked against each other on the price series itself (Multimedia Appendix 1): "
          "⟦T_ALIGNMENT⟧"),
    ("p", "The analysis sample was restricted to in-play ticks, that is, ticks after the first play-by-play event of a game and before its end. This left ⟦ticks⟧ ticks "
          "(⟦inplay_pct⟧% of all ticks) in ⟦games⟧ games and 15 best-of-7 series (Table 1). Models were trained on a separate panel of games from "
          "the 2020-21 to 2023-24 seasons (⟦ld_train_games⟧ games), with the 2024-25 season (⟦ld_test_games⟧ games) held out as a test season."),
    ("table", "sample"),
    ("h2", "Benchmark Models"),
    ("p", "The pre-specified benchmark (v1) was a logistic regression of the home team’s win on its lead, the seconds remaining, and the pre-game Elo rating difference. Ratings "
          "were updated game by game from the 2020-21 season through the end of the 2025-26 regular season (K=15; home advantage of 65 points inside the rating update) and were "
          "held at those values for the 2026 playoffs. Because every row is written from the home team’s side, the fitted intercept carries home advantage. The model has no "
          "interaction terms, which was a stated simplification: the value of a lead should grow as time runs out. A variant (v2) adds the single term lead × seconds remaining. "
          "That term was named as the counterfactual for the simplification before the first comparison; the model itself was fitted on July 31, 2026, after the first results, "
          "and we report it as a variant declared in advance, not as a pre-specified analysis."),
    ("p", "The exploratory comparison used ⟦ld_n⟧ benchmarks trained on the same seasons with the same estimator settings: 2 pre-game forecasts (the Elo difference alone and "
          "the market’s own last price before tip-off, held fixed); a model with lead and clock but no Elo; v1; v2; 2 models built on the lead divided by the square root of the "
          "time remaining, the functional form implied by a Brownian-motion model of the score {{stern}}, one with Elo entering as in v1 and one with Elo scaled by the square root "
          "of the time remaining (the complete closed form); and gradient-boosted trees on v1’s 3 inputs, a flexible learner of the kind often used for win probability {{lock}}, "
          "left untuned."),
    ("h2", "Outcomes"),
    ("p", "The primary outcome (H1) was the mean per-tick difference in Brier score {{brier}} between the benchmark and the market (benchmark minus market), so that a positive "
          "value favors the market. The pre-specified estimand weights ticks equally. A tick exists only where a trade occurred, so its weights are set by trading activity; "
          "we therefore report 2 further weightings as exploratory analyses: games weighted equally, and 1 observation for every 10 seconds of regulation game clock, scored with "
          "the last trade price at that moment. The Murphy decomposition {{murphy}} was used to locate the difference in resolution or reliability."),
    ("p", "Secondary outcomes followed 3 pre-specified hypotheses. H2 (disequilibrium) compared the share of time the market and model differed by more than a threshold (the "
          "90th percentile of their absolute difference) in the 60 seconds after scoring events with the same share in an equal number of randomly placed windows. H3 (reaction "
          "speed) compared, between high-information and other scoring events, the time for the market price to move halfway from its level at the event to a reference target; the "
          "target was the model’s probability just after the event (definition A) or the market’s own price 300 seconds later (definition B). H4 (tradability) scored a rule that "
          "bets against the market’s divergence from the model, under 2 triggers and 4 holding periods, by its hit rate against 0.5 and its average profit before and after a 0.5% "
          "fee; the pre-specified criterion required both a hit rate above 0.5 and a positive average profit."),
    ("p", "Four exploratory checks were added to H3, because free throws follow a foul and are largely anticipated, and because a larger price move crosses its midpoint against "
          "less noise. The contrast was recomputed for field goals alone; with the size of the move as a covariate; with events that did not reach the midpoint treated as censored "
          "at 300 seconds instead of dropped; and as average price paths, each scaled by its own move after 120 seconds, which compare speed without reference to a per-event "
          "midpoint. H2, definition A of H3, and H4 take v1 as their reference, so each was also recomputed with the complete closed-form model in its place."),
    ("h2", "Statistical Analysis"),
    ("p", "Each estimate was evaluated under 3 units of resampling: the tick (a flat bootstrap that treats ticks as independent), the game, and the playoff series. For clustered "
          "inference we used the cluster-robust standard error with the finite-cluster correction (CR1) and the wild cluster bootstrap-t with the null hypothesis imposed {{cgm}}, "
          "with Rademacher weights and, in parallel, 6-point weights {{webb}}, because series of 4 to 7 games give clusters of unequal size {{mw17}}. All bootstrap quantities used "
          "9999 replicates. Cluster-level confidence intervals were obtained by inverting the same test, so that an interval and its P value cannot disagree. The series is the "
          "primary unit of inference, and the game level is reported beside it. The effective number "
          "of clusters {{carter}} is reported under the 2 assumptions that bracket it, no correlation and complete correlation within clusters. Tests were 2-sided at the 5% level "
          "with no adjustment for multiple comparisons; the exploratory analyses involve many tests, and their P values are descriptive."),
    ("p", "The minimum detectable effect at 80% power was the CR1 standard error multiplied by the sum of the 97.5th and 80th percentiles of the t distribution with G−1 degrees "
          "of freedom, where G is the number of clusters {{bloom}}. For 15 clusters it is ⟦mde_x_half⟧ times the half-width of a t interval and contains nothing the interval "
          "lacks. We use it to state what a design of this size could have seen and how many clusters a larger design would need, not to interpret the observed result, and we do "
          "not report power at the observed effect {{hoenig}}. A standard error estimated from 15 clusters is itself imprecise, so the minimum detectable effect is given with the "
          "range implied by a chi-square distribution on G−1 degrees of freedom. It belongs to a comparison, not to the sample: the difference between 2 forecasts is noisier the "
          "less alike they are, so each benchmark has its own. The number of clusters needed for 80% power uses the t multiplier of the larger design."),
    ("p", "⟦T_SIMULATION_METHODS⟧"),
    ("p", "For H2, whose comparison windows are a random draw, the estimate and the test were recomputed over ⟦h2_draws⟧ redraws. The primary result was re-estimated with each of "
          "the 16 teams left out in turn and within subsets defined by playoff round, by whether a game was in the first collection, and by trading volume. In the fixed-horizon "
          "analysis the market and 3 models were scored once per game at the end of each of the 3 breaks in regulation, where score and clock are fixed and the price has had "
          "minutes to settle, and at the moments the clock passed 6:00 and 2:00 of the fourth quarter. Each horizon was given a test of the mean Brier difference in the manner "
          "of Diebold and Mariano {{dm}} and 2 forecast-encompassing regressions {{fair}}, one asking whether the model adds information to the price and one whether the price "
          "adds information to the model, all with series as clusters."),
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
          "⟦ticks⟧ ticks carry the information of roughly ⟦neq_s⟧ independent ones. The v2 model behaved the same way: its tick-level interval excluded zero and its clustered "
          "intervals did not. The 2 weight schemes of the wild bootstrap agreed to within ⟦wdiff⟧."),
    ("p", "The market was ahead in ⟦sign_k⟧ of ⟦sign_n⟧ games (sign test ⟦P_sign⟧). With each team left out in turn, the series-level test never rejected (P values from "
          "⟦p_loto_min⟧ to ⟦p_loto_max⟧), but the point estimate ranged from ⟦loto_sas⟧ without San Antonio to ⟦loto_hou⟧ without Houston."),
    ("table", "units"),
    ("figcap", 1, "forest", "Brier score difference between each of the 2 models and the market under tick-level and series-level resampling. Series-level intervals are obtained by "
                            "inverting the wild cluster bootstrap-t. Filled markers show intervals that exclude zero."),
    ("h2", "Dependence on the Weighting of Observations"),
    ("p", "The pre-specified estimand gives a game weight in proportion to its trading, and trading was heavier in games that went against expectation. The pre-game favorite lost "
          "⟦fav_lost_n⟧ of ⟦games⟧ games (⟦fav_lost_g⟧%), and those games carried ⟦fav_lost_t⟧% of the ticks (a mean of ⟦ticks_lost⟧ ticks per game vs ⟦ticks_won⟧); the rank "
          "correlation between a game’s tick count and the squared error of its pre-game price was ⟦rho_ticks⟧. The frozen pre-game price shows what this does to a score. Its "
          "Brier score was ⟦pre_tick⟧ over ticks, worse than the tick-weighted base rate of ⟦base_tick⟧, and ⟦pre_game⟧ over games, better than the game-level base rate of "
          "⟦base_game⟧."),
    ("p", "Table 3 repeats the comparison under 3 weightings. Weighting games equally moved the v1 difference from ⟦eff4⟧ to ⟦ge_v1⟧, and sampling the game clock evenly moved it "
          "to ⟦gc_v1⟧; under that weighting none of the 4 models was behind the market in point estimate. At the series level none of the 12 differences could be told apart from "
          "zero (P values from ⟦est_p_min⟧ to ⟦est_p_max⟧), and the weighting moved the estimates by less than their minimum detectable effects (⟦est_mde_min⟧ to ⟦est_mde_max⟧). "
          "The weighting, like the benchmark, moves the estimate across zero, and nothing at the series level can tell the versions apart. Prices at the "
          "game-clock marks were not stale (median ⟦gc_stale_med⟧ second since the last trade; 90th percentile ⟦gc_stale_p90⟧ seconds)."),
    ("table", "estimands"),
    ("h2", "Minimum Detectable Effect"),
    ("p", "At the series level, the minimum detectable effect for the primary outcome was ⟦mde4⟧ (plausible range ⟦mde_lo3⟧ to ⟦mde_hi3⟧), and the observed difference was "
          "⟦ratio2⟧ of it. For a true difference of the observed size, 80% power would take roughly ⟦gneed⟧ series, or about ⟦g_gneed⟧ games if games within a series were "
          "independent, which the data neither establish nor exclude (estimated correlation of game means within a series ⟦icc_series⟧; ⟦P_icc⟧); ⟦gneed⟧ series are about "
          "⟦gneed_games⟧ games. These figures assume the observed difference is "
          "the true one, which the leave-one-team-out range does not support, so we also express the limit on scales that do not depend on it. The minimum detectable effect "
          "equals ⟦mde_skill⟧% of the market’s skill over the base rate (⟦mkt_skill⟧ in Brier units; ⟦mde_skill_lo⟧% to ⟦mde_skill_hi⟧% over the plausible range) and "
          "⟦mde_v2x⟧ times the test-season difference between v1 and v2 (⟦v2gain⟧). Differences between reasonable in-game models are several times smaller than anything 1 "
          "postseason can resolve."),
    ("p", "⟦T_SIMULATION_RESULTS⟧"),
    ("figcap", 2, "power", "⟦T_POWER_CAPTION⟧"),
    ("h2", "Dependence on the Benchmark Model"),
    ("p", "Table 4 repeats the comparison for ⟦ld_n⟧ benchmarks. At the tick level, the benchmark decided the finding. The market was ahead of ⟦ld_tick_mkt⟧ of the ⟦ld_n_ingame⟧ "
          "in-game benchmarks with intervals that excluded zero and behind ⟦ld_tick_model⟧: against the complete closed-form model the difference was ⟦ld_stern2_adv⟧ (tick-level "
          "95% CI ⟦ld_stern2_tlo⟧ to ⟦ld_stern2_thi⟧), a decisive model advantage by the same standard that gave the market a decisive advantage over v1. At the series level, none "
          "of the ⟦ld_n_ingame⟧ in-game benchmarks could be told apart from the market (P≥⟦ld_p_min⟧); each stood at or below ⟦ld_max_ratio⟧ times its own minimum detectable "
          "effect, which ranged from ⟦ld_mde_min⟧ to ⟦ld_mde_max⟧ across them."),
    ("p", "Three further readings follow. First, the design can detect a market advantage when it is large. Against the 2 forecasts that use no in-game information, the market "
          "was ahead by ⟦ld_elo_adv⟧ and ⟦ld_pre_adv⟧, and the series-level test rejected both (⟦P_elo⟧ and ⟦P_pre⟧), at ⟦ld_elo_ratio⟧ and ⟦ld_pre_ratio⟧ times minimum "
          "detectable effects of ⟦ld_elo_mde⟧ and ⟦ld_pre_mde⟧. What was detected was close to the whole of the market’s in-play skill. That these 2 forecasts show no skill over "
          "ticks (Brier ⟦ld_elo_b⟧ and ⟦ld_pre_b⟧ vs a base rate of ⟦ld_base⟧) is the weighting effect described above, not an absence of pre-game information: over games the "
          "pre-game price beat the base rate, and the team that the ratings favored won ⟦elo_fav_g⟧% of games. Second, the advantage over v1 reflects v1’s functional form. The 2 "
          "closed-form models had the lowest Brier scores on the held-out season (⟦ld_stern_test⟧ and ⟦ld_stern2_test⟧, vs ⟦ld_v1_test⟧ for v1 and ⟦ld_v2_test⟧ for v2), a "
          "ranking that owes nothing to the playoff sample, and they left playoff differences of ⟦ld_stern_adv⟧ and ⟦ld_stern2_adv⟧. Third, the benchmark without Elo was closer "
          "to the market than v1 (⟦ld_nogame_adv⟧ vs ⟦ld_v1_adv⟧), which under tick weighting cannot be read as evidence about the ratings, for the same reason. The "
          "gradient-boosted model was not tuned and scored worse than v1 on the test season; it supports no conclusion."),
    ("p", "The rows of Table 4 below v1 depend on the game clock, and the clock is a measurement. The rule used here holds it at the last event; the alternative of running it "
          "down between events, bounded below by the next event’s clock, errs in the opposite direction. The 2 rules gave ⟦ld_v2_adv⟧ and ⟦cl_v2⟧ for v2 and ⟦ld_stern2_adv⟧ and "
          "⟦cl_stern2⟧ for the complete closed form. Showing the models each event 5 seconds late, to remove the head start that a model fed from the play-by-play stamp has over "
          "traders, gave ⟦lag_v1⟧ for v1 and ⟦lag_stern2⟧ for the complete closed form."),
    ("table", "benchmarks"),
    ("h2", "Fixed-Horizon Comparison"),
    ("p", "Scoring each forecaster once per game did not sharpen the answer (Multimedia Appendix 1). At the 3 breaks none of the 9 Brier differences between a model and the "
          "market could be told apart from zero (P values from ⟦hz_brk_p_min⟧ to ⟦hz_brk_p_max⟧), with minimum detectable effects of ⟦hz_brk_mde_min⟧ to ⟦hz_brk_mde_max⟧ per "
          "horizon and ⟦hz_pool_mde_min⟧ to ⟦hz_pool_mde_max⟧ with the 3 breaks pooled: the same order as for the tick mean. Neither forecaster detectably added information to "
          "the other there (P≥⟦hz_brk_enc_p⟧ in all 18 encompassing tests). The detection limit is therefore a property of 85 games in 15 series, not of the tick-mean estimator. "
          "Late in games the picture is different for v1 alone. With 2:00 left its Brier score was worse than the market’s by ⟦hz120_v1⟧ (⟦P_hz120_v1⟧), and the price added "
          "information to it (coefficient ⟦hz120_v1_c⟧; ⟦P_hz120_v1_c⟧): the defect of a lead coefficient that cannot change with the clock is largest, and detectable, where the "
          "clock matters most. At the same horizon the complete closed form appeared to add information to the price (coefficient ⟦hz120_s2_b⟧; ⟦P_hz120_s2_b⟧), but not when "
          "the price was read 10 seconds later (⟦hz120l_s2_b⟧; ⟦P_hz120l_s2_b⟧), which is what a head start in the time stamps, not information, would produce."),
    ("h2", "Where the Measured Advantage Came From"),
    ("p", "The difference of ⟦eff4⟧ was the net of ⟦gpos4⟧ contributed by ⟦npos⟧ games in which the market was ahead and ⟦gneg4⟧ contributed by ⟦nneg⟧ games in which the model was "
          "ahead (Figure 3). Two games of the Finals carried ⟦top2_w⟧% of the ticks and ⟦top2_e⟧% of the net difference. In both, the market and the model were on the same wrong "
          "side of 0.5 for ⟦wrong_lo⟧% to ⟦wrong_hi⟧% of ticks, and the model was the more extreme (Brier ⟦fin4_model⟧ and ⟦fin5_model⟧ vs ⟦fin4_market⟧ and ⟦fin5_market⟧ for the "
          "market): it treated a mid-game lead as nearly decisive, which is what a lead coefficient that cannot change with the clock produces."),
    ("p", "The Murphy decomposition placed most of the difference in resolution (market ⟦mu_res_m⟧ vs model ⟦mu_res_v⟧ at 20 bins) and the rest in reliability (⟦mu_rel_m⟧ vs "
          "⟦mu_rel_v⟧); the share attributed to resolution varied from ⟦sh_min⟧% to ⟦sh_max⟧% with the number of bins, but the market was better on both components at every bin "
          "count. In a fourth-quarter calibration check against historical win rates, v1’s mean absolute error was ⟦cal_ratio⟧ times the market’s (⟦cal_v1⟧ vs ⟦cal_mk⟧), and "
          "v2’s (⟦cal_v2⟧) was ⟦cal_v2r⟧ times the market’s. The v2 term removed ⟦v2_rem0⟧% of the playoff difference."),
    ("figcap", 3, "per_game", "Per-game Brier score difference (model minus market) for the ⟦games⟧ games, sorted. The 2 labeled Finals games account for more than the whole net difference."),
    ("h2", "Secondary Outcomes"),
    ("p", "Table 5 places the pre-specified quantities on a common scale. A contrast in response half-life between kinds of scoring event (H3) was detected under both "
          "definitions. The median half-life was ⟦h3a_all⟧ seconds for all scoring events and ⟦h3a_hi⟧ seconds for high-information events under definition A, and ⟦h3b_all⟧ and "
          "⟦h3b_hi⟧ seconds under definition B (Figure 4); the mean differences between high-information and other events were ⟦h3a_eff⟧ seconds (⟦P_h3a⟧) and ⟦h3b_eff⟧ seconds "
          "(⟦P_h3b⟧), and the contrast held with every team left out (P≤⟦p_h3a_loto⟧ and P≤⟦p_h3b_loto⟧). Definition A counts only the ⟦h3a_share⟧% of scoring events whose price "
          "reached the midpoint within 300 seconds; definition B covers ⟦h3b_share⟧%."),
    ("p", "⟦T_H3_ROBUST⟧"),
    ("p", "The disequilibrium contrast (H2) was not reliably detected. Averaged over ⟦h2_draws⟧ redraws of the comparison windows, the difference in density was ⟦h2_mean4⟧; the "
          "series-level test had a median P value of ⟦p_h2med⟧ across redraws and rejected in ⟦h2_rej⟧% of them, with P values from ⟦p_h2min⟧ to ⟦p_h2max⟧. The single seed "
          "fixed in the analysis code gave ⟦P_h2seed⟧ on this sample and ⟦P_h2seed77⟧ on an earlier sample that lacked 8 games, so a single draw is not a result. The comparison "
          "windows were also not free of events: ⟦h2_ov⟧% of randomly placed windows began within 60 seconds after a scoring event, which pulls the contrast toward zero."),
    ("p", "The trading rule (H4) failed its pre-specified criterion in all 8 specifications. Held to the next scoring event, the event-triggered rule had a hit rate of ⟦tn_hit⟧ "
          "(⟦P_tn⟧), but only ⟦tn_net⟧ of its trades were profitable after the fee, and its average-profit interval included zero. At holding periods of 5 and 10 minutes the hit "
          "rate was below 0.5 in all 4 specifications and detectably so in ⟦long_n⟧ of them. This is not evidence of momentum. In ⟦h4_ag_e⟧% of event-triggered trades the rule "
          "backed the side priced below 0.5, at a mean price of ⟦h4_px_e⟧, and a fairly priced bet at that price wins about that often; the observed hit rates of ⟦h4_long_lo⟧ to "
          "⟦h4_long_hi⟧ are what a fair price would show, and the gross average-profit intervals of those specifications included zero. A hit rate tested against 0.5 is therefore "
          "marked in Table 5 as different from 0.5, not as support for the hypothesis."),
    ("p", "⟦T_REFERENCE_RERUN⟧"),
    ("table", "quantities"),
    ("figcap", 4, "half_life", "Cumulative distribution of the half-life of the market’s response to scoring events, for high-information and other events, under definitions A and B. Dots mark "
                               "medians."),
    ("figcap", 5, "paths", "⟦T_PATHS_CAPTION⟧"),
    ("h2", "Effects of 2 Silent Errors"),
    ("p", "⟦T_SAMPLE_CORRECTION⟧"),
    ("p", "The second error was in the game clock, and it was found in a referee-style read of the previous version of this paper. ⟦clk_noclock_ev⟧ play-by-play events in "
          "⟦clk_noclock_games⟧ of the restored games carried no clock, because a clock format that ESPN uses in the last minute of a period was not parsed when those games were "
          "added; a tick that followed such an event (⟦clk_noclock_pct⟧% of in-play ticks) was treated as if the game had just begun. Separately, the clock was run down by "
          "wall-clock time between events, so it kept running through time-outs, free throws, and breaks: for ⟦clk_low60⟧% of in-play ticks the clock given to the models was "
          "more than 60 seconds below the clock of the next event, and at half-time (⟦clk_ht_share⟧% of in-play ticks) its median was ⟦clk_ht_med⟧ seconds against a true value "
          "of 1440. Neither error raised a warning. Because v1 has no interaction term, its estimate barely moved (from ⟦eff4_old⟧ to ⟦eff4⟧). The benchmarks that use the clock "
          "moved by more than twice the width of their tick-level intervals: v2 from ⟦v2_old⟧ to ⟦ld_v2_adv⟧, and the complete closed form from ⟦stern2_old⟧ to ⟦ld_stern2_adv⟧. All results in this "
          "paper use the repaired clock."),
    ("p", "⟦T_HETEROGENEITY⟧"),
    ("table", "deviations"),
]

DISCUSSION = [
    ("h1", "Discussion"),
    ("h2", "Principal Findings"),
    ("p", "⟦T_PRINCIPAL_1⟧"),
    ("p", "⟦T_PRINCIPAL_2⟧"),
    ("h2", "Comparison With Prior Work"),
    ("p", "Comparisons of markets with models at the level of the match {{forrest,song,spann,kovalchik}} do not face this problem, and the closest in-play study collapsed its "
          "data to 1 observation per match {{angelini}}. Our results quantify what happens when that step is not taken, and they agree with what adjacent literatures predict: "
          "dependence widens intervals for Brier scores {{wilks}} and for win-probability estimators {{brill}}. The contribution here is the size of the effect in a "
          "market-versus-model comparison and the statement of what such a design can detect, which the few-cluster literature {{cgm,cm15,mw17}} does not address because its "
          "concern is the rejection rate. The validity of the wild bootstrap with this few clusters rests on conditions of homogeneity across clusters {{canay}}, which is why its "
          "rejection rate was checked under data-generating processes that do not assume them. The benchmark comparison is consistent with the Brownian-motion account of score "
          "progress {{stern}}: models with that functional form were at least level with the market, and the pre-specified logistic model was not. Work on over- and "
          "underreaction to in-play events {{choi}} gives a reason to expect the disequilibrium that H2 looked for; our H2 result is a power-limited non-detection, not a refutation."),
    ("h2", "Limitations"),
    ("p", "⟦T_LIMITATIONS_1⟧"),
    ("p", "⟦T_LIMITATIONS_2⟧"),
    ("h2", "Conclusions"),
    ("p", "A market-versus-model comparison on in-play data answers 3 questions with 3 different choices. The unit of resampling decides whether a difference is called "
          "significant; the specification of the benchmark and the weighting of observations decide how large it is and which way it points. In this study, 1 postseason could "
          "detect only a difference of about two-fifths of the market’s skill over the base rate, and possibly no less than ⟦mde_skill_lo⟧% or more than ⟦mde_skill_hi⟧% of it, so "
          "the headline comparison was never able to answer the question put to it. We recommend that such comparisons report the resampling unit and the number of clusters, the "
          "weights their estimand gives to events, an interval from a test that is valid for that number of clusters together with the difference the design could have detected, "
          "the contracts or feeds that were read and how the clock was assigned, and, where a comparison group is drawn at random, the result across draws."),
]

BACK = [
    ("h2", "Data Availability"),
    ("p", "The market data are public transaction records of the Polymarket exchange contracts on the Polygon blockchain, and the game data are public ESPN play-by-play records. "
          "The analysis code, the scripts that rebuild the sample and regenerate every table and figure, the dated requirements document and change records on which the "
          "pre-specification statement rests, and the derived result files are provided as a supplementary archive (Multimedia Appendix 2)."),
    ("h2", "Abbreviations"),
    ("abbr", [("CR1", "cluster-robust variance estimator with the finite-cluster correction"), ("H1-H4", "pre-specified hypotheses 1 to 4"),
              ("MDE", "minimum detectable effect"), ("NBA", "National Basketball Association")]),
    ("h2", "Multimedia Appendix 1"),
    ("p", "Supplementary tables and figures: simulation of the test under ⟦pw_n_designs⟧ data-generating processes and on earlier postseasons; fixed-horizon comparison; "
          "heterogeneity of the primary outcome; lineage of the sample; reconciliation of the trade record; robustness of the reaction-speed contrast; secondary outcomes with the "
          "closed-form model as reference; sensitivity to the clock rule."),
    ("h2", "Multimedia Appendix 2"),
    ("p", "Supplementary archive: analysis code, requirements document and change records, and derived result files."),
]

REFS = {
    "wolfers": "Wolfers J, Zitzewitz E. Prediction markets. J Econ Perspect. 2004;18(2):107-126.",
    "sauer": "Sauer RD. The economics of wagering markets. J Econ Lit. 1998;36(4):2021-2064.",
    "forrest": "Forrest D, Goddard J, Simmons R. Odds-setters as forecasters: the case of English football. Int J Forecast. 2005;21(3):551-564.",
    "song": "Song C, Boulier BL, Stekler HO. The comparative accuracy of judgmental and model forecasts of American football games. Int J Forecast. 2007;23(3):405-413.",
    "spann": "Spann M, Skiera B. Sports forecasting: a comparison of the forecast accuracy of prediction markets, betting odds and tipsters. J Forecast. 2009;28(1):55-72.",
    "kovalchik": "Kovalchik SA. Searching for the GOAT of tennis win prediction. J Quant Anal Sports. 2016;12(3):127-138.",
    "strumbelj10": "Štrumbelj E, Robnik-Šikonja M. Online bookmakers’ odds as forecasts: the case of European soccer leagues. Int J Forecast. 2010;26(3):482-488.",
    "angelini": "Angelini G, De Angelis L, Singleton C. Informational efficiency and behaviour within in-play prediction markets. Int J Forecast. 2022;38(1):282-299.",
    "choi": "Choi D, Hui SK. The role of surprise: understanding overreaction and underreaction to unanticipated events using in-play soccer betting market. J Econ Behav Organ. 2014;107:614-629.",
    "cgm": "Cameron AC, Gelbach JB, Miller DL. Bootstrap-based improvements for inference with clustered errors. Rev Econ Stat. 2008;90(3):414-427.",
    "cm15": "Cameron AC, Miller DL. A practitioner’s guide to cluster-robust inference. J Hum Resour. 2015;50(2):317-372.",
    "mw17": "MacKinnon JG, Webb MD. Wild bootstrap inference for wildly different cluster sizes. J Appl Econom. 2017;32(2):233-254.",
    "webb": "Webb MD. Reworking wild bootstrap-based inference for clustered errors. Can J Econ. 2023;56(3):839-858.",
    "canay": "Canay IA, Santos A, Shaikh AM. The wild bootstrap with a “small” number of “large” clusters. Rev Econ Stat. 2021;103(2):346-363.",
    "brier": "Brier GW. Verification of forecasts expressed in terms of probability. Mon Weather Rev. 1950;78(1):1-3.",
    "murphy": "Murphy AH. A new vector partition of the probability score. J Appl Meteorol. 1973;12(4):595-600.",
    "gneiting": "Gneiting T, Raftery AE. Strictly proper scoring rules, prediction, and estimation. J Am Stat Assoc. 2007;102(477):359-378.",
    "bradley": "Bradley AA, Schwartz SS, Hashino T. Sampling uncertainty and confidence intervals for the Brier score and Brier skill score. Weather Forecast. 2008;23(5):992-1006.",
    "wilks": "Wilks DS. Sampling distributions of the Brier score and Brier skill score under serial dependence. Q J R Meteorol Soc. 2010;136(653):2109-2118.",
    "brill": "Brill RS, Yurko R, Wyner AJ. Exploring the difficulty of estimating win probability: a simulation study. J Quant Anal Sports. 2026;22(1):105-115.",
    "stern": "Stern HS. A Brownian motion model for the progress of sports scores. J Am Stat Assoc. 1994;89(427):1128-1134.",
    "lock": "Lock D, Nettleton D. Using random forests to estimate win probability before each play of an NFL game. J Quant Anal Sports. 2014;10(2):197-205.",
    "carter": "Carter AV, Schnepel KT, Steigerwald DG. Asymptotic behavior of a t-test robust to cluster heterogeneity. Rev Econ Stat. 2017;99(4):698-709.",
    "bloom": "Bloom HS. Minimum detectable effects: a simple way to report the statistical power of experimental designs. Eval Rev. 1995;19(5):547-556.",
    "hoenig": "Hoenig JM, Heisey DM. The abuse of power: the pervasive fallacy of power calculations for data analysis. Am Stat. 2001;55(1):19-24.",
    "dm": "Diebold FX, Mariano RS. Comparing predictive accuracy. J Bus Econ Stat. 1995;13(3):253-263.",
    "fair": "Fair RC, Shiller RJ. Comparing information in forecasts from econometric models. Am Econ Rev. 1990;80(3):375-389.",
}


# ====================================================================================================== paragraphs filled from the results
def fill(N, D):
    """Paragraphs whose claims rest on asserts in v15_numbers (each is written for the way the result went; if a result
    goes the other way the assert fails and the paragraph has to be rewritten, not re-run). Returns {T_key: text} with
    every ⟦key⟧ already resolved; citations are left for the builder."""
    import re
    K = re.compile(r"⟦(\w+)⟧")
    T = {}
    T["T_ABSTRACT_RESULTS"] = (
        "The market’s Brier advantage over the pre-specified model was ⟦eff4⟧ (tick-level 95% CI ⟦t_lo4⟧ to ⟦t_hi4⟧). The series-level interval was ⟦s_x0⟧ times as wide (95% CI "
        "⟦s_lo4⟧ to ⟦s_hi4⟧; ⟦P_s⟧). The series-level minimum detectable effect was ⟦mde3⟧ (range ⟦mde_lo3⟧ to ⟦mde_hi3⟧), about two-fifths of the market’s skill over "
        "the base rate; in simulation the test held its level and had ⟦pw_own_lo⟧% to ⟦pw_own_hi⟧% power at that effect. Across "
        "⟦ld_n_ingame⟧ in-game benchmarks, tick-level inference returned a market advantage for ⟦ld_tick_mkt⟧ and a model advantage for ⟦ld_tick_model⟧, and sampling the game "
        "clock evenly instead of weighting by trades moved the pre-specified estimate to ⟦gc_v1⟧; series-level inference separated none of these versions from "
        "the market. The design did detect the market’s advantage over pre-game forecasts (⟦ld_elo_adv⟧; ⟦P_elo⟧) and a contrast in response "
        "half-life between kinds of scoring event (⟦h3b_eff⟧ seconds; ⟦P_h3b⟧), which average price paths showed was not a difference in speed. Two silent errors, an "
        "unread exchange contract and a game clock that ran through stoppages, each moved estimates by more than twice a tick-level interval’s width.")
    T["T_ALIGNMENT"] = (
        "the price showed no movement before the time stamp of a field goal (⟦al_fg3_0⟧% and ⟦al_fg2_0⟧% of the eventual 2-minute move at the stamp, for 3-point and 2-point "
        "field goals) and most of its movement within 10 seconds after it (⟦al_fg3_10⟧% and ⟦al_fg2_10⟧%). A model that reads the score at the stamp therefore runs a few seconds "
        "ahead of the price, a head start that sensitivity analyses address. Free throws were largely anticipated: ⟦al_ft_0⟧% of their move was in the price before the event.")
    T["T_SIMULATION_METHODS"] = (
        "The test and the minimum detectable effect were checked by simulation in 3 ways (Multimedia Appendix 1). The first keeps the 15 series, their tick counts, and the size "
        "of each series’ residual and re-signs the residuals at random; it shares the test’s own assumption of sign symmetry and checks only the t approximation. The second "
        "does not share it: games, with their tick counts, are resampled into the real structure of 15 series and a normal series effect is added, set in turn to its estimate, "
        "to zero, and to the value that reproduces the observed standard error, with a deliberately skewed, heavy-tailed variant as a stress case. The third uses real series: "
        "on the playoff games of ⟦hist_n_post⟧ earlier postseasons (⟦hist_series⟧ series), v1 was compared with the complete closed form, the pooled difference was treated as "
        "the truth, and 15 series were drawn with replacement, which imposes no symmetry. Each design used 10,000 replicates.")
    T["T_SIMULATION_RESULTS"] = (
        "The test held its level without the symmetry assumption (Figure 2; Multimedia Appendix 1). Under no true difference it rejected in ⟦pw_size_lo⟧% to ⟦pw_size_hi⟧% of "
        "replicates across the 3 resampling designs and in ⟦hist_size⟧% on the earlier postseasons; in the skewed, heavy-tailed stress case it rejected in ⟦pw_size_stress⟧%. "
        "The analytic minimum detectable effect was mildly optimistic. Tested at its own minimum detectable effect, each resampling design rejected in ⟦pw_own_lo⟧% to "
        "⟦pw_own_hi⟧% of replicates instead of 80%, and the earlier postseasons gave ⟦hist_pw_mde⟧%. The game-level test was less robust: with the series effect set to "
        "reproduce the observed series-level standard error, the test with games as clusters rejected a true null in ⟦gl_size_cal⟧% of replicates. This is the reason the "
        "series is the primary unit here although the correlation within series is not itself detectable.")
    T["T_POWER_CAPTION"] = (
        "Power of the series-level wild cluster bootstrap-t: the analytic curve behind the minimum detectable effect, and simulated rejection rates (10,000 replicates per point) "
        "under the conditional sign-flip design and under a design with series and game components that imposes no sign symmetry and is calibrated to the observed standard error.")
    T["T_H3_ROBUST"] = (
        "Four checks qualify how this contrast should be read (Multimedia Appendix 1). It was not produced by free throws, which made up ⟦h3_ft_share⟧% of the comparison group: "
        "against other field goals alone the differences were ⟦h3a_fg⟧ seconds (⟦P_h3a_fg⟧) and ⟦h3b_fg⟧ seconds (⟦P_h3b_fg⟧). It survived a control for the size of the event "
        "(⟦h3_jump_lo⟧% to ⟦h3_jump_hi⟧% of the coefficient retained with the model-implied size as a covariate). Under definition A it did not survive the handling of events "
        "that never reached the midpoint: with those events kept and censored at 300 seconds, the difference was ⟦h3a_rmst⟧ seconds (⟦P_h3a_rmst⟧), so the definition A result "
        "holds only among the ⟦h3a_share⟧% of events that definition retains. Definition B, which retains nearly all events, was unchanged (⟦h3b_rmst⟧ seconds; ⟦P_h3b_rmst⟧). "
        "Finally, the average price paths do not show a difference in speed (Figure 5). Scaled by their own 2-minute move, the paths for 3-point and 2-point field goals reached "
        "half of that move ⟦agg_hl3⟧ and ⟦agg_hl2⟧ seconds after the stamp; 3-point field goals were behind at 5 seconds (difference ⟦path5⟧ of the move; 95% CI ⟦path5_lo⟧ to "
        "⟦path5_hi⟧) and indistinguishable afterward. The per-event half-life therefore detects a difference between kinds of event that is reproducible across series but is "
        "not a difference in how fast the price absorbs them. A larger move (⟦mv3⟧ vs ⟦mv2⟧ cents on average) stands further above trade-to-trade noise and above the events "
        "that follow, and reaches a per-event midpoint sooner for that reason.")
    T["T_PATHS_CAPTION"] = (
        "Mean price path around 3-point and 2-point field goals, signed toward the scoring team and divided by its own level 120 seconds after the play-by-play time stamp. "
        "Bands are pointwise 95% intervals from a bootstrap over series.")
    T["T_REFERENCE_RERUN"] = (
        "Replacing v1 with the complete closed-form model as the reference changed 2 of these 3 readings (Multimedia Appendix 1). For H2, the share of redraws in which the test "
        "rejected fell from ⟦h2_rej⟧% to ⟦ref_h2_rej⟧% (median ⟦P_ref_h2⟧), so much of what looked like intermittent disequilibrium was the misfit of v1. The definition A "
        "contrast of H3 was similar (⟦ref_h3a⟧ seconds; ⟦P_ref_h3a⟧). For H4 the answer reversed. Hit rates were ⟦ref_h4_lo⟧ to ⟦ref_h4_hi⟧, and ⟦ref_h4_met⟧ of the 8 "
        "specifications met the pre-specified criterion, with a hit rate detectably above 0.5 and a net average profit whose interval lay above zero (⟦ref_h4_pnl_lo⟧ to "
        "⟦ref_h4_pnl_hi⟧ per share). We do not read this as a tradable inefficiency, for 3 reasons. The rule trades toward a model that reads each score at the play-by-play "
        "stamp, seconds before the price moves; with the model shown each event 5 seconds late, ⟦ref_h4_met_lag⟧ specifications still met the criterion. Entry and exit are at "
        "last-fill prices, so a rule that fades price moves also collects bid-ask bounce, which cannot be removed without quotes. And the analysis was run after the "
        "pre-specified one had failed. What it does establish is that the pre-specified answer to H4, like the answer to H1, depended on the benchmark.")
    T["T_SAMPLE_CORRECTION"] = (
        "The first error was in collection. The first collection read only 1 of the 2 exchange contracts. It found ⟦lin_census⟧ games with any trade, of which ⟦lin_first⟧ had "
        "in-play prices and formed the first analysis sample; ⟦lin_none⟧ first-round games had no trade on that contract and ⟦lin_thin⟧ had too few to yield an in-play price, "
        "and all ⟦add_games⟧ were absent without any error being raised. A second scan restored ⟦lin_step2⟧ of them and a third, of the first 3 days of the playoffs, the "
        "remaining ⟦lin_step3⟧ (Multimedia Appendix 1). On the first ⟦lin_first⟧ games the estimate as first reported was ⟦orig_eff⟧ (tick-level 95% CI ⟦orig_lo⟧ to ⟦orig_hi⟧). "
        "Restoring the missing games reduced it to ⟦eff4_old_u⟧, a change ⟦moved_x⟧ times the width of the tick-level interval, and the tick-level interval went on excluding "
        "zero.")
    T["T_HETEROGENEITY"] = (
        "The restored games differ from the others. On the repaired data, the difference was ⟦het_rest⟧ over the ⟦add_games⟧ restored games and ⟦het_orig⟧ over the other "
        "⟦lin_first⟧, a contrast of ⟦het_con⟧ (95% CI ⟦het_con_lo⟧ to ⟦het_con_hi⟧; ⟦P_het⟧) that exceeds the minimum detectable effect of the whole sample. It arose because the "
        "market scored worse in the restored games (Brier ⟦het_mk_rest⟧ vs ⟦het_mk_orig⟧), not because the model scored better (⟦het_md_rest⟧ vs ⟦het_md_orig⟧). We cannot say "
        "why. The restored games are almost exactly the games carried by the older exchange contract, and all of them are first-round games, so contract generation, playoff "
        "round, and date are 1 partition of the sample. The 2 contrasts that could separate them, round within the newer contract and contract within the first round, did not "
        "reject (⟦P_het_round⟧ and ⟦P_het_gen⟧); with games weighted equally the main contrast did not reject either (⟦P_het_ge⟧); and the top and bottom thirds of games by trading activity "
        "did not differ (P≥⟦P_het_liq_bare⟧). The contrast is 1 of ⟦het_n_con⟧ examined and is unadjusted. We report it because a pooled estimate whose sign differs between "
        "2 parts of the sample should not be read as 1 quantity. The trade record itself reconciled with Polymarket’s published figures: for the ⟦rec_in_n⟧ markets opened "
        "inside the scanned period, on-chain volume matched the platform’s reported volume to within ⟦rec_in_tol⟧ in every market, and the ⟦rec_pre_n⟧ markets opened before "
        "the scan began fell short by up to ⟦rec_pre_max⟧%, in proportion to the days they had been open, as trading before tip-off outside the scanned period would produce.")
    T["T_PRINCIPAL_1"] = (
        "Four findings stand out. First, the unit of resampling decided significance. The same estimate had an interval ⟦s_x0⟧ times as wide when series instead of ticks were "
        "resampled, and the wider interval included zero. Most of that widening was already present at the game level (⟦g_x0⟧-fold), so the conclusion does not rest on the "
        "choice between games and series, although simulation favored the series. Second, the wider interval is not evidence that the market holds no advantage. The design "
        "could detect only a difference of about ⟦mde3⟧ in Brier score, about two-fifths of the market’s skill over the base rate, and that figure is itself uncertain "
        "(plausible range ⟦mde_lo3⟧ to ⟦mde_hi3⟧); the differences among reasonable in-game models are several times smaller. A fixed-horizon design with 1 observation per "
        "game had a detection limit of the same order. Third, 2 choices of specification decided the size and the sign of what was measured. With tick-level inference, the "
        "choice among ⟦ld_n_ingame⟧ in-game benchmarks produced a market advantage or a model advantage, each apparently decisive, and the choice among 3 weightings of the same "
        "games moved the estimate for the pre-specified model from ⟦eff4⟧ to ⟦gc_v1⟧. With series-level inference, none of these versions was distinguishable from the market.")
    T["T_PRINCIPAL_2"] = (
        "Fourth, the design did detect effects that were large relative to its resolution, and the detections needed as much care as the nulls. The market’s advantage over "
        "forecasts with no in-game information was detected. A contrast in response half-life between kinds of scoring event was detected and did not depend on the composition "
        "of the comparison group, but average price paths showed that it was not a difference in speed. The trading rule failed as specified and passed when a better model was "
        "the reference, which we attribute at least in part to the model’s head start in time and to last-fill prices. Clustered inference thus discriminated between effects "
        "instead of removing all of them; what a detected effect meant was a separate question each time. Three further choices of the same kind surfaced in our own pipeline: "
        "which exchange contract the collector read, how the game clock was assigned to a tick, and where the random comparison windows of H2 fell. Each changed a result, and "
        "none was visible in the output.")
    T["T_LIMITATIONS_1"] = (
        "The study covers 1 platform, 1 sport, and 1 postseason, and the limit we report is the limit of this sample. The regular season traded on the same contracts and is "
        "recoverable by the same method; its 1,230 games are close to the ⟦g_gneed⟧ that the observed difference would need if games were independent and well short of what "
        "it would need if they are not. Series are not independent clusters: 16 teams contest the 15 series, and the 2 Finals teams appear in 4 series each, so dependence "
        "through teams would widen the intervals further, and we did not compute intervals robust to it. The minimum detectable effect rests on a standard error estimated from "
        "15 clusters, and the simulations suggest that the formula overstates power by a few percentage points. Those simulations resample this postseason or compare 2 models "
        "on earlier ones, whose record lacks the deciding game of ⟦hist_short⟧ series; neither is an independent replication of a market-versus-model comparison. The "
        "pre-specification cannot be verified from version-control history. The benchmark comparison, the alternative weightings, the fixed-horizon tests, and every check added "
        "to H2, H3, and H4 were chosen after the main results were known, and the tree-based model was untuned. Ratings were frozen before the playoffs, which handicaps every "
        "benchmark that uses them. Contract generation, playoff round, and date could not be separated in the subset analysis.")
    T["T_LIMITATIONS_2"] = (
        "Prices are last fills, not midquotes, so bid-ask bounce adds noise to the market’s Brier score, can produce short-horizon reversal, and favors any rule that fades price "
        "moves. The models read the score at the play-by-play time stamp, which the price follows by several seconds; this favors the models in every tick-level comparison and "
        "in H4, and the 5-second sensitivity analysis bounds the effect without correcting it. The game clock is held at the last event and is too high by up to the time to the "
        "next one. The game-clock weighting covers regulation only. The H4 hit rate has 0.5 as its fair value only for bets entered at a price of 0.5, and the H2 comparison "
        "windows overlap post-event windows; both were pre-specified and are reported as specified. The analysis layer was re-implemented for the corrected sample and validated "
        "against the published values of the first sample. One supporting check of the first analysis, a comparison of half-lives within cells of game time and trading density, "
        "could not be reproduced as originally constructed and is not relied on; the controls for the size of the event take its place. A logarithmic score was not computed. "
        "In 1 game, ⟦leak_ticks⟧ ticks time-stamped after the final buzzer remain in the sample because of events recorded late; removing them changes no reported digit.")
    return {k: K.sub(lambda m: N[m.group(1)], v) for k, v in T.items()}


# ====================================================================================================== Multimedia Appendix 1
APPENDIX = [
    ("h2", "Simulation of the Test"),
    ("p", "Table S1 gives the rejection rate of the series-level test under each simulation design described in the Methods. With the estimated variance components (a "
          "correlation of ⟦icc_series⟧ between game means within a series) the observed standard error lies in the upper part of the simulated distribution, so the designs "
          "that use those components have smaller minimum detectable effects of their own; the design calibrated to the observed standard error requires a within-series "
          "correlation several times the estimate. At the game level, the test rejected a true null in ⟦gl_size_ind⟧% of replicates when games were independent, ⟦gl_size_i⟧% "
          "with the estimated series component, and ⟦gl_size_cal⟧% with the calibrated one. Of the ⟦hist_n_post⟧ earlier postseasons taken singly, ⟦hist_rej0⟧ rejected a zero "
          "difference between the 2 models (pooled difference ⟦hist_delta⟧); 4 of those postseasons are in the models’ training data."),
    ("table", "s_sim"),
    ("h2", "Fixed-Horizon Comparison"),
    ("table", "s_hz_dm"),
    ("table", "s_hz_enc"),
    ("h2", "Weighting of Observations"),
    ("figcap", 1, "estimands", "Brier difference from the market for 4 models under 3 weightings of the observations, with series-level 95% intervals obtained by inverting the "
                               "wild cluster bootstrap-t."),
    ("h2", "Heterogeneity of the Primary Outcome"),
    ("table", "s_het"),
    ("table", "s_het_con"),
    ("h2", "Lineage of the Sample"),
    ("table", "s_lineage"),
    ("h2", "Completeness of the Trade Record"),
    ("table", "s_recon"),
    ("h2", "Reaction-Speed Contrast"),
    ("table", "s_h3"),
    ("table", "s_align"),
    ("h2", "Secondary Outcomes With the Closed-Form Model as Reference"),
    ("table", "s_ref"),
    ("h2", "Sensitivity to the Clock Rule"),
    ("table", "s_clock"),
]
