# -*- coding: utf-8 -*-
"""v1.1 -> v1.2 replacement text, Section 5 through the appendix. See v12_text_front.py."""

OPS = []

# ------------------------------------------------------------------ 5.1 – 5.3
OPS.append(('between', "P('At the tick level the comparison looks decided.", "H('5.4 The specification counterfactual', 2)", r"""P('At the tick level the comparison looks decided. Over 229,419 in-play ticks the market’s Brier '
  'advantage over v1 is +0.005969 (market Brier 0.193807, model 0.199776), and the flat bootstrap '
  'CI is [+0.00557, +0.00638] — width 0.0008, cleanly excluding zero. The counterfactual model does '
  'not escape: v2’s tick-level advantage is +0.002976, CI [+0.00259, +0.00336], also excluding '
  'zero. Both cells of Table 1’s tick row read as findings. On the V2-only record the same cell '
  'read +0.016308, [+0.01586, +0.01676]. Restoring the first round cut the estimate by 63 per cent '
  'and left the tick-level verdict exactly where it was — an interval 0.0008 wide sat on an '
  'estimate that the choice of contract moved by 0.0103, thirteen times that width. That is the '
  'paper’s argument made by its own data. Figure 1 shows the four cells as a forest plot.')
CAP('Figure 1 — Specification × inference forest plot. Two of four cells read as a finding — both '
    'on the tick row. Data: data/w5_v1merged/w8_reimpl_results.json. File: '
    'figures/f1_fig01_central_forest.png.')

H('5.2 The inference ladder', 2)
P('Table 4 re-estimates the same point estimate under the three resampling units of Section 4.3.')
CAP('Table 4 — H1 (v1) under three resampling units. B = 9,999. Source: '
    'data/w5_v1merged/w8_reimpl_results.json.')
TBL(['Unit', 'G', 'G_eff', '95% CI', 'Excludes 0', 'CI width ×tick', 'wcb-t p (Rad / Webb)'],
    [['tick', '229,419', '229,419', '[+0.00557, +0.00638]', 'yes', '×1.0', '—'],
     ['game', '77', '70.52', '[−0.00776, +0.01962]', 'no', '×33.8', '0.4130 / 0.4130'],
     ['series', '15', '13.29', '[−0.01188, +0.02337]', 'no', '×43.5', '0.5482 / 0.5498']],
    widths=[900, 1100, 1000, 2100, 1100, 1300, 1860], size=10)
P('Moving from ticks to games widens the interval 33.8-fold and it covers zero (wild cluster '
  'bootstrap-t p = 0.4130 under both weight schemes). Moving to series widens it 43.5-fold '
  '(p = 0.5482 / 0.5498). The v2 row behaves identically in shape: game-level p = 0.6965 / 0.6915, '
  'series-level p = 0.7434 / 0.7458. Significance moves only along the inference axis; '
  'anticipating Section 5.5, the series-row nulls should not be read as "no effect" — at 0.22× '
  '(v1) and 0.11× (v2) of their minimum detectable effects, those cells carry little information '
  'either way. On the V2-only record the game row still excluded zero on the percentile interval '
  '(p = 0.0551 / 0.0528); on the corrected sample only the tick row does.')
P('Three robustness checks agree with the series-level reading, and one dependency must be '
  'disclosed rather than discovered. Game-equal weighting gives +0.004277 (n = 77, t = 0.704, '
  'p = 0.4835); a sign test finds the market ahead in 42 of 77 games (p = 0.4944); and the two '
  'bootstrap weight schemes differ by 0.002. But these analyses run at 8–13 per cent power (Table '
  '2), so their agreement is not threefold confirmation that the effect is absent — it is '
  'threefold confirmation that this design cannot see an effect of this size. The disclosure: '
  'under game-equal weighting even the tick-level significance disappears (v1 p = 0.4835, v2 '
  'p = 0.6042), so Table 1’s tick row produces findings only under the tick-weighted estimand. '
  'Section 4.3 chose that estimand with reasons; this is the one place where the 2×2’s findings '
  'depend on a research-design decision, and we flag it as such (Figure 10).')
P('A sixteenth-team diagnostic completes the picture (data/w5_v1merged/w8_diagnostics.json): '
  'leaving out each team in turn — removing every series that team played — the series-level null '
  'stands under all sixteen drops (wild cluster bootstrap-t p between 0.18 and 0.91). What moves '
  'is the point estimate, and by a wide margin relative to its size: it runs from −0.0027 with San '
  'Antonio dropped and −0.0012 with New York dropped to +0.0118 with Denver dropped and +0.0117 '
  'with Minnesota dropped. On the V2-only record this diagnostic looked different — dropping '
  'Denver flipped the verdict to rejection (p = 0.0284 / 0.0259) and dropping Minnesota split it '
  'across weight schemes — and Section 6.2 reads the contrast.')
CAP('Figure 3 — CI width by resampling unit, H1 (left) and H3 (right). Note the y-axes differ by '
    'roughly a factor of 30. Data: data/w5_v1merged/w8_reimpl_results.json, w8_h234_reimpl.json. '
    'File: figures/f2_fig03_ci_width_ladder.png.')
CAP('Figure 10 — Tick-weighted versus game-equal weighting: advantage, directional accuracy, top-2 '
    'concentration. Data: data/w5_v1merged/v12_descriptives.json. File: '
    'reports/research/assets/h1_equal_weight_comparison.png.')

H('5.3 Anatomy of the advantage: a residual of two large numbers, concentrated, and mechanically located', 2)
P('The +0.005969 is not 77 games each contributing a little. It is the net of +0.02316 in positive '
  'contributions from 42 games and −0.01719 in negative ones from 35 — the net is 25.8 per cent of '
  'the gross positive part. A single series, the New York–San Antonio Finals (5 games, 25,420 '
  'ticks), contributes +0.006133, or 102.7 per cent of the net effect: the other fourteen series '
  'sum to slightly less than zero. The cumulative-contribution curve, ordered by absolute size, is '
  'non-monotone (top-1/2/3: 48.3%, 95.4%, 54.6%) because the third-largest absolute contributor, a '
  'Denver–Minnesota game, is negative (−0.002438). Two Finals games alone — game 4 (2026-06-10, '
  'New York 107–106 San Antonio, down 29 points at the trough; 5,614 ticks; per-game advantage '
  '+0.1149) and game 5 (2026-06-13, San Antonio 90–94 New York, up 16 at the peak; 5,147 ticks; '
  '+0.1285) — carry 4.69 per cent of the tick weight and 95.4 per cent of the effect. This '
  'concentration is the mechanical cause of the identification boundary: effects concentrated in '
  'few clusters are exactly the effects whose cluster-level standard errors are large.')
P('The restored first round is where the rest of the estimate went. The 23 games the correction '
  'added (62,985 ticks) run the other way: over them the model’s Brier score is 0.2168 against the '
  'market’s 0.2367, a tick-weighted advantage of −0.0199. The Denver–Minnesota series, a single '
  'game on the V2-only record, is five games and 14,962 ticks on the corrected one and contributes '
  '−0.005087 (−85.2 per cent of the net); Houston–Los Angeles Lakers contributes −0.002880 (−48.3 '
  'per cent). We report this as a fact about the sample and not as a finding about first rounds: '
  'it is 23 games, and the paper’s own machinery says what 23 games can identify.')
P('One disclosure strengthens rather than weakens this reading. In the two Finals games the '
  'market’s own Brier scores are 0.6227 and 0.4476 — both far worse than the 0.25 of a constant 0.5 '
  'forecast. On the observations that carry nearly all of the headline effect, "market advantage" '
  'means the model was even more wrong than a market that was itself badly wrong; in extreme games '
  'the estimand measures who erred less, not market efficiency.')
P('Where does the advantage live, mechanically? The Murphy decomposition (20 bins) puts 72.7 per '
  'cent of it in resolution (market 0.06365 vs model 0.05939) and the rest in reliability (0.00778 '
  'vs 0.00938). The share moves with the bin count — 56 to 77 per cent across 10–50 bins, against '
  '79 to 90 on the V2-only record — so it is not a number this sample pins down; the ordering — '
  'market better on both components at every bin count — does not move, and the argument rests on '
  'the ordering alone (Figure 6, Table 6). The resolution gap has a pre-declared structural cause: '
  'v1 cannot express a time-varying lead value (Sections 4.1–4.2). The independent fourth-quarter '
  'calibration check corroborates it outside the playoff sample: across eight score-differential '
  'buckets, v1’s mean absolute calibration error is 0.0984 against the market’s 0.0362 — 2.72 '
  'times — while v2’s is 0.0336 (0.93 of the market’s). The check barely moves with the sample '
  'correction (2.73 to 2.72 times on identical bucketing), which is what an external base rate '
  'predicts. «CHECK: these levels come from re-implemented bucket edges, which reproduce the '
  'published ratio on the V2-only record to 1.3 per cent (2.728 against 2.693) and the [−5, 0) '
  'bucket exactly, but not the published levels (0.0905 / 0.0336 / 0.0335); confirm the edges '
  'before citing levels.» The without-overtime variant (0.0951 / 0.0351 / 0.0309) is reported '
  'only as a contamination diagnostic showing the ordering survives (Section 4.4). One bucket '
  'resists: in the [−5, 0) bucket v2’s error (0.0778) remains 2.2 times the market’s (0.0356), so '
  'the interaction term closes most but not all of the calibration gap, and Figure 7 marks that '
  'bucket (Figure 7). Finally, in the two Finals games the market and the model sat on the same '
  'wrong side of 0.5 for 85–89 per cent of ticks; had the market seen information the model '
  'lacked, the two would sit on opposite sides. The disagreement is in reaction strength, not '
  'direction — the model’s probability path is too flat, which is the resolution deficit again.')
CAP('Table 6 — Murphy decomposition (20 bins) and the resolution share by bin count, share = '
    'resolution gap / (resolution gap + reliability gap). Source: '
    'data/w5_v1merged/w8_diagnostics.json.')
TBL(['Component', 'Market', 'v1 model', 'Bins', 'Resolution share'],
    [['Reliability (↓)', '0.00778', '0.00938', '10', '77.1%'],
     ['Resolution (↑)', '0.06365', '0.05939', '20', '72.7%'],
     ['Uncertainty', '0.24995', '0.24995', '30', '73.6%'],
     ['', '', '', '50', '56.3%']],
    widths=[2200, 1700, 1700, 1500, 2260])
CAP('Figure 4 — Per-game advantage, sorted. Data: data/w5_v1merged/v12_descriptives.json '
    '(per_game; Appendix Table A1). File: reports/research/assets/h1_per_game_advantage_sorted.png.')
CAP('Figure 5 — Cumulative contribution curve (non-monotone by construction). Same data. File: '
    'reports/research/assets/h1_cumulative_contribution.png.')
CAP('Figure 6 — Murphy decomposition by bin count. Data: data/w5_v1merged/w8_diagnostics.json. '
    'File: figures/f6_fig06_murphy_by_bins.png.')
CAP('Figure 9 — Price and model paths, Finals G4/G5. Data: data/w5_v1merged/inplay_subset.parquet. '
    'File: reports/research/assets/h1_finals_g4g5_timeline.png.')

"""))

