# -*- coding: utf-8 -*-
"""v1.1 -> v1.2 replacement text, front matter through Section 4.

Each op is one of
  ('between', start_anchor, end_anchor, new_code)  replace [start, end) in the build script
  ('before',  anchor, new_code)                    insert new_code before anchor
  ('code',    old, new)                            exact replacement of build-script code
  ('st',      old, new)                            replace manuscript text, tolerant of the
                                                   build script's string line-wrapping
Typographic apostrophes only inside manuscript text: the build script single-quotes it.
"""

OPS = []

# ------------------------------------------------------------------ front matter
OPS.append(('between', "P('Jacob Zhang · Draft v1, 2026-08-28", "RULE()\n\nH('Abstract', 1)", r"""P('Jacob Zhang · Draft v1.2, 2026-11-23 · corrected sample (V1 + V2 exchange contracts) · '
  'target: International Journal of Forecasting (SSRN preprint first)', align=WD_ALIGN_PARAGRAPH.CENTER)
P('Status of this draft. Every sample-dependent number is computed on data/w5_v1merged/ (77 games, '
  '229,419 in-play ticks) by a re-implementation of the analysis layer — nba_scrapers/_w8_reimpl.py, '
  '_w8_h234.py, _w8_diagnostics.py, _h2_anchor_sensitivity.py, _v12_descriptives.py — each of which '
  'was first required to reproduce the published value on the V2-only sample; these are not '
  'run_all.py outputs (Section 7, item 11). Bootstrap quantities use B = 9,999. Minimum detectable '
  'effects use the analytic cluster-robust standard error, which reproduces the published series '
  'value of 0.0286 as 0.0277. A figure followed by «54g» has not been recomputed and is still the '
  'value from the 54-game V2-only sample. Figures 1–14 have not been regenerated; their captions '
  'are kept as placeholders. The sample is 77 of 85 playoff games: the eight opening games of the '
  'first round are still uncollected (Section 3.1).', italic=True)
"""))

# ------------------------------------------------------------------ abstract
OPS.append(('between', "P('Prediction-market prices are routinely benchmarked", "P('Keywords:", r"""P('Prediction-market prices are routinely benchmarked against statistical models, with '
  'tick-level data supplying apparent precision. We compare Polymarket’s in-play prices '
  'for the 2026 NBA playoffs (229,419 in-play price ticks across 77 games in 15 best-of-seven '
  'series) with a preregistered in-play win-probability model. A tick-level bootstrap delivers '
  'a decisive market advantage (Brier differential +0.006, 95% CI [+0.0056, +0.0064]). That '
  'finding does not survive its own design. Ticks are not independent observations: resampling '
  'at the series level widens the confidence interval forty-four-fold (wild cluster bootstrap-t, '
  'p = 0.55). A preregistered single-term counterfactual — adding one score-clock interaction '
  'to the benchmark model — shows that specification governs magnitude, removing half of the '
  'gap, while the inference level alone governs significance: the perturbed model still trails '
  'the market under tick-level resampling. We then quantify what the design can identify. The '
  'series-level minimum detectable effect is 0.028 — 4.6 times the observed effect (post-hoc '
  'power, 8%); a conventionally powered test of an effect this size would need on the order of '
  '320 series, some twenty-one postseasons. Across the quantities implied by the four '
  'preregistered hypotheses, detection under clustered inference is one-directional in the ratio '
  'of effect to minimum detectable effect: nothing at or above one goes undetected, and every '
  'non-detection lies below one. The effects above that threshold — the market’s twofold-faster '
  'price discovery after high-information events, and pre-fee price-path patterns that '
  'transaction costs eliminate — are detected; the headline accuracy advantage, at 0.22 times its '
  'minimum detectable effect, is not. The same audit found two further unreported choices inside '
  'our own pipeline: the exchange contract the collector read, which had silently removed most of '
  'the first round and whose correction cut the estimate from +0.016 to +0.006 without changing '
  'the tick-level verdict, and the random draw of comparison anchors in the disequilibrium test, '
  'across which the clustered p-value ranges from 0.001 to 0.99. The resampling unit is an '
  'unreported researcher degree of freedom in market-versus-model comparisons; it manufactures '
  'precision that a season of data does not possess.')
"""))

