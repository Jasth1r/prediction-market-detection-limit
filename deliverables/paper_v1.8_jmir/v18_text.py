# -*- coding: utf-8 -*-
"""Text of the v1.8 manuscript and its Multimedia Appendix 1: the v1.7 text with the changes that follow from four
analyses made after v1.7 (H2 measured in seconds, the tick weighting, dependence through teams, H4 profit bounds).

The v1.7 text is not copied. It is imported and changed here, block by block, so that every change is visible in CHANGES
and each one must match exactly once. New text follows the v1.7 rules: one idea per sentence, no semicolons in the main
clause, common transition words, all qualifiers kept, one term per concept (wall-clock time, scoring event, observation).
"""
import copy, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.7_jmir"))
import v17_text as B

TITLE, RUNNING, AUTHORS, AFFILIATIONS, CORRESPONDING, KEYWORDS = B.TITLE, B.RUNNING, B.AUTHORS, B.AFFILIATIONS, B.CORRESPONDING, B.KEYWORDS
# The reference list of v1.7 plus the open-source pipeline that read the newer exchange contract. It is credited from November 30 on.
# The version is the one in the project's checkout (cloned July 7, 2026, never updated). The builder numbers references by first citation.
REFS = dict(B.REFS)
REFS["poly_data"] = ("warproxxx. poly_data: a pipeline for fetching, processing, and analyzing Polymarket v2 trading data. Version of June 29, 2026 (commit "
                     "cab11bd). GitHub. Accessed July 7, 2026. https://github.com/warproxxx/poly_data")
ABSTRACT = copy.deepcopy(B.ABSTRACT)
INTRO, METHODS, RESULTS, DISCUSSION, BACK, APPENDIX = (copy.deepcopy(getattr(B, k)) for k in ("INTRO", "METHODS", "RESULTS", "DISCUSSION", "BACK", "APPENDIX"))

