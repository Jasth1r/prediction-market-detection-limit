# -*- coding: utf-8 -*-
"""Numbers of the v1.8 manuscript: the v1.6 layer (unchanged, with all its asserts) plus four analyses made after v1.7.

  r3_h2_time.json     H2 against all other in-play time, measured in seconds (nba_scrapers/_r3_h2_time.py)
  r3_weighting.json   where trades fall within games and what that does to the tick estimand (_r3_weighting.py)
  r3_team.json        detections under dependence through teams (_r3_team.py)
  r3_h4.json          H4 net profit with intervals and bounds, per reference model and control (_r3_h4.py)

numbers(tree) -> (N, D). Every claim that v1.8 adds or changes is guarded by an assert here.
"""
import json, sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "paper_v1.6_jmir"))
sys.path.insert(0, str(HERE.parent / "paper_v1.5_jmir"))
import v16_numbers as B
from v15_numbers import sg, pv, pval, ci

pc = lambda x, nd=0: f"{100 * x:.{nd}f}"
cents = lambda x: f"{100 * x:.1f}"
SHORT = ("event_1min", "event_to_next_event", "diff_1min", "diff_to_next_event")


def numbers(tree="data/w5_v15"):
    N, D = B.numbers(tree)
    J = lambda n: json.loads((ROOT / tree / n).read_text())
    H2, W, TM, H4 = J("r3_h2_time.json"), J("r3_weighting.json"), J("r3_team.json"), J("r3_h4.json")
    D.update(R3H2=H2, R3W=W, R3T=TM, R3H4=H4)
    Y = {}

    # ------------------------------------------------------------------ H2 measured in seconds
    assert H2["validation"]["pass"]
    d1, ds = H2["deterministic"]["v1"], H2["deterministic"]["stern2"]
    t1, t2 = d1["time_per_window"], ds["time_per_window"]
    nb1, nb2 = H2["time_sensitivity_v1"]["breaks_removed"]["time_per_window"], H2["time_sensitivity_stern2"]["breaks_removed"]["time_per_window"]
    sh = H2["exceedance_by_phase"]["v1"]["share_seconds_above"]
    th = H2["thresholds"]["v1"]
    assert abs(d1["tick_per_window"]["effect"] - D["X"]["h2"]["v1"]["effect"]) < 1e-12           # the trade-counted version it replaces
    assert t1["effect"] > 0 and t1["p_rad"] > 0.05 and t2["p_rad"] > 0.05                         # small excess, not significant
    assert abs(nb1["effect"]) < 0.002 and nb1["p_rad"] > 0.5                                        # nothing left in live play
    assert abs(sh["post"] - sh["other_live"]) < 0.005 and sh["other_breaks"] < sh["post"] - 0.02    # breaks cross the threshold less often
    assert th["share_ticks_above_p90_ticks"] > th["share_seconds_above_p90_ticks"] + 0.01           # trades cluster where price and model are far apart
    assert nb2["effect"] > 0 and nb2["p_rad"] < 0.05                                                # the closed-form variant that rejects (exploratory)
    assert nb2["effect"] > t2["effect"]                                                             # closed form: the excess is larger without the breaks
    Y.update(h2t=sg(t1["effect"], 4), h2t_ci=ci(t1["ci_wcb"]), P_h2t=pval(t1["p_rad"]), h2t_mde=f"{t1['MDE80']:.3f}",
             h2t_nb=sg(nb1["effect"], 4), P_h2t_nb=pval(nb1["p_rad"]), h2t_s2=sg(t2["effect"], 4), P_h2t_s2=pval(t2["p_rad"]),
             h2t_s2_nb=sg(nb2["effect"], 4), h2t_s2_nb_ci=ci(nb2["ci_wcb"]), P_h2t_s2_nb=pval(nb2["p_rad"]),
             h2_sh_post=pc(sh["post"], 1), h2_sh_live=pc(sh["other_live"], 1), h2_sh_brk=pc(sh["other_breaks"], 1),
             h2_brk_share=pc(H2["grid"]["share_other_seconds_in_breaks"]), h2_sh_ticks=pc(th["share_ticks_above_p90_ticks"], 1),
             h2_sh_secs=pc(th["share_seconds_above_p90_ticks"], 1))

    # ------------------------------------------------------------------ the tick weighting: where the within-game step comes from
    c1, c2 = W["reweighting"]["components"]["v1"], W["reweighting"]["components"]["stern2"]
    full = c1["full_step_tick_all_minus_grid"]["effect"]
    parts = {k: c1[k]["effect"] for k in ("overtime_tick_all_minus_tick_reg", "stoppage_time_wall_grid_minus_grid", "trade_intensity_tick_reg_minus_wall_grid")}
    assert abs(sum(parts.values()) - full) < 1e-9 and abs(full - D["X"]["weighting"]["paired"]["v1"]["game_equal_minus_game_clock"]["diff"]) < 1e-9
    shares = {k: v / full for k, v in parts.items()}
    assert all(0.15 < s < 0.5 for s in shares.values())                                            # no single source explains it
    for k in ("clock_on_ticks_tick_reg_minus_tick_reg_interp", "clock_on_grid_grid_held_minus_grid"):
        assert abs(c1[k]["effect"]) < 1e-4 and abs(c2[k]["effect"]) < 1e-4                         # the clock rule is not the reason
    for c in (c1, c2):                                                                              # "changed this step by less than 0.0001"
        assert abs(c["clock_on_ticks_tick_reg_minus_tick_reg_interp"]["effect"] - c["clock_on_grid_grid_held_minus_grid"]["effect"]) < 1e-4
    st = D["X"]["weighting"]["steps"]["v1"]                                                         # the subset between events whose clock times differ
    assert st["game_equal_clock_running"]["effect"] - st["game_clock"]["effect"] > 0.003            # the within-game step is still there
    assert W["where"]["overtime_games"] == 5
    Y.update(w_run_ge_v1=sg(st["game_equal_clock_running"]["effect"], 4), w_gc_v1=sg(st["game_clock"]["effect"], 4), ot_games=str(W["where"]["overtime_games"]))
    pbp = pd.read_parquet(ROOT / tree / "playoff_pbp.parquet", columns=["game_id", "wallclock_utc", "event_type_text", "period"])
    pbp["ts"] = pd.to_datetime(pbp["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")
    end4 = pbp[(pbp["event_type_text"] == "End Period") & (pbp["period"] == 4)].groupby("game_id")["ts"].min()
    dur = (end4 - pbp.groupby("game_id")["ts"].min()).dropna()
    stopped = 1 - 2880 * len(dur) / dur.sum()
    assert len(dur) == int(N["games"]) and 0.6 < stopped < 0.75                                     # "about two-thirds"
    Y.update(stop_share=pc(stopped), ws_ot=pc(shares["overtime_tick_all_minus_tick_reg"]), ws_stop=pc(shares["stoppage_time_wall_grid_minus_grid"]),
             ws_int=pc(shares["trade_intensity_tick_reg_minus_wall_grid"]), ot_ticks=pc(W["where"]["share_overtime"], 1))

    # ------------------------------------------------------------------ dependence through teams
    rows = {r["detection"]: r for r in TM["summary_rows"]}
    main = ["paired_v1_minus_stern2", "paired_v2_minus_stern2", "pregame_elo_minus_market", "pregame_price_minus_market", "h3_defB_hi_vs_other", "h3_defA_hi_vs_other"]
    marginal = ["horizon_2min_v1_minus_market", "horizon_2min_v1_minus_market_price10s_later", "weighting_within_game_step_stern2"]
    dy = [rows[k]["dyadic_p_t14_never_narrower"] for k in main]
    assert max(dy) < 0.05 and all(rows[k]["p"] < 0.05 for k in main)
    assert all(rows[k]["p"] < 0.05 and rows[k]["dyadic_p_t14_never_narrower"] > 0.05 for k in marginal)
    a = rows["paired_v1_minus_stern2"]
    assert a["loto_p_max_without"] == "sas" and a["loto_p_max"] > 0.05 and a["teams_whose_removal_loses_5pct"] == ["sas"]
    sas = next(r for r in TM["detections"]["paired_v1_minus_stern2"]["leave_one_team_out"]["rows"] if r["team"] == "sas")
    assert abs(sas["effect"] - min(a["loto_effect"])) < 1e-12
    Y.update(team_p_max=pv(max(dy)), sas_v1_s2=sg(sas["effect"], 4), P_sas_v1_s2=pval(sas["p_rad"]), sas_n=str(sas["series_dropped"]))
    # the Limitations list every detection that this standard error makes non-significant: it must be complete
    lost = {"paired_v1_minus_stern": "P_tm_v1_s", "horizon_2min_v1_minus_market": "P_tm_2min",
            "horizon_2min_v1_minus_market_price10s_later": "P_tm_2min10", "weighting_within_game_step_stern2": "P_tm_w_s2"}
    assert set(TM["detections_with_dyadic_p_ge_05_never_narrower"]) == set(lost)
    assert {r["detection"] for r in TM["summary_rows"] if r["dyadic_p_t14_never_narrower"] >= 0.05} == set(lost)
    for k, key in lost.items():
        assert 0.01 < rows[k]["p"] < 0.05                                                           # "already close to P=.05"
        Y[key] = pval(rows[k]["dyadic_p_t14_never_narrower"])
    assert set(marginal) < set(lost)
    from scipy import stats
    h4t = TM["h4"]["criterion_with_inference_closed_form"]
    failing = {k for k, c in h4t.items() if not c["meets_with_dyadic_t14"]}
    assert failing == {"as_specified/diff_to_next_event", "as_specified_next_trade_entry/event_to_next_event"}
    for k, key in (("as_specified/diff_to_next_event", "P_tm_h4_d"), ("as_specified_next_trade_entry/event_to_next_event", "P_tm_h4_e")):
        p_net = 2 * stats.t.sf(h4t[k]["net_dyadic_t_never_narrower"], 14)
        assert p_net > 0.05                                                                         # it is the profit interval that includes zero
        Y[key] = pval(p_net)
    assert H4["cells"]["stern2"]["next_trade_entry"]["event_to_next_event"]["net"]["p_rad"] < 0.001   # "P<.001 with series as clusters"
    assert TM["h4"]["closed_form_cells_meeting_per_variant"]["as_specified"] == int(N["ref_h4_met"])

    # ------------------------------------------------------------------ H4: net profit, its intervals, and what the data cannot exclude
    S, C = H4["summary"], H4["cells"]
    v1as, v1b, s2as, s2b = S["v1"]["as_specified"], S["v1"]["both"], S["stern2"]["as_specified"], S["stern2"]["both"]
    assert v1as["n_ci_above_zero"] == 0 and v1b["n_ci_above_zero"] == 0 and s2b["n_ci_above_zero"] == 0
    assert all(C["v1"]["both"][k]["net_ci_position"] == "below_zero" for k in SHORT)                # with v1 the short holds lost money
    assert v1b["n_net_point_positive"] == 0 and all(x["net"]["effect"] < 0 for x in C["v1"]["both"].values()) and len(C["v1"]["both"]) == 8
    assert v1b["n_ci_below_zero"] == 5                                                              # the text spells it out at the start of a sentence
    Y["h4_v1b_below_w"] = "Five"
    # Table S19 note: its "Above zero" (intervals only) against the "With inference" columns of Table S18 (hit rate as well)
    vmap = {"as_specified": "as_specified", "next_trade_entry": "as_specified_next_trade_entry", "events_5s_late": "events_5s_late",
            "both": "events_5s_late_next_trade_entry"}
    for ref in ("v1", "stern2"):
        for ver, xk in vmap.items():
            x = D["X"]["h4"][ref][xk]
            above = {k for k, c in C[ref][ver].items() if c["net_ci_position"] == "above_zero"}
            inf = {k for k, c in x["cells"].items() if c["criterion_with_inference"]}
            assert inf <= above and x["n_with_inference"] == len(inf), (ref, ver)
            assert above - inf == ({"event_10min"} if (ref, ver) == ("stern2", "next_trade_entry") else set()), (ref, ver, above - inf)
            assert S[ref][ver]["n_net_point_positive"] == x["n_net_positive"], (ref, ver)          # matches the Net profit above zero columns
    assert s2as["n_ci_above_zero"] == int(N["ref_h4_met"]) and s2b["n_net_point_positive"] == int(N["ref_h4_both_netpos"])
    for ref, ver in (("v1", "as_specified"), ("stern2", "as_specified"), ("stern2", "both")):         # same trades as the v1.6 tables
        for k, x in C[ref][ver].items():
            v = D["X"]["h4"][ref][{"as_specified": "as_specified", "both": "events_5s_late_next_trade_entry"}[ver]]["cells"][k]
            assert x["n_trades"] == v["n_trades"] and abs(x["net"]["effect"] - v["net_avg_pnl"]) < 1e-12, (ref, ver, k)
    ub_short = s2b["largest_upper_bound_short_holds"]["value"]
    ub_all = s2b["largest_upper_bound"]
    assert ub_short > v1b["largest_upper_bound_short_holds"]["value"] and ub_all["spec"].endswith("10min") and ub_all["value"] >= v1b["largest_upper_bound"]["value"]
    mde_s = s2b["MDE80_range_short_holds"]
    e5 = C["stern2"]["both"]["event_5min"]["net"]
    assert e5["ci_wcb"][0] < 0 and e5["p_rad"] > 0.05                                                # includes zero under the paper's inference
    assert e5["effect"] - stats.t.ppf(0.975, 14) * e5["SE"] > 0                                     # above zero under a CR1 t(14) interval: the fragile cell
    Y.update(P_h4_e5=pval(e5["p_rad"]))
    Y.update(h4_ub_short=cents(ub_short), h4_ub_10=cents(ub_all["value"]), h4_mde_lo=cents(mde_s[0]), h4_mde_hi=cents(mde_s[1]),
             fee_c=cents(0.005))

    # ------------------------------------------------------------------ review of v1.8: claims added to remove 3 internal contradictions
    # H3: "slower at 5 seconds, and from 10 seconds on, the 2 paths did not differ significantly"
    pdf = D["H3"]["normalised"]["diff_three_minus_two"]
    assert pdf["5"]["excludes_zero"] and pdf["5"]["diff"] < 0 and not any(pdf[k]["excludes_zero"] for k in ("10", "20", "30", "60"))
    # head start: "about two-fifths of the price move is complete 5 seconds after the time stamp" (Table S18 note, same as the main text)
    pg = D["H3"]["paths"]["groups"]
    assert all(0.30 < pg[g]["share_of_120s_move"]["5"] < 0.45 for g in ("three", "two"))
    # fixed horizons: late horizons are more sensitive relative to the market's skill; in Brier units only for the closed form, not for v1
    hz2, whole = D["HZ"]["horizons"]["120"], D["I"]["ladder"]
    r_v1, r_s2 = hz2["v1"]["dm"]["MDE80"] / whole["v1"]["MDE80"], hz2["stern2"]["dm"]["MDE80"] / whole["stern2"]["MDE80"]
    assert 0.9 < r_v1 < 1.15 and r_s2 < 0.4                                                          # "close to its whole-game value"; "fell from ... to ..."
    assert abs(whole["v1"]["MDE80"] - D["I"]["h1"]["v1"]["series"]["MDE80"]) < 1e-9                  # the whole-game value is the one in Table 3
    Y.update(hz2_mde_v1=f"{hz2['v1']['dm']['MDE80']:.3f}", hz2_mde_s2=f"{hz2['stern2']['dm']['MDE80']:.3f}",
             whole_mde_v1=f"{whole['v1']['MDE80']:.3f}", whole_mde_s2=f"{whole['stern2']['MDE80']:.3f}")

    # ------------------------------------------------------------------ credit for the open-source pipeline (poly_data), added November 30
    # "we also used the pipeline's code to match each fill to its market and to compute its price": the rebuild labels the older contract's
    # fills with the pipeline's function and merges them with the newer contract's trades, which the pipeline read and labeled
    src = (ROOT / "nba_scrapers/_rebuild_v1merged.py").read_text()
    assert "from update_utils.process_live import _processed_df" in src
    # "the older contract was read with our own scanner through public JSON-RPC endpoints": the 2 scan records sit in the pipeline's checkout,
    # which is not part of this repository, so this check runs only where that checkout is present
    scans = ROOT / "poly_data/data"
    if scans.exists():
        for n in ("v1_scan_stats_nba_pre0421.json", "v1_scan_stats_overlap.json"):
            assert json.loads((scans / n).read_text())["transport"] == "json-rpc", n
    N.update(Y)
    return N, D
