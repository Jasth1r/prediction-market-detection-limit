# -*- coding: utf-8 -*-
"""Build the JMIR-format manuscript (v1.4) as .docx and .txt.

  python3 deliverables/paper_v1.4_jmir/build_jmir.py [--tree data/w5_v1full]

Layout follows the manuscript structure of a JMIR original paper: title, authors, affiliations,
corresponding author, structured abstract, keywords, Introduction / Methods / Results /
Discussion, back matter and AMA-style numbered references, with figures in the text. It carries
no publisher branding, identifier or submission statement: this is a manuscript, not a posted
preprint.

Numbers come from the same result files as v1.3: paper_numbers.load + v13_overrides.extra_numbers
(whose asserts guard the qualitative claims) plus the few formatted here. Tables are generated
from the JSON files, never typed.
"""
import argparse, ast, json, re, sys
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Mm, RGBColor

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
V13 = HERE.parent / "paper_v1.3"
sys.path.insert(0, str(V13)); sys.path.insert(0, str(HERE))
import paper_numbers
import v13_overrides as OV
import patch_v1_3 as PV
import jmir_text as TX

KEY = re.compile(r"⟦(\w+)⟧")
SERIF, SANS = "Times New Roman", "Arial"      # the reference manuscript sets body text in Times and headings in Helvetica
ACCENT, ACCENT_DARK, TINT = "000000", "000000", None        # no colour in the document: black text and rules, no shading (author's choice)
rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"


def pval(p):
    """JMIR style: P=.58, P=.006, P<.001 (no leading zero)."""
    if p < 0.001:
        return "P<.001"
    s = f"{p:.3f}" if p < 0.01 else f"{p:.2f}"
    if s in ("0.05", "0.00"):
        s = f"{p:.3f}"
    return "P=" + s[1:]


def numbers(tree):
    N77 = paper_numbers.load(str(ROOT / "data/w5_v1merged"))
    N = paper_numbers.load(str(ROOT / tree))
    N.update(OV.extra_numbers(tree, N, N77))
    J = lambda n: json.loads((ROOT / tree / n).read_text())
    R, L, H, CK, DESC = J("w8_reimpl_results.json"), J("v13_model_ladder.json"), J("w8_h234_reimpl.json"), J("v13_checks.json"), J("v12_descriptives.json")["v1_merged"]
    m1 = R["merged_v1model"]
    rung = {r["key"]: r for r in L["rungs"]}
    words = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen".split())}
    words.update({"twenty-five": "25", "twenty-one": "21"})
    for k in ("ld_n", "ld_n_ingame", "ld_tick_mkt", "long_n", "no_v2_word", "moved_x"):          # JMIR style writes numbers as numerals
        N[k] = words[N[k]]
    pv = lambda x: pval(x)[2:] if x >= 0.001 else "<.001"
    lo = {r["drop"]: r for r in J("w8_diagnostics.json")["v1_merged"]["leave_one_team_out"]["rows"] if r["drop"]}
    S = J("v13_supplement.json"); AC = J("h2_clustered_across_anchors.json")["v1_merged"]
    N.update(p_loto_min=pv(min(r["p_rad"] for r in lo.values())), p_loto_max=pv(max(r["p_rad"] for r in lo.values())),
             p_h3a_loto=pv(S["h3"]["a"]["loto_pmax"]), p_h3b_loto=pv(S["h3"]["b"]["loto_pmax"]),
             p_h2med=pv(AC["p_median"]), p_h2min=pv(AC["p_min"]), p_h2max=pv(AC["p_max"]),
             gpos4=sg(DESC["gross_positive"], 4), gneg4=sg(DESC["gross_negative"], 4))
    assert 35 <= float(N["mde_skill"]) <= 45                                    # "close to two-fifths of the market's entire skill"
    N.update(
        s_lo4=sg(m1["series"]["ci"][0], 4), s_hi4=sg(m1["series"]["ci"][1], 4),
        mbrier4=f"{DESC['market_brier']:.4f}", modbrier4=f"{DESC['model_brier_v1']:.4f}", ge_mean4=sg(DESC["game_equal_v1"]["mean"], 4),
        P_s=pval(m1["series"]["p_rademacher"]), P_g=pval(m1["game"]["p_rademacher"]),
        P_elo=pval(rung["elo"]["p_rad"]), P_pre=pval(rung["premkt"]["p_rad"]),
        P_h3a=pval(H["h3_half_life_a_meangap"]["p_rad"]), P_h3b=pval(H["h3_half_life_b_meangap"]["p_rad"]),
        P_ge=pval(DESC["game_equal_v1"]["p"]), P_sign=pval(DESC["sign_test"]["p"]),
        P_h2seed=pval(H["h2_dynamic_p90"]["p_rad"]), P_h2seed77=pval(float(N["h2_seed77_p"])), P_tn=pval(H["h4_event_to_next_event_hit"]["p_rad"]))
    return N, dict(R=R, L=L, H=H, CK=CK, DESC=DESC, tree=tree)