# ------------------------------------------------------------------ 1.1
OPS.append(('st', "and its bootstrap resampled 161,444 market ticks as if each were an independent observation:",
            "and its bootstrap resampled the 161,444 market ticks then in hand as if each were an independent observation:"))
OPS.append(('st', "is a confidence interval understated in width by a factor of 35 to 41, depending on whether",
            "is a confidence interval understated in width by a factor of 34 to 44 on the corrected sample of Section 3.1, depending on whether"))
OPS.append(('before', "H('1.2 From two degrees of freedom to an identification boundary', 2)", r"""P('The audit did not stop at the resampling unit, and this version of the paper differs from its '
  'first draft because of it. Tracing the sample back to the chain showed that the collector read '
  'one of the two exchange contracts Polymarket ran during the playoffs, which had removed most of '
  'the first round without raising an error (Section 3.1); and re-running the disequilibrium test '
  'showed that its comparison group is a single random draw under a fixed seed (Section 5.6). Both '
  'are the same kind of object as the resampling unit — a choice that production code answers by '
  'convention and that nothing downstream records — and both were found by asking of our own '
  'pipeline the question this paper asks of the literature. Every sample-dependent number below is '
  'computed on the corrected sample; where the first draft’s value is instructive it is quoted '
  'beside it and labelled as the V2-only record.')

"""))

# ------------------------------------------------------------------ 1.2 (Tables 1 and 2)
OPS.append(('between', "CAP('Table 1 — Specification × inference (Exhibit A).", "P('One sentence of thesis:", r"""CAP('Table 1 — Specification × inference (Exhibit A). Estimand: mean per-tick (model Brier '
    '− market Brier); positive = market more accurate. v1 = locked control; v2 = v1 plus one '
    'interaction term (Section 4.2). Source: data/w5_v1merged/w8_reimpl_results.json, B = 9,999.')
TBL(['', 'Tick-level flat bootstrap', 'Series-level wild cluster bootstrap-t'],
    [['v1 (no interaction)',
      '+0.005969, 95% CI [+0.00557, +0.00638] → reads as a finding',
      'p = 0.5482 (Rademacher) / 0.5498 (Webb)'],
     ['v2 (+ one interaction)',
      '+0.002976, 95% CI [+0.00259, +0.00336] → reads as a finding',
      'p = 0.7434 / 0.7458']],
    widths=[2000, 4000, 3360])
P('Three sentences exhaust the table. First, two of the four cells produce a "finding", and both '
  'sit on the tick row: significance is set entirely by the inference axis. Second, the '
  'specification axis governs magnitude — v2 retains 49.9% of the v1 effect, so the single '
  'interaction term accounts for 50.1% of it — but changes no cell’s significance reading; the '
  'specification defect alone is not sufficient to produce the finding, since the v1 series cell '
  'is null with the defect intact. Third, this table cannot show '
  'that the market has no advantage. It shows only that the published conclusion is decided by '
  'two unreported choices — and to see why the series-row nulls carry so little information, a '
  'second table is needed.')
CAP('Table 2 — Effect size against minimum detectable effect (Exhibit B). All rows at the '
    'series level unless labelled (game). MDE(80%) = (t_0.975,G−1 + t_0.80,G−1) × SE_cluster, with '
    'the analytic cluster-robust standard error; power is post-hoc at the observed effect, shifted '
    'central-t convention (Section 4.5); "G needed" assumes SE ∝ 1/√G at fixed cluster composition '
    'and is an order-of-magnitude statement. "Detected" = series-level wild cluster bootstrap-t '
    'rejects at 5%. H2’s primary row is reported across random-anchor redraws (ratio and power at '
    'the median draw); rows marked † condition on a single anchor draw and are not counted as '
    'detections or non-detections (Section 5.6). Sources: data/w5_v1merged/w8_reimpl_results.json, '
    'w8_h234_reimpl.json, h2_clustered_across_anchors.json; B = 9,999.')
TBL(['Quantity', 'Effect', 'MDE(80%)', 'Effect/MDE', 'Post-hoc power', 'G needed for 80%', 'Detected'],
    @@TABLE2_ROWS@@,
    widths=[2600, 900, 1000, 1000, 1300, 1500, 1060], size=10)
P('The reading order matters. Table 1 invites the interpretation "clustering made the result '
  'insignificant". Table 2 replaces it: the series-level minimum detectable effect for the '
  'accuracy comparison is 0.0275, and the observed effect is 0.22 of that. It is not that '
  'clustering removed the effect; it is that this design never had the resolution to measure an '
  'effect of this size, and flat tick resampling concealed that boundary. The two tables must be '
  'read together — the first shows the disagreement, the second shows which side of it is '
  'informative. Detection in Table 2 is one-directional in effect/MDE: no quantity at or above '
  '1× went undetected, and every non-detection lies below 1× (one cell at 0.85× is detected, '
  'which a power of roughly two-thirds permits; the separation claim is one-directional, not '
  'exact). One row is held out of that count: H2’s fixed-0.10 cell sits at 1.08× and rejects, but '
  'on a single anchor draw, and Section 5.6 explains why a single draw is not a result.')
"""))