# ------------------------------------------------------------------ 5.4
OPS.append(('st', "the one added term moves the advantage from +0.016308 to +0.011518 — it removes 29.4 per cent of the effect —",
            "the one added term moves the advantage from +0.005969 to +0.002976 — it removes 50.1 per cent of the effect, against 29.4 per cent on the V2-only record —"))

# ------------------------------------------------------------------ 5.5 – 5.8
OPS.append(('between', "P('Table 2 (Section 1.2) is the paper’s central result", "RULE()\n\n# ============================== 6 DISCUSSION", r"""P('Table 2 (Section 1.2) is the paper’s central result, and four sentences follow from it. First, '
  'H1’s series-level null is arithmetic, not evidence: at 0.22× the minimum detectable effect, a '
  'true effect of exactly the observed size would be missed more than nine times in ten (power '
  '8%). Second, H2’s primary threshold ran at about a quarter power at the median anchor draw — '
  'its null was never a test. Third, the three H4 cells that read "indistinguishable" have minimum '
  'detectable effects of 4.9–7.5 hit-rate percentage points; a stable five-point edge in a liquid '
  'market would be large, and this design cannot rule one out. Fourth, the adequately powered '
  'quantities are the detected ones — H3 at 1.27–2.28× its MDE, and the H4 price-path cells at or '
  'above 1× — so detection tracks the identification ratio, not the hypothesis’s plausibility. '
  'Detection is one-directional in effect/MDE: nothing at or above 1× went undetected, and every '
  'non-detection lies below 1×. (The converse does not hold and we do not claim it: one H4 cell at '
  '0.85× is detected, consistent with roughly two-thirds power.)')
P('The reverse statement is more useful than any robustness paragraph: to test H1 at the series '
  'level with 80 per cent power would take on the order of 320 series — some twenty-one complete '
  'postseasons; v2 would take more than a thousand. On the V2-only record the same arithmetic gave '
  '46 series, about three postseasons, and the first draft of this paper said so. The corrected '
  'sample does not make the design slightly weaker than that draft claimed; it moves the answer '
  'from "wait three years" to "this design does not answer the question". These are '
  'order-of-magnitude statements, not planning numbers — they assume SE ∝ 1/√G at fixed cluster '
  'composition — and Section 6.3 explains why they are, if anything, optimistic.')
CAP('Figure 13 — The identification boundary on one axis: sixteen quantities from four hypotheses, '
    'each plotted as the ratio of its observed effect to its own minimum detectable effect, sorted, '
    'and coloured by whether the wild cluster bootstrap-t detects it at α = 0.05. All six '
    'quantities at or above 1× that do not condition on a single anchor draw are detected; all '
    'seven non-detections lie below 1×. The one detection at 0.85× is why the claim is '
    'one-directional and the converse is not asserted. Each row carries the number of clusters a '
    'conventionally powered test of the same effect would require. Data: Table 2. Post-hoc power '
    'on the shifted central-t convention; the G-for-80% column assumes SE ∝ 1/√G at fixed cluster '
    'composition. File: figures/f8_fig13_effect_mde_separation.png.')

H('5.6 H2: post-event disequilibrium', 2)
CAP('Table 7 — H2 across thresholds (series level). 8,772 event windows, 8,822 random windows; '
    'G = 15, G_eff = 14.29; B = 9,999. The primary row is reported across random-anchor redraws '
    '(500 for the point estimate, 120 carried through the full clustered test); rows marked † are '
    'one anchor draw under the seed fixed in the analysis code. Sources: '
    'data/w5_v1merged/h2_anchor_sensitivity.json, h2_clustered_across_anchors.json, '
    'w8_h234_reimpl.json.')
TBL(['Threshold', 'Density diff', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Effect/MDE', 'Power'],
    @@TABLE7_ROWS@@,
    widths=[2300, 1300, 1900, 1900, 1150, 810], size=10)
P('The post-event minus random density difference at the primary threshold is +0.005, averaged '
  'over the random-anchor draw, and the series-level wild cluster bootstrap-t does not reject at '
  'the median draw (p = 0.21). We find no evidence of elevated disequilibrium following scoring '
  'events, and the design is underpowered to detect plausible magnitudes: the effect is roughly '
  'half its minimum detectable effect (0.47× at the median draw). "No evidence of" is the full '
  'strength of the claim; it is not evidence of absence.')
P('That sentence needs a qualification this literature does not usually supply, because the '
  'comparison group here is itself a random draw. The post-event half of the statistic is '
  'deterministic — one window per scoring event — but the comparison half is a set of anchors '
  'drawn uniformly within each game, matched in count, and drawn once under a fixed seed. Nothing '
  'downstream records that this is a choice. Holding the sample and the threshold fixed and '
  'redrawing the anchors 500 times moves the point estimate over [−0.0023, +0.0123] with a '
  'standard deviation of 0.0023, half the size of the estimate; on the V2-only record the '
  'corresponding range is [−0.0043, +0.0155], and both ranges cross zero. Carrying each redraw '
  'through the full clustered test (120 draws, B = 9,999 each) turns the p-value itself into a '
  'distribution: it ranges from 0.0009 to 0.99, with a median of 0.21, and 16 per cent of draws '
  'reject at the 5 per cent level. The seed fixed in the analysis code returns +0.0096 and '
  'p = 0.016 on this sample — inside that 16 per cent, and exceeded by only 1.6 per cent of '
  'redraws on the point estimate. Reported alone it would have licensed the opposite conclusion '
  'from the same data.')
P('This is the paper’s own thesis recurring one level down. The resampling unit manufactures '
  'precision the data does not have; the anchor draw manufactures a result the data does not '
  'determine. Both are choices that production code answers by convention. We therefore report the '
  'mean over anchor draws as the point estimate, the spread across draws alongside the clustered '
  'test, and the fraction of draws that reject — and recommend the same for any matched-anchor '
  'design. A single-draw estimate paired with an interval that conditions on that draw is not an '
  'interval for the quantity of interest.')
P('The two fixed thresholds have not had the same treatment and are shown on the seed draw only: '
  '+0.0147 at 0.05 (p = 0.0788 / 0.0746; its percentile interval narrowly excludes zero, which at '
  '14 effective clusters is the statistic Section 4.3 disqualifies) and +0.0182 at 0.10 '
  '(p = 0.0095 / 0.0089, 1.08× its minimum detectable effect on that draw). The second would read '
  'as a detection. We do not report it as one: the primary threshold’s seed draw rejects too, and '
  '84 per cent of its redraws do not.')
P('Two structural notes. H2 is the least damaged hypothesis with respect to the resampling unit: '
  'its unit was already the event window rather than the raw tick, so clustering changes its '
  'interval widths by ×0.9–1.1, against ×43.5 for H1 — the flat-resampling error is not uniformly '
  'fatal, and H2 shows its cost when the unit is nearly right. And the sample correction of '
  'Section 3.1 leaves this result essentially unmoved: the merged and V2-only records differ by '
  '−0.0008 in the anchor-draw mean, about a fifth of the spread expected between two independent '
  'draws. The collection error did not touch H2’s null.')

H('5.7 H4: the fade-the-move rule', 2)
P('The preregistered criterion is conjunctive — hit rate above 50 per cent and positive average P/L '
  'per trade — and it fails in all eight specifications (four holding periods × two trigger '
  'definitions; event-triggered set: 9,088 trades, 15 series, G_eff 11.08; threshold-triggered '
  'set: 22,942 trades, G_eff 10.59). Table 9 and Figure 12 give all eight cells; the pattern is 1 '
  'significantly above 0.5, 4 significantly below, 3 indistinguishable — the same pattern as on '
  'the V2-only record.')
CAP('Table 9 — H4, all eight specifications (series level, B = 9,999). Sources: '
    'data/w5_v1merged/h4_backtest_results.json (hit rates), w8_h234_reimpl.json (clustered '
    'intervals, p-values, effect/MDE). Gross = before fees; net = after a 0.5% one-side fee (a '
    'constant per-trade subtraction — no modelling choice).')
TBL(['Trigger / hold', 'Hit rate', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Net hit rate',
     'Gross avg-P/L CI', 'Net avg-P/L CI', 'Effect/MDE'],
    @@TABLE9_ROWS@@,
    widths=[1300, 800, 1300, 1300, 900, 1400, 1400, 960], size=8)
P('* interval excludes zero on the profit side; ‡ interval lies wholly below zero.', size=9)
P('Five sentences the table licenses. One specification — event-triggered, held to the next scoring '
  'event — has a gross hit rate of 0.5666, significantly above a coin flip (wcb-t t_obs = 4.91, '
  'p = 0.0002 Rademacher / 0.0003 Webb), and its null therefore rests on the fee assumption: at 0.5 '
  'per cent one-side the hit rate falls to 0.4734 and the net average-P/L interval includes zero '
  '([−0.0023, +0.0041]); for the fixed holding periods the conclusion does not depend on the fee. '
  'Gross average-P/L intervals exclude zero on the profit side in exactly two specifications and '
  'in none after fees; after fees, three threshold-triggered cells have intervals wholly below '
  'zero. The sign flips with horizon: the only positive-edge specification is the one with the '
  'shortest effective hold (the next NBA scoring event arrives in tens of seconds), while at 5–10 '
  'minutes the hit rate is significantly below 0.5 in three of four cells (p = 0.0002–0.0005) — '
  'short-horizon reversion giving way to longer-horizon momentum, a description of the price path '
  'rather than a trading claim, since no horizon survives costs. The three indistinguishable cells '
  'are bounded by minimum detectable effects of 4.9–7.5 hit-rate points (Table 2), so this design '
  'cannot exclude a hit-rate edge of roughly five percentage points; the accurate rendering of the '
  'null is "no measurable edge in this design", not "no edge". Finally, an exit-rule audit on the '
  'V2-only record showed that the to-next-event result is not an artefact of the exit rule: the '
  'rule falls back to the game’s final tick for the 3.3 per cent of trades with no usable '
  'next-event exit, those trades lose heavily, and excluding them raised the gross hit rate from '
  '0.5639 to 0.5789 «54g». That subset is a diagnostic — it is not an implementable strategy, '
  'because whether a further scoring event will occur is unknown at entry; the implementable '
  'comparison remains the full 9,088 trades, whose net interval includes zero. The cell’s '
  'stability to team composition (all sixteen leave-one-team-out drops, wcb-t p ≤ 0.0237 «54g») '
  'has not been re-run on the corrected sample.')
CAP('Figure 12 — H4 hit rates, eight specifications, series-clustered intervals. Data: Table 9. '
    'File: figures/f5_fig12_h4_hitrate_forest.png.')

H('5.8 H3: reaction speed — the hypothesis the design could test', 2)
P('The market absorbs high-information events about twice as fast as scoring events generally. On '
  'definition A (midpoint to the post-event settled level), the median half-life is 37 seconds over '
  'all scoring events (n = 4,223) against 16 seconds for high-information events (n = 1,004), a '
  'gap of 21 seconds. Definition B gives 42 versus 23 seconds (n = 8,481 and 1,915), a gap of 19. '
  'On the mean-metric disjoint contrast that Table 2 uses, the gap is −18.7 s (SE 4.88) with a '
  'series-level wild cluster bootstrap-t p of 0.0025 (Rademacher) / 0.0016 (Webb); definition B: '
  '−16.0 s (SE 2.32), series p = 0.0002 / 0.0001. This is the same data, the same estimator '
  'family, and nearly the same effective cluster count as H1 (13.54 versus 13.29), with the '
  'opposite outcome. Three supporting quantities were computed on the V2-only record and have not '
  'been re-run: the series-clustered interval on the median gap ([+15, +28] s for definition A, '
  'only ×1.3 wider than the flat one «54g»), the disjoint median contrast (+26.0 s and +22.0 s '
  '«54g»), and the leave-one-series-out range of the definition-A median gap ([+18.0, +21.5] s '
  '«54g»).')
P('Because reaction speed could be a liquidity artefact — high-information events might simply occur '
  'when the tape is thicker — we ran a timing-and-density confound check on the V2-only record '
  '(data/w8/h3_confound_check.json); it has not been re-run on the corrected sample, and every '
  'figure in this paragraph up to the scope notes is «54g». The imbalance runs against the '
  'confound: high-information events sit slightly earlier in the game (fourth-quarter share 22.8 '
  'versus 25.1 per cent), and the median post-event inter-tick gap is identical (2.0 s). '
  'Stratifying by time bin × tick-density tercile, high-information events are faster in 9 of 9 '
  'usable cells (definition A) and 11 of 11 (definition B). A regression with time-bin dummies, log '
  'median inter-tick gap and post-event tick counts retains 93 per cent (A) and 97 per cent (B) of '
  'the raw coefficient, with adjusted series-level wcb-t p = 0.0007–0.0008 (A) and 0.0005–0.0006 '
  '(B). These controls are observational: they rule out the two named mechanical channels — event '
  'timing and tape density — not every constructible selection story. Two scope notes: the '
  'high-information flag is 86 per cent three-pointers, so the finding is close to "the market '
  'absorbs three-pointers faster", and subtypes were not reviewed separately; and the accompanying '
  'overshoot measurement (E2) is far less robust than the speed result. Its point estimates are '
  'small on the corrected sample (medians 0.016 all events, 0.018 high-information) and '
  'consistent with H2’s null, but on the V2-only record clustering widened its intervals ×2.5–5.4 '
  'across definitions and levels, lifting the clustered upper bound as high as 0.039 «54g»; this '
  'sample lacks the precision to rule out overshoot of order 0.04, and the speed result’s '
  'robustness must not be read as vouching for the overshoot’s.')
CAP('Table 8 — H3 summary. Sources: data/w5_v1merged/h3_reaction_results.json, w8_h234_reimpl.json; '
    'rows marked «54g» are from data/w8/ on the V2-only record. The re-implemented definition-A '
    'standard error ran 32 per cent above the published one on the V2-only record, so its 1.27× is '
    'conservative.')
TBL(['Quantity', 'Definition A', 'Definition B'],
    [['Median half-life, all scoring / high-info', '37 s (n = 4,223) / 16 s (n = 1,004)',
      '42 s (n = 8,481) / 23 s (n = 1,915)'],
     ['Median gap (all − hi)', '+21 s', '+19 s'],
     ['Mean gap (hi − non-hi), SE', '−18.7 s (4.88)', '−16.0 s (2.32)'],
     ['wcb-t p, series (Rad / Webb)', '0.0025 / 0.0016', '0.0002 / 0.0001'],
     ['Effect/MDE; post-hoc power', '1.27×; 94%', '2.28×; 100%'],
     ['G_eff (series)', '13.54', '14.29'],
     ['Series CI on median gap, ×flat «54g»', '[+15, +28], ×1.3', '[+12, +21], ×1.1'],
     ['Median gap, disjoint (hi vs non-hi) «54g»', '+26.0 s', '+22.0 s'],
     ['Leave-one-series-out gap range «54g»', '[+18.0, +21.5]', '[+16.0, +18.0]'],
     ['Leave-one-team-out (16 drops) «54g»', 'all p ≤ 0.0216', 'all significant, p ≤ 0.0045'],
     ['Confound strata favouring hi «54g»', '9 / 9', '11 / 11'],
     ['Coefficient retained under controls «54g»', '93%', '97%']],
    widths=[3200, 3080, 3080], size=10)
"""))

