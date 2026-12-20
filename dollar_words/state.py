"""The player's saved progress.

Progress lives in the browser's localStorage, so it survives server restarts.
The browser sends it with each request and the server sends back what to save.
Nothing here is trusted for the leaderboard: that check happens again in
leaderboard.py.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from datetime import date

from .daily import Streak, daily_words, parse_day, update_streak
from .words import WordList, word_list

MAX_FOUND = 20000


@dataclass
class PlayerState:
    day: date
    found: list[dict] = field(default_factory=list)  # newest first, {"w": word, "t": ms}
    solved: list[str] = field(default_factory=list)  # today's daily words solved
    streak: Streak = field(default_factory=Streak)
    pid: str | None = None
    nick: str = ""
    changes: dict = field(default_factory=dict)  # what the browser should save

    @property
    def found_words(self) -> list[str]:
        return [f["w"] for f in self.found]

    @property
    def found_set(self) -> set[str]:
        return set(self.found_words)

    @property
    def daily_key(self) -> str:
        return f"daily_{self.day.isoformat()}"

    def bank(self, word: str, now_ms: int | None = None) -> None:
        self.found.insert(0, {"w": word, "t": now_ms or int(time.time() * 1000)})
        self.changes["found"] = self.found

    def solve_daily(self, word: str, wl: WordList | None = None) -> bool:
        """Mark a daily word solved. Returns True when that finishes all five."""
        if word not in daily_words(self.day, wl) or word in self.solved:
            return False
        self.solved.append(word)
        self.changes[self.daily_key] = self.solved
        if len(self.solved) == len(daily_words(self.day, wl)):
            self.streak = update_streak(self.streak, self.day)
            self.changes["streak"] = self.streak.as_dict()
            return True
        return False


def _int(value: object, default: int) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else default


def parse_state(raw: str | None, wl: WordList | None = None) -> PlayerState:
    """Read the browser's state, dropping anything malformed."""
    wl = wl or word_list()
    try:
        data = json.loads(raw) if raw else {}
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    day = parse_day(data.get("today"))

    found, seen = [], set()
    for item in data.get("found") or []:
        if isinstance(item, dict) and isinstance(item.get("w"), str) and wl.is_real(item["w"]) and item["w"] not in seen:
            seen.add(item["w"])
            found.append({"w": item["w"], "t": _int(item.get("t"), 0)})
        if len(found) >= MAX_FOUND:
            break

    picks = set(daily_words(day, wl))
    solved = [w for w in dict.fromkeys(data.get("solved") or []) if isinstance(w, str) and w in picks]

    s = data.get("streak") if isinstance(data.get("streak"), dict) else {}
    streak = Streak(n=max(0, _int(s.get("n"), 0)), last=_int(s.get("last"), -1))

    pid = data.get("pid") if isinstance(data.get("pid"), str) else None
    nick = data.get("nick") if isinstance(data.get("nick"), str) else ""
    return PlayerState(day=day, found=found, solved=solved, streak=streak, pid=pid, nick=nick[:20])
