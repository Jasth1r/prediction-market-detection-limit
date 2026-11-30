# -*- coding: utf-8 -*-
"""Derive the v1.2 manuscript build script from the untouched v1.1 one.

  python3 patch_v1_2.py     -> writes build_docx_v1_2.py, runs it, writes the .docx and .txt

Inputs : _source_v1.1_build_docx_merged.py  (byte-identical copy of haifeng/out/build_docx_merged.py)
         v12_text_front.py, v12_text_results.py   (replacement prose)
         ../../data/w5_v1merged/*.json            (numbers for the generated tables)
Every op asserts its anchor matches exactly once, so a silent no-op is impossible.
"""
import json, re, subprocess, sys
from pathlib import Path
from scipy import stats

HERE = Path(__file__).resolve().parent
DATA = HERE.parent.parent / "data/w5_v1merged"
sys.path.insert(0, str(HERE))
import v12_text_front, v12_text_results

src = (HERE / "_source_v1.1_build_docx_merged.py").read_text(encoding="utf-8")
J = lambda n: json.loads((DATA / n).read_text())
R, H, BT, DESC = J("w8_reimpl_results.json"), J("w8_h234_reimpl.json"), J("h4_backtest_results.json"), J("v12_descriptives.json")["v1_merged"]
ANCH, ACROSS = J("h2_anchor_sensitivity.json")["v1_merged"], J("h2_clustered_across_anchors.json")["v1_merged"]

MINUS = "−"
def sg(x, nd):                      # signed, typographic minus
    return ("+" if x >= 0 else MINUS) + f"{abs(x):.{nd}f}"
def power_g(ratio, G):
    nu = G - 1; tc = stats.t.ppf(.975, nu); mult = tc + stats.t.ppf(.8, nu)
    return 1 - stats.t.cdf(tc - ratio * mult, nu), G / ratio ** 2
def pct(x):  return f"{round(100 * x):d}%"
def cnt(x, unit): return f"{round(x):,} {unit}"

# ---------------------------------------------------------------- Table 2
def t2(label, eff, mde, G, p, unit="series", nd=4, suffix="", det=None):
    ratio = abs(eff) / mde; pw, g = power_g(ratio, G)
    return [label, sg(eff, nd) + suffix, f"{mde:.{nd}f}" + suffix, f"{ratio:.2f}×", pct(pw), cnt(g, unit),
            det if det is not None else ("yes" if p < 0.05 else "no")]
m1, m2 = R["merged_v1model"], R["merged_v2model"]
T2 = [t2("H1 v1 advantage (game)", m1["effect"], m1["game"]["MDE80"], 77, m1["game"]["p_rademacher"], "games"),
      t2("H1 v1 advantage", m1["effect"], m1["series"]["MDE80"], 15, m1["series"]["p_rademacher"]),
      t2("v2 advantage", m2["effect"], m2["series"]["MDE80"], 15, m2["series"]["p_rademacher"])]
pw, g = power_g(ACROSS["ratio_median"], 15)
T2.append(["H2 density diff, dynamic p90 (primary; across anchor draws)", "+0.005 (draw mean)", "—",
           f"{ACROSS['ratio_median']:.2f}× (median)", pct(pw), cnt(g, "series"),
           f"no ({round(100 * ACROSS['frac_reject'])}% of draws reject)"])
h = H["h2_fixed_0.05"]; T2.append(t2("H2 density diff, fixed 0.05 †", h["effect"], h["MDE80"], 15, h["p_rad"], det="does not reject †"))
h = H["h2_fixed_0.10"]; T2.append(t2("H2 density diff, fixed 0.10 †", h["effect"], h["MDE80"], 15, h["p_rad"], det="rejects †"))
for k, lab in (("h3_half_life_a_meangap", "H3 mean gap, definition A"), ("h3_half_life_b_meangap", "H3 mean gap, definition B")):
    h = H[k]; T2.append(t2(lab, h["effect"], h["MDE80"], 15, h["p_rad"], nd=1, suffix=" s"))
HOLDS = [("1min", "1 min"), ("5min", "5 min"), ("10min", "10 min"), ("to_next_event", "to-next-event")]
for trig in ("event", "diff"):
    for hk, hl in HOLDS:
        h = H[f"h4_{trig}_{hk}_hit"]; T2.append(t2(f"H4 hit rate, {trig}/{hl}", h["effect"], h["MDE80"], 15, h["p_rad"], nd=3))

# ---------------------------------------------------------------- Table 7
T7 = [[f"dynamic p90 (ε = {BT['eps_dynamic']:.4f}, primary), across anchor draws",
       f"{sg(ANCH['mean'], 3)} (sd {ANCH['sd']:.4f})",
       f"estimate range [{sg(ANCH['min'], 4)}, {sg(ANCH['max'], 4)}]",
       f"median {ACROSS['p_median']:.2f}; range {ACROSS['p_min']:.4f}–{ACROSS['p_max']:.2f}",
       f"{ACROSS['ratio_median']:.2f}× (median)", pct(pw)]]