# ------------------------------------------------------------------ 1.3
OPS.append(('between', "P('This paper makes four contributions", "P('Three non-claims, each load-bearing.", r"""P('This paper makes four contributions, each mapped to a results subsection. (a) It quantifies '
  'the precision overstatement of flat tick resampling inside a market-versus-model comparison: '
  'confidence-interval width understated ×33.8 at the game level and ×43.5 at the series level '
  '(Section 5.2). (b) It reports the design’s identification boundary: series-level MDE(80%) = '
  '0.0275 against an observed +0.0060 (0.22×, post-hoc power 8%), with on the order of 320 series — '
  'some twenty-one postseasons — needed for a conventionally powered test (Section 5.5); to our '
  'knowledge, on the targeted search reported in Sections 2.3 and 7, the power of such a '
  'comparison has not previously been reported. (c) It provides a positive control showing the '
  'inferential instrument discriminates rather than destroys: under nearly identical effective '
  'cluster counts (13.54 vs 13.29), the market’s reaction-speed advantage is 1.27× its MDE and '
  'survives series-level clustering at p = 0.0025 (Section 5.8). (d) It documents two further '
  'unreported degrees of freedom of the same kind, both found in its own pipeline: the exchange '
  'contract a collector reads, whose correction moved the headline estimate by thirteen times the '
  'width of its tick-level interval (Sections 3.1 and 5.1), and the random draw of a '
  'matched-anchor comparison group, across which one clustered test returns p-values from 0.0009 '
  'to 0.99 (Section 5.6). The observation that the BCa interval is not a conservative default in '
  'the near-symmetric few-cluster regime is retained as a methodological note in Section 4.3 '
  'rather than as a contribution.')
"""))

# ------------------------------------------------------------------ 2
OPS.append(('st', "the regime our +0.0163 estimate lives in,", "the regime our +0.006 estimate lives in,"))
OPS.append(('st', "rule of thumb that makes 9.50 effective clusters disqualifying",
            "rule of thumb that makes 13.29 effective clusters disqualifying"))

