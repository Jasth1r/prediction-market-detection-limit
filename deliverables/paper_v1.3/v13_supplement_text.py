# -*- coding: utf-8 -*-
"""Second layer of v1.3 text changes: the supporting quantities earlier drafts carried from the
54-game sample («54g») are replaced by values recomputed on the complete sample
(nba_scrapers/_v13_supplement.py), Figures 7, 11 and 14 get captions, and the placeholder for the
simulated power curve is removed.

numbers()  keys for the new figures, with asserts on every qualitative claim and on what the
           re-implementation does and does not reproduce on the V2-only record
SUBS       edits to the templated v1.2 prose (same format as v13_overrides.SUBS)
BASE_OPS   exactly-once replacements on text of the v1.1 build script that v1.2 never touched
"""
MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"
c = lambda x: f"{x:,}"


def numbers(N, S, G54, word):
    X = {}
    # ---- what the re-implementation reproduces on the V2-only record, and what it does not (Limitation 11)
    ga, gb = G54["h3"]["a"], G54["h3"]["b"]
    assert [round(G54["h1"]["bca"][k]["acceleration"], 4) for k in ("game", "series")] == [0.0111, 0.0412]
    assert G54["ot"]["q4_ticks_in_ot_games_le300"] == 4913
    assert (ga["median_gap_series_ci"], gb["median_gap_series_ci"]) == ([15.0, 28.0], [12.0, 21.0])
    assert (round(ga["median_gap_width_ratio"], 1), round(gb["median_gap_width_ratio"], 1)) == (1.3, 1.1)
    assert (ga["median_gap_disjoint"], gb["median_gap_disjoint"]) == (26.0, 22.0)
    assert (ga["loso_median_gap_range"], gb["loso_median_gap_range"]) == ([18.0, 21.5], [16.0, 18.0])
    assert (round(G54["h4"]["hit_all"], 4), round(G54["h4"]["hit_clean"], 4), round(G54["h4"]["fallback_share_pct"], 1)) == (0.5639, 0.5789, 3.3)
    assert [round(r["gain_pct"], 2) for r in S["test"]["slices"]["with_ot"]] == [2.89, 3.45, 9.14, 17.76, 24.54, 26.98]
    assert round(S["test"]["overall_gain"], 5) == 0.00444
    assert all(g["confound"]["cells_hi_faster"] == g["confound"]["cells_usable"] for g in (ga, gb))
    assert max(ga["confound"]["adjusted_p"] + gb["confound"]["adjusted_p"]) < 0.003

    # ---- the complete sample
    a, b, h4, os_ = S["h3"]["a"], S["h3"]["b"], S["h4"], S["h3"]["overshoot"]
    for k, col in (("a", "h3a"), ("b", "h3b")):                        # the medians are the ones Table 8 already prints
        h = S["h3"][k]
        assert c(h["n"]) == N[col + "_alln"] and c(h["n_hi"]) == N[col + "_hin"], (k, h["n"], h["n_hi"])
        assert f"{h['median_all']:.0f}" == N[col + "_all"] and f"{h['median_hi']:.0f}" == N[col + "_hi"]
        assert h["confound"]["cells_hi_faster"] == h["confound"]["cells_usable"] and h["loto_pmax"] < 0.05
    assert f"{h4['hit_all']:.4f}" == N["tn_hit"] and c(h4["n_trades"]) == N["h4e_n"] and h4["loto_pmax"] < 0.05
    assert (f"{os_['all']['median']:.3f}", f"{os_['hi']['median']:.3f}") == (N["os_all"], N["os_hi"])
    cf = a["confound"]
    assert cf["median_gap60_hi"] == cf["median_gap60_other"] == b["confound"]["median_gap60_hi"] and cf["q4_share_events_hi"] < cf["q4_share_events_all"]
    rat = [os_[x][y] for x in ("all", "hi") for y in ("game_width_ratio", "series_width_ratio")]
    ub = max(os_[x][y][1] for x in ("all", "hi") for y in ("game_ci", "series_ci"))
    iv = lambda v: f"{sg(v[0], 1)}, {sg(v[1], 1)}"
    pp = lambda v: f"{v[0]:.4f} / {v[1]:.4f}"
    ret = [a["confound"]["retained_pct"], b["confound"]["retained_pct"]]
    pw = {round(r["delta"], 6): r for r in S["power"]["rows"]}
    p_mde, p_obs = pw[round(S["power"]["mde80"], 6)], pw[round(S["power"]["effect"], 6)]
    assert p_mde["power_simulated"] < 0.80 and abs(pw[0.0]["power_simulated"] - 0.05) < 0.01
    bca = S["h1"]["bca"]
    assert max(abs(bca[k]["z0"]) for k in bca) < 0.01 and max(abs(bca[k]["acceleration"]) for k in bca) < 0.02     # "negligible"
    X.update(
        w999_diff=f"{S['h1']['weights_b999']['diff']:.3f}",
        bca_g_z0=sg(bca["game"]["z0"], 4), bca_s_z0=sg(bca["series"]["z0"], 4),
        bca_g_a=f"{bca['game']['acceleration']:.4f}", bca_s_a=f"{bca['series']['acceleration']:.4f}",
        bca_g_f=f"{bca['game']['frac_below']:.4f}", bca_s_f=f"{bca['series']['frac_below']:.4f}",
        ot_amb=c(S["ot"]["q4_ticks_in_ot_games_le300"]), ot_games=word(S["ot"]["ot_games"]),
        h3a_mg=iv(a["median_gap_series_ci"]), h3b_mg=iv(b["median_gap_series_ci"]),
        h3a_mg_x=f"{a['median_gap_width_ratio']:.1f}", h3b_mg_x=f"{b['median_gap_width_ratio']:.1f}",
        h3a_dis=sg(a["median_gap_disjoint"], 1), h3b_dis=sg(b["median_gap_disjoint"], 1),
        h3a_loso=iv(a["loso_median_gap_range"]), h3b_loso=iv(b["loso_median_gap_range"]),
        h3a_loto_p=f"{a['loto_pmax']:.4f}", h3b_loto_p=f"{b['loto_pmax']:.4f}",
        cf_q4_hi=f"{cf['q4_share_events_hi']:.1f}", cf_q4_all=f"{cf['q4_share_events_all']:.1f}", cf_gap=f"{cf['median_gap60_hi']:.1f}",
        cfa_cells=str(cf["cells_hi_faster"]), cfa_usable=str(cf["cells_usable"]),
        cfb_cells=str(b["confound"]["cells_hi_faster"]), cfb_usable=str(b["confound"]["cells_usable"]),
        cfa_ret=f"{ret[0]:.1f}", cfb_ret=f"{ret[1]:.1f}", cf_abs_lo=f"{100 - max(ret):.1f}", cf_abs_hi=f"{100 - min(ret):.1f}",
        cfa_p=pp(cf["adjusted_p"]), cfb_p=pp(b["confound"]["adjusted_p"]),
        cf_pmax=f"{max(cf['adjusted_p'] + b['confound']['adjusted_p']):.4f}",
        os_x_lo=f"{min(rat):.1f}", os_x_hi=f"{max(rat):.1f}", os_ub=f"{ub:.3f}", os_order=f"{ub:.2f}",
        h4_fb=f"{h4['fallback_share_pct']:.1f}", h4_fb_n=c(h4["n_fallback"]), h4_fb_hit=f"{h4['hit_fallback']:.2f}",
        h4_clean=f"{h4['hit_clean']:.4f}", h4_loto_p=f"{h4['loto_pmax']:.4f}",
        pw_mde=f"{100 * p_mde['power_simulated']:.0f}", pw_obs=f"{100 * p_obs['power_simulated']:.1f}",
        pw_size=f"{100 * pw[0.0]['power_simulated']:.1f}", pw_reps=c(S["power"]["reps"]),
        g_cfa_usable=str(ga["confound"]["cells_usable"]), g_cfb_usable=str(gb["confound"]["cells_usable"]),
        g_cfa_ret=f"{ga['confound']['retained_pct']:.0f}", g_cfb_ret=f"{gb['confound']['retained_pct']:.0f}")
    return X