for k, lab in (("h2_dynamic_p90", "dynamic p90, seed draw †"), ("h2_fixed_0.05", "fixed 0.05 †"), ("h2_fixed_0.10", "fixed 0.10 †")):
    h = H[k]; ratio = abs(h["effect"]) / h["MDE80"]
    T7.append([lab, sg(h["effect"], 4), f"[{sg(h['ci95'][0], 4)}, {sg(h['ci95'][1], 4)}]",
               f"{h['p_rad']:.4f} / {h['p_webb']:.4f}", f"{ratio:.2f}×", pct(power_g(ratio, 15)[0])])

# ---------------------------------------------------------------- Table 9
T9 = []
for trig, key in (("event", "event_triggered_main"), ("diff", "diff_triggered_robustness")):
    for hk, hl in HOLDS:
        b, hh, hn = BT[key][hk], H[f"h4_{trig}_{hk}_hit"], H[f"h4_{trig}_{hk}_net"]
        fee = BT["fee_assumption"]
        glo, ghi = hn["ci95"][0] + fee, hn["ci95"][1] + fee
        mark = lambda lo, hi: "*" if lo > 0 else ("‡" if hi < 0 else "")
        T9.append([f"{trig} / {hl.replace('to-next-event', 'to next event')}", f"{b['hit_rate']:.4f}",
                   f"[{0.5 + hh['ci95'][0]:.4f}, {0.5 + hh['ci95'][1]:.4f}]",
                   f"{hh['p_rad']:.4f} / {hh['p_webb']:.4f}", f"{b['net_of_fee_0.5pct']['hit_rate']:.4f}",
                   f"[{sg(glo, 4)}, {sg(ghi, 4)}]{mark(glo, ghi)}",
                   f"[{sg(hn['ci95'][0], 4)}, {sg(hn['ci95'][1], 4)}]{mark(*hn['ci95'])}",
                   f"{abs(hh['effect']) / hh['MDE80']:.2f}×"])

# ---------------------------------------------------------------- Table A1
A1 = [(str(r["rank"]), r["game_id"], r["date"], f"{r['home'].upper()} vs {r['away'].upper()}", r["final"],
       f"{r['ticks']:,}", f"{r['market_brier']:.4f}", f"{r['model_brier']:.4f}", sg(r["adv"], 4), sg(r["contrib"], 6))
      for r in DESC["per_game"]]
A1.append(("", f"{DESC['games']} games, {DESC['series']} series", "", "", "", f"{DESC['ticks']:,}",
           f"{DESC['market_brier']:.4f}", f"{DESC['model_brier_v1']:.4f}", "", sg(DESC["effect_v1"], 6)))
rows = lambda rs: "[" + ",\n     ".join(repr(list(r) if not isinstance(r, tuple) else r) for r in rs) + "]"
TOKENS = {"@@TABLE2_ROWS@@": rows(T2), "@@TABLE7_ROWS@@": rows(T7), "@@TABLE9_ROWS@@": rows(T9),
          "@@A1_ROWS@@": "[\n " + ",\n ".join(repr(r) for r in A1) + ",\n]"}

# ---------------------------------------------------------------- apply
WRAP = r" (?:'\n +')?"
def apply(s, op):
    kind = op[0]
    if kind == "between":
        _, a, b, new = op
        assert s.count(a) == 1, ("start anchor", a[:60], s.count(a))
        i = s.index(a); j = s.index(b, i)
        assert s.count(b) == 1 or s.count(b, i) >= 1, ("end anchor", b[:60])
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
        hits = re.findall(pat, s)
        assert len(hits) == 1, ("st", old[:70], len(hits))
        return re.sub(pat, lambda _m: new, s)
    raise ValueError(kind)

out = src
ops = v12_text_front.OPS + v12_text_results.OPS
for op in ops:
    out = apply(out, op)
for tok, val in TOKENS.items():
    assert out.count(tok) == 1, tok
    out = out.replace(tok, val)
out = apply(out, ("code", "doc = Document()",
                  "import os\nOUT_DOCX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "
                  "'Zhang_IdentificationBoundary_v1.2_corrected-sample.docx')\ndoc = Document()"))
assert "@@" not in out
(HERE / "build_docx_v1_2.py").write_text(out, encoding="utf-8")
print(f"applied {len(ops)} ops; build script {len(src):,} -> {len(out):,} chars")
subprocess.run([sys.executable, str(HERE / "build_docx_v1_2.py")], check=True)

from docx import Document
d = Document(str(HERE / "Zhang_IdentificationBoundary_v1.2_corrected-sample.docx"))
body = []
for el in d.element.body.iterchildren():           # paragraphs and tables in document order
    if el.tag.endswith("}p"):
        t = "".join(x.text or "" for x in el.iter() if x.tag.endswith("}t"))
        if t.strip(): body.append(t)
    elif el.tag.endswith("}tbl"):
        for tr in el.iter():
            if tr.tag.endswith("}tr"):
                cells = ["".join(x.text or "" for x in tc.iter() if x.tag.endswith("}t")) for tc in tr if tc.tag.endswith("}tc")]
                body.append(" | ".join(cells))
(HERE / "Zhang_IdentificationBoundary_v1.2_corrected-sample.txt").write_text("\n\n".join(body), encoding="utf-8")
print(f"text export: {sum(len(b.split()) for b in body):,} words, {len(d.tables)} tables")
for name, rs in (("Table 2", T2), ("Table 7", T7), ("Table 9", T9)):
    print(f"\n{name}"); [print("  ", " | ".join(r)) for r in rs]
