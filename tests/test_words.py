import random

from dollar_words.words import clean, fix_text, hint, judge, one_away, price, receipt, word_list


def test_price():
    assert price("a") == 1
    assert price("z") == 26
    assert price("attitude") == 100
    assert price("") == 0


def test_word_list_loads():
    wl = word_list()
    assert len(wl.words) == 11245
    assert len(wl.common) == 249
    assert all(price(w) == 100 for w in wl.words)
    assert set(wl.common) <= wl.words


def test_clean():
    assert clean("At-ti TUDE!") == "attitude"
    assert len(clean("a" * 50)) == 24


def test_receipt_states():
    assert receipt("attitude")["state"] == "hit"
    assert receipt("attitude")["gap"] == "Exactly $100"
    r = receipt("abc")
    assert (r["total"], r["gap"], r["width"]) == (6, "$94 to go", 6)
    r = receipt("zzzzz")
    assert (r["state"], r["gap"], r["width"]) == ("over", "$30 over", 100)
    assert receipt("hi")["tiles"] == [("h", 8), ("i", 9)]


def test_judge_banks_real_words():
    v = judge("attitude", set())
    assert v.banked and v.kind == "ok" and "(common word)" in v.message
    v = judge("attitude", {"attitude"})
    assert not v.banked and "already in your bank" in v.message


def test_judge_rejects_fake_100_words():
    fake = "zzzv"  # 26*3 + 22 = 100
    assert price(fake) == 100 and not word_list().is_real(fake)
    v = judge(fake, set())
    assert not v.banked and v.kind == "info" and "isn't in the dictionary" in v.message


def test_judge_under_and_over():
    assert judge("abc", set()).message == "$6. You're $94 short."
    assert judge("zzzzz", set()).message == "$130. That's $30 over."


def test_near_miss():
    assert one_away("attitudx") == ("attitude", 7, "e")
    assert fix_text("attitudx") == 'Change letter 8 to "E"'
    assert judge("attitudx", set()).near_miss
    assert one_away("q") is None
    assert fix_text("q") is None


def test_hint_skips_found_words():
    wl = word_list()
    all_but_one = set(wl.common[1:])
    text = hint(all_but_one, random.Random(1))
    w = wl.common[0]
    assert f"{len(w)}-letter" in text and f'"{w[0].upper()}"' in text
    assert hint(set(wl.common)) is None
