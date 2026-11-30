# -*- coding: utf-8 -*-
"""Build the v1.8 manuscript and its Multimedia Appendix 1 (.docx and .txt).

v1.8 = the v1.7 text (language revision of v1.6) with the content changes that follow from four analyses made after v1.7:
nba_scrapers/_r3_h2_time.py, _r3_weighting.py, _r3_team.py and _r3_h4.py (results in data/w5_v15/r3_*.json). This script runs
the v1.6 builder with the v1.8 text, numbers and tables and writes into this folder.

  python3 deliverables/paper_v1.8_jmir/build_v18.py [--tree data/w5_v15]     # system python3 (python-docx)

`figures` here is a symlink to ../paper_v1.6_jmir/figures (the figures did not change).
"""
import argparse, importlib.util, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V16 = HERE.parent / "paper_v1.6_jmir"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(V16))
spec = importlib.util.spec_from_file_location("build_v16", V16 / "build_v16.py")
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
import v18_numbers, v18_tables, v18_text

M.VN, M.VT, M.TX = v18_numbers, v18_tables, v18_text     # the v1.6 builder reads numbers, tables and text through these names
M.HERE = HERE                                             # figures (symlinked) are read from, and outputs written to, this folder

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v15")
    ap.add_argument("--tag", default="v1.8")
    a = ap.parse_args()
    M.build(a.tree, a.tag)
