"""Word list, scoring, and the play-tab rules (receipt, check, near miss, hints)."""

from __future__ import annotations

import json
import random
import re
import string
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

TARGET = 100
MAX_LEN = 24
WORDS_PATH = Path(__file__).resolve().parent.parent / "data" / "words.json"
LETTERS = string.ascii_lowercase


@dataclass(frozen=True)
class WordList:
    words: frozenset[str]
    common: tuple[str, ...]
    common_set: frozenset[str] = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "common_set", frozenset(self.common))

    def is_real(self, word: str) -> bool:
        return word in self.words

    def is_common(self, word: str) -> bool:
        return word in self.common_set


@lru_cache(maxsize=1)
def word_list(path: Path = WORDS_PATH) -> WordList:
    data = json.loads(path.read_text())
    return WordList(words=frozenset(data["words"]), common=tuple(data["common"]))


def letter_value(c: str) -> int:
    return ord(c) - 96


def price(word: str) -> int:
    """A=$1 ... Z=$26, summed over the word."""
    return sum(letter_value(c) for c in word)


def clean(text: str) -> str:
    """Lowercase and keep only a-z, capped at the input's max length."""
    return re.sub(r"[^a-z]", "", (text or "").lower())[:MAX_LEN]


def receipt(word: str) -> dict:
    """Everything the live receipt shows: tiles, total, the bar, and the gap line."""
    w = clean(word)
    total = price(w)
    if total == TARGET:
        gap, state = "Exactly $100", "hit"
    elif total < TARGET:
        gap, state = f"${TARGET - total} to go", ""
    else:
        gap, state = f"${total - TARGET} over", "over"
    return {
        "word": w,
        "tiles": [(c, letter_value(c)) for c in w],
        "total": total,
        "width": min(total, TARGET),
        "state": state,
        "gap": gap,
    }


def one_away(word: str, wl: WordList | None = None) -> tuple[str, int, str] | None:
    """A $100 word that differs from `word` by one letter in the same spot.

    Returns (that word, zero-based position, new letter), or None.
    Scans positions left to right and letters a to z, so the answer is stable.
    """
    wl = wl or word_list()
    for i, old in enumerate(word):
        for c in LETTERS:
            if c == old:
                continue
            candidate = word[:i] + c + word[i + 1 :]
            if wl.is_real(candidate):
                return candidate, i, c
    return None


def fix_text(word: str) -> str | None:
    found = one_away(clean(word))
    if not found:
        return None
    _, i, c = found
    return f'Change letter {i + 1} to "{c.upper()}"'


@dataclass
class Verdict:
    """The result of checking one word on the Play tab."""

    word: str
    total: int
    kind: str  # "ok", "info", "bad", or "" for nothing
    message: str
    banked: bool = False
    near_miss: bool = False


def judge(word: str, found: set[str], wl: WordList | None = None) -> Verdict:
    """Decide what a checked word means. Does not change any state."""
    wl = wl or word_list()
    w = clean(word)
    if not w:
        return Verdict(w, 0, "", "")
    total = price(w)
    if total == TARGET and wl.is_real(w):
        if w in found:
            return Verdict(w, total, "info", f'"{w}" is already in your bank.')
        extra = " (common word)" if wl.is_common(w) else ""
        return Verdict(w, total, "ok", f'Banked! "{w}" is worth exactly $100{extra}.', banked=True)
    if total == TARGET:
        return Verdict(w, total, "info", f'"{w}" adds to $100, but it isn\'t in the dictionary.')
    if total < TARGET:
        msg = f"${total}. You're ${TARGET - total} short."
    else:
        msg = f"${total}. That's ${total - TARGET} over."
    return Verdict(w, total, "bad", msg, near_miss=one_away(w, wl) is not None)


def hint(found: set[str], rng: random.Random | None = None, wl: WordList | None = None) -> str | None:
    """A clue for a random common word the player has not found yet."""
    wl = wl or word_list()
    left = [w for w in wl.common if w not in found]
    if not left:
        return None
    w = (rng or random).choice(left)
    return f'Try a {len(w)}-letter word starting with "{w[0].upper()}" and ending with "{w[-1].upper()}".'


def price_list() -> list[tuple[str, int]]:
    return [(c.upper(), letter_value(c)) for c in LETTERS]
