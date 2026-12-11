# $100 Words

Find words worth exactly $100, where A=$1, B=$2 ... Z=$26.

Live: https://dollar-words-100.netlify.app

## Features
- Live receipt: each letter's value, a running total, and a bar to $100
- Near-miss help when a $100 word is one letter away
- Hints for common $100 words
- Daily five: the same five common words for everyone each day, with streaks and a share button
- Collection of every word you've banked (saved in your browser)
- Leaderboard by nickname, with server-side checks that only real $100 words count

## How it's built
- `public/`: a single static page plus `words.js` (11,245 valid $100 words, 249 marked common)
- `netlify/functions/`: `submit` and `leaderboard` functions that store one Netlify Blob per player
- The word list comes from the Webster's 2nd dictionary (`/usr/share/dict/words`) plus common inflections, filtered to words that sum to 100
