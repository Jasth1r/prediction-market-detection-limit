"""Retry pass for slugs unmatched by espn_playoff_pbp.py's exact-date lookup.

Root cause: ESPN scoreboard buckets late-tipoff West-coast games under a
different UTC calendar day than the market_slug's date. Fix: search a +/-2
day window around the target date instead of the exact date only. Slugs that
still find zero events across the whole window are genuinely unplayed games
(series ended before that game number) -- reported, not treated as errors.
"""
import re
import sys
import time

import pandas as pd
import requests

sys.path.insert(0, "/Users/jkb/Desktop/haifeng_2/nba_scrapers")
from espn_playoff_pbp import (
    BASE,
    OUT_GAMES,
    OUT_PBP,
    POLY_TO_ESPN,
    RATE_LIMIT_S,
    SLUG_RE,
    UNIVERSE_LIQ,
    flatten_plays,
    throttled_get,
)


def date_window(date_iso, radius=2):
    d = pd.Timestamp(date_iso)
    return [(d + pd.Timedelta(days=off)).strftime("%Y-%m-%d") for off in range(-radius, radius + 1)]


def main():
    liq = pd.read_parquet(UNIVERSE_LIQ)
    games_df = pd.read_parquet(OUT_GAMES)
    pbp_df = pd.read_parquet(OUT_PBP)
    done_slugs = set(games_df["market_slug"])

    remaining = []
    for slug in liq["market_slug"]:
        if slug in done_slugs:
            continue
        m = SLUG_RE.match(slug)
        t1, t2, date = m.group(1), m.group(2), m.group(3)
        remaining.append({"slug": slug, "t1": t1, "t2": t2, "date": date})

    print(f"{len(remaining)} slugs still unmatched, retrying with +/-2 day window", flush=True)

    scoreboard_cache = {}
    new_pbp_rows = []
    new_game_rows = []
    truly_unplayed = []

    for t in remaining:
        want = {POLY_TO_ESPN.get(t["t1"], t["t1"]), POLY_TO_ESPN.get(t["t2"], t["t2"])}
        found = None
        for probe_date in date_window(t["date"], radius=2):
            if probe_date not in scoreboard_cache:
                ds = probe_date.replace("-", "")
                scoreboard_cache[probe_date] = throttled_get(f"{BASE}/scoreboard", {"dates": ds}).get(
                    "events", []
                )
            for e in scoreboard_cache[probe_date]:
                comp = (e.get("competitions") or [{}])[0]
                abbrevs = {(c.get("team") or {}).get("abbreviation", "").lower() for c in comp.get("competitors", [])}
                if abbrevs == want:
                    found = e
                    break
            if found:
                break

        if found is None:
            truly_unplayed.append(t["slug"])
            print(f"  STILL NO MATCH (checked +/-2d): {t['slug']}", flush=True)
            continue

        comp = (found.get("competitions") or [{}])[0]
        competitors = comp.get("competitors", [])
        home = next((c for c in competitors if c.get("homeAway") == "home"), {})
        away = next((c for c in competitors if c.get("homeAway") == "away"), {})
        home_ab = (home.get("team") or {}).get("abbreviation", "").lower()
        away_ab = (away.get("team") or {}).get("abbreviation", "").lower()
        game_id = found["id"]

        summary = throttled_get(f"{BASE}/summary", {"event": game_id})
        rows = flatten_plays(game_id, home_ab, away_ab, summary)
        new_pbp_rows.extend(rows)
        new_game_rows.append(
            {
                "game_id": game_id,
                "market_slug": t["slug"],
                "date": found.get("date", "")[:10],
                "home_team": home_ab,
                "away_team": away_ab,
                "home_score_final": home.get("score"),
                "away_score_final": away.get("score"),
                "n_plays": len(rows),
            }
        )
        print(f"  [{t['slug']}] MATCHED via window -> game_id={game_id} {away_ab}@{home_ab}, {len(rows)} plays", flush=True)

    pbp_df = pd.concat([pbp_df, pd.DataFrame(new_pbp_rows)], ignore_index=True)
    games_df = pd.concat([games_df, pd.DataFrame(new_game_rows)], ignore_index=True)
    pbp_df.to_parquet(OUT_PBP, index=False)
    games_df.to_parquet(OUT_GAMES, index=False)

    print(f"\nmatched {len(new_game_rows)} more via window search", flush=True)
    print(f"still unmatched (checked exact date +/- 2d, genuinely not found): {len(truly_unplayed)}", flush=True)
    print("unplayed slugs:", truly_unplayed, flush=True)
    print(f"final: {len(games_df)}/79 games matched", flush=True)
    print("RETRY_DONE", flush=True)


if __name__ == "__main__":
    main()