# ------------------------------------------------------------------ 6.1 – 6.3
OPS.append(('between', "P('The sharpest internal comparison in the paper is H1 against H3:", "H('6.4 The horizon flip, and internal consistency', 2)", r"""P('The sharpest internal comparison in the paper is H1 against H3: nearly identical effective '
  'cluster counts (13.29 versus 13.54), the same estimator family, the same sample of games — and '
  'opposite fates. H1’s interval widens ×43.5 and its series-level p is 0.5482; H3’s series-level '
  'p is 0.0025. If clustering were a blunt instrument that dissolves whatever it touches, both '
  'would have dissolved. What predicts the outcome is not the cluster count but the identification '
  'ratio: H3’s effect is 1.27× its minimum detectable effect, H1’s is 0.22×. Detection tracks '
  'effect/MDE — a computable criterion, not a case-by-case judgement — and that is what elevates '
  'Section 5.5 from scepticism to measurement. The sample correction sharpened the comparison: on '
  'the V2-only record the two effective counts were 9.50 and 10.30 and the two p-values 0.12 and '
  '0.0008; restoring the first round brought the counts within 0.25 of each other and pushed the '
  'p-values further apart.')

H('6.2 What the leave-one-team-out diagnostic means, before and after the correction', 2)
P('On the V2-only record the leave-one-team-out diagnostic was fragile: dropping Denver — which '
  'removed Denver–Minnesota, then a single game and the largest negative contributor — flipped the '
  'series-level verdict to rejection, and the first draft of this paper read that as the '
  'instability of an under-identified comparison, in which both "significant" and "null" were '
  'one-perturbation-fragile descriptions. On the corrected sample the verdict moves under none of '
  'the sixteen drops (p between 0.18 and 0.91; Denver and Minnesota now give 0.18 and 0.24). The '
  'fragility was a symptom of the truncated sample: a series represented by one game is a cluster '
  'whose removal can move anything, and Denver–Minnesota is five games now. We withdraw the '
  'earlier reading in its general form and keep the part that survives. The verdict is stable; '
  'the estimate is not. Dropping either Finals team turns the point estimate negative (−0.0012 '
  'without New York, −0.0027 without San Antonio), and dropping Denver or Minnesota doubles it '
  '(+0.0118, +0.0117). At 0.22× its minimum detectable effect, the sign of H1’s estimate depends '
  'on which sixteenth of the league is in the sample, and "under-identified" remains the only '
  'description that holds across all sixteen. H3 and the H4 to-next-event cell survived all '
  'sixteen drops on the V2-only record (Sections 5.7 and 5.8); that half of the contrast has not '
  'been re-run «54g».')

H('6.3 How large a design would answer the question', 2)
P('Three answers, in increasing usefulness. Scale: 80 per cent power for H1 at the series level '
  'needs on the order of 320 series — some twenty-one postseasons — with roughly 880 games at the '
  'game level and more than a thousand series for v2; these assume SE ∝ 1/√G at fixed cluster '
  'composition and are order-of-magnitude statements. At that scale the answer is not a longer '
  'sample of the same design. Direction: those figures are optimistic, because series independence '
  'is itself strained — 16 teams contest the 15 series, New York and San Antonio appear in four '
  'each, and the series contributing 102.7 per cent of H1’s net effect is played by exactly the '
  'two most-repeated teams, so "the effect concentrates in one series" and "clusters are not '
  'independent" point at the same observations. Team-level or multi-way clustering would almost '
  'certainly push the effective cluster count below 13.29 and the required design larger still; we '
  'state the direction rather than hide it, since it strengthens the boundary claim. '
  'Alternatives: more promising than stacking postseasons are (a) designs whose unit is the game or '
  'series from the outset, with estimators insensitive to within-cluster correlation; (b) the '
  'regular season, which Section 3.1 shows is recoverable from the chain and would raise the '
  'cluster count from 15 series to more than a thousand games; (c) cross-league or cross-platform '
  'pooling with league × season clusters; and (d) preregistering the effect size of interest and '
  'sizing the sample from the MDE — the practice this paper most hopes readers adopt. A '
  'market-versus-model comparison that reports a confidence interval but no minimum detectable '
  'effect leaves the reader unable to tell whether its null is evidence or arithmetic.')

"""))

