# $100 Words

Find words worth exactly $100, where A=$1, B=$2 ... Z=$26.

Live: https://dollar-words-100.netlify.app

That link is the old JavaScript build on Netlify. This branch is the Python rewrite. It will replace the live site once it is deployed to a Python host.

## Features
- Live receipt: each letter's value, a running total, and a bar to $100
- Near-miss help when a $100 word is one letter away
- Hints for common $100 words
- Daily five: the same five common words for everyone each day, with streaks and a share button
- Collection of every word you've banked (saved in your browser)
- Leaderboard by nickname, with server-side checks that only real $100 words count

## How it's built
- `dollar_words/`: a FastAPI app. All the game rules live in Python. That covers scoring, checking words, near misses, hints, the daily five, streaks, share text, and the leaderboard.
- Pages are Jinja2 templates. HTMX sends each keystroke and button press to the server and swaps in the HTML it sends back.
- `dollar_words/static/app.js` is about 45 lines. It only saves your progress in the browser, sends it with each request, and plays the confetti, toasts, and copy-to-clipboard.
- `data/words.json` holds 11,245 valid $100 words, with 249 marked common.
- The leaderboard is a SQLite file. Its path comes from `DOLLAR_WORDS_DB` and defaults to `data/leaderboard.db`.

## The word list
`scripts/build_words.py` rebuilds `data/words.json`. It starts from Webster's 2nd (`/usr/share/dict/words` on a Mac). It keeps every lowercase word that sums to 100. Then it adds simple inflections like -s, -ed, -er, -est, and -ing that also sum to 100. Last, it adds the 249 common words in `data/common_words.txt`.

The inflections are made by rule, not checked against a real dictionary. That is why the list has odd entries like "abandoneest". Ten of the common words, like "midpoint" and "wednesday", come only from the common list.

```
python scripts/build_words.py          # rebuild data/words.json
python scripts/build_words.py --check  # compare without writing
```

## Run it
```
python -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/uvicorn dollar_words.app:app --reload
.venv/bin/python -m pytest
```

## Deploy
`render.yaml` sets up a free Python web service on Render. Free hosts like Render's free plan have a disk that resets on every deploy and restart. That wipes the leaderboard. Players keep their own words because those live in their browser. For a leaderboard that lasts, point `DOLLAR_WORDS_DB` at a persistent disk.
