# -*- coding: utf-8 -*-
"""Every sample-dependent figure the manuscript prose uses, formatted as it is printed.

load(tree) reads the result files of one sample tree (data/w5_v1merged = 77 games,
data/w5_v1full = 85 games) and returns {key: string}. The manuscript text refers to
these keys, so a new sample changes the paper by re-running, not by re-typing.
"""
import json
from pathlib import Path
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
M = "−"
WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
         "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty"]
TENS = {20: "twenty", 30: "thirty", 40: "forty", 50: "fifty", 60: "sixty", 70: "seventy", 80: "eighty", 90: "ninety"}


def word(n):
    n = int(round(n))
    if n <= 20: return WORDS[n]
    if n < 100:
        t, u = divmod(n, 10)
        return TENS[t * 10] + ("-" + WORDS[u] if u else "")
    return f"{n:,}"


def sg(x, nd): return ("+" if x >= 0 else M) + f"{abs(x):.{nd}f}"
def c(n): return f"{int(round(n)):,}"


def power(ratio, G):
    nu = G - 1; tc = stats.t.ppf(.975, nu); mult = tc + stats.t.ppf(.8, nu); ncp = ratio * mult
    return (1 - stats.t.cdf(tc - ncp, nu), 1 - stats.nct.cdf(tc, nu, ncp) + stats.nct.cdf(-tc, nu, ncp), G / ratio ** 2)


