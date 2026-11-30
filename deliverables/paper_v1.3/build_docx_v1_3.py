# -*- coding: utf-8 -*-
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn

FONT = 'Times New Roman'
BODY = 11

import os
OUT_DOCX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'Zhang_IdentificationBoundary_v1.3_full-playoffs.docx')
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

HEAD_FONT, ACCENT, ACCENT_DARK = 'Arial', (0, 0, 0), (0, 0, 0)      # headings in black: no colour in the document

def _head(run, size, color):
    """Headings in the sans family and accent colour of the reference manuscript; body text stays in Times."""
    run.font.name = HEAD_FONT; run.font.size = Pt(size); run.bold = True; run.font.color.rgb = RGBColor(*color)
    rf = run._element.get_or_add_rPr().get_or_add_rFonts()
    for tag in ('w:ascii', 'w:hAnsi', 'w:eastAsia', 'w:cs'):
        rf.set(qn(tag), HEAD_FONT)

def _shade(cell, fill):
    from docx.oxml import OxmlElement
    sh = OxmlElement('w:shd'); sh.set(qn('w:val'), 'clear'); sh.set(qn('w:color'), 'auto'); sh.set(qn('w:fill'), fill)
    cell._tc.get_or_add_tcPr().append(sh)

def H(text, lvl):
    p = doc.add_heading(text, level=lvl)
    for r in p.runs:
        _fix(r, BODY, bold=True)
        _head(r, 13 if lvl == 1 else 11.5, ACCENT if lvl == 1 else ACCENT_DARK)
    return p

def TITLE(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _fix(p.add_run(text), 15, bold=True)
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

def FIG(name, width=6.3):
    """A figure drawn by make_figures.py, centred, kept with the caption that follows it."""
    doc.add_picture(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figures', name), width=Inches(width))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(8)
    return p

def CAP(text):
    """Table / figure caption."""
    import re as _re
    text = _re.sub(r' File: \S+\.png\.', '', text)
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
P('Jacob Zhang · Draft v1.3, 2026-11-23 · complete 2026 playoff sample (V1 + V2 exchange contracts, 85 games) · target: International Journal of Forecasting (SSRN preprint first)', align=WD_ALIGN_PARAGRAPH.CENTER)
P('Status of this draft. Every sample-dependent number is computed on data/w5_v1full/ — all 85 games of the 2026 playoffs, 248,100 in-play ticks — by a re-implementation of the analysis layer: nba_scrapers/_w8_reimpl.py, _w8_h234.py, _w8_diagnostics.py and _v12_descriptives.py, each of which was first required to reproduce the published value on the V2-only sample, and _h2_clustered_across_anchors.py, which must first reproduce the single-draw H2 result of _w8_h234.py. The chain is run end to end by _pipeline_v1full.py; these are not run_all.py outputs (Section 7, item 11). Sample-dependent figures in the prose and Tables 2, 7, 8 and A1 are filled from those output files when the document is built, not typed. Bootstrap quantities use B = 9,999. Minimum detectable effects use the analytic cluster-robust standard error, which reproduces the published series value of 0.0286 as 0.0277. Figures 1–15 are drawn from the same output files by deliverables/paper_v1.3/make_figures.py. The supporting quantities that earlier drafts carried over from the 54-game sample have been recomputed by nba_scrapers/_v13_supplement.py, a re-implementation whose agreement with the published values is stated in Section 7, item 11. The previous draft (v1.2) held 77 of the 85 games; the eight opening games of the first round were collected for this one (Section 3.1).', italic=True)
RULE()

H('Abstract', 1)
P('Prediction-market prices are routinely benchmarked against statistical models, and in-play markets invite doing so on tick-level data. We compare Polymarket’s in-play prices for the 2026 NBA playoffs (248,100 ticks, 85 games, 15 series) with a pre-specified win-probability model. A tick-level bootstrap gives the market a decisive Brier advantage (+0.005, 95% CI [+0.0046, +0.0054]). Resampling series instead of ticks widens that interval forty-two-fold (wild cluster bootstrap-t, p = 0.58) — not because the advantage vanishes but because the design cannot see it: the series-level minimum detectable effect is 0.025, 5.0 times the estimate and 39 per cent of the market’s entire skill over the base rate. Magnitude, meanwhile, is set by the benchmark. One pre-specified interaction term removes 44 per cent of the gap; across six in-game benchmarks in an exploratory ladder, the tick-level bootstrap returns a decisive market advantage for four, a tie for one and a decisive model advantage for one, while at the series level none can be told apart from the market. What the design does detect is large: the market’s advantage over pre-game forecasts, and its faster absorption of high-information events. Auditing our own pipeline found two more unreported choices of the same kind: which exchange contract the collector read, whose correction cut the estimate from +0.016 to +0.005, and the random draw of comparison anchors, across which one clustered p-value ranges from 0.0002 to 0.98. The resampling unit is an unreported researcher degree of freedom; it manufactures precision that one postseason of data does not possess.')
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
  'and its bootstrap resampled the 161,444 market ticks then in hand as if each were an independent observation: '
  'idx = RNG.integers(0, n, n) (h1_accuracy.py:33). The consequence, established in Section 5.2, '
  'is a confidence interval understated in width by a factor of 35 to 42 on the corrected sample of Section 3.1, depending on whether '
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

P('The audit did not stop at the resampling unit, and this version of the paper differs from its '
  'first draft because of it. Tracing the sample back to the chain showed that the collector read '
  'one of the two exchange contracts Polymarket ran during the playoffs, which had removed most of '
  'the first round without raising an error (Section 3.1); and re-running the disequilibrium test '
  'showed that its comparison group is a single random draw under a fixed seed (Section 5.6). Both '
  'are the same kind of object as the resampling unit — a choice that production code answers by '
  'convention and that nothing downstream records — and both were found by asking of our own '
  'pipeline the question this paper asks of the literature. Every sample-dependent number below is '
  'computed on the corrected sample; where the first draft’s value is instructive it is quoted '
  'beside it and labelled as the V2-only record.')

H('1.2 From two degrees of freedom to an identification boundary', 2)
P('We hold the estimand fixed — the market’s Brier-score advantage over the model on the 2026 '
  'NBA playoff sample — and vary only two choices that this literature does not systematically '
  'report: the specification of the control model, and the unit at which forecast errors are '
  'resampled. Table 1 shows the resulting 2×2.')
CAP('Table 1 — Specification × inference (Exhibit A). Estimand: mean per-tick (model Brier '
    '− market Brier); positive = market more accurate. v1 = locked control; v2 = v1 plus one '
    'interaction term (Section 4.2). Source: data/w5_v1full/w8_reimpl_results.json, B = 9,999.')
TBL(['', 'Tick-level flat bootstrap', 'Series-level wild cluster bootstrap-t'],
    [['v1 (no interaction)',
      '+0.004995, 95% CI [+0.00460, +0.00538] → reads as a finding',
      'p = 0.5766 (Rademacher) / 0.5792 (Webb)'],
     ['v2 (+ one interaction)',
      '+0.002820, 95% CI [+0.00245, +0.00318] → reads as a finding',
      'p = 0.7227 / 0.7359']],
    widths=[2000, 4000, 3360])
P('Three sentences exhaust the table. First, two of the four cells produce a "finding", and both '
  'sit on the tick row: significance is set entirely by the inference axis. Second, the '
  'specification axis governs magnitude — v2 retains 56.5% of the v1 effect, so the single interaction term accounts for 43.5% of it — but changes no cell’s significance reading; the '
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
    'detections or non-detections (Section 5.6). Sources: data/w5_v1full/w8_reimpl_results.json, '
    'w8_h234_reimpl.json, h2_clustered_across_anchors.json; B = 9,999.')
TBL(['Quantity', 'Effect', 'MDE(80%)', 'Effect/MDE', 'Post-hoc power', 'G needed for 80%', 'Detected'],
    [['H1 v1 advantage (game)', '+0.0050', '0.0197', '0.25×', '10%', '1,323 games', 'no'],
     ['H1 v1 advantage', '+0.0050', '0.0249', '0.20×', '7%', '372 series', 'no'],
     ['v2 advantage', '+0.0028', '0.0235', '0.12×', '5%', '1,044 series', 'no'],
     ['H2 density diff, dynamic p90 (primary; across anchor draws)', '+0.005 (draw mean)', '—', '0.59× (median)', '36%', '43 series', 'no (31% of draws reject)'],
     ['H2 density diff, fixed 0.05 †', '+0.0108', '0.0188', '0.57×', '34%', '46 series', 'does not reject †'],
     ['H2 density diff, fixed 0.10 †', '+0.0134', '0.0162', '0.83×', '63%', '22 series', 'rejects †'],
     ['H3 mean gap, definition A', '−18.4 s', '14.1 s', '1.30×', '95%', '9 series', 'yes'],
     ['H3 mean gap, definition B', '−15.3 s', '7.5 s', '2.03×', '100%', '4 series', 'yes'],
     ['H4 hit rate, event/1 min', '+0.031', '0.055', '0.58×', '34%', '45 series', 'no'],
     ['H4 hit rate, event/5 min', '−0.050', '0.070', '0.71×', '50%', '30 series', 'no'],
     ['H4 hit rate, event/10 min', '−0.109', '0.105', '1.04×', '83%', '14 series', 'yes'],
     ['H4 hit rate, event/to-next-event', '+0.069', '0.036', '1.93×', '100%', '4 series', 'yes'],
     ['H4 hit rate, diff/1 min', '−0.022', '0.036', '0.61×', '38%', '40 series', 'no'],
     ['H4 hit rate, diff/5 min', '−0.111', '0.068', '1.63×', '99%', '6 series', 'yes'],
     ['H4 hit rate, diff/10 min', '−0.139', '0.103', '1.35×', '96%', '8 series', 'yes'],
     ['H4 hit rate, diff/to-next-event', '−0.014', '0.045', '0.32×', '13%', '149 series', 'no']],
    widths=[2600, 900, 1000, 1000, 1300, 1500, 1060], size=10)
P('The reading order matters. Table 1 invites the interpretation "clustering made the result '
  'insignificant". Table 2 replaces it: the series-level minimum detectable effect for the '
  'accuracy comparison is 0.0249, and the observed effect is 0.20 of that. It is not that '
  'clustering removed the effect; it is that this design never had the resolution to measure an '
  'effect of this size, and flat tick resampling concealed that boundary. The two tables must be '
  'read together — the first shows the disagreement, the second shows which side of it is '
  'informative. Detection in Table 2 is one-directional in effect/MDE: no quantity at or above '
  '1× went undetected, and every non-detection lies below 1×. On this sample the counted rows also separate cleanly from below — nothing under 1× is detected — but the claim stays one-directional and we do not assert the converse: a test at 0.8× has better than even power, so a detection below the line would be unremarkable. One row is held out of the count for a different reason: H2’s fixed-0.10 cell sits at 0.83× and rejects, but '
  'on a single anchor draw, and Section 5.6 explains why a single draw is not a result.')
P('One sentence of thesis: one postseason of market-versus-model comparison is under-identified '
  'for effect sizes of substantive interest; tick-level resampling conceals this, and we quantify '
  'the boundary it conceals.')

H('1.3 Contributions, and what this paper does not claim', 2)
P('This paper makes four contributions, each mapped to a results subsection. (a) It quantifies '
  'the precision overstatement of flat tick resampling inside a market-versus-model comparison: '
  'confidence-interval width understated ×34.8 at the game level and ×41.6 at the series level '
  '(Section 5.2). (b) It reports the design’s identification boundary: series-level MDE(80%) = '
  '0.0249 against an observed +0.0050 (0.20×, post-hoc power 7%), with on the order of 370 series — '
  'some twenty-five postseasons — needed for a conventionally powered test (Section 5.5); to our '
  'knowledge, on the targeted search reported in Sections 2.3 and 7, the power of such a '
  'comparison has not previously been reported. (c) It provides a positive control showing the '
  'inferential instrument discriminates rather than destroys: under nearly identical effective '
  'cluster counts (13.55 vs 13.59), the market’s faster absorption of high-information events is 1.30× its MDE and '
  'survives series-level clustering at p = 0.0017 (Section 5.8). (d) It documents two further '
  'unreported degrees of freedom of the same kind, both found in its own pipeline: the exchange '
  'contract a collector reads, whose correction moved the headline estimate by fourteen times the width of its tick-level interval (Sections 3.1 and 5.1), and the random draw of a '
  'matched-anchor comparison group, across which one clustered test returns p-values from 0.0002 to 0.98 (Section 5.6). The observation that the BCa interval is not a conservative default in '
  'the near-symmetric few-cluster regime is retained as a methodological note in Section 4.3 rather than as a contribution. An exploratory ladder of eight benchmarks (Section 5.4, Table 6) extends the point about specification from one interaction term to the model class.')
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
  'from efficiency are typically small in magnitude [2] — the regime our +0.005 estimate lives in, which is why its inferential fragility matters. The paired design '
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
  'roughly-fifty-cluster rule of thumb that makes 13.59 effective clusters disqualifying for '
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
P('Our market data are the on-chain fills in Polymarket’s NBA game-winner (moneyline) contracts. '
  'Polymarket ran two generations of its Conditional Token Framework exchange during the sample '
  'window: the V2 contract recorded its first fill on 2026-04-03, and the V1 contracts stayed live '
  'until the formal migration on 2026-04-28, ten days into the playoffs. The collection pipeline '
  'reads V2 chain events through an Envio HyperSync indexer; scanning 329,976,680 V2 OrderFilled '
  'events yielded 1,989,250 labelled moneyline trades from a candidate universe of 1,425 NBA '
  'moneyline markets spanning October 2025 to June 2026. That scan alone leaves the playoff sample '
  'incomplete, because the first round traded almost entirely on V1 — and the first draft of this '
  'paper was written on it. Scanning both V1 exchange contracts from the first day of the playoffs to the migration, blocks 85,675,178 to 86,150,378 (2026-04-18 00:00 UTC to 2026-04-29), returned 79,253,495 V1 fills platform-wide, of which 955,407 matched the NBA moneyline universe across 58 markets. Two of those markets are play-in games dated 2026-04-17 that were still trading after midnight UTC; they lie outside the playoffs-only scope, and their 40,139 fills are not used, which leaves 915,268 V1 fills in 56 playoff markets. The scan was run in two parts (Appendix Table A3), the window from 2026-04-21 first and the three days before it afterwards. The '
  'two records are disjoint by construction: a fill is emitted by exactly one exchange contract, '
  'the V1 and V2 event signatures differ, and the V1 series ends at 2026-04-28 11:00 UTC, where '
  'the V2 series takes over.')
P('The merged record is the sample used throughout: 2,904,518 trades in 104 playoff markets. Eighty-five of those markets match a game that was actually played, by date and team set against ESPN’s scoreboard; the other 19 were opened in advance for games that a series ended before reaching. The 85 games are every game of the 2026 playoffs, played between 2026-04-18 and 2026-06-13, and they yield 716,807 price ticks, of which 248,100 are in-play. The correction is not marginal. On the V2 record alone, eight first-round games dated 2026-04-21 to 2026-04-27 carried between 2 and 28 trades each, 49 in total, while the same games carry 641,737 fills on V1; twenty-five further first-round games — the eight openers of 2026-04-18 and 2026-04-19, three played on 2026-04-20 and fourteen between 2026-04-21 and 2026-04-27 — had no V2 trade at all and were absent from the game census entirely. Because the play-by-play collection targeted the market list that census produced, those twenty-five games were never scraped either; the choice of contract silently determined which games existed. After the merge no game in the sample is degenerate: across the 85 games the trade count runs from 8,940 to 90,083 (median 29,721), and the sparsest game carries 844 in-play ticks, against six games with none and two with exactly one on the V2 record.')
P('The correction was made in two steps, and the order is part of the record. The first V1 scan opened at 2026-04-21 00:00 UTC, and the previous draft of this paper was written on its 77 games: the eight opening games of the first round, played on 2026-04-18 and 2026-04-19, had markets in the candidate universe and no fill in either record, and a ninth game, Cleveland–Toronto on 2026-04-20, was in progress when the window opened and entered from 1,617 seconds remaining. That draft said so, and counted 85 games by inference from series lengths. Extending the scan back three days (blocks 85,675,178 to 85,804,777) returned 239,867 further NBA fills in 32 markets: between 8,940 and 35,582 for each of the eight openers, every one of which is now covered from tip-off, and 10,543 for the Cleveland–Toronto game, which goes from 1,276 to 1,957 in-play ticks. The eight openers add 18,000 in-play ticks. The sample was then checked against the schedule rather than against its own earlier outputs: ESPN lists 85 post-season games between 2026-04-18 and 2026-06-13, all 85 are in the sample, and each of the 15 series ends with one team at four wins. One property of the chain record is stated so that it is not mistaken for a collection gap: no NBA fill occurs on V1 between 15:01 and 16:25 UTC on 2026-04-20, blocks sampled inside that window return no V1 fill on any market while the contracts go on emitting other events, and a second query returned the same. The silence ends nearly seven hours before that day’s first tip-off and removes no in-play tick.')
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
  'verified for all 85 games, because an inverted mapping would flip the implied home-win '
  'probability globally and raise no error anywhere downstream. The resulting series records the '
  'home-side price at every second in which a trade occurred and is piecewise constant between '
  'ticks; across the 85 games it holds 716,807 ticks.')

H('3.2 Game data and the historical panel', 2)
P('Game-level data come from ESPN’s public NBA API, which returns second-level wallclock '
  'timestamps for each play. For the 85 playoff games we collected 41,682 play-by-play events and '
  'derived a labelled event table of 9,916 events: 9,779 scoring events plus 137 non-scoring ones '
  '(ejections, technicals, and missed clutch-time free throws). Of these, 2,319 are flagged as '
  'high-information, and the flag is dominated by a single subtype: 2,004 of the 2,319 — 86 per cent — are three-pointers.')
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
  'settlement trading). This leaves 248,100 ticks — 34.6 per cent of the 716,807 collected — over all 85 games and all 15 series (Table 3). No game is lost at this step: per-game in-play tick counts run from 844 to 5,614, with a median of 2,975. Cluster sizes remain uneven, so the nominal cluster '
  'count overstates the information available: the Herfindahl effective cluster count (Section '
  '4.3) is 77.43 at the game level and 13.59 at the series level.')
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
     ['OrderFilled events scanned (V1, blocks 85,675,178–86,150,378, two scans)', '79,253,495',
      'poly_data/data/v1_scan_stats_nba_pre0421.json; v1_scan_stats_overlap.json'],
     ['Candidate NBA moneyline markets (Oct 2025 – Jun 2026)', '1,425', 'sample/_nba_extract.log'],
     ['Playoff markets with any trade: V2 / V1 / merged', '79 / 56 / 104',
      'sample/nba_per_market_liquidity.parquet; data/w5_v1full/v13_scope_counts.json'],
     ['Labelled moneyline trades: V2 / V1 / merged', '1,989,250 / 915,268 / 2,904,518', 'same'],
     ['Markets matched to a played game', '85', 'data/w5_v1full/playoff_games.parquet'],
     ['Post-season games on ESPN’s schedule, 2026-04-18 to 2026-06-13', '85', 'data/w5_v1full/v13_scope_counts.json'],
     ['Market price ticks (85 games)', '716,807', 'data/w5_v1full/market_p_series.parquet'],
     ['In-play ticks (analysis sample; 85 games)', '248,100', 'data/w5_v1full/inplay_subset.parquet'],
     ['In-play ticks per game: min / median / max', '844 / 2,975 / 5,614',
      'data/w5_v1full/v12_descriptives.json'],
     ['Series represented', '15 of 15', 'same'],
     ['Effective clusters (Herfindahl), game / series', '77.43 / 13.59',
      'data/w5_v1full/w8_reimpl_results.json'],
     ['Playoff play-by-play events / labelled / high-information', '41,682 / 9,916 / 2,319',
      'data/w5_v1full/playoff_pbp.parquet; events_with_labels.parquet'],
     ['Historical games / rows (6 seasons)', '7,698 / 3,623,783', 'data/espn/historical_pbp_*.parquet'],
     ['Games in Elo series (12 exhibitions removed)', '7,686', 'data/models/nba_elo_series.parquet'],
     ['Training panel (5 seasons; 2025-26 held out for Elo only)', '6,455 games / 900,689 rows',
      'data/models/training_panel.parquet']],
    widths=[3400, 2000, 3960], size=10)

