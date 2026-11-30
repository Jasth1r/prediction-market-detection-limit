# -*- coding: utf-8 -*-
"""Every sample-dependent figure of the v1.5 manuscript and its appendix, formatted as printed.

numbers(tree) reads the result files of the clock-corrected tree (data/w5_v15) and returns
(N, D): N maps the ⟦keys⟧ used in v15_text.py to strings, D holds the raw result files for the tables.
The asserts are the guard on the text: a qualitative claim that the numbers stop supporting fails
the build instead of being printed.

The v1.3 number layer (paper_numbers.load) is reused for quantities whose definition did not change;
v13_overrides.extra_numbers is not, because its asserts pin values of the pre-correction sample.
"""
import json, sys
from pathlib import Path

import numpy as np
from scipy import stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE.parent / "paper_v1.3"))
import paper_numbers

MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"
c = lambda x: f"{int(round(x)):,}"
OLD, CLAMP, LAG, REF = "data/w5_v1full", "data/w5_v15_clamp", "data/w5_v15_lag5", "data/w5_v15_stern2"
INGAME = ["nogame", "v1", "v2", "stern", "stern2", "gbm"]
LABEL = {"elo": "Pre-game Elo only", "premkt": "Pre-game market price, frozen", "nogame": "Score and clock, no Elo", "v1": "v1 (pre-specified)",
         "v2": "v2 (variant declared in advance)", "stern": "Closed-form shape: lead/√t, Elo", "stern2": "Closed form: lead/√t, Elo·√t", "gbm": "Gradient-boosted trees"}


def pval(p):
    """JMIR style: P=.58, P=.006, P<.001 (no leading zero)."""
    if p < 0.001:
        return "P<.001"
    s = f"{p:.3f}" if p < 0.01 else f"{p:.2f}"
    if s in ("0.05", "0.00"):
        s = f"{p:.3f}"
    return "P=" + s[1:]


pv = lambda p: pval(p)[2:] if p >= 0.001 else "<.001"
ci = lambda v, nd=4: f"{sg(v[0], nd)} to {sg(v[1], nd)}"


def load(tree):
    J = lambda n, t=tree: json.loads((ROOT / t / n).read_text())
    D = dict(tree=tree, I=J("v15_infer.json"), E=J("v15_estimands.json"), HZ=J("v15_horizons.json"), CLK=J("v15_clock.json"), PW=J("v15_power.json"),
             H3=J("v15_h3.json"), REF=J("v15_ref.json"), HET=J("v15_hetero.json"), REC=J("v15_reconcile.json"),
             DESC=J("v12_descriptives.json")["v1_merged"], DG=J("w8_diagnostics.json")["v1_merged"], S=J("v13_supplement.json"), CK=J("v13_checks.json"),
             SC=J("v13_scope_counts.json"), L=J("v13_model_ladder.json"), H=J("w8_h234_reimpl.json"), BT=J("h4_backtest_results.json"),
             AC=J("h2_clustered_across_anchors.json")["v1_merged"], AN=J("h2_anchor_sensitivity.json")["v1_merged"],
             L_old=J("v13_model_ladder.json", OLD), L_clamp=J("v13_model_ladder.json", CLAMP), L_lag=J("v13_model_ladder.json", LAG),
             R_old=J("w8_reimpl_results.json", OLD), H77=J("w8_h234_reimpl.json", "data/w5_v1merged")["h2_dynamic_p90"])
    return D


