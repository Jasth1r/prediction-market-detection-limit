"""W5 Phase 1 — build the verified 60-game market universe.

Critical discovery: `nonusdc_side` in the trades table ("token1"/"token2")
does NOT map to home/away consistently across markets (empirically tested:
neither "token1=away" nor "token1=home" held for more than ~60% of the 49
high-liquidity, near-game-end markets checked via last-trade price
convergence). The authoritative source is each market's own `outcomes` array
from the Gamma API (`clobTokenIds[i]` <-> `outcomes[i]`), matched by team
display-name substring against ESPN's home_team/away_team -- not by
positional/slug-order assumption.
"""
import json
import logging
import time
from pathlib import Path

import pandas as pd
import requests

GAMMA = "https://gamma-api.polymarket.com/markets"
RATE_LIMIT_S = 0.5
ESPN_TEAMS = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/teams"

logging.basicConfig(level=logging.INFO, format="%(message)s")
log = logging.getLogger("universe")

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


def team_name_map():
    data = throttled_get(ESPN_TEAMS, {"limit": 50})
    teams = data.get("sports", [{}])[0].get("leagues", [{}])[0].get("teams", [])
    return {t["team"]["abbreviation"].lower(): t["team"]["displayName"] for t in teams}


def main():
    pg = pd.read_parquet("data/espn/playoff_games.parquet")
    trades = pd.read_parquet("sample/nba_moneyline_trades.parquet", columns=["market_slug"])
    trade_counts = trades["market_slug"].value_counts()

    names = team_name_map()
    rows = []
    unmatched = []

    for _, g in pg.iterrows():
        slug = g["market_slug"]
        markets = throttled_get(GAMMA, {"slug": slug, "closed": "true"})
        if not markets:
            unmatched.append((slug, "no market found via Gamma"))
            continue
        m = markets[0]
        outcomes = m.get("outcomes")
        if isinstance(outcomes, str):
            outcomes = json.loads(outcomes)
        clob_ids = m.get("clobTokenIds")
        if isinstance(clob_ids, str):
            clob_ids = json.loads(clob_ids)
        if not outcomes or not clob_ids or len(outcomes) != 2 or len(clob_ids) != 2:
            unmatched.append((slug, f"bad outcomes/clobTokenIds: {outcomes} {clob_ids}"))
            continue

        home_name = names.get(g["home_team"], g["home_team"])
        away_name = names.get(g["away_team"], g["away_team"])

        def is_home(outcome_text):
            return home_name.split()[-1].lower() in outcome_text.lower()  # match on nickname, e.g. "Knicks"

        def is_away(outcome_text):
            return away_name.split()[-1].lower() in outcome_text.lower()

        home_idx = None
        for i, o in enumerate(outcomes):
            if is_home(o):
                home_idx = i
            elif not is_away(o):
                unmatched.append((slug, f"outcome {o!r} matches neither {home_name!r} nor {away_name!r}"))

        if home_idx is None:
            unmatched.append((slug, f"could not find home team in outcomes: {outcomes} vs home={home_name}"))
            continue

        away_idx = 1 - home_idx
        home_token = clob_ids[home_idx]
        away_token = clob_ids[away_idx]

        rows.append({
            "game_id": g["game_id"],
            "market_slug": slug,
            "condition_id": m.get("conditionId"),
            "home_team": g["home_team"],
            "away_team": g["away_team"],
            "date": g["date"],
            "home_token_id": home_token,
            "away_token_id": away_token,
            "outcomes_raw": json.dumps(outcomes),
            "n_trades": int(trade_counts.get(slug, 0)),
        })
        log.info("[%s] home=%s(%s) away=%s(%s) outcomes=%s n_trades=%d",
                  slug, g["home_team"], home_name, g["away_team"], away_name, outcomes, trade_counts.get(slug, 0))

    log.info("\nmatched %d/%d games", len(rows), len(pg))
    if unmatched:
        log.info("UNMATCHED (%d):", len(unmatched))
        for slug, reason in unmatched:
            log.info("  %s: %s", slug, reason)

    out = pd.DataFrame(rows)
    Path("data/w5").mkdir(parents=True, exist_ok=True)
    out.to_parquet("data/w5/market_universe.parquet", index=False)
    log.info("wrote data/w5/market_universe.parquet (%d rows)", len(out))


if __name__ == "__main__":
    main()