H('3.4 Four silent data defects', 2)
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
P('A fourth defect belongs with them. It was found only after the first draft of this paper had '
  'been written, and it is the most consequential of the four: the single hard-coded exchange '
  'address behind Section 3.1. The collector read one contract '
  '(poly_data/update_utils/update_chain.py:41); the first ten days of the playoffs traded on '
  'another; nothing failed. The games it removed did not appear as missing — they did not appear '
  'at all, because the game census was built from the trades the collector returned. The first '
  'draft explained the absence of the regular season by a third-party note about a deprecated '
  'subgraph indexer (poly_data/README.md:12), which is a statement about an indexer and not about '
  'the chain; the V1 contracts had never been scanned. Repairing the defect moved the headline '
  'estimate from +0.016308 to +0.004995, the largest change any of the four produced.')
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
  'collinear with the intercept and its fitted coefficient is exactly 0. Home-court advantage is not lost, but it does not reach the model through the Elo input: the differential the model sees is the raw rating gap, which is symmetric between the two teams, and the +65 points act only inside the rating recursion. Because every row is written from the home side, the fitted intercept (0.121 on the logit scale) and the clock term carry it. This is a property of the encoding, not of the model: re-expressing the '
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
  'each game’s Elo differential uses each team’s most recent rating strictly before that date. For a playoff game that is the rating at the end of the regular season: ratings are not updated from one playoff game to the next, a handicap for every benchmark that uses Elo (Section 5.4). '
  '«CITE: origin reference for the Elo rating system — not Crossref-verified; see References.»')
P('The v1 specification carries no interaction terms, and this was a stated simplification rather '
  'than an oversight. The training script’s docstring records, at build time, that a linear model '
  'cannot express the proposition that a lead matters more late in the game — that this requires '
  'score_diff × seconds_remaining — and that the term was "deferred to v2 robustness" '
  '(train_wp_model.py:9-11). It is timestamped 2026-07-08 19:34; the first market-versus-model '
  'accuracy result did not exist until 25 hours later. The perturbation Section 4.2 applies is '
  'therefore pre-specified, in the model’s own source, before any result existed that it could '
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
  'to 0.26645 at the buzzer, a span of 17.6 to one (Figure 9). On the held-out historical season v2 '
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
  'tick counts correlate strongly and negatively with the final margin (Spearman −0.621) — close games generate more ticks — and only weakly with the per-game advantage itself (Pearson +0.061, Spearman −0.059); the gap between the two weightings (+0.004995 versus +0.003969, a 21% reduction) is carried by a handful of heavily traded games rather than by a general tendency, which Section 5.3 documents. (On the V2-only record the same correlations were +0.371 and +0.207, inflated by two single-tick games.)')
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
  '[24]: 77.43 at the game level, 13.59 at the series level.')
P('That last figure dictates the test statistic, in four steps. First, percentile-bootstrap '
  'coverage is unreliable below roughly fifty effective clusters [11], so at 13.59 the percentile interval cannot carry the series-level conclusion. Second, the standard '
  'remedy is the wild cluster bootstrap-t [10], which imposes the null, '
  're-signs whole clusters of restricted residuals, and refers the observed cluster-robust t to the '
  'resulting distribution, with p = (1 + #{|t*| ≥ |t_obs|})/(B + 1). Third, because series lengths '
  '(4–7 games) make cluster sizes unequal by construction [12], we report '
  'Rademacher and Webb six-point weights [13] in parallel; at B = 9,999 the two differ by 0.003 on the headline test (0.5766 versus 0.5792), so no conclusion rests on the weight choice. (At B = 999 they differ by 0.003 on this sample and differed by 0.024 on the V2-only record; we report both schemes rather than assume they agree.) Fourth, we do not use the bias-corrected and accelerated '
  'interval [25], and the reason is worth a sentence because BCa is often reached for '
  'as the cautious default: its own diagnostics say it does not apply. At B = 9,999, z0 is −0.0046 at the game level and +0.0089 at the series level, the acceleration 0.0039 and 0.0148, and the fraction of bootstrap draws below the point estimate 0.4981 and 0.5036 — the sampling '
  'distribution is already close to symmetric and unbiased, so BCa would correct a problem these data do not have. On the V2-only record the same diagnostics were larger (z0 = 0.0006 and 0.0332, acceleration 0.0111 and 0.0412) and positive at both levels, so there BCa would have shifted the interval toward greater significance, the opposite of a conservative choice.')
P('Three reporting rules apply throughout. All bootstrap quantities, for all four hypotheses, use '
  'B = 9,999, at which the Monte-Carlo standard error of a reported p-value is at most about 0.005 '
  '(0.002–0.005 for the headline tests, smaller for p-values near the floor). The smallest '
  'attainable wild-bootstrap p is 1/(B + 1) = 0.0001; values at the floor are written p < 0.0001, '
  'never as equalities. And every reported p-value comes from the output file named in its caption (data/w5_v1full/ for the corrected sample); on the V2-only record a sensitivity script that re-ran the same test printed values within about 1.5 '
  'Monte-Carlo standard errors (RNG consumption order), and we cite it only for differences, never '
  'for levels.')
P('The same three-layer treatment applies to the other hypotheses. Disequilibrium (H2) compares the '
  'density of ticks exceeding a divergence threshold in the 60 seconds after a scoring event '
  'against matched random anchors in the same games, at the 90th percentile of the '
  'absolute-divergence distribution (0.1904) and at two fixed thresholds; anchors are generated per '
  'game and matched in count, so the two groups are paired within games and resampled together — a '
  'correction to the original independent-resampling estimator, not a reproduction of it. The anchor positions are themselves a random draw, and Section 5.6 reports the statistic across redraws rather than at one seed. Reaction speed (H3) measures seconds from an event until the market price first crosses the midpoint between its level at the event (the first tick at or after it) and a reference target, under two definitions of the target: the model’s probability at the first tick at least one second after the event (definition A), and the market’s own price at the first tick at least 300 seconds after it (definition B). An event enters a definition only if the price reaches that midpoint within 300 seconds, and definition B also needs a tick that late, which is why the two definitions cover different numbers of events. The trading '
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
  'column of Table 5 carries the same 0.24969 for the market and for the model. '
  'We use equal-width probability bins, with a primary decomposition '
  'at 20 bins reported alongside 10, 30 and 50. The bin count must be stated because the share of '
  'the gap attributable to resolution is not invariant to it — 86, 81, 83 and 67 per cent at 10, 20, 30 and 50 bins, against 86, 88, 90 and 79 on the V2-only record; what is invariant is the ordering (the market is better on both components '
  'at every bin count), and the argument uses the ordering, not the share.')
P('The second diagnostic tests the mechanism on data the playoff sample cannot contaminate. We take '
  'the 6,455-game historical panel as an empirical base rate, restrict to the fourth quarter (fewer '
  'than 720 seconds remaining), bucket by score differential into eight bins, and compare each '
  'bucket’s empirical win rate against the mean market and model probabilities in the corresponding '
  'playoff buckets, summarising with an unweighted mean absolute error. Because the base rate comes '
  'from outside the playoff sample entirely, this check is unaffected by the effective-cluster '
  'problem that governs Section 4.3 — it is the paper’s strongest external-validity anchor (Section '
  '6.5). One caveat belongs here: the clock field cannot separate the fourth quarter from overtime '
  '(overtime periods carry their own 0–300 s clock), and overtime games account for 12.01 per cent of the playoff sample’s fourth-quarter ticks against 7.23 per cent of the panel’s. We report the '
  'with-overtime table as the primary result and the without-overtime table as a contamination '
  'diagnostic: excluding games that reached a fifth period conditions on an outcome realised after the tick being scored. «CHECK: on the V2-only record the published without-overtime errors rose; the re-implementation, which identifies overtime games by a fifth period in the play-by-play rather than by the clock field, has all three fall on both samples. The direction is unresolved; the ordering is the same either way.»')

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
P('and the effect attaining equality is the minimum detectable effect. For each pre-specified '
  'quantity we compute it at the series level (and at the game level for H1) with α = 0.05, '
  '1 − γ = 0.80 and ν = G − 1:')
