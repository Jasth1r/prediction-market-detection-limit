# -*- coding: utf-8 -*-
"""How the v1.2 replacement prose is tied to result keys.

PHRASES   figure-in-context templates. Rendered with the 77-game numbers each must occur in
          the v1.2 text; that occurrence is then re-rendered with the new sample's numbers.
          Used wherever a bare figure would be ambiguous (the same digits mean two things).
AUTO_OFF  keys whose bare figure must NOT be replaced automatically, because the same digits
          also appear as a fixed value (a V2-only figure, a Finals game's tick count ...).
Every other key whose figure is distinctive (>= 5 characters, unique among keys) is replaced
wherever it stands as a whole token.
"""

AUTO_OFF = {"t_w4", "long_pmax", "cal_v2", "tpg_max", "tpg_min", "tpg_med", "eff4u", "os_hi", "h2_pmin3", "wdiff"}

PHRASES = [
    # ---- sample size in running text
    "ticks across ⟦games⟧ games in 15",
    "For the ⟦games⟧ playoff games we collected",
    "is not ⟦games⟧ games each contributing a little",
    "all ⟦games⟧ in-play games, ordered by",
    "['game', '⟦games⟧', '⟦geff_g⟧'",
    "plus ⟦nonscoring⟧ non-scoring ones",
    "— ⟦three_pct⟧ per cent — are three-pointers",
    "flag is ⟦three_pct⟧ per cent three-pointers",
    "at G_eff ≈ ⟦geff_s1⟧",
    # ---- H1 ladder
    "(Brier differential ⟦eff3⟧, 95% CI [⟦t_lo4⟧, ⟦t_hi4⟧])",
    "confidence interval ⟦s_x_word⟧-fold (wild cluster bootstrap-t, p = ⟦s_p2⟧)",
    "by a factor of ⟦g_x0⟧ to ⟦s_x0⟧ on the corrected sample",
    "understated ×⟦g_x⟧ at the game level and ×⟦s_x⟧ at the series level",
    "'no', '×⟦g_x⟧', '⟦g_prad⟧ / ⟦g_pwebb⟧']",
    "'no', '×⟦s_x⟧', '⟦s_prad⟧ / ⟦s_pwebb⟧']",
    "widens the interval ⟦g_x⟧-fold and it covers zero (wild cluster bootstrap-t p = ⟦g_p_text⟧)",
    "Moving to series widens it ⟦s_x⟧-fold",
    "against ×⟦s_x⟧ for H1",
    "H1’s interval widens ×⟦s_x⟧ and",
    "interval ⟦s_x⟧-fold and it covers zero — but that is not a refutation",
    "— width ⟦t_w4⟧, cleanly excluding zero",
    "an interval ⟦t_w4⟧ wide sat on an estimate that the choice of contract moved by ⟦moved4⟧, ⟦moved_x⟧ times that width",
    "by ⟦moved_x⟧ times the width of its tick-level interval",
    "cut the estimate by ⟦cut_pct⟧ per cent",
    "cut the estimate from +0.016 to ⟦eff3⟧ without",
    "differ by ⟦wdiff⟧ on the headline test",
    "bootstrap weight schemes differ by ⟦wdiff⟧.",
    # ---- identification boundary
    "minimum detectable effect is ⟦mde3⟧ — ⟦inv_ratio⟧ times the observed effect (post-hoc power, ⟦pow0⟧%)",
    "at ⟦ratio2⟧ times its minimum detectable effect",
    "observed effect is ⟦ratio2⟧ of that",
    "observed effect is ⟦ratio2⟧ of it",
    "at ⟦ratio_lo2⟧–⟦ratio2⟧×",
    "⟦ratio2⟧×",
    "post-hoc power ⟦pow0⟧%)",
    "(power ⟦pow0⟧%)",
    "and the ⟦pow0⟧ per cent we report",
    "post-hoc power is ⟦pow0⟧ per cent",
    "run at ⟦pow0⟧–⟦g_pow0⟧ per cent power",
    "(⟦pow1⟧% for H1 at the series level); the exact noncentral-t value is ⟦nct1⟧%.",
    "order of ⟦gneed⟧ series",
    "so 15 × (⟦mde4⟧/⟦eff4u⟧)² ≈ ⟦gneed⟧ series.",
    "so \"⟦gneed⟧ series\" is an order-of-magnitude",
    "roughly ⟦g_gneed⟧ games at the game level",
    # ---- v2
    "removing ⟦v2_rem_word⟧ of the gap",
    "v2 retains ⟦v2_ret⟧% of the v1 effect, so the single interaction term accounts for ⟦v2_rem⟧% of it",
    "it removes ⟦v2_rem⟧ per cent of the effect, against 29.4",
    "that term removes ⟦v2_rem⟧ per cent of the measured advantage",
    "moved from 29.4 to ⟦v2_rem⟧ per cent",
    "interaction term removes ⟦v2_rem⟧ per cent of the effect and is consistent",
    "(v1) and ⟦v2_ratio2⟧× (v2)",
    # ---- weighting and concentration
    "a ⟦ge_red⟧% reduction",
    "(n = ⟦ge_n⟧, t = ⟦ge_t⟧, p = ⟦ge_p⟧)",
    "market ahead in ⟦sign_k⟧ of ⟦sign_n⟧ games (p = ⟦sign_p⟧)",
    "from ⟦npos⟧ games and ⟦gneg⟧ in negative ones from ⟦nneg⟧",
    "the net is ⟦net_share⟧ per cent of",
    "(top-1/2/3: ⟦cum1⟧%, ⟦cum2⟧%, ⟦cum3⟧%)",
    "carry ⟦top2_w⟧ per cent of the tick weight and ⟦top2_e⟧ per cent of the effect",
    "The ⟦add_games⟧ games the correction added (⟦add_ticks⟧ ticks)",
    "it is ⟦add_games⟧ games, and the paper’s own machinery says what ⟦add_games⟧ games can identify",
    "is ⟦dm_games⟧ games and ⟦dm_ticks⟧ ticks on the corrected one",
    "Denver–Minnesota is ⟦dm_games⟧ games now",
    # ---- Murphy and calibration
    "— ⟦sh10i⟧, ⟦sh20i⟧, ⟦sh30i⟧ and ⟦sh50i⟧ per cent at 10, 20, 30 and 50 bins",
    "— ⟦sh_min⟧ to ⟦sh_max⟧ per cent across 10–50 bins",
    "puts ⟦sh20⟧ per cent of it in resolution",
    "'10', '⟦sh10⟧%'", "'20', '⟦sh20⟧%'", "'30', '⟦sh30⟧%'", "'50', '⟦sh50⟧%'",
    "— ⟦cal_ratio⟧ times —",
    "(⟦cal_ratio⟧× the market’s error)",
    "(⟦cal_ratio_o⟧ to ⟦cal_ratio⟧ times on identical bucketing)",
    "while v2’s is ⟦cal_v2⟧ (⟦cal_v2r⟧ of the market’s)",
    "remains ⟦bk_ratio⟧ times the market’s (⟦bk_mk⟧)",
    # ---- leave-one-team-out
    "(wild cluster bootstrap-t p between ⟦loto_pmin⟧ and ⟦loto_pmax⟧)",
    "(p between ⟦loto_pmin⟧ and ⟦loto_pmax⟧; Denver and Minnesota now give ⟦loto_den_p⟧ and ⟦loto_min_p⟧)",
    # ---- H2 (figures outside the paragraphs v1.3 rewrites)
    "G = 15, G_eff = ⟦h2_geff⟧",
    "does not reject at the median draw (p = ⟦h2_pmed⟧)",
    "(⟦h2_ratio⟧× at the median draw)",
    "p-value ranges from ⟦h2_pmin3⟧ to ⟦h2_pmax⟧",
    "p-values from ⟦h2_pmin⟧ to ⟦h2_pmax⟧",
    "clustered p-value runs from ⟦h2_pmin3⟧ to ⟦h2_pmax⟧",
    "and ⟦h2_norej⟧ per cent of its redraws do not",
    "⟦h2_10_ratio⟧× its minimum detectable effect on that draw",
    "sits at ⟦h2_10_ratio⟧× and rejects",
    "by ×⟦h2_w_lo⟧–⟦h2_w_hi⟧, against",
    "which at ⟦h2_geff0⟧ effective clusters",
    # ---- H3
    "is ⟦h3a_all⟧ seconds over all scoring events (n = ⟦h3a_alln⟧) against ⟦h3a_hi⟧ seconds for high-information events (n = ⟦h3a_hin⟧), a gap of ⟦h3a_gap⟧ seconds",
    "Definition B gives ⟦h3b_all⟧ versus ⟦h3b_hi⟧ seconds (n = ⟦h3b_alln⟧ and ⟦h3b_hin⟧), a gap of ⟦h3b_gap⟧.",
    "'⟦h3a_all⟧ s (n = ⟦h3a_alln⟧) / ⟦h3a_hi⟧ s (n = ⟦h3a_hin⟧)'",
    "'⟦h3b_all⟧ s (n = ⟦h3b_alln⟧) / ⟦h3b_hi⟧ s (n = ⟦h3b_hin⟧)'",
    "'+⟦h3a_gap⟧ s', '+⟦h3b_gap⟧ s'",
    "(⟦h3a_all⟧ s versus ⟦h3a_hi⟧ s)",
    "(SE ⟦h3a_se⟧)", "(SE ⟦h3b_se⟧)",
    "'⟦h3a_eff⟧ s (⟦h3a_se⟧)', '⟦h3b_eff⟧ s (⟦h3b_se⟧)'",
    "series p = ⟦h3b_prad⟧ / ⟦h3b_pwebb⟧",
    "'⟦h3a_prad⟧ / ⟦h3a_pwebb⟧', '⟦h3b_prad⟧ / ⟦h3b_pwebb⟧'",
    "'⟦h3a_ratio⟧×; ⟦h3a_pow⟧%', '⟦h3b_ratio⟧×; ⟦h3b_pow⟧%'",
    "['G_eff (series)', '⟦h3a_geff⟧', '⟦h3b_geff⟧']",
    "H3 at ⟦h3a_ratio⟧–⟦h3b_ratio⟧× its MDE",
    "— ⟦h3a_ratio⟧ times its own minimum",
    "⟦h3a_ratio⟧×",
    "within ⟦geff_gap⟧ of each other",
    "medians ⟦os_all⟧ all events, ⟦os_hi⟧ high-information",
    "(medians ⟦os_all⟧–⟦os_hi⟧",
    # ---- H4
    "the pattern is ⟦n_above⟧ significantly above 0.5, ⟦n_below⟧ significantly below, ⟦n_ind⟧ indistinguishable",
    "(wcb-t t_obs = ⟦tn_t⟧, p = ⟦tn_prad⟧ Rademacher / ⟦tn_pwebb⟧ Webb)",
    "below 0.5 in ⟦long_n⟧ of four cells (p = ⟦long_pmin⟧–⟦long_pmax⟧)",
    "(wcb-t p = ⟦long_pmin⟧–⟦long_pmax⟧)",
    "(⟦tn_hit⟧, p = ⟦tn_prad⟧)",
    "effects of ⟦ind_lo⟧–⟦ind_hi⟧ hit-rate",
]
