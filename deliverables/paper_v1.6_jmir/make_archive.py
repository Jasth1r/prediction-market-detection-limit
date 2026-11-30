# -*- coding: utf-8 -*-
"""Assemble the supplementary archive (Multimedia Appendix 2) of the v1.6 manuscript.

  python3 deliverables/paper_v1.6_jmir/make_archive.py

Writes Zhang_DetectionLimit_v1.6_Multimedia-Appendix-2.zip in this folder (ignored by git) with
  code/      the analysis scripts, the benchmark and Elo code, the manuscript generators
  records/   the requirements document and the project's dated change records
  results/   every result file of the four clock-corrected trees, and the tick-level tables of the analysis sample
  MANIFEST.txt
Nothing is uploaded anywhere. The change records are internal working notes: read them before
depositing the archive.
"""
import hashlib, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "Zhang_DetectionLimit_v1.6_Multimedia-Appendix-2.zip"
TREES = ("w5_v15", "w5_v15_clamp", "w5_v15_lag5", "w5_v15_stern2")
TICK_TABLES = ("inplay_subset.parquet", "playoff_pbp.parquet", "playoff_games.parquet", "events_with_labels.parquet", "v13_h3_events.parquet")


def files():
    for p in sorted((ROOT / "nba_scrapers").glob("*.py")):
        yield p, f"code/nba_scrapers/{p.name}"
    for n in ("compute_elo.py", "compute_elo_nba.py"):
        yield ROOT / n, f"code/{n}"
    for d in ("paper_v1.3", "paper_v1.4_jmir", "paper_v1.5_jmir", "paper_v1.6_jmir"):
        for p in sorted((ROOT / "deliverables" / d).glob("*.py")):
            yield p, f"code/deliverables/{d}/{p.name}"
    for p in sorted((HERE / "figures").glob("*")):
        yield p, f"code/deliverables/paper_v1.6_jmir/figures/{p.name}"
    yield ROOT / "01_requirements.md", "records/01_requirements.md"
    yield ROOT / "deliverables/01_requirements.pdf", "records/01_requirements.pdf"
    for p in sorted((ROOT / "reports/change").glob("*.md")):
        yield p, f"records/change/{p.name}"
    for t in TREES:
        for p in sorted((ROOT / "data" / t).glob("*.json")):
            yield p, f"results/{t}/{p.name}"
    for n in TICK_TABLES:
        p = ROOT / "data/w5_v15" / n
        if p.exists():
            yield p, f"results/w5_v15/{n}"


if __name__ == "__main__":
    rows = []
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for src, arc in files():
            data = Path(src).resolve().read_bytes()
            z.writestr(arc, data)
            rows.append(f"{hashlib.sha256(data).hexdigest()}  {len(data):>10d}  {arc}")
        z.writestr("MANIFEST.txt", "sha256  bytes  path\n" + "\n".join(rows) + "\n")
    print(f"wrote {OUT.name}: {len(rows)} files, {OUT.stat().st_size / 1e6:.1f} MB")