# ------------------------------------------------------------------------------------------------ tables
def ci_to(s):
    """'[+0.0616, +0.0631]' -> '+0.0616 to +0.0631' (JMIR writes intervals with 'to')."""
    m = re.match(r"\[(.+), (.+)\]", s)
    return f"{m.group(1)} to {m.group(2)}" if m else s


def tables(N, D):
    R, L = D["R"], D["L"]
    T = {}
    T["sample"] = ("Sample description.", ["Item", "Count"], [
        ["Playoff markets with any trade", N["sc_markets"]], ["Trades in those markets", N["sc_trades"]],
        ["Games played and matched (of " + N["espn_n"] + " on the schedule)", N["games"]], ["Playoff series", "15"],
        ["Price ticks", N["mticks"]], ["In-play ticks (analysis sample)", N["ticks"]],
        ["In-play ticks per game: minimum / median / maximum", f"{N['tpg_min']} / {N['tpg_med']} / {N['tpg_max']}"],
        ["Effective clusters: game level / series level", f"{N['geff_g']} / {N['geff_s']}"],
        ["Play-by-play events / scoring events / high-information events", f"{N['pbp']} / {N['scoring']} / {N['hi']}"],
        ["Training games (2020-21 to 2023-24) / test games (2024-25)", f"{N['ld_train_games']} / {N['ld_test_games']}"]],
        "Effective clusters are (Σn)²/Σn² over cluster tick counts; they equal the nominal count when clusters are of equal size.", [3.6, 1.6])
    rows = []
    for lab, m in (("v1", "merged_v1model"), ("v2", "merged_v2model")):
        x = R[m]
        rows.append([f"{lab}: tick", f"{x['ticks']:,}", sg(x["effect"], 4), f"{sg(x['tick']['ci'][0], 4)} to {sg(x['tick']['ci'][1], 4)}", "1.0", "—"])
        for lev in ("game", "series"):
            g = x[lev]
            rows.append([f"{lab}: {lev}", str(g["G"]), sg(x["effect"], 4), f"{sg(g['ci'][0], 4)} to {sg(g['ci'][1], 4)}", f"{g['width_x_tick']:.1f}",
                         f"{pval(g['p_rademacher'])[2:]} / {pval(g['p_webb'])[2:]}"])
    T["ladder3"] = ("Brier score difference (model minus market) for the 2 pre-specified models under 3 units of resampling.",
                    ["Model: unit", "Units", "Difference", "95% CI", "Width vs tick", "P value (Rademacher / Webb)"], rows,
                    "Positive values favor the market. Tick-level intervals are flat bootstrap intervals; game-level and series-level intervals are percentile cluster "
                    "intervals, shown for their width, and P values are from the wild cluster bootstrap-t (9999 replicates).", [1.2, 0.8, 0.9, 1.6, 0.9, 1.5])
    lad = ast.literal_eval(N["ld_rows"])                     # Benchmark, Inputs, test, playoff, diff, tick CI, series CI, p, ratio
    T["benchmarks"] = ("Exploratory comparison of the market with " + N["ld_n"] + " benchmarks under tick-level and series-level inference.",
                       ["Benchmark", "Test-season Brier", "Playoff Brier", "Benchmark minus market", "Tick-level 95% CI", "Series-level 95% CI", "Series P value", "Effect/MDE"],
                       [[r[0].replace("v1 (locked)", "v1 (pre-specified)").replace("v2 (v1 + lead × seconds)", "v2 (pre-specified variant)"), r[2], r[3], r[4], ci_to(r[5]), ci_to(r[6]), ("—" if r[7] == "—" else pval(float(r[7].split(" / ")[0]))[2:]), r[8].replace("×", "")] for r in lad],
                       "Not pre-specified. All fitted benchmarks were trained on the 2020-21 to 2023-24 seasons with the estimator settings of v1; v1 and v2 are the "
                       "pre-specified models, not refits. Test-season and playoff Brier scores are not comparable in level, because the panel is sampled from play-by-play events "
                       "and the playoff sample at trade ticks. Series P values use Rademacher weights. MDE: minimum detectable effect at 80% power. Elo: rating difference; "
                       "t: seconds remaining.", [1.9, 0.7, 0.7, 0.8, 1.25, 1.25, 0.6, 0.6])
    _, (T2, _t7, _t9) = PV.tables(D["tree"], "")
    q = []
    for r in T2:
        if "†" in r[0]:
            continue
        lab = r[0].replace("H2 density diff, dynamic p90 (primary; across anchor draws)", "H2 density difference (median of redraws)")
        det = "Yes" if r[6] == "yes" else "No"
        q.append([lab, r[1].replace(" (draw mean)", ""), r[2], r[3].replace("×", "").replace(" (median)", ""), r[5], det])
    T["quantities"] = ("Pre-specified quantities against their minimum detectable effects (series level unless marked).",
                       ["Quantity", "Estimate", "MDE (80%)", "Estimate/MDE", "Clusters for 80% power", "Detected"], q,
                       "Detected: the series-level wild cluster bootstrap-t rejects at the 5% level. The ratio is the absolute t statistic divided by 3.013, so a ratio of 1 or "
                       "more implies rejection; the column is a scale, not a separate finding. Clusters for 80% power assume the estimate is the true value and that the standard "
                       "error falls with the square root of the number of clusters. H3: seconds; H4: hit rate minus 0.5. MDE: minimum detectable effect.", [2.6, 0.8, 0.8, 0.8, 1.1, 0.7])
    return T