# ------------------------------------------------------------------ 6.4 – 6.6
OPS.append(('st', "and loses significantly at 5–10-minute holds (wcb-t p = 0.0059–0.0157)",
            "and loses significantly at 5–10-minute holds (wcb-t p = 0.0002–0.0005)"))
OPS.append(('st', "The small measured overshoot (0.019–0.021, with clustered upper bounds up to 0.039) is consistent",
            "The small measured overshoot (medians 0.016–0.018, with clustered upper bounds up to 0.039 on the V2-only record «54g») is consistent"))
OPS.append(('st', "The inference half — the ladder, the boundary, the fragility — is a claim about method:",
            "The inference half — the ladder, the boundary, the concentration — is a claim about method:"))
OPS.append(('st', "fourth-quarter calibration deficit (2.693× the market’s error)", "fourth-quarter calibration deficit (2.72× the market’s error)"))
OPS.append(('st', "the regular season is structurally absent (Section 3.1), the platform is one, the sport is one.",
            "the regular season is deferred rather than collected (Section 3.1), the platform is one, the sport is one."))
OPS.append(('st', "Four items, each of which this paper needed and the literature does not currently require.",
            "Six items, each of which this paper needed and the literature does not currently require."))
OPS.append(('st', "leave-one-cluster-out) rather than a point estimate and interval alone. And one warning",
            "leave-one-cluster-out) rather than a point estimate and interval alone. (5) Report the collection boundary — which contracts, venues or feeds were read, and over what window — because a census built from the trades a collector returns cannot show what the collector did not read. (6) Where a comparison group is drawn at random, report the estimate and the test across draws, not at one seed. And one warning"))