# (section, old text, new text): old must occur exactly once in that section's paragraphs
CHANGES = [
    # ---- Methods: why the tick weighting stays the estimand of the primary outcome
    ("METHODS",
     "In the second, there is 1 observation for every 10 seconds of regulation game clock, scored with the last trade price at that moment.",
     "In the second, there is 1 observation for every 10 seconds of regulation game clock, scored with the last trade price at that moment. We kept the tick "
     "weighting for the primary outcome because it was pre-specified. The tick-weighted estimand answers whether the price or the model was closer to the outcome "
     "at the moments when the market traded."),
    # ---- Methods: the fee is flat per share
    ("METHODS",
     "For H4, we ran the rule under 2 triggers and 4 holding periods, and we calculated profit before and after a 0.5% fee.",
     "For H4, we ran the rule under 2 triggers and 4 holding periods. We calculated profit before and after a flat fee of ⟦fee_c⟧ cents per share (0.5% of the $1 "
     "that a winning share pays)."),
    # ---- Methods: the added H2 comparison, measured in seconds
    ("METHODS",
     "For H2, the comparison windows are a random draw, so we recomputed the estimate and the test over ⟦h2_draws⟧ redraws.",
     "For H2, the comparison windows are a random draw, so we recomputed the estimate and the test over ⟦h2_draws⟧ redraws. We also compared each 60-second window "
     "after a scoring event with all other in-play time of the same game. This comparison was measured in seconds. Each second had the last trade price and the "
     "model’s probability at the most recent play-by-play event."),
    # ---- Methods: the standard error that allows dependence through teams
    ("METHODS",
     "re-estimated the result with each series and each team left out in turn.",
     "re-estimated the result with each series and each team left out in turn. For the significant results in the main comparisons, the fixed-horizon analysis, "
     "H3, and H4, we also computed a standard error that allows correlation between any 2 series that share a team. We did not let it fall below the series-level "
     "standard error. We compared the resulting t statistic with a t distribution with 14 degrees of freedom."),
    # ---- Results: the subset of ticks between events whose clock times differ
    ("RESULTS",
     "Dropping the ticks at which the clock was stopped did not remove this effect (⟦w_run_share⟧% of ticks remain; v1 ⟦w_run_v1⟧).",
     "Keeping only the ticks between 2 events of the same period whose clock times differ did not remove this effect (⟦w_run_share⟧% of ticks; v1 ⟦w_run_ge_v1⟧ "
     "with games weighted equally, against ⟦w_gc_v1⟧ at even clock intervals)."),
    # ---- Results: where the within-game weighting step comes from
    ("RESULTS",
     "Trades happen more often at moments when the market does relatively better than the models.",
     "Ticks are spread over wall-clock time, not over game-clock time. In regulation, the game clock was stopped for about ⟦stop_share⟧% of in-play time. Ticks "
     "also include overtime. Sampling on the game clock leaves out both. Not every stoppage shows in the play-by-play. So the subset above still contains ticks "
     "from time when the game clock was stopped. For v1, about ⟦ws_ot⟧% of the step within games came from overtime, ⟦ws_stop⟧% from time when the game clock was "
     "stopped, and ⟦ws_int⟧% from trading that is uneven over wall-clock time (Multimedia Appendix 1). Whether the clock was held at the last event or run down "
     "between events changed this step by less than 0.0001."),
    # ---- Results: H2, the comparison over all other time in seconds replaces the one counted in trades
    ("RESULTS",
     "We also used a comparison that is not drawn at random, namely all other in-play time of the same game. Against it, the difference was ⟦h2_fix⟧ (95% CI "
     "⟦h2_fix_ci⟧; ⟦P_h2_fix⟧), with a minimum detectable effect of ⟦h2_fix_mde⟧.",
     "We also used a comparison that is not drawn at random, namely all other in-play time of the same game, measured in seconds. Against it, the difference was "
     "⟦h2t⟧ (95% CI ⟦h2t_ci⟧; ⟦P_h2t⟧), with a minimum detectable effect of ⟦h2t_mde⟧. This small excess came from the breaks between periods, which are part of the "
     "comparison time. The share of seconds above the threshold was ⟦h2_sh_brk⟧% in the breaks, but ⟦h2_sh_post⟧% in the 60 seconds after scoring events and "
     "⟦h2_sh_live⟧% in other seconds within periods. With break seconds removed from both the windows after scoring events and the comparison time, the difference "
     "was ⟦h2t_nb⟧ (⟦P_h2t_nb⟧). The same comparison counted in trades instead of seconds gave ⟦h2_fix⟧. Trades are more frequent when the price and the model are "
     "far apart (⟦h2_sh_ticks⟧% of ticks but ⟦h2_sh_secs⟧% of seconds were above the threshold). So counting trades raised the share above the threshold in the "
     "comparison time and reversed the sign of the difference. We report the comparison in seconds because H2 is about random points in a game, not random trades."),
    ("RESULTS",
     "In other words, the estimate did not change, but its precision did.",
     "In other words, the estimate did not change, but its precision did. With the closed-form model as the reference and breaks removed, the comparison in seconds "
     "gave ⟦h2t_s2_nb⟧ (⟦P_h2t_s2_nb⟧). This was 1 of about a dozen exploratory variants (Multimedia Appendix 1). Its reference model was chosen after the results "
     "were known."),
    # ---- Results: H4 as net profit, with the profit the data cannot exclude
    ("RESULTS", "H4 as written requires a hit rate above 50% and a positive average profit.", "@@H4@@"),
    # ---- Discussion: the weighting, the trading rule, the disequilibrium test
    ("DISCUSSION",
     "This is because trades happen more often at moments when the market does relatively better.",
     "Ticks are spread over wall-clock time, not over game-clock time. So ticks also cover overtime and the time when the game clock is stopped. In addition, "
     "trading is uneven over wall-clock time."),
    ("DISCUSSION",
     "The trading rule passed with a better reference model, and it failed again after we removed 2 mechanical sources of profit.",
     "The trading rule showed a profit with a better reference model. After we controlled for 2 mechanical sources of profit, this profit was no longer "
     "significantly different from zero."),
    ("DISCUSSION",
     "The disequilibrium test gave opposite answers on different draws of its comparison windows.",
     "The disequilibrium test gave opposite answers on different draws of its comparison windows. Against all other in-play time of the same game, with v1 as the "
     "reference, its small excess came from the breaks between periods, not from time within periods. With the closed-form model as the reference, the excess was "
     "larger without the breaks."),
    # ---- Limitations: dependence through teams
    ("DISCUSSION",
     "Sixteen teams play in the 15 series, and 7 of the series include a finalist, but we did not compute intervals that are robust to dependence through teams.",
     "Sixteen teams play in the 15 series, and 7 of the series include a finalist. We therefore used a standard error that allows correlation between series that "
     "share a team (Methods). With it, the market’s advantage over the 2 pre-game forecasts, the closed-form model’s advantage over v1 and v2, and the H3 "
     "differences stayed significant (P≤⟦team_p_max⟧). Three other results that were already close to P=.05 were no longer significant. These were the "
     "closed-form shape’s advantage over v1 (⟦P_tm_v1_s⟧), v1 against the market with 2:00 left (⟦P_tm_2min⟧, and ⟦P_tm_2min10⟧ with the price read 10 seconds "
     "later), and the closed-form model’s weighting step within games (⟦P_tm_w_s2⟧). Two of the closed-form model’s H4 profit intervals above zero also included "
     "zero under this standard error. These were the divergence trigger held to the next scoring event (⟦P_tm_h4_d⟧) and, with entry at the next trade, the event "
     "trigger held to the next scoring event (⟦P_tm_h4_e⟧). The second had P<.001 with series as clusters. However, the model ranking rests on few series. Without "
     "San Antonio’s ⟦sas_n⟧ series, the closed-form model’s advantage over v1 was ⟦sas_v1_s2⟧ (⟦P_sas_v1_s2⟧)."),
    # ---- Appendix, implementation: the fee in the same words as everywhere else
    ("APPENDIX",
     "A hit is a positive profit before the fee, and the fee is 0.005 per share.",
     "A hit is a positive profit before the fee. The fee is ⟦fee_c⟧ cents per share."),
    # ---- review of v1.8: internal contradictions
    # H3: the scaled paths show 3-point field goals slower at 5 s, so "equally fast" did not match the sentence before it
    ("RESULTS",
     "So the first reaction was equally fast for both kinds of event.",
     "So 3-point field goals were not faster in the first reaction. They were slower at 5 seconds, and from 10 seconds on, the 2 paths did not differ "
     "significantly."),
    # fixed horizons: "several times more sensitive" holds as a share of the market's skill; in Brier units it holds for the closed form, not for v1
    ("RESULTS",
     "So early horizons are not more sensitive than the whole-game mean, but late horizons are several times more sensitive.",
     "So, relative to the market’s skill, early horizons are not more sensitive than the whole-game mean, but late horizons are several times more sensitive. "
     "For v1, this gain came only from the larger skill of the market late in the game. In Brier units, its minimum detectable effect with 2:00 left was "
     "⟦hz2_mde_v1⟧, close to its whole-game value of ⟦whole_mde_v1⟧ (Table 3). For the closed-form model, it fell from ⟦whole_mde_s2⟧ to ⟦hz2_mde_s2⟧."),
    ("DISCUSSION",
     "For late-game horizons it was several times smaller, and for 2 models compared with each other it was less than half as large.",
     "For late-game horizons, it was several times smaller as a share of the market’s skill. In Brier units, this was true for the closed-form model but not "
     "for v1. For 2 models compared with each other, it was less than half as large."),
    # ---- credit for the open-source pipeline that read the newer exchange contract (added November 30)
    # Methods names it and says what it was used for; the appendix gives the transport of each scan; Data Availability gives its license
    ("METHODS",
     "Polymarket used 2 generations of its exchange contracts during the 2026 playoffs, and we scanned both.",
     "Polymarket used 2 generations of its exchange contracts during the 2026 playoffs, and we scanned both. For the newer contract, we used poly_data, an "
     "open-source pipeline for Polymarket data {{poly_data}}. As its documentation states, this pipeline reads only the newer contract. For the older contract, "
     "we wrote our own scanner, which reuses parts of the pipeline’s code. We also used the pipeline’s code to match each fill to its market and to compute "
     "its price."),
    ("BACK",
     "and the derived result files.",
     "and the derived result files. The poly_data pipeline {{poly_data}} is third-party software under the GNU General Public License, version 3. It is "
     "available from its public repository."),
    ("APPENDIX",
     "scanned by block range.",
     "scanned by block range. The newer contract was read with the poly_data pipeline cited in the main text, through the HyperSync service. The older contract "
     "was read with our own scanner through public JSON-RPC endpoints. This scanner reuses the pipeline’s output format and helper functions. The pipeline’s "
     "code matched each fill of both contracts to its market and outcome token and computed its price."),
]

