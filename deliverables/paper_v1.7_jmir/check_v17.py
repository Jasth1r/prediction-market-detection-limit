# -*- coding: utf-8 -*-
"""Guard for the language-only revision: v1.7 must carry exactly the ⟦number⟧ keys and {{citations}} of v1.6,
section by section, with the same block skeleton (headings, tables, figures in the same order).

  python3 deliverables/paper_v1.7_jmir/check_v17.py
"""
import re, sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parent / "paper_v1.6_jmir"))
import v16_text as A
import v17_text as B

KEY, CITE = re.compile(r"⟦(\w+)⟧"), re.compile(r"\{\{([\w, ]+)\}\}")


def texts(blocks):
    out = []
    for b in blocks:
        if b[0] == "p": out.append(b[1])
        elif b[0] == "figcap": out.append(b[3])
    return out


def skeleton(blocks):
    return [b if b[0] in ("h1", "h2", "table", "abbr") else (b[0],) + ((b[1], b[2]) if b[0] == "figcap" else ()) for b in blocks]


bad = 0
for sec in ("ABSTRACT", "INTRO", "METHODS", "RESULTS", "DISCUSSION", "BACK", "APPENDIX"):
    a, b = getattr(A, sec), getattr(B, sec)
    if sec == "ABSTRACT":
        assert [x[0] for x in a] == [x[0] for x in b], "abstract headings differ"
        ta, tb = [x[1] for x in a], [x[1] for x in b]
    else:
        if skeleton(a) != skeleton(b):
            print(f"{sec}: block skeleton differs"); bad += 1
        ta, tb = texts(a), texts(b)
    for name, rx in (("keys", KEY), ("citations", CITE)):
        ca = Counter(m for t in ta for m in rx.findall(t)); cb = Counter(m for t in tb for m in rx.findall(t))
        if ca != cb:
            bad += 1; print(f"{sec} {name}: missing {dict(ca - cb)}  added {dict(cb - ca)}")
    print(f"{sec:<10} ok-so-far  keys={sum(len(KEY.findall(t)) for t in tb):>3}  words v1.6={sum(len(t.split()) for t in ta):>5}  v1.7={sum(len(t.split()) for t in tb):>5}")
for attr in ("TITLE", "AUTHORS", "AFFILIATIONS", "CORRESPONDING", "KEYWORDS", "REFS", "RUNNING"):
    assert getattr(A, attr) == getattr(B, attr), attr
print("FAIL" if bad else "PASS: same keys, citations, and block skeleton as v1.6")
sys.exit(1 if bad else 0)