def numbers(tree="data/w5_v15"):
    N = paper_numbers.load(tree)
    D = load(tree)
    I, E, HZ, CLK, PW, DESC, DG, S, CK, SC, L, H, BT, AC = (D[k] for k in ("I", "E", "HZ", "CLK", "PW", "DESC", "DG", "S", "CK", "SC", "L", "H", "BT", "AC"))
    X = {}
    v1, v2 = I["h1"]["v1"], I["h1"]["v2"]
    s, g, t = v1["series"], v1["game"], v1["tick"]

    # ------------------------------------------------------------------ sample and scope
    mg, sch = SC["merged"], SC["schedule"]
    assert mg["played"] == int(N["games"]) == sch["espn_post_season_completed"] == sch["in_sample"] and not sch["on_schedule_not_in_sample"]
    import pandas as pd
    ev = pd.read_parquet(ROOT / tree / "events_with_labels.parquet")
    sc_hi = ev[ev["is_scoring"] & ev["is_high_info"]]
    n_three = int((sc_hi["high_info_subtype"] == "three_pointer").sum())
    assert int(ev["is_scoring"].sum()) == int(N["scoring"].replace(",", ""))
    gap = CLK["old_clock"]["gap_to_next_event_s"]
    X.update(sc_trades=c(mg["trades_in_scope"]), sc_markets=str(mg["markets_in_scope"]), sc_unplayed=str(mg["unplayed"]), espn_n=str(sch["espn_post_season_completed"]),
             hi_scoring=c(len(sc_hi)), hi_nonscoring=c(int((~ev["is_scoring"] & ev["is_high_info"]).sum())), three_pct=f"{100 * n_three / len(sc_hi):.0f}",
             clk_gap_med=f"{gap['median']:.0f}", clk_gap_p99=f"{gap['p99']:.0f}",
             geff_g=f"{g['G_eff']:.1f}", geff_s=f"{s['G_eff']:.1f}", geff_g1=f"{g['G_eff_rho1']:.1f}", geff_s1=f"{s['G_eff_rho1']:.1f}",
             ld_train_games=c(L["train"]["games"]), ld_test_games=c(L["test"]["games"]), ld_n=str(len(L["rungs"])), ld_n_ingame=str(len(INGAME)))

    # ------------------------------------------------------------------ H1 under three units
    assert t["ci_flat"][0] > 0 and all(x["ci_wcb"][0] < 0 < x["ci_wcb"][1] and x["p_rad"] > 0.05 for x in (g, s))
    assert v2["tick"]["ci_flat"][0] > 0 and all(v2[l]["ci_wcb"][0] < 0 < v2[l]["ci_wcb"][1] for l in ("game", "series"))
    lo = {r["drop"]: r for r in DG["leave_one_team_out"]["rows"] if r["drop"]}
    order = sorted(lo, key=lambda k: lo[k]["effect"])
    assert order[0] == "sas" and order[-1] == "hou" and lo["sas"]["effect"] < 0 and not DG["leave_one_team_out"]["flips"] and min(r["p_rad"] for r in lo.values()) > 0.05
    X.update(eff4=sg(t["effect"], 4), eff4u=f"{t['effect']:.4f}", mbrier4=f"{I['market_brier']:.4f}", modbrier4=f"{I['market_brier'] + t['effect']:.4f}",
             t_lo4=sg(t["ci_flat"][0], 4), t_hi4=sg(t["ci_flat"][1], 4), g_x=f"{g['width_x_tick']:.1f}", s_x=f"{s['width_x_tick']:.1f}", g_x0=f"{g['width_x_tick']:.0f}", s_x0=f"{s['width_x_tick']:.0f}",
             s_lo4=sg(s["ci_wcb"][0], 4), s_hi4=sg(s["ci_wcb"][1], 4), P_g=pval(g["p_rad"]), P_s=pval(s["p_rad"]),
             deff_s=c(round(s["design_effect"], -2)), neq_s=c(round(s["equivalent_independent_ticks"], -1)),
             wdiff=f"{max(abs(x['p_rad'] - x['p_webb']) for x in (g, s, v2['game'], v2['series'])):.3f}",
             P_sign=pval(DESC["sign_test"]["p"]), p_loto_min=pv(min(r["p_rad"] for r in lo.values())), p_loto_max=pv(max(r["p_rad"] for r in lo.values())),
             loto_sas=sg(lo["sas"]["effect"], 4), loto_hou=sg(lo["hou"]["effect"], 4))

    # ------------------------------------------------------------------ weighting of observations
    tw, est = E["tick_weights"], E["estimands"]
    keys4 = ("v1", "v2", "stern", "stern2")
    cells = [est[w][k] for w in est for k in keys4]
    assert all(x["p_rad"] > 0.05 for x in cells) and all(est["game_clock"][k]["effect"] <= 0 for k in keys4)
    assert est["tick"]["pregame_price_brier"] > est["tick"]["base_rate_brier"] and est["game_equal"]["pregame_price_brier"] < est["game_equal"]["base_rate_brier"]
    assert tw["favourite_lost_share_of_ticks"] > tw["favourite_lost_share_of_games"] + 0.05 and tw["spearman_ticks_vs_pregame_brier"][1] < 0.001
    assert max(max(est[w][k]["effect"] for w in est) - min(est[w][k]["effect"] for w in est) for k in keys4) < min(x["MDE80"] for x in cells)
    assert abs(est["tick"]["v1"]["effect"] - t["effect"]) < 1e-12
    X.update(fav_lost_n=str(tw["favourite_lost_games"]), fav_lost_g=f"{100 * tw['favourite_lost_share_of_games']:.0f}", fav_lost_t=f"{100 * tw['favourite_lost_share_of_ticks']:.0f}",
             ticks_lost=c(tw["mean_ticks_favourite_lost"]), ticks_won=c(tw["mean_ticks_favourite_won"]), rho_ticks=f"{tw['spearman_ticks_vs_pregame_brier'][0]:.2f}",
             pre_tick=f"{est['tick']['pregame_price_brier']:.4f}", base_tick=f"{est['tick']['base_rate_brier']:.4f}",
             pre_game=f"{est['game_equal']['pregame_price_brier']:.4f}", base_game=f"{est['game_equal']['base_rate_brier']:.4f}",
             ge_v1=sg(est["game_equal"]["v1"]["effect"], 4), gc_v1=sg(est["game_clock"]["v1"]["effect"], 4),
             est_p_min=pv(min(x["p_rad"] for x in cells)), est_p_max=pv(max(x["p_rad"] for x in cells)),
             est_mde_min=f"{min(x['MDE80'] for x in cells):.3f}", est_mde_max=f"{max(x['MDE80'] for x in cells):.3f}",
             gc_stale_med=f"{est['game_clock']['stale_s']['median']:.0f}", gc_stale_p90=f"{est['game_clock']['stale_s']['p90']:.0f}",
             elo_fav_g=f"{100 * tw['rating_favourite_won_share_of_games']:.0f}")

    # ------------------------------------------------------------------ minimum detectable effect
    skill = I["base_rate_brier"] - I["market_brier"]
    rung = {r["key"]: r for r in L["rungs"]}
    v2gain = rung["v1"]["brier_test"] - rung["v2"]["brier_test"]
    lo_, hi_ = s["MDE80_range_chi2"]
    vc = PW["dgp"]["variance_components"]
    assert 0.35 <= s["MDE80"] / skill <= 0.45                                   # "about two-fifths of the market's skill"
    assert 5.0 < s["MDE80"] / v2gain and vc["F_p"] > 0.05 and s["SE"] > g["SE"]
    X.update(mde4=f"{s['MDE80']:.4f}", mde3=f"{s['MDE80']:.3f}", mde_lo3=f"{lo_:.3f}", mde_hi3=f"{hi_:.3f}", ratio2=f"{s['effect_over_mde']:.2f}",
             gneed=c(round(s["clusters_for_80"], -1)), g_gneed=c(round(g["clusters_for_80"], -1)), gneed_games=c(round(s["clusters_for_80"] * int(N["games"]) / 15, -1)),
             mde_skill=f"{100 * s['MDE80'] / skill:.0f}", mkt_skill=f"{skill:.3f}", mde_skill_lo=f"{100 * lo_ / skill:.0f}", mde_skill_hi=f"{100 * hi_ / skill:.0f}",
             mde_v2x=f"{s['MDE80'] / v2gain:.1f}", v2gain=f"{v2gain:.4f}", mde_x_half=f"{s['mde_mult'] / stats.t.ppf(.975, 14):.2f}",
             icc_series=f"{vc['icc_game_means']:.2f}", P_icc=pval(vc["F_p"]), mde_g4=f"{g['MDE80']:.4f}")

    # ------------------------------------------------------------------ benchmark ladder
    Ld = I["ladder"]
    verdict = lambda r: "market" if r["tick_ci95"][0] > 0 else ("model" if r["tick_ci95"][1] < 0 else "tie")
    tv = {k: verdict(Ld[k]) for k in Ld}
    assert [k for k in INGAME if tv[k] == "model"] == ["stern", "stern2"] and not [k for k in INGAME if tv[k] == "tie"]
    assert all(Ld[k]["p_rad"] > 0.5 for k in INGAME) and all(Ld[k]["p_rad"] < 0.05 for k in ("elo", "premkt"))
    fitted = [k for k in Ld if Ld[k]["brier_test"] is not None]
    assert min(fitted, key=lambda k: Ld[k]["brier_test"]) == "stern2" and Ld["stern"]["brier_test"] < min(Ld["v1"]["brier_test"], Ld["v2"]["brier_test"])
    assert Ld["gbm"]["brier_test"] > Ld["v1"]["brier_test"] and 0 < Ld["nogame"]["effect"] < Ld["v1"]["effect"]
    assert 0.9 < Ld["elo"]["effect"] / skill < 1.25 and 0.9 < Ld["premkt"]["effect"] / skill < 1.25      # "close to the whole of the market's in-play skill"
    b4 = lambda x: "—" if x is None else f"{x:.4f}"
    adv = lambda LL, k: sg({r["key"]: r for r in LL["rungs"]}[k]["advantage"], 4)
    for LL in (D["L_clamp"], D["L_lag"]):                                       # the sensitivity trees leave every verdict where it is
        rr = {r["key"]: r for r in LL["rungs"]}
        assert all(verdict(rr[k]) == tv[k] for k in INGAME) and all(rr[k]["p_rad"] > 0.5 for k in INGAME)
    old = {r["key"]: r for r in D["L_old"]["rungs"]}                          # the clock repair moved the clock-dependent rows by more than twice a tick-level interval
    assert all(abs(Ld[k]["effect"] - old[k]["advantage"]) > 2 * (Ld[k]["tick_ci95"][1] - Ld[k]["tick_ci95"][0]) for k in ("v2", "stern2"))
    assert abs(Ld["v1"]["effect"] - old["v1"]["advantage"]) < 0.5 * (Ld["v1"]["tick_ci95"][1] - Ld["v1"]["tick_ci95"][0])
    X.update(ld_tick_mkt=str(sum(tv[k] == "market" for k in INGAME)), ld_tick_model=str(sum(tv[k] == "model" for k in INGAME)),
             ld_stern2_adv=sg(Ld["stern2"]["effect"], 4), ld_stern2_tlo=sg(Ld["stern2"]["tick_ci95"][0], 4), ld_stern2_thi=sg(Ld["stern2"]["tick_ci95"][1], 4),
             ld_stern_adv=sg(Ld["stern"]["effect"], 4), ld_v1_adv=sg(Ld["v1"]["effect"], 4), ld_v2_adv=sg(Ld["v2"]["effect"], 4), ld_nogame_adv=sg(Ld["nogame"]["effect"], 4),
             ld_p_min=pv(min(Ld[k]["p_rad"] for k in INGAME)), ld_max_ratio=f"{max(abs(Ld[k]['effect_over_mde']) for k in INGAME):.2f}",
             ld_mde_min=f"{min(Ld[k]['MDE80'] for k in INGAME):.3f}", ld_mde_max=f"{max(Ld[k]['MDE80'] for k in INGAME):.3f}",
             ld_elo_adv=sg(Ld["elo"]["effect"], 4), ld_pre_adv=sg(Ld["premkt"]["effect"], 4), P_elo=pval(Ld["elo"]["p_rad"]), P_pre=pval(Ld["premkt"]["p_rad"]),
             ld_elo_ratio=f"{Ld['elo']['effect_over_mde']:.2f}", ld_pre_ratio=f"{Ld['premkt']['effect_over_mde']:.2f}",
             ld_elo_mde=f"{Ld['elo']['MDE80']:.3f}", ld_pre_mde=f"{Ld['premkt']['MDE80']:.3f}",
             ld_elo_b=b4(Ld["elo"]["brier_playoff"]), ld_pre_b=b4(Ld["premkt"]["brier_playoff"]), ld_base=b4(I["base_rate_brier"]),
             ld_stern_test=b4(Ld["stern"]["brier_test"]), ld_stern2_test=b4(Ld["stern2"]["brier_test"]), ld_v1_test=b4(Ld["v1"]["brier_test"]), ld_v2_test=b4(Ld["v2"]["brier_test"]),
             cl_v2=adv(D["L_clamp"], "v2"), cl_stern2=adv(D["L_clamp"], "stern2"), lag_v1=adv(D["L_lag"], "v1"), lag_stern2=adv(D["L_lag"], "stern2"),
             eff4_old=sg(D["R_old"]["merged_v1model"]["effect"], 4), v2_old=adv(D["L_old"], "v2"), stern2_old=adv(D["L_old"], "stern2"), stern_old=adv(D["L_old"], "stern"))

    # ------------------------------------------------------------------ fixed horizons
    hz, K3 = HZ["horizons"], ("v1", "v2", "stern2")
    brk = [hz[m] for m in ("2160", "1440", "720")]
    dm_b = [o[k]["dm"] for o in brk for k in K3]
    enc_b = [o[k][w] for o in brk for k in K3 for w in ("model_adds_to_market", "market_adds_to_model")]
    h120, h120l, pb = hz["120"], HZ["in_play_price_10s_later"]["120"], HZ["pooled_breaks"]
    assert all(x["p_rad"] > 0.05 for x in dm_b) and all(x["p_rad"] > 0.05 for x in enc_b) and len(enc_b) == 18
    assert h120["v1"]["dm"]["effect"] > 0 and h120["v1"]["dm"]["p_rad"] < 0.05 and h120["v1"]["market_adds_to_model"]["p_rad"] < 0.05
    assert h120["stern2"]["model_adds_to_market"]["p_rad"] < 0.05 < h120l["stern2"]["model_adds_to_market"]["p_rad"]
    X.update(hz_brk_p_min=pv(min(x["p_rad"] for x in dm_b)), hz_brk_p_max=pv(max(x["p_rad"] for x in dm_b)),
             hz_brk_mde_min=f"{min(x['MDE80'] for x in dm_b):.3f}", hz_brk_mde_max=f"{max(x['MDE80'] for x in dm_b):.3f}",
             hz_pool_mde_min=f"{min(pb[k]['dm']['MDE80'] for k in K3):.3f}", hz_pool_mde_max=f"{max(pb[k]['dm']['MDE80'] for k in K3):.3f}",
             hz_brk_enc_p=pv(min(x["p_rad"] for x in enc_b)),
             hz120_v1=sg(h120["v1"]["dm"]["effect"], 4), P_hz120_v1=pval(h120["v1"]["dm"]["p_rad"]),
             hz120_v1_c=f"{h120['v1']['market_adds_to_model']['beta']:.2f}", P_hz120_v1_c=pval(h120["v1"]["market_adds_to_model"]["p_rad"]),
             hz120_s2_b=f"{h120['stern2']['model_adds_to_market']['beta']:.2f}", P_hz120_s2_b=pval(h120["stern2"]["model_adds_to_market"]["p_rad"]),
             hz120l_s2_b=f"{h120l['stern2']['model_adds_to_market']['beta']:.2f}", P_hz120l_s2_b=pval(h120l["stern2"]["model_adds_to_market"]["p_rad"]))

    # ------------------------------------------------------------------ where the difference came from
    fin = {x["date"]: x for x in DESC["per_game"] if x["series"] == "nyk-sas"}
    g4, g5 = fin["2026-06-10"], fin["2026-06-13"]
    top = DESC["top5_by_abs"]
    assert {top[0]["date"], top[1]["date"]} == {"2026-06-10", "2026-06-13"} and DESC["top2_effect_share"] > 1
    assert g4["model_brier"] > g4["market_brier"] > 0.25 and g5["model_brier"] > g5["market_brier"] > 0.25
    m20 = DG["murphy"]["20"]
    assert all(DG["murphy"][b]["market"]["resolution"] > DG["murphy"][b]["model"]["resolution"] and DG["murphy"][b]["market"]["reliability"] < DG["murphy"][b]["model"]["reliability"] for b in ("10", "20", "30", "50"))
    cal = DG["calibration"]["with_ot"]["mae"]
    wr = sorted(round(100 * x) for x in DESC["top2_wrong_same_side"])
    X.update(gpos4=sg(DESC["gross_positive"], 4), gneg4=sg(DESC["gross_negative"], 4), fin4_model=f"{g4['model_brier']:.4f}", fin5_model=f"{g5['model_brier']:.4f}",
             fin4_market=f"{g4['market_brier']:.4f}", fin5_market=f"{g5['market_brier']:.4f}", wrong_lo=str(wr[0]), wrong_hi=str(wr[1]),
             cal_v2r=f"{cal['v2_over_market']:.1f}", v2_rem0=f"{100 * (1 - v2['tick']['effect'] / t['effect']):.0f}")
    assert cal["v1_over_market"] > 2 and 1 < cal["v2_over_market"] < cal["v1_over_market"]

    # ------------------------------------------------------------------ H2, H3 (as specified), H4
    Hq = I["h234"]
    a, b = Hq["h3_half_life_a_meangap"], Hq["h3_half_life_b_meangap"]
    assert a["p_rad"] < 0.05 and b["p_rad"] < 0.05 and S["h3"]["a"]["loto_pmax"] < 0.05 and S["h3"]["b"]["loto_pmax"] < 0.05
    n_sc = int(N["scoring"].replace(",", ""))
    share = lambda k: f"{100 * int(N[k].replace(',', '')) / n_sc:.0f}"
    assert AC["p_median"] > 0.05 and Hq["h2_dynamic_p90"]["p_rad"] > 0.05 and D["H77"]["p_rad"] < 0.05
    long_cells = ("event_5min", "event_10min", "diff_5min", "diff_10min")
    long_hits = [0.5 + Hq[f"h4_{k}_hit"]["effect"] for k in long_cells]
    fee = BT["fee_assumption"]
    assert max(long_hits) < 0.5 and all(Hq[f"h4_{k}_net"]["ci_wcb"][0] + fee < 0 < Hq[f"h4_{k}_net"]["ci_wcb"][1] + fee for k in long_cells)
    hits = [k[3:-4] for k in Hq if k.startswith("h4_") and k.endswith("_hit")]
    assert len(hits) == 8 and not [k for k in hits if Hq[f"h4_{k}_hit"]["effect"] > 0 and Hq[f"h4_{k}_hit"]["p_rad"] < 0.05 and Hq[f"h4_{k}_net"]["ci_wcb"][0] > 0]
    tn, tnn = Hq["h4_event_to_next_event_hit"], Hq["h4_event_to_next_event_net"]
    assert tn["p_rad"] < 0.05 and tnn["ci_wcb"][0] < 0 < tnn["ci_wcb"][1]
    hs = CK["h4_sides"]
    assert hs["event"]["share_against_favourite"] > 0.75 and hs["event"]["mean_price_of_side_backed"] < min(long_hits)
    X.update(h3a_eff=sg(a["effect"], 1), h3b_eff=sg(b["effect"], 1), P_h3a=pval(a["p_rad"]), P_h3b=pval(b["p_rad"]),
             p_h3a_loto=pv(S["h3"]["a"]["loto_pmax"]), p_h3b_loto=pv(S["h3"]["b"]["loto_pmax"]), h3a_share=share("h3a_alln"), h3b_share=share("h3b_alln"),
             h2_draws=str(AC["draws"]), p_h2med=pv(AC["p_median"]), p_h2min=pv(AC["p_min"]), p_h2max=pv(AC["p_max"]),
             P_h2seed=pval(Hq["h2_dynamic_p90"]["p_rad"]), P_h2seed77=pval(D["H77"]["p_rad"]),
             h2_ov=f"{100 * CK['h2_overlap']['share_of_random_anchors_within_60s_after_a_scoring_event']:.0f}",
             tn_hit=f"{0.5 + tn['effect']:.4f}", P_tn=pval(tn["p_rad"]), tn_net=f"{100 * BT['event_triggered_main']['to_next_event']['net_of_fee_0.5pct']['hit_rate']:.0f}%",
             long_n=str(sum(Hq[f"h4_{k}_hit"]["p_rad"] < 0.05 for k in long_cells)),
             h4_ag_e=f"{100 * hs['event']['share_against_favourite']:.0f}", h4_px_e=f"{hs['event']['mean_price_of_side_backed']:.2f}",
             h4_long_lo=f"{min(long_hits):.2f}", h4_long_hi=f"{max(long_hits):.2f}")

    # ------------------------------------------------------------------ the clock repair
    oc = CLK["old_clock"]
    assert abs(CLK["h1_v1_after"] - t["effect"]) < 1e-12 and CLK["pbp"]["all_under_60s_of_a_period"]
    X.update(clk_noclock_ev=c(CLK["pbp"]["events_without_clock"]), clk_noclock_games=str(CLK["pbp"]["games_with_such_events"]),
             clk_noclock_pct=f"{100 * oc['share_last_event_without_clock']:.1f}", clk_low60=f"{100 * oc['share_below_next_event_by_more_than']['60']:.0f}",
             clk_ht_share=f"{100 * oc['halftime']['share_of_ticks']:.1f}", clk_ht_med=c(oc["halftime"]["old_clock_median"]),
             clk_moved60=f"{100 * oc['share_changed_by_more_than_60s']:.0f}")
    N.update(X)
    for mod in (_power, _h3, _ref, _hetero, _reconcile):
        N.update(mod(N, D))
    return N, D