FRONT_OLD = ("A figure followed by «54g» has not been recomputed and is still the value from the 54-game V2-only sample. "
             "Figures 1–14 have not been regenerated; their captions are kept as placeholders. ")
FRONT_NEW = ("Figures 1–14 are drawn from the same output files by deliverables/paper_v1.3/make_figures.py. The supporting quantities that earlier drafts "
             "carried over from the 54-game sample have been recomputed by nba_scrapers/_v13_supplement.py, a re-implementation whose agreement with the "
             "published values is stated in Section 7, item 11. ")

SUBS = [
    ("sub", "(On the V2-only record at B = 999 the two differed by 0.024 «54g» — agreement is a property the larger draw count established, not one we assume.)",
     "(At B = 999 they differ by ⟦w999_diff⟧ on this sample and differed by 0.024 on the V2-only record; we report both schemes rather than assume they agree.)"),
    ("sub", "and the fraction of bootstrap draws below the point estimate 0.5003 and 0.5133 «54g: all six BCa diagnostics» —",
     "and the fraction of bootstrap draws below the point estimate ⟦bca_g_f⟧ and ⟦bca_s_f⟧ —"),
    ("sub", "may deviate in either direction, and the simulated power curve that would check this has not been run",
     "may deviate in either direction, and Figure 14 checks it by simulation: at the analytic MDE the test rejects in ⟦pw_mde⟧ per cent of replicates where the "
     "approximation promises 80, so the boundary reported here is, if anything, slightly optimistic"),
    ("sub", "Note the y-axes differ by roughly a factor of 30. Data: data/w5_v1merged/w8_reimpl_results.json, w8_h234_reimpl.json.",
     "The two panels have different units; each bar is labelled with its ratio to the finest unit. Data: data/w5_v1merged/w8_reimpl_results.json, v13_supplement.json."),
    ("sub", "File: figures/f6_fig06_murphy_by_bins.png.')",
     "File: figures/f6_fig06_murphy_by_bins.png.')\nCAP('Figure 7 — Fourth-quarter calibration error by score-differential bucket: the absolute gap between each forecast and "
     "the historical win rate, for the market, v1 and v2 (with-overtime table). The [−5, 0) bucket is the one the interaction term does not close. "
     "Data: data/w5_v1merged/w8_diagnostics.json. File: @@FIG07@@.')"),
    ("sub", "File: figures/f8_fig13_effect_mde_separation.png.')",
     "File: figures/f8_fig13_effect_mde_separation.png.')\nCAP('Figure 14 — Simulated power of the series-level wild cluster bootstrap-t against the analytic curve behind the MDE. "
     "Each replicate keeps the fifteen series, their tick counts and the size of each series’ residual sum, re-signs the residual sums at random and adds a true per-tick effect δ; "
     "⟦pw_reps⟧ replicates per point, B = 999 per test. At the analytic MDE the simulated power is ⟦pw_mde⟧ per cent; under the null the rejection rate is ⟦pw_size⟧ per cent. "
     "Data: data/w5_v1merged/v13_supplement.json (power). File: @@FIG14@@.')"),
    ("span", "Finally, an exit-rule audit on the V2-only record showed", "has not been re-run on the corrected sample.",
     "Finally, an exit-rule audit shows that the to-next-event result is not an artefact of the exit rule: the rule falls back to the game’s final tick for the ⟦h4_fb⟧ per cent "
     "of trades with no usable next-event exit (⟦h4_fb_n⟧ of ⟦h4e_n⟧), those trades lose heavily (hit rate ⟦h4_fb_hit⟧), and excluding them raises the gross hit rate from "
     "⟦tn_hit⟧ to ⟦h4_clean⟧ (0.5639 to 0.5789 on the V2-only record). That subset is a diagnostic — it is not an implementable strategy, because whether a further scoring event "
     "will occur is unknown at entry; the implementable comparison remains the full ⟦h4e_n⟧ trades, whose net interval includes zero. The cell is stable to team composition: it "
     "rejects under all sixteen leave-one-team-out drops (wcb-t p ≤ ⟦h4_loto_p⟧; p ≤ 0.0237 on the V2-only record)."),
    ("sub", "about twice as fast as scoring events generally. On definition A", "about twice as fast as scoring events generally (Figure 11). On definition A"),
    ("span", "Three supporting quantities were computed on the V2-only record", "([+18.0, +21.5] s «54g»).",
     "Three supporting quantities point the same way: the series-clustered interval on the median gap is [⟦h3a_mg⟧] s for definition A, ×⟦h3a_mg_x⟧ the width of the flat one "
     "(definition B: [⟦h3b_mg⟧] s, ×⟦h3b_mg_x⟧); the disjoint median contrast, other scoring events minus high-information ones, is ⟦h3a_dis⟧ s and ⟦h3b_dis⟧ s; and dropping "
     "each series in turn leaves the definition-A median gap in [⟦h3a_loso⟧] s."),
    ("span", "we ran a timing-and-density confound check on the V2-only record", "(A) and 0.0005–0.0006 (B).",
     "we ran a timing-and-density confound check (data/w5_v1merged/v13_supplement.json; a re-implementation, see Section 7, item 11). The imbalance runs against the confound: "
     "high-information events sit slightly earlier in the game (fourth-quarter share ⟦cf_q4_hi⟧ versus ⟦cf_q4_all⟧ per cent of all scoring events), and the median inter-tick gap "
     "in the minute after an event is identical (⟦cf_gap⟧ s). Stratifying by quarter × tercile of post-event tick count, high-information events are faster in ⟦cfa_cells⟧ of "
     "⟦cfa_usable⟧ usable cells (definition A) and ⟦cfb_cells⟧ of ⟦cfb_usable⟧ (definition B). A regression with quarter dummies, log median inter-tick gap and post-event tick "
     "count retains ⟦cfa_ret⟧ per cent (A) and ⟦cfb_ret⟧ per cent (B) of the raw coefficient, with adjusted series-level wcb-t p = ⟦cfa_p⟧ (A) and ⟦cfb_p⟧ (B)."),
    ("span", "Its point estimates are small on the corrected sample", "to rule out overshoot of order 0.04,",
     "Its point estimates are small (medians ⟦os_all⟧ all events, ⟦os_hi⟧ high-information), but clustering widens its intervals ×⟦os_x_lo⟧–⟦os_x_hi⟧ across event classes and "
     "cluster levels, lifting the clustered upper bound as high as ⟦os_ub⟧ (×2.5–5.4 and 0.039 on the V2-only record); this sample lacks the precision to rule out overshoot of "
     "order ⟦os_order⟧,"),
    ("sub", "CAP('Table 8 — H3 summary.",
     "CAP('Figure 11 — Half-life of the market’s response to scoring events: cumulative distributions for high-information events and for other scoring events, under both "
     "reference definitions (A: the model’s post-event probability; B: the market’s price 300 seconds later). Dots mark the medians. Data: data/w5_v1merged/v13_h3_events.parquet. File: @@FIG11@@.')\nCAP('Table 8 — H3 summary."),
    ("sub", "rows marked «54g» are from data/w8/ on the V2-only record.", "the rows from the median-gap interval down come from v13_supplement.json (Section 7, item 11). Definition A takes the model’s post-event probability as the "
     "reference target, definition B the market’s price 300 seconds after the event (Section 4.3)."),
    ("span", "['Series CI on median gap, ×flat «54g»'", "'93%', '97%']],",
     "['Series CI on median gap, ×flat', '[⟦h3a_mg⟧], ×⟦h3a_mg_x⟧', '[⟦h3b_mg⟧], ×⟦h3b_mg_x⟧'],\n     ['Median gap, disjoint (other − hi)', '⟦h3a_dis⟧ s', '⟦h3b_dis⟧ s'],\n"
     "     ['Leave-one-series-out gap range', '[⟦h3a_loso⟧]', '[⟦h3b_loso⟧]'],\n     ['Leave-one-team-out (16 drops)', 'all p ≤ ⟦h3a_loto_p⟧', 'all p ≤ ⟦h3b_loto_p⟧'],\n"
     "     ['Confound strata favouring hi', '⟦cfa_cells⟧ / ⟦cfa_usable⟧', '⟦cfb_cells⟧ / ⟦cfb_usable⟧'],\n     ['Coefficient retained under controls', '⟦cfa_ret⟧%', '⟦cfb_ret⟧%']],"),
    ("sub", "H3 and the H4 to-next-event cell survived all sixteen drops on the V2-only record (Sections 5.7 and 5.8); that half of the contrast has not been re-run «54g».",
     "H3 and the H4 to-next-event cell reject under every one of the sixteen drops (p ≤ ⟦h3a_loto_p⟧ and p ≤ ⟦h3b_loto_p⟧ for H3’s two definitions, p ≤ ⟦h4_loto_p⟧ for the H4 cell; "
     "Sections 5.7 and 5.8): the quantities above the boundary are stable under exactly the perturbation that moves H1’s sign."),
    ("sub", ", with clustered upper bounds up to 0.039 on the V2-only record «54g») is consistent", ", with clustered upper bounds up to ⟦os_ub⟧) is consistent"),
    ("sub", "(z0 = +0.0006 game / +0.0332 series on the V2-only record «54g»)",
     "(z0 = +0.0006 game / +0.0332 series on the V2-only record; ⟦bca_g_z0⟧ / ⟦bca_s_z0⟧ on the corrected sample, where both corrections are negligible)"),
    ("sub", "and the simulated power curve (Figure 14) has not been run.",
     "and the simulation of Figure 14 measures the deviation: at the analytic MDE the test rejects in ⟦pw_mde⟧ per cent of replicates rather than 80, and at the observed effect in "
     "⟦pw_obs⟧ per cent, with a rejection rate of ⟦pw_size⟧ per cent under the null. The analytic boundary is therefore slightly optimistic, which strengthens the boundary claim; "
     "the simulation is itself conditional on this sample’s fifteen series residuals."),
    ("sub", ", and the survival of H3 and the H4 to-next-event cell under all 16 drops was established on the V2-only record and not re-run «54g».",
     ", while H3 and the H4 to-next-event cell reject under all 16 drops."),
    ("sub", "3. H3’s confound check is observational, and was not re-run. ", "3. H3’s confound check is observational, and is a re-implementation. "),
    ("span", "On the V2-only record the timing-and-density controls absorbed", "and it has not been repeated on the corrected sample.",
     "The timing-and-density controls absorb ⟦cf_abs_lo⟧–⟦cf_abs_hi⟧ per cent of the reaction-speed gap, which stays significant at wcb-t p ≤ ⟦cf_pmax⟧ (3–7 per cent and "
     "p = 0.0005–0.0008 in the published V2-only check); the check rules out two named mechanical channels, not every constructible selection story, and it is a re-implementation "
     "that does not reproduce the published check’s cell construction (item 11)."),
    ("span", "On the V2-only record clustering widened the speed intervals", "as high as 0.039 «54g».",
     "Clustering changes the width of the speed intervals by ×⟦h3b_mg_x⟧–⟦h3a_mg_x⟧ but widens the overshoot intervals ×⟦os_x_lo⟧–⟦os_x_hi⟧, lifting the overshoot upper bound "
     "as high as ⟦os_ub⟧."),
    ("sub", "the clean-exit subset is a diagnostic, not an implementable strategy, and was not re-run «54g».", "the clean-exit subset is a diagnostic, not an implementable strategy."),
    ("sub", "on the V2-only record 4,913 playoff fourth-quarter ticks «54g» were genuinely undetermined between Q4 and overtime on the clock field alone.",
     "⟦ot_amb⟧ playoff fourth-quarter ticks — those showing at most 300 seconds in the ⟦ot_games⟧ games that reached overtime — are undetermined between Q4 and overtime on the "
     "clock field alone (4,913 on the V2-only record)."),
    ("sub", "The authoritative run remains run_all.py",
     "The supporting quantities of Sections 4.3, 5.7 and 5.8 — BCa diagnostics, the exit-rule audit, median-gap intervals, leave-one-out refits, overshoot intervals and the confound "
     "check — come from nba_scrapers/_v13_supplement.py, written from this paper’s own description because the original scripts were not available. Run on the V2-only record it "
     "reproduces the published acceleration, median-gap intervals, disjoint medians, leave-one-series-out bounds, exit-rule hit rates, overtime-ambiguous tick count and test-season "
     "slice gains exactly, and the bootstrap-dependent quantities to within Monte-Carlo error. It does not reproduce the confound check: it finds ⟦g_cfa_usable⟧ and ⟦g_cfb_usable⟧ "
     "usable cells where the published check had 9 and 11 (all favouring high-information events either way), retains ⟦g_cfa_ret⟧ and ⟦g_cfb_ret⟧ per cent of the coefficient against "
     "93 and 97, and returns adjusted p-values near 0.002 against 0.0005–0.0008. The confound figures of Section 5.8 are this re-implementation’s, not a re-run of the published check. "
     "The authoritative run remains run_all.py"),
]

