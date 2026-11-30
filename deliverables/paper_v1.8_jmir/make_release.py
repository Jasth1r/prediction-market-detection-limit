# -*- coding: utf-8 -*-
"""Assemble the public release of v1.8: the paper, the code, and the result files.

  python3 deliverables/paper_v1.8_jmir/make_release.py --out /path/outside/this/repository [--data /path/to/data]

The release folder mirrors this repository's layout, so the paths named in the scripts and in the paper stay valid:
  README.md (from release_README.md), THIRD_PARTY_NOTICES.md, MANIFEST.txt
  paper/                                     the v1.8 manuscript and Multimedia Appendix 1 (PDF and docx)
  nba_scrapers/, compute_elo*.py             collection and analysis scripts
  deliverables/paper_v1.2 ... paper_v1.8_jmir/   the scripts that write the manuscript (*.py) and the figures
  data/                                      result files (*.json) that the manuscript scripts read

Left out on purpose:
  raw and tick-level data (*.parquet, *.csv, *.pkl); internal records (reports/, 01_requirements.md, the revision notes);
  the manuscripts of v1.2 to v1.7 as documents; every script that imports poly_data (GPL-3.0, see THIRD_PARTY_NOTICES.md).
The v1.8 chain imports text and number modules of every version back to v1.2, so the *.py of all 7 paper folders are needed.
The PDFs are exported by hand from the docx with Word. Export them again before a release if the docx changed.

The script stops if a file to be released imports poly_data unexpectedly or holds a secret-looking word. It uploads nothing.
"""
import argparse, hashlib, os, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PAPERS = ("paper_v1.2", "paper_v1.3", "paper_v1.4_jmir", "paper_v1.5_jmir", "paper_v1.6_jmir", "paper_v1.7_jmir", "paper_v1.8_jmir")
TREES = ("w5_v15", "w5_v15_clamp", "w5_v15_lag5", "w5_v15_stern2")                 # every *.json of the clock-corrected trees
OTHER_RESULTS = (                                                                  # result files of earlier trees that the number layers read
    "models/validation_metrics.json", "models/validation_metrics_v2_interaction.json",
    "w5_v1full/v12_descriptives.json", "w5_v1full/v13_endpoint_crosscheck.json", "w5_v1full/v13_model_ladder.json",
    "w5_v1full/v13_scope_counts.json", "w5_v1full/v13_supplement_v2only_gate.json", "w5_v1full/w8_reimpl_results.json",
    "w5_v1merged/w8_h234_ORIGINAL_SAMPLE_validation.json", "w5_v1merged/w8_h234_reimpl.json", "w5_v1merged/w8_reimpl_results.json")
PAPER_FILES = tuple(f"Zhang_DetectionLimit_v1.8_{part}.{ext}" for part in ("JMIR-format", "Multimedia-Appendix-1") for ext in ("pdf", "docx"))
IMPORTS_POLY_DATA = re.compile(r"^\s*(?:from|import)\s+(?:update_utils|poly_utils)\b", re.M)
LEFT_OUT = {"_rebuild_v1merged.py"}                                                # the only tracked script that imports poly_data
SECRET = re.compile(r"(?i)api[_-]?key|secret|passw(?:or)?d|bearer\s|hypersync_api|access[_-]?token|private[_-]?key")
TEXT = {".py", ".md", ".json", ".txt"}
GITIGNORE = "__pycache__/\n*.pyc\n.DS_Store\n"


def plan(data):
    """Yield (source path, path inside the release). A source that is a symlink is released as the same symlink."""
    for p in sorted((ROOT / "nba_scrapers").glob("*.py")):
        yield p, f"nba_scrapers/{p.name}"
    for n in ("compute_elo.py", "compute_elo_nba.py"):
        yield ROOT / n, n
    for d in PAPERS:
        src = ROOT / "deliverables" / d
        for p in sorted(src.glob("*.py")):
            yield p, f"deliverables/{d}/{p.name}"
        fig = src / "figures"
        if fig.is_symlink():
            yield fig, f"deliverables/{d}/figures"
        elif fig.is_dir():
            for p in sorted(fig.iterdir()):
                yield p, f"deliverables/{d}/figures/{p.name}"
    for n in PAPER_FILES:
        yield HERE / n, f"paper/{n}"
    for t in TREES:
        for p in sorted((data / t).glob("*.json")):
            yield p, f"data/{t}/{p.name}"
    for n in OTHER_RESULTS:
        yield data / n, f"data/{n}"
    yield HERE / "release_README.md", "README.md"
    yield HERE / "THIRD_PARTY_NOTICES.md", "THIRD_PARTY_NOTICES.md"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True, help="release folder, outside this repository; an earlier release there is replaced")
    ap.add_argument("--data", default=str(ROOT / "data"), help="the data folder that holds the result trees")
    a = ap.parse_args()
    out, data = Path(a.out).resolve(), Path(a.data).resolve()
    assert ROOT not in out.parents and out != ROOT, "the release folder must be outside this repository"
    assert data.is_dir(), f"data folder not found: {data}"

    items, skipped, flagged, local_paths = [], [], [], 0
    for src, rel in plan(data):
        assert src.exists() or src.is_symlink(), f"missing: {src}"
        if not src.is_symlink() and src.suffix in TEXT:
            text = src.read_text(encoding="utf-8", errors="replace")
            if src.suffix == ".py" and IMPORTS_POLY_DATA.search(text):
                skipped.append(src.name); continue
            if SECRET.search(text) and src != Path(__file__).resolve():            # this file names the words it looks for
                flagged.append(rel)
            local_paths += bool(re.search(r"/Users/\w+", text))
        items.append((src, rel))
    assert set(skipped) == LEFT_OUT, ("scripts that import poly_data changed", skipped)
    assert not flagged, ("secret-looking words in files to be released", flagged)

    if out.exists() and any(out.iterdir()):                                        # replace an earlier release, keep its .git
        assert (out / "MANIFEST.txt").exists(), f"{out} is not empty and is not an earlier release"
        for p in out.iterdir():
            if p.name != ".git":
                shutil.rmtree(p) if p.is_dir() and not p.is_symlink() else p.unlink()
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for src, rel in items:
        dst = out / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink():
            os.symlink(os.readlink(src), dst)
            rows.append(f"{'symlink':64s}  {0:>10d}  {rel} -> {os.readlink(src)}")
        else:
            b = src.read_bytes(); dst.write_bytes(b)
            rows.append(f"{hashlib.sha256(b).hexdigest()}  {len(b):>10d}  {rel}")
    (out / ".gitignore").write_text(GITIGNORE)
    (out / "MANIFEST.txt").write_text("sha256  bytes  path\n" + "\n".join(rows) + "\n")
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file() and ".git" not in p.parts)
    print(f"release: {len(rows)} files, {size / 1e6:.1f} MB -> {out}")
    print(f"left out because they import poly_data: {sorted(skipped)}")
    print(f"files with an absolute path from the author's machine: {local_paths}")


if __name__ == "__main__":
    sys.exit(main())