# ====================================================================================================== simulation
DESIGNS = [("signflip", "Conditional sign-flip (the check in the previous version)"), ("i_series_plus_game", "Series and game components, games resampled"),
           ("ii_games_independent", "Games independent"), ("iii_skewed_heavy_tailed", "Skewed, heavy-tailed stress case"),
           ("iii_neg_mirror", "The same, effect on the short-tailed side"), ("iv_series_effect_calibrated", "Series component calibrated to the observed standard error")]


def _power(N, D):
    PW = D["PW"]; V = PW["dgp"]["variants"]; hist = PW["historical"]
    size = {k: v["rows"][0]["power"] for k, v in V.items()}
    assert all(r["label"] == "null" for r in (v["rows"][0] for v in V.values()))
    free = ["i_series_plus_game", "ii_games_independent", "iv_series_effect_calibrated"]           # designs without the sign-flip assumption or a deliberate stress
    stress = ["iii_skewed_heavy_tailed", "iii_neg_mirror"]
    own = {k: V[k]["power_at_own_mde"] for k in V}
    assert all(0.04 < size[k] < 0.06 for k in free) and 0.06 < max(size[k] for k in stress) < 0.08
    assert all(0.70 < own[k] < 0.80 for k in free) and 0.70 < min(own.values()) and max(own.values()) < 0.83
    hc = {r["effect_over_median_mde"]: r for r in hist["power_curve"]}
    assert abs(hist["size"]["rejection_rate_H0_pooled"] - 0.05) < 0.01 and 0.72 < hc[1.0]["power"] < 0.80
    gl = PW["game_level_size"]
    assert gl["iv_series_effect_calibrated"]["size"] > 0.10 and abs(gl["ii_games_independent"]["size"] - 0.05) < 0.01
    sf = {r["label"]: r for r in PW["signflip"]["rows"]}
    pc = lambda x, nd=1: f"{100 * x:.{nd}f}"
    return dict(pw_n_designs=str(len(free) + 1), hist_n_post=str(hist["counts"]["postseasons"]), hist_series=str(hist["counts"]["series"]), hist_games=str(hist["counts"]["games"]),
                pw_size_lo=pc(min(size[k] for k in free)), pw_size_hi=pc(max(size[k] for k in free)), pw_size_stress=pc(max(size[k] for k in stress)),
                pw_own_lo=pc(min(own[k] for k in free), 0), pw_own_hi=pc(max(own[k] for k in free), 0),
                pw_own_stress_lo=pc(min(own[k] for k in stress), 0), pw_own_stress_hi=pc(max(own[k] for k in stress), 0),
                pw_sf_size=pc(sf["null"]["power"]), pw_sf_mde=pc(sf["mde80"]["power"], 0),
                hist_size=pc(hist["size"]["rejection_rate_H0_pooled"]), hist_pw_mde=pc(hc[1.0]["power"], 0), hist_delta=f"{hist['delta_hist']:.4f}",
                hist_rej0=str(hist["per_postseason_summary"]["rejects_zero"]), hist_short=str(hist["counts"]["series_short_of_four_wins_in_record"]),
                gl_size_cal=pc(gl["iv_series_effect_calibrated"]["size"], 0), gl_size_i=pc(gl["i_series_plus_game"]["size"]), gl_size_ind=pc(gl["ii_games_independent"]["size"]),
                reps=c(PW["design"]["reps"]) if isinstance(PW.get("design"), dict) and "reps" in PW["design"] else "10,000")