OPS.append(('st', "(z0 = +0.0006 game / +0.0332 series here); it is not the cautious default",
            "(z0 = +0.0006 game / +0.0332 series on the V2-only record «54g»); it is not the cautious default"))

# ------------------------------------------------------------------ 7 Limitations
OPS.append(('between', "PR([('1. The boundary estimate’s own method. ', True, False),", "RULE()\n\n# ============================== 8 CONCLUSION", r"""PR([('1. The boundary estimate’s own method. ', True, False),
    ('The MDE is analytic — a t-approximation with ν = G − 1 — not a simulation; at G_eff ≈ 13.3 the '
     'wild bootstrap’s true rejection behaviour may deviate in either direction, and the simulated '
     'power curve (Figure 14) has not been run. Using ν = G_eff − 1 would raise H1’s series MDE from '
     '0.0275 to 0.0278; we report the convention less favourable to our thesis and declare the '
     'difference. On the corrected sample the MDE uses the analytic cluster-robust standard error '
     'where the first draft used the bootstrap one; on the V2-only record the two give 0.0277 and '
     '0.0286, so every effect/MDE ratio in this draft is indicative to about 5 per cent. The '
     'G-needed column assumes SE ∝ 1/√G at fixed cluster composition, so "320 series" is an '
     'order-of-magnitude statement, not a plan. Post-hoc power is a monotone transform of the '
     'p-value, reported only as translation, never as evidence.', False, False)])
PR([('2. Series are not independent clusters (read with item 1). ', True, False),
    ('The 15 series are contested by 16 teams; New York and San Antonio appear in four series each, '
     'Cleveland and Oklahoma City in three, four more teams in two. Model errors driven by '
     'team-level misrating — possible by construction, since the model carries an Elo feature — are '
     'correlated across every series a team plays. We did not implement team-level or multi-way '
     'clustering. The leave-one-team-out diagnostic is partial reassurance only: on the corrected '
     'sample H1’s verdict is stable and its sign is not (Section 6.2), and the survival of H3 and '
     'the H4 to-next-event cell under all 16 drops was established on the V2-only record and not '
     're-run «54g». Full team-level clustering would almost certainly push G_eff below 13.29 and '
     'every MDE upward — a direction that strengthens the boundary claim and weakens nothing else '
     'we assert. Separately and less consequentially, series membership is keyed on unordered team '
     'pairs, assuming no repeated matchup within one postseason (true here, not guaranteed).',
     False, False)])
PR([('3. H3’s confound check is observational, and was not re-run. ', True, False),
    ('On the V2-only record the timing-and-density controls absorbed only 3–7 per cent of the '
     'reaction-speed gap, which stayed significant at wcb-t p = 0.0005–0.0008 in every stratum '
     'examined «54g»; the check rules out two named mechanical channels, not every constructible '
     'selection story, and it has not been repeated on the corrected sample. The high-information '
     'flag is 86 per cent three-pointers (1,819 of 2,104), and subtypes were never reviewed '
     'separately, so "high-information event" and "three-pointer" are close to the same variable '
     'here.', False, False)])
PR([('4. The overshoot measurement is not the speed measurement. ', True, False),
    ('On the V2-only record clustering widened the speed intervals ×1.1–1.3 but the overshoot '
     'intervals ×2.5–5.4, lifting the overshoot upper bound as high as 0.039 «54g». The overshoot '
     'point estimate stays small on the corrected sample (medians 0.016–0.018) and consistent with '
     'the disequilibrium null, but the sample cannot exclude a moderate overshoot, and the speed '
     'result’s robustness must not be read as vouching for it.', False, False)])
PR([('5. The estimand’s weights correlate with game closeness. ', True, False),
    ('Tick counts correlate with game closeness (Spearman −0.599 against final margin) and only '
     'weakly with per-game advantage (Pearson +0.105). Tick weighting is the primary estimand for '
     'the stated reasons (Section 4.3), but it is a research-design decision, and under game-equal '
     'weighting the tick-level significance in Table 1 disappears (v1 p = 0.4835, v2 p = 0.6042). '
     'The 2×2’s tick-row findings exist only under tick weighting.', False, False)])
PR([('6. The H2 comparison group is a single random draw. ', True, False),
    ('The matched-anchor construction fixes the number of anchors per game but not their positions, '
     'and the analysis code draws them once under a fixed seed. Across 500 redraws on the same '
     'sample and threshold the point estimate ranges over [−0.0023, +0.0123], and across 120 '
     'redraws carried through the full clustered test the p-value ranges over [0.0009, 0.99], with '
     '16 per cent of draws rejecting at 5 per cent. Section 5.6 therefore reports the mean over '
     'draws, the spread, and the rejection fraction rather than a single realisation. Three '
     'consequences for reading this paper: H2’s primary quantities in Tables 2 and 7 are '
     'draw-averaged and are not comparable line-for-line with single-draw figures elsewhere in this '
     'literature; the two fixed-threshold rows are still single-draw; and the anchor variance is '
     'not propagated into the clustered interval itself, which still conditions on one draw. '
     'Closing that gap requires an interval built over the joint draw-and-cluster distribution, '
     'which we do not compute here. The two anchor experiments also used different draw sets (mean '
     '+0.0048 over 500 draws, +0.0044 over the 120 that carry the clustered test); they should be '
     're-run on one common set before submission.', False, False)])
PR([('7. The counterfactual perturbs one functional form. ', True, False),
    ('v2 adds the raw product term and nothing else, which makes the coefficient on the lead affine '
     'in seconds remaining and finite at the buzzer (0.26645; Table A2), where the closed form of '
     'Section 4.1 makes it proportional to (1 − t)^(−1/2) and unbounded there: the two agree in '
     'direction and differ in shape, and they differ most in the closing seconds. Piecewise, '
     'logarithmic and Elo-interacted variants were never '
     'estimated. The claim is correspondingly narrow: that term removes 50.1 per cent of the '
     'measured advantage — not a statement about what a fully specified control would remove — and '
     'the share itself moved from 29.4 to 50.1 per cent with the sample correction, so it is a '
     'property of this sample as much as of the term. If the '
     'control has further missing terms, the conclusion strengthens. Relatedly, the preregistered '
     'four-feature specification was never actually estimated: home is identically one in the panel, '
     'its coefficient exactly zero, with home advantage entering through Elo’s +65 — a description '
     'error rather than a model error (predictions reproduce to 2.2 × 10⁻¹⁶), disclosed here and in '
     'Appendix Table A2.', False, False)])
PR([('8. Both null results rest on narrower ground than first recorded. ', True, False),
    ('H4’s conjunctive criterion fails in all eight specifications, but the to-next-event cell beats '
     'a coin flip before fees (0.5666, p = 0.0002) and its null rests on the 0.5 per cent fee '
     'assumption; the clean-exit subset is a diagnostic, not an implementable strategy, and was not '
     're-run «54g». H2’s fixed-0.05 percentile interval excludes zero; we read the wild cluster '
     'bootstrap-t instead on grounds this paper itself establishes, that interval comes from a '
     'corrected estimator with no original-scheme counterfactual, and both fixed-threshold cells '
     'condition on one anchor draw (item 6).', False, False)])
PR([('9. The overtime table. ', True, False),
    ('Excluding overtime games conditions on a post-forecast outcome; the with-overtime calibration '
     'table is the primary result and the without-overtime table only a contamination diagnostic. '
     'The ambiguity is not fully removable: on the V2-only record 4,913 playoff fourth-quarter '
     'ticks «54g» were genuinely undetermined between Q4 and overtime on the clock field alone. The '
     're-implementation identifies overtime games by a fifth period in the play-by-play instead, '
     'and does not reproduce the published direction of the without-overtime errors (Section 4.4).',
     False, False)])
PR([('10. The pipeline may hold undiscovered defects of a known class. ', True, False),
    ('The four defects of Section 3.4, plus a fifth at the analysis layer — a label '
     'join that multiplied 6,089 rows to 6,259 across 86 duplicate-second keys while leaving every '
     'high-information count correct — all reached results without raising an error. The fourth, '
     'the unread exchange contract, also passed every reconciliation check the first draft '
     'reported, because those checks compared outputs with earlier outputs and not the sample with '
     'the schedule. Its repair is incomplete: the eight opening games of the first round, and the '
     'first half of a ninth game, lie before the V1 scan window (Section 3.1), so the sample is 77 '
     'of 85 games. One live path still behaves this way: a '
     'missing Elo rating produces a warning and a silently dropped row. Any stage without an '
     'explicit sanity check is a stage where this class of error may persist.', False, False)])
PR([('11. Provenance. ', True, False),
    ('Every sample-dependent figure in this draft comes from a re-implementation of the analysis '
     'layer, not from run_all.py, which was not available where the correction was made. Each '
     're-implemented script was first required to reproduce the published V2-only values — the '
     'tick-level interval and both effective cluster counts exactly, the Webb p-value of 0.1193 '
     'exactly, the Murphy components to five decimals, the game-equal mean and the top-two share '
     'exactly — and the residuals are stated where they exist: the series MDE (0.0277 against '
     '0.0286), the Rademacher p (0.1256 against 0.1182), H3 definition A’s standard error (32 per '
     'cent larger), and the calibration levels. The authoritative run remains run_all.py against '
     'data/w5_v1merged/inplay_subset.parquet. Rebuilding the tick series also changed the '
     'play-by-play join for 0.4 per cent of previously sampled ticks, moving the effect on those '
     'ticks by +0.000008. For the V2-only package: the 2026-08-27 figures were produced on Windows '
     'under pandas 3.0.5 against artefacts created '
     'on macOS; 84 reconciliation checks pass and the counterfactual model reproduces to machine '
     'precision, so cross-environment determinism is established for the analysis paths — not for '
     'the collection layer, which was not re-run. Eighteen historical games are permanently absent '
     'to repeated upstream failures (ten in the earliest training season, none in the test season). '
     'Every bootstrap p carries a Monte-Carlo standard error of at most about 0.005 — small, not '
     'zero.', False, False)])
PR([('12. The Angelini verification and the literature search are both bounded. ', True, False),
    ('Our reading of Angelini et al. [8] rests on the peer-reviewed accepted manuscript (two '
     'byte-identical repository copies; Crossref reports no corrigendum); the paywalled version of '
     'record was not read, leaving proof-stage copyediting as residual risk, and the '
     'forward-citation scan of its 21 citing works has not been done. The negative result of Section '
     '2.3 is a targeted search (Crossref, arXiv, OpenAlex, web), not a systematic review with a '
     'recorded query string; it bounds what we can claim to "we found none", never "there are none".',
     False, False)])
PR([('13. Reach. ', True, False),
    ('One platform, one sport, one postseason, playoffs only. The regular season is deferred, not '
     'unavailable: it executed on the V1 exchange contracts, which the collection pipeline does not '
     'read, and the probe in Appendix Table A3 confirms those fills are recoverable from Polygon by '
     'the same method used for the playoff sample. Extending the collection to V1 across the season '
     'is the natural next step, and the inferential machinery of this paper applies to it unchanged '
     '— with a larger cluster count it would raise, not lower, the design’s resolution, so the '
     'identification boundary reported here is the boundary of the sample we collected, not of what '
     'the platform records. No extrapolation beyond high-stakes playoff markets is warranted from '
     'the present sample.', False, False)])
"""))

