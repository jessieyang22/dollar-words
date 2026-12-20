"""The daily five: picks, clue patterns, streaks, and share text.

The picks use the same seeded generator as the old JavaScript build, so a
given date gives the same five words on both versions. JavaScript did this
math in 64-bit floats, and Python floats are the same 64-bit floats, so the
numbers match exactly, rounding included.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date, datetime, timezone

from .words import WordList, word_list

EPOCH = date(2026, 1, 1)
DAILY_COUNT = 5
MODULUS = 2147483648.0


def day_number(d: date) -> int:
    """Days since 2026-01-01. Day numbers show up in share text and streaks."""
    return (d - EPOCH).days


def parse_day(text: str | None, now: datetime | None = None) -> date:
    """The player's local date, sent by the browser.

    Falls back to today in UTC when the value is missing or more than a day
    away from UTC today, so nobody can skip ahead to future puzzles.
    """
    utc_today = (now or datetime.now(timezone.utc)).date()
    try:
        d = date.fromisoformat(str(text))
    except ValueError:
        return utc_today
    return d if abs((d - utc_today).days) <= 1 else utc_today


class SeededRandom:
    """A linear congruential generator, float math matching the old JS."""

    def __init__(self, seed: int) -> None:
        self.seed = float(seed)

    def __call__(self) -> float:
        self.seed = math.fmod(self.seed * 1103515245.0 + 12345.0, MODULUS)
        return self.seed / MODULUS


def daily_words(d: date, wl: WordList | None = None) -> list[str]:
    """Five common $100 words for this date, the same for everyone."""
    wl = wl or word_list()
    rand = SeededRandom(day_number(d) * 7919 + 17)
    pool = list(wl.common)
    picks = []
    while len(picks) < DAILY_COUNT:
        picks.append(pool.pop(math.floor(rand() * len(pool))))
    return picks


def clue_pattern(word: str, rand: SeededRandom) -> str:
    """Show the first letter and a few others, blanks for the rest."""
    shown = {0}
    need = max(2, math.ceil(len(word) / 3))
    while len(shown) < need:
        shown.add(math.floor(rand() * len(word)))
    return "".join(c if i in shown else "_" for i, c in enumerate(word))


@dataclass
class Clue:
    text: str
    solved: bool
    note: str


def clues(d: date, solved: list[str], wl: WordList | None = None) -> list[Clue]:
    """The five clue rows. One generator runs across all five, like the old build."""
    rand = SeededRandom(day_number(d) * 31 + 5)
    rows = []
    for w in daily_words(d, wl):
        # Draw the pattern even for solved words, so later patterns never shift.
        pattern = clue_pattern(w, rand)
        if w in solved:
            rows.append(Clue(w, True, "✓ solved"))
        else:
            rows.append(Clue(pattern, False, f"{len(w)} letters"))
    return rows


@dataclass
class Streak:
    n: int = 0
    last: int = -1

    def as_dict(self) -> dict:
        return {"n": self.n, "last": self.last}


def update_streak(streak: Streak, d: date) -> Streak:
    """Call once all five are solved. Counts consecutive days, once per day."""
    today = day_number(d)
    if streak.last == today:
        return streak
    n = streak.n + 1 if streak.last == today - 1 else 1
    return Streak(n=n, last=today)


def current_streak(streak: Streak, d: date) -> int:
    """The streak still counts if it ended today or yesterday."""
    return streak.n if streak.last >= day_number(d) - 1 else 0


def streak_line(solved_count: int, streak: Streak, d: date) -> str:
    n = current_streak(streak, d)
    return f"{solved_count}/{DAILY_COUNT} today · streak {n} day{'' if n == 1 else 's'}"


def share_text(d: date, solved: list[str], banked: int, url: str, wl: WordList | None = None) -> str:
    squares = "".join("🟩" if w in solved else "⬛" for w in daily_words(d, wl))
    count = sum(1 for w in daily_words(d, wl) if w in solved)
    return f"$100 Words · Day {day_number(d)}\n{squares} {count}/{DAILY_COUNT}\n{banked} words banked\n{url}"