# Figures that had a caption but no reference in the text. Labels here are the v1.1 ones (see
# make_figures.ORDER); patch_v1_3.py converts them and checks that every figure is cited.
SUBS += [
    ("sub", "Table 4 re-estimates the same point estimate under the three resampling units of Section 4.3.",
     "Table 4 re-estimates the same point estimate under the three resampling units of Section 4.3, and Figure 3 sets the resulting interval widths beside those of H3."),
    ("sub", "per cent of the gross positive part. A single series", "per cent of the gross positive part (Figure 4). A single series"),
    ("sub", "The cumulative-contribution curve, ordered by absolute size, is non-monotone (top-1/2/3:",
     "The cumulative-contribution curve, ordered by absolute size, is non-monotone (Figure 5; top-1/2/3:"),
    ("sub", "for 85–89 per cent of ticks; had the market", "for 85–89 per cent of ticks (Figure 9); had the market"),
    # Tables 3 and 8 (v1.1 labels) had no reference in the text either.
    ("sub", "This is the same data, the same estimator family, and nearly the same effective cluster count as H1",
     "Table 8 collects these quantities. This is the same data, the same estimator family, and nearly the same effective cluster count as H1"),
    ("sub", "Detection is one-directional in effect/MDE: nothing at or above 1× went undetected, and every non-detection lies below 1×.",
     "Figure 13 puts all sixteen quantities on one axis. Detection is one-directional in effect/MDE: nothing at or above 1× went undetected, and every non-detection lies below 1×."),
]

