import pytest

from dollar_words.leaderboard import Leaderboard, SubmitError

A = "11111111-1111-1111-1111-111111111111"
B = "22222222-2222-2222-2222-222222222222"
C = "33333333-3333-3333-3333-333333333333"


@pytest.fixture
def board(tmp_path):
    return Leaderboard(tmp_path / "b.db")


def test_only_real_words_count(board):
    assert board.submit(A, "amy", ["attitude", "zzzv", "attitude", 7, "writing"], now_ms=1) == 2
    assert board.standings()["players"][0]["count"] == 2


def test_rank_by_count_then_earliest(board):
    board.submit(A, "amy", ["attitude"], now_ms=3)
    board.submit(B, "ben", ["attitude", "writing"], now_ms=2)
    board.submit(C, "cal", ["writing"], now_ms=1)
    names = [p["name"] for p in board.standings()["players"]]
    assert names == ["ben", "cal", "amy"]
    assert [p["rank"] for p in board.standings()["players"]] == [1, 2, 3]


def test_resubmit_replaces_and_empty_deletes(board):
    board.submit(A, "amy", ["attitude"], now_ms=1)
    board.submit(A, "amy2", ["attitude", "writing"], now_ms=2)
    players = board.standings()["players"]
    assert len(players) == 1 and players[0]["name"] == "amy2" and players[0]["count"] == 2
    assert board.submit(A, "amy", ["fake"], now_ms=3) == 0
    assert board.standings()["players"] == []


def test_recent_finds_and_you(board):
    board.submit(A, "amy", ["writing", "attitude", "turkey", "thirty"], now_ms=1)
    data = board.standings(you=A)
    assert [x["w"] for x in data["recent"]] == ["writing", "attitude", "turkey"]
    assert data["players"][0]["you"] is True


def test_bad_input(board):
    with pytest.raises(SubmitError):
        board.submit("not-an-id", "amy", ["attitude"])
    with pytest.raises(SubmitError):
        board.submit(A, "   ", ["attitude"])
    board.submit(A, "x" * 50, ["attitude"])
    assert board.standings()["players"][0]["name"] == "x" * 20
