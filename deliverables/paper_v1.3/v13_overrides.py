# -*- coding: utf-8 -*-
"""v1.3 text changes, applied to the templated v1.2 prose before it is rendered.

v1.3 = the complete 2026 playoff sample (85 of 85 games; data/w5_v1full/). Most of the text
follows from the numbers and needs no entry here. This file holds only what a number cannot
carry: sentences about the sample's completeness, and qualitative claims that were true on
77 games and are not on 85. Every such claim is guarded by an assert in extra_numbers(), so
building on a tree where it is false fails instead of printing it.

SUBS entries (applied in order, each must match exactly once):
  ("sub",  old, new)          old is the templated v1.2 wording (⟦key⟧ placeholders, one line)
  ("span", start, end, new)   replaces everything from start through end inclusive
"""
import json, re
from pathlib import Path
from scipy import stats
from _tpl_common import NEW_SIDE, WRAP
import v13_supplement_text as SUP
import v13_review_text as REV

SLUG = "full-playoffs"
ROOT = Path(__file__).resolve().parents[2]
RATIO_DISTINCT = True    # set in extra_numbers: False when both MDE conventions round to the same effect/MDE
TREE77 = "data/w5_v1merged"
MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"
c = lambda x: f"{x:,}"
WORDS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen".split()
TENS = {20: "twenty", 30: "thirty"}
word = lambda n: WORDS[n] if n < len(WORDS) else (TENS[n // 10 * 10] + ("-" + WORDS[n % 10] if n % 10 else ""))


def extra_numbers(tree, N, N77):
    global RATIO_DISTINCT
    RATIO_DISTINCT = N["ratio_lo2"] != N["ratio2"]
    J = lambda n, t=tree: json.loads((ROOT / t / n).read_text())
    SC, DESC, DG = J("v13_scope_counts.json"), J("v12_descriptives.json")["v1_merged"], J("w8_diagnostics.json")["v1_merged"]
    ACROSS, ANCH, W5H2 = J("h2_clustered_across_anchors.json")["v1_merged"], J("h2_anchor_sensitivity.json")["v1_merged"], J("h2_disequilibrium_results.json")
    H77 = J("w8_h234_reimpl.json", TREE77)["h2_dynamic_p90"]
    A77, A54 = J("h2_anchor_sensitivity.json", TREE77)["v1_merged"], J("h2_anchor_sensitivity.json", TREE77)["original"]
    C54 = J("h2_clustered_across_anchors.json", TREE77)["original"]
    X = {}

    # ---- scope (Section 3.1, Tables 3 and A3)
    v1, mg, s2, s1, op, sch = SC["v1"], SC["merged"], SC["scans"]["apr18_20"], SC["scans"]["apr21_28"], SC["openers"], SC["schedule"]
    assert mg["played"] == int(N["games"]) == sch["espn_post_season_completed"] == sch["in_sample"]
    assert not sch["on_schedule_not_in_sample"] and not sch["in_sample_not_on_schedule"] and sch["every_series_ends_at_four_wins"]
    assert s2["to_block"] + 1 == s1["from_block"] == 85804778 and s1["to_block"] == 86150378 and s1["nba_fills"] == 715540
    assert v1["out_of_scope_markets"] == ["nba-cha-orl-2026-04-17", "nba-gsw-phx-2026-04-17"]
    assert mg["trades_in_scope"] == 1989250 + v1["nba_fills_in_scope"]
    ct = SC["apr20"]["split_game"]["nba-tor-cle-2026-04-20"]
    ct_ticks = next(g["ticks"] for g in DESC["per_game"] if g["date"] == "2026-04-20" and {g["home"], g["away"]} == {"cle", "tor"})
    grew = DESC["added_vs_77"]["games_whose_tick_count_changed"]
    assert list(grew.values()) == [[1276, ct_ticks]] and DESC["added_vs_77"]["games"] == op["games"] == 8
    assert DESC["games_first_tick_after_tipoff_gt_60s"] == []          # every game is covered from tip-off
    by = DESC["counts"]["games_without_v2_trades_by_date"]
    assert sum(v for k, v in by.items() if k < "2026-04-20") == 8 and by["2026-04-20"] == 3 and sum(v for k, v in by.items() if k > "2026-04-20") == 14
    gap = SC["apr18_20_longest_gap"]
    assert gap["last_fill_before_utc"].startswith("2026-04-20 15:01") and gap["first_fill_after_utc"].startswith("2026-04-20 16:25")
    assert SC["apr20"]["first_pbp_event_utc"].startswith("2026-04-20T23:1")
    X.update(sc_trades=c(mg["trades_in_scope"]), sc_markets=str(mg["markets_in_scope"]), sc_unplayed=str(mg["unplayed"]),
             v1_fills=c(v1["fills_platform"]), v1_nba=c(v1["nba_fills"]), v1_nba_scope=c(v1["nba_fills_in_scope"]),
             v1_mk=str(v1["markets"]), v1_mk_scope=str(v1["markets_in_scope"]), playin_fills=c(v1["out_of_scope_fills"]),
             s2_b0=c(s2["from_block"]), s2_b1=c(s2["to_block"]), s2_fills=c(s2["v1_fills_platform"]), s2_nba=c(s2["nba_fills"]),
             s2_mk=str(s2["markets"]), s1_mk=str(s1["markets"]),
             op_fill_min=c(min(op["v1_fills"].values())), op_fill_max=c(max(op["v1_fills"].values())),
             op_ticks=c(DESC["added_vs_77"]["ticks"]), ct_fills_pre=c(ct["fills_before_apr21"]), ct_ticks=c(ct_ticks),
             espn_n=str(sch["espn_post_season_completed"]), no_v2_word=word(int(N["no_v2"])))

    # ---- the tie-break among same-second events (Limitations 10 and 11)
    tb = SC["tiebreak"]
    assert tb["common_ticks"] == tb["ticks_77_build"] and tb["market_p_identical"] and sg(tb["h1_before"], 6) == N77["eff6"]
    X.update(tb_n=c(tb["model_p_changed"]), tb_common=c(tb["common_ticks"]), tb_pct=f"{100 * tb['model_p_changed'] / tb['common_ticks']:.1f}",
             tb_before=sg(tb["h1_before"], 6), tb_after=sg(tb["h1_after"], 6))

    # ---- Table 2: the separation claim, counted rather than typed
    import patch_v1_3 as PV
    _, (T2, _T7, _T9) = PV.tables(tree, "")
    ratio = lambda r: float(r[3].split("×")[0])
    counted = [r for r in T2 if "†" not in r[0]]
    single = [r for r in T2 if "†" in r[0]]
    ge1, nondet = [r for r in counted if ratio(r) >= 1], [r for r in counted if r[6].startswith("no")]
    assert all(r[6] == "yes" for r in ge1) and all(ratio(r) < 1 for r in nondet)
    assert not [r for r in counted if r[6] == "yes" and ratio(r) < 1]          # counted rows separate from below too
    below = [r for r in single if r[6].startswith("rejects") and ratio(r) < 1]
    assert len(below) == 1 and "fixed 0.10" in below[0][0] and N["h2_10_ratio"] == f"{ratio(below[0]):.2f}"
    assert len(T2) == 16
    nu = 14; tc = stats.t.ppf(.975, nu); mult = tc + stats.t.ppf(.8, nu)
    assert 1 - stats.t.cdf(tc - 0.8 * mult, nu) > 0.55                         # "better than even power" at 0.8x
    X.update(n_ge1=word(len(ge1)), n_nondet=word(len(nondet)),
             h2_pow=str(round(100 * (1 - stats.t.cdf(tc - ACROSS["ratio_median"] * mult, nu)))))

    # ---- H2 across anchor draws (Section 5.6, Limitations 6 and 8)
    assert ACROSS["draws"] == ANCH["draws"] and "seeds 10000+i" in ANCH["convention"]
    assert 0.35 < ANCH["sd"] / ANCH["mean"] < 0.45                             # "about two-fifths the size of the estimate"
    assert 28 <= round(100 * ACROSS["frac_reject"]) <= 33                      # "nearly a third of draws"
    assert ACROSS["p_median"] > 0.05 and ACROSS["seed123"]["p_rad"] > 0.05 and H77["p_rad"] < 0.05
    assert W5H2["eps_fixed_05"]["diff_ci95"][0] < 0 < W5H2["eps_fixed_10"]["diff_ci95"][0]
    assert (A54["min"], A54["max"]) == (-0.004257512425725585, 0.015491385401434007)   # the V2-only range quoted in the text
    X.update(h2_draws=str(ACROSS["draws"]), h2_above0=str(round(100 * ANCH["frac_draws_above_seed123"])),
             h2_seed77_eff=sg(H77["effect"], 4), h2_seed77_p=f"{H77['p_rad']:.3f}", h2_above77=f"{100 * A77['frac_draws_above_seed123']:.1f}",
             h2_54_diff=sg(ANCH["mean"] - A54["mean"], 4), h2_54_pmed=f"{C54['p_median']:.2f}", h2_54_rej=str(round(100 * C54["frac_reject"])),
             h2_pmin3=N["h2_pmin"] if float(N["h2_pmin3"]) == 0 else N["h2_pmin3"])
    assert abs(ANCH["mean"] - A54["mean"]) < 0.25 * (ANCH["sd"] ** 2 + A54["sd"] ** 2) ** 0.5

    # ---- leave-one-team-out: which drops sit at the extremes
    lo = {r["drop"]: r for r in DG["leave_one_team_out"]["rows"] if r["drop"]}
    order = sorted(lo, key=lambda t: lo[t]["effect"])
    assert order[:2] == ["sas", "nyk"] and order[-3:] == ["min", "den", "hou"] and lo["nyk"]["effect"] < 0
    full = next(r for r in DG["leave_one_team_out"]["rows"] if not r["drop"])["effect"]
    assert all(1.7 <= lo[t]["effect"] / full < 2.0 for t in order[-3:])        # "nearly doubles it"
    assert not DG["leave_one_team_out"]["flips"]
    X.update(loto_hou=sg(lo["hou"]["effect"], 4))

    # ---- concentration: sentences that name games and series
    fin = {g["date"]: g for g in DESC["per_game"] if g["series"] == "nyk-sas"}
    g4, g5 = fin["2026-06-10"], fin["2026-06-13"]
    assert (g4["ticks"], g5["ticks"]) == (5614, 5147) and sg(g4["adv"], 4) == "+0.1149"
    assert (f"{g4['market_brier']:.4f}", f"{g5['market_brier']:.4f}") == ("0.6227", "0.4476")
    assert [round(100 * x) for x in DESC["top2_wrong_same_side"]] == [85, 89]
    top = DESC["top5_by_abs"]
    assert {top[0]["date"], top[1]["date"]} == {"2026-06-10", "2026-06-13"} and {top[2]["home"], top[2]["away"]} == {"min", "den"}
    st = {r["series"]: r for r in DESC["series_table"]}
    assert st["nyk-sas"]["share"] > 1 and DESC["cum_share_by_abs_contribution_top5"][1] > 1    # the Finals exceed the whole net effect
    assert min(st, key=lambda k: st[k]["contrib"]) in ("hou-lal", "den-min")
    X.update(fin5_adv=sg(g5["adv"], 4))

    # ---- H4 pattern
    assert (N["n_above"], N["n_below"], N["n_ind"]) == ("1", "3", "4") and N["ind_n"] == "four" and N["long_n"] == "three"

    # ---- supporting quantities recomputed on the complete sample (formerly «54g»), Figures 7, 11, 14
    X.update(SUP.numbers(N, J("v13_supplement.json"), J("v13_supplement_v2only_gate.json"), word))
    # ---- benchmark ladder, shorter abstract, corrections after the referee-style read
    X.update(REV.numbers({**N, **X}, J("v13_model_ladder.json"), J("w8_reimpl_results.json"), J("v13_checks.json"), DESC, J("w8_h234_reimpl.json"), word))
    return X


def replaced_ops(plain):
    return set()


# ----------------------------------------------------------------------------------------------- text
FRONT = (
    "P('Jacob Zhang · Draft v1.3, 2026-11-23 · complete 2026 playoff sample (V1 + V2 exchange contracts, ⟦games⟧ games) · target: International Journal of Forecasting (SSRN preprint first)', align=WD_ALIGN_PARAGRAPH.CENTER)\n"
    "P('Status of this draft. Every sample-dependent number is computed on data/w5_v1full/ — all ⟦games⟧ games of the 2026 playoffs, ⟦ticks⟧ in-play ticks — by a re-implementation of the analysis layer: "
    "nba_scrapers/_w8_reimpl.py, _w8_h234.py, _w8_diagnostics.py and _v12_descriptives.py, each of which was first required to reproduce the published value on the V2-only sample, and "
    "_h2_clustered_across_anchors.py, which must first reproduce the single-draw H2 result of _w8_h234.py. The chain is run end to end by _pipeline_v1full.py; these are not run_all.py outputs (Section 7, item 11). "
    "Sample-dependent figures in the prose and Tables 2, 7, 9 and A1 are filled from those output files when the document is built, not typed. Bootstrap quantities use B = 9,999. "
    "Minimum detectable effects use the analytic cluster-robust standard error, which reproduces the published series value of 0.0286 as 0.0277. A figure followed by «54g» has not been recomputed and is still the value "
    "from the 54-game V2-only sample. Figures 1–14 have not been regenerated; their captions are kept as placeholders. The previous draft (v1.2) held 77 of the ⟦espn_n⟧ games; the eight opening games of the first round "
    "were collected for this one (Section 3.1).', italic=True)"
)

assert SUP.FRONT_OLD in FRONT
FRONT = FRONT.replace(SUP.FRONT_OLD, SUP.FRONT_NEW)

S31_MERGED = (
    "P('The merged record is the sample used throughout: ⟦sc_trades⟧ trades in ⟦sc_markets⟧ playoff markets. ⟦Games⟧ of those markets match a game that was actually played, by date and team set against ESPN’s scoreboard; "
    "the other ⟦sc_unplayed⟧ were opened in advance for games that a series ended before reaching. The ⟦games⟧ games are every game of the 2026 playoffs, played between 2026-04-18 and 2026-06-13, and they yield ⟦mticks⟧ price ticks, "
    "of which ⟦ticks⟧ are in-play. The correction is not marginal. On the V2 record alone, eight first-round games dated 2026-04-21 to 2026-04-27 carried between 2 and 28 trades each, 49 in total, while the same games carry "
    "641,737 fills on V1; ⟦no_v2_word⟧ further first-round games — the eight openers of 2026-04-18 and 2026-04-19, three played on 2026-04-20 and fourteen between 2026-04-21 and 2026-04-27 — had no V2 trade at all and were absent "
    "from the game census entirely. Because the play-by-play collection targeted the market list that census produced, those ⟦no_v2_word⟧ games were never scraped either; the choice of contract silently determined which games existed. "
    "After the merge no game in the sample is degenerate: across the ⟦games⟧ games the trade count runs from ⟦trg_min⟧ to ⟦trg_max⟧ (median ⟦trg_med⟧), and the sparsest game carries ⟦tpg_min⟧ in-play ticks, against six games with none "
    "and two with exactly one on the V2 record.')\n"
    "P('The correction was made in two steps, and the order is part of the record. The first V1 scan opened at 2026-04-21 00:00 UTC, and the previous draft of this paper was written on its 77 games: the eight opening games of the "
    "first round, played on 2026-04-18 and 2026-04-19, had markets in the candidate universe and no fill in either record, and a ninth game, Cleveland–Toronto on 2026-04-20, was in progress when the window opened and entered from "
    "1,617 seconds remaining. That draft said so, and counted 85 games by inference from series lengths. Extending the scan back three days (blocks ⟦s2_b0⟧ to ⟦s2_b1⟧) returned ⟦s2_nba⟧ further NBA fills in ⟦s2_mk⟧ markets: between "
    "⟦op_fill_min⟧ and ⟦op_fill_max⟧ for each of the eight openers, every one of which is now covered from tip-off, and ⟦ct_fills_pre⟧ for the Cleveland–Toronto game, which goes from 1,276 to ⟦ct_ticks⟧ in-play ticks. The eight openers "
    "add ⟦op_ticks⟧ in-play ticks. The sample was then checked against the schedule rather than against its own earlier outputs: ESPN lists ⟦espn_n⟧ post-season games between 2026-04-18 and 2026-06-13, all ⟦espn_n⟧ are in the sample, "
    "and each of the 15 series ends with one team at four wins. One property of the chain record is stated so that it is not mistaken for a collection gap: no NBA fill occurs on V1 between 15:01 and 16:25 UTC on 2026-04-20, blocks "
    "sampled inside that window return no V1 fill on any market while the contracts go on emitting other events, and a second query returned the same. The silence ends nearly seven hours before that day’s first tip-off and removes "
    "no in-play tick.')"
)

H2_QUAL = (
    "Holding the sample and the threshold fixed and redrawing the anchors ⟦h2_draws⟧ times moves the point estimate over [⟦h2_min⟧, ⟦h2_max⟧] with a standard deviation of ⟦h2_sd⟧, about two-fifths the size of the estimate; "
    "on the V2-only record the corresponding range is [−0.0043, +0.0155], and both ranges cross zero. Carrying every redraw through the full clustered test (B = 9,999 each) turns the p-value itself into a distribution: it ranges "
    "from ⟦h2_pmin⟧ to ⟦h2_pmax⟧, with a median of ⟦h2_pmed⟧, and ⟦h2_rej⟧ per cent of draws reject at the 5 per cent level. The seed fixed in the analysis code returns ⟦h2_seed_eff⟧ and p = ⟦h2_seed_p⟧ on this sample, an "
    "unremarkable draw that ⟦h2_above0⟧ per cent of redraws exceed. On the 77-game sample of the previous draft the same seed returned ⟦h2_seed77_eff⟧ and p = ⟦h2_seed77_p⟧, a value exceeded by ⟦h2_above77⟧ per cent of redraws. "
    "The seed did not change: the generator is consumed game by game, so adding eight games dealt every anchor afresh. Either figure reported alone would have been presented as the result, and the two license opposite conclusions."
)

SUBS = [
    # ---- front matter
    ("span", "P('Jacob Zhang · Draft v1.2", "(Section 3.1).', italic=True)", FRONT),
    # ---- Section 1.2: the separation claim
    ("sub", " (one cell at 0.85× is detected, which a power of roughly two-thirds permits; the separation claim is one-directional, not exact). One row is held out of that count: ",
     ". On this sample the counted rows also separate cleanly from below — nothing under 1× is detected — but the claim stays one-directional and we do not assert the converse: a test at 0.8× has better than even power, "
     "so a detection below the line would be unremarkable. One row is held out of the count for a different reason: "),
    # ---- Section 3.1
    ("sub", "A second scan of both V1 exchange contracts over the overlap window, blocks 85,804,778 to 86,150,378 (2026-04-21 00:00 UTC to 2026-04-29), returned 55,673,797 V1 fills platform-wide, of which 715,540 matched the NBA moneyline universe across 25 markets.",
     "Scanning both V1 exchange contracts from the first day of the playoffs to the migration, blocks ⟦s2_b0⟧ to 86,150,378 (2026-04-18 00:00 UTC to 2026-04-29), returned ⟦v1_fills⟧ V1 fills platform-wide, of which ⟦v1_nba⟧ matched "
     "the NBA moneyline universe across ⟦v1_mk⟧ markets. Two of those markets are play-in games dated 2026-04-17 that were still trading after midnight UTC; they lie outside the playoffs-only scope, and their ⟦playin_fills⟧ fills are not used, "
     "which leaves ⟦v1_nba_scope⟧ V1 fills in ⟦v1_mk_scope⟧ playoff markets. The scan was run in two parts (Appendix Table A3), the window from 2026-04-21 first and the three days before it afterwards."),
    ("span", "P('The merged record is the sample used throughout:", "and is the first item of further work.')", S31_MERGED),
    ("sub", "verified for all 77 games, because", "verified for all ⟦games⟧ games, because"),
    ("sub", "across the 77 games it holds ⟦mticks⟧ ticks.", "across the ⟦games⟧ games it holds ⟦mticks⟧ ticks."),
    # ---- Section 3.3 and Table 3
    ("sub", "— 34.5 per cent of the ⟦mticks⟧ collected — over all 77 games and all 15 series. No game is lost at this step: per-game in-play tick counts run from 1,125 to 5,614, with a median of 2,984.",
     "— ⟦inplay_pct⟧ per cent of the ⟦mticks⟧ collected — over all ⟦games⟧ games and all 15 series (Table 3). No game is lost at this step: per-game in-play tick counts run from ⟦tpg_min⟧ to ⟦tpg_max⟧, with a median of ⟦tpg_med⟧."),
    ("span", "['OrderFilled events scanned (V1, blocks 85,804,778–86,150,378)'", "'poly_data/data/v1_scan_stats_overlap.json'],",
     "['OrderFilled events scanned (V1, blocks ⟦s2_b0⟧–86,150,378, two scans)', '⟦v1_fills⟧',\n      'poly_data/data/v1_scan_stats_nba_pre0421.json; v1_scan_stats_overlap.json'],"),
    ("span", "['Markets with any trade: V2 / V1 overlap / merged'", "⟦trades⟧', 'same'],",
     "['Playoff markets with any trade: V2 / V1 / merged', '79 / ⟦v1_mk_scope⟧ / ⟦sc_markets⟧',\n      'sample/nba_per_market_liquidity.parquet; data/w5_v1full/v13_scope_counts.json'],\n"
     "     ['Labelled moneyline trades: V2 / V1 / merged', '1,989,250 / ⟦v1_nba_scope⟧ / ⟦sc_trades⟧', 'same'],"),
    ("span", "['Markets matched to a played game', '77',", "'sample/nba_ml_market_universe.parquet'],",
     "['Markets matched to a played game', '⟦games⟧', 'data/w5_v1full/playoff_games.parquet'],\n"
     "     ['Post-season games on ESPN’s schedule, 2026-04-18 to 2026-06-13', '⟦espn_n⟧', 'data/w5_v1full/v13_scope_counts.json'],"),
    ("sub", "['Market price ticks (77 games)'", "['Market price ticks (⟦games⟧ games)'"),
    ("sub", "['In-play ticks (analysis sample; 77 games)'", "['In-play ticks (analysis sample; ⟦games⟧ games)'"),
    ("sub", "'1,125 / 2,984 / 5,614',", "'⟦tpg_min⟧ / ⟦tpg_med⟧ / ⟦tpg_max⟧',"),
    # ---- Section 5.2-5.3
    ("sub", "to ⟦loto_den⟧ with Denver dropped and ⟦loto_min⟧ with Minnesota dropped.",
     "to ⟦loto_hou⟧ with Houston dropped, ⟦loto_den⟧ with Denver dropped and ⟦loto_min⟧ with Minnesota dropped."),
    ("sub", "the other fourteen series sum to slightly less than zero.", "the other fourteen series sum to less than zero."),
    ("sub", "5,147 ticks; +0.1285)", "5,147 ticks; ⟦fin5_adv⟧)"),
    ("sub", "On the observations that carry nearly all of the headline effect,", "On the observations that carry the whole of the headline effect,"),
    # ---- Section 5.5
    ("sub", "ran at about a quarter power at the median anchor draw", "ran at ⟦h2_pow⟧ per cent power at the median anchor draw"),
    ("sub", "Third, the three H4 cells that read", "Third, the ⟦ind_n⟧ H4 cells that read"),
    ("sub", "(The converse does not hold and we do not claim it: one H4 cell at 0.85× is detected, consistent with roughly two-thirds power.)",
     "(We do not claim the converse. Among the counted rows nothing below 1× is detected on this sample, but a test at 0.8× has better than even power, and the single-draw H2 row at ⟦h2_10_ratio⟧× rejects.)"),
    ("sub", "All six quantities at or above 1× that do not condition on a single anchor draw are detected; all seven non-detections lie below 1×. The one detection at 0.85× is why the claim is one-directional and the converse is not asserted.",
     "Of the quantities that do not condition on a single anchor draw, all ⟦n_ge1⟧ at or above 1× are detected and all ⟦n_nondet⟧ non-detections lie below 1×. The one detection below the line, at ⟦h2_10_ratio⟧×, is a single-draw row (†); "
     "the claim is one-directional and the converse is not asserted."),
    # ---- Section 5.6
    ("sub", "(500 for the point estimate, 120 carried through the full clustered test)", "(⟦h2_draws⟧ redraws, each carried through the full clustered test, on one common draw set)"),
    ("sub", "does not reject at the median draw (p = ⟦h2_pmed⟧). We find no evidence of elevated disequilibrium following scoring events, and the design is underpowered to detect plausible magnitudes: the effect is roughly half its minimum detectable effect (⟦h2_ratio⟧× at the median draw). \"No evidence of\" is the full strength of the claim; it is not evidence of absence.",
     "does not reject at the median draw (p = ⟦h2_pmed⟧), though it does in ⟦h2_rej⟧ per cent of draws. We find no reliable evidence of elevated disequilibrium following scoring events, and the design is underpowered to detect "
     "plausible magnitudes: the effect is ⟦h2_ratio⟧× its minimum detectable effect at the median draw. \"No reliable evidence of\" is the full strength of the claim; it is not evidence of absence, and with nearly a third of draws "
     "rejecting it is not a clean null either."),
    ("span", "Holding the sample and the threshold fixed and redrawing the anchors 500 times", "Reported alone it would have licensed the opposite conclusion from the same data.", H2_QUAL),
    ("span", "; its percentile interval narrowly excludes zero", "per cent of its redraws do not.",
     ") and ⟦h2_10_eff⟧ at 0.10 (p = ⟦h2_10_p⟧, ⟦h2_10_ratio⟧× its minimum detectable effect on that draw). The second would read as a detection. We do not report it as one: it conditions on a single anchor draw, and at the "
     "primary threshold ⟦h2_rej⟧ per cent of draws reject and ⟦h2_norej⟧ per cent do not."),
    ("span", "And the sample correction of Section 3.1 leaves this result essentially unmoved", "The collection error did not touch H2’s null.",
     "And the sample correction of Section 3.1 leaves the point estimate essentially unmoved — the corrected and V2-only records differ by ⟦h2_54_diff⟧ in the anchor-draw mean, a small fraction of the spread between two draws — "
     "while changing how often it is detected: on the V2-only record the median clustered p across draws was ⟦h2_54_pmed⟧ and ⟦h2_54_rej⟧ per cent of draws rejected (120 draws, under the earlier draw convention), against "
     "⟦h2_pmed⟧ and ⟦h2_rej⟧ per cent here. The collection error did not move H2’s estimate; it did move how close that estimate sits to the boundary."),
    # ---- Section 5.7
    ("sub", "indistinguishable — the same pattern as on the V2-only record.", "indistinguishable, against 1, 4 and 3 on the V2-only record."),
    ("sub", "The three indistinguishable cells are bounded", "The ⟦ind_n⟧ indistinguishable cells are bounded"),
    # ---- Section 6.2
    ("sub", "and dropping Denver or Minnesota doubles it (⟦loto_den⟧, ⟦loto_min⟧).",
     "and dropping Houston, Denver or Minnesota nearly doubles it (⟦loto_hou⟧, ⟦loto_den⟧, ⟦loto_min⟧)."),
    # ---- Section 7
    ("span", "Across 500 redraws on the same sample and threshold", "with 16 per cent of draws rejecting at 5 per cent.",
     "Across ⟦h2_draws⟧ redraws on the same sample and threshold the point estimate ranges over [⟦h2_min⟧, ⟦h2_max⟧] and the clustered p-value over [⟦h2_pmin⟧, ⟦h2_pmax⟧], with ⟦h2_rej⟧ per cent of draws rejecting at 5 per cent; "
     "the single seed in the code returned p = ⟦h2_seed77_p⟧ on the 77-game sample and p = ⟦h2_seed_p⟧ once eight games were added."),
    ("span", "The two anchor experiments also used different draw sets", "before submission.",
     "Both the point estimate and the clustered test now come from one common set of draws (nba_scrapers/_h2_clustered_across_anchors.py)."),
    ("sub", "H2’s fixed-0.05 percentile interval excludes zero; we read the wild cluster bootstrap-t instead on grounds this paper itself establishes, that interval comes from a corrected estimator with no original-scheme counterfactual, and both fixed-threshold cells condition on one anchor draw (item 6).",
     "H2 is not a clean null either: at the primary threshold ⟦h2_rej⟧ per cent of anchor draws reject, and the fixed-0.10 cell rejects on its seed draw (p = ⟦h2_10_p⟧) with a percentile interval that excludes zero; we read the "
     "wild cluster bootstrap-t across draws on grounds this paper itself establishes, and both fixed-threshold cells condition on one anchor draw (item 6)."),
    ("sub", "Its repair is incomplete: the eight opening games of the first round, and the first half of a ninth game, lie before the V1 scan window (Section 3.1), so the sample is 77 of 85 games.",
     "Its repair took two passes (Section 3.1): the first scan window opened three days late and left the eight opening games of the first round, and the first half of a ninth, outside the sample, which is complete only as of this "
     "draft — ⟦games⟧ of ⟦espn_n⟧ games, checked against the schedule. A sixth defect surfaced while the sample was being completed: the join of ticks to play-by-play broke ties among events sharing a wallclock second with an "
     "unstable sort, so which event counted as the last one depended on which other games were in the table, and adding games changed the joined score on ⟦tb_pct⟧ per cent of the ticks of games already there. The build now orders "
     "such events by sequence number (item 11)."),
    ("sub", "Rebuilding the tick series also changed the play-by-play join for 0.4 per cent of previously sampled ticks, moving the effect on those ticks by +0.000008.",
     "Ordering same-second events by sequence number (item 10) changes the model probability on ⟦tb_n⟧ of the ⟦tb_common⟧ ticks of the previous draft’s 77 games and moves the estimate on those games from ⟦tb_before⟧ to ⟦tb_after⟧; "
     "with it, a game’s ticks no longer depend on which other games are in the build. The two parts of the V1 scan went through different public RPC endpoints (Appendix Table A3).@@XCHECK@@"),
    # ---- reproducibility statement and Appendix Table A3
    ("span", "The corrected sample of this draft is built by", "(Section 7, item 11).",
     "The sample of this draft is built by nba_scrapers/_pipeline_v1full.py, which runs the unmodified rebuild script (nba_scrapers/_rebuild_v1merged.py) on the two V1 scans (poly_data/_v1_rpc_scan.py) and writes data/w5_v1full/; "
     "its statistics come from nba_scrapers/_w8_reimpl.py, _w8_h234.py, _w8_diagnostics.py, _h2_clustered_across_anchors.py and _v12_descriptives.py — re-implementations validated against the published values, not run_all.py "
     "(Section 7, item 11). The manuscript is generated as well: deliverables/paper_v1.3/patch_v1_3.py fills the sample-dependent figures and Tables 2, 7, 9 and A1 from those output files, and run on the previous 77-game tree it "
     "reproduces the previous draft’s text."),
    ("sub", "Sources: poly_data/data/v1_scan_stats_overlap.json, v1_scan_stats_probe.json.",
     "Sources: poly_data/data/v1_scan_stats_nba_pre0421.json, v1_scan_stats_overlap.json, v1_scan_stats_probe.json; market counts from data/w5_v1full/v13_scope_counts.json. The first two rows together are the playoff sample; "
     "the 18–20 April part was run after the other, through gateway.tenderly.co, and the other two scans through polygon.drpc.org."),
    ("span", "[['Overlap scan (playoff sample)'", "'715,540', '25 markets'],",
     "[['Playoff scan, 18–20 April', '2026-04-18 00:00 UTC – 2026-04-20 23:59 UTC',\n      '⟦s2_b0⟧–⟦s2_b1⟧', '⟦s2_fills⟧', '⟦s2_nba⟧',\n      '⟦s2_mk⟧ markets, incl. the eight first-round openers and two play-in markets'],\n"
     "     ['Playoff scan, 21–28 April', '2026-04-21 00:00 UTC – 2026-04-29',\n      '85,804,778–86,150,378', '55,673,797', '715,540', '⟦s1_mk⟧ markets'],"),
]

def _pat(lit):
    return WRAP.join(re.escape(w) for w in lit.split(" "))


def apply(O, plain):
    xc = ROOT / "data/w5_v1full/v13_endpoint_crosscheck.json"
    xtext = ""
    if xc.exists():
        x = json.loads(xc.read_text())
        assert x["identical"] and x["rows_new_endpoint"] == x["rows_original_scan"] > 0
        xtext = (f" Re-scanning {x['blocks']:,} blocks of the earlier window through the later endpoint returned the same {x['rows_new_endpoint']:,} NBA fills, row for row.")
    idx = [i for i, o in enumerate(O) if o[0] in NEW_SIDE]
    get = lambda i: O[i][NEW_SIDE[O[i][0]]]
    errors = []
    for sub in SUBS + SUP.SUBS + REV.SUBS:
        kind, a = sub[0], sub[1]
        new = sub[-1].replace("@@XCHECK@@", xtext)
        hits = [(i, m) for i in idx for m in re.finditer(_pat(a), get(i))]
        if len(hits) != 1:
            errors.append((kind, a[:70], f"{len(hits)} matches")); continue
        i, m = hits[0]
        t, end = get(i), m.end()
        if kind == "span":
            m2 = re.search(_pat(sub[2]), t[m.end():])
            if not m2:
                errors.append((kind, a[:50], "end not found: " + sub[2][:50])); continue
            end = m.end() + m2.end()
        O[i][NEW_SIDE[O[i][0]]] = t[:m.start()] + new + t[end:]
    assert not errors, "\n".join(map(str, errors))
    for i in idx:                                                   # every path now points at the 85-game tree
        t = get(i)
        assert "\\" not in t.replace("\\n", "")
        O[i][NEW_SIDE[O[i][0]]] = t.replace("data/w5_v1merged", "data/w5_v1full").replace(
            "at ⟦ratio_lo2⟧–⟦ratio2⟧×", "at ⟦ratio_lo2⟧–⟦ratio2⟧×" if RATIO_DISTINCT else "at ⟦ratio2⟧× to two decimals")
    return O + [list(o) for o in SUP.BASE_OPS + REV.BASE_OPS]


