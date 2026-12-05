[![competition](https://make.fun/badge/news-image-20261205.svg)](https://make.fun/bounty/news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/adelbudi88-crypto/news-image-20261205/rank.svg)](https://make.fun/bounty/news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/adelbudi88-crypto/news-image-20261205/reward.svg)](https://make.fun/bounty/news-image-20261205)

# The World in One Day — Saturday 5 December 2026

A [make.fun](https://make.fun/bounty/news-image-20261205) news-image entry:
one 1024×1024 newspaper front page summing up the world's news of
**Saturday 5 December 2026** — 30 stories (13 drawn-scene panels + 17 in
the ALSO list), 6 continents / 10 regions, a 6-number stat bar, a 6-slot
time strip in UTC, a world map with pins 1–13, and a DATE CHECK strip
(items that are *not* 5 December, left out with their real dates).

Every story above happened or was first reported on Saturday 5 December
2026 (any time zone). Scenes are editorial illustrations, not photographs.

## Run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
# writes out/entry.png (1024x1024, ≤1 MiB, byte-identical across runs)
```

`main.py` draws the page with `draw.py` (Python + Pillow, bundled DejaVu
fonts, measured text, a registry that refuses out-of-canvas text) when
Pillow is available, and otherwise copies the pre-rendered `entry.png`
bundled in this repository. No network, no clock, no randomness.

## Sources

Reuters, AP, WSJ, Axios, Newsmax, CENTCOM, Chess.com, The Hindu, ToI,
Newsmriti, Jagran Josh, F1, Radio Times, Cricbuzz, WHO, PICSS, BLUF.
Badge key: CONFIRMED = 2+ outlets · OFFICIAL = government/court record ·
CLAIM = one side, unverified · TODAY = scheduled for 5 Dec.

## License

MIT — see [LICENSE](LICENSE).
