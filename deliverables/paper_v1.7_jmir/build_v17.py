# -*- coding: utf-8 -*-
"""Build the v1.7 manuscript and its Multimedia Appendix 1 (.docx and .txt).

v1.7 is a language-only revision of v1.6: same tree, numbers, tables, and figures; only the prose (v17_text.py)
changed. This script runs the v1.6 builder with the v1.7 text and writes into this folder.

  python3 deliverables/paper_v1.7_jmir/check_v17.py
  python3 deliverables/paper_v1.7_jmir/build_v17.py [--tree data/w5_v15]     # system python3 (python-docx)

`figures` here is a symlink to ../paper_v1.6_jmir/figures (the figures did not change).
"""
import argparse, importlib.util, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V16 = HERE.parent / "paper_v1.6_jmir"
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(V16))
spec = importlib.util.spec_from_file_location("build_v16", V16 / "build_v16.py")
M = importlib.util.module_from_spec(spec); spec.loader.exec_module(M)
import v17_text

M.TX = v17_text          # the v1.6 builder reads text, references, and appendix blocks through TX
M.HERE = HERE            # figures (symlinked) are read from, and outputs written to, this folder

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", default="data/w5_v15")
    ap.add_argument("--tag", default="v1.7")
    a = ap.parse_args()
    M.build(a.tree, a.tag)
