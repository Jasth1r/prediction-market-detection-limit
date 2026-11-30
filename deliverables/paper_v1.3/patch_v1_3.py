# -*- coding: utf-8 -*-
"""Build the manuscript for any sample tree from the v1.1 build script.

  python3 patch_v1_3.py --tree data/w5_v1full  --tag v1.3   (85 games)
  python3 patch_v1_3.py --tree data/w5_v1merged --check     (must reproduce the v1.2 text)

Pipeline: v1.2 replacement prose  ->  figures tied to result keys (v13_templates.py)
          ->  v1.3 text changes (v13_overrides.py)  ->  rendered with paper_numbers.load(tree)
          ->  applied to the untouched v1.1 build script  ->  .docx + .txt
Tables 2, 7, 9 and A1 are generated from the tree's JSON files, never typed.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path
from scipy import stats

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from _tpl_common import ops, NEW_SIDE, WRAP, bounded, paper_numbers
import v13_templates as TPL

ROOT = HERE.parents[1]
SRC = HERE.parent / "paper_v1.2" / "_source_v1.1_build_docx_merged.py"
KEY = re.compile(r"⟦(\w+)⟧")
render = lambda t, N: KEY.sub(lambda m: N[m.group(1)], t)
unwrap = lambda t: re.sub(r"'\n +'", "", t)
MINUS = "−"
sg = lambda x, nd: ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"


def templated_ops(N77, skip=()):
    """v1.2 ops with every sample-dependent figure replaced by ⟦key⟧."""
    O = ops()
    phr = sorted(((render(p, N77), p) for p in TPL.PHRASES), key=lambda x: -len(x[0]))
    bylit = {}
    for k, v in N77.items():
        bylit.setdefault(v, []).append(k)
    auto = sorted(((v, ks[0]) for v, ks in bylit.items()
                   if len(ks) == 1 and len(v) >= 5 and not v.isalpha() and ks[0] not in TPL.AUTO_OFF), key=lambda x: -len(x[0]))
    used = {p: 0 for _, p in phr}
    for i, o in enumerate(O):
        if o[0] not in NEW_SIDE or i in skip:
            continue
        t = o[NEW_SIDE[o[0]]]
        for lit, p in phr:
            pat = WRAP.join(re.escape(w) for w in lit.split(" "))
            t, n = re.subn(pat, lambda _m: p, t)
            used[p] += n
        for lit, k in auto:
            t = re.sub(bounded(lit), lambda _m: f"⟦{k}⟧", t)
        o[NEW_SIDE[o[0]]] = t
    missing = [p for p, n in used.items() if n == 0]
    assert not missing, ("phrases never matched", missing)
    return O


def residual_report(O, N77, skip=()):
    """Figures still typed in the prose that equal some 77-game value: candidates missed."""
    vals = {v for v in N77.values() if re.search(r"\d", v) and len(v) >= 3}
    out = []
    for i, o in enumerate(O):
        if o[0] not in NEW_SIDE or i in skip:
            continue
        t = unwrap(KEY.sub("", o[NEW_SIDE[o[0]]]))
        for v in vals:
            for m in re.finditer(bounded(v), t):
                out.append((v, t[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")))
    return out


# ---------------------------------------------------------------- generated tables
def power_g(ratio, G):
    nu = G - 1; tc = stats.t.ppf(.975, nu); mult = tc + stats.t.ppf(.8, nu)
    return 1 - stats.t.cdf(tc - ratio * mult, nu), G / ratio ** 2


def tables(tree, clustered_draws_note):
    J = lambda n: json.loads((ROOT / tree / n).read_text())
    R, H, BT, DESC = J("w8_reimpl_results.json"), J("w8_h234_reimpl.json"), J("h4_backtest_results.json"), J("v12_descriptives.json")["v1_merged"]
    ANCH, ACROSS = J("h2_anchor_sensitivity.json")["v1_merged"], J("h2_clustered_across_anchors.json")["v1_merged"]
    pct = lambda x: f"{round(100 * x):d}%"
    cnt = lambda x, u: f"{round(x):,} {u}"

    def t2(label, eff, mde, G, p, unit="series", nd=4, suffix="", det=None):
        ratio = abs(eff) / mde; pw, g = power_g(ratio, G)
        return [label, sg(eff, nd) + suffix, f"{mde:.{nd}f}" + suffix, f"{ratio:.2f}×", pct(pw), cnt(g, unit),
                det if det is not None else ("yes" if p < 0.05 else "no")]
    m1, m2 = R["merged_v1model"], R["merged_v2model"]
    T2 = [t2("H1 v1 advantage (game)", m1["effect"], m1["game"]["MDE80"], m1["game"]["G"], m1["game"]["p_rademacher"], "games"),
          t2("H1 v1 advantage", m1["effect"], m1["series"]["MDE80"], 15, m1["series"]["p_rademacher"]),
          t2("v2 advantage", m2["effect"], m2["series"]["MDE80"], 15, m2["series"]["p_rademacher"])]
    pw, g = power_g(ACROSS["ratio_median"], 15)
    T2.append(["H2 density diff, dynamic p90 (primary; across anchor draws)", f"{sg(ANCH['mean'], 3)} (draw mean)", "—",
               f"{ACROSS['ratio_median']:.2f}× (median)", pct(pw), cnt(g, "series"),
               f"no ({round(100 * ACROSS['frac_reject'])}% of draws reject)"])
    for k, lab in (("h2_fixed_0.05", "H2 density diff, fixed 0.05 †"), ("h2_fixed_0.10", "H2 density diff, fixed 0.10 †")):
        h = H[k]; T2.append(t2(lab, h["effect"], h["MDE80"], 15, h["p_rad"], det="rejects †" if h["p_rad"] < 0.05 else "does not reject †"))
    for k, lab in (("h3_half_life_a_meangap", "H3 mean gap, definition A"), ("h3_half_life_b_meangap", "H3 mean gap, definition B")):
        h = H[k]; T2.append(t2(lab, h["effect"], h["MDE80"], 15, h["p_rad"], nd=1, suffix=" s"))
    HOLDS = [("1min", "1 min"), ("5min", "5 min"), ("10min", "10 min"), ("to_next_event", "to-next-event")]
    for trig in ("event", "diff"):
        for hk, hl in HOLDS:
            h = H[f"h4_{trig}_{hk}_hit"]; T2.append(t2(f"H4 hit rate, {trig}/{hl}", h["effect"], h["MDE80"], 15, h["p_rad"], nd=3))

    T7 = [[f"dynamic p90 (ε = {BT['eps_dynamic']:.4f}, primary), across anchor draws",
           f"{sg(ANCH['mean'], 3)} (sd {ANCH['sd']:.4f})", f"estimate range [{sg(ANCH['min'], 4)}, {sg(ANCH['max'], 4)}]",
           f"median {ACROSS['p_median']:.2f}; range {ACROSS['p_min']:.4f}–{ACROSS['p_max']:.2f}",
           f"{ACROSS['ratio_median']:.2f}× (median)", pct(pw)]]
    for k, lab in (("h2_dynamic_p90", "dynamic p90, seed draw †"), ("h2_fixed_0.05", "fixed 0.05 †"), ("h2_fixed_0.10", "fixed 0.10 †")):
        h = H[k]; ratio = abs(h["effect"]) / h["MDE80"]
        T7.append([lab, sg(h["effect"], 4), f"[{sg(h['ci95'][0], 4)}, {sg(h['ci95'][1], 4)}]",
                   f"{h['p_rad']:.4f} / {h['p_webb']:.4f}", f"{ratio:.2f}×", pct(power_g(ratio, 15)[0])])

    T9 = []
    for trig, key in (("event", "event_triggered_main"), ("diff", "diff_triggered_robustness")):
        for hk, hl in HOLDS:
            b, hh, hn, fee = BT[key][hk], H[f"h4_{trig}_{hk}_hit"], H[f"h4_{trig}_{hk}_net"], BT["fee_assumption"]
            glo, ghi = hn["ci95"][0] + fee, hn["ci95"][1] + fee
            mark = lambda lo, hi: "*" if lo > 0 else ("‡" if hi < 0 else "")
            T9.append([f"{trig} / {hl.replace('to-next-event', 'to next event')}", f"{b['hit_rate']:.4f}",
                       f"[{0.5 + hh['ci95'][0]:.4f}, {0.5 + hh['ci95'][1]:.4f}]", f"{hh['p_rad']:.4f} / {hh['p_webb']:.4f}",
                       f"{b['net_of_fee_0.5pct']['hit_rate']:.4f}", f"[{sg(glo, 4)}, {sg(ghi, 4)}]{mark(glo, ghi)}",
                       f"[{sg(hn['ci95'][0], 4)}, {sg(hn['ci95'][1], 4)}]{mark(*hn['ci95'])}", f"{abs(hh['effect']) / hh['MDE80']:.2f}×"])

    A1 = [(str(r["rank"]), r["game_id"], r["date"], f"{r['home'].upper()} vs {r['away'].upper()}", r["final"], f"{r['ticks']:,}",
           f"{r['market_brier']:.4f}", f"{r['model_brier']:.4f}", sg(r["adv"], 4), sg(r["contrib"], 6)) for r in DESC["per_game"]]
    A1.append(("", f"{DESC['games']} games, {DESC['series']} series", "", "", "", f"{DESC['ticks']:,}",
               f"{DESC['market_brier']:.4f}", f"{DESC['model_brier_v1']:.4f}", "", sg(DESC["effect_v1"], 6)))
    rows = lambda rs: "[" + ",\n     ".join(repr(list(r)) for r in rs) + "]"
    return ({"@@TABLE2_ROWS@@": rows(T2), "@@TABLE7_ROWS@@": rows(T7), "@@TABLE9_ROWS@@": rows(T9),
             "@@A1_ROWS@@": "[\n " + ",\n ".join(repr(r) for r in A1) + ",\n]"}, (T2, T7, T9))


# ---------------------------------------------------------------- apply to the v1.1 build script
def apply(s, op):
    kind = op[0]
    if kind == "between":
        _, a, b, new = op
        assert s.count(a) == 1, ("start anchor", a[:60], s.count(a))
        i = s.index(a); j = s.index(b, i)
        return s[:i] + new + s[j:]
    if kind == "before":
        _, a, new = op
        assert s.count(a) == 1, ("anchor", a[:60], s.count(a))
        return s.replace(a, new + a)
    if kind == "code":
        _, old, new = op
        assert s.count(old) == 1, ("code", old[:60], s.count(old))
        return s.replace(old, new)
    if kind == "st":
        _, old, new = op
        assert "'" not in new, ("straight apostrophe in manuscript text", new[:60])
        pat = WRAP.join(re.escape(w) for w in old.split(" "))
        assert len(re.findall(pat, s)) == 1, ("st", old[:70], len(re.findall(pat, s)))
        return re.sub(pat, lambda _m: new, s)
    raise ValueError(kind)


# ---------------------------------------------------------------- figures
OLD_FIG_FILES = {   # file named in the v1.1/v1.2 caption -> figure number
    "figures/f1_fig01_central_forest.png": "01", "reports/research/assets/h1_interaction_explainer.png": "02",
    "figures/f4_fig02b_effective_slope.png": "02b", "figures/f2_fig03_ci_width_ladder.png": "03",
    "reports/research/assets/h1_per_game_advantage_sorted.png": "04", "reports/research/assets/h1_cumulative_contribution.png": "05",
    "figures/f6_fig06_murphy_by_bins.png": "06", "figures/f3_fig08_v2_time_ladder.png": "08",
    "reports/research/assets/h1_finals_g4g5_timeline.png": "09", "reports/research/assets/h1_equal_weight_comparison.png": "10",
    "figures/f5_fig12_h4_hitrate_forest.png": "12", "figures/f8_fig13_effect_mde_separation.png": "13"}
FIG_HELPER = '''def FIG(name, width=6.3):
    """A figure drawn by make_figures.py, centred, kept with the caption that follows it."""
    doc.add_picture(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figures', name), width=Inches(width))
    p = doc.paragraphs[-1]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_before = Pt(8)
    return p

'''


def place_figures(out):
    """Put each picture from figures/manifest.json above its caption and name the new file in the caption."""
    man = json.loads((HERE / "figures/manifest.json").read_text())["figures"]
    for old, num in OLD_FIG_FILES.items():
        assert out.count(old) == 1, (old, out.count(old))
        out = out.replace(old, "deliverables/paper_v1.3/figures/" + man[num])
    out = out.replace(" (right panel only)", "")
    for num, name in man.items():
        out = out.replace(f"@@FIG{num}@@", "deliverables/paper_v1.3/figures/" + name)
        label = num.lstrip("0")
        key = f"CAP('Figure {label} — "
        assert out.count(key) == 1, (key, out.count(key))
        out = out.replace(key, f"FIG({name!r})\n" + key)
    out = apply(out, ("code", "def CAP(text):", FIG_HELPER + "def CAP(text):"))
    # the pictures are in the document now, so a caption no longer needs to say which file holds them
    doc_line = '    """Table / figure caption."""\n'
    out = apply(out, ("code", doc_line, doc_line + "    import re as _re\n    text = _re.sub(r' File: \\S+\\.png\\.', '', text)\n"))
    return renumber_figures(out)


def renumber_figures(out):
    """Number the figures in the order their captions appear. The prose is written with the v1.1 labels
    (1, 2, 2b, 3 ... 14), whose captions do not appear in that order; every reference is rewritten here."""
    number = json.loads((HERE / "figures/manifest.json").read_text())["number"]
    key = lambda lab: lab.zfill(2) if lab.isdigit() else lab.zfill(3)
    caps = re.findall(r"CAP\('Figure (\d+b?) — ", out)
    assert [number[key(c)] for c in caps] == list(range(1, len(number) + 1)), ("captions are not in ORDER", caps)
    assert not re.search(r"Figures?'\n", out) and not re.search(r"Figures? '\n", out)      # no reference split by a line wrap
    rng = f"Figures 1–{max(int(c) for c in caps if c.isdigit())}"
    assert out.count(rng) == 1, rng
    out = out.replace(rng, "Figures 1–%d" % len(number))
    plural = [m for m in re.findall(r"Figures [^1]", out)]
    assert not plural, plural
    out, n = re.subn(r"Figure (\d+b?)\b", lambda m: "Figure %d" % number[key(m.group(1))], out)
    assert re.findall(r"CAP\('Figure (\d+) — ", out) == [str(i) for i in range(1, len(number) + 1)]
    cited = {int(x) for x in re.findall(r"(?<!CAP\(')Figure (\d+)\b", out)}
    assert cited == set(range(1, len(number) + 1)), ("figures never cited in the text", sorted(set(range(1, len(number) + 1)) - cited))
    print(f"renumbered {n} figure references:", ", ".join(f"{c}→{number[key(c)]}" for c in caps))
    return out


STYLE_HELPER = '''HEAD_FONT, ACCENT, ACCENT_DARK = 'Arial', (0, 0, 0), (0, 0, 0)      # headings in black: no colour in the document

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

'''


def restyle(out):
    """Fonts as in the JMIR-format version: Times for text, Arial for headings. No colour."""
    out = apply(out, ("code", "def H(text, lvl):\n    p = doc.add_heading(text, level=lvl)\n    for r in p.runs:\n        _fix(r, BODY, bold=True)\n    return p\n",
                      STYLE_HELPER + "def H(text, lvl):\n    p = doc.add_heading(text, level=lvl)\n    for r in p.runs:\n        _fix(r, BODY, bold=True)\n"
                      "        _head(r, 13 if lvl == 1 else 11.5, ACCENT if lvl == 1 else ACCENT_DARK)\n    return p\n"))
    out = apply(out, ("code", "        _fix(hdr[j].paragraphs[0].add_run(str(htxt)), size, bold=True)\n",
                      "        _fix(hdr[j].paragraphs[0].add_run(str(htxt)), size, bold=True)\n"))
    out = apply(out, ("code", "    _fix(p.add_run(text), 14, bold=True)\n    return p\n",
                      "    _fix(p.add_run(text), 15, bold=True)\n    return p\n"))
    return out


def terminology(out):
    """The model specification and the four hypotheses were fixed in the project's own source before any
    result existed, but nothing was lodged with a registry, so the paper says "pre-specified". The prose
    modules still say "preregistered"; it is changed here, once, for every layer. The one use that is left
    alone recommends preregistering to other researchers, where the word means what it says."""
    out, n = re.subn(r"\bpreregistered\b", "pre-specified", out)
    out, m = re.subn(r"\bPreregistered\b", "Pre-specified", out)
    left = re.findall(r"\w*[Rr]egist\w*", out)
    assert left == ["preregistering"], left
    print(f"terminology: preregistered -> pre-specified ({n + m} places)")
    return out


def renumber_tables(out):
    """Number the main-text tables in the order their captions appear (the v1.1 labels skip 5 and put 9
    before 8). The prose keeps the v1.1 labels; every reference, single or in a list, is rewritten here."""
    caps = re.findall(r"CAP\('Table (\w+) — ", out)
    main, app = [c for c in caps if c.isdigit()], [c for c in caps if not c.isdigit()]
    assert caps == main + app and app == sorted(app), caps
    number = {c: str(i + 1) for i, c in enumerate(main)}
    item = r"(?:A\d+|\d+)"
    sep = "(?:," + WRAP + "|" + WRAP + "and" + WRAP + "|–)"
    pat = re.compile("Tables?" + WRAP + item + "(?:" + sep + item + ")*")
    seen = []

    def one(m):
        new = re.sub(r"(?<![A\d])\d+\b", lambda x: number[x.group(0)], m.group(0))
        seen.append((unwrap(m.group(0)), unwrap(new)))
        return new
    out = pat.sub(one, out)
    assert re.findall(r"CAP\('Table (\d+) — ", out) == [str(i) for i in range(1, len(main) + 1)]
    cited = set()
    for m in pat.finditer(out):
        if out[max(0, m.start() - 5):m.start()] != "CAP('":
            cited |= set(re.findall(r"A\d+|\d+", unwrap(m.group(0))))
    want = {str(i) for i in range(1, len(main) + 1)} | set(app)
    assert cited == want, ("tables never cited in the text", sorted(want - cited))
    changed = sorted({f"{a} → {b}" for a, b in seen if a != b})
    print(f"renumbered tables ({len(seen)} references; {', '.join(f'{c}→{number[c]}' for c in main if c != number[c])}):", "; ".join(changed))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v1full")
    ap.add_argument("--tag", default="v1.3")
    ap.add_argument("--check", action="store_true", help="template the v1.2 text, verify it round-trips on the 77-game tree, list residual figures; build nothing")
    a = ap.parse_args()

    N77 = paper_numbers.load("data/w5_v1merged")
    plain = ops()
    if a.check:
        O = templated_ops(N77)
        bad = [i for i, (o, p) in enumerate(zip(O, plain)) if o[0] in NEW_SIDE
               and unwrap(render(o[NEW_SIDE[o[0]]], N77)) != unwrap(p[NEW_SIDE[p[0]]])]
        nkeys = sum(len(KEY.findall(o[NEW_SIDE[o[0]]])) for o in O if o[0] in NEW_SIDE)
        print(f"templated {nkeys} figures across {len(O)} ops; round-trip on the 77-game tree: {'OK' if not bad else 'MISMATCH in ops ' + str(bad)}")
        res = residual_report(O, N77)
        print(f"{len(res)} residual figures equal to a 77-game value:")
        for v, ctx in res:
            print(f"  [{v}] …{ctx}…")
        sys.exit(1 if bad else 0)

    import v13_overrides as OV
    N = paper_numbers.load(a.tree)
    N.update(OV.extra_numbers(a.tree, N, N77))
    O = templated_ops(N77, skip=OV.replaced_ops(plain))
    O = OV.apply(O, plain)
    out = SRC.read_text(encoding="utf-8")
    for o in O:
        if o[0] in NEW_SIDE:
            o[NEW_SIDE[o[0]]] = render(o[NEW_SIDE[o[0]]], N)
            left = KEY.findall(o[NEW_SIDE[o[0]]])
            assert not left, ("unrendered keys", left)
        out = apply(out, tuple(o))
    TOK, (T2, T7, T9) = tables(a.tree, "")
    for tok, val in TOK.items():
        assert out.count(tok) == 1, tok
        out = out.replace(tok, val)
    name = f"Zhang_IdentificationBoundary_{a.tag}_{OV.SLUG}"
    out = apply(out, ("code", "doc = Document()",
                      "import os\nOUT_DOCX = os.path.join(os.path.dirname(os.path.abspath(__file__)), %r)\ndoc = Document()" % (name + ".docx")))
    out = restyle(terminology(renumber_tables(place_figures(out))))
    assert "@@" not in out and "⟦" not in out
    build = HERE / f"build_docx_{a.tag.replace('.', '_')}.py"
    build.write_text(out, encoding="utf-8")
    subprocess.run([sys.executable, str(build)], check=True)

    from docx import Document
    d = Document(str(HERE / (name + ".docx")))
    body = []
    for el in d.element.body.iterchildren():
        if el.tag.endswith("}p"):
            t = "".join(x.text or "" for x in el.iter() if x.tag.endswith("}t"))
            if t.strip(): body.append(t)
        elif el.tag.endswith("}tbl"):
            for tr in el.iter():
                if tr.tag.endswith("}tr"):
                    body.append(" | ".join("".join(x.text or "" for x in tc.iter() if x.tag.endswith("}t")) for tc in tr if tc.tag.endswith("}tc")))
    (HERE / (name + ".txt")).write_text("\n\n".join(body), encoding="utf-8")
    print(f"{name}: {sum(len(b.split()) for b in body):,} words, {len(d.tables)} tables, {len(d.inline_shapes)} figures")
    for nm, rs in (("Table 2", T2), ("Table 7", T7), ("Table 9", T9)):
        print(f"\n{nm}"); [print("  ", " | ".join(r)) for r in rs]
