"""Phase 1 — 2025-26 regular season ESPN NBA PBP (fills the stale-Elo gap).

Reuses espn_historical_pbp.py's scrape_season() unchanged (per-game
checkpoint/resume, 3-layer try/except, 0.5s rate limit + 502 backoff,
minimal training/Elo fields) -- only the date range is new here.

Range verified against ESPN's own `season.type` field (not hardcoded from
memory): scanned scoreboard day-by-day and confirmed
    type=2 (regular season): first appears 2025-10-21, last appears 2026-04-12
    type=5 (play-in):        2026-04-14 .. 2026-04-17
    type=3 (playoffs):       starts 2026-04-18
Range used: 2025-10-20 -> 2026-04-13 (1-day buffer each side, stops short of
play-in/playoffs -- the 60 playoff games' PBP already exists from W2).

Output: data/espn/historical_pbp_2025-26.parquet
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from espn_historical_pbp import scrape_season

if __name__ == "__main__":
    scrape_season("2025-26", date(2025, 10, 20), date(2026, 4, 13))
    print("PHASE1_2025_26_DONE", flush=True)
