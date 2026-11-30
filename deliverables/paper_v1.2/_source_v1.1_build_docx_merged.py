# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

FONT = 'Times New Roman'
BODY = 11

doc = Document()

sec = doc.sections[0]
sec.page_width  = Inches(8.5)
sec.page_height = Inches(11)
for a in ('top_margin','bottom_margin','left_margin','right_margin'):
    setattr(sec, a, Inches(1))

def _setfont(style, size, bold=False):
    style.font.name = FONT
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.color.rgb = RGBColor(0, 0, 0)
    rpr = style.element.get_or_add_rPr()
    rf = rpr.get_or_add_rFonts()
    for tag in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(tag), FONT)

_setfont(doc.styles['Normal'], BODY)
doc.styles['Normal'].paragraph_format.space_after = Pt(6)
doc.styles['Normal'].paragraph_format.line_spacing = 1.15
for h in ('Heading 1', 'Heading 2', 'Heading 3', 'Title'):
    _setfont(doc.styles[h], BODY, bold=True)
    doc.styles[h].paragraph_format.space_before = Pt(12)
    doc.styles[h].paragraph_format.space_after = Pt(4)

def _fix(run, size=BODY, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rf = run._element.get_or_add_rPr().get_or_add_rFonts()
    for tag in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(tag), FONT)
    return run

def P(text='', italic=False, bold=False, size=BODY, align=None):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    if text:
        _fix(p.add_run(text), size, bold, italic)
    return p

def PR(parts, size=BODY):
    """parts: list of (text, bold, italic)"""
    p = doc.add_paragraph()
    for t, b, i in parts:
        _fix(p.add_run(t), size, b, i)
    return p

def H(text, lvl):
    p = doc.add_heading(text, level=lvl)
    for r in p.runs:
        _fix(r, BODY, bold=True)
    return p