def power_series(PW, SUP=None):
    """Points for the power figure: the conditional sign-flip design and the design calibrated to the observed standard error."""
    keep = lambda rows: [r for r in rows if r["label"] != "mde80_sim"]
    return {"series": [("signflip", "simulated, conditional sign-flip design", "#2a78d6", "o"),
                       ("cal", "simulated, series and game components (no sign symmetry)", "#eb6834", "s")],
            "rows": {"signflip": keep(PW["signflip"]["rows"]), "cal": keep(PW["dgp"]["variants"]["iv_series_effect_calibrated"]["rows"])}}


# ====================================================================================================== H3 robustness
def _h3(N, D):
    H3 = D["H3"]; C, J, RM, NM, PG = H3["contrasts"], H3["jump_control"], H3["rmst"], H3["normalised"], H3["paths"]["groups"]
    I = D["I"]["h234"]
    for d, k in (("a", "h3_half_life_a_meangap"), ("b", "h3_half_life_b_meangap")):                     # the contrast as specified is the one already in Table 5
        assert abs(C[d]["hi_vs_other"]["effect"] - I[k]["effect"]) < 1e-9
        assert C[d]["hi_vs_other_fg"]["p_rad"] < 0.05 and C[d]["three_vs_two"]["p_rad"] < 0.05         # not produced by free throws
    ex = [J[d][s_]["exante"] for d in ("a", "b") for s_ in ("all", "field_goals")]
    assert all(x["p_rad"] < 0.05 and x["beta"] < 0 for x in ex)                                          # survives the model-implied size of the event
    ra, rb = RM["a"]["hi_vs_other_fg"], RM["b"]["hi_vs_other_fg"]
    assert all(RM["a"][k]["p_rad"] > 0.05 for k in ("hi_vs_other", "hi_vs_other_fg", "three_vs_two")) and rb["p_rad"] < 0.05     # definition A does not survive censoring; B does
    df = NM["diff_three_minus_two"]; hl = NM["aggregate_half_life_s"]
    assert df["5"]["excludes_zero"] and df["5"]["diff"] < 0 and not any(df[k]["excludes_zero"] for k in ("10", "20", "30", "60")) and not hl["diff_excludes_zero"]
    sh = lambda g, k: f"{abs(round(100 * PG[g]['share_of_120s_move'][k])):.0f}" if abs(PG[g]['share_of_120s_move'][k]) < 0.005 else f"{100 * PG[g]['share_of_120s_move'][k]:.0f}"
    assert abs(PG["three"]["share_of_120s_move"]["0"]) < 0.05 and abs(PG["two"]["share_of_120s_move"]["0"]) < 0.05 and PG["free_throw"]["share_of_120s_move"]["0"] > 0.5
    mv = NM["move_at_120s_cents"]
    return dict(h3_ft_share=f"{100 * H3['groups']['free_throws_in_other']:.0f}",
                h3a_fg=sg(C["a"]["hi_vs_other_fg"]["effect"], 1), P_h3a_fg=pval(C["a"]["hi_vs_other_fg"]["p_rad"]),
                h3b_fg=sg(C["b"]["hi_vs_other_fg"]["effect"], 1), P_h3b_fg=pval(C["b"]["hi_vs_other_fg"]["p_rad"]),
                h3_jump_lo=f"{100 * min(x['share_of_uncontrolled_retained'] for x in ex):.0f}", h3_jump_hi=f"{100 * max(x['share_of_uncontrolled_retained'] for x in ex):.0f}",
                h3a_rmst=sg(ra["effect"], 1), P_h3a_rmst=pval(ra["p_rad"]), h3b_rmst=sg(rb["effect"], 1), P_h3b_rmst=pval(rb["p_rad"]),
                agg_hl3=f"{hl['three']:.0f}", agg_hl2=f"{hl['two']:.0f}", path5=sg(df["5"]["diff"], 2), path5_lo=sg(df["5"]["ci95"][0], 2), path5_hi=sg(df["5"]["ci95"][1], 2),
                mv3=f"{mv['three']:.1f}", mv2=f"{mv['two']:.1f}", n_fg3=c(NM["n"]["three"]), n_fg2=c(NM["n"]["two"]),
                al_fg3_0=sh("three", "0"), al_fg2_0=sh("two", "0"), al_fg3_10=sh("three", "10"), al_fg2_10=sh("two", "10"), al_ft_0=sh("free_throw", "0"))