# ------------------------------------------------------------------ 3.1
OPS.append(('between', "P('Our market data are the complete set of on-chain trades", "H('3.2 Game data and the historical panel', 2)", r"""P('Our market data are the on-chain fills in Polymarket’s NBA game-winner (moneyline) contracts. '
  'Polymarket ran two generations of its Conditional Token Framework exchange during the sample '
  'window: the V2 contract recorded its first fill on 2026-04-03, and the V1 contracts stayed live '
  'until the formal migration on 2026-04-28, ten days into the playoffs. The collection pipeline '
  'reads V2 chain events through an Envio HyperSync indexer; scanning 329,976,680 V2 OrderFilled '
  'events yielded 1,989,250 labelled moneyline trades from a candidate universe of 1,425 NBA '
  'moneyline markets spanning October 2025 to June 2026. That scan alone leaves the playoff sample '
  'incomplete, because the first round traded almost entirely on V1 — and the first draft of this '
  'paper was written on it. A second scan of both V1 exchange contracts over the overlap window, '
  'blocks 85,804,778 to 86,150,378 (2026-04-21 00:00 UTC to 2026-04-29), returned 55,673,797 V1 '
  'fills platform-wide, of which 715,540 matched the NBA moneyline universe across 25 markets. The '
  'two records are disjoint by construction: a fill is emitted by exactly one exchange contract, '
  'the V1 and V2 event signatures differ, and the V1 series ends at 2026-04-28 11:00 UTC, where '
  'the V2 series takes over.')
P('The merged record is the sample used throughout: 2,704,790 trades in 96 markets. Seventy-seven '
  'of those markets match a game that was actually played, by date and team set against ESPN’s '
  'scoreboard; the other 19 were opened in advance for games that a series ended before reaching. '
  'The 77 games were played between 2026-04-20 and 2026-06-13 and yield 664,431 price ticks, of '
  'which 229,419 are in-play. The correction is not marginal. On the V2 record alone, eight '
  'first-round games dated 2026-04-21 to 2026-04-27 carried between 2 and 28 trades each, 49 in '
  'total, while the same games carry 641,737 fills on V1; seventeen further first-round games — '
  'three played on 2026-04-20 and fourteen between 2026-04-21 and 2026-04-27 — had no V2 trade at '
  'all and were absent from the game census entirely. Because the play-by-play collection targeted '
  'the market list that census produced, those seventeen games were never scraped either; the '
  'choice of contract silently determined which games existed. After the merge no game in the '
  'sample is degenerate: across the 77 games the trade count runs from 6,554 to 90,083 (median '
  '30,449), and the sparsest game carries 1,125 in-play ticks, against six games with none and two '
  'with exactly one on the V2 record.')
P('The correction is itself incomplete, and we report where. The V1 scan opens at 2026-04-21 '
  '00:00 UTC. The eight opening games of the first round, dated 2026-04-18 and 2026-04-19, have '
  'markets in the candidate universe and no fill in either record: they traded on V1 before the '
  'window and are not in the sample, which therefore holds 77 of the 85 games we count in the 2026 '
  'playoffs. «CHECK: 85 is inferred from the eight unfilled candidate markets and from series '
  'lengths (one series has three games in the sample, which no best-of-seven permits); confirm '
  'against the ESPN schedule.» One further game, Cleveland–Toronto on 2026-04-20, was in progress '
  'when the window opened and enters from 1,617 seconds remaining, with 1,276 in-play ticks. '
  'Extending the V1 scan back by three days closes both gaps, and is the first item of further '
  'work.')
P('The 2025-26 regular season is not in the sample, and the reason is a collection decision rather '
  'than a property of the chain. Those fills also executed on V1, and we did not extend the scan '
  'to them. A probe reported in Appendix Table A3 shows they are recoverable by exactly the method '
  'used here: scanning the V1 contracts over a thirteen-hour window on 2025-12-25 returned 74,045 '
  'NBA moneyline fills across all five games played that day, at per-game volumes comparable to '
  'the playoff sample. The regular season is therefore deferred, not unavailable, and the '
  'consequence for interpretation is stated once and not softened: this study characterises '
  'prediction-market behaviour in high-stakes playoff markets, and extrapolation to the regular '
  'season is not warranted from this sample. One clarification belongs here: the live order book '
  'is a different object from the settled fills used throughout. It resides off-chain in '
  'Polymarket’s CLOB and survives only where it was polled through the exchange API at the time; '
  'nothing in this paper uses it.')
P('One construction step is named because getting it wrong is silent: the trade record identifies '
  'the traded side positionally, and that position does not map consistently to home and away — '
  'neither convention held for more than about 60 per cent of the 49 highest-liquidity markets we '
  'tested. We resolved the mapping market by market against each market’s own outcome labels, '
  'verified for all 77 games, because an inverted mapping would flip the implied home-win '
  'probability globally and raise no error anywhere downstream. The resulting series records the '
  'home-side price at every second in which a trade occurred and is piecewise constant between '
  'ticks; across the 77 games it holds 664,431 ticks.')

"""))