# ------------------------------------------------------------------------------------------------ docx helpers
def run(p, text, size=12, bold=False, italic=False, font=SERIF, sup=False, color=None):
    r = p.add_run(text)
    r.font.name = font; r.font.size = Pt(size); r.bold = bold; r.italic = italic
    r._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    if sup:
        r.font.superscript = True
    if color:
        r.font.color.rgb = RGBColor(*color)
    return r


def para(doc, text="", size=12, bold=False, italic=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=8, before=0, font=SERIF, line=1.15, keep=False):
    p = doc.add_paragraph()
    f = p.paragraph_format
    f.space_after, f.space_before, f.line_spacing, f.keep_with_next = Pt(after), Pt(before), line, keep
    p.alignment = align
    if text:
        run(p, text, size, bold, italic, font)
    return p


def rule(p, where="bottom", sz=8, color=ACCENT):
    pPr = p._p.get_or_add_pPr()
    b = OxmlElement("w:pBdr"); e = OxmlElement(f"w:{where}")
    for k, v in (("val", "single"), ("sz", str(sz)), ("space", "4"), ("color", color)):
        e.set(qn(f"w:{k}"), v)
    b.append(e); pPr.append(b)


def cell_borders(cell, **kw):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for edge in ("top", "left", "bottom", "right"):
        e = OxmlElement(f"w:{edge}")
        sz = kw.get(edge, 0)
        if sz:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:space"), "0"); e.set(qn("w:color"), kw.get("color", ACCENT))
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)
    tcPr.append(b)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill)
    tcPr.append(sh)


