"""Phase 2 — 6 seasons of historical ESPN NBA PBP for model training (W4).
Re-scrape (clock-fix): now keeps raw `clock_display` and derives
`seconds_remaining` via clock_parser.seconds_remaining_in_game (handles the
sub-60s bare-decimal format that the original inline parser silently
dropped -- see sample/clock_formats_survey.md and the clock-fix change-report).

Direct requests to ESPN's public site API (no pmkt, no templates touched).
One season at a time: scan every day in the season+playoffs window via
scoreboard, pull `plays` for each completed game via summary, keep only the
training-relevant fields. Checkpoints every 100 games (flush to parquet,
resume-safe). Season finishes -> flush -> free memory -> next season.

Rate limit: 0.5s/request. ~7618 games total across 6 seasons.

Output: data/espn/historical_pbp_{season}.parquet (one file per season)
"""
import sys
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).parent))
from clock_parser import seconds_remaining_in_game

BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
RATE_LIMIT_S = 0.5
OUT_DIR = "/Users/jkb/Desktop/haifeng_2/data/espn"
CHECKPOINT_EVERY = 100

# Generous padding around each season's actual regular-season-start ->
# Finals-end window so we never clip a game to save a few scoreboard calls.
SEASONS = {
    "2020-21": (date(2020, 12, 15), date(2021, 7, 25)),
    "2021-22": (date(2021, 10, 15), date(2022, 6, 20)),
    "2022-23": (date(2022, 10, 15), date(2023, 6, 16)),
    "2023-24": (date(2023, 10, 20), date(2024, 6, 21)),
    "2024-25": (date(2024, 10, 18), date(2025, 6, 26)),
    # range verified against ESPN's own season.type field (not hardcoded from
    # memory), see nba_scrapers/espn_regular_2025_26.py's original docstring.
    # Regular season only (2025-10-20..2026-04-13); the 60 playoff games have
    # their own separately-maintained playoff_pbp.parquet, re-scraped below.
    "2025-26": (date(2025, 10, 20), date(2026, 4, 13)),
}

_last_req = 0.0


def throttled_get(url, params=None, retries=3):
    global _last_req
    for attempt in range(retries):
        wait = RATE_LIMIT_S - (time.monotonic() - _last_req)
        if wait > 0:
            time.sleep(wait)
        try:
            r = requests.get(url, params=params, timeout=20)
            _last_req = time.monotonic()
            if r.status_code == 200:
                return r.json()
            print(f"    HTTP {r.status_code} on {url} params={params}", flush=True)
        except requests.RequestException as e:
            print(f"    net error: {type(e).__name__}: {e}", flush=True)
        time.sleep(1.5 * (attempt + 1))
    return None


def daterange(start, end):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def flatten_plays_min(game_id, season, date_str, home, away, home_win, summary):
    plays = summary.get("plays") or []
    rows = []
    for p in plays:
        clock = p.get("clock") or {}
        period = p.get("period") or {}
        period_num = period.get("number")
        clock_disp = clock.get("displayValue")
        seconds_remaining = seconds_remaining_in_game(period_num, clock_disp)
        rows.append(
            {
                "game_id": game_id,
                "season": season,
                "date": date_str,
                "home_team": home,
                "away_team": away,
                "sequence_number": p.get("sequenceNumber"),
                "wallclock_utc": p.get("wallclock"),
                "period": period_num,
                "clock_display": clock_disp,
                "seconds_remaining": seconds_remaining,
                "home_score": p.get("homeScore"),
                "away_score": p.get("awayScore"),
                "home_wins_final": home_win,
            }
        )
    return rows


def scrape_season(season_label, start, end):
    out_path = f"{OUT_DIR}/historical_pbp_{season_label}.parquet"

    done_ids = set()
    base_df = pd.DataFrame()
    try:
        base_df = pd.read_parquet(out_path)
        done_ids = set(base_df["game_id"].unique())
        print(f"[{season_label}] resume: {len(done_ids)} games already done", flush=True)
    except FileNotFoundError:
        pass

    pending_rows = []
    n_games_this_run = 0
    n_since_checkpoint = 0

    def checkpoint():
        nonlocal base_df, pending_rows, n_since_checkpoint
        if not pending_rows:
            return
        chunk = pd.DataFrame(pending_rows)
        base_df = pd.concat([base_df, chunk], ignore_index=True) if len(base_df) else chunk
        base_df.to_parquet(out_path, index=False)
        pending_rows = []
        n_since_checkpoint = 0
        print(
            f"  [{season_label}] checkpoint: {base_df['game_id'].nunique()} games, "
            f"{len(base_df):,} rows -> {out_path}",
            flush=True,
        )

    for d in daterange(start, end):
        ds = d.strftime("%Y%m%d")
        try:
            data = throttled_get(f"{BASE}/scoreboard", {"dates": ds})
            if not data:
                continue
            events = data.get("events", [])
        except Exception as e:
            print(f"  [{season_label}] SKIP DATE {ds}: scoreboard parse error {type(e).__name__}: {e}", flush=True)
            continue

        for e in events:
            try:
                gid = e.get("id")
                if not gid:
                    print(f"  [{season_label}] SKIP malformed event on {ds} (no id): {str(e)[:200]}", flush=True)
                    continue
                if gid in done_ids:
                    continue
                comp = (e.get("competitions") or [{}])[0]
                status = (comp.get("status") or {}).get("type", {})
                if not status.get("completed"):
                    continue
                competitors = comp.get("competitors", [])
                home = next((c for c in competitors if c.get("homeAway") == "home"), {})
                away = next((c for c in competitors if c.get("homeAway") == "away"), {})
                home_ab = (home.get("team") or {}).get("abbreviation", "").lower()
                away_ab = (away.get("team") or {}).get("abbreviation", "").lower()
                try:
                    home_win = int(home.get("score", 0)) > int(away.get("score", 0))
                except (TypeError, ValueError):
                    home_win = None

                summary = throttled_get(f"{BASE}/summary", {"event": gid})
                if not summary:
                    print(f"  [{season_label}] SKIP {gid} ({ds}): summary fetch failed after retries", flush=True)
                    continue

                rows = flatten_plays_min(gid, season_label, d.isoformat(), home_ab, away_ab, home_win, summary)
                pending_rows.extend(rows)
                done_ids.add(gid)
                n_games_this_run += 1
                n_since_checkpoint += 1

                if n_since_checkpoint >= CHECKPOINT_EVERY:
                    checkpoint()
            except Exception as ex:
                gid_repr = e.get("id", "?") if isinstance(e, dict) else "?"
                print(f"  [{season_label}] SKIP {gid_repr} ({ds}): unexpected {type(ex).__name__}: {ex}", flush=True)
                continue

    checkpoint()  # final flush for the tail
    total_games = base_df["game_id"].nunique() if len(base_df) else 0
    total_rows = len(base_df)
    print(f"[{season_label}] DONE: {total_games} games total, {total_rows:,} rows -> {out_path}", flush=True)
    del base_df, pending_rows


def main():
    for season_label, (start, end) in SEASONS.items():
        print(f"=== {season_label} ({start} to {end}) ===", flush=True)
        try:
            scrape_season(season_label, start, end)
        except Exception as e:
            print(f"[{season_label}] SEASON-LEVEL FAILURE: {type(e).__name__}: {e}", flush=True)
            print(f"[{season_label}] checkpointed progress up to the last flush is preserved; "
                  f"re-run will resume this season from there", flush=True)
    print("PHASE2_ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
