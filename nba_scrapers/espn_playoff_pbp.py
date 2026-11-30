"""Phase 1 — ESPN NBA PBP for the 79 on-chain-visible playoff games.

Direct requests to ESPN's public site API (no pmkt, no templates touched).
Matches Polymarket's 79 playoff market_slugs (nba-{t1}-{t2}-{date}) to ESPN
scoreboard events by date + team-abbreviation set, then pulls each game's
`plays` array from the summary endpoint and flattens to event-level rows.

Rate limit: 0.5s/request. ~47 scoreboard calls + 79 summary calls = ~126
requests, ~65s total.

Outputs:
    data/espn/playoff_pbp.parquet    (event-level, one row per play)
    data/espn/playoff_games.parquet  (one row per game, final scores)
"""
import json
import re
import sys
import time

import pandas as pd
import requests

BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"
RATE_LIMIT_S = 0.5
UNIVERSE_LIQ = "/Users/jkb/Desktop/haifeng_2/sample/nba_per_market_liquidity.parquet"
OUT_PBP = "/Users/jkb/Desktop/haifeng_2/data/espn/playoff_pbp.parquet"
OUT_GAMES = "/Users/jkb/Desktop/haifeng_2/data/espn/playoff_games.parquet"

SLUG_RE = re.compile(r"^nba-([a-z]+)-([a-z]+)-(\d{4}-\d{2}-\d{2})$")

# Polymarket-style 3-letter codes -> ESPN's own abbreviations, where they
# differ. Confirmed via ESPN's /teams endpoint (authoritative, not guessed).
# All other NBA teams' codes match between the two directly.
POLY_TO_ESPN = {
    "gsw": "gs",
    "nop": "no",
    "nyk": "ny",
    "sas": "sa",
    "uta": "utah",
}

_last_req = 0.0


def throttled_get(url, params=None):
    global _last_req
    wait = RATE_LIMIT_S - (time.monotonic() - _last_req)
    if wait > 0:
        time.sleep(wait)
    r = requests.get(url, params=params, timeout=20)
    _last_req = time.monotonic()
    r.raise_for_status()
    return r.json()


def load_targets():
    liq = pd.read_parquet(UNIVERSE_LIQ)
    targets = []
    for slug in liq["market_slug"]:
        m = SLUG_RE.match(slug)
        if not m:
            print(f"  WARN: slug did not match pattern: {slug}")
            continue
        t1, t2, date = m.group(1), m.group(2), m.group(3)
        targets.append({"slug": slug, "t1": t1, "t2": t2, "date": date})
    return targets


def fetch_scoreboard(date_iso):
    ds = date_iso.replace("-", "")
    data = throttled_get(f"{BASE}/scoreboard", {"dates": ds})
    return data.get("events", [])


def match_event(events, t1, t2):
    """Match by team-abbreviation set (case-insensitive), tie-broken by
    finished status. Returns the ESPN event dict or None."""
    want = {POLY_TO_ESPN.get(t1.lower(), t1.lower()), POLY_TO_ESPN.get(t2.lower(), t2.lower())}
    candidates = []
    for e in events:
        comp = (e.get("competitions") or [{}])[0]
        competitors = comp.get("competitors", [])
        abbrevs = {(c.get("team") or {}).get("abbreviation", "").lower() for c in competitors}
        if abbrevs == want:
            candidates.append(e)
    if not candidates:
        return None
    # Prefer a completed game if multiple (shouldn't normally happen for one date+matchup)
    for e in candidates:
        status = (((e.get("competitions") or [{}])[0]).get("status") or {}).get("type", {})
        if status.get("completed"):
            return e
    return candidates[0]