MAINDISP('MDE(0.80) = (t_0.975,G−1 + t_0.80,G−1) × SE_cluster,')
P('two-sided, α = 0.05, with degrees of freedom ν = G − 1 on the nominal cluster count and the analytic cluster-robust standard error — the first draft read the standard error from the bootstrap outputs instead, and on the V2-only record the two conventions give series values of 0.0277 and 0.0286, so the ratios below are indicative to about 5 per cent; the implied sample size for 80 per cent power assumes SE ∝ 1/√G at fixed cluster composition (data/w5_v1full/w8_reimpl_results.json). Three honesty boundaries are declared with the tool. First, the degrees-of-freedom '
  'convention is ν = G − 1; using ν = G_eff − 1 would raise H1’s series MDE from 0.0249 to 0.0251 (effect/MDE 0.201× → 0.199×), so the convention we report is the one '
  'less favourable to our own thesis, and we say so rather than leave it to be discovered. Second, '
  'the analytic MDE is a t-approximation, not a simulation; at G_eff ≈ 13.6 the wild bootstrap’s true rejection behaviour may deviate in either direction, and Figure 13 checks it by simulation: at the analytic MDE the test rejects in 78 per cent of replicates where the approximation promises 80, so the boundary reported here is, if anything, slightly optimistic. Third, '
  'post-hoc power at the observed effect is a monotone transform of the p-value and adds no '
  'information beyond it [27]; we report it for one purpose only — translating "not significant" into '
  '"more likely than not undetectable in this design" — and the working quantities are the MDE and '
  'the effect/MDE ratio. Two power conventions exist for the post-hoc figure; our canonical numbers '
  'use the shifted central-t convention that matches the MDE formula (7.3% for H1 at the series level); the exact noncentral-t value is 8.7%. One '
  'labelling rule for Table 2: H3’s row uses the mean-metric gap on the disjoint contrast '
  '(high-information minus other events, −18.4 s), which is the estimand its cluster-robust SE '
  'belongs to; the headline medians of Section 5.8 (37 s versus 16 s) are a different summary of '
  'the same phenomenon and are not interchangeable with it.')
P('Three consequences are arithmetic rather than assertion. First, the degrees-of-freedom '
  'convention enters only through the two quantiles, so it is visible in the multiple: at G = 15 '
  'and ν = G − 1 = 14 the multiple is t_0.975,14 + t_0.80,14 = 3.013, while ν = G_eff − 1 = 12.59 gives 3.039, a factor of 1.009 that carries H1’s series MDE from 0.0249 to 0.0251 and leaves its effect/MDE at 0.20× to two decimals. Second, setting 1 − γ = 0.50 makes t_0.50,ν = 0, so the effect a '
  'design detects with probability one half is t_0.975,ν × SE_cluster — at ν = 14, exactly 0.712 of '
  'MDE(0.80). Any quantity below 0.712 times its own minimum detectable effect is therefore more '
  'likely than not to be missed; H1’s 0.20× lies far below that line, and the 7 per cent we report is the value of that statement, not an independent one. Third, the G-needed column inverts the '
  'same expression: holding the multiple fixed and taking SE ∝ 1/√G at fixed cluster composition, '
  'the required cluster count scales as (MDE/δ)², so 15 × (0.0249/0.0050)² ≈ 370 series.')
RULE()

# ============================== 5 RESULTS ==============================
H('5 Results', 1)
P('Hypotheses are reported in their pre-specified order (H1 accuracy; H2 disequilibrium; H4 '
  'tradability) with the reaction-speed mechanism (H3) last, after the identification boundary '
  'that its contrast with H1 illuminates.')

H('5.1 The tick-level result', 2)
P('At the tick level the comparison looks decided. Over 248,100 in-play ticks the market’s Brier '
  'advantage over v1 is +0.004995 (market Brier 0.186708, model 0.191702), and the flat bootstrap '
  'CI is [+0.00460, +0.00538] — width 0.0008, cleanly excluding zero. The counterfactual model does '
  'not escape: v2’s tick-level advantage is +0.002820, CI [+0.00245, +0.00318], also excluding '
  'zero. Both cells of Table 1’s tick row read as findings. On the V2-only record the same cell '
  'read +0.016308, [+0.01586, +0.01676]. Restoring the first round cut the estimate by 69 per cent '
  'and left the tick-level verdict exactly where it was — an interval 0.0008 wide sat on an estimate that the choice of contract moved by 0.0113, fourteen times that width. That is the '
  'paper’s argument made by its own data. Figure 1 shows the four cells as a forest plot.')
FIG('fig01_spec_inference_forest.png')
CAP('Figure 1 — Specification × inference forest plot. Two of four cells read as a finding — both '
    'on the tick row. Data: data/w5_v1full/w8_reimpl_results.json. File: '
    'deliverables/paper_v1.3/figures/fig01_spec_inference_forest.png.')

H('5.2 The inference ladder', 2)
P('Table 4 re-estimates the same point estimate under the three resampling units of Section 4.3, and Figure 2 sets the resulting interval widths beside those of H3.')
CAP('Table 4 — H1 (v1) under three resampling units. B = 9,999. The game and series intervals are percentile cluster-bootstrap intervals, reported for their width; the verdict is the wild cluster bootstrap-t p-value. Source: '
    'data/w5_v1full/w8_reimpl_results.json.')
TBL(['Unit', 'G', 'G_eff', '95% CI', 'Excludes 0', 'CI width ×tick', 'wcb-t p (Rad / Webb)'],
    [['tick', '248,100', '248,100', '[+0.00460, +0.00538]', 'yes', '×1.0', '—'],
     ['game', '85', '77.43', '[−0.00869, +0.01846]', 'no', '×34.8', '0.4890 / 0.4804'],
     ['series', '15', '13.59', '[−0.01093, +0.02153]', 'no', '×41.6', '0.5766 / 0.5792']],
    widths=[900, 1100, 1000, 2100, 1100, 1300, 1860], size=10)
P('Moving from ticks to games widens the interval 34.8-fold and it covers zero (wild cluster bootstrap-t p = 0.4890 / 0.4804). Moving to series widens it 41.6-fold '
  '(p = 0.5766 / 0.5792). The v2 row behaves identically in shape: game-level p = 0.6892 / 0.6903, '
  'series-level p = 0.7227 / 0.7359. Significance moves only along the inference axis; '
  'anticipating Section 5.5, the series-row nulls should not be read as "no effect" — at 0.20× '
  '(v1) and 0.12× (v2) of their minimum detectable effects, those cells carry little information '
  'either way. On the V2-only record the game row still excluded zero on the percentile interval '
  '(p = 0.0551 / 0.0528); on the corrected sample only the tick row does.')
P('Three robustness checks agree with the series-level reading, and one dependency must be '
  'disclosed rather than discovered. Game-equal weighting gives +0.003969 (n = 85, t = 0.672, p = 0.5037); a sign test finds the market ahead in 48 of 85 games (p = 0.2780); and the two '
  'bootstrap weight schemes differ by 0.003. But these analyses run at 7–10 per cent power (Table '
  '2), so their agreement is not threefold confirmation that the effect is absent — it is '
  'threefold confirmation that this design cannot see an effect of this size. The disclosure concerns what the game-equal figure is. Its p-value treats each game as one observation, so it is a game-level test and agrees with the game row of Table 4 for that reason; it is not evidence that weighting removes the tick-level finding. Resampling ticks while weighting games equally still excludes zero (flat-bootstrap 95% CI [+0.0037, +0.0042] for v1 and [+0.0036, +0.0041] for v2): the choice of estimand moves the point estimate, and only the resampling unit moves the verdict (Figure 3).')
P('A leave-one-team-out diagnostic completes the picture (data/w5_v1full/w8_diagnostics.json): '
  'leaving out each team in turn — removing every series that team played — the series-level null '
  'stands under all sixteen drops (wild cluster bootstrap-t p between 0.31 and 0.84). What moves '
  'is the point estimate, and by a wide margin relative to its size: it runs from −0.0034 with San '
  'Antonio dropped and −0.0019 with New York dropped to +0.0093 with Houston dropped, +0.0090 with Denver dropped and +0.0086 with Minnesota dropped. On the V2-only record this diagnostic looked different — dropping '
  'Denver flipped the verdict to rejection (p = 0.0284 / 0.0259) and dropping Minnesota split it '
  'across weight schemes — and Section 6.2 reads the contrast.')
FIG('fig02_ci_width_by_unit.png')
CAP('Figure 2 — CI width by resampling unit, H1 (left) and H3 (right). The two panels have different units; each bar is labelled with its ratio to the finest unit. Data: data/w5_v1full/w8_reimpl_results.json, v13_supplement.json. '
    'File: deliverables/paper_v1.3/figures/fig02_ci_width_by_unit.png.')
FIG('fig03_tick_vs_game_weighting.png')
CAP('Figure 3 — Tick-weighted versus game-equal weighting: advantage, directional accuracy, top-2 '
    'concentration. Data: data/w5_v1full/v12_descriptives.json. File: '
    'deliverables/paper_v1.3/figures/fig03_tick_vs_game_weighting.png.')

H('5.3 Anatomy of the advantage: a residual of two large numbers, concentrated, and mechanically located', 2)
P('The +0.004995 is not 85 games each contributing a little. It is the net of +0.02328 in positive '
  'contributions from 48 games and −0.01828 in negative ones from 37 — the net is 21.5 per cent of the gross positive part (Figure 4). A single series, the New York–San Antonio Finals (5 games, 25,420 '
  'ticks), contributes +0.005668, or 113.5 per cent of the net effect: the other fourteen series sum to less than zero. The cumulative-contribution curve, ordered by absolute size, is non-monotone (Figure 5; top-1/2/3: 53.3%, 105.4%, 60.2%) because the third-largest absolute contributor, a '
  'Denver–Minnesota game, is negative (−0.002253). Two Finals games alone — game 4 (2026-06-10, '
  'New York 107–106 San Antonio, down 29 points at the trough; 5,614 ticks; per-game advantage '
  '+0.1149) and game 5 (2026-06-13, San Antonio 90–94 New York, up 16 at the peak; 5,147 ticks; +0.1284) — carry 4.34 per cent of the tick weight and 105.4 per cent of the effect. This '
  'concentration is the mechanical cause of the identification boundary: effects concentrated in '
  'few clusters are exactly the effects whose cluster-level standard errors are large.')
P('The restored first round is where the rest of the estimate went. The 31 games the correction added (81,666 ticks) run the other way: over them the model’s Brier score is 0.1884 against the '
  'market’s 0.2053, a tick-weighted advantage of −0.0170. The Denver–Minnesota series, a single '
  'game on the V2-only record, is six games and 17,743 ticks on the corrected one and contributes '
  '−0.003351 (−67.1 per cent of the net); Houston–Los Angeles Lakers contributes −0.003561 (−71.3 '
  'per cent). We report this as a fact about the sample and not as a finding about first rounds: '
  'it is 31 games, and the paper’s own machinery says what 31 games can identify.')
P('One disclosure strengthens rather than weakens this reading. In the two Finals games the '
  'market’s own Brier scores are 0.6227 and 0.4476 — both far worse than the 0.25 of a constant 0.5 '
  'forecast. On the observations that carry the whole of the headline effect, "market advantage" '
  'means the model was even more wrong than a market that was itself badly wrong; in extreme games '
  'the estimand measures who erred less, not market efficiency.')
P('Where does the advantage live, mechanically? The Murphy decomposition (20 bins) puts 81.2 per cent of it in resolution (market 0.06882 vs model 0.06487) and the rest in reliability (0.00614 '
  'vs 0.00705). The share moves with the bin count — 67 to 86 per cent across 10–50 bins, against '
  '79 to 90 on the V2-only record — so it is not a number this sample pins down; the ordering — '
  'market better on both components at every bin count — does not move, and the argument rests on '
  'the ordering alone (Figure 6, Table 5). The resolution gap has a pre-declared structural cause: '
  'v1 cannot express a time-varying lead value (Sections 4.1–4.2). The independent fourth-quarter '
  'calibration check corroborates it outside the playoff sample: across eight score-differential '
  'buckets, v1’s mean absolute calibration error is 0.0984 against the market’s 0.0351 — 2.80 times — while v2’s is 0.0334 (0.95 of the market’s). The check barely moves with the sample '
  'correction (2.73 to 2.80 times on identical bucketing), which is what an external base rate '
  'predicts. «CHECK: these levels come from re-implemented bucket edges, which reproduce the '
  'published ratio on the V2-only record to 1.3 per cent (2.728 against 2.693) and the [−5, 0) '
  'bucket exactly, but not the published levels (0.0905 / 0.0336 / 0.0335); confirm the edges '
  'before citing levels.» The without-overtime variant (0.0953 / 0.0340 / 0.0307) is reported '
  'only as a contamination diagnostic showing the ordering survives (Section 4.4). One bucket '
  'resists: in the [−5, 0) bucket v2’s error (0.0775) remains 2.2 times the market’s (0.0349), so '
  'the interaction term closes most but not all of the calibration gap, and Figure 7 marks that bucket. Finally, in the two Finals games the market and the model sat on the same wrong side of 0.5 for 85–89 per cent of ticks (Figure 8), and the model was the more extreme of the two (Brier 0.7376 and 0.5760 against the market’s 0.6227 and 0.4476): it priced a mid-game lead as nearly decisive. The disagreement is in reaction strength, not direction, and here the error is over-reaction to an early lead — what a lead coefficient that cannot shrink early and grow late produces, and what the interaction term of Section 5.4 is there to repair.')