def path_series(H3):
    NM = H3["normalised"]
    return {"tau": NM["tau_s"], "n": {"fg3": NM["n"]["three"], "fg2": NM["n"]["two"]}, "path": {"fg3": NM["R"]["three"], "fg2": NM["R"]["two"]},
            "lo": {"fg3": NM["band"]["three"][0], "fg2": NM["band"]["two"][0]}, "hi": {"fg3": NM["band"]["three"][1], "fg2": NM["band"]["two"][1]}}


# ====================================================================================================== closed-form model as the reference
def _ref(N, D):
    R = D["REF"]["reference"]; v1, s2 = R["v1"], R["stern2"]; LG = D["REF"]["h4_model_lagged_5s"]
    assert abs(v1["h1"]["advantage"] - D["I"]["h1"]["v1"]["tick"]["effect"]) < 1e-9 and abs(v1["h2"]["frac_reject"] - D["AC"]["frac_reject"]) < 1e-9
    assert v1["h4"]["n_criterion_met"] == 0 and LG["v1"]["n_criterion_met"] == 0                          # as specified, H4 fails in all 8
    assert s2["h2"]["frac_reject"] < 0.5 * v1["h2"]["frac_reject"] and s2["h2"]["p_median"] > 0.05
    a = s2["h3"]["a"]["mean_gap"]
    assert a["p_rad"] < 0.05 and a["effect"] < 0
    cells = s2["h4"]["cells"]; met = [k for k, x in cells.items() if x["criterion_met"]]
    assert len(cells) == 8 and len(met) == s2["h4"]["n_criterion_met"] >= 4 and min(x["hit_rate"] for x in cells.values()) > 0.5
    assert 0 < LG["stern2"]["n_criterion_met"] < len(met)
    pn = [cells[k]["net_avg_pnl"]["effect"] for k in met]
    return dict(ref_h2_rej=f"{100 * s2['h2']['frac_reject']:.0f}", P_ref_h2=pval(s2["h2"]["p_median"]), ref_h3a=sg(a["effect"], 1), P_ref_h3a=pval(a["p_rad"]),
                ref_h4_lo=f"{min(x['hit_rate'] for x in cells.values()):.2f}", ref_h4_hi=f"{max(x['hit_rate'] for x in cells.values()):.2f}", ref_h4_met=str(len(met)),
                ref_h4_pnl_lo=f"{min(pn):.3f}", ref_h4_pnl_hi=f"{max(pn):.3f}", ref_h4_met_lag=str(LG["stern2"]["n_criterion_met"]))


