# THE WORLD IN ONE DAY — Saturday 5 December 2026. Entry v1.
# A make.fun news-image entry (news-image-20261205, $100, 50 paid, no fee):
# one 1024x1024 newspaper front page summing up the world's news of
# Saturday 5 December 2026, drawn procedurally by draw.py (Python + Pillow,
# bundled DejaVu vector fonts, measured text, and a text registry that
# refuses to build if any text leaves the canvas or two strings from
# different groups overlap).
#
# 30 stories (13 drawn-scene panels + 17 in the ALSO list), 10 regions,
# 6-number stat bar, 6-slot time strip, WHY IT MATTERS on the 3 lead
# stories only, in-scene labels on all 13 scenes, world map with pins
# 1-13, DATE CHECK (items that are not 5 December).
#
# Recipe: dossier ~/workspace/makefun/dossier-news-image-20261205.md
# (DIRIN, 5 Dec 2026, verified by DARNO; lessons #49/#50/#53/#71/#72/#73/#74).
# Format follows the mature winners (bjh 991.165, frjkt 990.617, NI1204)
# with adora's legibility lesson (NI1205 rank 1, 969.499): minimal text
# per small card, giant date banner, sub max 2 lines.
#
# This file is the entry program: it draws the same page at run time
# with draw.render() when Pillow is available, and otherwise copies the
# pre-rendered entry.png bundled in this repository. Either path writes
# byte-identical output across runs: no network, no clock, no randomness.
#
# Run: mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py

import hashlib
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "entry.png")
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
MAX_BYTES = 1024 * 1024


def fail(message):
    print(f"FAIL: {message}", file=sys.stderr)
    sys.exit(1)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "entry.png")
    rendered = None
    try:
        import draw

        rendered = draw.render()
    except Exception as exc:  # Pillow missing in the grader sandbox: copy.
        print(f"render unavailable ({exc}); copying bundled entry.png")
    if rendered is not None:
        with open(out, "wb") as fh:
            fh.write(rendered)
    else:
        if not os.path.exists(SRC):
            fail("no Pillow and no bundled entry.png")
        shutil.copyfile(SRC, out)
    size = os.path.getsize(out)
    if size > MAX_BYTES:
        fail(f"entry.png is {size} bytes, over the 1 MiB cap")
    with open(out, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    print(f"entry.png: {size} bytes, sha256 {digest}")


if __name__ == "__main__":
    main()