CAP('Table 5 — Murphy decomposition (20 bins) and the resolution share by bin count, share = '
    'resolution gap / (resolution gap + reliability gap). Source: '
    'data/w5_v1full/w8_diagnostics.json.')
TBL(['Component', 'Market', 'v1 model', 'Bins', 'Resolution share'],
    [['Reliability (↓)', '0.00614', '0.00705', '10', '85.7%'],
     ['Resolution (↑)', '0.06882', '0.06487', '20', '81.2%'],
     ['Uncertainty', '0.24969', '0.24969', '30', '82.9%'],
     ['', '', '', '50', '67.2%']],
    widths=[2200, 1700, 1700, 1500, 2260])
FIG('fig04_per_game_advantage.png')
CAP('Figure 4 — Per-game advantage, sorted. Data: data/w5_v1full/v12_descriptives.json '
    '(per_game; Appendix Table A1). File: deliverables/paper_v1.3/figures/fig04_per_game_advantage.png.')
FIG('fig05_cumulative_contribution.png')
CAP('Figure 5 — Cumulative contribution curve (non-monotone by construction). Same data. File: '
    'deliverables/paper_v1.3/figures/fig05_cumulative_contribution.png.')
FIG('fig06_murphy_by_bins.png')
CAP('Figure 6 — Murphy decomposition by bin count. Data: data/w5_v1full/w8_diagnostics.json. '
    'File: deliverables/paper_v1.3/figures/fig06_murphy_by_bins.png.')
FIG('fig07_q4_calibration_by_bucket.png')
CAP('Figure 7 — Fourth-quarter calibration error by score-differential bucket: the absolute gap between each forecast and the historical win rate, for the market, v1 and v2 (with-overtime table). The [−5, 0) bucket is the one the interaction term does not close. Data: data/w5_v1full/w8_diagnostics.json. File: deliverables/paper_v1.3/figures/fig07_q4_calibration_by_bucket.png.')
FIG('fig08_finals_g4_g5_paths.png')
CAP('Figure 8 — Price and model paths, Finals G4/G5. Data: data/w5_v1full/inplay_subset.parquet. '
    'File: deliverables/paper_v1.3/figures/fig08_finals_g4_g5_paths.png.')

H('5.4 The specification counterfactual', 2)
P('v2 exists to decouple the two axes of Table 1, and it does. On the playoff sample the one added term moves the advantage from +0.004995 to +0.002820 — it removes 43.5 per cent of the effect, against 29.4 per cent on the V2-only record — '
  'while the tick-level interval still excludes zero: removing the defect does not remove the '
  'finding, so the inference level alone is sufficient to produce it. That the defect alone is not '
  'sufficient is shown by the v1 series cell of Table 1, which is null under clustered inference '
  'with the defect intact. On the independent 2024-25 test season the term’s value is real and its '
  'profile matches the mechanism: the overall Brier improves by 0.00444, and the percentage gain '
  'rises monotonically with lateness — 2.89, 3.45, 9.14, 17.76, 24.54, 26.98 per cent of v1’s Brier '
  'for the full game, final 24, 12, 5, 2 and 1 minutes respectively, every slice’s game-clustered CI '
  'excluding zero (Figure 11; this one analysis uses B = 1,000, stated in the figure). Excluding '
  'overtime games — a contamination diagnostic only, since fifth periods are realised after the '
  'forecasts being scored — the same monotone profile reads 3.19 to 33.04 per cent. In the final '
  'minute both models’ absolute Brier worsens; the gap between them keeps widening, which is the '
  'accurate statement (not "v1 deteriorates while v2 does not").')
P('Three anticipated objections, answered in the data. "The interaction was engineered to fire '
  'late": the term score_diff × seconds_remaining is identically zero at the buzzer, where the gain '
  'is largest; the mechanism is that the term frees the score-differential coefficient itself '
  '(constant 0.14701 under v1; 0.01517 → 0.26645 under v2, Figure 10). "The gain lives only in the '
  'endgame": the term works at both ends — discounting early leads and amplifying late ones — and '
  'the full-game gain is 0.00444. "v1 is simply weak": v1’s single compromise slope, 0.14701, is '
  'approximately v2’s mid-game value; v1 is not broken, it is forced to use one number for the '
  'whole game.')
P('One further comparison was not pre-specified and is reported as exploratory. Table 6 holds the playoff sample, the training seasons, the estimator settings and the inference fixed, and changes only the benchmark; for each benchmark it reports both rows of Table 1, the tick-level flat bootstrap and the series-level test. Read down the tick column, the benchmark decides the finding: the market is decisively ahead of four in-game benchmarks, indistinguishable from one, and decisively behind another, the complete closed form of Section 4.1 (−0.0014, tick-level 95% CI [−0.0017, −0.0010]). Read down the series column, none of the six in-game benchmarks can be told apart from the market, and at this sample size none could be: each sits at or below 0.20× its minimum detectable effect. This is Table 1 with eight rows instead of two, and it is the identification boundary restated across model classes: the size, and here the sign, of the market’s advantage is set by the benchmark’s specification, and the design can no more rank these benchmarks against the market than it can rank v1.')
P('Three readings of the rungs, with their limits. First, the estimand can detect a market advantage when one is large. Against forecasts that use no in-game information — the pre-game Elo differential, or the market’s own last price before tip-off held fixed — the market is ahead by +0.0624 and +0.0740, and the series-level test rejects both (p = 0.0164 and 0.0056). That is a positive control on H1’s own estimand, but its scale should be read with it: neither pre-game forecast has meaningful skill on this sample (Brier 0.2491 and 0.2607 against a base rate of 0.2497), so what the design detects, at 1.02× and 1.25× its minimum detectable effect, is the whole of the market’s in-play skill and little less. Second, the advantage over v1 is a statement about v1’s functional form rather than about in-game information as such. The lead divided by the square root of the time remaining is the shape the closed form of Section 4.1 prescribes. With Elo added as in v1 it has a lower Brier score on the held-out 2024-25 season than v1 or v2 (0.1479 against 0.1539 and 0.1495) and leaves a playoff gap of −0.0001; with Elo scaled by the square root of the time remaining, as the closed form also prescribes, it is the best fitted benchmark on the test season (0.1476). Nothing on the playoff sample selected these forms: they come from Section 4.1 and their ranking from the test season. Third, Elo is doing little for v1 here. A benchmark with no Elo input sits closer to the market on the playoffs than v1 does (+0.0024 against +0.0050), which is what ratings frozen at the end of the regular season would produce (Section 4.1). The gradient-boosted rung is reported for completeness and supports no conclusion: it was not tuned, and it scores worse than v1 on the test season (0.1562).')
CAP('Table 6 — Benchmark ladder (exploratory; not pre-specified). Each fitted benchmark is trained on the same 5,127 games (2020-21 to 2023-24) with v1’s estimator settings and scored on the 1,328 games of the 2024-25 test season and on the playoff sample; v1 and v2 are the locked models, not refits, and refitting v1 with this script reproduces its probabilities exactly. Tick-level interval: flat bootstrap. Series level: percentile cluster interval and wild cluster bootstrap-t p (Rademacher / Webb). B = 9,999 throughout. Seconds remaining are floored at 1 in the closed-form inputs; the gradient-boosted model is scikit-learn’s HistGradientBoostingClassifier (300 iterations, learning rate 0.08, 31 leaves), untuned. Test-season and playoff Brier scores are not comparable in level: the panel is sampled from play-by-play events, the playoff sample at trade ticks. Source: data/w5_v1full/v13_model_ladder.json (nba_scrapers/_v13_model_ladder.py).')
TBL(['Benchmark', 'Inputs', 'Test-season Brier', 'Playoff Brier', 'Benchmark − market', 'Tick-level 95% CI', 'Series 95% CI', 'Series p (Rad / Webb)', 'Effect/MDE'],
    [['Market', '—', '—', '0.1867', '—', '—', '—', '—', '—'],
     ['Pre-game Elo only', 'Elo differential', '0.2178', '0.2491', '+0.0624', '[+0.0616, +0.0631]', '[+0.0218, +0.1000]', '0.0164 / 0.0150', '1.02×'],
     ['Pre-game market price, frozen', 'last price before tip-off', '—', '0.2607', '+0.0740', '[+0.0733, +0.0748]', '[+0.0351, +0.1103]', '0.0056 / 0.0046', '1.25×'],
     ['Score and clock, no Elo', 'lead, seconds remaining', '0.1622', '0.1891', '+0.0024', '[+0.0019, +0.0029]', '[−0.0184, +0.0258]', '0.8305 / 0.8322', '0.07×'],
     ['v1 (locked)', 'lead, seconds remaining, Elo', '0.1539', '0.1917', '+0.0050', '[+0.0046, +0.0054]', '[−0.0109, +0.0215]', '0.5766 / 0.5792', '0.20×'],
     ['v2 (v1 + lead × seconds)', 'v1 + one interaction', '0.1495', '0.1895', '+0.0028', '[+0.0025, +0.0032]', '[−0.0130, +0.0179]', '0.7227 / 0.7359', '0.12×'],
     ['Closed-form shape: lead/√t, Elo', 'lead/√(seconds remaining), Elo', '0.1479', '0.1866', '−0.0001', '[−0.0004, +0.0002]', '[−0.0149, +0.0143]', '0.9904 / 0.9900', '0.00×'],
     ['Closed form: lead/√t, Elo·√t', 'lead/√t, Elo × √(t/2880)', '0.1476', '0.1853', '−0.0014', '[−0.0017, −0.0010]', '[−0.0159, +0.0129]', '0.8488 / 0.8590', '0.06×'],
     ['Gradient-boosted trees', 'lead, seconds remaining, Elo (no form imposed)', '0.1562', '0.1900', '+0.0033', '[+0.0028, +0.0037]', '[−0.0197, +0.0281]', '0.7942 / 0.8083', '0.09×']],
    widths=[1500, 1400, 720, 720, 820, 1400, 1400, 900, 500], size=7)
FIG('fig09_lead_value_by_time.png')
CAP('Figure 9 — Empirical win rate for a +5 lead by time remaining, versus v1 and v2 predictions. '
    'Data: data/models/training_panel.parquet. File: '
    'deliverables/paper_v1.3/figures/fig09_lead_value_by_time.png.')
FIG('fig10_effective_slope.png')
CAP('Figure 10 — Effective score-differential slope by seconds remaining, v1 vs v2. Data: '
    'data/models/validation_metrics*.json. File: deliverables/paper_v1.3/figures/fig10_effective_slope.png.')
FIG('fig11_v2_gain_by_time_slice.png')
CAP('Figure 11 — v2 Brier gain by time slice, with and without overtime games (B = 1,000, '
    'game-clustered). Data: data/w5_v1full/v13_supplement.json (test), which reproduces the published slice values exactly. File: deliverables/paper_v1.3/figures/fig11_v2_gain_by_time_slice.png.')

H('5.5 The identification boundary', 2)
P('Table 2 (Section 1.2) is the paper’s central result, and four sentences follow from it. First, '
  'H1’s series-level null is arithmetic, not evidence: at 0.20× the minimum detectable effect, a '
  'true effect of exactly the observed size would be missed more than nine times in ten (power 7%). Second, H2’s primary threshold ran at 36 per cent power at the median anchor draw — '
  'its null was never a test. Third, the four H4 cells that read "indistinguishable" have minimum '
  'detectable effects of 3.6–7.0 hit-rate percentage points; a stable five-point edge in a liquid '
  'market would be large, and this design cannot rule one out. Fourth, the adequately powered '
  'quantities are the detected ones — H3 at 1.30–2.03× its MDE, and the H4 price-path cells at or '
  'above 1× — so detection tracks the identification ratio, not the hypothesis’s plausibility. '
  'Figure 12 puts all sixteen quantities on one axis. Detection is one-directional in effect/MDE: nothing at or above 1× went undetected, and every non-detection lies below 1×. (We do not claim the converse. Among the counted rows nothing below 1× is detected on this sample, but a test at 0.8× has better than even power, and the single-draw H2 row at 0.83× rejects.) The pattern is close to arithmetic and is offered as a reading aid, not as a finding: effect/MDE is the absolute t-statistic divided by 3.013, so a ratio of one is a t-statistic of three, which any test at the 5 per cent level rejects, and a non-rejection cannot sit much above 0.712×. What the ratio adds is a scale, and the scale can be read in Brier units. The series-level MDE of 0.0249 is 39 per cent of the market’s whole skill over the base rate (0.063) and 5.6 times the test-season gain that separates v2 from v1 (0.0044): differences between reasonable in-game benchmarks are several times smaller than anything one postseason can resolve.')
P('The reverse statement is more useful than any robustness paragraph: to test H1 at the series '
  'level with 80 per cent power would take on the order of 370 series — some twenty-five complete '
  'postseasons; v2 would take more than a thousand. On the V2-only record the same arithmetic gave '
  '46 series, about three postseasons, and the first draft of this paper said so. The corrected '
  'sample does not make the design slightly weaker than that draft claimed; it moves the answer '
  'from "wait three years" to "this design does not answer the question". These are '
  'order-of-magnitude statements, not planning numbers — they assume SE ∝ 1/√G at fixed cluster '
  'composition — and Section 6.3 explains why they are, if anything, optimistic.')
FIG('fig12_effect_over_mde.png')
CAP('Figure 12 — The identification boundary on one axis: sixteen quantities from four hypotheses, '
    'each plotted as the ratio of its observed effect to its own minimum detectable effect, sorted, '
    'and coloured by whether the wild cluster bootstrap-t detects it at α = 0.05. Of the quantities that do not condition on a single anchor draw, all six at or above 1× are detected and all eight non-detections lie below 1×. The one detection below the line, at 0.83×, is a single-draw row (†); the claim is one-directional and the converse is not asserted. Each row carries the number of clusters a '
    'conventionally powered test of the same effect would require. Data: Table 2. Post-hoc power '
    'on the shifted central-t convention; the G-for-80% column assumes SE ∝ 1/√G at fixed cluster '
    'composition. File: deliverables/paper_v1.3/figures/fig12_effect_over_mde.png.')