# ====================================================================================================== heterogeneity, lineage
def _hetero(N, D):
    HET = D["HET"]; G, C, L = HET["groups"], HET["contrasts"], HET["lineage"]
    cen, st, rec = L["v2_census"], L["steps"], L["reconciliation"]
    assert [x["games_total"] for x in st] == [54, 77, 85] and rec["restored_games"] == 31 == st[1]["entered"]["games"] + st[2]["entered"]["games"]
    assert rec["games_without_any_v2_trade"] + rec["games_with_v2_trades_but_no_inplay_tick"] == rec["restored_games"] and rec["all_31_are_first_round"]
    con, o, r = C["restored31_minus_original54"], G["entry"]["original 54"], G["entry"]["restored 31"]
    assert con["tick"]["p_rad"] < 0.05 < con["game_equal"]["p_rad"] and abs(con["tick"]["effect"]) > D["I"]["h1"]["v1"]["series"]["MDE80"]
    assert abs(con["market_brier_gap"]) > 3 * abs(con["model_brier_gap"]) and con["market_brier_gap"] > 0             # the market was worse there; the model was about the same
    sep = (C["within_v2_first_round_minus_later"], C["within_first_round_v1_minus_v2"])
    liq = (C["liq_ticks_high_minus_low"], C["liq_usd_high_minus_low"])
    assert all(x["tick"]["p_rad"] > 0.05 for x in sep + liq)
    Ro = D["R_old"]; o1, m1 = Ro["original_v1model"], Ro["merged_v1model"]
    R77 = json.loads((ROOT / "data/w5_v1merged/w8_reimpl_results.json").read_text())["merged_v1model"]
    moved = (o1["effect"] - m1["effect"]) / m1["tick"]["width"]
    assert o1["tick"]["ci"][0] > 0 and m1["tick"]["ci"][0] > 0 and moved > 10
    return dict(lin_census=str(cen["matched_to_a_played_game"]), lin_first=str(st[0]["games_total"]), lin_mid=str(st[1]["games_total"]),
                lin_none=str(rec["games_without_any_v2_trade"]), lin_thin=str(rec["games_with_v2_trades_but_no_inplay_tick"]), add_games=str(rec["restored_games"]),
                lin_step2=str(st[1]["entered"]["games"]), lin_step3=str(st[2]["entered"]["games"]),
                orig_eff=f"{o1['effect']:.4f}", orig_lo=f"{o1['tick']['ci'][0]:.4f}", orig_hi=f"{o1['tick']['ci'][1]:.4f}", eff77=f"{R77['effect']:.4f}",
                eff4_old_u=f"{m1['effect']:.4f}", moved_x=f"{moved:.0f}",
                het_rest=sg(r["tick"]["effect"], 4), het_orig=sg(o["tick"]["effect"], 4), het_con=sg(con["tick"]["effect"], 4),
                het_con_lo=sg(con["tick"]["ci_wcb"][0], 4), het_con_hi=sg(con["tick"]["ci_wcb"][1], 4), P_het=pval(con["tick"]["p_rad"]), P_het_ge=pval(con["game_equal"]["p_rad"]),
                het_mk_rest=f"{r['market_brier']:.4f}", het_mk_orig=f"{o['market_brier']:.4f}", het_md_rest=f"{r['model_brier']:.4f}", het_md_orig=f"{o['model_brier']:.4f}",
                P_het_round=pval(sep[0]["tick"]["p_rad"]), P_het_gen=pval(sep[1]["tick"]["p_rad"]), P_het_liq=pval(min(x["tick"]["p_rad"] for x in liq)), P_het_liq_bare=pv(min(x["tick"]["p_rad"] for x in liq)),
                het_n_con=str(len(C)))