# ------------------------------------------------------------------ 3.2 (first paragraph)
OPS.append(('between', "P('Game-level data come from ESPN’s public NBA API", "P('The model’s training data are separate.", r"""P('Game-level data come from ESPN’s public NBA API, which returns second-level wallclock '
  'timestamps for each play. For the 77 playoff games we collected 37,858 play-by-play events and '
  'derived a labelled event table of 8,988 events: 8,864 scoring events plus 124 non-scoring ones '
  '(ejections, technicals, and missed clutch-time free throws). Of these, 2,104 are flagged as '
  'high-information, and the flag is dominated by a single subtype: 1,819 of the 2,104 — 86 per '
  'cent — are three-pointers.')
"""))

# ------------------------------------------------------------------ 3.3 (+ Table 3)
OPS.append(('between', "P('We restrict attention to in-play ticks:", "H('3.4 Three silent data defects', 2)", r"""P('We restrict attention to in-play ticks: ticks preceded by a play-by-play event (excluding '
  'pre-tip-off trading) whose preceding event is not the terminal marker (excluding post-game '
  'settlement trading). This leaves 229,419 ticks — 34.5 per cent of the 664,431 collected — over '
  'all 77 games and all 15 series. No game is lost at this step: per-game in-play tick counts run '
  'from 1,125 to 5,614, with a median of 2,984. Cluster sizes remain uneven, so the nominal cluster '
  'count overstates the information available: the Herfindahl effective cluster count (Section '
  '4.3) is 70.52 at the game level and 13.29 at the series level.')
P('On the V2-only record the same restriction left 161,444 ticks over 54 games — six games with no '
  'in-play tick, two with exactly one — and effective counts of 47.25 and 9.50, and the first '
  'draft of this paper argued that the attrition ran in its favour. With the first round restored '
  'there is no attrition at this step to characterise, and that argument is withdrawn rather than '
  'revised. What the restored games did to the estimate is reported in Section 5.3: they run '
  'against the market.')
CAP('Table 3 — Sample description. Sources: column 3; construction scripts in nba_scrapers/.')
TBL(['', 'Count', 'Source'],
    [['OrderFilled events scanned (V2, blocks 84,902,353–89,864,986)', '329,976,680',
      'sample/nba_liquidity_distribution.md'],
     ['OrderFilled events scanned (V1, blocks 85,804,778–86,150,378)', '55,673,797',
      'poly_data/data/v1_scan_stats_overlap.json'],
     ['Candidate NBA moneyline markets (Oct 2025 – Jun 2026)', '1,425', 'sample/_nba_extract.log'],
     ['Markets with any trade: V2 / V1 overlap / merged', '79 / 25 / 96',
      'sample/nba_per_market_liquidity.parquet; data/w5_v1merged/trades_merged.parquet'],
     ['Labelled moneyline trades: V2 / V1 overlap / merged', '1,989,250 / 715,540 / 2,704,790', 'same'],
     ['Markets matched to a played game', '77', 'data/w5_v1merged/playoff_games.parquet'],
     ['First-round openers with a candidate market and no collected fill', '8',
      'sample/nba_ml_market_universe.parquet'],
     ['Market price ticks (77 games)', '664,431', 'data/w5_v1merged/market_p_series.parquet'],
     ['In-play ticks (analysis sample; 77 games)', '229,419', 'data/w5_v1merged/inplay_subset.parquet'],
     ['In-play ticks per game: min / median / max', '1,125 / 2,984 / 5,614',
      'data/w5_v1merged/v12_descriptives.json'],
     ['Series represented', '15 of 15', 'same'],
     ['Effective clusters (Herfindahl), game / series', '70.52 / 13.29',
      'data/w5_v1merged/w8_reimpl_results.json'],
     ['Playoff play-by-play events / labelled / high-information', '37,858 / 8,988 / 2,104',
      'data/w5_v1merged/playoff_pbp.parquet; events_with_labels.parquet'],
     ['Historical games / rows (6 seasons)', '7,698 / 3,623,783', 'data/espn/historical_pbp_*.parquet'],
     ['Games in Elo series (12 exhibitions removed)', '7,686', 'data/models/nba_elo_series.parquet'],
     ['Training panel (5 seasons; 2025-26 held out for Elo only)', '6,455 games / 900,689 rows',
      'data/models/training_panel.parquet']],
    widths=[3400, 2000, 3960], size=10)

"""))

