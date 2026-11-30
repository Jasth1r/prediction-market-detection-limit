# -*- coding: utf-8 -*-
"""Text of the JMIR-format manuscript (v1.4): a condensed rewrite of v1.3 in the structure of a
JMIR original paper - structured abstract, Introduction / Methods / Results / Discussion, tables
with notes, figures at the end, AMA-style numbered references.

Every sample-dependent figure is a ⟦key⟧ filled by build_jmir.py from the same result files as
v1.3 (paper_numbers + v13_overrides.extra_numbers, whose asserts guard the qualitative claims).
Citations are written {{key}} or {{key1,key2}} and numbered in order of first appearance.
Blocks: ("h1"|"h2", text)  ("p", text)  ("table", id)  ("figcap", n, text)

Figures sit in the text, each above its caption. Sections for which the author supplied no
information are left out (Acknowledgments, Funding, Conflicts of Interest), and there is no
"Supplementary Files" part at the end.
"""

TITLE = "The Identification Boundary of In-Play Market-Versus-Model Comparisons Under Cluster Dependence: Minimum Detectable Effect Study"
RUNNING = "Zhang"
AUTHORS = [("Jinlai Zhang", "1", "")]
AFFILIATIONS = ["Informatics (Data Science Track), Information School, University of Washington, Seattle, US"]
CORRESPONDING = ["Jinlai Zhang", "", "Informatics (Data Science Track)", "Information School", "University of Washington", "Seattle", "US", "Email: jinlaiz@outlook.com"]

ABSTRACT = [
    ("Background", "Prediction-market prices are routinely benchmarked against statistical models. In-play markets invite doing this on tick-level data, where a price series multiplies "
     "observations without multiplying independent outcomes. How much precision such data carry, and how large a difference one postseason can detect, has not been reported."),
    ("Objective", "We aimed to quantify how the unit of resampling changes the conclusion of an in-play market-versus-model comparison, to report the minimum detectable effect of the "
     "design, and to examine how the measured market advantage depends on the benchmark model."),
    ("Methods", "We compared Polymarket in-play prices for all ⟦games⟧ games of the 2026 National Basketball Association playoffs (⟦ticks⟧ in-play price ticks; 15 series) with a "
     "pre-specified logistic win-probability model and a pre-specified 1-term variant. The outcome was the mean per-tick difference in Brier score (model minus market). We estimated it "
     "under tick-level bootstrap and under game-level and series-level cluster inference (wild cluster bootstrap-t; 9999 replicates), computed the minimum detectable effect at 80% "
     "power, checked it by simulation, and repeated the comparison for ⟦ld_n⟧ benchmarks in an exploratory analysis. Three further pre-specified hypotheses about price dynamics were "
     "secondary outcomes."),
    ("Results", "The market’s Brier advantage over the pre-specified model was ⟦eff4⟧ (tick-level 95% CI ⟦t_lo4⟧ to ⟦t_hi4⟧). The series-level interval was ⟦s_x⟧ times as wide "
     "(95% CI ⟦s_lo4⟧ to ⟦s_hi4⟧; ⟦P_s⟧). The series-level minimum detectable effect was ⟦mde4⟧: ⟦inv_ratio⟧ times the estimate and ⟦mde_skill⟧% of the market’s entire skill over "
     "the base rate. Simulated power at that value was ⟦pw_mde⟧%. Across ⟦ld_n_ingame⟧ in-game benchmarks, tick-level inference returned a market advantage for ⟦ld_tick_mkt⟧, a tie "
     "for 1, and a model advantage for 1; series-level inference separated none of them from the market. The design did detect the market’s advantage over pre-game forecasts "
     "(⟦ld_elo_adv⟧ against a pre-game rating model; ⟦P_elo⟧) and its faster absorption of high-information scoring events (⟦h3b_eff⟧ seconds; ⟦P_h3b⟧). Correcting a collection "
     "error that had removed most first-round games reduced the estimate from 0.0163 to ⟦eff4u⟧ without changing the tick-level verdict."),
    ("Conclusions", "In in-play comparisons, the unit of resampling decides significance, and the benchmark’s specification decides the size and even the sign of the measured "
     "advantage. One postseason can detect only differences close to the market’s whole skill. Reports of such comparisons should state the resampling unit, the effective number of "
     "clusters, and the minimum detectable effect."),
]
KEYWORDS = "prediction markets; forecasting; sports analytics; basketball; statistical power; cluster analysis; bootstrap; Brier score; reproducibility of results"

