import pytest

from conftest import PID, TODAY, events, state
from dollar_words import daily
from datetime import date


@pytest.mark.parametrize("path", ["/", "/daily", "/collection", "/board"])
def test_every_page_renders(client, path):
    r = client.get(path)
    assert r.status_code == 200
    assert "$100 Words" in r.text and "/static/app.js" in r.text


def test_static_and_health(client):
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/healthz").json() == {"ok": True, "words": 11245}


def test_receipt_fragment(client):
    r = client.post("/play/receipt", data={"word": "Attitude"})
    assert "Exactly $100" in r.text and "meter hit" in r.text and 'hx-swap-oob="true"' in r.text


def test_check_banks_a_real_word(client):
    r = client.post("/play/check", data={"word": "attitude", "state": state()})
    assert "Banked!" in r.text
    ev = events(r)
    assert ev["dw-save"]["found"][0]["w"] == "attitude"
    assert ev["dw-confetti"] is True


def test_check_rejects_fake_word(client):
    r = client.post("/play/check", data={"word": "zzzv", "state": state()})
    assert "isn&#39;t in the dictionary" in r.text
    assert "dw-save" not in events(r)


def test_check_near_miss_and_fix(client):
    r = client.post("/play/check", data={"word": "attitudx", "state": state()})
    assert "$119. That" in r.text and "one letter away" in r.text
    r = client.post("/play/fix", data={"word": "attitudx"})
    assert "Change letter 8 to &#34;E&#34;" in r.text


def test_hint(client):
    r = client.post("/play/hint", data={"state": state()})
    assert "letter word starting with" in r.text


def test_stats_and_collection(client):
    found = [{"w": "writing", "t": 2}, {"w": "attitude", "t": 1}, {"w": "fakeword", "t": 0}]
    r = client.post("/play/stats", data={"state": state(found=found)})
    assert "<b>2</b>" in r.text and "<b>attitude</b>" in r.text
    r = client.post("/collection/list", data={"state": state(found=found), "sort": "alpha"})
    assert "2 of 11,245 possible" in r.text
    assert r.text.index("attitude") < r.text.index("writing")


def test_daily_guess_finishes_streak(client):
    words = daily.daily_words(date.fromisoformat(TODAY))
    r = client.post("/daily/guess", data={"word": words[4], "state": state(solved=words[:4])})
    assert "one of today" in r.text
    ev = events(r)
    assert ev["dw-save"]["streak"] == {"n": 1, "last": daily.day_number(date.fromisoformat(TODAY))}
    assert ev["dw-toast"] == "All five solved!"
    r = client.post("/daily/clues", data={"state": state(solved=words)})
    assert "5/5 today" in r.text


def test_daily_guess_other_words(client):
    r = client.post("/daily/guess", data={"word": "abc", "state": state()})
    assert "is worth $6" in r.text


def test_share(client):
    r = client.post("/daily/share", data={"state": state()})
    assert events(r)["dw-copy"].startswith("$100 Words · Day 353\n")


def test_board_post_and_table(client):
    found = [{"w": "attitude", "t": 1}]
    r = client.post("/board/post", data={"nick": "  Jess  ", "state": state(found=found)})
    assert "Posted." in r.text and events(r)["dw-save"]["nick"] == "Jess"
    r = client.post("/board/table", data={"state": state()})
    assert "Jess" in r.text and "color:var(--gold)" in r.text
    r = client.post("/board/post", data={"nick": "", "state": state()})
    assert "Pick a name first." in r.text


def test_banking_updates_named_player(client):
    client.post("/play/check", data={"word": "writing", "state": state(nick="Jess")})
    assert client.get("/api/leaderboard").json()["players"][0]["count"] == 1


def test_json_api(client):
    r = client.post("/api/submit", json={"id": PID, "name": "amy", "words": ["attitude", "zzzv"]})
    assert r.json() == {"ok": True, "count": 1}
    assert client.post("/api/submit", json={"id": "x", "name": "amy"}).status_code == 400
    assert client.post("/api/submit", content="nope").status_code == 400
    data = client.get("/api/leaderboard").json()
    assert data["players"][0]["name"] == "amy" and data["recent"] == [{"w": "attitude", "name": "amy"}]