# ====================================================================================================== completeness of the trade record
def _reconcile(N, D):
    import pandas as pd
    REC = D["REC"]; vs = REC["volume"]["summary"]; ins, pre = vs["opened_inside_scanned_period"], vs["opened_before_scan_start"]
    assert vs["all_condition_ids_match"] and ins["within_1pct"] == ins["markets"] and ins["markets"] + pre["markets"] == int(N["games"])
    assert REC["endpoint_crosscheck"]["identical"] and pre["spearman_days_open_before_scan_vs_shortfall_share"] > 0.5
    worst = max(abs(1 - ins["ratio_contracts"]["min"]), abs(1 - ins["ratio_contracts"]["max"]))
    assert worst < 0.002
    # ticks left in the sample after a game's End Game event (late-stamped events keep the join "in play")
    T = ROOT / D["tree"]
    pbp = pd.read_parquet(T / "playoff_pbp.parquet", columns=["game_id", "wallclock_utc", "event_type_text"])
    end = pbp[pbp["event_type_text"] == "End Game"].assign(ts=lambda d: pd.to_datetime(d["wallclock_utc"]).astype("datetime64[s, UTC]").astype("int64")).groupby("game_id")["ts"].min()
    ip = pd.read_parquet(T / "inplay_subset.parquet", columns=["game_id", "timestamp", "market_p", "model_p", "home_wins_final"])
    late = ip["timestamp"] > ip["game_id"].map(end)
    y = ip["home_wins_final"].to_numpy(float); a = (ip["model_p"] - y) ** 2 - (ip["market_p"] - y) ** 2
    assert ip.loc[late, "game_id"].nunique() <= 1 and abs(a[~late].mean() - a.mean()) < 5e-6
    return dict(rec_in_n=str(ins["markets"]), rec_in_tol=f"{100 * worst:.1f}%" if worst >= 0.0005 else "0.1%", rec_pre_n=str(pre["markets"]),
                rec_pre_max=f"{100 * (1 - pre['ratio_contracts']['min']):.1f}", leak_ticks=str(int(late.sum())),
                mde_mult=f"{D['I']['h1']['v1']['series']['mde_mult']:.3f}", rej_ratio=f"{stats.t.ppf(.975, 14) / D['I']['h1']['v1']['series']['mde_mult']:.2f}")