# ------------------------------------------------------------------ 3.4
OPS.append(('code', "H('3.4 Three silent data defects', 2)", "H('3.4 Four silent data defects', 2)"))
OPS.append(('before', "RULE()\n\n# ============================== 4 METHOD", r"""P('A fourth defect belongs with them. It was found only after the first draft of this paper had '
  'been written, and it is the most consequential of the four: the single hard-coded exchange '
  'address behind Section 3.1. The collector read one contract '
  '(poly_data/update_utils/update_chain.py:41); the first ten days of the playoffs traded on '
  'another; nothing failed. The games it removed did not appear as missing — they did not appear '
  'at all, because the game census was built from the trades the collector returned. The first '
  'draft explained the absence of the regular season by a third-party note about a deprecated '
  'subgraph indexer (poly_data/README.md:12), which is a statement about an indexer and not about '
  'the chain; the V1 contracts had never been scanned. Repairing the defect moved the headline '
  'estimate from +0.016308 to +0.005969, the largest change any of the four produced.')
"""))

# ------------------------------------------------------------------ 4.3
OPS.append(('st', "tick counts correlate with the per-game advantage (Pearson +0.371, Spearman +0.207) and negatively with the final margin (Spearman −0.596) — close games generate more ticks, and close games are where the market’s advantage concentrates — and the gap between the two weightings (+0.016308 versus +0.012725, a 22% reduction) is the size of that correlation’s effect.",
            "tick counts correlate strongly and negatively with the final margin (Spearman −0.599) — close games generate more ticks — and only weakly with the per-game advantage itself (Pearson +0.105, Spearman −0.005); the gap between the two weightings (+0.005969 versus +0.004277, a 28% reduction) is carried by a handful of heavily traded games rather than by a general tendency, which Section 5.3 documents. (On the V2-only record the same correlations were +0.371 and +0.207, inflated by two single-tick games.)"))
OPS.append(('st', "[24]: 47.25 at the game level, 9.50 at the series level.", "[24]: 70.52 at the game level, 13.29 at the series level."))
OPS.append(('st', "so at 9.50 the percentile interval cannot carry the series-level conclusion.",
            "so at 13.29 the percentile interval cannot carry the series-level conclusion."))
OPS.append(('st', "at B = 9,999 the two differ by 0.001 on the headline test (0.1182 versus 0.1193), so no conclusion rests on the weight choice. (At B = 999 the two differed by 0.024 — agreement is a property the larger draw count established, not one we assume.)",
            "at B = 9,999 the two differ by 0.002 on the headline test (0.5482 versus 0.5498), so no conclusion rests on the weight choice. (On the V2-only record at B = 999 the two differed by 0.024 «54g» — agreement is a property the larger draw count established, not one we assume.)"))
OPS.append(('st', "and the fraction of bootstrap draws below the point estimate 0.5003 and 0.5133 —",
            "and the fraction of bootstrap draws below the point estimate 0.5003 and 0.5133 «54g: all six BCa diagnostics» —"))
OPS.append(('st', "And every reported p-value comes from the canonical output files in data/w8/; a sensitivity script",
            "And every reported p-value comes from the output file named in its caption (data/w5_v1merged/ for the corrected sample); on the V2-only record a sensitivity script"))
OPS.append(('st', "re-runs the same test prints values within about 1.5", "that re-ran the same test printed values within about 1.5"))
OPS.append(('st', "absolute-divergence distribution (0.1815) and at two fixed thresholds;",
            "absolute-divergence distribution (0.1870) and at two fixed thresholds;"))
OPS.append(('st', "not a reproduction of it. Reaction speed (H3) measures",
            "not a reproduction of it. The anchor positions are themselves a random draw, and Section 5.6 reports the statistic across redraws rather than at one seed. Reaction speed (H3) measures"))