H4_NEW = (
    "H4 was not supported. H4 as written requires a hit rate above 50% and a positive average profit. With v1, the pre-specified reference, ⟦h4_written⟧ of the 8 "
    "specifications met this requirement on point estimates after the fee. However, none had a net profit interval above zero, and 0.5 is not the fair value of the "
    "hit rate (Multimedia Appendix 1). With the closed-form model as the reference, ⟦ref_h4_met⟧ of the 8 intervals were above zero. Two mechanical sources of profit "
    "explain much of this. A rule that bets against price moves collects bid-ask bounce on the triggering fill. Also, a model that reads the score at the time stamp "
    "trades ahead of the price. We used 2 controls for these sources: entry at the next trade and events shown 5 seconds late. With both controls together, no "
    "interval was above zero with either model. With v1 under both controls, all 8 point estimates were below zero. ⟦h4_v1b_below_w⟧ of the 8 intervals were also "
    "below zero, including all 4 at the 2 shortest holds. With the closed-form model, ⟦ref_h4_both_netpos⟧ of the 8 point estimates stayed positive. So in this "
    "sample, with the closed-form model and both controls, the data cannot exclude net profits of up to ⟦h4_ub_short⟧ cents per share at the 2 shortest holds. At "
    "10 minutes, the data cannot exclude net profits of up to ⟦h4_ub_10⟧ cents per share. These bounds may still include some profit from the head start, because "
    "a 5-second delay removes only part of it.")

