import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import build_words  # noqa: E402


def test_inflection_rules():
    assert {"tests", "tested", "tester", "testest", "testing"} <= build_words.inflections("test")
    assert {"rated", "rater", "ratest", "rating"} <= build_words.inflections("rate")
    assert "boxes" in build_words.inflections("box")
    assert {"carries", "carried"} <= build_words.inflections("carry")
    assert "plaies" not in build_words.inflections("play")


def test_build_on_a_tiny_dictionary():
    data = build_words.build(["attitude", "Attitude", "pyx", "carry"], ["attitude"])
    assert data["words"] == ["attitude"]


@pytest.mark.skipif(not Path("/usr/share/dict/web2").exists(), reason="needs the macOS Webster's 2nd dictionary")
def test_rebuild_matches_saved_list():
    common = build_words.COMMON_PATH.read_text().split()
    data = build_words.build(Path("/usr/share/dict/web2").read_text().splitlines(), common)
    saved = json.loads(build_words.OUT_PATH.read_text())
    assert data["words"] == saved["words"] and data["common"] == saved["common"]
