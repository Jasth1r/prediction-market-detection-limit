# -*- coding: utf-8 -*-
"""Build the v1.6 manuscript (JMIR original-paper structure) and its Multimedia Appendix 1, as .docx and .txt.

  python3 deliverables/paper_v1.6_jmir/build_v16.py [--tree data/w5_v15]

Run nba_scrapers/_v16_extra.py and make_figures_v16.py first. Text is in v16_text.py, numbers and
tables in v16_numbers.py / v16_tables.py (which build on the v1.5 modules); every sample-dependent figure is filled from the result
files, and the asserts in v15_numbers.py guard the qualitative claims. Page layout and the docx
helpers are those of v1.4 (deliverables/paper_v1.4_jmir/build_jmir.py), imported, not copied.
"""
import argparse, importlib.util, json, re, sys
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Mm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("build_jmir_v14", HERE.parent / "paper_v1.4_jmir" / "build_jmir.py")
B = importlib.util.module_from_spec(spec); spec.loader.exec_module(B)             # docx helpers of v1.4
import v16_numbers as VN
import v16_tables as VT
import v16_text as TX

KEY = re.compile(r"⟦(\w+)⟧")
NAME = "Zhang_DetectionLimit_{tag}_{part}"


def new_doc(right):
    doc = Document()
    for st in ("Normal", "Header", "Footer"):
        doc.styles[st].font.name = B.SERIF
        doc.styles[st].element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), B.SERIF)
    s = doc.sections[0]
    s.page_width, s.page_height = Mm(210), Mm(297)
    s.left_margin = s.right_margin = Mm(19); s.top_margin = Mm(24); s.bottom_margin = Mm(22)
    B.header_footer(s, "Manuscript (not peer reviewed)", right, "[unpublished manuscript]")
    return doc


def render(doc, blocks, N, T, figs, lines, cite, tlabel="Table ", flabel="Figure "):
    """Write blocks into doc; returns (tables written, words of running text)."""
    R_ = lambda text: re.sub(r"\{\{([\w, ]+)\}\}", cite, KEY.sub(lambda m: N[m.group(1)], text))
    tnum = words = 0
    for blk in blocks:
        kind = blk[0]
        if kind == "h1":
            p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, before=10, keep=True); B.run(p, blk[1], 14, bold=True, font=B.SANS); lines.append("\n" + blk[1])
        elif kind == "h2":
            p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, before=8, keep=True); B.run(p, blk[1], 12, bold=True, font=B.SANS); lines.append(blk[1])
        elif kind == "p":
            txt = R_(blk[1]); words += len(txt.split()); B.para(doc, txt); lines.append(txt)
        elif kind == "table":
            tnum += 1; cap, hdr, rows, note, widths = T[blk[1]]
            rows = [[R_(str(v)) for v in r] for r in rows]
            p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, before=6, keep=True)
            B.run(p, f"{tlabel}{tnum}. ", 10.5, bold=True); B.run(p, R_(cap), 10.5, bold=True)
            table_body(doc, hdr, rows, R_(note), widths)
            lines += [f"{tlabel}{tnum}. {R_(cap)}", " | ".join(hdr)] + [" | ".join(map(str, r)) for r in rows] + ["Note: " + R_(note)]
        elif kind == "figcap":
            n, key, cap = blk[1], blk[2], R_(blk[3])
            fp = B.para(doc, align=WD_ALIGN_PARAGRAPH.CENTER, after=4, before=8, keep=True)
            fp.add_run().add_picture(str(HERE / "figures" / figs[key]), width=Mm(165))
            p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=4); B.run(p, f"{flabel}{n}. ", 11, bold=True); B.run(p, cap, 11)
            lines.append(f"{flabel}{n}. {cap}")
        elif kind == "abbr":
            for a, b in blk[1]:
                p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=1); B.run(p, a + ": ", 12, bold=True); B.run(p, b, 12); lines.append(f"{a}: {b}")
        else:
            raise ValueError(kind)
    return tnum, words


def table_body(doc, headers, rows, note, widths):
    """The three-rule table of v1.4, without its caption (render writes that, so that captions can carry numbers)."""
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.shared import Pt
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Normal Table"; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    last = len(rows)
    for i, row in enumerate([headers] + rows):
        cells = t.rows[0].cells if i == 0 else t.add_row().cells
        assert len(row) == len(headers), (headers, row)
        for j, val in enumerate(row):
            cl = cells[j]; cl.width = Mm(widths[j] * 25.4); cl.text = ""
            q = cl.paragraphs[0]; q.paragraph_format.space_after = Pt(2); q.paragraph_format.space_before = Pt(2)
            q.alignment = WD_ALIGN_PARAGRAPH.LEFT if j == 0 else WD_ALIGN_PARAGRAPH.CENTER
            B.run(q, str(val), 8.5 if len(headers) > 7 else 9, bold=(i == 0))
            B.cell_borders(cl, top=12 if i == 0 else 0, bottom=6 if i == 0 else (12 if i == last else 0))
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=10, before=3, line=1.0)
    B.run(p, "Note: ", 9, italic=True, bold=True); B.run(p, note, 9, italic=True)