BODY = [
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
    ("p", "What we did not find reported is the detection capability of an in-play market-versus-model comparison: once the unit of inference is repaired, how large a difference "
          "could the design have seen? A confidence interval says which values are compatible with the data; a minimum detectable effect says which true differences the design "
          "would probably have found {{bloom}}. Without the second, a null result after clustering cannot be told apart from a design that was never able to answer the question."),
    ("p", "This study began with that error in our own analysis. A first comparison of Polymarket in-play prices with a logistic win-probability model for the 2026 National "
          "Basketball Association (NBA) playoffs resampled price ticks as if they were independent and found a decisive market advantage. Here we report the same comparison under "
          "3 units of resampling. Our objectives were (1) to quantify how the unit of resampling changes the conclusion, (2) to report the minimum detectable effect of a "
          "1-postseason design, and (3) to examine how the measured advantage depends on the benchmark model. Three further pre-specified hypotheses about price dynamics serve as "
          "secondary outcomes and show which kinds of effect the same design can and cannot detect."),

    ("h1", "Methods"),
    ("h2", "Study Design"),
    ("p", "This was an observational forecast-comparison study of 1 postseason. The benchmark model, a 1-term variant of it, and 4 hypotheses (H1 to H4) were fixed in the project’s "
          "source code before any market-versus-model result existed; they were not lodged with a public registry, so we describe them as pre-specified. A comparison across "
          "⟦ld_n⟧ benchmark models was added afterward and is reported as exploratory. Every number in this paper is written into the manuscript by a script from the analysis "
          "output files; an extended technical report with all tables, limitations, and reproducibility notes is provided in Multimedia Appendix 1."),
    ("h2", "Data Sources and Sample"),
    ("p", "Market data were the on-chain fills of Polymarket’s NBA game-winner contracts. Polymarket ran 2 generations of its exchange contracts during the 2026 playoffs, and both "
          "were scanned. The merged record held ⟦sc_trades⟧ trades in ⟦sc_markets⟧ playoff markets, of which ⟦games⟧ matched a game that was played; ESPN’s schedule lists ⟦espn_n⟧ "
          "postseason games between April 18 and June 13, 2026, and all of them are in the sample. The price series records the home-side price at every second in which a trade "
          "occurred (⟦mticks⟧ price ticks). Game data were ESPN play-by-play records (⟦pbp⟧ events, of which ⟦scoring⟧ were scoring events). A scoring event was flagged as high "
          "information by pre-specified rules; ⟦hi⟧ events carried the flag, ⟦three_pct⟧% of them 3-point shots."),
    ("p", "The analysis sample was restricted to in-play ticks, that is, ticks after the first play-by-play event of a game and before its end. This left ⟦ticks⟧ ticks "
          "(⟦inplay_pct⟧% of all ticks) in ⟦games⟧ games and 15 best-of-7 series (Table 1). Models were trained on a separate panel of games from "
          "the 2020-21 to 2023-24 seasons (⟦ld_train_games⟧ games), with the 2024-25 season (⟦ld_test_games⟧ games) held out as a test season."),
    ("table", "sample"),
    ("h2", "Benchmark Models"),
    ("p", "The pre-specified benchmark (v1) was a logistic regression of the home team’s win on its lead, the seconds remaining, and the pre-game Elo rating difference. Ratings "
          "were updated game by game across the training seasons (K=15; home advantage of 65 points inside the rating update) and were held at their end-of-regular-season values "
          "for the 2026 playoffs. Because every row is written from the home team’s side, the fitted intercept carries home advantage. The model has no interaction terms, which "
          "was a stated simplification: the value of a lead should grow as time runs out. The pre-specified variant (v2) adds the single term lead × seconds remaining and was "
          "declared in advance as the counterfactual for this simplification."),
    ("p", "The exploratory comparison used ⟦ld_n⟧ benchmarks trained on the same seasons with the same estimator settings: 2 pre-game forecasts (the Elo difference alone and "
          "the market’s own last price before tip-off, held fixed); a model with lead and clock but no Elo; v1; v2; 2 models built on the lead divided by the square root of the "
          "time remaining, the functional form implied by a Brownian-motion model of the score {{stern}}, one with Elo entering as in v1 and one with Elo scaled by the square root "
          "of the time remaining; and gradient-boosted trees on v1’s 3 inputs, a flexible learner of the kind often used for win probability {{lock}}, left untuned."),
    ("h2", "Outcomes"),
    ("p", "The primary outcome (H1) was the mean per-tick difference in Brier score {{brier}} between the benchmark and the market (benchmark minus market), so that a positive "
          "value favors the market. The primary estimand weights ticks equally; a version that weights games equally was a sensitivity analysis. The Murphy decomposition "
          "{{murphy}} was used to locate the difference in resolution or reliability."),
    ("p", "Secondary outcomes followed 3 pre-specified hypotheses. H2 (disequilibrium) compared the share of time the market and model differed by more than a threshold (the "
          "90th percentile of their absolute difference) in the 60 seconds after scoring events with the same share in an equal number of randomly placed windows. H3 (reaction "
          "speed) compared, between high-information and other scoring events, the time for the market price to move halfway from its level at the event to a reference target; the "
          "target was the model’s probability just after the event (definition A) or the market’s own price 300 seconds later (definition B). H4 (tradability) scored a rule that "
          "bets against the market’s divergence from the model, under 2 triggers and 4 holding periods, by its hit rate against 0.5 and its average profit before and after a 0.5% "
          "fee; the pre-specified criterion required both a hit rate above 0.5 and a positive average profit."),
    ("h2", "Statistical Analysis"),
    ("p", "Each estimate was evaluated under 3 units of resampling: the tick (a flat bootstrap that treats ticks as independent), the game, and the playoff series. For clustered "
          "inference we used the cluster-robust standard error and the wild cluster bootstrap-t with the null hypothesis imposed {{cgm}}, with Rademacher weights and, in parallel, "
          "6-point weights {{webb}}, because series of 4 to 7 games give clusters of unequal size {{mw17}}. All bootstrap quantities used 9999 replicates. Percentile cluster "
          "intervals are reported to show interval width; tests were read from the wild cluster bootstrap-t. The effective number of clusters was computed from cluster sizes {{carter}}. "
          "Tests were 2-sided at the 5% level, with no adjustment for multiple comparisons."),
    ("p", "The minimum detectable effect at 80% power was the cluster-robust standard error multiplied by the sum of the 97.5th and 80th percentiles of the t distribution with "
          "G−1 degrees of freedom, where G is the number of clusters {{bloom}}. We checked this approximation by simulation: 10,000 replicates per effect size kept the 15 series, "
          "their tick counts, and the size of each series’ residual, re-signed the residuals at random, added a true effect, and applied the same test. Post hoc power at the "
          "observed effect is a transform of the P value and is not used as evidence {{hoenig}}. For H2, whose comparison windows are a random draw, the estimate and the test were "
          "recomputed over ⟦h2_draws⟧ redraws. The primary result was re-estimated with each of the 16 teams left out in turn."),
    ("h2", "Ethical Considerations"),
    ("p", "The study used public blockchain transaction records and public sports statistics. No human participants were recruited, and no individual trader was identified or "
          "profiled."),

    ("h1", "Results"),
    ("h2", "Primary Outcome Under 3 Units of Resampling"),
    ("p", "Over ⟦ticks⟧ in-play ticks, the market’s Brier score was ⟦mbrier4⟧ and the v1 model’s was ⟦modbrier4⟧, a difference of ⟦eff4⟧. Resampling ticks gave a 95% CI of "
          "⟦t_lo4⟧ to ⟦t_hi4⟧, which excludes zero by a wide margin (Table 2; Figure 1). Resampling games widened the interval ⟦g_x⟧-fold and resampling series widened it "
          "⟦s_x⟧-fold; both intervals include zero (⟦P_g⟧ and ⟦P_s⟧). The v2 model behaved the same way: its tick-level interval excluded zero and its clustered intervals did not. "
          "The 2 weight schemes of the wild bootstrap agreed to within ⟦wdiff⟧."),
    ("p", "Weighting games equally moved the estimate to ⟦ge_mean4⟧ and did not change this pattern: a flat tick bootstrap of the game-equal estimator still excluded zero (95% CI "
          "⟦ge_tick_lo⟧ to ⟦ge_tick_hi⟧), whereas treating each game as 1 observation did not (⟦P_ge⟧). The market was ahead in ⟦sign_k⟧ of ⟦sign_n⟧ games (sign test ⟦P_sign⟧). "
          "With each team left out in turn, the series-level test never rejected (P values from ⟦p_loto_min⟧ to ⟦p_loto_max⟧), but the point estimate ranged from ⟦loto_sas⟧ without "
          "San Antonio to ⟦loto_hou⟧ without Houston."),
    ("table", "ladder3"),
    ("figcap", 1, "Brier score difference between each pre-specified model and the market under tick-level and series-level resampling. Filled markers show intervals that exclude "
                  "zero."),
    ("h2", "Minimum Detectable Effect"),
    ("p", "At the series level, the minimum detectable effect for the primary outcome was ⟦mde4⟧, and the observed difference was ⟦ratio2⟧ of it. A test of a true difference of "
          "the observed size would have rejected about ⟦pow0⟧% of the time, and reaching 80% power for a difference that small would take roughly ⟦gneed⟧ series, or about "
          "⟦g_gneed⟧ games at the game level. These figures assume the observed difference is the true one, which the leave-one-team-out range above does not support, so we also "
          "express the boundary on scales that do not depend on it. The minimum detectable effect equals ⟦mde_skill⟧% of the market’s whole skill over the base rate (⟦mkt_skill⟧ "
          "in Brier units) and ⟦mde_v2x⟧ times the test-season difference between v1 and v2 (0.0044). Differences between reasonable in-game models are several times smaller than "
          "anything 1 postseason can resolve."),
    ("p", "The simulation agreed closely with the formula (Figure 2). At the analytic minimum detectable effect the test rejected in ⟦pw_mde⟧% of replicates instead of 80%, at the "
          "observed difference in ⟦pw_obs⟧%, and under no true difference in ⟦pw_size⟧%. The analytic boundary is therefore slightly optimistic."),
    ("figcap", 2, "Simulated power of the series-level wild cluster bootstrap-t (10,000 replicates per point) and the analytic curve behind the minimum detectable effect."),
    ("h2", "Dependence on the Benchmark Model"),
    ("p", "Table 3 repeats the comparison for ⟦ld_n⟧ benchmarks. At the tick level, the benchmark decided the finding. The market was ahead of ⟦ld_tick_mkt⟧ of the ⟦ld_n_ingame⟧ "
          "in-game benchmarks with intervals that excluded zero, level with 1, and behind 1: against the complete closed-form model the difference was ⟦ld_stern2_adv⟧ (tick-level "
          "95% CI ⟦ld_stern2_tlo⟧ to ⟦ld_stern2_thi⟧), a decisive model advantage by the same standard that gave the market a decisive advantage over v1. At the series level, none "
          "of the ⟦ld_n_ingame⟧ in-game benchmarks could be told apart from the market; each stood at or below ⟦ld_max_ratio⟧ times its own minimum detectable effect."),
    ("p", "Three further readings follow. First, the design can detect a market advantage when it is large. Against the 2 forecasts that use no in-game information, the market "
          "was ahead by ⟦ld_elo_adv⟧ and ⟦ld_pre_adv⟧, and the series-level test rejected both (⟦P_elo⟧ and ⟦P_pre⟧). Neither pre-game forecast had meaningful skill on this sample "
          "(Brier ⟦ld_elo_b⟧ and ⟦ld_pre_b⟧ vs a base rate of ⟦ld_base⟧), so what the design detected, at ⟦ld_elo_ratio⟧ and ⟦ld_pre_ratio⟧ times its minimum detectable effect, "
          "was the whole of the market’s in-play skill. Second, the advantage over v1 reflects v1’s functional form. The 2 closed-form models had the lowest Brier scores on the "
          "held-out season (⟦ld_stern_test⟧ and ⟦ld_stern2_test⟧, vs ⟦ld_v1_test⟧ for v1 and ⟦ld_v2_test⟧ for v2), a ranking that owes nothing to the playoff sample, and they left "
          "playoff differences of ⟦ld_stern_adv⟧ and ⟦ld_stern2_adv⟧. Third, the rating input added little: the benchmark without Elo was closer to the market than v1 "
          "(⟦ld_nogame_adv⟧ vs ⟦ld_v1_adv⟧), as ratings frozen before the playoffs would produce. The gradient-boosted model was not tuned and scored worse than v1 on the test "
          "season; it supports no conclusion."),
    ("table", "benchmarks"),
    ("h2", "Where the Measured Advantage Came From"),
    ("p", "The difference of ⟦eff4⟧ was the net of ⟦gpos4⟧ contributed by ⟦npos⟧ games in which the market was ahead and ⟦gneg4⟧ contributed by ⟦nneg⟧ games in which the model was "
          "ahead (Figure 3). Two games of the Finals carried ⟦top2_w⟧% of the ticks and ⟦top2_e⟧% of the net difference. In both, the market and the model were on the same wrong "
          "side of 0.5 for 85% to 89% of ticks, and the model was the more extreme (Brier ⟦fin4_model⟧ and ⟦fin5_model⟧ vs 0.6227 and 0.4476 for the market): it treated a mid-game "
          "lead as nearly decisive, which is what a lead coefficient that cannot change with the clock produces."),
    ("p", "The Murphy decomposition placed most of the difference in resolution (market ⟦mu_res_m⟧ vs model ⟦mu_res_v⟧ at 20 bins) and the rest in reliability (⟦mu_rel_m⟧ vs "
          "⟦mu_rel_v⟧); the share attributed to resolution varied from ⟦sh_min⟧% to ⟦sh_max⟧% with the number of bins, but the market was better on both components at every bin "
          "count. In a fourth-quarter calibration check against historical win rates, v1’s mean absolute error was ⟦cal_ratio⟧ times the market’s (⟦cal_v1⟧ vs ⟦cal_mk⟧), and "
          "v2’s (⟦cal_v2⟧) was close to the market’s. The v2 term removed ⟦v2_rem⟧% of the playoff difference."),
    ("figcap", 3, "Per-game Brier score difference (model minus market) for the ⟦games⟧ games, sorted. The 2 labeled Finals games account for more than the whole net difference."),
    ("h2", "Secondary Outcomes"),
    ("p", "Table 4 places the pre-specified quantities on a common scale. The reaction-speed contrast (H3) was detected under both definitions. The median half-life was ⟦h3a_all⟧ "
          "seconds for all scoring events and ⟦h3a_hi⟧ seconds for high-information events under definition A, and ⟦h3b_all⟧ and ⟦h3b_hi⟧ seconds under definition B (Figure 4); the "
          "mean differences between high-information and other events were ⟦h3a_eff⟧ seconds (⟦P_h3a⟧) and ⟦h3b_eff⟧ seconds (⟦P_h3b⟧). The contrast held with every team left out "
          "(P≤⟦p_h3a_loto⟧ and P≤⟦p_h3b_loto⟧) and was little changed by controls for game time and trading density (⟦cfa_ret⟧% and ⟦cfb_ret⟧% of the coefficient retained). "
          "Definition A counts only the ⟦h3a_share⟧% of scoring events whose price reached the midpoint within 300 seconds; definition B covers ⟦h3b_share⟧%."),
    ("p", "The disequilibrium contrast (H2) was not reliably detected. Averaged over ⟦h2_draws⟧ redraws of the comparison windows, the difference in density was ⟦h2_mean4⟧; the "
          "series-level test had a median P value of ⟦p_h2med⟧ across redraws and rejected in ⟦h2_rej⟧% of them, with P values from ⟦p_h2min⟧ to ⟦p_h2max⟧. The single seed "
          "fixed in the analysis code gave ⟦P_h2seed⟧ on this sample and ⟦P_h2seed77⟧ on an earlier sample that lacked 8 games, so a single draw is not a result. The comparison "
          "windows were also not free of events: ⟦h2_ov⟧% of randomly placed windows began within 60 seconds after a scoring event, which pulls the contrast toward zero."),
    ("p", "The trading rule (H4) failed its pre-specified criterion in all 8 specifications. Held to the next scoring event, the event-triggered rule had a hit rate of ⟦tn_hit⟧ "
          "(⟦P_tn⟧), but after the fee its hit rate was ⟦tn_net⟧ and its average-profit interval included zero. At holding periods of 5 and 10 minutes the hit rate was below 0.5 "
          "in ⟦long_n⟧ of 4 specifications. This is not evidence of momentum. In ⟦h4_ag_e⟧% of event-triggered trades the rule backed the side priced below 0.5, at a mean price of "
          "⟦h4_px_e⟧, and a fairly priced bet at that price wins about that often; the observed hit rates of ⟦h4_long_lo⟧ to ⟦h4_long_hi⟧ are what a fair price would show, and "
          "the gross average-profit intervals of those specifications included zero."),
    ("table", "quantities"),
    ("figcap", 4, "Cumulative distribution of the half-life of the market’s response to scoring events, for high-information and other events, under definitions A and B. Dots mark "
                  "medians."),
    ("h2", "Effect of the Sample Correction"),
    ("p", "The first collection read only 1 of the 2 exchange contracts and returned 54 games; ⟦no_v2_word⟧ first-round games had no trade on that contract and were absent "
          "without any error being raised. On those 54 games the estimate was 0.0163 (tick-level 95% CI 0.0159 to 0.0168). Restoring the missing games reduced it to ⟦eff4u⟧, a "
          "change ⟦moved_x⟧ times the width of the tick-level interval, and the tick-level interval went on excluding zero. Over the ⟦add_games⟧ restored games the model was the "
          "more accurate forecast (difference ⟦add_adv⟧)."),

    ("h1", "Discussion"),
    ("h2", "Principal Findings"),
    ("p", "Three findings stand out. First, the unit of resampling decided significance. The same estimate had an interval ⟦s_x⟧ times as wide when series instead of ticks were "
          "resampled, and the wider interval included zero. Most of that widening was already present at the game level (⟦g_x⟧-fold), so the conclusion does not rest on treating "
          "series as independent. Second, the wider interval is not evidence that the market holds no advantage. The design could detect only a difference of about ⟦mde3⟧ in Brier "
          "score, close to two-fifths of the market’s entire skill, and the differences among reasonable in-game models are several times smaller than that. Third, the benchmark’s "
          "specification decided the size and the sign of what was measured. With tick-level inference, the choice among ⟦ld_n_ingame⟧ in-game benchmarks produced a market "
          "advantage, a tie, or a model advantage, each apparently decisive; with series-level inference, none was distinguishable from the market."),
    ("p", "The same design did detect effects that were large relative to its resolution: the market’s advantage over forecasts with no in-game information and its faster "
          "absorption of high-information events. Clustered inference therefore discriminated between effects instead of removing all of them. Two further choices of the same kind "
          "surfaced in our own pipeline, which exchange contract the collector read and where the random comparison windows of H2 fell; each changed a result, and "
          "neither was visible in the output."),
    ("h2", "Comparison With Prior Work"),
    ("p", "Comparisons of markets with models at the level of the match {{forrest,song,spann,kovalchik}} do not face this problem, and the closest in-play study collapsed its "
          "data to 1 observation per match {{angelini}}. Our results quantify what happens when that step is not taken, and they agree with what adjacent literatures predict: "
          "dependence widens intervals for Brier scores {{wilks}} and for win-probability estimators {{brill}}. The contribution here is the size of the effect in a "
          "market-versus-model comparison and the statement of what such a design can detect, which the few-cluster literature {{cgm,cm15,mw17}} does not address because its "
          "concern is the rejection rate. The benchmark comparison is consistent with the Brownian-motion account of score progress {{stern}}: a model with that functional form "
          "matched the market, and the pre-specified logistic model did not. Work on over- and underreaction to in-play events {{choi}} gives a reason to expect the disequilibrium "
          "that H2 looked for; our H2 result is a power-limited non-detection, not a refutation."),
    ("h2", "Limitations"),
    ("p", "The study covers 1 platform, 1 sport, and 1 postseason, and the boundary we report is the boundary of this sample; the regular season traded on the same contracts, "
          "is recoverable by the same method, and would raise the number of clusters from 15 series to more than 1000 games. Series are not independent clusters: 16 teams contest "
          "the 15 series, and the 2 Finals teams appear in 4 series each, so team-level dependence would widen the intervals further. The minimum detectable effect is an "
          "approximation, although the simulation suggests it is only slightly optimistic. The benchmark comparison was not pre-specified, its rungs were chosen after the main "
          "results were known, and the tree-based model was untuned. Ratings were frozen before the playoffs, which handicaps every benchmark that uses them."),
    ("p", "Prices are last fills, not midquotes, so bid-ask bounce adds noise to the market’s Brier score and can produce short-horizon reversal. The H4 hit rate has 0.5 as its "
          "fair value only for bets entered at a price of 0.5, and the H2 comparison windows overlap post-event windows; both were pre-specified and are reported as specified. The "
          "reaction-speed result is a contrast between kinds of event inside the market, not a comparison of the market with another forecaster, and a larger price move reaches a "
          "midpoint sooner. The analysis layer was re-implemented for the corrected sample; its agreement with the original outputs, and 1 supporting check that could not be "
          "reproduced, are documented in Multimedia Appendix 1. Fixed-horizon tests of the Diebold-Mariano type and a logarithmic score were not computed."),
    ("h2", "Conclusions"),
    ("p", "A market-versus-model comparison on in-play data answers 2 questions with 2 different choices. The unit of resampling decides whether a difference is called "
          "significant, and the specification of the benchmark decides how large it is and which way it points. In this study, 1 postseason of tick data could detect only "
          "differences close to the market’s whole skill, so the headline comparison was never able to answer the question put to it. We recommend that such comparisons report "
          "the resampling unit, the effective number of clusters, the minimum detectable effect beside every clustered null result, the contracts or feeds that were read, and, "
          "where a comparison group is drawn at random, the result across draws."),

    ("h2", "Data Availability"),
    ("p", "The market data are public transaction records of the Polymarket exchange contracts on the Polygon blockchain, and the game data are public ESPN play-by-play records. "
          "The analysis code, the scripts that rebuild the sample and regenerate every table and figure, and the derived result files are held in the study repository and are "
          "available from the corresponding author."),
    ("h2", "Abbreviations"),
    ("abbr", [("H1-H4", "pre-specified hypotheses 1 to 4"), ("MDE", "minimum detectable effect"), ("NBA", "National Basketball Association")]),
    ("h2", "Multimedia Appendix 1"),
    ("p", "Extended technical report (version 1.3 of this manuscript): full methods, 12 tables, 15 figures, per-game results, 13 limitations, the record of the sample correction, "
          "and reproducibility notes."),
]

FIGURE_FILES = {1: ("01", "Model-versus-market difference under 2 resampling units."), 2: ("14", "Simulated and analytic power."),
                3: ("04", "Per-game Brier score difference."), 4: ("11", "Half-life of the market’s response to scoring events.")}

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
}
