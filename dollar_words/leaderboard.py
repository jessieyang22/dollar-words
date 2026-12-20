"""Leaderboard storage in SQLite.

One row per player, keyed by a random device id. Only real $100 words are
stored, so a player can't post made-up words to climb the board.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from .words import WordList, word_list

DEFAULT_DB = Path(__file__).resolve().parent.parent / "data" / "leaderboard.db"
ID_PATTERN = re.compile(r"^[0-9a-f-]{36}$")
MAX_NAME = 20
MAX_SUBMITTED = 20000
TOP_PLAYERS = 25
RECENT_PLAYERS = 10
RECENT_WORDS_EACH = 3
RECENT_WORDS_MAX = 24

SCHEMA = """
CREATE TABLE IF NOT EXISTS players (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    words TEXT NOT NULL,
    count INTEGER NOT NULL,
    updated INTEGER NOT NULL
)
"""


class SubmitError(ValueError):
    pass


def db_path() -> Path:
    return Path(os.environ.get("DOLLAR_WORDS_DB", DEFAULT_DB))


class Leaderboard:
    def __init__(self, path: Path | str | None = None, wl: WordList | None = None) -> None:
        self.path = Path(path) if path else db_path()
        self.wl = wl or word_list()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as con, con:
            con.execute(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.path, timeout=5)

    @staticmethod
    def clean_name(name: object) -> str:
        return name.strip()[:MAX_NAME] if isinstance(name, str) else ""

    def real_words(self, words: object) -> list[str]:
        """Keep strings that are real $100 words, first copy only, order kept."""
        if not isinstance(words, list):
            return []
        seen: dict[str, None] = {}
        for w in words[:MAX_SUBMITTED]:
            if isinstance(w, str) and self.wl.is_real(w):
                seen.setdefault(w, None)
        return list(seen)

    def submit(self, player_id: object, name: object, words: object, now_ms: int | None = None) -> int:
        """Save a player's validated bank. Returns how many words counted."""
        pid = player_id if isinstance(player_id, str) and ID_PATTERN.match(player_id) else None
        clean = self.clean_name(name)
        if not pid or not clean:
            raise SubmitError("id and name required")
        valid = self.real_words(words)
        with closing(self._connect()) as con, con:
            if not valid:
                con.execute("DELETE FROM players WHERE id = ?", (pid,))
                return 0
            con.execute(
                "INSERT INTO players (id, name, words, count, updated) VALUES (?, ?, ?, ?, ?) "
                "ON CONFLICT(id) DO UPDATE SET name = excluded.name, words = excluded.words, "
                "count = excluded.count, updated = excluded.updated",
                (pid, clean, json.dumps(valid), len(valid), now_ms or int(time.time() * 1000)),
            )
        return len(valid)

    def standings(self, you: str | None = None) -> dict:
        """Top players by unique words (earlier poster wins ties) and recent finds."""
        with closing(self._connect()) as con:
            top = con.execute(
                "SELECT id, name, count, updated FROM players ORDER BY count DESC, updated ASC LIMIT ?",
                (TOP_PLAYERS,),
            ).fetchall()
            latest = con.execute(
                "SELECT name, words FROM players ORDER BY updated DESC LIMIT ?",
                (RECENT_PLAYERS,),
            ).fetchall()
        players = [
            {"rank": i + 1, "name": name, "count": count, "updated": updated, "you": pid == you}
            for i, (pid, name, count, updated) in enumerate(top)
        ]
        recent = [
            {"w": w, "name": name}
            for name, words in latest
            for w in json.loads(words)[:RECENT_WORDS_EACH]
        ][:RECENT_WORDS_MAX]
        return {"players": players, "recent": recent}