# ------------------------------------------------------------------ 4.4
OPS.append(('st', "carries the same 0.24980 for the market and for the model.", "carries the same 0.24995 for the market and for the model."))
OPS.append(('st', "the gap attributable to resolution is not invariant to it — 86, 88, 90 and 79 per cent at 10, 20, 30 and 50 bins;",
            "the gap attributable to resolution is not invariant to it — 77, 73, 74 and 56 per cent at 10, 20, 30 and 50 bins, against 86, 88, 90 and 79 on the V2-only record;"))
OPS.append(('st', "overtime games account for 15.05 per cent of the playoff sample’s fourth-quarter ticks",
            "overtime games account for 12.66 per cent of the playoff sample’s fourth-quarter ticks"))
OPS.append(('st', "conditions on an outcome realised after the tick being scored, and all three mean absolute errors rise when it is done.",
            "conditions on an outcome realised after the tick being scored. «CHECK: on the V2-only record the published without-overtime errors rose; the re-implementation, which identifies overtime games by a fifth period in the play-by-play rather than by the clock field, has all three fall on both samples. The direction is unresolved; the ordering is the same either way.»"))

# ------------------------------------------------------------------ 4.5
OPS.append(('st', "two-sided, α = 0.05, with the cluster-robust standard error read from the B = 9,999 outputs and degrees of freedom ν = G − 1 on the nominal cluster count; the implied sample size for 80 per cent power assumes SE ∝ 1/√G at fixed cluster composition (data/w8/power_mde.json, method field).",
            "two-sided, α = 0.05, with degrees of freedom ν = G − 1 on the nominal cluster count and the analytic cluster-robust standard error — the first draft read the standard error from the bootstrap outputs instead, and on the V2-only record the two conventions give series values of 0.0277 and 0.0286, so the ratios below are indicative to about 5 per cent; the implied sample size for 80 per cent power assumes SE ∝ 1/√G at fixed cluster composition (data/w5_v1merged/w8_reimpl_results.json)."))
OPS.append(('st', "using ν = G_eff − 1 would raise H1’s series MDE from 0.0286 to approximately 0.030 (effect/MDE 0.57× → 0.54×) «CHECK: ≈0.030 is Lane A’s hand calculation recorded in the outline, not yet a power_mde.json field», so the convention",
            "using ν = G_eff − 1 would raise H1’s series MDE from 0.0275 to 0.0278 (effect/MDE 0.217× → 0.214×), so the convention"))
OPS.append(('st', "at G_eff ≈ 9.5 the wild bootstrap’s true rejection behaviour may deviate in either direction, and the simulated power curve that would check this has not been run",
            "at G_eff ≈ 13.3 the wild bootstrap’s true rejection behaviour may deviate in either direction, and the simulated power curve that would check this has not been run"))
OPS.append(('st', "that matches the MDE formula (33.8% for H1 at the series level), and the exact noncentral-t value (35.9%) is reported alongside in the source file.",
            "that matches the MDE formula (7.9% for H1 at the series level); the exact noncentral-t value is 9.3%."))
OPS.append(('st', "(high-information minus other events, −17.6 s), which is the estimand",
            "(high-information minus other events, −18.7 s), which is the estimand"))
OPS.append(('st', "the headline medians of Section 5.8 (39 s versus 19 s) are a different summary",
            "the headline medians of Section 5.8 (37 s versus 16 s) are a different summary"))
OPS.append(('st', "while ν = G_eff − 1 = 8.50 gives 3.169, a factor of 1.052 that carries H1’s series MDE from 0.0286 to 0.030 and its effect/MDE from 0.57× to 0.54×.",
            "while ν = G_eff − 1 = 12.29 gives 3.045, a factor of 1.011 that carries H1’s series MDE from 0.0275 to 0.0278 and leaves its effect/MDE at 0.21–0.22×."))
OPS.append(('st', "H1’s 0.57× lies below that line, and the 33.8 per cent we report is the value of that statement, not an independent one.",
            "H1’s 0.22× lies far below that line, and the 8 per cent we report is the value of that statement, not an independent one."))
OPS.append(('st', "so 15 × (0.0286/0.0163)² ≈ 46 series.", "so 15 × (0.0275/0.0060)² ≈ 320 series."))
