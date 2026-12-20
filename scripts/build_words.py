"""Rebuild data/words.json, the list of every word worth exactly $100.

Sources:
- A dictionary file, by default /usr/share/dict/words (Webster's 2nd on macOS).
- data/common_words.txt, a hand-picked list of 249 everyday $100 words.

Rules, matching the original build:
1. Keep every all-lowercase dictionary word whose letters sum to 100.
2. For every all-lowercase dictionary word, make simple inflections:
   +s, +ed, +er, +est, +ing for every word,
   +d, +r, +st and e-drop +ing for words ending in "e",
   +es for words ending in s, x, z, ch or sh,
   y-to-ies and y-to-ied for words ending in a consonant plus "y".
   Keep the ones that sum to 100 and are not already dictionary words.
3. Add the common words, which are also marked as common.

Usage:
    python scripts/build_words.py                 # writes data/words.json
    python scripts/build_words.py --check         # compares with data/words.json, writes nothing
    python scripts/build_words.py --dict PATH     # use another dictionary file
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DICT = Path("/usr/share/dict/words")
COMMON_PATH = ROOT / "data" / "common_words.txt"
OUT_PATH = ROOT / "data" / "words.json"
TARGET = 100
VOWELS = set("aeiou")


def price(word: str) -> int:
    return sum(ord(c) - 96 for c in word)


def inflections(word: str) -> set[str]:
    """The simple, rule-based inflections of one base word."""
    out = {word + s for s in ("s", "ed", "er", "est", "ing")}
    if word.endswith("e"):
        out |= {word + "d", word + "r", word + "st", word[:-1] + "ing"}
    if re.search(r"(s|x|z|ch|sh)$", word):
        out.add(word + "es")
    if len(word) > 1 and word.endswith("y") and word[-2] not in VOWELS:
        out |= {word[:-1] + "ies", word[:-1] + "ied"}
    return out


def build(dict_lines: list[str], common: list[str]) -> dict:
    base = [w for w in (line.strip() for line in dict_lines) if w.isalpha() and w.isascii() and w.islower()]
    base_set = set(base)
    words = {w for w in base if price(w) == TARGET}
    for w in base:
        words |= {g for g in inflections(w) if g not in base_set and price(g) == TARGET}
    bad = [w for w in common if price(w) != TARGET]
    if bad:
        raise ValueError(f"common words that are not worth $100: {bad}")
    words |= set(common)
    return {
        "source": "Webster's 2nd (/usr/share/dict/words) plus simple inflections, plus data/common_words.txt",
        "count": len(words),
        "words": sorted(words),
        "common": sorted(set(common)),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dict", type=Path, default=DEFAULT_DICT)
    ap.add_argument("--out", type=Path, default=OUT_PATH)
    ap.add_argument("--check", action="store_true", help="compare with the existing file instead of writing")
    args = ap.parse_args(argv)

    if not args.dict.exists():
        print(f"Dictionary not found: {args.dict}", file=sys.stderr)
        return 2
    common = [w.strip() for w in COMMON_PATH.read_text().split() if w.strip()]
    data = build(args.dict.read_text(errors="ignore").splitlines(), common)

    if args.check:
        old = json.loads(args.out.read_text())
        added = sorted(set(data["words"]) - set(old["words"]))
        removed = sorted(set(old["words"]) - set(data["words"]))
        print(f"built {data['count']} words, file has {old['count']}")
        print(f"added {len(added)}: {added[:20]}")
        print(f"removed {len(removed)}: {removed[:20]}")
        return 0 if not added and not removed and data["common"] == old["common"] else 1

    args.out.write_text(json.dumps(data, separators=(",", ":")) + "\n")
    print(f"wrote {data['count']} words ({len(data['common'])} common) to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
