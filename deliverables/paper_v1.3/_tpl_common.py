# -*- coding: utf-8 -*-
"""Shared helpers: load the v1.2 replacement text and find figures in it."""
import re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paper_v1.2")); sys.path.insert(0, str(HERE))
import v12_text_front, v12_text_results
import paper_numbers

WRAP = r" (?:'\n +')?"
NEW_SIDE = {"between": 3, "before": 2, "st": 2}           # index of the manuscript-text side of each op


def ops():
    return [list(o) for o in v12_text_front.OPS + v12_text_results.OPS]


def bounded(lit):
    """Regex for a figure as a whole token, tolerant of the build script's line wrapping."""
    body = WRAP.join(re.escape(w) for w in lit.split(" "))
    return r"(?<![\d.,+−×⟦])" + body + r"(?![\d⟧]|[.,]\d)"
