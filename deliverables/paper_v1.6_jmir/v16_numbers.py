# -*- coding: utf-8 -*-
"""Numbers of the v1.6 manuscript: the v1.5 layer (same clock-corrected tree, same asserts) plus the
analyses added after the second referee-style read (data/w5_v15/v16_extra.json).

numbers(tree) -> (N, D). Every qualitative claim that v1.6 adds or changes is guarded by an assert here.
"""
import json, sys
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "paper_v1.5_jmir"))
import v15_numbers as B
from v15_numbers import sg, pv, pval, ci, c, INGAME

IN5 = [k for k in INGAME if k != "gbm"]                          # the untuned tree model "supports no conclusion" and is not counted
pc = lambda x, nd=0: f"{100 * x:.{nd}f}"


def numbers(tree="data/w5_v15"):
    N, D = B.numbers(tree)
    X = D["X"] = json.loads((ROOT / tree / "v16_extra.json").read_text())
    I, E, HZ, PW, REF, H3, CLK = D["I"], D["E"], D["HZ"], D["PW"], D["REF"], D["H3"], D["CLK"]
    s, g, t = I["h1"]["v1"]["series"], I["h1"]["v1"]["game"], I["h1"]["v1"]["tick"]
    Ld, Y = I["ladder"], {}

    # ------------------------------------------------------------------ the primary test: checks and concentration
    S = X["series"]; lo = S["leave_one_series_out"]
    assert abs(S["p_rad"] - s["p_rad"]) < 1e-9 and S["exact_signflip_p"] > 0.05 and S["series_means_t_test"]["p"] > 0.05 and lo["p_range"][0] > 0.05
    assert S["top3"][0] == "nyk-sas" and S["top3_share_of_variance"] > 0.75
    fin = next(r for r in S["rows"] if r["series"] == "nyk-sas")
    top2 = D["DESC"]["top2_effect_share"] * t["effect"] / D["DESC"]["gross_positive"]
    Y.update(exact_p=pv(S["exact_signflip_p"]), im_p=pv(S["series_means_t_test"]["p"]), loso_eff_lo=sg(lo["effect_range"][0], 4), loso_eff_hi=sg(lo["effect_range"][1], 4),
             mde_loso_lo=f"{lo['mde_range'][0]:.4f}", mde_loso_hi=f"{lo['mde_range'][1]:.4f}", mde_loso_lo3=f"{lo['mde_range'][0]:.3f}", mde_loso_hi3=f"{lo['mde_range'][1]:.3f}",
             mde_jack4=f"{S['MDE80']['jackknife']:.4f}", top3_var=pc(S["top3_share_of_variance"]), fin_var=pc(fin["share_of_variance"]), top2_gross=pc(top2))

    # ------------------------------------------------------------------ the detection limit per estimand
    est = E["estimands"]
    share = {k: est[k]["v1"]["MDE80"] / est[k]["market_skill_over_base_rate"] for k in est}
    assert 0.38 < share["tick"] < 0.44 and 0.20 < share["game_equal"] < 0.26 and 0.20 < share["game_clock"] < 0.26      # "a quarter to two-fifths"
    hz = HZ["horizons"]; K3 = ("v1", "v2", "stern2")
    def hshare(m):
        o = hz[m]; sk = o["home_win_rate"] * (1 - o["home_win_rate"]) - o["market_brier"]
        v = [o[k]["dm"]["MDE80"] / sk for k in K3]
        return min(v), max(v)
    hs = {m: hshare(m) for m in hz}
    assert hs["2160"][0] > 0.5 and hs["720"][1] < 0.25 and hs["120"][1] < 0.20 and hs["1440"][0] > 0.35      # early horizons no better than the tick mean, late ones several times better
    rng = lambda v: f"{pc(v[0])}% to {pc(v[1])}%"
    Dn = X["design"]; gps = Dn["games_per_series"]
    Y.update(mde_skill_ge=pc(share["game_equal"]), mde_skill_gc=pc(share["game_clock"]), hzs_q1=rng(hs["2160"]), hzs_half=rng(hs["1440"]), hzs_q3=rng(hs["720"]),
             hzs_6=rng(hs["360"]), hzs_2=rng(hs["120"]),
             need_005=c(np.ceil(Dn["market_vs_v1"]["0.005"])), need_010=c(np.ceil(Dn["market_vs_v1"]["0.010"])), need_10pct=c(np.ceil(Dn["market_vs_v1"]["10pct_of_skill"])),
             need_010_games=c(round(Dn["market_vs_v1"]["0.010"] * gps, -1)), tenpct=f"{Dn['effects']['10pct_of_skill']:.4f}",
             pm_need_005=c(np.ceil(Dn["v1_vs_closed_form"]["0.005"])), pm_need_010=c(np.ceil(Dn["v1_vs_closed_form"]["0.010"])))

    # ------------------------------------------------------------------ benchmarks: tick-level tally without the tree model, and model against model
    verdict = lambda r: "market" if r["tick_ci95"][0] > 0 else ("model" if r["tick_ci95"][1] < 0 else "tie")
    tv = {k: verdict(Ld[k]) for k in IN5}
    assert sum(v == "market" for v in tv.values()) == 3 and sum(v == "model" for v in tv.values()) == 2 and all(Ld[k]["p_rad"] > 0.5 for k in IN5)
    pm, pmc = X["paired_models"]["tick"], X["paired_models"]["game_clock"]
    a, b, d = pm["v1_minus_stern2"], pm["v2_minus_stern2"], pm["v1_minus_v2"]
    assert a["p_rad"] < 0.05 and a["ci_wcb"][0] > 0 and b["p_rad"] < 0.05 and d["p_rad"] > 0.05           # the closed form is ahead of v1 and v2; v1 and v2 are not separated
    assert abs(a["effect"] - (Ld["v1"]["effect"] - Ld["stern2"]["effect"])) < 1e-9 and a["MDE80"] < 0.5 * s["MDE80"]
    assert all(x["p_rad"] > 0.05 for x in pmc.values())                                                    # under game-clock weighting no pair reaches the 5% level
    Y.update(ld5_n=str(len(IN5)), ld5_tick_mkt="3", ld5_tick_model="2", ld5_p_min=pv(min(Ld[k]["p_rad"] for k in IN5)),
             ld5_mde_min=f"{min(Ld[k]['MDE80'] for k in IN5):.3f}", ld5_mde_max=f"{max(Ld[k]['MDE80'] for k in IN5):.3f}",
             pm_v1_s2=f"{a['effect']:.4f}", pm_v1_s2_ci=f"{a['ci_wcb'][0]:.4f} to {a['ci_wcb'][1]:.4f}", P_pm_v1_s2=pval(a["p_rad"]), pm_v1_s2_mde=f"{a['MDE80']:.3f}",
             pm_v2_s2=f"{b['effect']:.4f}", P_pm_v2_s2=pval(b["p_rad"]), pm_v2_s2_mde=f"{b['MDE80']:.3f}", P_pm_v1_v2=pval(d["p_rad"]),
             gc_pm_v1_s2=sg(pmc["v1_minus_stern2"]["effect"], 4), P_gc_pm_v1_s2=pval(pmc["v1_minus_stern2"]["p_rad"]),
             pm_ratio=f"{s['MDE80'] / a['MDE80']:.1f}")

    # ------------------------------------------------------------------ weighting: between games and within games
    W = X["weighting"]; w1, w2 = W["paired"]["v1"], W["paired"]["stern2"]
    assert abs(w1["tick_minus_game_equal"]["t"]) < 1 and w1["game_equal_minus_game_clock"]["p_t14"] < 0.01 and w2["game_equal_minus_game_clock"]["p_t14"] < 0.05
    assert w1["tick_minus_game_clock"]["p_t14"] > 0.05 and abs(w1["tick_minus_tick_clock_running"]["diff"]) < 0.0002      # the overall move is not resolved; stopped-clock ticks do not matter
    later = W["game_clock_price_later"]
    assert all(later[l][k]["effect"] <= 0 for l in later for k in later[l]) and all(abs(later[l]["v1"]["effect"] - est["game_clock"]["v1"]["effect"]) < 0.001 for l in later)
    pt = lambda p: "P<.001" if p < 0.001 else pval(p)
    Y.update(w_ge_v1=sg(w1["tick_minus_game_equal"]["diff"], 4), w_ge_t=f"{w1['tick_minus_game_equal']['t']:.2f}",
             w_in_v1=f"{w1['game_equal_minus_game_clock']['diff']:.4f}", P_w_in_v1=pt(w1["game_equal_minus_game_clock"]["p_t14"]),
             w_in_s2=f"{w2['game_equal_minus_game_clock']['diff']:.4f}", P_w_in_s2=pt(w2["game_equal_minus_game_clock"]["p_t14"]),
             w_all_v1=sg(w1["tick_minus_game_clock"]["diff"], 4), w_all_t=f"{w1['tick_minus_game_clock']['t']:.2f}", P_w_all=pt(w1["tick_minus_game_clock"]["p_t14"]),
             w_run_share=pc(W["share_of_ticks_while_clock_can_run"]), w_run_v1=sg(W["steps"]["v1"]["tick_clock_running"]["effect"], 4),
             gcl5_v1=sg(later["5"]["v1"]["effect"], 4), gcl10_v1=sg(later["10"]["v1"]["effect"], 4))

    # ------------------------------------------------------------------ fixed horizons (one regression per model and horizon)
    h120, h120l = hz["120"], HZ["in_play_price_10s_later"]["120"]
    brk = [hz[m] for m in ("2160", "1440", "720")]
    bb = [o[k]["model_adds_to_market"]["beta"] for o in brk for k in K3]
    for o in list(hz.values()) + [h120l]:                                                  # the two "regressions" of v1.5 are one: the coefficients sum to 1
        assert all(abs(o[k]["model_adds_to_market"]["beta"] + o[k]["market_adds_to_model"]["beta"] - 1) < 1e-9 for k in K3)
    assert h120["stern2"]["dm"]["effect"] < 0 and h120["stern2"]["dm"]["p_rad"] < 0.05 < h120l["stern2"]["dm"]["p_rad"] and h120l["v1"]["dm"]["p_rad"] < 0.05
    Y.update(hz_b_lo=f"{min(bb):.2f}", hz_b_hi=f"{max(bb):.2f}", hz120_v1_b=sg(h120["v1"]["model_adds_to_market"]["beta"], 2), P_hz120_v1_b1=pval(h120["v1"]["market_adds_to_model"]["p_rad"]),
             hz120_s2=sg(h120["stern2"]["dm"]["effect"], 4), hz120_s2_abs=f"{abs(h120['stern2']['dm']['effect']):.4f}", P_hz120_s2=pval(h120["stern2"]["dm"]["p_rad"]),
             hz120l_v1=sg(h120l["v1"]["dm"]["effect"], 4), P_hz120l_v1=pval(h120l["v1"]["dm"]["p_rad"]),
             hz120l_s2=sg(h120l["stern2"]["dm"]["effect"], 4), P_hz120l_s2=pval(h120l["stern2"]["dm"]["p_rad"]), hz_n_tests=str(5 * 3 * 3))

    # ------------------------------------------------------------------ the two silent errors in both units
    Ro = D["R_old"]; o1, m1 = Ro["original_v1model"], Ro["merged_v1model"]; old = {r["key"]: r for r in D["L_old"]["rungs"]}
    cw = [abs(Ld[k]["effect"] - old[k]["advantage"]) / (Ld[k]["tick_ci95"][1] - Ld[k]["tick_ci95"][0]) for k in ("v2", "stern2")]
    cs = [abs(Ld[k]["effect"] - old[k]["advantage"]) / Ld[k]["SE"] for k in ("v2", "stern2")]
    e_w, e_s = (o1["effect"] - m1["effect"]) / m1["tick"]["width"], (o1["effect"] - m1["effect"]) / s["SE"]
    assert min(cw) > 2 and max(cs) < 0.3 and 1.0 < e_s < 1.6 and e_w > 10
    gb = abs(Ld["gbm"]["effect"] - old["gbm"]["advantage"]) / (Ld["gbm"]["tick_ci95"][1] - Ld["gbm"]["tick_ci95"][0])
    assert gb < 2 and abs(Ld["nogame"]["effect"] - old["nogame"]["advantage"]) < 0.0003                  # the other clock users moved by less
    Y.update(err_contract_w=f"{e_w:.0f}", err_contract_se=f"{e_s:.1f}", err_clock_w=f"{min(cw):.1f}", err_clock_w_hi=f"{max(cw):.1f}", err_clock_se=f"{max(cs):.1f}",
             stern_old=B.sg(old["stern"]["advantage"], 4))

    # ------------------------------------------------------------------ H2
    hf = X["h2"]; r2 = REF["reference"]
    assert hf["v1"]["p_rad"] > 0.05 and hf["stern2"]["p_rad"] > 0.05 and abs(r2["v1"]["h2"]["draw_mean"] - r2["stern2"]["h2"]["draw_mean"]) < 0.001
    Y.update(h2_fix=sg(hf["v1"]["effect"], 4), h2_fix_ci=ci(hf["v1"]["ci_wcb"]), P_h2_fix=pval(hf["v1"]["p_rad"]), h2_fix_mde=f"{hf['v1']['MDE80']:.3f}",
             ref_h2_mean=sg(r2["stern2"]["h2"]["draw_mean"], 4))

    # ------------------------------------------------------------------ H3: the contrast against nearer targets
    tg = X["h3"]["target_horizon"]; pth = X["h3"]["path_differences"]; q = lambda H, k="three_vs_two": tg[H][k]
    assert q("15")["p_rad"] > 0.05 and q("15")["median_a"] == q("15")["median_b"] and all(q(H)["p_rad"] < 0.01 and q(H)["effect"] < 0 for H in ("30", "60", "300"))
    assert abs(q("30")["effect"]) < 2.5 and abs(q("300")["effect"] - H3["contrasts"]["b"]["three_vs_two"]["effect"]) < 0.15       # same contrast as Table S (3 same-second events are matched differently)
    assert f"{q('300')['effect']:.1f}" == f"{H3['contrasts']['b']['three_vs_two']['effect']:.1f}"
    assert pth["5"]["ci95"][1] < 0 and all(pth[k]["ci95"][0] < 0 < pth[k]["ci95"][1] for k in ("10", "15", "20", "30", "60")) and pth["15"]["diff"] > 0.05
    gap = r2["v1"]["h1"]["mean_abs_market_minus_model"]
    ex = [H3["jump_control"][d_]["field_goals"]["exante"] for d_ in ("a", "b")]
    Y.update(tg15_m=f"{q('15')['median_a']:.0f}", P_tg15=pval(q("15")["p_rad"]), tg30=sg(q("30")["effect"], 1), P_tg30=pval(q("30")["p_rad"]), tg60=sg(q("60")["effect"], 1),
             tg300=sg(q("300")["effect"], 1), path15=f"{pth['15']['diff']:.2f}", path15_ci=ci(pth["15"]["ci95"], 3), path20=sg(pth["20"]["diff"], 2), path30=sg(pth["30"]["diff"], 2),
             gap_abs=f"{gap:.3f}", h3_jump_fg_lo=pc(min(x["share_of_uncontrolled_retained"] for x in ex)), h3_jump_fg_hi=pc(max(x["share_of_uncontrolled_retained"] for x in ex)),
             h3b_reach=pc(H3["rmst"]["b"]["by_group"]["hi"]["share_reaching"], 1))

    # ------------------------------------------------------------------ H4: the criterion as written and with inference; controls; a fair hit rate
    H4 = X["h4"]; v, cf = H4["v1"], H4["stern2"]
    cells = v["as_specified"]["cells"]
    for k, x in cells.items():                                                             # the vectorised rule reproduces the published trades
        assert abs(x["hit_rate"] - (0.5 + I["h234"][f"h4_{k}_hit"]["effect"])) < 1e-9 and x["n_trades"] == I["h234"][f"h4_{k}_hit"]["n"], k
    written = [k for k, x in cells.items() if x["criterion_as_written"]]
    assert sorted(written) == ["event_1min", "event_to_next_event"] and v["as_specified"]["n_with_inference"] == 0 and v["as_specified_next_trade_entry"]["n_as_written"] == 0
    long_, short_ = [k for k in cells if "5min" in k or "10min" in k], [k for k in cells if "1min" in k or "to_next" in k]
    fair = [x["fair_hit_rate"] for x in cells.values()]
    assert all(cells[k]["hit_minus_fair"]["p_rad"] > 0.05 for k in long_) and all(cells[k]["hit_minus_fair"]["p_rad"] < 0.05 and cells[k]["hit_minus_fair"]["effect"] > 0 for k in short_)
    assert max(fair) < 0.5
    seq = [cf[k]["n_with_inference"] for k in ("as_specified", "as_specified_next_trade_entry", "events_5s_late", "events_5s_late_next_trade_entry")]
    assert seq == [5, 3, 2, 0] and cf["as_specified"]["n_as_written"] == 8 and cf["as_specified"]["n_with_inference"] == REF["reference"]["stern2"]["h4"]["n_criterion_met"]
    Y.update(h4_written=str(len(written)), fair_lo=f"{min(fair):.2f}", fair_hi=f"{max(fair):.2f}",
             P_fair_long=pv(min(cells[k]["hit_minus_fair"]["p_rad"] for k in long_)), P_fair_short=pv(max(cells[k]["hit_minus_fair"]["p_rad"] for k in short_)),
             ref_h4_written=str(cf["as_specified"]["n_as_written"]), ref_h4_next=str(seq[1]), ref_h4_both=str(seq[3]),
             ref_h4_both_netpos=str(cf["events_5s_late_next_trade_entry"]["n_net_positive"]))

    # ------------------------------------------------------------------ bounce, reconciliation, event counts
    bo = X["bounce"]
    assert bo["added_to_market_brier_tick_weighted"] < 0.0001 and bo["games_with_negative_autocovariance"] > 75
    REC = D["REC"]["volume"]["summary"]["opened_inside_scanned_period"]["ratio_contracts"]
    worst = max(abs(1 - REC["min"]), abs(1 - REC["max"]))
    import pandas as pd
    ev = pd.read_parquet(ROOT / tree / "events_with_labels.parquet"); sc = ev[ev["is_scoring"]]
    pts = (sc["score_diff_after"] - sc["score_diff_before"]).abs(); ft = sc["event_type_text"].str.startswith("Free Throw", na=False)
    n3, n2, n1 = int(((pts == 3) & ~ft).sum()), int(((pts == 2) & ~ft).sum()), int(((pts == 1) & ft).sum())
    g3 = H3["paths"]["groups"]                                                             # the event tables use the scoring events that have a price at or after them
    assert 0 <= n3 - g3["three"]["n"] <= 5 and 0 <= n2 - g3["two"]["n"] <= 5 and 0 <= n1 - g3["free_throw"]["n"] <= 5 and H3["scoring_events"] <= len(sc)
    Y.update(roll_c=f"{bo['half_spread_cents']['median']:.1f}", roll_add=f"{bo['added_to_market_brier_tick_weighted']:.5f}", rec_in_tol=f"{100 * worst:.2f}%",
             ev_fg3=c(n3), ev_fg2=c(n2), ev_ft=c(n1), ev_other=c(len(sc) - n3 - n2 - n1), hi_three=c(int(((pts == 3) & ~ft & sc["is_high_info"]).sum())), ev_h3=c(H3["scoring_events"]))
    N.update(Y)
    return N, D