FIG('fig13_simulated_power.png')
CAP('Figure 13 — Simulated power of the series-level wild cluster bootstrap-t against the analytic curve behind the MDE. Each replicate keeps the fifteen series, their tick counts and the size of each series’ residual sum, re-signs the residual sums at random and adds a true per-tick effect δ; 10,000 replicates per point, B = 999 per test. At the analytic MDE the simulated power is 78 per cent; under the null the rejection rate is 4.7 per cent. Data: data/w5_v1full/v13_supplement.json (power). File: deliverables/paper_v1.3/figures/fig13_simulated_power.png.')

H('5.6 H2: post-event disequilibrium', 2)
CAP('Table 7 — H2 across thresholds (series level). 9,723 event windows, 9,732 random windows (anchors are matched in count; a window containing no tick is dropped, so the totals differ); '
    'G = 15, G_eff = 14.35; B = 9,999. The primary row is reported across random-anchor redraws '
    '(500 redraws, each carried through the full clustered test, on one common draw set); rows marked † are '
    'one anchor draw under the seed fixed in the analysis code. Sources: '
    'data/w5_v1full/h2_anchor_sensitivity.json, h2_clustered_across_anchors.json, '
    'w8_h234_reimpl.json.')
TBL(['Threshold', 'Density diff', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Effect/MDE', 'Power'],
    [['dynamic p90 (ε = 0.1904, primary), across anchor draws', '+0.005 (sd 0.0023)', 'estimate range [−0.0020, +0.0123]', 'median 0.11; range 0.0002–0.98', '0.59× (median)', '36%'],
     ['dynamic p90, seed draw †', '+0.0047', '[−0.0005, +0.0111]', '0.1476 / 0.1519', '0.52×', '29%'],
     ['fixed 0.05 †', '+0.0108', '[−0.0013, +0.0237]', '0.1138 / 0.1096', '0.57×', '34%'],
     ['fixed 0.10 †', '+0.0134', '[+0.0030, +0.0242]', '0.0294 / 0.0248', '0.83×', '63%']],
    widths=[2300, 1300, 1900, 1900, 1150, 810], size=10)
P('The post-event minus random density difference at the primary threshold is +0.005, averaged '
  'over the random-anchor draw, and the series-level wild cluster bootstrap-t does not reject at the median draw (p = 0.11), though it does in 31 per cent of draws. We find no reliable evidence of elevated disequilibrium following scoring events, and the design is underpowered to detect plausible magnitudes: the effect is 0.59× its minimum detectable effect at the median draw. "No reliable evidence of" is the full strength of the claim; it is not evidence of absence, and with nearly a third of draws rejecting it is not a clean null either.')
P('That sentence needs a qualification this literature does not usually supply, because the '
  'comparison group here is itself a random draw. The post-event half of the statistic is '
  'deterministic — one window per scoring event — but the comparison half is a set of anchors '
  'drawn uniformly within each game, matched in count, and drawn once under a fixed seed. Nothing '
  'downstream records that this is a choice. Holding the sample and the threshold fixed and redrawing the anchors 500 times moves the point estimate over [−0.0020, +0.0123] with a standard deviation of 0.0023, about two-fifths the size of the estimate; on the V2-only record the corresponding range is [−0.0043, +0.0155], and both ranges cross zero. Carrying every redraw through the full clustered test (B = 9,999 each) turns the p-value itself into a distribution: it ranges from 0.0002 to 0.98, with a median of 0.11, and 31 per cent of draws reject at the 5 per cent level. The seed fixed in the analysis code returns +0.0047 and p = 0.148 on this sample, an unremarkable draw that 63 per cent of redraws exceed. On the 77-game sample of the previous draft the same seed returned +0.0096 and p = 0.016, a value exceeded by 1.6 per cent of redraws. The seed did not change: the generator is consumed game by game, so adding eight games dealt every anchor afresh. Either figure reported alone would have been presented as the result, and the two license opposite conclusions.')
P('This is the paper’s own thesis recurring one level down. The resampling unit manufactures '
  'precision the data does not have; the anchor draw manufactures a result the data does not '
  'determine. Both are choices that production code answers by convention. We therefore report the '
  'mean over anchor draws as the point estimate, the spread across draws alongside the clustered '
  'test, and the fraction of draws that reject — and recommend the same for any matched-anchor '
  'design. A single-draw estimate paired with an interval that conditions on that draw is not an '
  'interval for the quantity of interest.')
P('The two fixed thresholds have not had the same treatment and are shown on the seed draw only: '
  '+0.0108 at 0.05 (p = 0.1138 / 0.1096) and +0.0134 at 0.10 (p = 0.0294 / 0.0248, 0.83× its minimum detectable effect on that draw). The second would read as a detection. We do not report it as one: it conditions on a single anchor draw, and at the primary threshold 31 per cent of draws reject and 69 per cent do not.')
P('Two structural notes. H2 is the least damaged hypothesis with respect to the resampling unit: '
  'its unit was already the event window rather than the raw tick, so clustering changes its '
  'interval widths by ×0.8–1.0, against ×41.6 for H1 — the flat-resampling error is not uniformly '
  'fatal, and H2 shows its cost when the unit is nearly right. And the sample correction of Section 3.1 leaves the point estimate essentially unmoved — the corrected and V2-only records differ by −0.0002 in the anchor-draw mean, a small fraction of the spread between two draws — while changing how often it is detected: on the V2-only record the median clustered p across draws was 0.37 and 6 per cent of draws rejected (120 draws, under the earlier draw convention), against 0.11 and 31 per cent here. The collection error did not move H2’s estimate; it did move how close that estimate sits to the boundary.')

H('5.7 H4: the fade-the-move rule', 2)
P('The pre-specified criterion is conjunctive — hit rate above 50 per cent and positive average P/L '
  'per trade — and it fails in all eight specifications (four holding periods × two trigger '
  'definitions; event-triggered set: 9,936 trades, 15 series, G_eff 10.62; threshold-triggered set: 24,810 trades, G_eff 10.26). A trade opens at every tick in the 30 seconds after a scoring event at which the divergence exceeds the threshold, so one event can open several trades and the trade count exceeds the event count. Table 8 and Figure 14 give all eight cells; the pattern is 1 significantly above 0.5, 3 significantly below, 4 indistinguishable, against 1, 4 and 3 on the V2-only record.')
CAP('Table 8 — H4, all eight specifications (series level, B = 9,999). Sources: '
    'data/w5_v1full/h4_backtest_results.json (hit rates), w8_h234_reimpl.json (clustered '
    'intervals, p-values, effect/MDE). Gross = before fees; net = after a 0.5% one-side fee (a constant per-trade subtraction — no modelling choice). Intervals are percentile cluster-bootstrap intervals, shown for their width; verdicts are read from the wild cluster bootstrap-t p-values (Section 4.3), so an interval can exclude 0.5 where the test does not reject.')
TBL(['Trigger / hold', 'Hit rate', 'Series 95% CI', 'wcb-t p (Rad / Webb)', 'Net hit rate',
     'Gross avg-P/L CI', 'Net avg-P/L CI', 'Effect/MDE'],
    [['event / 1 min', '0.5314', '[0.4928, 0.5640]', '0.1674 / 0.1624', '0.4638', '[+0.0021, +0.0081]*', '[−0.0029, +0.0031]', '0.58×'],
     ['event / 5 min', '0.4504', '[0.3995, 0.4949]', '0.0634 / 0.0633', '0.4196', '[−0.0081, +0.0116]', '[−0.0131, +0.0066]', '0.71×'],
     ['event / 10 min', '0.3912', '[0.3113, 0.4490]', '0.0021 / 0.0010', '0.3724', '[−0.0231, +0.0124]', '[−0.0281, +0.0074]', '1.04×'],
     ['event / to next event', '0.5691', '[0.5486, 0.5952]', '0.0002 / 0.0003', '0.4695', '[+0.0025, +0.0084]*', '[−0.0025, +0.0034]', '1.93×'],
     ['diff / 1 min', '0.4781', '[0.4531, 0.4998]', '0.1026 / 0.0989', '0.3804', '[−0.0011, +0.0040]', '[−0.0061, −0.0010]‡', '0.61×'],
     ['diff / 5 min', '0.3895', '[0.3360, 0.4269]', '0.0005 / 0.0003', '0.3547', '[−0.0148, +0.0030]', '[−0.0198, −0.0020]‡', '1.63×'],
     ['diff / 10 min', '0.3609', '[0.2836, 0.4182]', '0.0002 / 0.0001', '0.3360', '[−0.0255, +0.0068]', '[−0.0305, +0.0018]', '1.35×'],
     ['diff / to next event', '0.4857', '[0.4560, 0.5167]', '0.3939 / 0.4054', '0.3814', '[−0.0015, +0.0038]', '[−0.0065, −0.0012]‡', '0.32×']],
    widths=[1300, 800, 1300, 1300, 900, 1400, 1400, 960], size=8)
P('* interval excludes zero on the profit side; ‡ interval lies wholly below zero.', size=9)
P('Five sentences the table licenses. One specification — event-triggered, held to the next scoring '
  'event — has a gross hit rate of 0.5691, significantly above a coin flip (wcb-t t_obs = 5.81, p = 0.0002 Rademacher / 0.0003 Webb), and its null therefore rests on the fee assumption: at 0.5 '
  'per cent one-side the hit rate falls to 0.4695 and the net average-P/L interval includes zero '
  '([−0.0025, +0.0034]); for the fixed holding periods the conclusion does not depend on the fee. '
  'Gross average-P/L intervals exclude zero on the profit side in exactly two specifications and '
  'in none after fees; after fees, three threshold-triggered cells have intervals wholly below '
  'zero. The sign flips with horizon: the only positive-edge specification is the one with the '
  'shortest effective hold (the next NBA scoring event arrives in tens of seconds), while at 5–10 '
  'minutes the hit rate is significantly below 0.5 in three of four cells (p = 0.0002–0.0021) — a pattern in hit rates that should not be read as reversion giving way to momentum. The hit rate is tested against 0.5 because the pre-specified criterion names it, but 0.5 is the fair-game benchmark only for a bet entered at a price of 0.5. The rule fades the market toward the model, and in 86 per cent of event-triggered trades (87 per cent of threshold-triggered ones) that is a bet against the side priced above 0.5, at a mean price of 0.30 for the side backed. A fairly priced bet at that price, held to the end of the game, wins about that share of the time, so hit rates of 0.36–0.45 at 5–10 minutes are what a fair price would show. The efficiency-relevant quantity is average P/L, and in all four of these cells the gross P/L interval includes zero. The two cells whose gross P/L interval lies above zero are the two shortest event-triggered holds, where prices are last fills and bid–ask bounce alone could produce the edge; no horizon survives costs. The four indistinguishable cells are bounded by minimum detectable effects of 3.6–7.0 hit-rate points (Table 2), so this design '
  'cannot exclude a hit-rate edge of roughly five percentage points; the accurate rendering of the '
  'null is "no measurable edge in this design", not "no edge". Finally, an exit-rule audit shows that the to-next-event result is not an artefact of the exit rule: the rule falls back to the game’s final tick for the 3.3 per cent of trades with no usable next-event exit (325 of 9,936), those trades lose heavily (hit rate 0.10), and excluding them raises the gross hit rate from 0.5691 to 0.5850 (0.5639 to 0.5789 on the V2-only record). That subset is a diagnostic — it is not an implementable strategy, because whether a further scoring event will occur is unknown at entry; the implementable comparison remains the full 9,936 trades, whose net interval includes zero. The cell is stable to team composition: it rejects under all sixteen leave-one-team-out drops (wcb-t p ≤ 0.0020; p ≤ 0.0237 on the V2-only record).')
FIG('fig14_h4_hit_rates.png')
CAP('Figure 14 — H4 hit rates, eight specifications, series-clustered intervals. Data: Table 8. '
    'File: deliverables/paper_v1.3/figures/fig14_h4_hit_rates.png.')

H('5.8 H3: reaction speed — the hypothesis the design could test', 2)
P('The market absorbs high-information events about twice as fast as scoring events generally (Figure 15). On definition A, whose reference target is the model’s post-event probability, the median half-life is 37 seconds over all scoring events (n = 4,485) against 16 seconds for high-information events (n = 1,071), a gap of 21 seconds. Definition B, whose target is the market’s own price 300 seconds after the event, gives 42 versus 23 seconds (n = 9,397 and 2,123), a gap of 19. '
  'On the mean-metric disjoint contrast that Table 2 uses, the gap is −18.4 s (SE 4.68) with a '
  'series-level wild cluster bootstrap-t p of 0.0017 (Rademacher) / 0.0014 (Webb); definition B: '
  '−15.3 s (SE 2.50), series p = 0.0006 / 0.0002. Table 9 collects these quantities. This is the same data, the same estimator family, and nearly the same effective cluster count as H1 (13.55 versus 13.59), with the '
  'opposite outcome. Three supporting quantities point the same way: the series-clustered interval on the median gap is [+17.0, +26.5] s for definition A, ×1.4 the width of the flat one (definition B: [+16.0, +21.0] s, ×0.8); the disjoint median contrast, other scoring events minus high-information ones, is +28.0 s and +24.0 s; and dropping each series in turn leaves the definition-A median gap in [+20.0, +23.0] s.')
P('Because reaction speed could be a liquidity artefact — high-information events might simply occur '
  'when the tape is thicker — we ran a timing-and-density confound check (data/w5_v1full/v13_supplement.json; a re-implementation, see Section 7, item 11). The imbalance runs against the confound: high-information events sit slightly earlier in the game (fourth-quarter share 22.9 versus 24.3 per cent of all scoring events), and the median inter-tick gap in the minute after an event is identical (2.0 s). Stratifying by quarter × tercile of post-event tick count, high-information events are faster in 11 of 11 usable cells (definition A) and 12 of 12 (definition B). A regression with quarter dummies, log median inter-tick gap and post-event tick count retains 96.5 per cent (A) and 97.5 per cent (B) of the raw coefficient, with adjusted series-level wcb-t p = 0.0002 / 0.0001 (A) and 0.0002 / 0.0001 (B). These controls are observational: they rule out the two named mechanical channels — event '
  'timing and tape density — not every constructible selection story. Two scope notes: the '
  'high-information flag is 86 per cent three-pointers, so the finding is close to "the market '
  'absorbs three-pointers faster", and subtypes were not reviewed separately; and the accompanying '
  'overshoot measurement (E2) is far less robust than the speed result. Its point estimates are small (medians 0.020 all events, 0.021 high-information), but clustering widens its intervals ×2.1–5.7 across event classes and cluster levels, lifting the clustered upper bound as high as 0.034 (×2.5–5.4 and 0.039 on the V2-only record); this sample lacks the precision to rule out overshoot of order 0.03, and the speed result’s '
  'robustness must not be read as vouching for the overshoot’s.')
FIG('fig15_h3_half_life_ecdf.png')
CAP('Figure 15 — Half-life of the market’s response to scoring events: cumulative distributions for high-information events and for other scoring events, under both reference definitions (A: the model’s post-event probability; B: the market’s price 300 seconds later). Dots mark the medians. Data: data/w5_v1full/v13_h3_events.parquet. File: deliverables/paper_v1.3/figures/fig15_h3_half_life_ecdf.png.')
CAP('Table 9 — H3 summary. Sources: data/w5_v1full/h3_reaction_results.json, w8_h234_reimpl.json; '
    'the rows from the median-gap interval down come from v13_supplement.json (Section 7, item 11). Definition A takes the model’s post-event probability as the reference target, definition B the market’s price 300 seconds after the event (Section 4.3). The re-implemented definition-A '
    'standard error ran 32 per cent above the published one on the V2-only record, so its 1.30× is '
    'conservative.')
TBL(['Quantity', 'Definition A', 'Definition B'],
    [['Median half-life, all scoring / high-info', '37 s (n = 4,485) / 16 s (n = 1,071)',
      '42 s (n = 9,397) / 23 s (n = 2,123)'],
     ['Median gap (all − hi)', '+21 s', '+19 s'],
     ['Mean gap (hi − non-hi), SE', '−18.4 s (4.68)', '−15.3 s (2.50)'],
     ['wcb-t p, series (Rad / Webb)', '0.0017 / 0.0014', '0.0006 / 0.0002'],
     ['Effect/MDE; post-hoc power', '1.30×; 95%', '2.03×; 100%'],
     ['G_eff (series)', '13.55', '14.35'],
     ['Series CI on median gap, ×flat', '[+17.0, +26.5], ×1.4', '[+16.0, +21.0], ×0.8'],
     ['Median gap, disjoint (other − hi)', '+28.0 s', '+24.0 s'],
     ['Leave-one-series-out gap range', '[+20.0, +23.0]', '[+17.0, +19.0]'],
     ['Leave-one-team-out (16 drops)', 'all p ≤ 0.0155', 'all p ≤ 0.0080'],
     ['Confound strata favouring hi', '11 / 11', '12 / 12'],
     ['Coefficient retained under controls', '96.5%', '97.5%']],
    widths=[3200, 3080, 3080], size=10)
RULE()

# ============================== 6 DISCUSSION ==============================
H('6 Discussion', 1)
H('6.1 Clustered inference is a discriminating instrument, and effect/MDE says why', 2)
P('The sharpest internal comparison in the paper is H1 against H3: nearly identical effective '
  'cluster counts (13.59 versus 13.55), the same estimator family, the same sample of games — and '
  'opposite fates. H1’s interval widens ×41.6 and its series-level p is 0.5766; H3’s series-level '
  'p is 0.0017. If clustering were a blunt instrument that dissolves whatever it touches, both '
  'would have dissolved. What predicts the outcome is not the cluster count but the identification '
  'ratio: H3’s effect is 1.30× its minimum detectable effect, H1’s is 0.20×. Detection tracks '
  'effect/MDE — a computable criterion, not a case-by-case judgement — and that is what elevates '
  'Section 5.5 from scepticism to measurement. The sample correction sharpened the comparison: on '
  'the V2-only record the two effective counts were 9.50 and 10.30 and the two p-values 0.12 and '
  '0.0008; restoring the first round brought the counts within 0.04 of each other and pushed the '
  'p-values further apart.')

H('6.2 What the leave-one-team-out diagnostic means, before and after the correction', 2)
P('On the V2-only record the leave-one-team-out diagnostic was fragile: dropping Denver — which '
  'removed Denver–Minnesota, then a single game and the largest negative contributor — flipped the '
  'series-level verdict to rejection, and the first draft of this paper read that as the '
  'instability of an under-identified comparison, in which both "significant" and "null" were '
  'one-perturbation-fragile descriptions. On the corrected sample the verdict moves under none of '
  'the sixteen drops (p between 0.31 and 0.84; Denver and Minnesota now give 0.33 and 0.39). The '
  'fragility was a symptom of the truncated sample: a series represented by one game is a cluster '
  'whose removal can move anything, and Denver–Minnesota is six games now. We withdraw the '
  'earlier reading in its general form and keep the part that survives. The verdict is stable; '
  'the estimate is not. Dropping either Finals team turns the point estimate negative (−0.0019 '
  'without New York, −0.0034 without San Antonio), and dropping Houston, Denver or Minnesota nearly doubles it (+0.0093, +0.0090, +0.0086). At 0.20× its minimum detectable effect, the sign of H1’s estimate depends '
  'on which sixteenth of the league is in the sample, and "under-identified" remains the only '
  'description that holds across all sixteen. H3 and the H4 to-next-event cell reject under every one of the sixteen drops (p ≤ 0.0155 and p ≤ 0.0080 for H3’s two definitions, p ≤ 0.0020 for the H4 cell; Sections 5.7 and 5.8): the quantities above the boundary are stable under exactly the perturbation that moves H1’s sign.')

H('6.3 How large a design would answer the question', 2)
P('Three answers, in increasing usefulness. Scale: 80 per cent power for H1 at the series level '
  'needs on the order of 370 series — some twenty-five postseasons — with roughly 1,320 games at the game level and more than a thousand series for v2; these assume SE ∝ 1/√G at fixed cluster '
  'composition and are order-of-magnitude statements. At that scale the answer is not a longer '
  'sample of the same design. Direction: those figures are optimistic, because series independence '
  'is itself strained — 16 teams contest the 15 series, New York and San Antonio appear in four '
  'each, and the series contributing 113.5 per cent of H1’s net effect is played by exactly the '
  'two most-repeated teams, so "the effect concentrates in one series" and "clusters are not '
  'independent" point at the same observations. Team-level or multi-way clustering would almost '
  'certainly push the effective cluster count below 13.59 and the required design larger still; we '
  'state the direction rather than hide it, since it strengthens the boundary claim. '
  'Alternatives: more promising than stacking postseasons are (a) designs whose unit is the game or '
  'series from the outset, with estimators insensitive to within-cluster correlation; (b) the '
  'regular season, which Section 3.1 shows is recoverable from the chain and would raise the '
  'cluster count from 15 series to more than a thousand games; (c) cross-league or cross-platform '
  'pooling with league × season clusters; and (d) preregistering the effect size of interest and '
  'sizing the sample from the MDE — the practice this paper most hopes readers adopt. A '
  'market-versus-model comparison that reports a confidence interval but no minimum detectable '
  'effect leaves the reader unable to tell whether its null is evidence or arithmetic.')

H('6.4 The horizon flip, and internal consistency', 2)
P('The reaction-speed comparison — the one hypothesis whose primary quantity is adequately powered '
  '— says the market absorbs high-information events faster than other scoring events (Section 5.8); the accuracy, disequilibrium and net-tradability '
  'questions ran underpowered and returned non-detections (H4’s powered price-path cells did detect '
  'below-0.5 hit rates at longer holds). This pattern is consistent with a market that is faster '
  'but holds no accuracy advantage — and equally consistent with one that is faster and holds an '
  'advantage of exactly the observed size; the design cannot distinguish these readings. The data '
  'do not choose between those readings, and neither do we. Within the price path itself, the H4 '
  'horizon flip is the most interpretable descriptive fact: fading a post-event move wins before '
  'fees only when the position is closed at the next scoring event (tens of seconds), and loses significantly at 5–10-minute holds (wcb-t p = 0.0002–0.0021) — a pattern in hit rates, not evidence of reversion or momentum: a bet placed mostly against the favourite is not a fair coin, and the gross P/L intervals of those cells include zero (Section 5.7). The small measured overshoot (medians 0.020–0.021, with clustered upper bounds up to 0.034) is consistent with the H2 null; "consistent with" is the full '
  'strength available.')

H('6.5 External validity, in two unequal halves', 2)
P('The paper’s two halves travel differently. The inference half — the ladder, the boundary, the concentration — is a claim about method: what happens between the tick and the cluster level in any '
  'in-play market-versus-model comparison. For that claim the sample needs to be real, not '
  'representative. The specification half rests on the independent 6,455-game panel: v1’s '
  'fourth-quarter calibration deficit (2.80× the market’s error) and v2’s closing of most of that '
  'gap are documented outside the playoff sample and are untouched by the effective-cluster problem. '
  'What does not travel is any substantive claim about markets beyond high-stakes playoff contexts: '
  'the regular season is deferred rather than collected (Section 3.1), the platform is one, the sport is one. A '
  'natural question is why the calibration check, being free of the small-sample problem, is not the '
  'main result: because it measures calibration against an external base rate, not the '
  'market-versus-model relative accuracy that H1 asks about — a different estimand, which cannot '
  'answer the paper’s question.')

H('6.6 Reporting implications', 2)
P('Six items, each of which this paper needed and the literature does not currently require. (1) '
  'Report the control model’s specification rationale and its known expressive limits — v1’s '
  'docstring, read against Stern [21], is the positive example. (2) Report the resampling '
  'unit, with at least two levels; below roughly 50 nominal clusters, report the Herfindahl '
  'effective count and a wild cluster bootstrap-t. (3) Report the minimum detectable effect and the '
  'effect/MDE ratio with a stated degrees-of-freedom convention — a null without an MDE is not a '
  'result. (4) Report concentration diagnostics (per-cluster contributions, a cumulative curve, '
  'leave-one-cluster-out) rather than a point estimate and interval alone. (5) Report the collection boundary — which contracts, venues or feeds were read, and over what window — because a census built from the trades a collector returns cannot show what the collector did not read. (6) Where a comparison group is drawn at random, report the estimate and the test across draws, not at one seed. And one warning for '
  'practitioners reaching for a "conservative" interval: in the near-symmetric few-cluster regime, '
  'BCa’s corrections are inert where they are harmless and pro-significance where they are not '
  '(z0 = +0.0006 game / +0.0332 series on the V2-only record; −0.0046 / +0.0089 on the corrected sample, where both corrections are negligible); it is not the cautious default it is reputed to be.')
RULE()

# ============================== 7 LIMITATIONS ==============================
H('7 Limitations', 1)
P('Ordered by threat to the conclusions, not by date of discovery.')
PR([('1. The boundary estimate’s own method. ', True, False),
    ('The MDE is analytic — a t-approximation with ν = G − 1 — not a simulation; at G_eff ≈ 13.6 the '
     'wild bootstrap’s true rejection behaviour may deviate in either direction, and the simulation of Figure 13 measures the deviation: at the analytic MDE the test rejects in 78 per cent of replicates rather than 80, and at the observed effect in 7.5 per cent, with a rejection rate of 4.7 per cent under the null. The analytic boundary is therefore slightly optimistic, which strengthens the boundary claim; the simulation is itself conditional on this sample’s fifteen series residuals. Using ν = G_eff − 1 would raise H1’s series MDE from '
     '0.0249 to 0.0251; we report the convention less favourable to our thesis and declare the '
     'difference. On the corrected sample the MDE uses the analytic cluster-robust standard error '
     'where the first draft used the bootstrap one; on the V2-only record the two give 0.0277 and '
     '0.0286, so every effect/MDE ratio in this draft is indicative to about 5 per cent. The '
     'G-needed column assumes SE ∝ 1/√G at fixed cluster composition, so "370 series" is an order-of-magnitude statement, not a plan. Post-hoc power is a monotone transform of the '
     'p-value, reported only as translation, never as evidence.', False, False)])
PR([('2. Series are not independent clusters (read with item 1). ', True, False),
    ('The 15 series are contested by 16 teams; New York and San Antonio appear in four series each, '
     'Cleveland and Oklahoma City in three, four more teams in two. Model errors driven by '
     'team-level misrating — possible by construction, since the model carries an Elo feature — are '
     'correlated across every series a team plays. We did not implement team-level or multi-way '
     'clustering. The leave-one-team-out diagnostic is partial reassurance only: on the corrected '
     'sample H1’s verdict is stable and its sign is not (Section 6.2), while H3 and the H4 to-next-event cell reject under all 16 drops. Full team-level clustering would almost certainly push G_eff below 13.59 and '
     'every MDE upward — a direction that strengthens the boundary claim and weakens nothing else '
     'we assert. Separately and less consequentially, series membership is keyed on unordered team '
     'pairs, assuming no repeated matchup within one postseason (true here, not guaranteed).',
     False, False)])
PR([('3. H3’s confound check is observational, and is a re-implementation. ', True, False),
    ('The timing-and-density controls absorb 2.5–3.5 per cent of the reaction-speed gap, which stays significant at wcb-t p ≤ 0.0002 (3–7 per cent and p = 0.0005–0.0008 in the published V2-only check); the check rules out two named mechanical channels, not every constructible selection story, and it is a re-implementation that does not reproduce the published check’s cell construction (item 11). Two further limits apply to the speed result itself. It is a contrast between two kinds of event inside the market, not a comparison of the market with anything else, and a larger price jump reaches a midpoint sooner, so faster may partly mean bigger. And definition A counts only the events whose price reaches the midpoint within 300 seconds — 46 per cent of scoring events — and discards the rest instead of treating them as censored; definition B, which covers 96 per cent, is the safer of the two. The high-information '
     'flag is 86 per cent three-pointers (2,004 of 2,319), and subtypes were never reviewed '
     'separately, so "high-information event" and "three-pointer" are close to the same variable '
     'here.', False, False)])
PR([('4. The overshoot measurement is not the speed measurement. ', True, False),
    ('Clustering changes the width of the speed intervals by ×0.8–1.4 but widens the overshoot intervals ×2.1–5.7, lifting the overshoot upper bound as high as 0.034. The overshoot '
     'point estimate stays small on the corrected sample (medians 0.020–0.021) and consistent with '
     'the disequilibrium null, but the sample cannot exclude a moderate overshoot, and the speed '
     'result’s robustness must not be read as vouching for it.', False, False)])
PR([('5. The estimand’s weights correlate with game closeness. ', True, False),
    ('Tick counts correlate with game closeness (Spearman −0.621 against final margin) and only '
     'weakly with per-game advantage (Pearson +0.061). Tick weighting is the primary estimand for '
     'the stated reasons (Section 4.3), but it is a research-design decision that moves the point estimate (+0.004995 tick-weighted, +0.003969 game-equal). It does not move the verdict: a flat tick bootstrap of the game-equal estimator still excludes zero, and the game-equal p-values of Section 5.2 (0.5037 for v1, 0.5216 for v2) are game-level tests.', False, False)])
PR([('6. The H2 comparison group is a single random draw. ', True, False),
    ('The matched-anchor construction fixes the number of anchors per game but not their positions, '
     'and the analysis code draws them once under a fixed seed. Across 500 redraws on the same sample and threshold the point estimate ranges over [−0.0020, +0.0123] and the clustered p-value over [0.0002, 0.98], with 31 per cent of draws rejecting at 5 per cent; the single seed in the code returned p = 0.016 on the 77-game sample and p = 0.148 once eight games were added. Section 5.6 therefore reports the mean over '
     'draws, the spread, and the rejection fraction rather than a single realisation. Three '
     'consequences for reading this paper: H2’s primary quantities in Tables 2 and 7 are '
     'draw-averaged and are not comparable line-for-line with single-draw figures elsewhere in this '
     'literature; the two fixed-threshold rows are still single-draw; and the anchor variance is '
     'not propagated into the clustered interval itself, which still conditions on one draw. '
     'Closing that gap requires an interval built over the joint draw-and-cluster distribution, '
     'which we do not compute here. Both the point estimate and the clustered test now come from one common set of draws (nba_scrapers/_h2_clustered_across_anchors.py). A further limit is built into the pre-specified design: the comparison windows are not event-free. A scoring event occurs about every 80 seconds of wall-clock time, so 48 per cent of uniformly drawn anchors fall within 60 seconds after one, which pulls the contrast toward zero; a control restricted to event-free time would be a different test from the one specified in advance.', False, False)])
PR([('7. The counterfactual perturbs one functional form. ', True, False),
    ('v2 adds the raw product term and nothing else, which makes the coefficient on the lead affine '
     'in seconds remaining and finite at the buzzer (0.26645; Table A2), where the closed form of '
     'Section 4.1 makes it proportional to (1 − t)^(−1/2) and unbounded there: the two agree in '
     'direction and differ in shape, and they differ most in the closing seconds. Piecewise, logarithmic and Elo-interacted variants were never estimated; the exploratory ladder of Section 5.4 estimates the closed-form shape itself, which removes the whole measured advantage, and it was not pre-specified. The claim is correspondingly narrow: that term removes 43.5 per cent of the measured advantage — not a statement about what a fully specified control would remove — and '
     'the share itself moved from 29.4 to 43.5 per cent with the sample correction, so it is a '
     'property of this sample as much as of the term. If the '
     'control has further missing terms, the conclusion strengthens. Relatedly, the pre-specified '
     'four-feature specification was never actually estimated: home is identically one in the panel, '
     'its coefficient exactly zero, with home advantage entering through Elo’s +65 — a description '
     'error rather than a model error (predictions reproduce to 2.2 × 10⁻¹⁶), disclosed here and in '
     'Appendix Table A2.', False, False)])
PR([('8. Both null results rest on narrower ground than first recorded. ', True, False),
    ('H4’s conjunctive criterion fails in all eight specifications, but the to-next-event cell beats '
     'a coin flip before fees (0.5691, p = 0.0002) and its null rests on the 0.5 per cent fee '
     'assumption; the clean-exit subset is a diagnostic, not an implementable strategy. H2 is not a clean null either: at the primary threshold 31 per cent of anchor draws reject, and the fixed-0.10 cell rejects on its seed draw (p = 0.0294 / 0.0248) with a percentile interval that excludes zero; we read the wild cluster bootstrap-t across draws on grounds this paper itself establishes, and both fixed-threshold cells condition on one anchor draw (item 6).', False, False)])
PR([('9. The overtime table. ', True, False),
    ('Excluding overtime games conditions on a post-forecast outcome; the with-overtime calibration '
     'table is the primary result and the without-overtime table only a contamination diagnostic. '
     'The ambiguity is not fully removable: 5,557 playoff fourth-quarter ticks — those showing at most 300 seconds in the five games that reached overtime — are undetermined between Q4 and overtime on the clock field alone (4,913 on the V2-only record). The '
     're-implementation identifies overtime games by a fifth period in the play-by-play instead, '
     'and does not reproduce the published direction of the without-overtime errors (Section 4.4).',
     False, False)])
PR([('10. The pipeline may hold undiscovered defects of a known class. ', True, False),
    ('The four defects of Section 3.4, plus a fifth at the analysis layer — a label '
     'join that multiplied 6,089 rows to 6,259 across 86 duplicate-second keys while leaving every '
     'high-information count correct — all reached results without raising an error. The fourth, '
     'the unread exchange contract, also passed every reconciliation check the first draft '
     'reported, because those checks compared outputs with earlier outputs and not the sample with '
     'the schedule. Its repair took two passes (Section 3.1): the first scan window opened three days late and left the eight opening games of the first round, and the first half of a ninth, outside the sample, which is complete only as of this draft — 85 of 85 games, checked against the schedule. A sixth defect surfaced while the sample was being completed: the join of ticks to play-by-play broke ties among events sharing a wallclock second with an unstable sort, so which event counted as the last one depended on which other games were in the table, and adding games changed the joined score on 0.4 per cent of the ticks of games already there. The build now orders such events by sequence number (item 11). One live path still behaves this way: a '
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
     'cent larger), and the calibration levels. The supporting quantities of Sections 4.3, 5.7 and 5.8 — BCa diagnostics, the exit-rule audit, median-gap intervals, leave-one-out refits, overshoot intervals and the confound check — come from nba_scrapers/_v13_supplement.py, written from this paper’s own description because the original scripts were not available. Run on the V2-only record it reproduces the published acceleration, median-gap intervals, disjoint medians, leave-one-series-out bounds, exit-rule hit rates, overtime-ambiguous tick count and test-season slice gains exactly, and the bootstrap-dependent quantities to within Monte-Carlo error. It does not reproduce the confound check: it finds 11 and 12 usable cells where the published check had 9 and 11 (all favouring high-information events either way), retains 91 and 96 per cent of the coefficient against 93 and 97, and returns adjusted p-values near 0.002 against 0.0005–0.0008. The confound figures of Section 5.8 are this re-implementation’s, not a re-run of the published check. The authoritative run remains run_all.py against '
     'data/w5_v1full/inplay_subset.parquet. Ordering same-second events by sequence number (item 10) changes the model probability on 973 of the 229,419 ticks of the previous draft’s 77 games and moves the estimate on those games from +0.005969 to +0.005987; with it, a game’s ticks no longer depend on which other games are in the build. The two parts of the V1 scan went through different public RPC endpoints (Appendix Table A3). Re-scanning 2,000 blocks of the earlier window through the later endpoint returned the same 11,292 NBA fills, row for row. For the V2-only package: the 2026-08-27 figures were produced on Windows '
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
RULE()

# ============================== 8 CONCLUSION ==============================
H('8 Conclusion', 1)
P('On 248,100 in-play ticks from the 2026 NBA playoffs, the market holds a +0.0050 Brier advantage '
  'over a pre-specified win-probability model, and a flat tick-level bootstrap awards that advantage '
  'a confidence interval of [+0.0046, +0.0054]. Clustering at the series level widens the same '
  'interval 41.6-fold and it covers zero — but that is not a refutation, and treating it as one '
  'would repeat the original error in mirror image. The series-level minimum detectable effect is '
  '0.0249; the observed effect is 0.20 of it; post-hoc power is 7 per cent; a conventionally '
  'powered test would need on the order of 370 series, some twenty-five postseasons. "Not '
  'significant after clustering" is, in this design, arithmetic rather than evidence, and the real '
  'cost of flat resampling is not a wrong significance star — it is that the identification '
  'boundary never appears. The two unreported degrees of freedom divide asymmetrically: the '
  'inference level alone decides significance, while specification governs magnitude — one pre-specified interaction term removes 43.5 per cent of the effect, exploratory benchmarks with the closed-form shape remove all of it (Table 6), and both are consistent with its '
  'concentration in two extreme-reversal Finals games, where a time-invariant lead coefficient errs '
  'most. The audit that found the first of those choices found two more inside our own pipeline. '
  'The collector had read one of two exchange contracts, and restoring the first round it had '
  'dropped cut the estimate from +0.0163 to +0.0050 while the tick-level interval went on excluding '
  'zero; the disequilibrium test’s comparison anchors were a single random draw, across which its '
  'clustered p-value runs from 0.0002 to 0.98. And the boundary belongs to the design, not the '
  'method: on the same data, at nearly the same effective cluster count, the market’s faster absorption of high-information events — 1.30 times its own minimum detectable effect — survives series-level '
  'clustering. What such a comparison can answer is set by choices that are rarely reported: the '
  'control’s specification, the resampling unit, what was collected, and the design’s detection '
  'capability. The last is the easiest to omit, and it is the one that determines whether the '
  'others mean anything.')
RULE()

# ============================== REPRODUCIBILITY ==============================
H('Reproducibility statement', 1)
P('This statement has two parts. The sample of this draft is built by nba_scrapers/_pipeline_v1full.py, which runs the unmodified rebuild script (nba_scrapers/_rebuild_v1merged.py) on the two V1 scans (poly_data/_v1_rpc_scan.py) and writes data/w5_v1full/; its statistics come from nba_scrapers/_w8_reimpl.py, _w8_h234.py, _w8_diagnostics.py, _h2_clustered_across_anchors.py and _v12_descriptives.py — re-implementations validated against the published values, not run_all.py (Section 7, item 11). The manuscript is generated as well: deliverables/paper_v1.3/patch_v1_3.py fills the sample-dependent figures and Tables 2, 7, 8 and A1 from those output files, and run on the previous 77-game tree it reproduces the previous draft’s text. No file of the '
  'published V2-only package was modified. The paragraph that follows describes that V2-only '
  'package and is unchanged from the first draft.')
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
CAP('Table A1 — Per-game attribution, all 85 in-play games, ordered by contribution to the '
    '+0.004995 tick-weighted advantage. Source: data/w5_v1full/v12_descriptives.json (per_game), '
    'computed by nba_scrapers/_v12_descriptives.py from data/w5_v1full/inplay_subset.parquet and '
    'playoff_games.parquet; run on the V2-only sample the same script reproduces the published '
    'total (+0.016308) and top-two share (49.62%). Advantage = model Brier − market Brier, so '
    'positive favours the market; contribution = advantage × ticks / 248,100. Matchup is written '
    'home versus away and the final score follows the same order, as stored with each tick.')

A1_ROWS = [
 ('1', '401859967', '2026-06-13', 'SA vs NY', '90-94', '5,147', '0.4476', '0.5760', '+0.1284', '+0.002663'),
 ('2', '401859966', '2026-06-10', 'NY vs SA', '107-106', '5,614', '0.6227', '0.7376', '+0.1149', '+0.002599'),
 ('3', '401869385', '2026-04-26', 'POR vs SA', '93-114', '3,007', '0.2224', '0.3444', '+0.1219', '+0.001478'),
 ('4', '401869188', '2026-04-18', 'DEN vs MIN', '116-105', '2,781', '0.0801', '0.2008', '+0.1206', '+0.001352'),
 ('5', '401871329', '2026-05-11', 'LAL vs OKC', '110-115', '3,756', '0.0648', '0.1478', '+0.0830', '+0.001257'),
 ('6', '401869380', '2026-04-29', 'CLE vs TOR', '125-120', '2,759', '0.1167', '0.2263', '+0.1096', '+0.001219'),
 ('7', '401869412', '2026-05-02', 'BOS vs PHI', '100-109', '3,126', '0.1323', '0.2233', '+0.0910', '+0.001146'),
 ('8', '401869384', '2026-05-03', 'CLE vs TOR', '114-102', '2,818', '0.0890', '0.1783', '+0.0893', '+0.001015'),
 ('9', '401871160', '2026-05-06', 'NY vs PHI', '108-102', '3,020', '0.0789', '0.1398', '+0.0609', '+0.000741'),
 ('10', '401871155', '2026-05-10', 'MIN vs SA', '114-109', '3,856', '0.2328', '0.2802', '+0.0474', '+0.000737'),
 ('11', '401871154', '2026-05-08', 'MIN vs SA', '108-115', '3,357', '0.0696', '0.1222', '+0.0526', '+0.000712'),
 ('12', '401873203', '2026-05-30', 'OKC vs SA', '103-111', '4,287', '0.1471', '0.1820', '+0.0349', '+0.000604'),
 ('13', '401871328', '2026-05-09', 'LAL vs OKC', '108-131', '2,399', '0.0379', '0.0989', '+0.0610', '+0.000589'),
 ('14', '401871327', '2026-05-07', 'OKC vs LAL', '125-107', '3,201', '0.0257', '0.0711', '+0.0454', '+0.000586'),
 ('15', '401873341', '2026-05-19', 'NY vs CLE', '115-104', '3,944', '0.3465', '0.3813', '+0.0349', '+0.000555'),
 ('16', '401873342', '2026-05-21', 'NY vs CLE', '109-93', '3,009', '0.0756', '0.1138', '+0.0382', '+0.000464'),
 ('17', '401871336', '2026-05-11', 'CLE vs DET', '112-103', '3,058', '0.1193', '0.1554', '+0.0361', '+0.000445'),
 ('18', '401869417', '2026-05-01', 'ORL vs DET', '79-93', '2,647', '0.4116', '0.4517', '+0.0401', '+0.000428'),
 ('19', '401871335', '2026-05-09', 'CLE vs DET', '116-109', '2,967', '0.0953', '0.1305', '+0.0352', '+0.000421'),
 ('20', '401869404', '2026-04-24', 'PHI vs BOS', '100-108', '2,364', '0.0529', '0.0950', '+0.0421', '+0.000401'),
 ('21', '401869373', '2026-04-27', 'PHX vs OKC', '122-131', '2,268', '0.0252', '0.0660', '+0.0408', '+0.000373'),
 ('22', '401871337', '2026-05-13', 'DET vs CLE', '113-117', '3,763', '0.4062', '0.4308', '+0.0246', '+0.000373'),
 ('23', '401869407', '2026-04-29', 'LAL vs HOU', '93-99', '3,253', '0.1959', '0.2158', '+0.0199', '+0.000261'),
 ('24', '401869370', '2026-04-25', 'PHX vs OKC', '109-121', '1,987', '0.0331', '0.0657', '+0.0325', '+0.000260'),
 ('25', '401871326', '2026-05-05', 'OKC vs LAL', '108-90', '2,244', '0.0124', '0.0387', '+0.0263', '+0.000238'),
 ('26', '401869187', '2026-04-18', 'CLE vs TOR', '126-113', '2,125', '0.0338', '0.0597', '+0.0259', '+0.000222'),
 ('27', '401869401', '2026-04-27', 'DEN vs MIN', '125-113', '1,917', '0.0174', '0.0453', '+0.0278', '+0.000215'),
 ('28', '401869414', '2026-04-25', 'ORL vs DET', '113-105', '2,984', '0.1325', '0.1485', '+0.0159', '+0.000192'),
 ('29', '401873344', '2026-05-25', 'CLE vs NY', '93-130', '2,513', '0.0458', '0.0633', '+0.0174', '+0.000177'),
 ('30', '401859963', '2026-06-03', 'SA vs NY', '95-105', '4,456', '0.4120', '0.4210', '+0.0090', '+0.000162'),
 ('31', '401859964', '2026-06-05', 'SA vs NY', '104-105', '4,775', '0.2789', '0.2872', '+0.0084', '+0.000161'),
 ('32', '401869415', '2026-04-27', 'ORL vs DET', '94-88', '3,305', '0.2326', '0.2446', '+0.0120', '+0.000160'),
 ('33', '401869194', '2026-04-19', 'SA vs POR', '111-98', '2,003', '0.0081', '0.0267', '+0.0186', '+0.000150'),
 ('34', '401871156', '2026-05-12', 'SA vs MIN', '126-97', '2,600', '0.0160', '0.0289', '+0.0130', '+0.000136'),
 ('35', '401871153', '2026-05-06', 'SA vs MIN', '133-95', '1,821', '0.0221', '0.0374', '+0.0153', '+0.000112'),
 ('36', '401869405', '2026-04-26', 'HOU vs LAL', '115-96', '2,862', '0.0807', '0.0895', '+0.0089', '+0.000102'),
 ('37', '401869418', '2026-05-03', 'DET vs ORL', '116-94', '2,194', '0.0423', '0.0524', '+0.0101', '+0.000090'),
 ('38', '401869368', '2026-04-22', 'OKC vs PHX', '120-107', '1,796', '0.0054', '0.0170', '+0.0115', '+0.000084'),
 ('39', '401859965', '2026-06-08', 'NY vs SA', '111-115', '5,428', '0.1799', '0.1837', '+0.0038', '+0.000083'),
 ('40', '401869369', '2026-04-20', 'CLE vs TOR', '115-105', '1,957', '0.0132', '0.0236', '+0.0104', '+0.000082'),
 ('41', '401869192', '2026-04-19', 'OKC vs PHX', '119-84', '844', '0.0020', '0.0170', '+0.0150', '+0.000051'),
 ('42', '401869416', '2026-04-29', 'DET vs ORL', '116-109', '2,282', '0.0180', '0.0228', '+0.0049', '+0.000045'),
 ('43', '401869411', '2026-04-22', 'DET vs ORL', '98-83', '2,223', '0.0430', '0.0463', '+0.0033', '+0.000029'),
 ('44', '401873198', '2026-05-20', 'OKC vs SA', '122-113', '3,715', '0.0635', '0.0653', '+0.0018', '+0.000027'),
 ('45', '401869189', '2026-04-18', 'NY vs ATL', '113-102', '2,621', '0.0515', '0.0540', '+0.0025', '+0.000027'),
 ('46', '401869191', '2026-04-19', 'BOS vs PHI', '123-91', '1,095', '0.0025', '0.0083', '+0.0058', '+0.000026'),
 ('47', '401871157', '2026-05-15', 'MIN vs SA', '109-139', '2,367', '0.0201', '0.0222', '+0.0021', '+0.000020'),
 ('48', '401869386', '2026-04-28', 'SA vs POR', '114-95', '1,419', '0.0048', '0.0059', '+0.0011', '+0.000006'),
 ('49', '401869387', '2026-04-20', 'NY vs ATL', '106-107', '2,816', '0.6174', '0.6173', '−0.0001', '−0.000001'),
 ('50', '401869392', '2026-04-28', 'NY vs ATL', '126-97', '1,502', '0.0223', '0.0210', '−0.0012', '−0.000007'),
 ('51', '401871333', '2026-05-05', 'DET vs CLE', '111-101', '2,468', '0.0516', '0.0507', '−0.0009', '−0.000009'),
 ('52', '401869406', '2026-04-26', 'PHI vs BOS', '96-128', '2,037', '0.0305', '0.0289', '−0.0016', '−0.000013'),
 ('53', '401869393', '2026-04-30', 'ATL vs NY', '89-140', '1,125', '0.0429', '0.0398', '−0.0031', '−0.000014'),
 ('54', '401871159', '2026-05-04', 'NY vs PHI', '137-98', '1,835', '0.0291', '0.0267', '−0.0024', '−0.000018'),
 ('55', '401869408', '2026-04-28', 'BOS vs PHI', '97-113', '2,319', '0.4980', '0.4938', '−0.0042', '−0.000039'),
 ('56', '401873197', '2026-05-18', 'OKC vs SA', '115-122', '4,760', '0.2442', '0.2408', '−0.0034', '−0.000065'),
 ('57', '401869391', '2026-04-25', 'ATL vs NY', '98-114', '2,183', '0.0552', '0.0471', '−0.0081', '−0.000071'),
 ('58', '401871334', '2026-05-07', 'DET vs CLE', '107-97', '2,979', '0.0785', '0.0719', '−0.0066', '−0.000080'),
 ('59', '401871162', '2026-05-10', 'PHI vs NY', '114-144', '1,590', '0.0283', '0.0130', '−0.0153', '−0.000098'),
 ('60', '401873202', '2026-05-28', 'SA vs OKC', '118-91', '3,062', '0.0609', '0.0526', '−0.0083', '−0.000103'),
 ('61', '401869382', '2026-04-24', 'POR vs SA', '108-120', '3,132', '0.3093', '0.3002', '−0.0091', '−0.000115'),
 ('62', '401869381', '2026-05-01', 'TOR vs CLE', '112-110', '3,062', '0.2044', '0.1940', '−0.0104', '−0.000128'),
 ('63', '401869389', '2026-04-23', 'ATL vs NY', '109-108', '3,196', '0.1147', '0.1047', '−0.0099', '−0.000128'),
 ('64', '401873200', '2026-05-24', 'SA vs OKC', '103-82', '3,267', '0.0564', '0.0445', '−0.0119', '−0.000157'),
 ('65', '401869398', '2026-04-23', 'MIN vs DEN', '113-96', '2,730', '0.0437', '0.0176', '−0.0260', '−0.000287'),
 ('66', '401869409', '2026-05-01', 'HOU vs LAL', '78-98', '2,477', '0.0937', '0.0635', '−0.0301', '−0.000301'),
 ('67', '401869377', '2026-04-26', 'TOR vs CLE', '93-89', '3,095', '0.4140', '0.3857', '−0.0283', '−0.000353'),
 ('68', '401873343', '2026-05-23', 'CLE vs NY', '108-121', '3,241', '0.1175', '0.0902', '−0.0273', '−0.000357'),
 ('69', '401873201', '2026-05-26', 'OKC vs SA', '127-114', '3,891', '0.0806', '0.0574', '−0.0232', '−0.000364'),
 ('70', '401869378', '2026-04-21', 'SA vs POR', '103-106', '3,469', '0.5096', '0.4834', '−0.0262', '−0.000367'),
 ('71', '401873199', '2026-05-22', 'SA vs OKC', '108-123', '4,117', '0.1841', '0.1606', '−0.0235', '−0.000391'),
 ('72', '401869375', '2026-04-23', 'TOR vs CLE', '126-104', '2,427', '0.2319', '0.1813', '−0.0506', '−0.000495'),
 ('73', '401871339', '2026-05-17', 'DET vs CLE', '94-125', '2,688', '0.1123', '0.0644', '−0.0479', '−0.000519'),
 ('74', '401869410', '2026-04-30', 'PHI vs BOS', '106-93', '2,426', '0.1919', '0.1379', '−0.0540', '−0.000528'),
 ('75', '401871161', '2026-05-08', 'PHI vs NY', '94-108', '3,326', '0.1841', '0.1436', '−0.0405', '−0.000543'),
 ('76', '401871338', '2026-05-15', 'CLE vs DET', '94-115', '2,975', '0.1608', '0.1038', '−0.0570', '−0.000683'),
 ('77', '401869395', '2026-04-20', 'DEN vs MIN', '114-119', '3,648', '0.5038', '0.4522', '−0.0516', '−0.000758'),
 ('78', '401871152', '2026-05-04', 'SA vs MIN', '102-104', '3,125', '0.4210', '0.3579', '−0.0631', '−0.000794'),
 ('79', '401869400', '2026-04-24', 'HOU vs LAL', '108-112', '3,721', '0.2203', '0.1654', '−0.0548', '−0.000823'),
 ('80', '401869190', '2026-04-18', 'LAL vs HOU', '107-98', '3,250', '0.1271', '0.0584', '−0.0686', '−0.000899'),
 ('81', '401869396', '2026-04-21', 'BOS vs PHI', '97-111', '2,759', '0.4718', '0.3371', '−0.1346', '−0.001497'),
 ('82', '401869193', '2026-04-19', 'DET vs ORL', '101-112', '3,281', '0.2993', '0.1859', '−0.1133', '−0.001499'),
 ('83', '401869399', '2026-04-25', 'MIN vs DEN', '112-96', '3,255', '0.3422', '0.2187', '−0.1235', '−0.001620'),
 ('84', '401869397', '2026-04-21', 'LAL vs HOU', '101-94', '3,520', '0.2162', '0.0821', '−0.1341', '−0.001903'),
 ('85', '401869402', '2026-04-30', 'MIN vs DEN', '110-98', '3,412', '0.2851', '0.1212', '−0.1638', '−0.002253'),
 ('', '85 games, 15 series', '', '', '', '248,100', '0.1867', '0.1917', '', '+0.004995'),
]
TBL(['#', 'Game ID', 'Date', 'Matchup (home vs away)', 'Final', 'Ticks', 'Market Brier',
     'Model Brier', 'Advantage', 'Contribution'],
    [list(r) for r in A1_ROWS],
    widths=[430, 1100, 1000, 1500, 800, 800, 1000, 950, 900, 880], size=8)

CAP('Table A2 — Original-scale coefficients. Source: data/models/validation_metrics.json, '
    'data/models/validation_metrics_v2_interaction.json. Reported as the specification-reporting '
    'standard §6.6 argues for; home is identically 1 in the panel (Section 4.1). The intercept is on the same original scale (nba_scrapers/_v13_checks.py).')
TBL(['Feature', 'v1', 'v2'],
    [['score_diff', '0.14701339', '0.26645352'],
     ['seconds_remaining', '0.00004603', '0.00004907'],
     ['elo_diff', '0.00392536', '0.00399344'],
     ['home', '0.00000000', '0.00000000'],
     ['intercept', '0.12133461', '0.11282253'],
     ['score_diff × seconds_remaining', '—', '−0.00008725']],
    widths=[3760, 2800, 2800])

CAP('Table A3 — Scans of the V1 exchange contracts (0x4bfb41d5…8982e CTF Exchange and '
    '0xc5d563a3…20f80a NegRisk), public JSON-RPC. Sources: poly_data/data/v1_scan_stats_nba_pre0421.json, v1_scan_stats_overlap.json, v1_scan_stats_probe.json; market counts from data/w5_v1full/v13_scope_counts.json. The first two rows together are the playoff sample; the 18–20 April part was run after the other, through gateway.tenderly.co, and the other two scans through polygon.drpc.org.')
TBL(['Scan', 'Window', 'Blocks', 'V1 fills, platform-wide', 'NBA moneyline fills', 'Coverage'],
    [['Playoff scan, 18–20 April', '2026-04-18 00:00 UTC – 2026-04-20 23:59 UTC',
      '85,675,178–85,804,777', '23,579,698', '239,867',
      '32 markets, incl. the eight first-round openers and two play-in markets'],
     ['Playoff scan, 21–28 April', '2026-04-21 00:00 UTC – 2026-04-29',
      '85,804,778–86,150,378', '55,673,797', '715,540', '48 markets'],
     ['Christmas-Day probe (regular season)', '2025-12-25, 13 hours',
      '80,779,578–80,802,978', '1,417,576', '74,045',
      '5 of 5 games played that day, 10.2K–15.6K fills each']],
    widths=[1900, 1700, 1700, 1400, 1300, 1360], size=9)

doc.save(OUT_DOCX)
print('saved')