def flatten_plays(game_id, home_abbrev, away_abbrev, summary):
    plays = summary.get("plays") or []
    rows = []
    for p in plays:
        clock = p.get("clock") or {}
        period = p.get("period") or {}
        period_num = period.get("number")
        clock_disp = clock.get("displayValue")
        seconds_remaining = None
        if clock_disp and period_num:
            try:
                mm, ss = clock_disp.split(":")
                # NBA quarters are 12 min; seconds remaining IN GAME (not just this period)
                periods_left_after_this = max(0, 4 - period_num)
                seconds_remaining = periods_left_after_this * 12 * 60 + int(mm) * 60 + int(ss)
            except (ValueError, AttributeError):
                seconds_remaining = None
        participants = p.get("participants") or []
        player_names = [
            (part.get("athlete") or {}).get("displayName")
            for part in participants
            if part.get("athlete")
        ]
        rows.append(
            {
                "game_id": game_id,
                "sequence_number": p.get("sequenceNumber"),
                "wallclock_utc": p.get("wallclock"),
                "period": period_num,
                "clock_display": clock_disp,
                "seconds_remaining": seconds_remaining,
                "home_score": p.get("homeScore"),
                "away_score": p.get("awayScore"),
                "home_team": home_abbrev,
                "away_team": away_abbrev,
                "event_type_id": (p.get("type") or {}).get("id"),
                "event_type_text": (p.get("type") or {}).get("text"),
                "is_scoring_play": p.get("scoringPlay"),
                "score_value": p.get("scoreValue"),
                "participants": json.dumps(player_names) if player_names else None,
            }
        )
    return rows


def main():
    targets = load_targets()
    print(f"loaded {len(targets)} target playoff markets", flush=True)

    # Resume: skip slugs already matched in a prior run.
    existing_games = pd.DataFrame()
    existing_pbp = pd.DataFrame()
    already_done = set()
    try:
        existing_games = pd.read_parquet(OUT_GAMES)
        already_done = set(existing_games["market_slug"])
        existing_pbp = pd.read_parquet(OUT_PBP)
        print(f"resume: {len(already_done)} games already matched, skipping them", flush=True)
    except FileNotFoundError:
        pass

    targets = [t for t in targets if t["slug"] not in already_done]
    print(f"{len(targets)} targets remaining after resume filter", flush=True)

    by_date = {}
    for t in targets:
        by_date.setdefault(t["date"], []).append(t)
    print(f"unique dates: {len(by_date)}", flush=True)

    all_pbp_rows = []
    game_rows = []
    unmatched = []

    for i, (date, day_targets) in enumerate(sorted(by_date.items()), 1):
        events = fetch_scoreboard(date)
        for t in day_targets:
            ev = match_event(events, t["t1"], t["t2"])
            if ev is None:
                unmatched.append(t["slug"])
                print(f"  NO MATCH: {t['slug']} (date={date}, events_that_day={len(events)})", flush=True)
                continue
            game_id = ev["id"]
            comp = (ev.get("competitions") or [{}])[0]
            competitors = comp.get("competitors", [])
            home = next((c for c in competitors if c.get("homeAway") == "home"), {})
            away = next((c for c in competitors if c.get("homeAway") == "away"), {})
            home_ab = (home.get("team") or {}).get("abbreviation", "").lower()
            away_ab = (away.get("team") or {}).get("abbreviation", "").lower()

            summary = throttled_get(f"{BASE}/summary", {"event": game_id})
            rows = flatten_plays(game_id, home_ab, away_ab, summary)
            all_pbp_rows.extend(rows)

            game_rows.append(
                {
                    "game_id": game_id,
                    "market_slug": t["slug"],
                    "date": date,
                    "home_team": home_ab,
                    "away_team": away_ab,
                    "home_score_final": home.get("score"),
                    "away_score_final": away.get("score"),
                    "n_plays": len(rows),
                }
            )
            print(f"  [{t['slug']}] game_id={game_id} {away_ab}@{home_ab} -> {len(rows)} plays", flush=True)

        if i % 10 == 0:
            print(f"-- {i}/{len(by_date)} dates done, {len(all_pbp_rows):,} events so far --", flush=True)

    print(f"\nDONE fetching. matched {len(game_rows)}/{len(targets)} games, {len(unmatched)} unmatched", flush=True)
    if unmatched:
        print("unmatched slugs:", unmatched, flush=True)

    pbp_df = pd.concat([existing_pbp, pd.DataFrame(all_pbp_rows)], ignore_index=True)
    games_df = pd.concat([existing_games, pd.DataFrame(game_rows)], ignore_index=True)
    pbp_df.to_parquet(OUT_PBP, index=False)
    games_df.to_parquet(OUT_GAMES, index=False)
    print(f"wrote {OUT_PBP} ({len(pbp_df):,} rows total)", flush=True)
    print(f"wrote {OUT_GAMES} ({len(games_df):,} rows total, {len(games_df)}/79 games)", flush=True)
    print("PHASE1_DONE", flush=True)


if __name__ == "__main__":
    main()