# ------------------------------------------------------------------ 8 Conclusion
OPS.append(('between', "P('On 161,444 in-play ticks from the 2026 NBA playoffs, the market holds a +0.0163 Brier advantage", "RULE()\n\n# ============================== REPRODUCIBILITY", r"""P('On 229,419 in-play ticks from the 2026 NBA playoffs, the market holds a +0.0060 Brier advantage '
  'over a preregistered win-probability model, and a flat tick-level bootstrap awards that advantage '
  'a confidence interval of [+0.0056, +0.0064]. Clustering at the series level widens the same '
  'interval 43.5-fold and it covers zero — but that is not a refutation, and treating it as one '
  'would repeat the original error in mirror image. The series-level minimum detectable effect is '
  '0.0275; the observed effect is 0.22 of it; post-hoc power is 8 per cent; a conventionally '
  'powered test would need on the order of 320 series, some twenty-one postseasons. "Not '
  'significant after clustering" is, in this design, arithmetic rather than evidence, and the real '
  'cost of flat resampling is not a wrong significance star — it is that the identification '
  'boundary never appears. The two unreported degrees of freedom divide asymmetrically: the '
  'inference level alone decides significance, while specification governs magnitude — one '
  'preregistered interaction term removes 50.1 per cent of the effect and is consistent with its '
  'concentration in two extreme-reversal Finals games, where a time-invariant lead coefficient errs '
  'most. The audit that found the first of those choices found two more inside our own pipeline. '
  'The collector had read one of two exchange contracts, and restoring the first round it had '
  'dropped cut the estimate from +0.0163 to +0.0060 while the tick-level interval went on excluding '
  'zero; the disequilibrium test’s comparison anchors were a single random draw, across which its '
  'clustered p-value runs from 0.001 to 0.99. And the boundary belongs to the design, not the '
  'method: on the same data, at nearly the same effective cluster count, the market’s '
  'reaction-speed advantage — 1.27 times its own minimum detectable effect — survives series-level '
  'clustering. What such a comparison can answer is set by choices that are rarely reported: the '
  'control’s specification, the resampling unit, what was collected, and the design’s detection '
  'capability. The last is the easiest to omit, and it is the one that determines whether the '
  'others mean anything.')
"""))