def table(doc, n, caption, headers, rows, note, widths):
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, before=6, keep=True)
    run(p, f"Table {n}. ", 10.5, bold=True, color=rgb(ACCENT)); run(p, caption, 10.5, bold=True)
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Normal Table"                                   # no grid: the three rules are drawn cell by cell
    t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    last = len(rows)
    for i, row in enumerate([headers] + rows):
        cells = t.rows[0].cells if i == 0 else t.add_row().cells
        for j, val in enumerate(row):
            c = cells[j]; c.width = Mm(widths[j] * 25.4); c.text = ""
            q = c.paragraphs[0]; q.paragraph_format.space_after = Pt(2); q.paragraph_format.space_before = Pt(2)
            q.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            run(q, str(val), 9, bold=(i == 0))
            if i == 0 and TINT:
                shade(c, TINT)
            cell_borders(c, top=12 if i == 0 else 0, bottom=6 if i == 0 else (12 if i == last else 0))
    p = para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=10, before=3, line=1.0)
    run(p, "Note: ", 9, italic=True, bold=True, color=rgb(ACCENT)); run(p, note, 9, italic=True)


def header_footer(section, left, right, foot):
    section.header.is_linked_to_previous = False
    hp = section.header.paragraphs[0]; hp.text = ""
    from docx.shared import Twips
    for old in (4680, 9360, 4320, 8640):                       # tab stops the built-in Header style may carry
        hp.paragraph_format.tab_stops.add_tab_stop(Twips(old), WD_TAB_ALIGNMENT.CLEAR)
    hp.paragraph_format.tab_stops.add_tab_stop(section.page_width - section.left_margin - section.right_margin, WD_TAB_ALIGNMENT.RIGHT)
    run(hp, f"{left}\t{right}", 10)
    rule(hp, "bottom", 6, ACCENT)
    fp = section.footer.paragraphs[0]; fp.text = ""; fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run(fp, foot, 9)


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ------------------------------------------------------------------------------------------------ build
def build(tree, tag):
    N, D = numbers(tree)
    T = tables(N, D)
    order = []

    def cite(m):
        nums = []
        for k in m.group(1).split(","):
            k = k.strip(); assert k in TX.REFS, k
            if k not in order:
                order.append(k)
            nums.append(order.index(k) + 1)
        nums.sort(); out, i = [], 0
        while i < len(nums):                                  # 3 or more consecutive numbers become a range
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"{nums[i]}-{nums[j]}" if j - i >= 2 else ",".join(map(str, nums[i:j + 1])))
            i = j + 1
        return "[" + ",".join(out) + "]"

    def R_(text):
        text = KEY.sub(lambda m: N[m.group(1)], text)
        return re.sub(r"\{\{([\w, ]+)\}\}", cite, text)

    doc = Document()
    for st in ("Normal", "Header", "Footer"):                     # nothing falls back to the template's default font
        doc.styles[st].font.name = SERIF
        doc.styles[st].element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), SERIF)
    s = doc.sections[0]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin = s.right_margin = Mm(19); s.top_margin = Mm(24); s.bottom_margin = Mm(22)
    header_footer(s, "Manuscript (not peer reviewed)", TX.RUNNING, "[unpublished manuscript]")
    lines = []                                                 # plain-text export

    # ---- title block
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=14, line=1.1); run(p, TX.TITLE, 19, color=rgb(ACCENT_DARK))
    rule(p, "bottom", 6, ACCENT); lines.append(TX.TITLE)
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=6)
    for name, aff, deg in TX.AUTHORS:
        run(p, name, 13); run(p, aff, 13, sup=True)
        if deg:
            run(p, " " + deg, 13)
    rule(p, "bottom", 4, "808080"); lines.append("; ".join(a[0] for a in TX.AUTHORS))
    for i, a in enumerate(TX.AFFILIATIONS, 1):
        p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=1); run(p, str(i), 10.5, sup=True); run(p, " " + a, 10.5); lines.append(f"{i} {a}")
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=0, before=12); run(p, "Corresponding Author:", 11.5, bold=True)
    for ln in TX.CORRESPONDING:
        para(doc, ln, 11.5, align=WD_ALIGN_PARAGRAPH.LEFT, after=0)
    lines += ["Corresponding Author:"] + [x for x in TX.CORRESPONDING if x]
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=16); run(p, "Abstract", 18, bold=True, italic=True, color=rgb(ACCENT_DARK)); rule(p, "bottom", 12)
    lines.append("Abstract")
    words_abs = 0
    for lab, txt in TX.ABSTRACT:
        txt = R_(txt); words_abs += len(txt.split())
        p = para(doc, after=6, line=1.05); run(p, lab + ": ", 10.5, bold=True, color=rgb(ACCENT)); run(p, txt, 10.5); lines.append(f"{lab}: {txt}")
    p = para(doc, after=10, line=1.05, before=4); run(p, "Keywords: ", 10.5, bold=True, color=rgb(ACCENT)); run(p, TX.KEYWORDS, 10.5); lines.append("Keywords: " + TX.KEYWORDS)
    page_break(doc)

    # ---- body (figures are placed in the text, each above its caption)
    man = json.loads((V13 / "figures/manifest.json").read_text())["figures"]
    tnum, words = 0, 0
    for blk in TX.BODY:
        kind = blk[0]
        if kind == "h1":
            p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, before=10, keep=True); run(p, blk[1], 14, bold=True, font=SANS, color=rgb(ACCENT)); lines.append("\n" + blk[1])
        elif kind == "h2":
            p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, before=8, keep=True); run(p, blk[1], 12, bold=True, font=SANS, color=rgb(ACCENT_DARK)); lines.append(blk[1])
        elif kind == "p":
            txt = R_(blk[1]); words += len(txt.split()); para(doc, txt); lines.append(txt)
        elif kind == "table":
            tnum += 1; cap, hdr, rows, note, widths = T[blk[1]]
            table(doc, tnum, cap, hdr, rows, note, widths)
            lines += [f"Table {tnum}. {cap}", " | ".join(hdr)] + [" | ".join(map(str, r)) for r in rows] + ["Note: " + note]
        elif kind == "figcap":
            label, _short = TX.FIGURE_FILES[blk[1]]
            fp = para(doc, align=WD_ALIGN_PARAGRAPH.CENTER, after=4, before=8, keep=True)
            fp.add_run().add_picture(str(V13 / "figures" / man[label]), width=Mm(165))
            p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=4); run(p, f"Figure {blk[1]}. ", 11, bold=True, color=rgb(ACCENT)); run(p, R_(blk[2]), 11)
            lines.append(f"Figure {blk[1]}. {R_(blk[2])}")
        elif kind == "abbr":
            for a, b in blk[1]:
                p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=1); run(p, a + ": ", 12, bold=True); run(p, b, 12); lines.append(f"{a}: {b}")
    assert tnum == len(T)

    # ---- references, numbered in order of first citation
    p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, before=10, keep=True); run(p, "References", 14, bold=True, font=SANS, color=rgb(ACCENT)); lines.append("\nReferences")
    unused = [k for k in TX.REFS if k not in order]
    assert not unused, ("references never cited", unused)
    for i, k in enumerate(order, 1):
        p = para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, line=1.05)
        p.paragraph_format.left_indent = Mm(8); p.paragraph_format.first_line_indent = Mm(-8)
        run(p, f"{i}. {TX.REFS[k]}", 11); lines.append(f"{i}. {TX.REFS[k]}")

    name = f"Zhang_IdentificationBoundary_{tag}_JMIR-format"
    doc.save(str(HERE / (name + ".docx")))
    (HERE / (name + ".txt")).write_text("\n\n".join(lines), encoding="utf-8")
    left = KEY.findall("\n".join(lines))
    assert not left and "{{" not in "\n".join(lines)
    print(f"{name}: abstract {words_abs} words, main text {words:,} words, {tnum} tables, {len(TX.FIGURE_FILES)} figures, {len(order)} references")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1full")
    ap.add_argument("--tag", default="v1.4")
    a = ap.parse_args()
    build(a.tree, a.tag)