def TITLE(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fix(p.add_run(text), 14, bold=True)
    return p

def DISP(text):
    """Small display equation - deliberately lighter than the MDE display."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fix(p.add_run(text), BODY, bold=False, italic=True)
    return p

def MAINDISP(text):
    """The paper's one dominant display (MDE). Bold + centred + spaced."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(10)
    _fix(p.add_run(text), BODY, bold=True)
    return p

def REFPARA(num, auth, title, jrnl, tail):
    from docx.shared import Inches as _In
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = _In(0.45)
    p.paragraph_format.first_line_indent = _In(-0.45)
    p.paragraph_format.space_after = Pt(4)
    _fix(p.add_run(num + ' '), BODY); _fix(p.add_run(auth), BODY)
    _fix(p.add_run(title), BODY); _fix(p.add_run(jrnl), BODY, italic=True)
    _fix(p.add_run(tail), BODY)
    return p

def CAP(text):
    """Table / figure caption."""
    p = doc.add_paragraph()
    _fix(p.add_run(text), BODY, bold=False, italic=True)
    return p

def TBL(headers, rows, widths=None, size=None):
    size = size or BODY
    ncol = len(headers)
    t = doc.add_table(rows=1, cols=ncol)
    t.style = 'Table Grid'
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    total = 9360  # DXA content width (6.5in)
    if widths is None:
        widths = [total // ncol] * ncol
        widths[-1] = total - sum(widths[:-1])
    hdr = t.rows[0].cells
    for j, htxt in enumerate(headers):
        hdr[j].text = ''
        _fix(hdr[j].paragraphs[0].add_run(str(htxt)), size, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for j, val in enumerate(row):
            cells[j].text = ''
            _fix(cells[j].paragraphs[0].add_run(str(val)), size)
    from docx.oxml import OxmlElement
    for r in t.rows:
        for j, c in enumerate(r.cells):
            tcPr = c._tc.get_or_add_tcPr()
            tcW = tcPr.find(qn('w:tcW'))
            if tcW is None:
                tcW = OxmlElement('w:tcW'); tcPr.append(tcW)
            tcW.set(qn('w:w'), str(widths[j])); tcW.set(qn('w:type'), 'dxa')
    grid = t._tbl.find(qn('w:tblGrid'))
    if grid is not None:
        for j, gc in enumerate(grid.findall(qn('w:gridCol'))):
            gc.set(qn('w:w'), str(widths[j]))
    doc.add_paragraph()
    return t

def RULE():
    P('———')

# ============================== FRONT MATTER ==============================
TITLE('The Identification Boundary of In-Play Market-versus-Model Comparisons: '
      'Minimum Detectable Effects under Cluster Dependence')
P('Jacob Zhang · Draft v1, 2026-08-28 · target: International Journal of Forecasting '
  '(SSRN preprint first)', align=WD_ALIGN_PARAGRAPH.CENTER)
P('Numbers are B = 9,999 finals from data/w8/ unless a caption says otherwise; '
  'python run_all.py regenerates the analysis layer.', italic=True)
RULE()

H('Abstract', 1)
P('Prediction-market prices are routinely benchmarked against statistical models, with '
  'tick-level data supplying apparent precision. We compare Polymarket’s in-play prices '
  'for the 2026 NBA playoffs (161,444 in-play price ticks across 54 games in 15 best-of-seven '
  'series) with a preregistered in-play win-probability model. A tick-level bootstrap delivers '
  'a decisive market advantage (Brier differential +0.016, 95% CI [+0.0159, +0.0168]). That '
  'finding does not survive its own design. Ticks are not independent observations: resampling '
  'at the series level widens the confidence interval forty-fold (wild cluster bootstrap-t, '
  'p = 0.12). A preregistered single-term counterfactual — adding one score-clock interaction '
  'to the benchmark model — shows that specification governs magnitude, retaining 71% of the '
  'gap, while the inference level alone governs significance: the perturbed model still trails '
  'the market under tick-level resampling. We then quantify what the design can identify. The '
  'series-level minimum detectable effect is 0.029 — 1.76 times the observed effect (post-hoc '
  'power, 34%); roughly three postseasons would be required to test the accuracy hypothesis at '
  'conventional power. Across the quantities implied by the four preregistered hypotheses, '
  'detection under clustered inference is one-directional in the ratio of effect to minimum '
  'detectable effect: nothing at or above one goes undetected, and every non-detection lies '
  'below one. The effects above that threshold — the market’s twofold-faster price discovery '
  'after high-information events, and pre-fee price-path patterns that transaction costs '
  'eliminate — are detected; the headline accuracy advantage, at 0.57 times its minimum '
  'detectable effect, is not. The resampling unit is an unreported researcher degree of freedom '
  'in market-versus-model comparisons; it manufactures precision that a season of data does not '
  'possess.')
P('Keywords: prediction markets; in-play forecasting; Brier score; cluster-robust inference; '
  'wild cluster bootstrap; minimum detectable effect')
RULE()

# ============================== 1 INTRODUCTION ==============================
H('1 Introduction', 1)
H('1.1 Twenty-five hours between two drawers', 2)
P('On 2026-07-08 at 19:34, the training script for this project’s win-probability model '
  'recorded, in its own docstring, why its data could not be split at random: "807K rows but '
  'only 6,387 games -- ~126 correlated rows per game."¹ The author computed the within-game '
  'dependence, named it, and chose a by-season split specifically to keep near-duplicate '
  'snapshots of the same game from leaking across the partition (train_wp_model.py:5-8). '
  'Twenty-five hours later, the same author wrote the accuracy analysis for the same project, '
  'and its bootstrap resampled 161,444 market ticks as if each were an independent observation: '
  'idx = RNG.integers(0, n, n) (h1_accuracy.py:33). The consequence, established in Section 5.2, '
  'is a confidence interval understated in width by a factor of 35 to 41, depending on whether '
  'games or series are taken as the resampling unit.')
P('We open with this case — from our own project, reported as a self-audit — because it '
  'identifies the mechanism more precisely than any survey of published work could. The error '
  'did not come from ignorance of the dependence; the dependence had been quantified by the same '
  'person, for the same data, the previous day. It came from a cognitive partition: "how to split '
  'train and test" and "what unit to resample for inference" are stored in separate drawers, and '
  'production code answers the second question by implicit convention rather than by a defended '
  'choice in the record. Our reading of the literature (Section 2.3) is consistent with this: we '
  'found no published market-versus-model comparison that pools intra-event quotes and resamples '
  'them i.i.d. — and none that warns against doing so. The resampling unit is an unreported '
  'researcher degree of freedom.')
P('That raises the question this paper answers. If flat resampling can understate interval width '
  'forty-fold, then a reported confidence interval says little by itself; the informative quantity '
  'is what effect size the design could have detected at all.')

H('1.2 From two degrees of freedom to an identification boundary', 2)
P('We hold the estimand fixed — the market’s Brier-score advantage over the model on the 2026 '
  'NBA playoff sample — and vary only two choices that this literature does not systematically '
  'report: the specification of the control model, and the unit at which forecast errors are '
  'resampled. Table 1 shows the resulting 2×2.')
CAP('Table 1 — Specification × inference (Exhibit A). Estimand: mean per-tick (model Brier '
    '− market Brier); positive = market more accurate. v1 = locked control; v2 = v1 plus one '
    'interaction term (Section 4.2). Source: data/w8/h1_v2_counterfactual.json (central_table), '
    'B = 9,999.')
TBL(['', 'Tick-level flat bootstrap', 'Series-level wild cluster bootstrap-t'],
    [['v1 (no interaction)',
      '+0.016308, 95% CI [+0.01586, +0.01676] → reads as a finding',
      'p = 0.1182 (Rademacher) / 0.1193 (Webb)'],
     ['v2 (+ one interaction)',
      '+0.011518, 95% CI [+0.01113, +0.01193] → reads as a finding',
      'p = 0.1995 / 0.2050']],
    widths=[2000, 4000, 3360])
P('Three sentences exhaust the table. First, two of the four cells produce a "finding", and both '
  'sit on the tick row: significance is set entirely by the inference axis. Second, the '
  'specification axis governs magnitude — v2 retains 70.6% of the v1 effect, so the single '
  'interaction term accounts for 29.4% of it — but changes no cell’s significance reading; the '
  'specification defect alone is not sufficient to produce the finding '
  '(sufficiency.specification_defect_alone_sufficient = false). Third, this table cannot show '
  'that the market has no advantage. It shows only that the published conclusion is decided by '
  'two unreported choices — and to see why the series-row nulls carry so little information, a '
  'second table is needed.')
CAP('Table 2 — Effect size against minimum detectable effect (Exhibit B). All rows at the '
    'series level unless labelled (game). MDE(80%) = (t_0.975,G−1 + t_0.80,G−1) × SE_cluster; '
    'power is post-hoc at the observed effect, shifted central-t convention (Section 4.5); '
    '"G needed" assumes SE ∝ 1/√G at fixed cluster composition and is an order-of-magnitude '
    'statement. "Detected" = series-level wild cluster bootstrap-t rejects at 5%. Source: '
    'data/w8/power_mde.json (all 16 rows), B = 9,999 inputs.')
TBL(['Quantity', 'Effect', 'MDE(80%)', 'Effect/MDE', 'Post-hoc power', 'G needed for 80%', 'Detected'],
    [['H1 v1 advantage (game)', '+0.0163', '0.0231', '0.70×', '50%', '109 games', 'no'],
     ['H1 v1 advantage', '+0.0163', '0.0286', '0.57×', '33.8%', '46 series', 'no'],
     ['v2 advantage', '+0.0115', '0.0250', '0.46×', '23%', '71 series', 'no'],
     ['H2 density diff, dynamic p90 (primary)', '+0.0053', '0.0174', '0.31×', '13%', '148 series', 'no'],
     ['H2 density diff, fixed 0.05', '+0.0133', '0.0189', '0.70×', '49%', '28 series', 'no'],
     ['H2 density diff, fixed 0.10', '+0.0028', '0.0319', '0.09×', '6%', '1,807 series', 'no'],
     ['H3 mean gap, definition A', '−17.6 s', '10.4 s', '1.69×', '99%', '5 series', 'yes'],
     ['H3 mean gap, definition B', '−16.3 s', '7.1 s', '2.28×', '100%', '3 series', 'yes'],
     ['H4 hit rate, event/1 min', '+0.026', '0.050', '0.51×', '27%', '50 series', 'no'],
     ['H4 hit rate, event/5 min', '−0.023', '0.095', '0.25×', '10%', '214 series', 'no'],
     ['H4 hit rate, event/10 min', '−0.098', '0.115', '0.85×', '66%', '18 series', 'yes'],
     ['H4 hit rate, event/to-next-event', '+0.064', '0.050', '1.28×', '95%', '8 series', 'yes'],
     ['H4 hit rate, diff/1 min', '−0.030', '0.035', '0.85×', '66%', '18 series', 'yes'],
     ['H4 hit rate, diff/5 min', '−0.106', '0.101', '1.05×', '84%', '12 series', 'yes'],
     ['H4 hit rate, diff/10 min', '−0.147', '0.116', '1.27×', '94%', '8 series', 'yes'],
     ['H4 hit rate, diff/to-next-event', '−0.006', '0.052', '0.12×', '6%', '941 series', 'no']],
    widths=[2600, 900, 1000, 1000, 1300, 1500, 1060], size=10)
P('The reading order matters. Table 1 invites the interpretation "clustering made the result '
  'insignificant". Table 2 replaces it: the series-level minimum detectable effect for the '
  'accuracy comparison is 0.0286, and the observed effect is 0.57 of that. It is not that '
  'clustering removed the effect; it is that this design never had the resolution to measure an '
  'effect of this size, and flat tick resampling concealed that boundary. The two tables must be '
  'read together — the first shows the disagreement, the second shows which side of it is '
  'informative. Detection in Table 2 is one-directional in effect/MDE: no quantity at or above '
  '1× went undetected, and every non-detection lies below 1× (two cells at 0.85× are detected, '
  'which a power of roughly two-thirds permits; the separation claim is one-directional, not exact).')
P('One sentence of thesis: one postseason of market-versus-model comparison is under-identified '
  'for effect sizes of substantive interest; tick-level resampling conceals this, and we quantify '
  'the boundary it conceals.')

H('1.3 Contributions, and what this paper does not claim', 2)
P('This paper makes four contributions, each mapped to a results subsection. (a) It quantifies '
  'the precision overstatement of flat tick resampling inside a market-versus-model comparison: '
  'confidence-interval width understated ×35.4 at the game level and ×40.8 at the series level '
  '(Section 5.2). (b) It reports the design’s identification boundary: series-level MDE(80%) = '
  '0.0286 against an observed +0.0163 (0.57×, post-hoc power 33.8%), with roughly 46 series — '
  'about three postseasons — needed for a conventionally powered test (Section 5.5); to our '
  'knowledge, on the targeted search reported in Sections 2.3 and 7, the power of such a '
  'comparison has not previously been reported. (c) It provides a positive control showing the '
  'inferential instrument discriminates rather than destroys: under nearly identical effective '
  'cluster counts (10.30 vs 9.50), the market’s reaction-speed advantage is 1.69× its MDE and '
  'survives series-level clustering at p = 0.0008 alongside timing-and-density confound checks '
  '(Section 5.8). (d) It documents that the BCa interval is not a conservative default in the '
  'near-symmetric few-cluster regime: its own diagnostics (z0 = +0.0006 game / +0.0332 series) '
  'show it corrects a problem absent from these data, in the direction of greater significance '
  '(Section 4.3).')
P('Three non-claims, each load-bearing. We do not claim the market lacks an accuracy advantage: '
  'our conclusion is "not measurable in this design", not "absent", and the difference is the '
  'paper’s point. We do not claim v2 is a correct specification (Section 5.4). And we do not '
  'claim the series level is the uniquely correct resampling unit — it is itself an assumption, '
  'examined in Sections 4.3 and 7.')
P('¹ The docstring figure of ~126 rows per game is quoted verbatim as a historical trace; it was '
  'computed on the panel before a clock-parsing repair (Section 3.4). The current panel carries '
  '900,689 / 6,455 ≈ 139.5 rows per game.', size=10)
RULE()

# ============================== 2 LITERATURE ==============================
H('2 Literature', 1)
H('2.1 Prediction-market accuracy and benchmark comparisons', 2)
P('The empirical core of the prediction-market accuracy literature is a paired comparison between '
  'market prices and some reference forecast. Surveys establish the prior that well-designed '
  'markets are hard to beat [1], [2], and that departures '
  'from efficiency are typically small in magnitude [2] — the regime our '
  '+0.0163 estimate lives in, which is why its inferential fragility matters. The paired design '
  'itself is standard: bookmaker odds against statistical models over multiple football seasons '
  '[3], judgmental and model forecasts against the betting market for the NFL '
  '[4], prediction markets against odds and tipsters [5], and '
  'eleven published tennis models against bookmakers, where an Elo-based control is the most '
  'competitive [6] — a precedent that an Elo-family control of the kind we '
  'use (Section 4.1) is accepted as a serious benchmark. Scoring market odds as probabilistic '
  'forecasts with a proper scoring rule follows Štrumbelj and Robnik-Šikonja [7]; our estimand keeps that '
  'convention. These comparisons operate at the match level — one observation per event — where '
  'the problem this paper studies cannot arise. It arises the moment the comparison moves inside '
  'the event, where a high-frequency quote series multiplies observations without multiplying '
  'independent outcomes.')
P('The closest published work is Angelini et al. [8]: a framework for testing informational '
  'efficiency inside high-frequency in-play markets, on Betfair football tick data. Its handling '
  'of dependence is the pivot of our Section 2.3. We also note the study of Choi and Hui [9], which documents '
  'over- and under-reaction to in-play events scaled by surprise; it supplies the theoretical '
  'reason to expect the overshoot our H2 looks for, and it is one reason our H2 null must be '
  'stated as a power-limited non-detection rather than a refutation (Section 5.6).')

H('2.2 Cluster-robust inference, and the absence of power reporting', 2)
P('The few-cluster inference literature is standard equipment in applied econometrics: the wild '
  'cluster bootstrap-t of Cameron et al. [10]; the practitioner’s guidance and the '
  'roughly-fifty-cluster rule of thumb that makes 9.50 effective clusters disqualifying for '
  'percentile methods [11]; the behaviour of wild bootstrap inference under '
  'wildly unequal cluster sizes — which best-of-seven series produce by construction — and its '
  'sensitivity to the auxiliary weight distribution [12]; and the six-point '
  'weights of Webb [13], which we report alongside Rademacher. On the evaluation side, the '
  'statistical facts this paper relies on are owned by adjacent literatures: the Brier score and '
  'its decomposition [14]–[16], the '
  'non-triviality of interval estimation for Brier scores [17], and — the '
  'single most on-target external result — the demonstration that serial dependence inflates the '
  'sampling variance of Brier scores, so that intervals computed under independence are too narrow '
  'and p-values too small [18]. In sports analytics, Brill et al. [19] establish '
  'by simulation that the dependence structure of play-by-play data substantially inflates the '
  'variance of win-probability estimators, so that valid intervals must be wide. The one bootstrap '
  'already inside the betting literature [20] is the wild bootstrap in its '
  'distributional role — non-normality and heteroskedasticity — not its cluster form; the '
  'difference between those two objects is part of this paper’s point. What none of these '
  'literatures reports, on either side, is the power of a market-versus-model comparison: the '
  'few-cluster literature discusses rejection-rate distortion, and this paper asks what detection '
  'capability remains after the rejection rate is repaired. Those two questions have not previously '
  'been put together in this setting.')

H('2.3 Position of this paper', 2)
P('The resampling unit is an unreported researcher degree of freedom. Its cost is established in '
  'two adjacent literatures — Wilks [18] for Brier scores under serial dependence, '
  'Brill et al. [19] for play-by-play win-probability estimation — but has not, in the searches '
  'reported here and bounded in Section 7, been quantified inside a market-versus-model comparison. '
  'This paper supplies that quantification, and then asks the question the quantification makes '
  'unavoidable: what effect size could this design detect at all?')
P('The nearest neighbour illustrates why the gap is real rather than rhetorical. '
  'Angelini et al. [8] held tick-level data and never entered the regime we study: their '
  'in-play regressions are estimated separately per horizon with exactly one observation per match '
  '— the panel is collapsed by construction — and the peer-reviewed accepted manuscript states four '
  'times that error terms are assumed i.i.d., with no clustering anywhere (we verified this against '
  'two byte-identical institutional-repository copies of the accepted manuscript; the Elsevier '
  'version of record itself remains unread — Section 7). The closest published work therefore '
  'avoided the problem rather than committing or warning against it. Our target is an implicit '
  'convention of production code, not a defended choice in the published record.')
RULE()

# ============================== 3 DATA ==============================
H('3 Data', 1)
H('3.1 Market data', 2)
P('Our market data are the complete set of on-chain trades in Polymarket’s NBA game-winner '
  '(moneyline) contracts for the 2026 playoffs. Polymarket migrated its Conditional Token '
  'Framework exchange to a V2 contract on 2026-04-03, and our pipeline reads V2 chain events '
  'directly through an Envio HyperSync indexer. Scanning 329,976,680 OrderFilled events yielded '
  '1,989,250 labelled moneyline trades, drawn from a candidate universe of 1,425 NBA moneyline '
  'markets spanning October 2025 to June 2026. Those trades are concentrated in 79 markets, all '
  'dated between 2026-04-21 and 2026-06-19: the play-in round through the Finals.')
P('The absence of the 2025-26 regular season is a property of the data source, not a design '
  'choice. The regular season ran from October 2025 to mid-April 2026 and executed entirely on '
  'the deprecated V1 contract, whose subgraph indexer no longer returns complete data; the roughly '
  '1,346 regular-season markets in the candidate universe therefore carry no recoverable trade '
  'history at any liquidity level. The consequence for interpretation is stated once and not '
  'softened: this study characterises prediction-market behaviour in high-stakes playoff markets, '
  'and extrapolation to the regular season is not warranted from this sample. The compensating '
  'property is also worth stating plainly: the 79 markets are the complete post-migration census, '
  'with no sub-sampling inside the playoff window.')
P('Sixty of the 79 markets matched a game that was actually played, by date and team set against '
  'ESPN’s scoreboard; the other 19 were opened in advance for games that a series ended before '
  'reaching, and each was checked individually. Liquidity is high in aggregate — a median of 23,010 '
  'trades over the 79 markets, with 74.7% above 1,000 — but across the 60 played games the '
  'distribution runs from 2 trades to 90,083 (median 30,084), and Section 3.3 returns to what that '
  'width does to the analysis sample. One construction step is named because getting it wrong is '
  'silent: the trade record identifies the traded side positionally, and that position does not map '
  'consistently to home and away — neither convention held for more than about 60 per cent of the '
  '49 highest-liquidity markets we tested. We resolved the mapping market by market against each '
  'market’s own outcome labels, verified for all 60 games, because an inverted mapping would flip '
  'the implied home-win probability globally and raise no error anywhere downstream. The resulting '
  'series records the home-side price at every second in which a trade occurred and is piecewise '
  'constant between ticks; across the 60 games it holds 496,022 ticks.')

H('3.2 Game data and the historical panel', 2)
P('Game-level data come from ESPN’s public NBA API, which returns second-level wallclock '
  'timestamps for each play. For the 60 playoff games we collected 29,421 play-by-play events and '
  'derived a labelled event table of 7,007 events: 6,909 scoring events plus 98 non-scoring ones '
  '(ejections, technicals, and missed clutch-time free throws). Of these, 1,656 are flagged as '
  'high-information, and the flag is dominated by a single subtype: 1,434 of the 1,656 — 87 per '
  'cent — are three-pointers.')
P('The model’s training data are separate. We collected play-by-play for six seasons, 2020-21 '
  'through 2025-26: 7,698 distinct games and 3,623,783 event rows, from which twelve exhibition '
  'games are removed by a whitelist of the 30 real franchises, leaving 7,686 games in the Elo '
  'series. The training panel is built from five of those seasons and holds 6,455 games and '
  '900,689 rows — about 140 snapshots per game, sampled at scoring events rather than on a uniform '
  'clock grid. The panel contains every real game of its five training seasons, the exhibition '
  'games being the only removal; nothing was filtered for missing features. The 1,231-game '
  'difference between the Elo series and the panel is precisely the 2025-26 season: it is excluded '
  'from training by design and used only to recurse Elo ratings forward, so that pre-game ratings '
  'entering the 2026 playoffs are current. Panel and playoff evaluation sample are therefore '
  'disjoint by construction, which is what allows the calibration check of Section 4.4 to be '
  'independent.')

H('3.3 The analysis sample and its effective clusters', 2)
P('We restrict attention to in-play ticks: ticks preceded by a play-by-play event (excluding '
  'pre-tip-off trading) whose preceding event is not the terminal marker (excluding post-game '
  'settlement trading). This leaves 161,444 ticks — 32.5 per cent of the 496,022 collected — over '
  '54 games. Six games produced no in-play tick and two produced exactly one; all eight are '
  'first-round games played between 2026-04-21 and 2026-04-27 with between 2 and 28 recorded '
  'trades in total. The substantive sample is therefore 52 games carrying more than one tick, '
  'spanning 14 of the 15 series. Cluster sizes are severely uneven, so the nominal cluster count '
  'overstates the information available: the Herfindahl effective cluster count (Section 4.3) is '
  '47.25 at the game level and 9.50 at the series level.')
P('The direction of this attrition runs in our favour. The games we lose are systematically the '
  'low-liquidity, lopsided, early-round ones; the games that drive the effects of Section 5 are '
  'high-liquidity Finals games at the opposite end of the same distribution. Selection therefore '
  'biases the sample toward, not away from, the null we end up unable to reject, and we report it '
  'as a conservative feature of the sample rather than an unquantified worry.')
CAP('Table 3 — Sample description. Sources: column 3; construction scripts in nba_scrapers/.')
TBL(['', 'Count', 'Source'],
    [['OrderFilled events scanned (V2, blocks 84,902,353–89,864,986)', '329,976,680',
      'sample/nba_liquidity_distribution.md'],
     ['Candidate NBA moneyline markets (Oct 2025 – Jun 2026)', '1,425', 'sample/_nba_extract.log'],
     ['Markets with any V2 trade', '79', 'sample/nba_per_market_liquidity.parquet'],
     ['Labelled moneyline trades', '1,989,250', 'sample/nba_moneyline_trades.parquet'],
     ['Markets matched to a played game', '60', 'data/espn/playoff_games.parquet'],
     ['Market price ticks (60 games)', '496,022', 'data/w5/market_p_series.parquet'],
     ['In-play ticks (analysis sample; 54 games)', '161,444', 'data/w5/inplay_subset.parquet'],
     ['Games with more than one in-play tick', '52', 'data/w8/h1_cluster_inference.json'],
     ['Series represented', '14 of 15', 'same'],
     ['Effective clusters (Herfindahl), game / series', '47.25 / 9.50', 'same'],
     ['Playoff play-by-play events / labelled / high-information', '29,421 / 7,007 / 1,656',
      'data/espn/playoff_pbp.parquet; data/w5/events_with_labels.parquet'],
     ['Historical games / rows (6 seasons)', '7,698 / 3,623,783', 'data/espn/historical_pbp_*.parquet'],
     ['Games in Elo series (12 exhibitions removed)', '7,686', 'data/models/nba_elo_series.parquet'],
     ['Training panel (5 seasons; 2025-26 held out for Elo only)', '6,455 games / 900,689 rows',
      'data/models/training_panel.parquet']],
    widths=[3400, 2000, 3960], size=10)

H('3.4 Three silent data defects', 2)
P('Three defects were found and repaired during construction, and they share a property worth '
  'naming: none raised an error. A game-clock field arriving in two formats failed to parse for '
  '11.46 per cent of historical events, which were silently dropped; because the raw clock string '
  'had not been retained, the repair required re-collecting all six seasons, and the panel grew '
  'from 807,009 to 900,689 rows. Final scores were stored as strings, so comparisons between them '
  'were lexicographic and score trajectories were wrong wherever digit counts differed. A '
  'dependency’s timestamp-precision change made a unit conversion divide by a factor wrong by '
  'three orders of magnitude, so every event window failed to match and the analyses returned '
  'empty results rather than wrong ones; re-running after the fix reproduced the existing outputs '
  'byte for byte. We report these not as a confession but as evidence for a claim made in Section '
  '7: every pipeline stage without an explicit sanity check is a stage where this class of defect '
  'can still be hiding.')
RULE()

# ============================== 4 METHOD ==============================
H('4 Method', 1)
H('4.1 The v1 win-probability model and its pre-declared simplification', 2)
P('The counterfactual forecaster is a logistic in-play win-probability model for P(home wins), '
  'estimated as a standardising scaler followed by a logistic regression (max_iter = 1000, '
  'random_state = 42, scikit-learn defaults otherwise — which means an L2 penalty with C = 1.0, '
  'not an unpenalised fit). Three features are effective: the current score differential (home '
  'minus away), seconds remaining in the game, and the pre-game Elo differential (home minus '
  'away). A fourth listed feature, a home indicator, is identically 1 in the panel — every row is '
  'a home-team snapshot, because the target is P(home wins) with one row per tick — so it is '
  'collinear with the intercept and its fitted coefficient is exactly 0. Home-court advantage is '
  'not lost; it enters through the Elo differential, whose recursion carries a home-court advantage '
  'of +65 rating points. This is a property of the encoding, not of the model: re-expressing the '
  'panel from both teams’ perspectives leaves every fitted probability unchanged, and the playoff '
  'predictions reproduce from a rebuilt design matrix to 2.2 × 10⁻¹⁶ (Section 4.2). The four '
  'original-scale coefficients are reported in Appendix Table A2, as the reporting standard this '
  'paper argues such comparisons should follow.')
P('Training and test sets were split by season, not at random: we fit on 2020-21 through 2023-24 '
  '(715,372 rows, 5,127 games) and held out 2024-25 (185,317 rows, 1,328 games). The panel carries '
  'roughly 140 near-duplicate snapshots per game, so a random split would leak the outcome across '
  'the partition; a by-season split also mirrors the deployment the research question describes. '
  'On the held-out season the model attains a Brier score of 0.15391, against 0.25 for a constant '
  '0.5 forecast and 0.24810 for a constant at the historical home-win rate; log loss is 0.46328 '
  'against 0.69315; the maximum decile calibration deviation is 0.02629. The training Brier, '
  '0.15574, is slightly worse than the test score, so there is no sign of overfitting.')
P('Elo ratings use the conventional update, reported here in full because Section 6.6 asks such '
  'comparisons to make the control model’s construction reproducible from the text. For a game '
  'between home team h and away team a carrying ratings R_h and R_a, the expected home score and '
  'the rating movements are')
DISP('E_h = 1 / (1 + 10^((R_a − R_h − H)/400)),')
DISP('R_h ← R_h + K(S_h − E_h),   R_a ← R_a + K((1 − S_h) − (1 − E_h)) = R_a − K(S_h − E_h),')
P('with S_h = 1 when the home team wins and 0 otherwise (the NBA has no draws), K = 15, home-court '
  'advantage H = 65 rating points, and every team initialised at 1500 '
  '(compute_elo_nba.py:27-29, 51-52, 98-103). Ratings are recursed across all six seasons in date '
  'order without per-season resets. The second line is zero-sum by construction, which is what '
  'makes the leakage check on a path-dependent recursion exact rather than approximate: the mean '
  'rating across the 30 franchises is 1500.0. The 2026 playoff games are absent from the series, so '
  'each game’s Elo differential uses each team’s most recent rating strictly before that date. '
  '«CITE: origin reference for the Elo rating system — not Crossref-verified; see References.»')
P('The v1 specification carries no interaction terms, and this was a stated simplification rather '
  'than an oversight. The training script’s docstring records, at build time, that a linear model '
  'cannot express the proposition that a lead matters more late in the game — that this requires '
  'score_diff × seconds_remaining — and that the term was "deferred to v2 robustness" '
  '(train_wp_model.py:9-11). It is timestamped 2026-07-08 19:34; the first market-versus-model '
  'accuracy result did not exist until 25 hours later. The perturbation Section 4.2 applies is '
  'therefore preregistered, in the model’s own source, before any result existed that it could '
  'have been reverse-engineered to explain. The deficiency it names is also not idiosyncratic. '
  'Stern [21] models the home team’s lead X(t) as a Brownian motion process on t ∈ (0, 1) '
  'with drift μ points in favour of the home team and variance σ² per unit time, and obtains for a '
  'lead (or deficit) of ℓ points at time t')
DISP('P(μ,σ)(ℓ, t) = Pr(X(1) > 0 | X(t) = ℓ) = Φ( (ℓ + (1 − t)μ) / √((1 − t)σ²) ),')
P('with Φ the cdf of the standard normal distribution [21, p. 1129]. Dividing '
  'through, the argument is ℓ/(σ√(1 − t)) + (μ/σ)√(1 − t): the lead enters divided by the square '
  'root of the time remaining, so the coefficient on the lead is itself a function of the clock and '
  'grows without bound as t → 1. Lead and clock are inseparable in the closed form — the clock '
  'multiplies the lead rather than adding to it — so v1, linear in the score differential with an '
  'additive seconds-remaining term, is forced to hold that coefficient constant for the whole game '
  'and cannot represent a thirty-year-old closed form. Where the field wants that interaction, it '
  'typically buys it implicitly, with flexible learners [22] or forward simulation of '
  'the possession sequence [23]; v1 chose a transparent linear model and '
  'wrote the cost into its docstring.')

H('4.2 v2 as a counterfactual manipulation, not a better model', 2)
P('We construct a second model, v2, whose only purpose is to answer one question: what would the '
  'comparison have shown had the control not carried that one defect? v2 is not offered as a '
  'correct specification, is not our preferred model, and is not the source of any headline '
  'result. The research design fixes v1 as the control, and the paper’s argument depends on that '
  'fixity: if the control could be revised at will, the specification dimension of Table 1 would '
  'not exist.')
P('The manipulation is deliberately minimal: v2 adds exactly one term, score_diff × '
  'seconds_remaining, estimated on the same panel with the same split and settings; its training '
  'routine is verify-only by default and asserts the v1 artefact untouched before and after any '
  'write. The specification is frozen — enlarging it would convert a controlled perturbation into '
  'a claim of having trained a better model, which is not the claim. The single term does what the '
  'docstring predicted. Under v1 the effect of one point of score differential on the log-odds of '
  'a home win is constant at 0.14701 for the whole game; under v2 it runs from 0.01517 at tip-off '
  'to 0.26645 at the buzzer, a span of 17.6 to one (Figure 2). On the held-out historical season v2 '
  'improves the Brier score from 0.15391 to 0.14947, so the term carries genuine information '
  'rather than fitting playoff idiosyncrasies. To confirm the two models are compared on identical '
  'inputs, we rebuilt v1’s design matrix from the stored playoff tick series and reproduced its '
  'stored predictions to 2.2 × 10⁻¹⁶.')

H('4.3 Estimand and inference', 2)
P('For tick i with realised outcome y, define a_i = (model_p_i − y)² − (market_p_i − y)², the '
  'per-observation difference of Brier scores [14]; the '
  'parameter is β = E[a], the pooled tick-weighted Brier advantage of the market, positive when '
  'the market is more accurate. Tick weighting is the primary specification for one reason, stated '
  'rather than left implicit: per-observation scoring is the convention under which market odds are '
  'evaluated as probabilistic forecasts [7], and the tick-weighted estimator is '
  'the production implementation whose inference this paper examines — replacing the estimator '
  'would replace the object under study. Game-equal weighting is reported alongside as robustness '
  '(Section 5.2). The choice is a research-design decision with consequences we disclose up front: '
  'tick counts correlate with the per-game advantage (Pearson +0.371, Spearman +0.207) and '
  'negatively with the final margin (Spearman −0.596) — close games generate more ticks, and close '
  'games are where the market’s advantage concentrates — and the gap between the two weightings '
  '(+0.016308 versus +0.012725, a 22% reduction) is the size of that correlation’s effect.')
P('Inference is a dimension of the main result, not a robustness appendix, and we report β under '
  'three resampling units. Ticks are the production implementation — an implicit convention of '
  'production code rather than a defended choice in the record — retained as the object under '
  'examination. Games are the first defensible unit, because adjacent ticks within a game carry '
  'near-identical prices. Series are the stricter unit, because under a best-of-seven format the '
  'series score is itself publicly priced information, so games within a series are not independent '
  'draws. Two caveats on the series unit belong here rather than in a footnote. Series membership '
  'is keyed on the unordered pair of team abbreviations, which assumes no repeated pairing within '
  'one postseason — true in 2026, not structurally guaranteed. More consequentially, series '
  'independence is itself an assumption that this sample strains: the 15 series are contested by '
  'only 16 teams, with New York and San Antonio each appearing in four series (Cleveland and '
  'Oklahoma City in three; four further teams in two), and a model error driven by team-level '
  'misrating — which the Elo feature guarantees is possible — is correlated across every series a '
  'team plays in. We did not implement team-level or multi-way clustering; Section 6.3 argues the '
  'omission biases our boundary estimate in the conservative direction, and Section 5.2 reports a '
  'leave-one-team-out diagnostic. Cluster sizes are very uneven, so alongside nominal counts we '
  'report the Herfindahl effective cluster count, (Σn)²/Σn², which equals the nominal count for '
  'equal clusters and collapses toward one as a single cluster dominates '
  '[24]: 47.25 at the game level, 9.50 at the series level.')
P('That last figure dictates the test statistic, in four steps. First, percentile-bootstrap '
  'coverage is unreliable below roughly fifty effective clusters [11], so at '
  '9.50 the percentile interval cannot carry the series-level conclusion. Second, the standard '
  'remedy is the wild cluster bootstrap-t [10], which imposes the null, '
  're-signs whole clusters of restricted residuals, and refers the observed cluster-robust t to the '
  'resulting distribution, with p = (1 + #{|t*| ≥ |t_obs|})/(B + 1). Third, because series lengths '
  '(4–7 games) make cluster sizes unequal by construction [12], we report '
  'Rademacher and Webb six-point weights [13] in parallel; at B = 9,999 the two '
  'differ by 0.001 on the headline test (0.1182 versus 0.1193), so no conclusion rests on the '
  'weight choice. (At B = 999 the two differed by 0.024 — agreement is a property the larger draw '
  'count established, not one we assume.) Fourth, we do not use the bias-corrected and accelerated '
  'interval [25], and the reason is worth a sentence because BCa is often reached for '
  'as the cautious default: its own diagnostics say it does not apply. At B = 9,999, z0 is 0.0006 '
  'at the game level and 0.0332 at the series level, the acceleration 0.0111 and 0.0412, and the '
  'fraction of bootstrap draws below the point estimate 0.5003 and 0.5133 — the sampling '
  'distribution is already close to symmetric and unbiased, so BCa would correct a problem these '
  'data do not have, and would shift the interval toward greater significance, the opposite of a '
  'conservative choice.')
P('Three reporting rules apply throughout. All bootstrap quantities, for all four hypotheses, use '
  'B = 9,999, at which the Monte-Carlo standard error of a reported p-value is at most about 0.005 '
  '(0.002–0.005 for the headline tests, smaller for p-values near the floor). The smallest '
  'attainable wild-bootstrap p is 1/(B + 1) = 0.0001; values at the floor are written p < 0.0001, '
  'never as equalities. And every reported p-value comes from the canonical output files in '
  'data/w8/; a sensitivity script that re-runs the same test prints values within about 1.5 '
  'Monte-Carlo standard errors (RNG consumption order), and we cite it only for differences, never '
  'for levels.')
P('The same three-layer treatment applies to the other hypotheses. Disequilibrium (H2) compares the '
  'density of ticks exceeding a divergence threshold in the 60 seconds after a scoring event '
  'against matched random anchors in the same games, at the 90th percentile of the '
  'absolute-divergence distribution (0.1815) and at two fixed thresholds; anchors are generated per '
  'game and matched in count, so the two groups are paired within games and resampled together — a '
  'correction to the original independent-resampling estimator, not a reproduction of it. Reaction '
  'speed (H3) measures seconds from an event until the market price first crosses the midpoint '
  'between its pre-event level and a reference target, under two reference definitions. The trading '
  'rule (H4) is scored on hit rate against 0.5 and average P/L per trade against zero, before and '
  'after a 0.5 per cent one-side fee. The original accuracy, reaction-speed and trading '
  'implementations all resampled observations flat.')

H('4.4 Murphy decomposition and the fourth-quarter calibration check', 2)
P('Two diagnostics support the mechanism argument of Section 5.3. The Murphy decomposition '
  '[15] splits a Brier score into reliability (calibration error), resolution '
  '(discrimination), and uncertainty (a property of the outcomes); it locates which component the '
  'market’s advantage comes from. With forecasts grouped into K bins, n_k forecasts of mean value '
  'p̄_k in bin k, observed frequency ō_k within that bin, and base rate ō over all N observations, '
  'the identity is')
DISP('BS = reliability − resolution + uncertainty,')
P('with reliability = (1/N) Σ_k n_k (p̄_k − ō_k)², resolution = (1/N) Σ_k n_k (ō_k − ō)², and '
  'uncertainty = ō(1 − ō) [15]. Resolution enters negatively, so more of it is better; '
  'uncertainty is a function of the outcomes alone and of no forecast, which is why the uncertainty '
  'column of Table 6 carries the same 0.24980 for the market and for the model. '
  'We use equal-width probability bins, with a primary decomposition '
  'at 20 bins reported alongside 10, 30 and 50. The bin count must be stated because the share of '
  'the gap attributable to resolution is not invariant to it — 86, 88, 90 and 79 per cent at 10, '
  '20, 30 and 50 bins; what is invariant is the ordering (the market is better on both components '
  'at every bin count), and the argument uses the ordering, not the share.')
P('The second diagnostic tests the mechanism on data the playoff sample cannot contaminate. We take '
  'the 6,455-game historical panel as an empirical base rate, restrict to the fourth quarter (fewer '
  'than 720 seconds remaining), bucket by score differential into eight bins, and compare each '
  'bucket’s empirical win rate against the mean market and model probabilities in the corresponding '
  'playoff buckets, summarising with an unweighted mean absolute error. Because the base rate comes '
  'from outside the playoff sample entirely, this check is unaffected by the effective-cluster '
  'problem that governs Section 4.3 — it is the paper’s strongest external-validity anchor (Section '
  '6.5). One caveat belongs here: the clock field cannot separate the fourth quarter from overtime '
  '(overtime periods carry their own 0–300 s clock), and overtime games account for 15.05 per cent '
  'of the playoff sample’s fourth-quarter ticks against 7.23 per cent of the panel’s. We report the '
  'with-overtime table as the primary result and the without-overtime table as a contamination '
  'diagnostic: excluding games that reached a fifth period conditions on an outcome realised after '
  'the tick being scored, and all three mean absolute errors rise when it is done.')

H('4.5 Power and minimum detectable effects, as method rather than limitation', 2)
P('A reported confidence interval answers "what range covers the truth"; it does not answer "what '
  'effect size would this design have an 80 per cent chance of seeing". The second question is not '
  'asked in this literature, and it is this paper’s main result, so its machinery belongs in the '
  'method section. Bloom [26] defines the minimum detectable effect as the smallest true '
  'effect that has a stated chance of producing an estimate significant at a stated level, and '
  'computes it as a multiple of the estimator’s standard error. Two lines fix the multiple. A '
  'two-sided test at level α rejects when |δ̂| > t_{1−α/2,ν} × SE; under a true effect δ the '
  'statistic is centred at δ/SE, so the test rejects with probability 1 − γ exactly when')
DISP('δ/SE ≥ t_{1−α/2,ν} + t_{1−γ,ν},')
P('and the effect attaining equality is the minimum detectable effect. For each preregistered '
  'quantity we compute it at the series level (and at the game level for H1) with α = 0.05, '
  '1 − γ = 0.80 and ν = G − 1:')
MAINDISP('MDE(0.80) = (t_0.975,G−1 + t_0.80,G−1) × SE_cluster,')
P('two-sided, α = 0.05, with the cluster-robust standard error read from the B = 9,999 outputs and '
  'degrees of freedom ν = G − 1 on the nominal cluster count; the implied sample size for 80 per '
  'cent power assumes SE ∝ 1/√G at fixed cluster composition (data/w8/power_mde.json, method '
  'field). Three honesty boundaries are declared with the tool. First, the degrees-of-freedom '
  'convention is ν = G − 1; using ν = G_eff − 1 would raise H1’s series MDE from 0.0286 to '
  'approximately 0.030 (effect/MDE 0.57× → 0.54×) «CHECK: ≈0.030 is Lane A’s hand calculation '
  'recorded in the outline, not yet a power_mde.json field», so the convention we report is the one '
  'less favourable to our own thesis, and we say so rather than leave it to be discovered. Second, '
  'the analytic MDE is a t-approximation, not a simulation; at G_eff ≈ 9.5 the wild bootstrap’s '
  'true rejection behaviour may deviate in either direction, and the simulated power curve that '
  'would check this has not been run «MISSING: Figure 14 — simulated power curves (inject δ ∈ '
  '{0.005, 0.010, 0.016, 0.025, 0.040} into model_p at fixed cluster structure, 1,000 wcb-t reps '
  'per δ); specification in paper_outline.md §4.5; strengthens, does not correct, Table 2». Third, '
  'post-hoc power at the observed effect is a monotone transform of the p-value and adds no '
  'information beyond it [27]; we report it for one purpose only — translating "not significant" into '
  '"more likely than not undetectable in this design" — and the working quantities are the MDE and '
  'the effect/MDE ratio. Two power conventions exist for the post-hoc figure; our canonical numbers '
  'use the shifted central-t convention that matches the MDE formula (33.8% for H1 at the series '
  'level), and the exact noncentral-t value (35.9%) is reported alongside in the source file. One '
  'labelling rule for Table 2: H3’s row uses the mean-metric gap on the disjoint contrast '
  '(high-information minus other events, −17.6 s), which is the estimand its cluster-robust SE '
  'belongs to; the headline medians of Section 5.8 (39 s versus 19 s) are a different summary of '
  'the same phenomenon and are not interchangeable with it.')
P('Three consequences are arithmetic rather than assertion. First, the degrees-of-freedom '
  'convention enters only through the two quantiles, so it is visible in the multiple: at G = 15 '
  'and ν = G − 1 = 14 the multiple is t_0.975,14 + t_0.80,14 = 3.013, while ν = G_eff − 1 = 8.50 '
  'gives 3.169, a factor of 1.052 that carries H1’s series MDE from 0.0286 to 0.030 and its '
  'effect/MDE from 0.57× to 0.54×. Second, setting 1 − γ = 0.50 makes t_0.50,ν = 0, so the effect a '
  'design detects with probability one half is t_0.975,ν × SE_cluster — at ν = 14, exactly 0.712 of '
  'MDE(0.80). Any quantity below 0.712 times its own minimum detectable effect is therefore more '
  'likely than not to be missed; H1’s 0.57× lies below that line, and the 33.8 per cent we report '
  'is the value of that statement, not an independent one. Third, the G-needed column inverts the '
  'same expression: holding the multiple fixed and taking SE ∝ 1/√G at fixed cluster composition, '
  'the required cluster count scales as (MDE/δ)², so 15 × (0.0286/0.0163)² ≈ 46 series.')
RULE()

# ============================== 5 RESULTS ==============================
H('5 Results', 1)
P('Hypotheses are reported in their preregistered order (H1 accuracy; H2 disequilibrium; H4 '
  'tradability) with the reaction-speed mechanism (H3) last, after the identification boundary '
  'that its contrast with H1 illuminates.')

H('5.1 The tick-level result', 2)
P('At the tick level the comparison looks decided. Over 161,444 in-play ticks the market’s Brier '
  'advantage over v1 is +0.016308 (market Brier 0.180735, model 0.197043), and the flat bootstrap '
  'CI is [+0.01586, +0.01676] — width 0.0009, cleanly excluding zero. The counterfactual model does '
  'not escape: v2’s tick-level advantage is +0.011518, CI [+0.01113, +0.01193], also excluding '
  'zero. Both cells of Table 1’s tick row read as findings. Figure 1 shows the four cells as a '
  'forest plot.')
CAP('Figure 1 — Specification × inference forest plot. Two of four cells read as a finding — both '
    'on the tick row. Data: data/w8/h1_v2_counterfactual.json. File: '
    'figures/f1_fig01_central_forest.png.')

H('5.2 The inference ladder', 2)
P('Table 4 re-estimates the same point estimate under the three resampling units of Section 4.3.')
CAP('Table 4 — H1 (v1) under three resampling units. B = 9,999. Source: '
    'data/w8/h1_cluster_inference.json.')
TBL(['Unit', 'G', 'G_eff', '95% CI', 'Excludes 0', 'CI width ×tick', 'wcb-t p (Rad / Webb)'],
    [['tick', '161,444', '161,444', '[+0.01586, +0.01676]', 'yes', '×1.0', '—'],
     ['game', '54', '47.25', '[+0.00026, +0.03212]', 'yes', '×35.4', '0.0551 / 0.0528'],
     ['series', '15', '9.50', '[−0.00219, +0.03447]', 'no', '×40.8', '0.1182 / 0.1193']],
    widths=[900, 1100, 1000, 2100, 1100, 1300, 1860], size=10)
P('Moving from ticks to games widens the interval 35.4-fold; the wild cluster bootstrap-t does not '
  'reject at the 5% level (p = 0.0551 Rademacher, 0.0528 Webb; the naive cluster-t p of 0.0494 '
  'belongs to the class of statistic this paper is examining and is not the operative value). '
  'Moving to series widens it 40.8-fold and the interval covers zero (p = 0.1182 / 0.1193). The v2 '
  'row behaves identically in shape: game-level p = 0.1873 / 0.1837, series-level p = 0.1995 / '
  '0.2050. Significance moves only along the inference axis; anticipating Section 5.5, the '
  'series-row nulls should not be read as "no effect" — at 0.57× (v1) and 0.46× (v2) of their '
  'minimum detectable effects, those cells carry little information either way.')
P('Four robustness checks agree with the series-level reading, and one dependency must be disclosed '
  'rather than discovered. Game-equal weighting gives +0.012725 (n = 52, t = 1.846, p = 0.0707); a '
  'sign test finds the market ahead in 31 of 52 games (p = 0.2116); the two bootstrap weight '
  'schemes differ by 0.001; and excluding the two single-tick games moves the point estimate in the '
  'fifth decimal (+0.016308 → +0.016310) and changes no layer’s verdict '
  '(data/w8/h1_degenerate_sensitivity.json). But these four analyses run at 30–50 per cent power '
  '(Table 2), so their agreement is not fourfold confirmation that the effect is absent — it is '
  'fourfold confirmation that this design cannot see an effect of this size. The disclosure: under '
  'game-equal weighting even the tick-level significance disappears (v1 p = 0.0707, v2 p = 0.1596), '
  'so Table 1’s tick row produces findings only under the tick-weighted estimand. Section 4.3 chose '
  'that estimand with reasons; this is the one place where the 2×2’s findings depend on a '
  'research-design decision, and we flag it as such (Figure 10).')
P('A sixteenth-team diagnostic completes the picture (data/w8/leave_one_team_out.json): leaving out '
  'each team in turn — removing every series that team played — the series-level null stands under '
  'fourteen of the sixteen drops (naive cluster-t p ≥ 0.108), while the two drops that remove the '
  'Denver–Minnesota series move the verdict: dropping Denver flips it to rejection (wcb-t p = '
  '0.0284 Rademacher / 0.0259 Webb), and dropping Minnesota splits it across weight schemes '
  '(0.0582 / 0.0418). Section 6.2 argues this fragility is itself the finding.')
CAP('Figure 3 — CI width by resampling unit, H1 (left) and H3 (right). Note the y-axes differ by '
    'roughly a factor of 30. Data: data/w8/h1_cluster_inference.json, '
    'data/w8/h3_cluster_inference.json. File: figures/f2_fig03_ci_width_ladder.png.')
CAP('Figure 10 — Tick-weighted versus game-equal weighting: advantage, directional accuracy, top-2 '
    'concentration. Data: data/w8/h1_cluster_inference.json weighting. File: '
    'reports/research/assets/h1_equal_weight_comparison.png.')

H('5.3 Anatomy of the advantage: a residual of two large numbers, concentrated, and mechanically located', 2)
P('The +0.016308 is not 52 games each contributing a little. It is the net of +0.02777 in positive '
  'contributions and −0.01146 in negative ones — 58.7 per cent of the gross positive part. A single '
  'series, the New York–San Antonio Finals (5 games, 25,420 ticks), contributes +0.008715, or 53.4 '
  'per cent of the net effect; the cumulative-contribution curve is non-monotone (top-1/2/3: 25.1%, '
  '49.6%, 28.4%) because the third-largest absolute contributor, Denver–Minnesota, is negative '
  '(−0.003463). Two Finals games alone — game 4 (2026-06-10, New York 107–106 San Antonio, down 29 '
  'points at the trough; 5,614 ticks; per-game advantage +0.1149) and game 5 (2026-06-13, San '
  'Antonio 90–94 New York, up 16 at the peak; 5,147 ticks; +0.1285) — carry 6.67 per cent of the '
  'tick weight and 49.62 per cent of the effect. This concentration is the concrete form of the '
  'weight-estimand correlation of Section 4.3, and it is also the mechanical cause of the '
  'identification boundary: effects concentrated in few clusters are exactly the effects whose '
  'cluster-level standard errors are large.')
P('One disclosure strengthens rather than weakens this reading. In those two games the market’s own '
  'Brier scores are 0.6227 and 0.4476 — both far worse than the 0.25 of a constant 0.5 forecast. On '
  'the observations that drive half the headline effect, "market advantage" means the model was '
  'even more wrong than a market that was itself badly wrong; in extreme games the estimand '
  'measures who erred less, not market efficiency.')
P('Where does the advantage live, mechanically? The Murphy decomposition (20 bins) puts 88.0 per '
  'cent of it in resolution (market 0.08001 vs model 0.06575) and the rest in reliability (0.01120 '
  'vs 0.01314); the share moves with the bin count (79–90 per cent across 10–50 bins) but the '
  'ordering — market better on both components — does not (Figure 6, Table 6). The resolution gap '
  'has a pre-declared structural cause: v1 cannot express a time-varying lead value (Sections '
  '4.1–4.2). The independent fourth-quarter calibration check corroborates it outside the playoff '
  'sample: across eight score-differential buckets, v1’s mean absolute calibration error is 0.0905 '
  'against the market’s 0.0336 — 2.693 times — while v2’s is 0.0335 (0.995 of the market’s). The '
  'without-overtime variant raises all three errors (0.0985 / 0.0446 / 0.0416) and is reported only '
  'as a contamination diagnostic showing the ordering survives (Section 4.4). One bucket resists: '
  'in the [−5, 0) bucket v2’s error (0.0883) remains 2.6 times the market’s (0.0337), so the '
  'interaction term closes most but not all of the calibration gap, and Figure 7 marks that bucket '
  '(Figure 7). Finally, in the two Finals games the market and the model sat on the same wrong side '
  'of 0.5 for 85–89 per cent of ticks; had the market seen information the model lacked, the two '
  'would sit on opposite sides. The disagreement is in reaction strength, not direction — the '
  'model’s probability path is too flat, which is the resolution deficit again.')
CAP('Table 6 — Murphy decomposition (20 bins) and the resolution share by bin count. Source: '
    'data/w8/h1_cluster_inference.json murphy.')
TBL(['Component', 'Market', 'v1 model', 'Bins', 'Resolution share'],
    [['Reliability (↓)', '0.01120', '0.01314', '10', '85.8%'],
     ['Resolution (↑)', '0.08001', '0.06575', '20', '88.0%'],
     ['Uncertainty', '0.24980', '0.24980', '30', '89.8%'],
     ['', '', '', '50', '79.2%']],
    widths=[2200, 1700, 1700, 1500, 2260])
CAP('Figure 4 — Per-game advantage, sorted. Data: reports/research/assets/h1_54game_full_table.csv. '
    'File: reports/research/assets/h1_per_game_advantage_sorted.png (caption must note the '
    '52-effective-game convention).')
CAP('Figure 5 — Cumulative contribution curve (non-monotone by construction). Same data. File: '
    'reports/research/assets/h1_cumulative_contribution.png.')
CAP('Figure 6 — Murphy decomposition by bin count. Data: data/w8/h1_cluster_inference.json. File: '
    'figures/f6_fig06_murphy_by_bins.png.')
CAP('Figure 9 — Price and model paths, Finals G4/G5. Data: data/w5/inplay_subset.parquet. File: '
    'reports/research/assets/h1_finals_g4g5_timeline.png.')

H('5.4 The specification counterfactual', 2)
P('v2 exists to decouple the two axes of Table 1, and it does. On the playoff sample the one added '
  'term moves the advantage from +0.016308 to +0.011518 — it removes 29.4 per cent of the effect — '
  'while the tick-level interval still excludes zero: removing the defect does not remove the '
  'finding, so the inference level alone is sufficient to produce it. That the defect alone is not '
  'sufficient is shown by the v1 series cell of Table 1, which is null under clustered inference '
  'with the defect intact. On the independent 2024-25 test season the term’s value is real and its '
  'profile matches the mechanism: the overall Brier improves by 0.00444, and the percentage gain '
  'rises monotonically with lateness — 2.89, 3.45, 9.14, 17.76, 24.54, 26.98 per cent of v1’s Brier '
  'for the full game, final 24, 12, 5, 2 and 1 minutes respectively, every slice’s game-clustered CI '
  'excluding zero (Figure 8; this one analysis uses B = 1,000, stated in the figure). Excluding '
  'overtime games — a contamination diagnostic only, since fifth periods are realised after the '
  'forecasts being scored — the same monotone profile reads 3.19 to 33.04 per cent. In the final '
  'minute both models’ absolute Brier worsens; the gap between them keeps widening, which is the '
  'accurate statement (not "v1 deteriorates while v2 does not").')
P('Three anticipated objections, answered in the data. "The interaction was engineered to fire '
  'late": the term score_diff × seconds_remaining is identically zero at the buzzer, where the gain '
  'is largest; the mechanism is that the term frees the score-differential coefficient itself '
  '(constant 0.14701 under v1; 0.01517 → 0.26645 under v2, Figure 2b). "The gain lives only in the '
  'endgame": the term works at both ends — discounting early leads and amplifying late ones — and '
  'the full-game gain is 0.00444. "v1 is simply weak": v1’s single compromise slope, 0.14701, is '
  'approximately v2’s mid-game value; v1 is not broken, it is forced to use one number for the '
  'whole game.')
CAP('Figure 2 — Empirical win rate for a +5 lead by time remaining, versus v1 and v2 predictions. '
    'Data: data/models/training_panel.parquet. File: '
    'reports/research/assets/h1_interaction_explainer.png (right panel only).')
CAP('Figure 2b — Effective score-differential slope by seconds remaining, v1 vs v2. Data: '
    'data/models/validation_metrics*.json. File: figures/f4_fig02b_effective_slope.png.')
CAP('Figure 8 — v2 Brier gain by time slice, with and without overtime games (B = 1,000, '
    'game-clustered). Data: data/w8/v2_q4_improvement.json. File: figures/f3_fig08_v2_time_ladder.png.')

H('5.5 The identification boundary', 2)
P('Table 2 (Section 1.2) is the paper’s central result, and four sentences follow from it. First, '
  'H1’s series-level null is arithmetic, not evidence: at 0.57× the minimum detectable effect, a '
  'true effect of exactly the observed size would be missed two times in three (power 33.8%). '
  'Second, H2’s primary threshold ran at 13 per cent power — its null was never a test, and its '
  'fixed-0.10 variant (6 per cent, 1,807 series to power) is uninformative. Third, the three H4 '
  'cells that read "indistinguishable" have minimum detectable effects of 5.0–9.5 hit-rate '
  'percentage points; a stable five-point edge in a liquid market would be large, and this design '
  'cannot rule one out. Fourth, the adequately powered quantities are the detected ones — H3 at '
  '1.69–2.28× its MDE, and the H4 price-path cells at or above 1× — so detection tracks the '
  'identification ratio, not the hypothesis’s plausibility. Detection is one-directional in '
  'effect/MDE: nothing at or above 1× went undetected, and every non-detection lies below 1×. (The '
  'converse does not hold and we do not claim it: two H4 cells at 0.85× are detected, consistent '
  'with roughly two-thirds power.)')
P('The reverse statement is more useful than any robustness paragraph: to test H1 at the series '
  'level with 80 per cent power would take roughly 46 series — about three complete postseasons; v2 '
  'would take 71; H2’s primary threshold, 148. These are order-of-magnitude statements, not '
  'planning numbers — they assume SE ∝ 1/√G at fixed cluster composition — and Section 6.3 explains '
  'why they are, if anything, optimistic.')
CAP('Figure 13 — The identification boundary on one axis: sixteen quantities from four hypotheses, '
    'each plotted as the ratio of its observed effect to its own minimum detectable effect, sorted, '
    'and coloured by whether the wild cluster bootstrap-t detects it at α = 0.05. All five '
    'quantities at or above 1× are detected; all nine non-detections lie below 1×. The two '
    'detections at 0.85× are why the claim is one-directional and the converse is not asserted. '
    'Each row carries the number of clusters a conventionally powered test of the same effect would '
    'require. Data: data/w8/power_mde.json rows[]; p-values at each row’s own clustering unit '
    '(series, except the H1 game row) from data/w8/h1_cluster_inference.json, '
    'h1_v2_counterfactual.json, h2_cluster_inference.json and h3_cluster_inference.json, Rademacher '
    'weights, B = 9,999. Post-hoc power on the shifted central-t convention; the G-for-80% column '
    'assumes SE ∝ 1/√G at fixed cluster composition. File: figures/f8_fig13_effect_mde_separation.png.')

H('5.6 H2: post-event disequilibrium', 2)
CAP('Table 7 — H2 across thresholds (series level). 5,952 event windows, 5,946 random windows; '
    'G = 14, G_eff = 10.87; B = 9,999. Source: data/w8/h2_cluster_inference.json; power from '
    'data/w8/power_mde.json.')
TBL(['Threshold', 'Density diff', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Effect/MDE', 'Power'],
    [['dynamic p90 (ε = 0.1815, primary)', '+0.0053', '[−0.0075, +0.0148]', '0.3764 / 0.3784', '0.31×', '13%'],
     ['fixed 0.05', '+0.0133', '[+0.0012, +0.0243]', '0.0657 / 0.0703', '0.70×', '49%'],
     ['fixed 0.10', '+0.0028', '[−0.0175, +0.0212]', '0.7914 / 0.7963', '0.09×', '6%']],
    widths=[2300, 1300, 1900, 1900, 1150, 810], size=10)
P('Under series-level clustering the primary threshold yields a post-event minus random density '
  'difference of +0.0053 with a 95% CI of [−0.0075, +0.0148] and a wild cluster bootstrap-t p of '
  '0.3764 (0.3784 under Webb weights). The fixed-0.10 threshold gives p = 0.7914. At the fixed-0.05 '
  'threshold the series-level percentile interval narrowly excludes zero ([+0.0012, +0.0243]) — but '
  'with a Herfindahl effective cluster count of 10.9, the percentile interval is precisely the '
  'statistic our own Section 4.3 identifies as unreliable, and the wild cluster bootstrap-t gives '
  'p = 0.0657 / 0.0703, which does not reject; declining to promote a result our own methodology '
  'disqualifies is the consistent reading, and we say so explicitly. We find no evidence of '
  'elevated disequilibrium following scoring events — and the design is underpowered to detect '
  'plausible magnitudes: the primary threshold ran at 13 per cent power, and detecting its observed '
  'difference at 80 per cent power would require roughly 148 series. "No evidence of" is the full '
  'strength of the claim; it is not evidence of absence.')
P('Two structural notes. H2 is the least damaged hypothesis: its resampling unit was already the '
  'event window rather than the raw tick, so clustering widens its intervals only ×1.2–1.3 (against '
  '×40.8 for H1) — the flat-resampling error is not uniformly fatal, and H2 shows its cost when the '
  'unit is nearly right. And the fixed-0.05 cell is the only one whose interval narrows (×0.7): the '
  'paired within-game resampling removes a between-group variance component that independent '
  'resampling injected. That pairing is a correction to the original estimator, not a reproduction, '
  'so no counterfactual exists for what the original scheme would have shown at this level.')

H('5.7 H4: the fade-the-move rule', 2)
P('The preregistered criterion is conjunctive — hit rate above 50 per cent and positive average P/L '
  'per trade — and it fails in all eight specifications (four holding periods × two trigger '
  'definitions; event-triggered set: 6,623 trades over 46 games, 13 series, G_eff 21.4/9.60; '
  'threshold-triggered set: 16,145 trades over 47 games, G_eff 20.6/9.19). Table 9 and Figure 12 '
  'give all eight cells; the pattern is 1 significantly above 0.5, 4 significantly below, 3 '
  'indistinguishable.')
CAP('Table 9 — H4, all eight specifications (series level, B = 9,999). Source: '
    'data/w8/h4_cluster_inference.json. Gross = before fees; net = after a 0.5% one-side fee (a '
    'constant per-trade subtraction — no modelling choice). Effect/MDE from data/w8/power_mde.json. '
    '«CHECK: the project outline quotes B = 999-era CIs for some cells (e.g. event/1min [0.4941, '
    '0.5552]); this table uses the B = 9,999 JSON values.»')
TBL(['Trigger / hold', 'Hit rate', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Net hit rate',
     'Gross avg-P/L CI', 'Net avg-P/L CI', 'Effect/MDE'],
    [['event / 1 min', '0.5256', '[0.4946, 0.5565]', '0.1680 / 0.1714', '0.4602',
      '[+0.0037, +0.0115]*', '[−0.0013, +0.0065]', '0.51×'],
     ['event / 5 min', '0.4765', '[0.4188, 0.5346]', '0.4622 / 0.4691', '0.4416',
      '[−0.0062, +0.0164]', '[−0.0112, +0.0114]', '0.25×'],
     ['event / 10 min', '0.4018', '[0.3243, 0.4659]', '0.0157 / 0.0150', '0.3809',
      '[−0.0215, +0.0193]', '[−0.0265, +0.0143]', '0.85×'],
     ['event / to next event', '0.5639', '[0.5345, 0.5992]', '0.0022 / 0.0020', '0.4764',
      '[+0.0023, +0.0105]*', '[−0.0027, +0.0055]', '1.28×'],
     ['diff / 1 min', '0.4699', '[0.4463, 0.4908]', '0.0328 / 0.0288', '0.3679',
      '[−0.0007, +0.0063]', '[−0.0057, +0.0013]', '0.85×'],
     ['diff / 5 min', '0.3944', '[0.3238, 0.4509]', '0.0059 / 0.0057', '0.3528',
      '[−0.0153, +0.0061]', '[−0.0203, +0.0011]', '1.05×'],
     ['diff / 10 min', '0.3531', '[0.2783, 0.4237]', '0.0068 / 0.0053', '0.3216',
      '[−0.0267, +0.0066]', '[−0.0317, +0.0016]', '1.27×'],
     ['diff / to next event', '0.4939', '[0.4598, 0.5232]', '0.7071 / 0.7149', '0.3884',
      '[−0.0003, +0.0061]', '[−0.0053, +0.0011]', '0.12×']],
    widths=[1300, 800, 1300, 1300, 900, 1400, 1400, 960], size=8)
P('* gross interval excludes zero.', size=9)
P('Five sentences the table licenses. One specification — event-triggered, held to the next scoring '
  'event — has a gross hit rate of 0.5639, significantly above a coin flip (wcb-t t_obs = 3.90, '
  'p = 0.0022 Rademacher / 0.0020 Webb), and its null therefore rests on the fee assumption: at 0.5 '
  'per cent one-side the hit rate falls to 0.4764 and the net average-P/L interval includes zero '
  '([−0.0027, +0.0055]); for the fixed holding periods the conclusion does not depend on the fee. '
  'Gross average-P/L intervals exclude zero in exactly two specifications and in none after fees. '
  'The sign flips with horizon: the only positive-edge specification is the one with the shortest '
  'effective hold (the next NBA scoring event arrives in tens of seconds), while at 5–10 minutes '
  'the hit rate is significantly below 0.5 in three of four cells (p = 0.0059–0.0157) — '
  'short-horizon reversion giving way to longer-horizon momentum, a description of the price path '
  'rather than a trading claim, since no horizon survives costs. The three indistinguishable cells '
  'are bounded by minimum detectable effects of 5.0–9.5 hit-rate points (Table 2), so this design '
  'cannot exclude a hit-rate edge of roughly five percentage points; the accurate rendering of the '
  'null is "no measurable edge in this design", not "no edge". Finally, an exit-rule audit: the '
  'to-next-event rule falls back to the game’s final tick for the 3.3 per cent of trades with no '
  'usable next-event exit (203 with no later scoring event, 17 with no tick at or after it), and '
  'those trades lose heavily (combined hit rate 12.7 per cent); excluding them raises the gross hit '
  'rate to 0.5789 and even the net average-P/L interval excludes zero ([+0.0005, +0.0070], n = '
  '6,403). That subset is a diagnostic showing the result is not an artefact of the exit rule — it '
  'is not an implementable strategy, because whether a further scoring event will occur is unknown '
  'at entry; the implementable comparison remains the full 6,623 trades, whose net interval '
  'includes zero. The cell is also stable to team composition: it survives all sixteen '
  'leave-one-team-out drops (wcb-t p ≤ 0.0237; data/w8/leave_one_team_out.json).')
CAP('Figure 12 — H4 hit rates, eight specifications, series-clustered intervals. Data: '
    'data/w8/h4_cluster_inference.json. File: figures/f5_fig12_h4_hitrate_forest.png.')

H('5.8 H3: reaction speed — the hypothesis the design could test', 2)
P('The market absorbs high-information events about twice as fast as scoring events generally. On '
  'definition A (midpoint to the post-event settled level), the median half-life is 39 seconds over '
  'all scoring events (n = 2,921) against 19 seconds for high-information events (n = 703): a gap '
  'of +20.0 seconds with a series-clustered 95% CI of [+15, +28] — an interval only ×1.3 wider than '
  'the flat one. Definition B gives 42 versus 25 seconds, gap +17.0 s, CI [+12, +21], ×1.1. The '
  'disjoint contrast (high-information versus other events) is +26.0 s (A) and +22.0 s (B). On the '
  'mean-metric disjoint contrast that Table 2 uses, the gap is −17.6 s (SE 3.44) with wild cluster '
  'bootstrap-t p < 0.0001 at the game level and p = 0.0008 at the series level (both weights); '
  'definition B: −16.3 s (SE 2.36), series p = 0.0005 / 0.0003. Leaving out each series in turn '
  'moves the definition-A median gap within [+18.0, +21.5] — no series flips or zeroes it. This is '
  'the same data, the same estimator family, and nearly the same effective cluster count as H1 '
  '(10.30 versus 9.50), with the opposite outcome.')
P('Because reaction speed could be a liquidity artefact — high-information events might simply occur '
  'when the tape is thicker — we ran a timing-and-density confound check '
  '(data/w8/h3_confound_check.json). The imbalance runs against the confound: high-information '
  'events sit slightly earlier in the game (fourth-quarter share 22.8 versus 25.1 per cent), and '
  'the median post-event inter-tick gap is identical (2.0 s). Stratifying by time bin × tick-density '
  'tercile, high-information events are faster in 9 of 9 usable cells (definition A) and 11 of 11 '
  '(definition B). A regression with time-bin dummies, log median inter-tick gap and post-event tick '
  'counts retains 93 per cent (A) and 97 per cent (B) of the raw coefficient, with adjusted '
  'series-level wcb-t p = 0.0007–0.0008 (A) and 0.0005–0.0006 (B). These controls are '
  'observational: they rule out the two named mechanical channels — event timing and tape density — '
  'not every constructible selection story. Two scope notes: the high-information flag is 87 per '
  'cent three-pointers, so the finding is close to "the market absorbs three-pointers faster", and '
  'subtypes were not reviewed separately; and the accompanying overshoot measurement (E2) is far '
  'less robust than the speed result — clustering widens its intervals ×2.5–5.4 across definitions '
  'and levels (against ×1.1–1.3 here), lifting the clustered upper bound as high as 0.039. The '
  'overshoot point estimates are small (medians 0.019 all events, 0.021 high-information) and '
  'consistent with H2’s null, but this sample lacks the precision to rule out overshoot of order '
  '0.04, and the speed result’s robustness must not be read as vouching for the overshoot’s.')
CAP('Table 8 — H3 summary. Sources: data/w8/h3_cluster_inference.json, '
    'data/w8/h3_confound_check.json, data/w8/power_mde.json, data/w8/leave_one_team_out.json.')
TBL(['Quantity', 'Definition A', 'Definition B'],
    [['Median half-life, all scoring / high-info', '39 s (n = 2,921) / 19 s (n = 703)',
      '42 s (n = 5,760) / 25 s (n = 1,303)'],
     ['Median gap (all − hi), series CI, ×flat', '+20.0 s, [+15, +28], ×1.3', '+17.0 s, [+12, +21], ×1.1'],
     ['Median gap, disjoint (hi vs non-hi)', '+26.0 s', '+22.0 s'],
     ['Mean gap (hi − non-hi), SE', '−17.6 s (3.44)', '−16.3 s (2.36)'],
     ['wcb-t p, game / series', '< 0.0001 / 0.0008', '< 0.0001 / 0.0005 (Rad), 0.0003 (Webb)'],
     ['Effect/MDE; post-hoc power', '1.69×; 99%', '2.28×; 100%'],
     ['Leave-one-series-out gap range', '[+18.0, +21.5]', '[+16.0, +18.0]'],
     ['Leave-one-team-out (16 drops)', 'all p ≤ 0.0216', 'all significant, p ≤ 0.0045'],
     ['Confound strata favouring hi', '9 / 9', '11 / 11'],
     ['Coefficient retained under controls', '93%', '97%'],
     ['G_eff (series)', '10.30', '10.90']],
    widths=[3200, 3080, 3080], size=10)
RULE()

# ============================== 6 DISCUSSION ==============================
H('6 Discussion', 1)
H('6.1 Clustered inference is a discriminating instrument, and effect/MDE says why', 2)
P('The sharpest internal comparison in the paper is H1 against H3: nearly identical effective '
  'cluster counts (9.50 versus 10.30), the same estimator family, the same sample of games — and '
  'opposite fates. H1’s interval widens ×40.8 and its series-level p is 0.1182; H3’s widens ×1.3 '
  'and its series-level p is 0.0008. If clustering were a blunt instrument that dissolves whatever '
  'it touches, both would have dissolved. What predicts the outcome is not the cluster count but '
  'the identification ratio: H3’s effect is 1.69× its minimum detectable effect, H1’s is 0.57×. '
  'Detection tracks effect/MDE — a computable criterion, not a case-by-case judgement — and that is '
  'what elevates Section 5.5 from scepticism to measurement.')

H('6.2 What the leave-one-team-out fragility means', 2)
P('The leave-one-team-out diagnostic reported in Section 5.2 sharpens the reading of H1’s null in a '
  'way a robustness table cannot. Dropping Denver removes Denver–Minnesota — the largest negative '
  'contributor, and a series contributing a single game (3,412 ticks) to the sample — and flips the '
  'series-level verdict to rejection. We do not read this as "the market’s advantage is significant '
  'once an outlier is cleaned away": selecting 1 of 16 exclusions, and specifically the one that '
  'removes the largest negative contributor, is selection on the result. We read it as the '
  'instability itself: at 0.57× the minimum detectable effect, both "significant" and "null" are '
  'one-perturbation-fragile descriptions, and the only stable description of H1 in this sample is '
  'under-identified. By contrast, H3 and the H4 to-next-event cell survive all sixteen drops '
  '(Sections 5.7 and 5.8) — the fragility is specific to the under-powered comparison, which is '
  'what the identification framing predicts.')

H('6.3 How large a design would answer the question', 2)
P('Three answers, in increasing usefulness. Scale: 80 per cent power for H1 at the series level '
  'needs roughly 46 series — about three complete postseasons — with 109 games at the game level, '
  '71 series for v2, and 148 for H2’s primary threshold; these assume SE ∝ 1/√G at fixed cluster '
  'composition and are order-of-magnitude statements. Direction: those figures are optimistic, '
  'because series independence is itself strained — 16 teams contest the 15 series, New York and San '
  'Antonio appear in four each, and the series contributing 53.4 per cent of H1’s effect is played '
  'by exactly the two most-repeated teams, so "the effect concentrates in one series" and "clusters '
  'are not independent" point at the same observations. Team-level or multi-way clustering would '
  'almost certainly push the effective cluster count below 9.50 and the required design larger '
  'still; we state the direction rather than hide it, since it strengthens the boundary claim. '
  'Alternatives: more promising than stacking postseasons are (a) designs whose unit is the game or '
  'series from the outset, with estimators insensitive to within-cluster correlation; (b) '
  'cross-league or cross-platform pooling with league × season clusters; and (c) preregistering the '
  'effect size of interest and sizing the sample from the MDE — the practice this paper most hopes '
  'readers adopt. A market-versus-model comparison that reports a confidence interval but no '
  'minimum detectable effect leaves the reader unable to tell whether its null is evidence or '
  'arithmetic.')

H('6.4 The horizon flip, and internal consistency', 2)
P('The reaction-speed comparison — the one hypothesis whose primary quantity is adequately powered '
  '— says the market is fast (Section 5.8); the accuracy, disequilibrium and net-tradability '
  'questions ran underpowered and returned non-detections (H4’s powered price-path cells did detect '
  'below-0.5 hit rates at longer holds). This pattern is consistent with a market that is faster '
  'but holds no accuracy advantage — and equally consistent with one that is faster and holds an '
  'advantage of exactly the observed size; the design cannot distinguish these readings. The data '
  'do not choose between those readings, and neither do we. Within the price path itself, the H4 '
  'horizon flip is the most interpretable descriptive fact: fading a post-event move wins before '
  'fees only when the position is closed at the next scoring event (tens of seconds), and loses '
  'significantly at 5–10-minute holds (wcb-t p = 0.0059–0.0157) — short-horizon reversion giving '
  'way to momentum with a crossover under a minute. The small measured overshoot (0.019–0.021, with '
  'clustered upper bounds up to 0.039) is consistent with the H2 null; "consistent with" is the full '
  'strength available.')

H('6.5 External validity, in two unequal halves', 2)
P('The paper’s two halves travel differently. The inference half — the ladder, the boundary, the '
  'fragility — is a claim about method: what happens between the tick and the cluster level in any '
  'in-play market-versus-model comparison. For that claim the sample needs to be real, not '
  'representative. The specification half rests on the independent 6,455-game panel: v1’s '
  'fourth-quarter calibration deficit (2.693× the market’s error) and v2’s closing of most of that '
  'gap are documented outside the playoff sample and are untouched by the effective-cluster problem. '
  'What does not travel is any substantive claim about markets beyond high-stakes playoff contexts: '
  'the regular season is structurally absent (Section 3.1), the platform is one, the sport is one. A '
  'natural question is why the calibration check, being free of the small-sample problem, is not the '
  'main result: because it measures calibration against an external base rate, not the '
  'market-versus-model relative accuracy that H1 asks about — a different estimand, which cannot '
  'answer the paper’s question.')

H('6.6 Reporting implications', 2)
P('Four items, each of which this paper needed and the literature does not currently require. (1) '
  'Report the control model’s specification rationale and its known expressive limits — v1’s '
  'docstring, read against Stern [21], is the positive example. (2) Report the resampling '
  'unit, with at least two levels; below roughly 50 nominal clusters, report the Herfindahl '
  'effective count and a wild cluster bootstrap-t. (3) Report the minimum detectable effect and the '
  'effect/MDE ratio with a stated degrees-of-freedom convention — a null without an MDE is not a '
  'result. (4) Report concentration diagnostics (per-cluster contributions, a cumulative curve, '
  'leave-one-cluster-out) rather than a point estimate and interval alone. And one warning for '
  'practitioners reaching for a "conservative" interval: in the near-symmetric few-cluster regime, '
  'BCa’s corrections are inert where they are harmless and pro-significance where they are not '
  '(z0 = +0.0006 game / +0.0332 series here); it is not the cautious default it is reputed to be.')
RULE()

# ============================== 7 LIMITATIONS ==============================
H('7 Limitations', 1)
P('Ordered by threat to the conclusions, not by date of discovery.')
PR([('1. The boundary estimate’s own method. ', True, False),
    ('The MDE is analytic — a t-approximation with ν = G − 1 — not a simulation; at G_eff ≈ 9.5 the '
     'wild bootstrap’s true rejection behaviour may deviate in either direction, and the simulated '
     'power curve (Figure 14) has not been run. Using ν = G_eff − 1 would raise H1’s series MDE to '
     'about 0.030 (0.57× → 0.54×); we report the convention less favourable to our thesis and '
     'declare the difference. The G-needed column assumes SE ∝ 1/√G at fixed cluster composition, '
     'so "46 series" is an order-of-magnitude statement, not a plan. Post-hoc power is a monotone '
     'transform of the p-value, reported only as translation, never as evidence.', False, False)])
PR([('2. Series are not independent clusters (read with item 1). ', True, False),
    ('The 15 series are contested by 16 teams; New York and San Antonio appear in four series each, '
     'Cleveland and Oklahoma City in three, four more teams in two. Model errors driven by '
     'team-level misrating — possible by construction, since the model carries an Elo feature — are '
     'correlated across every series a team plays. We did not implement team-level or multi-way '
     'clustering. A leave-one-team-out diagnostic now exists and is partial reassurance for the '
     'detected results only: H3 and the H4 to-next-event cell survive all 16 drops (Section 6.2), '
     'but the diagnostic cannot repair the undetected ones, and full team-level clustering would '
     'almost certainly push G_eff below 9.50 and every MDE upward — a direction that strengthens the '
     'boundary claim and weakens nothing else we assert. Separately and less consequentially, series '
     'membership is keyed on unordered team pairs, assuming no repeated matchup within one '
     'postseason (true here, not guaranteed).', False, False)])
PR([('3. H3’s confound check is observational. ', True, False),
    ('The timing-and-density controls absorb only 3–7 per cent of the reaction-speed gap, which '
     'stays significant at wcb-t p = 0.0005–0.0008 in every stratum examined; but the check rules '
     'out two named mechanical channels, not every constructible selection story. The '
     'high-information flag is 87 per cent three-pointers (1,434 of 1,656), and subtypes were never '
     'reviewed separately, so "high-information event" and "three-pointer" are close to the same '
     'variable here.', False, False)])
PR([('4. The overshoot measurement is not the speed measurement. ', True, False),
    ('Clustering widens the speed intervals ×1.1–1.3 but the overshoot intervals ×2.5–5.4, lifting '
     'the overshoot upper bound as high as 0.039. The overshoot point estimate stays small and '
     'consistent with the disequilibrium null, but the sample cannot exclude a moderate overshoot, '
     'and the speed result’s robustness must not be read as vouching for it.', False, False)])
PR([('5. The estimand’s weights correlate with the estimand. ', True, False),
    ('Tick counts correlate with per-game advantage (Pearson +0.371) and with game closeness '
     '(Spearman −0.596 against final margin). Tick weighting is the primary estimand for the stated '
     'reasons (Section 4.3), but it is a research-design decision, and under game-equal weighting '
     'the tick-level significance in Table 1 disappears (v1 p = 0.0707, v2 p = 0.1596). The 2×2’s '
     'tick-row findings exist only under tick weighting.', False, False)])
PR([('6. The counterfactual perturbs one functional form. ', True, False),
    ('v2 adds the raw product term and nothing else, which makes the coefficient on the lead affine '
     'in seconds remaining and finite at the buzzer (0.26645; Table A2), where the closed form of '
     'Section 4.1 makes it proportional to (1 − t)^(−1/2) and unbounded there: the two agree in '
     'direction and differ in shape, and they differ most in the closing seconds. Piecewise, '
     'logarithmic and Elo-interacted variants were never '
     'estimated. The claim is correspondingly narrow: that term removes 29.4 per cent of the '
     'measured advantage — not a statement about what a fully specified control would remove. If the '
     'control has further missing terms, the conclusion strengthens. Relatedly, the preregistered '
     'four-feature specification was never actually estimated: home is identically one in the panel, '
     'its coefficient exactly zero, with home advantage entering through Elo’s +65 — a description '
     'error rather than a model error (predictions reproduce to 2.2 × 10⁻¹⁶), disclosed here and in '
     'Appendix Table A2.', False, False)])
PR([('7. Both null results rest on narrower ground than first recorded. ', True, False),
    ('H4’s conjunctive criterion fails in all eight specifications, but the to-next-event cell beats '
     'a coin flip before fees (0.5639, p = 0.0022) and its null rests on the 0.5 per cent fee '
     'assumption; the clean-exit subset (0.5789, net interval excluding zero) is a diagnostic, not '
     'an implementable strategy. H2’s fixed-0.05 percentile interval excludes zero; we read the wild '
     'cluster bootstrap-t instead on grounds this paper itself establishes, and that interval comes '
     'from a corrected estimator with no original-scheme counterfactual.', False, False)])
PR([('8. The overtime table. ', True, False),
    ('Excluding overtime games conditions on a post-forecast outcome; the with-overtime calibration '
     'table is the primary result and the without-overtime table only a contamination diagnostic. '
     'The ambiguity is not fully removable: 4,913 playoff fourth-quarter ticks are genuinely '
     'undetermined between Q4 and overtime on the clock field alone.', False, False)])
PR([('9. Degenerate clusters — validated as immaterial. ', True, False),
    ('Six games have no in-play tick (never entering the sample) and two have exactly one; excluding '
     'the two moves the point estimate in the fifth decimal and changes no verdict '
     '(data/w8/h1_degenerate_sensitivity.json).', False, False)])
PR([('10. The pipeline may hold undiscovered defects of a known class. ', True, False),
    ('The three construction defects of Section 3.4, plus a fourth at the analysis layer — a label '
     'join that multiplied 6,089 rows to 6,259 across 86 duplicate-second keys while leaving every '
     'high-information count correct — all reached results without raising an error, and all reruns '
     'after repair are byte-identical to published outputs. One live path still behaves this way: a '
     'missing Elo rating produces a warning and a silently dropped row. Any stage without an '
     'explicit sanity check is a stage where this class of error may persist.', False, False)])
PR([('11. Provenance. ', True, False),
    ('The 2026-08-27 figures were produced on Windows under pandas 3.0.5 against artefacts created '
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
    ('One platform, one sport, one postseason, playoffs only — the regular season is structurally '
     'absent, not deferred. No extrapolation beyond high-stakes playoff markets is warranted.',
     False, False)])
RULE()

# ============================== 8 CONCLUSION ==============================
H('8 Conclusion', 1)
P('On 161,444 in-play ticks from the 2026 NBA playoffs, the market holds a +0.0163 Brier advantage '
  'over a preregistered win-probability model, and a flat tick-level bootstrap awards that advantage '
  'a confidence interval of [+0.0159, +0.0168]. Clustering at the series level widens the same '
  'interval 40.8-fold and it covers zero — but that is not a refutation, and treating it as one '
  'would repeat the original error in mirror image. The series-level minimum detectable effect is '
  '0.0286; the observed effect is 0.57 of it; post-hoc power is 34 per cent; a conventionally '
  'powered test would need roughly 46 series, about three postseasons. "Not significant after '
  'clustering" is, in this design, arithmetic rather than evidence, and the real cost of flat '
  'resampling is not a wrong significance star — it is that the identification boundary never '
  'appears. The two unreported degrees of freedom divide asymmetrically: the inference level alone '
  'decides significance, while specification governs magnitude — one preregistered interaction term '
  'removes 29.4 per cent of the effect and is consistent with its concentration in two '
  'extreme-reversal Finals games, where a time-invariant lead coefficient errs most. And the '
  'boundary belongs to the design, not the method: on the same data, at nearly the same effective '
  'cluster count, the market’s reaction-speed advantage — 1.69 times its own minimum detectable '
  'effect — survives series-level clustering, sixteen leave-one-team-out perturbations, and '
  'timing-and-density controls. What such a comparison can answer is set by three choices that are '
  'rarely reported: the control’s specification, the resampling unit, and the design’s detection '
  'capability. The third is the easiest to omit, and it is the one that determines whether the other '
  'two mean anything.')
RULE()

# ============================== REPRODUCIBILITY ==============================
H('Reproducibility statement', 1)
P('All analysis-layer numbers regenerate from python run_all.py (53.8 minutes; 84 reconciliation '
  'checks against published values, zero disagreements; deterministic at seed 42; v2 coefficients '
  'reproduce across macOS → Windows and pandas 2.x → 3.0.5 to 1 × 10⁻¹⁴). Canonical outputs live in '
  'data/w8/*.json at B = 9,999. The collection layer is not re-runnable offline: it requires network '
  'access, takes hours, and would overwrite published raw artefacts; REPLICATION.md documents the '
  'full pipeline (Stages A–F, steps 1–15), of which the network-bound steps 1–5 and 9 are the ones '
  'not re-runnable. The package’s one remaining provenance gap — stage 2b, the per-market liquidity '
  'table consumed by the play-by-play collector, which had no committed producer — was closed on '
  '2026-08-29 by nba_scrapers/build_per_market_liquidity.py: an offline aggregation of the labelled '
  'trade file that reproduces the published 79-row table with market_slug, trade_count, '
  'unique_makers, unique_takers, first_ts and last_ts bit-identical and in the published row order, '
  'and total_usd to a relative 2 × 10⁻¹³ (a float sum of about two million addends, limited by '
  'summation order rather than by the aggregation). The script defaults to verify-only and does not '
  'overwrite the published artefact. One documented residual: data/w5/market_universe.parquet was '
  'patched at function level (60/60 exact) but not regenerated from scratch, and a from-scratch '
  'Stage D would fail on a missing elo_diff column (REPLICATION.md, known blocker 3).')
RULE()

# ============================== REFERENCES ==============================
H('References', 1)
REFPARA('[1]', 'J. Wolfers and E. Zitzewitz, ', '“Prediction markets,” ', 'J. Econ. Perspect.', ', vol. 18, no. 2, pp. 107–126, 2004.')
REFPARA('[2]', 'R. D. Sauer, ', '“The economics of wagering markets,” ', 'J. Econ. Lit.', ', vol. 36, no. 4, pp. 2021–2064, 1998.')
REFPARA('[3]', 'D. Forrest, J. Goddard, and R. Simmons, ', '“Odds-setters as forecasters: The case of English football,” ', 'Int. J. Forecast.', ', vol. 21, no. 3, pp. 551–564, 2005.')
REFPARA('[4]', 'C. Song, B. L. Boulier, and H. O. Stekler, ', '“The comparative accuracy of judgmental and model forecasts of American football games,” ', 'Int. J. Forecast.', ', vol. 23, no. 3, pp. 405–413, 2007.')
REFPARA('[5]', 'M. Spann and B. Skiera, ', '“Sports forecasting: A comparison of the forecast accuracy of prediction markets, betting odds and tipsters,” ', 'J. Forecast.', ', vol. 28, no. 1, pp. 55–72, 2009.')
REFPARA('[6]', 'S. A. Kovalchik, ', '“Searching for the GOAT of tennis win prediction,” ', 'J. Quant. Anal. Sports', ', vol. 12, no. 3, pp. 127–138, 2016.')
REFPARA('[7]', 'E. Štrumbelj and M. Robnik-Šikonja, ', '“Online bookmakers’ odds as forecasts: The case of European soccer leagues,” ', 'Int. J. Forecast.', ', vol. 26, no. 3, pp. 482–488, 2010.')
REFPARA('[8]', 'G. Angelini, L. De Angelis, and C. Singleton, ', '“Informational efficiency and behaviour within in-play prediction markets,” ', 'Int. J. Forecast.', ', vol. 38, no. 1, pp. 282–299, 2022.')
REFPARA('[9]', 'D. Choi and S. K. Hui, ', '“The role of surprise: Understanding overreaction and underreaction to unanticipated events using in-play soccer betting market,” ', 'J. Econ. Behav. Organ.', ', vol. 107, pp. 614–629, 2014.')
REFPARA('[10]', 'A. C. Cameron, J. B. Gelbach, and D. L. Miller, ', '“Bootstrap-based improvements for inference with clustered errors,” ', 'Rev. Econ. Statist.', ', vol. 90, no. 3, pp. 414–427, 2008.')
REFPARA('[11]', 'A. C. Cameron and D. L. Miller, ', '“A practitioner’s guide to cluster-robust inference,” ', 'J. Human Resources', ', vol. 50, no. 2, pp. 317–372, 2015.')
REFPARA('[12]', 'J. G. MacKinnon and M. D. Webb, ', '“Wild bootstrap inference for wildly different cluster sizes,” ', 'J. Appl. Econometrics', ', vol. 32, no. 2, pp. 233–254, 2017.')
REFPARA('[13]', 'M. D. Webb, ', '“Reworking wild bootstrap-based inference for clustered errors,” ', 'Can. J. Econ.', ', vol. 56, no. 3, pp. 839–858, 2023.')
REFPARA('[14]', 'G. W. Brier, ', '“Verification of forecasts expressed in terms of probability,” ', 'Mon. Weather Rev.', ', vol. 78, no. 1, pp. 1–3, 1950.')
REFPARA('[15]', 'A. H. Murphy, ', '“A new vector partition of the probability score,” ', 'J. Appl. Meteorol.', ', vol. 12, no. 4, pp. 595–600, 1973.')
REFPARA('[16]', 'T. Gneiting and A. E. Raftery, ', '“Strictly proper scoring rules, prediction, and estimation,” ', 'J. Amer. Statist. Assoc.', ', vol. 102, no. 477, pp. 359–378, 2007.')
REFPARA('[17]', 'A. A. Bradley, S. S. Schwartz, and T. Hashino, ', '“Sampling uncertainty and confidence intervals for the Brier score and Brier skill score,” ', 'Weather Forecast.', ', vol. 23, no. 5, pp. 992–1006, 2008.')
REFPARA('[18]', 'D. S. Wilks, ', '“Sampling distributions of the Brier score and Brier skill score under serial dependence,” ', 'Q. J. Roy. Meteorol. Soc.', ', vol. 136, no. 653, pp. 2109–2118, 2010.')
REFPARA('[19]', 'R. S. Brill, R. Yurko, and A. J. Wyner, ', '“Exploring the difficulty of estimating win probability: A simulation study,” ', 'J. Quant. Anal. Sports', ', vol. 22, no. 1, pp. 105–115, 2026.')
REFPARA('[20]', 'C. Ioannidis and D. A. Peel, ', '“Testing for market efficiency in gambling markets when the errors are non-normal and heteroskedastic: An application of the wild bootstrap,” ', 'Econ. Lett.', ', vol. 87, no. 2, pp. 221–226, 2005.')
REFPARA('[21]', 'H. S. Stern, ', '“A Brownian motion model for the progress of sports scores,” ', 'J. Amer. Statist. Assoc.', ', vol. 89, no. 427, pp. 1128–1134, 1994.')
REFPARA('[22]', 'D. Lock and D. Nettleton, ', '“Using random forests to estimate win probability before each play of an NFL game,” ', 'J. Quant. Anal. Sports', ', vol. 10, no. 2, pp. 197–205, 2014.')
REFPARA('[23]', 'E. Štrumbelj and P. Vračar, ', '“Simulating a basketball match with a homogeneous Markov model and forecasting the outcome,” ', 'Int. J. Forecast.', ', vol. 28, no. 2, pp. 532–542, 2012.')
REFPARA('[24]', 'A. V. Carter, K. T. Schnepel, and D. G. Steigerwald, ', '“Asymptotic behavior of a t-test robust to cluster heterogeneity,” ', 'Rev. Econ. Statist.', ', vol. 99, no. 4, pp. 698–709, 2017.')
REFPARA('[25]', 'B. Efron, ', '“Better bootstrap confidence intervals,” ', 'J. Amer. Statist. Assoc.', ', vol. 82, no. 397, pp. 171–185, 1987.')
REFPARA('[26]', 'H. S. Bloom, ', '“Minimum detectable effects: A simple way to report the statistical power of experimental designs,” ', 'Eval. Rev.', ', vol. 19, no. 5, pp. 547–556, 1995.')
REFPARA('[27]', 'J. M. Hoenig and D. M. Heisey, ', '“The abuse of power: The pervasive fallacy of power calculations for data analysis,” ', 'Amer. Statist.', ', vol. 55, no. 1, pp. 19–24, 2001.')
P('«CITE: an origin reference for the Elo rating system for the update in §4.1 — Elo, A. E. (1978), '
  'The Rating of Chessplayers, Past and Present, Arco, is the expected source, but no DOI resolves '
  'for it on Crossref (searched 2026-08-30, by title and by author), so it is not numbered above. '
  'To close: supply an origin reference the journal will accept without a DOI, or substitute a '
  'Crossref-verified secondary treatment of the rating system.»')
P('«NOTE: croxson2014information is in refs.bib but is cited nowhere in the text, so IEEE numbering '
  'excludes it. Cite it or drop it.»')
RULE()

# ============================== APPENDIX ==============================
H('Appendix', 1)
CAP('Table A1 — Per-game attribution, all 54 in-play games, ordered by contribution to the '
    '+0.016308 tick-weighted advantage. Source: reports/research/assets/h1_54game_full_table.csv '
    '(game id, date, matchup, final score, ticks, advantage, contribution); per-game market and '
    'model Brier scores recomputed from data/w5/inplay_subset.parquet, which the CSV summarises only '
    'as their difference. Rendered by nba_scrapers/render_table_a1.py, which refuses to print unless '
    'the advantage column reproduces the Brier difference, the contribution column reproduces '
    'advantage × ticks / 161,444, the column sums reproduce data/w8/h1_cluster_inference.json '
    'point_estimate and attribution.per_series_contribution, and every final score matches '
    'data/espn/playoff_games.parquet. Advantage = model Brier − market Brier, so positive favours '
    'the market. Matchup is written home versus away and the final score follows the same order. '
    'The source CSV’s surprise column is not reproduced here: it was published against five '
    'final_margin values corrected on 2026-08-29 (see below) and is stale in those rows.')

A1_ROWS = [
 ('1','401859967','2026-06-13','SA vs NY','90-94','5,147','0.4476','0.5762','+0.1285','+0.004098'),
 ('2','401859966','2026-06-10','NY vs SA','107-106','5,614','0.6227','0.7376','+0.1149','+0.003995'),
 ('3','401871329','2026-05-11','LAL vs OKC','110-115','3,756','0.0648','0.1476','+0.0828','+0.001927'),
 ('4','401869380','2026-04-29','CLE vs TOR','125-120','2,759','0.1167','0.2263','+0.1096','+0.001873'),
 ('5','401869412','2026-05-02','BOS vs PHI','100-109','3,126','0.1323','0.2233','+0.0910','+0.001761'),
 ('6','401869384','2026-05-03','CLE vs TOR','114-102','2,818','0.0890','0.1783','+0.0893','+0.001559'),
 ('7','401871160','2026-05-06','NY vs PHI','108-102','3,020','0.0789','0.1397','+0.0608','+0.001138'),
 ('8','401871155','2026-05-10','MIN vs SA','114-109','3,856','0.2328','0.2800','+0.0473','+0.001129'),
 ('9','401871154','2026-05-08','MIN vs SA','108-115','3,357','0.0696','0.1222','+0.0526','+0.001093'),
 ('10','401873203','2026-05-30','OKC vs SA','103-111','4,287','0.1471','0.1820','+0.0349','+0.000928'),
 ('11','401871328','2026-05-09','LAL vs OKC','108-131','2,399','0.0379','0.0989','+0.0610','+0.000906'),
 ('12','401871327','2026-05-07','OKC vs LAL','125-107','3,201','0.0257','0.0711','+0.0454','+0.000900'),
 ('13','401873341','2026-05-19','NY vs CLE','115-104','3,944','0.3465','0.3813','+0.0349','+0.000852'),
 ('14','401873342','2026-05-21','NY vs CLE','109-93','3,009','0.0756','0.1138','+0.0382','+0.000713'),
 ('15','401871336','2026-05-11','CLE vs DET','112-103','3,058','0.1193','0.1554','+0.0362','+0.000685'),
 ('16','401869417','2026-05-01','ORL vs DET','79-93','2,647','0.4116','0.4517','+0.0401','+0.000658'),
 ('17','401871335','2026-05-09','CLE vs DET','116-109','2,967','0.0953','0.1305','+0.0352','+0.000647'),
 ('18','401871337','2026-05-13','DET vs CLE','113-117','3,763','0.4062','0.4308','+0.0246','+0.000573'),
 ('19','401869407','2026-04-29','LAL vs HOU','93-99','3,253','0.1959','0.2158','+0.0199','+0.000402'),
 ('20','401871326','2026-05-05','OKC vs LAL','108-90','2,244','0.0124','0.0388','+0.0264','+0.000367'),
 ('21','401873344','2026-05-25','CLE vs NY','93-130','2,513','0.0458','0.0633','+0.0174','+0.000271'),
 ('22','401859963','2026-06-03','SA vs NY','95-105','4,456','0.4120','0.4210','+0.0090','+0.000249'),
 ('23','401859964','2026-06-05','SA vs NY','104-105','4,775','0.2789','0.2872','+0.0083','+0.000246'),
 ('24','401871156','2026-05-12','SA vs MIN','126-97','2,600','0.0160','0.0291','+0.0131','+0.000212'),
 ('25','401871153','2026-05-06','SA vs MIN','133-95','1,821','0.0221','0.0372','+0.0151','+0.000171'),
 ('26','401869418','2026-05-03','DET vs ORL','116-94','2,194','0.0423','0.0524','+0.0101','+0.000138'),
 ('27','401859965','2026-06-08','NY vs SA','111-115','5,428','0.1799','0.1837','+0.0038','+0.000128'),
 ('28','401869416','2026-04-29','DET vs ORL','116-109','2,282','0.0180','0.0228','+0.0049','+0.000069'),
 ('29','401873198','2026-05-20','OKC vs SA','122-113','3,715','0.0635','0.0652','+0.0017','+0.000040'),
 ('30','401871157','2026-05-15','MIN vs SA','109-139','2,367','0.0201','0.0222','+0.0021','+0.000031'),
 ('31','401869386','2026-04-28','SA vs POR','114-95','1,419','0.0048','0.0059','+0.0011','+0.000010'),
 ('32','401869368','2026-04-22','OKC vs PHX','120-107','1','0.0121','0.0151','+0.0030','+0.000000'),
 ('33','401869389','2026-04-23','ATL vs NY','109-108','1','0.2527','0.0323','−0.2204','−0.000001'),
 ('34','401869392','2026-04-28','NY vs ATL','126-97','1,502','0.0223','0.0210','−0.0012','−0.000011'),
 ('35','401871333','2026-05-05','DET vs CLE','111-101','2,468','0.0516','0.0507','−0.0009','−0.000014'),
 ('36','401869393','2026-04-30','ATL vs NY','89-140','1,125','0.0429','0.0398','−0.0031','−0.000022'),
 ('37','401871159','2026-05-04','NY vs PHI','137-98','1,835','0.0291','0.0267','−0.0024','−0.000027'),
 ('38','401869408','2026-04-28','BOS vs PHI','97-113','2,319','0.4980','0.4936','−0.0044','−0.000063'),
 ('39','401873197','2026-05-18','OKC vs SA','115-122','4,760','0.2442','0.2408','−0.0034','−0.000100'),
 ('40','401871334','2026-05-07','DET vs CLE','107-97','2,979','0.0785','0.0719','−0.0066','−0.000122'),
 ('41','401871162','2026-05-10','PHI vs NY','114-144','1,590','0.0283','0.0130','−0.0153','−0.000151'),
 ('42','401873202','2026-05-28','SA vs OKC','118-91','3,062','0.0609','0.0526','−0.0083','−0.000158'),
 ('43','401869381','2026-05-01','TOR vs CLE','112-110','3,062','0.2044','0.1940','−0.0104','−0.000197'),
 ('44','401873200','2026-05-24','SA vs OKC','103-82','3,267','0.0564','0.0445','−0.0119','−0.000242'),
 ('45','401869409','2026-05-01','HOU vs LAL','78-98','2,477','0.0937','0.0634','−0.0302','−0.000464'),
 ('46','401873343','2026-05-23','CLE vs NY','108-121','3,241','0.1175','0.0902','−0.0273','−0.000549'),
 ('47','401873201','2026-05-26','OKC vs SA','127-114','3,891','0.0806','0.0574','−0.0232','−0.000559'),
 ('48','401873199','2026-05-22','SA vs OKC','108-123','4,117','0.1841','0.1605','−0.0236','−0.000602'),
 ('49','401871339','2026-05-17','DET vs CLE','94-125','2,688','0.1123','0.0644','−0.0479','−0.000798'),
 ('50','401869410','2026-04-30','PHI vs BOS','106-93','2,426','0.1919','0.1379','−0.0540','−0.000811'),
 ('51','401871161','2026-05-08','PHI vs NY','94-108','3,326','0.1841','0.1436','−0.0405','−0.000834'),
 ('52','401871338','2026-05-15','CLE vs DET','94-115','2,975','0.1608','0.1039','−0.0569','−0.001049'),
 ('53','401871152','2026-05-04','SA vs MIN','102-104','3,125','0.4210','0.3579','−0.0631','−0.001221'),
 ('54','401869402','2026-04-30','MIN vs DEN','110-98','3,412','0.2851','0.1212','−0.1638','−0.003463'),
 ('', '54 games, 15 series', '', '', '', '161,444', '0.1807', '0.1970', '', '+0.016308'),
]
TBL(['#', 'Game ID', 'Date', 'Matchup (home vs away)', 'Final', 'Ticks', 'Market Brier',
     'Model Brier', 'Advantage', 'Contribution'],
    [list(r) for r in A1_ROWS],
    widths=[430, 1100, 1000, 1500, 800, 800, 1000, 950, 900, 880], size=8)
P('Five final_margin values in the source CSV disagreed with the ESPN final scores and were '
  'corrected on 2026-08-29 against data/espn/playoff_games.parquet and playoff_pbp.parquet: '
  '401859967 −3 → −4, 401871335 8 → 7, 401869416 10 → 7, 401873343 −12 → −13, 401871338 −19 → −21. '
  'No quantity in this table or anywhere in the paper is computed from final_margin; the column is '
  'descriptive only, and the tick counts, advantages and contributions above are unchanged.')

CAP('Table A2 — Original-scale coefficients. Source: data/models/validation_metrics.json, '
    'data/models/validation_metrics_v2_interaction.json. Reported as the specification-reporting '
    'standard §6.6 argues for; home is identically 1 in the panel (Section 4.1).')
TBL(['Feature', 'v1', 'v2'],
    [['score_diff', '0.14701339', '0.26645352'],
     ['seconds_remaining', '0.00004603', '0.00004907'],
     ['elo_diff', '0.00392536', '0.00399344'],
     ['home', '0.00000000', '0.00000000'],
     ['score_diff × seconds_remaining', '—', '−0.00008725']],
    widths=[3760, 2800, 2800])

doc.save('Zhang_IdentificationBoundary_v1.1_IEEE.docx')
print('saved')
