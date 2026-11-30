"""W5 Phase 4 — scoring events + high-info subset labels.

Verified against real event_type_text values (117 unique, see change-report):
no "AND1"/"and-1" event type exists in ESPN's data model -- an and-1 is a
composite pattern (made basket immediately followed by a shooting foul and
a single free throw), detected here via sequence adjacency, not a string match.

Deliverable composition (a "prompt is concept, data is truth" resolution --
see change-report): the task's schema says "one row per scoring event" but
also lists "missed clutch free throw" as a high-info subtype, which by
definition is never a scoring event. Rather than drop that subtype to keep
literally one-row-per-scoring-event, this file is the union of (a) all
scoring events and (b) the additional high-info NON-scoring event types
(missed clutch FT, technical/flagrant/ejection) -- `is_scoring` on each row
says exactly which kind it is.
"""
import logging
from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from clock_parser import parse_clock

W5 = Path("data/w5")

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("events")


def main():
    pp = pd.read_parquet("data/espn/playoff_pbp.parquet")
    pp["seq_int"] = pd.to_numeric(pp["sequence_number"], errors="coerce")
    pp = pp.sort_values(["game_id", "seq_int"]).reset_index(drop=True)
    pp["score_diff"] = pp["home_score"] - pp["away_score"]
    pp["score_diff_before"] = pp.groupby("game_id")["score_diff"].shift(1).fillna(0)
    pp["period_clock_s"] = pp["clock_display"].apply(parse_clock)

    scoring = pp[pp["is_scoring_play"]].copy()
    log.info("scoring events: %d", len(scoring))

    # --- high-info subtypes on the scoring subset ---
    scoring["is_three"] = scoring["score_value"] == 3

    scoring["is_buzzer_beater"] = scoring["period_clock_s"] < 3

    # and-1: a made 2pt shot (score_value==2) followed within the next 3
    # raw events (same game) by a "Shooting Foul", itself followed by a
    # "Free Throw - 1 of 1" (the and-1 signature: exactly one FT awarded).
    pp_idx = pp.set_index(["game_id", "seq_int"])
    and1_ids = set()
    made_2pt = scoring[scoring["score_value"] == 2]
    for gid, seq in zip(made_2pt["game_id"], made_2pt["seq_int"]):
        window = pp[(pp["game_id"] == gid) & (pp["seq_int"] > seq) & (pp["seq_int"] <= seq + 3)]
        has_foul = (window["event_type_text"] == "Shooting Foul").any()
        has_1of1 = (window["event_type_text"] == "Free Throw - 1 of 1").any()
        if has_foul and has_1of1:
            and1_ids.add((gid, seq))
    scoring["is_and1"] = scoring.apply(lambda r: (r["game_id"], r["seq_int"]) in and1_ids, axis=1)

    scoring["high_info_subtype"] = None
    scoring.loc[scoring["is_three"], "high_info_subtype"] = "three_pointer"
    scoring.loc[scoring["is_and1"], "high_info_subtype"] = "and1"
    scoring.loc[scoring["is_buzzer_beater"], "high_info_subtype"] = "buzzer_beater"  # takes priority if overlapping
    scoring["is_high_info"] = scoring["high_info_subtype"].notna()

    log.info("three-pointers: %d", scoring["is_three"].sum())
    log.info("and-1s: %d", scoring["is_and1"].sum())
    log.info("buzzer beaters (period clock < 3s): %d", scoring["is_buzzer_beater"].sum())

    # --- additional high-info NON-scoring events (see module docstring) ---
    missed_clutch_ft = pp[
        (~pp["is_scoring_play"])
        & (pp["event_type_text"].str.startswith("Free Throw", na=False))
        & (pp["period"] >= 4)
        & (pp["seconds_remaining"] < 60)
    ].copy()
    missed_clutch_ft["high_info_subtype"] = "missed_clutch_ft"
    log.info("missed clutch free throws (period>=4, <60s remaining): %d", len(missed_clutch_ft))

    ejection_technical = pp[
        pp["event_type_text"].isin(["Ejection", "Technical Foul", "Double Technical Foul",
                                     "Flagrant Foul Type 1", "Flagrant Foul Type 2"])
    ].copy()
    ejection_technical["high_info_subtype"] = "ejection_or_technical"
    log.info("ejections/technicals/flagrants: %d", len(ejection_technical))

    extra = pd.concat([missed_clutch_ft, ejection_technical], ignore_index=True)
    extra["is_high_info"] = True
    extra["is_scoring"] = False

    scoring["is_scoring"] = True
    common_cols = ["game_id", "sequence_number", "wallclock_utc", "event_type_id", "event_type_text",
                   "is_scoring", "is_high_info", "high_info_subtype", "score_diff_before", "score_diff",
                   "seconds_remaining"]
    out = pd.concat([scoring[common_cols], extra[common_cols]], ignore_index=True)
    out = out.rename(columns={"score_diff": "score_diff_after"})
    out = out.sort_values(["game_id", "sequence_number"]).reset_index(drop=True)

    out.to_parquet(W5 / "events_with_labels.parquet", index=False)
    log.info("\nwrote %s: %d rows (%d scoring + %d additional high-info non-scoring)",
              W5 / "events_with_labels.parquet", len(out), scoring.shape[0], extra.shape[0])
    log.info("is_high_info hit rate (within scoring events only): %.1f%%", scoring["is_high_info"].mean() * 100)
    log.info("is_high_info hit rate (whole deliverable, incl. added non-scoring): %.1f%%", out["is_high_info"].mean() * 100)


if __name__ == "__main__":
    main()