def build(tree, tag):
    N, D = VN.numbers(tree)
    app_ids = [b[1] for b in TX.APPENDIX if b[0] == "table"]
    N.update({f"TS_{k}": str(i) for i, k in enumerate(app_ids, 1)})          # supplementary table numbers, so that cross-references cannot drift
    T = VT.tables(N, D)
    figs = json.loads((HERE / "figures/manifest.json").read_text())["figures"]
    order = []

    def cite(m):
        nums = []
        for k in m.group(1).split(","):
            k = k.strip(); assert k in TX.REFS, k
            if k not in order:
                order.append(k)
            nums.append(order.index(k) + 1)
        nums.sort(); out, i = [], 0
        while i < len(nums):
            j = i
            while j + 1 < len(nums) and nums[j + 1] == nums[j] + 1:
                j += 1
            out.append(f"{nums[i]}-{nums[j]}" if j - i >= 2 else ",".join(map(str, nums[i:j + 1])))
            i = j + 1
        return "[" + ",".join(out) + "]"

    R_ = lambda text: re.sub(r"\{\{([\w, ]+)\}\}", cite, KEY.sub(lambda m: N[m.group(1)], text))

    # ------------------------------------------------------------------ main manuscript
    doc, lines = new_doc(TX.RUNNING), []
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=14, line=1.1); B.run(p, TX.TITLE, 19); B.rule(p, "bottom", 6, B.ACCENT); lines.append(TX.TITLE)
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=6)
    for name, aff, deg in TX.AUTHORS:
        B.run(p, name, 13); B.run(p, aff, 13, sup=True)
    B.rule(p, "bottom", 4, "808080"); lines.append("; ".join(a[0] for a in TX.AUTHORS))
    for i, a in enumerate(TX.AFFILIATIONS, 1):
        p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=1); B.run(p, str(i), 10.5, sup=True); B.run(p, " " + a, 10.5); lines.append(f"{i} {a}")
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=0, before=12); B.run(p, "Corresponding Author:", 11.5, bold=True)
    for ln in TX.CORRESPONDING:
        B.para(doc, ln, 11.5, align=WD_ALIGN_PARAGRAPH.LEFT, after=0)
    lines += ["Corresponding Author:"] + [x for x in TX.CORRESPONDING if x]
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=16); B.run(p, "Abstract", 18, bold=True, italic=True); B.rule(p, "bottom", 12)
    lines.append("Abstract")
    words_abs = 0
    for lab, txt in TX.ABSTRACT:
        txt = R_(txt); words_abs += len(txt.split())
        p = B.para(doc, after=6, line=1.05); B.run(p, lab + ": ", 10.5, bold=True); B.run(p, txt, 10.5); lines.append(f"{lab}: {txt}")
    p = B.para(doc, after=10, line=1.05, before=4); B.run(p, "Keywords: ", 10.5, bold=True); B.run(p, TX.KEYWORDS, 10.5); lines.append("Keywords: " + TX.KEYWORDS)
    B.page_break(doc)
    body = TX.INTRO + TX.METHODS + TX.RESULTS + TX.DISCUSSION + TX.BACK
    assert [b[1] for b in body if b[0] == "table"] == ["sample", "units", "benchmarks", "paired", "estimands", "quantities", "deviations"]      # the text cites Tables 1-7 by number
    assert [b[2] for b in body if b[0] == "figcap"] == ["forest", "per_game", "power", "estimands"]                                          # and Figures 1-4
    tnum, words = render(doc, body, N, T, figs, lines, cite)
    assert tnum == len([b for b in body if b[0] == "table"])
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=4, before=10, keep=True); B.run(p, "References", 14, bold=True, font=B.SANS); lines.append("\nReferences")
    unused = [k for k in TX.REFS if k not in order]
    assert not unused, ("references never cited", unused)
    for i, k in enumerate(order, 1):
        p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=3, line=1.05)
        p.paragraph_format.left_indent = Mm(8); p.paragraph_format.first_line_indent = Mm(-8)
        B.run(p, f"{i}. {TX.REFS[k]}", 11); lines.append(f"{i}. {TX.REFS[k]}")
    finish(doc, lines, NAME.format(tag=tag, part="JMIR-format"))
    assert words_abs <= 450, words_abs
    print(f"main: abstract {words_abs} words, text {words:,} words, {tnum} tables, {len([b for b in body if b[0] == 'figcap'])} figures, {len(order)} references")

    # ------------------------------------------------------------------ Multimedia Appendix 1
    doc, lines = new_doc(TX.RUNNING + " · Multimedia Appendix 1"), []
    p = B.para(doc, align=WD_ALIGN_PARAGRAPH.LEFT, after=10, before=14, line=1.1); B.run(p, "Multimedia Appendix 1", 17); B.rule(p, "bottom", 6, B.ACCENT)
    B.para(doc, "Supplementary tables and figures for: " + TX.TITLE, 11.5, italic=True, align=WD_ALIGN_PARAGRAPH.LEFT)
    lines += ["Multimedia Appendix 1", "Supplementary tables and figures for: " + TX.TITLE]
    no_cite = lambda m: (_ for _ in ()).throw(AssertionError("the appendix carries no citations"))
    tnum, words = render(doc, TX.APPENDIX, N, T, figs, lines, no_cite, tlabel="Table S", flabel="Figure S")
    finish(doc, lines, NAME.format(tag=tag, part="Multimedia-Appendix-1"))
    print(f"appendix: text {words:,} words, {tnum} tables, {len([b for b in TX.APPENDIX if b[0] == 'figcap'])} figures")


def finish(doc, lines, name):
    text = "\n\n".join(lines)
    assert not KEY.findall(text) and "{{" not in text and "@@" not in text, (KEY.findall(text)[:5], re.findall(r"@@\w+@@", text)[:5])
    doc.save(str(HERE / (name + ".docx")))
    (HERE / (name + ".txt")).write_text(text, encoding="utf-8")
    print("wrote", name + ".docx")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v15")
    ap.add_argument("--tag", default="v1.6")
    a = ap.parse_args()
    build(a.tree, a.tag)
