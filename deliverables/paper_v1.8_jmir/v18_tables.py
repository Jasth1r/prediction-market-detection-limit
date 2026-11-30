# -*- coding: utf-8 -*-
"""Tables of the v1.8 manuscript: the v1.6 tables, with the changes that follow from the analyses made after v1.7.

  quantities (Table 6)  the added H2 row is measured in seconds instead of trades; the note points to the appendix for the fair hit rate
  deviations (Table 7)  one row for the analyses added on November 24
  s_weight              the within-game step split into overtime, stopped-clock time and uneven trading
  s_h2                  the comparison over all other time in seconds (with and without breaks), and the trade-counted version
  s_h4_v1, s_h4_cf      the fee described as a flat 0.5 cents per share
  s_h4_net (new)        H4 net profit per reference model and control: intervals above, below or including zero, and bounds
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.6_jmir"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "paper_v1.5_jmir"))
import v16_tables as T16
from v15_numbers import sg, pv, ci

DASH = "—"
cents = lambda x: f"{100 * x:.1f}".replace("-", "−")


def _replace_row(rows, prefix, new):
    hit = [i for i, r in enumerate(rows) if str(r[0]).startswith(prefix)]
    assert len(hit) == 1, (prefix, len(hit))
    rows[hit[0]] = new


def _sub(text, old, new):
    assert text.count(old) == 1, old[:60]
    return text.replace(old, new)


def tables(N, D):
    T = T16.tables(N, D)
    H2 = D["R3H2"]
    t1, t2 = H2["deterministic"]["v1"]["time_per_window"], H2["deterministic"]["stern2"]["time_per_window"]
    nb1, nb2 = H2["time_sensitivity_v1"]["breaks_removed"]["time_per_window"], H2["time_sensitivity_stern2"]["breaks_removed"]["time_per_window"]

    # ---- Table 6: the added H2 comparison, measured in seconds; the fair hit rate is now explained in the appendix
    cap, hdr, rows, note, w = T["quantities"]
    rows = [list(r) for r in rows]
    _replace_row(rows, "H2: density difference, all other in-play time as comparison (added)",
                 ["H2: density difference, all other in-play time as comparison, in seconds (added)", sg(t1["effect"], 4), ci(t1["ci_wcb"]), pv(t1["p_rad"]),
                  f"{t1['MDE80']:.4f}"])
    note = _sub(note, "hit rate (see text)", "hit rate (Multimedia Appendix 1)")
    T["quantities"] = (cap, hdr, rows, note, w)

    # ---- Table 7: departures, one row for the analyses added after v1.7
    cap, hdr, rows, note, w = T["deviations"]
    rows = [list(r) for r in rows] + [["H2 comparison over all other in-play time measured in seconds instead of trades; split of the weighting step within games "
                                       "into overtime, stopped clock, and uneven trading; checks for dependence through teams; bounds on H4 profit",
                                       "November 24", "No", "Exploratory"]]
    T["deviations"] = (cap, hdr, rows, note, w)

    # ---- S: weighting, with the within-game step split by source
    cap, hdr, rows, note, w = T["s_weight"]
    rows = [[r[0].replace("only where the clock runs before the next event", "only between events whose clock times differ")
                 .replace("only where the clock runs", "only between events whose clock times differ")] + list(r[1:]) for r in rows]
    assert sum("only between events whose clock times differ" in r[0] for r in rows) == 2
    note = _sub(note, "that is, where the clock runs before the next event", "that is, where the clock runs for at least part of the time before the next event")
    c1, c2 = D["R3W"]["reweighting"]["components"]["v1"], D["R3W"]["reweighting"]["components"]["stern2"]
    paired = D["X"]["weighting"]["paired"]
    for c, m in ((c1, "v1"), (c2, "stern2")):                                       # the first new row repeats the paired within-game row
        assert abs(c["full_step_tick_all_minus_grid"]["effect"] - paired[m]["game_equal_minus_game_clock"]["diff"]) < 1e-9
    cell = lambda c, k: f"{sg(c[k]['effect'], 4)} ({pv(c[k]['p_rad'])})"
    rows = [list(r) for r in rows] + [
        ["Within games, games equal minus game clock (split below)", sg(c1["full_step_tick_all_minus_grid"]["effect"], 4), DASH, DASH,
         sg(c2["full_step_tick_all_minus_grid"]["effect"], 4)],
        ["  of which: overtime ticks", cell(c1, "overtime_tick_all_minus_tick_reg"), DASH, DASH, cell(c2, "overtime_tick_all_minus_tick_reg")],
        ["  of which: wall-clock time when the game clock was stopped", cell(c1, "stoppage_time_wall_grid_minus_grid"), DASH, DASH,
         cell(c2, "stoppage_time_wall_grid_minus_grid")],
        ["  of which: uneven trading over wall-clock time", cell(c1, "trade_intensity_tick_reg_minus_wall_grid"), DASH, DASH,
         cell(c2, "trade_intensity_tick_reg_minus_wall_grid")]]
    note += (" The last 4 rows split the within-game step with games weighted equally. The first of them repeats the paired row for the step within games, and its "
             "P values are given there. Before rounding, the 3 parts add up to it. Overtime: all ticks minus regulation ticks. Stopped clock: 1 observation per 10 "
             "seconds of wall-clock time in regulation minus 1 observation per 10 seconds of game clock. Uneven trading: regulation ticks minus 1 observation per 10 "
             "seconds of wall-clock time in regulation. P values for the 3 parts are from the wild cluster bootstrap-t over series. The overtime part rests on the "
             "⟦ot_games⟧ games that went to overtime. Holding the clock at the last event or running it down between events changed this step by less than 0.0001 "
             "for both models.")
    T["s_weight"] = (cap, hdr, rows, note, w)

    # ---- S: H2, the comparison over all other time in seconds replaces the one counted in trades
    cap, hdr, rows, note, w = T["s_h2"]
    rows = [list(r) for r in rows]
    hf = D["X"]["h2"]
    fmt = lambda r: f"{sg(r['effect'], 4)} ({ci(r['ci_wcb'])})"
    _replace_row(rows, "All other in-play time as comparison: difference (95% CI)", ["All other in-play time, in seconds: difference (95% CI)", fmt(t1), fmt(t2)])
    _replace_row(rows, "All other in-play time as comparison: P value; minimum detectable effect",
                 ["All other in-play time, in seconds: P value; minimum detectable effect", f"{pv(t1['p_rad'])}; {t1['MDE80']:.4f}", f"{pv(t2['p_rad'])}; {t2['MDE80']:.4f}"])
    rows += [["All other in-play time, in seconds, breaks between periods removed: difference (95% CI); P value", f"{fmt(nb1)}; {pv(nb1['p_rad'])}", f"{fmt(nb2)}; {pv(nb2['p_rad'])}"],
             ["All other in-play time, counted in trades: difference (95% CI); P value", f"{fmt(hf['v1'])}; {pv(hf['v1']['p_rad'])}", f"{fmt(hf['stern2'])}; {pv(hf['stern2']['p_rad'])}"]]
    note = ("The quantity is the share above the threshold in the 60 seconds after a scoring event minus the same share in the comparison. In the rows with random "
            "comparison windows and in the row counted in trades, both shares are taken over ticks. In the rows in seconds, both shares are taken over seconds. As "
            "specified, the comparison is an equal number of windows placed at random in each game. Of these windows, ⟦h2_ov⟧% begin within 60 seconds after a scoring "
            "event. The added comparison is all other in-play time of the same game. Each second has the last trade price and the model’s probability at the most "
            "recent play-by-play event. Each window after a scoring event counts once. Breaks between periods run from the end of a period to the first event of the "
            "next period. They are ⟦h2_brk_share⟧% of the comparison time. The version counted in trades gives each trade in the comparison time equal weight. Trades "
            "are more frequent when the price and the model are far apart, so this version has a higher share above the threshold in the comparison. With the "
            "closed-form model as the reference and breaks removed, the test rejects. This is 1 of about a dozen variants that we computed, and its reference model "
            "was chosen after the results were known. Series-level inference throughout.")
    T["s_h2"] = (cap, hdr, rows, note, w)

    # ---- S: H4 tables of v1.6, the fee described as a flat amount per share
    for k in ("s_h4_v1", "s_h4_cf"):
        cap, hdr, rows, note, w = T[k]
        note = _sub(note, "Net average profit: per share, after a 0.5% fee;",
                    "Net average profit: per share, after a flat fee of ⟦fee_c⟧ cents (0.5% of the $1 that a winning share pays);")
        T[k] = (cap, hdr, rows, note, w)

    # ---- S: H4 controls; a 5-second delay removes only part of the head start (as the main text says), not most of it
    cap, hdr, rows, note, w = T["s_h4_ctrl"]
    note = _sub(note, "Showing events 5 seconds late removes most of the head start of a model that reads the score at the play-by-play time stamp.",
                "Showing events 5 seconds late removes only part of the head start of a model that reads the score at the play-by-play time stamp. About "
                "two-fifths of the price move is complete 5 seconds after the time stamp (Table S⟦TS_s_align⟧).")
    T["s_h4_ctrl"] = (cap, hdr, rows, note, w)

    # ---- S: H4 net profit, per reference model and control
    S = D["R3H4"]["summary"]
    vers = (("as_specified", "As specified"), ("next_trade_entry", "Entry at the next trade"), ("events_5s_late", "Events shown 5 s late"), ("both", "Both"))
    rng = lambda lo, hi: cents(lo) if cents(lo) == cents(hi) else f"{cents(lo)} to {cents(hi)}"
    rows = []
    for ref, rl in (("v1", "v1 (as specified)"), ("stern2", "Closed form")):
        for k, vl in vers:
            s = S[ref][k]
            rows.append([rl, vl, str(s["n_ci_above_zero"]), str(s["n_ci_below_zero"]), str(s["n_ci_straddles_zero"]), str(s["n_net_point_positive"]),
                         cents(s["largest_upper_bound_short_holds"]["value"]), cents(s["largest_upper_bound"]["value"]),
                         rng(*s["MDE80_range_short_holds"])])
    T["s_h4_net"] = ("H4 net average profit per share after the fee: how many of the 8 specifications had a 95% CI above zero, below zero, or including zero, and the largest "
                     "profit the data cannot exclude.",
                     ["Reference", "Version", "Above zero", "Below zero", "Including zero", "Point estimate above zero", "Largest upper bound, 2 shortest holds (cents)",
                      "Largest upper bound, all holds (cents)", "MDE, 2 shortest holds (cents)"], rows,
                     "Exploratory. The first row is H4 as specified, with v1 as the reference. Only its count of point estimates above zero is part of the criterion as "
                     "written. Its intervals, upper bounds, and MDEs were added afterward. Net profit is per share after the fee. The fee is ⟦fee_c⟧ cents per share, which "
                     "is 0.5% of the $1 that a winning share pays. Intervals invert the wild cluster bootstrap-t with series as clusters. Above zero counts net profit "
                     "intervals only. The With inference columns of Table S⟦TS_s_h4_ctrl⟧ also require a hit rate detectably above 0.5. So with the closed-form model and "
                     "entry at the next trade, the 10-minute event-triggered rule is counted here but not in Table S⟦TS_s_h4_ctrl⟧. Point estimate above zero matches the "
                     "Net profit above zero columns of Table S⟦TS_s_h4_ctrl⟧. Upper bound: the upper end of the 95% CI, the largest net profit that the data cannot "
                     "exclude. The 2 shortest holds are 1 minute and to the next scoring event, under either trigger. With the closed-form model under both controls, the "
                     "net profit interval of the 5-minute event-triggered rule included zero (⟦P_h4_e5⟧). A CR1 t interval on 14 degrees of freedom would lie above zero "
                     "for this rule.", [1.05, 1.15, 0.5, 0.5, 0.55, 0.65, 0.9, 0.8, 0.8])
    return T
