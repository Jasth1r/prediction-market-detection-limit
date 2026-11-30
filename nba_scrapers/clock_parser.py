"""Robust parser for ESPN's `clock_display` field.

Handles both formats confirmed in sample/clock_formats_survey.md:
    "MM:SS"        -> minutes:seconds remaining in the period
    "S.d"          -> bare decimal seconds (ESPN's sub-60s convention)
and defensively handles two formats never observed but plausible:
    "M:SS.d"       -> minutes:seconds.tenths (in case some season has it)
    "SS" (no dot)  -> bare integer seconds

Historical seasons' raw clock_display could not be surveyed (see the
"Known limitation" note in clock_formats_survey.md) -- this defensive
handling is a hedge, not a confirmed requirement.
"""
import re

_MMSS = re.compile(r"^(\d{1,2}):(\d{2}(?:\.\d+)?)$")
_BARE = re.compile(r"^(\d+(?:\.\d+)?)$")


def parse_clock(s) -> float | None:
    """Return seconds remaining in the current period, or None if
    unparseable (empty, None, or an unrecognized format)."""
    if s is None:
        return None
    s = str(s).strip()
    if not s:
        return None

    m = _MMSS.match(s)
    if m:
        minutes, seconds = m.groups()
        return int(minutes) * 60 + float(seconds)

    m = _BARE.match(s)
    if m:
        return float(m.group(1))

    return None


def seconds_remaining_in_game(period, clock_display) -> float | None:
    """Full-game seconds remaining: regulation periods stack toward a
    48-minute game (4 x 12-min quarters); OT periods report only their own
    clock, never negative and not stacked onto a fictional 4-quarter total
    -- this is the W2 convention, kept for continuity with already-computed
    data (see change-report for why it wasn't switched to negative-for-OT)."""
    clock_secs = parse_clock(clock_display)
    if clock_secs is None or period is None:
        return None
    periods_left_after_this = max(0, 4 - int(period))
    return periods_left_after_this * 12 * 60 + clock_secs


if __name__ == "__main__":
    # --- unit tests ---
    assert parse_clock("11:42") == 702
    assert parse_clock("0:34.4") == 34.4
    assert parse_clock("34.4") == 34.4
    assert parse_clock("0.0") == 0.0
    assert parse_clock("59.9") == 59.9
    assert parse_clock("12:00") == 720
    assert parse_clock("2:50") == 170
    assert parse_clock("00:00") == 0
    assert parse_clock("") is None
    assert parse_clock(None) is None
    assert parse_clock("garbage") is None
    assert parse_clock("1:2:3") is None  # HH:MM:SS-shaped, not expected, must not silently misparse
    assert parse_clock("45") == 45.0  # bare int, defensive case

    # seconds_remaining_in_game
    assert seconds_remaining_in_game(1, "11:42") == 3 * 720 + 702  # Q1, 11:42 left
    assert seconds_remaining_in_game(4, "34.4") == 0 * 720 + 34.4  # Q4, 34.4s left
    assert seconds_remaining_in_game(4, "0.0") == 0.0
    assert seconds_remaining_in_game(5, "34.4") == 34.4  # OT: own clock only, not stacked
    assert seconds_remaining_in_game(2, None) is None
    assert seconds_remaining_in_game(None, "11:42") is None

    print("all clock_parser unit tests passed (13 assertions)")
