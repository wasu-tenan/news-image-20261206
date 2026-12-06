# The World on Sunday 6 December 2026 — in one image

[![make.fun](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/c/news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/wasu-tenan/news-image-20261206/rank.svg)](https://make.fun/c/news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/wasu-tenan/news-image-20261206/reward.svg)](https://make.fun/c/news-image-20261206)

Entry for the make.fun competition
[“Sum up 6 December’s world news in one image”](https://make.fun/c/news-image-20261206)
($100, 50 places). make.fun referral code: 2mmz0hmg.

## The image

`main.py` (Python 3.13, standard library only — no Pillow, no network, no
system fonts) draws a 1024×1024 newspaper front page and writes it to
`/output/entry.png`:

- Masthead: “The World on Sunday — Sunday 6 December 2026”, with a KPI strip
  (27 stories · 6 regions · 19 confirmed · 2 official · 2 claim · 4 today).
- 27 dated stories as full magazine cards: 3 illustrated heroes (Fort Hood
  execution, China tunnel fire, Saudi strikes on the Houthis) + 24 grid cards.
  Every card carries a region tag, a **6 DEC** date tag, a status badge
  (CONFIRMED / OFFICIAL / CLAIM / TODAY) and a WHY IT MATTERS line.
- A labelled world map with 12 numbered pins keyed to the stories, a UTC
  timeline of the day's first reports, and a DATE CHECK footer listing the
  date traps left out (Spain election 30 Nov, Kim–Xi talks 2 Dec, Nvidia
  10-Q delay 5 Dec, G20 invite row 5 Dec, Gonzalez return 4 Dec, Black
  Ferns win 5 Dec).

## Verify

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

Two runs write byte-identical PNGs (deterministic, ~1 s per run, 1024×1024,
under 1 MiB). The program reads no files, no network and no environment
beyond `MAKEFUN_OUTPUT_DIR`.