# ------------------------------------------------------------------ Reproducibility
OPS.append(('before', "P('All analysis-layer numbers regenerate from python run_all.py", r"""P('This statement has two parts. The corrected sample of this draft is built by '
  'nba_scrapers/_rebuild_v1merged.py from the V1 overlap scan (poly_data/_v1_rpc_scan.py) into '
  'data/w5_v1merged/, and its statistics come from nba_scrapers/_w8_reimpl.py, _w8_h234.py, '
  '_w8_diagnostics.py, _h2_anchor_sensitivity.py and _v12_descriptives.py — re-implementations '
  'validated against the published values, not run_all.py (Section 7, item 11). No file of the '
  'published V2-only package was modified. The paragraph that follows describes that V2-only '
  'package and is unchanged from the first draft.')
"""))

# ------------------------------------------------------------------ Appendix A1 (+ A3 at the end)
OPS.append(('between', "CAP('Table A1 — Per-game attribution, all 54 in-play games", "CAP('Table A2 — Original-scale coefficients.", r"""CAP('Table A1 — Per-game attribution, all 77 in-play games, ordered by contribution to the '
    '+0.005969 tick-weighted advantage. Source: data/w5_v1merged/v12_descriptives.json (per_game), '
    'computed by nba_scrapers/_v12_descriptives.py from data/w5_v1merged/inplay_subset.parquet and '
    'playoff_games.parquet; run on the V2-only sample the same script reproduces the published '
    'total (+0.016308) and top-two share (49.62%). Advantage = model Brier − market Brier, so '
    'positive favours the market; contribution = advantage × ticks / 229,419. Matchup is written '
    'home versus away and the final score follows the same order, as stored with each tick.')

A1_ROWS = @@A1_ROWS@@
TBL(['#', 'Game ID', 'Date', 'Matchup (home vs away)', 'Final', 'Ticks', 'Market Brier',
     'Model Brier', 'Advantage', 'Contribution'],
    [list(r) for r in A1_ROWS],
    widths=[430, 1100, 1000, 1500, 800, 800, 1000, 950, 900, 880], size=8)

"""))
OPS.append(('before', "doc.save('Zhang_IdentificationBoundary_v1.1_IEEE.docx')", r"""CAP('Table A3 — Scans of the V1 exchange contracts (0x4bfb41d5…8982e CTF Exchange and '
    '0xc5d563a3…20f80a NegRisk), public JSON-RPC. Sources: poly_data/data/v1_scan_stats_overlap.json, '
    'v1_scan_stats_probe.json.')
TBL(['Scan', 'Window', 'Blocks', 'V1 fills, platform-wide', 'NBA moneyline fills', 'Coverage'],
    [['Overlap scan (playoff sample)', '2026-04-21 00:00 UTC – 2026-04-29',
      '85,804,778–86,150,378', '55,673,797', '715,540', '25 markets'],
     ['Christmas-Day probe (regular season)', '2025-12-25, 13 hours',
      '80,779,578–80,802,978', '1,417,576', '74,045',
      '5 of 5 games played that day, 10.2K–15.6K fills each']],
    widths=[1900, 1700, 1700, 1400, 1300, 1360], size=9)

"""))
OPS.append(('code', "doc.save('Zhang_IdentificationBoundary_v1.1_IEEE.docx')", "doc.save(OUT_DOCX)"))