H4_APPENDIX = (
    "In ⟦h4_ag_e⟧% of event-triggered trades with v1 as the reference, the rule bet on the side priced below 0.5. For the same entry price, quarter, and holding "
    "period, the price moved in the rule’s direction ⟦fair_lo⟧ to ⟦fair_hi⟧ of the time. We call this share the fair hit rate. So 0.5 is not the fair value of the "
    "hit rate. Hit rates at 5 and 10 minutes did not differ significantly from the fair hit rate (P≥⟦P_fair_long⟧). Hit rates at the 2 shortest holds were "
    "significantly higher than it (P≤⟦P_fair_short⟧; Table S⟦TS_s_h4_v1⟧). Table S⟦TS_s_h4_cf⟧ gives the same results with the closed-form model as the reference. "
    "Table S⟦TS_s_h4_ctrl⟧ counts the specifications that meet the criterion under 2 controls for mechanical profit. Table S⟦TS_s_h4_net⟧ has 1 row for each "
    "reference model and version: as specified, with each control alone, and with both controls. It shows how many net profit intervals were above or below zero "
    "and the largest net profit that the data cannot exclude. At the 2 shortest holds, the minimum detectable effect was ⟦h4_mde_lo⟧ to ⟦h4_mde_hi⟧ cents per share "
    "with the closed-form model under both controls. This is about the size of the fee (⟦fee_c⟧ cents per share).")


def _apply():
    secs = {"METHODS": METHODS, "RESULTS": RESULTS, "DISCUSSION": DISCUSSION, "BACK": BACK, "APPENDIX": APPENDIX}
    for name, old, new in CHANGES:
        hits = [i for i, b in enumerate(secs[name]) if b[0] == "p" and old in b[1]]
        assert len(hits) == 1 and secs[name][hits[0]][1].count(old) == 1, (name, old[:60], hits)
        i = hits[0]
        if new == "@@H4@@":                                               # the whole H4 paragraph is replaced
            secs[name][i] = ("p", H4_NEW)
        else:
            secs[name][i] = ("p", secs[name][i][1].replace(old, new))
    # appendix: the hit-rate detail moves here, and the new net-profit table follows the control table
    k = [i for i, b in enumerate(APPENDIX) if b == ("h2", "H4 (Tradability)")]
    assert len(k) == 1
    APPENDIX.insert(k[0] + 1, ("p", H4_APPENDIX))
    k = [i for i, b in enumerate(APPENDIX) if b == ("table", "s_h4_ctrl")]
    assert len(k) == 1
    APPENDIX.insert(k[0] + 1, ("table", "s_h4_net"))


_apply()
