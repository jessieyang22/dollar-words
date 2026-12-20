from datetime import date, datetime, timezone

from dollar_words import daily
from dollar_words.words import word_list


def test_daily_five_is_stable_per_date():
    d = date(2026, 12, 20)
    first = daily.daily_words(d)
    assert first == daily.daily_words(d)
    assert len(first) == 5 and len(set(first)) == 5
    assert all(word_list().is_common(w) for w in first)
    assert daily.daily_words(date(2026, 12, 21)) != first


def test_daily_clues_match_old_build():
    # Clue patterns the old JavaScript build showed on 2026-12-20 (day 353).
    assert [c.text for c in daily.clues(date(2026, 12, 20), [])] == ["r____in_", "s___b__e_h", "p__r_i__", "ov______d", "r_t___s"]


def test_solved_clue_shows_word_without_shifting_others():
    d = date(2026, 12, 20)
    words = daily.daily_words(d)
    plain = daily.clues(d, [])
    solved = daily.clues(d, [words[0]])
    assert solved[0].text == words[0] and solved[0].solved
    assert [c.text for c in solved[1:]] == [c.text for c in plain[1:]]


def test_streak():
    d = date(2026, 12, 20)
    n = daily.day_number(d)
    assert daily.update_streak(daily.Streak(), d) == daily.Streak(1, n)
    assert daily.update_streak(daily.Streak(4, n - 1), d) == daily.Streak(5, n)
    assert daily.update_streak(daily.Streak(4, n - 3), d) == daily.Streak(1, n)
    assert daily.update_streak(daily.Streak(4, n), d) == daily.Streak(4, n)
    assert daily.streak_line(2, daily.Streak(1, n), d) == "2/5 today · streak 1 day"
    assert daily.streak_line(0, daily.Streak(7, n - 5), d) == "0/5 today · streak 0 days"


def test_share_text():
    d = date(2026, 12, 20)
    words = daily.daily_words(d)
    text = daily.share_text(d, words[:2], 12, "https://example.com")
    assert text == "$100 Words · Day 353\n🟩🟩⬛⬛⬛ 2/5\n12 words banked\nhttps://example.com"


def test_parse_day_blocks_future_dates():
    now = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
    assert daily.parse_day("2026-12-21", now) == date(2026, 12, 21)
    assert daily.parse_day("2027-03-01", now) == date(2026, 12, 20)
    assert daily.parse_day("junk", now) == date(2026, 12, 20)