def load(tree):
    T = ROOT / tree
    J = lambda n: json.loads((T / n).read_text())
    R, H, BT, DG = J("w8_reimpl_results.json"), J("w8_h234_reimpl.json"), J("h4_backtest_results.json"), J("w8_diagnostics.json")["v1_merged"]
    D, H3R, H2R = J("v12_descriptives.json")["v1_merged"], J("h3_reaction_results.json"), J("h2_disequilibrium_results.json")
    AN, AC = J("h2_anchor_sensitivity.json")["v1_merged"], J("h2_clustered_across_anchors.json")["v1_merged"]
    m1, m2, o1 = R["merged_v1model"], R["merged_v2model"], R["original_v1model"]
    N = {}
    # ---------------- sample
    cn = D["counts"]
    N.update(ticks=c(D["ticks"]), games=str(D["games"]), Games=word(D["games"]).capitalize(),
             mticks=c(cn["market_ticks"]), inplay_pct=f"{100 * cn['inplay_share']:.1f}",
             tpg_min=c(D["ticks_per_game"]["min"]), tpg_med=c(D["ticks_per_game"]["median"]), tpg_max=c(D["ticks_per_game"]["max"]),
             geff_g=f"{m1['game']['G_eff']:.2f}", geff_s=f"{m1['series']['G_eff']:.2f}", geff_s1=f"{m1['series']['G_eff']:.1f}",
             trades=c(cn["trades_merged_total"]), markets=str(cn["markets_with_trades"]), unplayed=str(cn["markets_unplayed_with_trades"]),
             trg_min=c(cn["trades_per_played_game"]["min"]), trg_med=c(cn["trades_per_played_game"]["median"]),
             trg_max=c(cn["trades_per_played_game"]["max"]),
             pbp=c(cn["pbp_events"]), labelled=c(cn["labelled_events"]), scoring=c(cn["scoring_events"]),
             nonscoring=c(cn["non_scoring_labelled"]), hi=c(cn["high_info"]), threes=c(cn["high_info_subtypes"]["three_pointer"]),
             three_pct=f"{100 * cn['high_info_subtypes']['three_pointer'] / cn['high_info']:.0f}",
             q4_ot=f"{100 * cn['q4_ot_share']:.2f}", no_v2=str(cn["games_without_v2_trades"]), No_v2=word(cn["games_without_v2_trades"]).capitalize())
    # ---------------- H1
    s, g = m1["series"], m1["game"]
    pw_s, nct_s, gn_s = power(s["effect_over_mde"], 15); pw_g, _, gn_g = power(g["effect_over_mde"], g["G"])
    nu_alt = s["G_eff"] - 1; mult14 = stats.t.ppf(.975, 14) + stats.t.ppf(.8, 14); mult_alt = stats.t.ppf(.975, nu_alt) + stats.t.ppf(.8, nu_alt)
    moved = o1["effect"] - m1["effect"]
    N.update(eff6=sg(m1["effect"], 6), eff4=sg(m1["effect"], 4), eff3=sg(m1["effect"], 3), eff4u=f"{m1['effect']:.4f}",
             mbrier6=f"{D['market_brier']:.6f}", modbrier6=f"{D['model_brier_v1']:.6f}",
             t_lo5=sg(m1["tick"]["ci"][0], 5), t_hi5=sg(m1["tick"]["ci"][1], 5), t_lo4=sg(m1["tick"]["ci"][0], 4), t_hi4=sg(m1["tick"]["ci"][1], 4),
             t_w4=f"{m1['tick']['width']:.4f}",
             g_lo5=sg(g["ci"][0], 5), g_hi5=sg(g["ci"][1], 5), g_x=f"{g['width_x_tick']:.1f}",
             g_prad=f"{g['p_rademacher']:.4f}", g_pwebb=f"{g['p_webb']:.4f}",
             g_p_text=(f"{g['p_rademacher']:.4f} under both weight schemes" if f"{g['p_rademacher']:.4f}" == f"{g['p_webb']:.4f}"
                       else f"{g['p_rademacher']:.4f} / {g['p_webb']:.4f}"),
             g_x0=f"{g['width_x_tick']:.0f}", s_x0=f"{s['width_x_tick']:.0f}",
             s_lo5=sg(s["ci"][0], 5), s_hi5=sg(s["ci"][1], 5), s_x=f"{s['width_x_tick']:.1f}", s_x_word=word(s["width_x_tick"]),
             s_prad=f"{s['p_rademacher']:.4f}", s_pwebb=f"{s['p_webb']:.4f}", s_p2=f"{s['p_rademacher']:.2f}",
             wdiff=f"{abs(s['p_rademacher'] - s['p_webb']):.3f}",
             mde4=f"{s['MDE80']:.4f}", mde3=f"{s['MDE80']:.3f}", ratio2=f"{s['effect_over_mde']:.2f}", ratio3=f"{s['effect_over_mde']:.3f}",
             inv_ratio=f"{1 / s['effect_over_mde']:.1f}", ratio_lo2=f"{m1['effect'] / (mult_alt * s['SE']):.2f}",
             nu_alt=f"{nu_alt:.2f}", mult_alt=f"{mult_alt:.3f}", mult_factor=f"{mult_alt / mult14:.3f}",
             mde_alt=f"{mult_alt * s['SE']:.4f}", ratio_alt3=f"{m1['effect'] / (mult_alt * s['SE']):.3f}",
             pow0=f"{100 * pw_s:.0f}", pow1=f"{100 * pw_s:.1f}", nct1=f"{100 * nct_s:.1f}",
             gneed=c(round(gn_s, -1)), gneed_exact=c(gn_s), seasons=word(gn_s / 15),
             g_pow0=f"{100 * pw_g:.0f}", g_gneed=c(round(gn_g, -1)), g_ratio2=f"{g['effect_over_mde']:.2f}",
             cut_pct=f"{100 * moved / o1['effect']:.0f}", moved4=f"{moved:.4f}", moved_x=word(moved / m1["tick"]["width"]))
    # ---------------- v2
    s2, g2 = m2["series"], m2["game"]
    N.update(v2_eff6=sg(m2["effect"], 6), v2_lo5=sg(m2["tick"]["ci"][0], 5), v2_hi5=sg(m2["tick"]["ci"][1], 5),
             v2_ret=f"{100 * m2['effect'] / m1['effect']:.1f}", v2_rem=f"{100 * (1 - m2['effect'] / m1['effect']):.1f}",
             v2_rem_word=("half" if 45 <= 100 * (1 - m2['effect'] / m1['effect']) <= 55
                          else f"{100 * (1 - m2['effect'] / m1['effect']):.0f} per cent"),
             v2_gp=f"{g2['p_rademacher']:.4f} / {g2['p_webb']:.4f}", v2_sp=f"{s2['p_rademacher']:.4f} / {s2['p_webb']:.4f}",
             v2_ratio2=f"{s2['effect_over_mde']:.2f}", v2_gneed=c(power(s2["effect_over_mde"], 15)[2]))
    # ---------------- weighting, concentration
    ge, ge2, st = D["game_equal_v1"], D["game_equal_v2"], D["sign_test"]
    ser = {r["series"]: r for r in D["series_table"]}; top = D["top5_by_abs"]; cum = D["cum_share_by_abs_contribution_top5"]
    ad = D["added_games"]
    N.update(ge_mean=sg(ge["mean"], 6), ge_n=str(ge["n"]), ge_t=f"{ge['t']:.3f}", ge_p=f"{ge['p']:.4f}", ge2_p=f"{ge2['p']:.4f}",
             ge_red=f"{100 * (1 - ge['mean'] / m1['effect']):.0f}",
             sign_k=str(st["ahead"]), sign_n=str(st["n"]), sign_p=f"{st['p']:.4f}",
             r_margin=sg(D["ticks_vs_margin_spearman"], 3), r_pear=sg(D["ticks_vs_adv_pearson"], 3), r_spear=sg(D["ticks_vs_adv_spearman"], 3),
             gpos=sg(D["gross_positive"], 5), npos=str(D["n_games_positive"]), gneg=sg(D["gross_negative"], 5), nneg=str(D["n_games_negative"]),
             net_share=f"{100 * (1 - D['neg_over_pos']):.1f}",
             fin_contrib=sg(ser["nyk-sas"]["contrib"], 6), fin_share=f"{100 * ser['nyk-sas']['share']:.1f}",
             fin_games=str(ser["nyk-sas"]["games"]), fin_ticks=c(ser["nyk-sas"]["ticks"]),
             cum1=f"{100 * cum[0]:.1f}", cum2=f"{100 * cum[1]:.1f}", cum3=f"{100 * cum[2]:.1f}", third_contrib=sg(top[2]["contrib"], 6),
             top2_w=f"{100 * D['top2_tick_share']:.2f}", top2_e=f"{100 * D['top2_effect_share']:.1f}",
             add_games=str(ad["games"]), add_ticks=c(ad["ticks"]), add_model=f"{ad['model_brier']:.4f}", add_market=f"{ad['market_brier']:.4f}",
             add_adv=sg(ad["adv"], 4),
             dm_games=word(ser["den-min"]["games"]), dm_ticks=c(ser["den-min"]["ticks"]), dm_contrib=sg(ser["den-min"]["contrib"], 6),
             dm_share=sg(100 * ser["den-min"]["share"], 1), hl_contrib=sg(ser["hou-lal"]["contrib"], 6), hl_share=sg(100 * ser["hou-lal"]["share"], 1))
    # ---------------- Murphy, calibration, leave-one-team-out
    def share(b):
        m = DG["murphy"][b]; dres = m["market"]["resolution"] - m["model"]["resolution"]; drel = m["model"]["reliability"] - m["market"]["reliability"]
        return 100 * dres / (dres + drel)
    sh = {b: share(b) for b in ("10", "20", "30", "50")}; m20 = DG["murphy"]["20"]
    cal, cal0 = DG["calibration"]["with_ot"], DG["calibration"]["without_ot"]
    bk = next(b for b in cal["buckets"] if b["lo"] == -5 and b["hi"] == 0)
    e_v2, e_mk = abs(bk["model_v2"] - bk["base_rate"]), abs(bk["market"] - bk["base_rate"])
    lo = {r["drop"]: r for r in DG["leave_one_team_out"]["rows"] if r["drop"]}
    ps = [r["p_rad"] for r in lo.values()]
    N.update(mu_res_m=f"{m20['market']['resolution']:.5f}", mu_res_v=f"{m20['model']['resolution']:.5f}",
             mu_rel_m=f"{m20['market']['reliability']:.5f}", mu_rel_v=f"{m20['model']['reliability']:.5f}",
             mu_unc=f"{m20['market']['uncertainty']:.5f}",
             sh10=f"{sh['10']:.1f}", sh20=f"{sh['20']:.1f}", sh30=f"{sh['30']:.1f}", sh50=f"{sh['50']:.1f}",
             sh10i=f"{sh['10']:.0f}", sh20i=f"{sh['20']:.0f}", sh30i=f"{sh['30']:.0f}", sh50i=f"{sh['50']:.0f}",
             sh_min=f"{min(sh.values()):.0f}", sh_max=f"{max(sh.values()):.0f}",
             cal_v1=f"{cal['mae']['model_v1']:.4f}", cal_mk=f"{cal['mae']['market']:.4f}", cal_v2=f"{cal['mae']['model_v2']:.4f}",
             cal_ratio=f"{cal['mae']['v1_over_market']:.2f}",
             cal_ratio_o=f"{J('w8_diagnostics.json')['original']['calibration']['with_ot']['mae']['v1_over_market']:.2f}", cal_v2r=f"{cal['mae']['v2_over_market']:.2f}",
             cal0=f"{cal0['mae']['model_v1']:.4f} / {cal0['mae']['market']:.4f} / {cal0['mae']['model_v2']:.4f}",
             bk_v2=f"{e_v2:.4f}", bk_mk=f"{e_mk:.4f}", bk_ratio=f"{e_v2 / e_mk:.1f}",
             loto_pmin=f"{min(ps):.2f}", loto_pmax=f"{max(ps):.2f}", loto_flips=str(len(DG["leave_one_team_out"]["flips"])),
             loto_sas=sg(lo["sas"]["effect"], 4), loto_nyk=sg(lo["nyk"]["effect"], 4), loto_den=sg(lo["den"]["effect"], 4), loto_min=sg(lo["min"]["effect"], 4),
             loto_den_p=f"{lo['den']['p_rad']:.2f}", loto_min_p=f"{lo['min']['p_rad']:.2f}")
    # ---------------- H2
    seed, f05, f10 = H["h2_dynamic_p90"], H["h2_fixed_0.05"], H["h2_fixed_0.10"]
    widths = [(H[k]["ci95"][1] - H[k]["ci95"][0]) / (H2R[j]["diff_ci95"][1] - H2R[j]["diff_ci95"][0])
              for k, j in (("h2_dynamic_p90", "eps_dynamic"), ("h2_fixed_0.05", "eps_fixed_05"), ("h2_fixed_0.10", "eps_fixed_10"))]
    N.update(eps=f"{BT['eps_dynamic']:.4f}", h2_post=c(H2R["eps_dynamic"]["n_post_event_windows"]), h2_rand=c(H2R["eps_dynamic"]["n_random_windows"]),
             h2_geff=f"{seed['G_eff']:.2f}", h2_mean3=sg(AN["mean"], 3), h2_mean4=sg(AN["mean"], 4), h2_sd=f"{AN['sd']:.4f}",
             h2_min=sg(AN["min"], 4), h2_max=sg(AN["max"], 4),
             h2_pmed=f"{AC['p_median']:.2f}", h2_pmin=f"{AC['p_min']:.4f}", h2_pmin3=f"{AC['p_min']:.3f}", h2_pmax=f"{AC['p_max']:.2f}",
             h2_rej=f"{100 * AC['frac_reject']:.0f}", h2_norej=f"{100 * (1 - AC['frac_reject']):.0f}", h2_ratio=f"{AC['ratio_median']:.2f}",
             h2_seed_eff=sg(seed["effect"], 4), h2_seed_p=f"{seed['p_rad']:.3f}", h2_above=f"{100 * AN['frac_draws_above_seed123']:.1f}",
             h2_05_eff=sg(f05["effect"], 4), h2_05_p=f"{f05['p_rad']:.4f} / {f05['p_webb']:.4f}",
             h2_10_eff=sg(f10["effect"], 4), h2_10_p=f"{f10['p_rad']:.4f} / {f10['p_webb']:.4f}", h2_10_ratio=f"{f10['effect_over_mde']:.2f}",
             h2_w_lo=f"{min(widths):.1f}", h2_w_hi=f"{max(widths):.1f}", h2_geff0=f"{seed['G_eff']:.0f}")
    # ---------------- H3
    a, b = H["h3_half_life_a_meangap"], H["h3_half_life_b_meangap"]
    al, ah, bl, bh = H3R["all_scoring"]["half_life_a"], H3R["high_info"]["half_life_a"], H3R["all_scoring"]["half_life_b"], H3R["high_info"]["half_life_b"]
    N.update(h3a_all=f"{al['median']:.0f}", h3a_alln=c(al["n"]), h3a_hi=f"{ah['median']:.0f}", h3a_hin=c(ah["n"]), h3a_gap=f"{al['median'] - ah['median']:.0f}",
             h3b_all=f"{bl['median']:.0f}", h3b_alln=c(bl["n"]), h3b_hi=f"{bh['median']:.0f}", h3b_hin=c(bh["n"]), h3b_gap=f"{bl['median'] - bh['median']:.0f}",
             h3a_eff=sg(a["effect"], 1), h3a_se=f"{a['SE']:.2f}", h3a_prad=f"{a['p_rad']:.4f}", h3a_pwebb=f"{a['p_webb']:.4f}",
             h3b_eff=sg(b["effect"], 1), h3b_se=f"{b['SE']:.2f}", h3b_prad=f"{b['p_rad']:.4f}", h3b_pwebb=f"{b['p_webb']:.4f}",
             h3a_geff=f"{a['G_eff']:.2f}", h3b_geff=f"{b['G_eff']:.2f}", h3a_ratio=f"{abs(a['effect_over_mde']):.2f}", h3b_ratio=f"{abs(b['effect_over_mde']):.2f}",
             h3a_pow=f"{100 * power(abs(a['effect_over_mde']), 15)[0]:.0f}", h3b_pow=f"{100 * power(abs(b['effect_over_mde']), 15)[0]:.0f}",
             geff_gap=f"{abs(a['G_eff'] - s['G_eff']):.2f}",
             os_all=f"{H3R['all_scoring']['max_overshoot']['median']:.3f}", os_hi=f"{H3R['high_info']['max_overshoot']['median']:.3f}")
    # ---------------- H4
    ev, df = BT["event_triggered_main"], BT["diff_triggered_robustness"]
    tn, tnn = H["h4_event_to_next_event_hit"], H["h4_event_to_next_event_net"]
    hits = {k: H[k] for k in H if k.startswith("h4_") and k.endswith("_hit")}
    long_p = [hits[k]["p_rad"] for k in ("h4_event_5min_hit", "h4_event_10min_hit", "h4_diff_5min_hit", "h4_diff_10min_hit") if hits[k]["p_rad"] < 0.05]
    indist = [100 * v["MDE80"] for v in hits.values() if v["p_rad"] >= 0.05]
    N.update(h4e_n=c(ev["1min"]["n_trades"]), h4e_geff=f"{tn['G_eff']:.2f}", h4d_n=c(df["1min"]["n_trades"]), h4d_geff=f"{H['h4_diff_1min_hit']['G_eff']:.2f}",
             tn_hit=f"{ev['to_next_event']['hit_rate']:.4f}", tn_t=f"{tn['effect'] / tn['SE']:.2f}", tn_prad=f"{tn['p_rad']:.4f}", tn_pwebb=f"{tn['p_webb']:.4f}",
             tn_net=f"{ev['to_next_event']['net_of_fee_0.5pct']['hit_rate']:.4f}", tn_netci=f"[{sg(tnn['ci95'][0], 4)}, {sg(tnn['ci95'][1], 4)}]",
             long_n=word(len(long_p)), long_pmin=f"{min(long_p):.4f}" if long_p else "n/a", long_pmax=f"{max(long_p):.4f}" if long_p else "n/a",
             ind_n=word(len(indist)), ind_lo=f"{min(indist):.1f}", ind_hi=f"{max(indist):.1f}",
             n_above=str(sum(v["p_rad"] < 0.05 and v["effect"] > 0 for v in hits.values())),
             n_below=str(sum(v["p_rad"] < 0.05 and v["effect"] < 0 for v in hits.values())), n_ind=str(len(indist)))
    return N


if __name__ == "__main__":
    import sys
    N = load(sys.argv[1] if len(sys.argv) > 1 else "data/w5_v1merged")
    for k, v in N.items():
        print(f"{k:14s} {v}")