# H3's two reference definitions, stated as nba_scrapers/h3_reaction_speed.py computes them. The v1.1
# text glossed definition A as "the post-event settled level", which is definition B's target.
SUBS += [
    ("sub", "On definition A (midpoint to the post-event settled level), the median half-life",
     "On definition A, whose reference target is the model’s post-event probability, the median half-life"),
    ("sub", "Definition B gives ⟦h3b_all⟧ versus", "Definition B, whose target is the market’s own price 300 seconds after the event, gives ⟦h3b_all⟧ versus"),
]

BASE_OPS = [
    ["st", "At B = 9,999, z0 is 0.0006 at the game level and 0.0332 at the series level, the acceleration 0.0111 and 0.0412,",
     "At B = 9,999, z0 is ⟦bca_g_z0⟧ at the game level and ⟦bca_s_z0⟧ at the series level, the acceleration ⟦bca_g_a⟧ and ⟦bca_s_a⟧,"],
    ["st", "so BCa would correct a problem these data do not have, and would shift the interval toward greater significance, the opposite of a conservative choice.",
     "so BCa would correct a problem these data do not have. On the V2-only record the same diagnostics were larger (z0 = 0.0006 and 0.0332, acceleration 0.0111 and 0.0412) and "
     "positive at both levels, so there BCa would have shifted the interval toward greater significance, the opposite of a conservative choice."],
    ["st", " «MISSING: Figure 14 — simulated power curves (inject δ ∈ {0.005, 0.010, 0.016, 0.025, 0.040} into model_p at fixed cluster structure, 1,000 wcb-t reps per δ); "
           "specification in paper_outline.md §4.5; strengthens, does not correct, Table 2»", ""],
    ["st", "seconds from an event until the market price first crosses the midpoint between its pre-event level and a reference target, under two reference definitions.",
     "seconds from an event until the market price first crosses the midpoint between its level at the event (the first tick at or after it) and a reference target, under two definitions of "
     "the target: the model’s probability at the first tick at least one second after the event (definition A), and the market’s own price at the first tick at least 300 seconds after it "
     "(definition B). An event enters a definition only if the price reaches that midpoint within 300 seconds, and definition B also needs a tick that late, which is why the two definitions "
     "cover different numbers of events."],
    ["st", "Data: data/w8/v2_q4_improvement.json.", "Data: data/w5_v1full/v13_supplement.json (test), which reproduces the published slice values exactly."],
]
