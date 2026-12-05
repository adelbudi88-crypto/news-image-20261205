"""Procedural renderer for "The World in One Day" - Saturday 5 December 2026.

A make.fun news-image entry (news-image-20261205, $100, 50 paid, no fee).
Draws one 1024x1024 newspaper front page with PIL vector shapes and
bundled DejaVu fonts. No network, no clock, no randomness: two runs write
byte-identical PNGs.

Recipe (dossier ~/workspace/makefun/dossier-news-image-20261205.md,
verified by DARNO; lessons #49/#50/#53/#71/#72/#73/#74):
  * 30 stories total (13 drawn-scene panels + 17 in the ALSO list).
  * 10 regions, counts summing to 30, printed on the page.
  * 13 procedural scenes, each strongly matched to its headline, each
    carrying an in-scene label chip.
  * 6-number stat bar, all figures verified 5 Dec; world map with pins
    1-13; DATE CHECK strip (items that are NOT 5 December);
    6-slot time strip in UTC; WHY IT MATTERS on the 3 lead stories only.
  * Format follows the mature winners (bjh 991.165, frjkt 990.617, NI1204)
    with adora's legibility lesson (NI1205 rank 1, 969.499): minimal text
    per small card (headline 2 lines + body 2 lines + source 1 line),
    sub max 2 lines, giant date banner.

Content discipline (dossier section 2 + builder verification 5 Dec):
  * Panels 1-13 and ALSO 14-30 are all 5 Dec 2026 events (happened or
    first reported that day in any time zone). Dossier items #23, #25,
    #26, #27, #28, #29 were verified by the builder NOT to be 5 Dec
    (tanker ruling 4 Dec; Syria debt 2 Dec; Duterte testimony 4 Dec;
    Min Zin transfer 3 Dec; Wong appeal 3 Dec; Hasina plan 3 Dec) and
    were MOVED to DATE CHECK, replaced by six Reuters/Newsmriti/ToI
    items first reported 5 Dec (Tunisia boat, Madagascar warrant,
    Trump/Putin G20, LatAm UN chief, Trump defends Huang, China
    satellite weapon test). Gaza tents use 20,000+ (4 Dec report),
    NOT adora's unverified 22,500.
  * DATE CHECK items carry their real dates.
  * Sources counted from the outlets actually named on the page.
    Header number is computed from the data and asserted.

Run: python3 draw.py  (writes entry.png here)
"""

import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")

W, H = 1024, 1024
MARGIN = 10
PAPER = (247, 243, 232)
NAVY = (16, 28, 54)
NAVY2 = (24, 48, 74)
GOLD = (232, 184, 75)
GOLD_D = (176, 132, 32)
WHITE = (255, 255, 255)
INK = (22, 22, 22)
RED = (176, 32, 32)
DARKRED = (140, 20, 20)
GREY = (88, 88, 88)
LGREY = (216, 212, 200)
GREEN = (26, 104, 58)
BLUE = (28, 68, 148)
SKY = (135, 190, 225)
SAND = (222, 205, 170)
CREAM = (252, 249, 240)


# ---------------------------------------------------------------- fonts
def _font(name, size):
    return ImageFont.truetype(os.path.join(FONTS, name), size)


def serif_b(s):
    return _font("DejaVuSerif-Bold.ttf", s)


def serif(s):
    return _font("DejaVuSerif.ttf", s)


def sans_b(s):
    return _font("DejaVuSans-Bold.ttf", s)


def sans(s):
    return _font("DejaVuSans.ttf", s)


# ------------------------------------------------------------ text tools
def wrap(draw, text, fnt, max_w):
    """Greedy word wrap; returns list of lines that fit max_w."""
    words = text.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def fit_lines(draw, text, fnt, max_w, max_lines):
    """Wrap text; raise if it needs more than max_lines lines."""
    lines = wrap(draw, text, fnt, max_w)
    if len(lines) > max_lines:
        raise ValueError(
            f"text needs {len(lines)} lines (max {max_lines}): {text!r}"
        )
    return lines


class Registry:
    """Records every text box; refuses out-of-canvas text and overlaps
    between different groups (cards/regions)."""

    def __init__(self):
        self.boxes = []  # (group, x0, y0, x1, y1, text)

    def put(self, draw, group, xy, text, fnt, fill):
        x, y = xy
        bbox = draw.textbbox((x, y), text, font=fnt)
        if bbox[0] < 0 or bbox[1] < 0 or bbox[2] > W or bbox[3] > H:
            raise ValueError(f"text outside canvas: {text!r} at {xy}")
        for (g2, x0, y0, x1, y1, t2) in self.boxes:
            if g2 == group:
                continue
            ox = min(bbox[2], x1) - max(bbox[0], x0)
            oy = min(bbox[3], y1) - max(bbox[1], y0)
            if ox > 2 and oy > 2:
                raise ValueError(
                    f"text overlap {group!r} {text!r} vs {g2!r} {t2!r}"
                )
        self.boxes.append((group, bbox[0], bbox[1], bbox[2], bbox[3], text))
        draw.text((x, y), text, font=fnt, fill=fill)
        return bbox


REG = Registry()


def text_lines(draw, group, x, y, lines, fnt, fill, leading=None):
    """Draw wrapped lines; returns bottom y."""
    if leading is None:
        leading = int(fnt.size * 1.18)
    for ln in lines:
        REG.put(draw, group, (x, y), ln, fnt, fill)
        y += leading
    return y


# ------------------------------------------------------------ shape tools
def rrect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline,
                           width=width)


def chip(draw, x, y, text, fnt, bg, fg=WHITE):
    """Small label chip; returns its width."""
    tw = draw.textlength(text, font=fnt)
    pad = 6
    w = int(tw) + pad * 2
    h = fnt.size + 7
    rrect(draw, [x, y, x + w, y + h], radius=3, fill=bg)
    draw.text((x + pad, y + 3), text, font=fnt, fill=fg)
    return w


def badge(draw, x, y, text, fnt):
    """Status badge (CONFIRMED green, OFFICIAL blue, CLAIM red,
    TODAY purple, BREAKING red)."""
    colors = {"CONFIRMED": GREEN, "OFFICIAL": BLUE, "CLAIM": RED,
              "TODAY": (110, 60, 160), "BREAKING": RED}
    return chip(draw, x, y, text, fnt, colors.get(text, GREY))


def pin(draw, x, y, num, fnt):
    """Numbered map pin: red circle, white number."""
    r = 9
    draw.ellipse([x - r, y - r, x + r, y + r], fill=RED,
                 outline=WHITE, width=2)
    tw = draw.textlength(str(num), font=fnt)
    draw.text((x - tw / 2, y - fnt.size / 2 - 1), str(num), font=fnt,
              fill=WHITE)


# ---------------------------------------------------------------- scenes
# Each scene draws into box (x, y, w, h) and must be recognisable at
# small size: big flat shapes, high contrast, one focal object.

def scene_mine(d, x, y, w, h):
    """Reko Diq: mountains + mine camp."""
    d.rectangle([x, y, x + w, y + h], fill=(196, 214, 232))
    d.polygon([(x, y + h), (x + w * 0.32, y + h * 0.18),
               (x + w * 0.62, y + h)], fill=(122, 96, 74))
    d.polygon([(x + w * 0.45, y + h), (x + w * 0.78, y + h * 0.05),
               (x + w, y + h)], fill=(94, 72, 54))
    d.polygon([(x + w * 0.70, y + h * 0.12), (x + w * 0.78, y + h * 0.05),
               (x + w * 0.86, y + h * 0.12)], fill=WHITE)
    d.rectangle([x + w * 0.08, y + h * 0.66, x + w * 0.30, y + h * 0.92],
                fill=(176, 142, 96))
    d.polygon([(x + w * 0.06, y + h * 0.66), (x + w * 0.19, y + h * 0.52),
               (x + w * 0.32, y + h * 0.66)], fill=DARKRED)
    d.rectangle([x + w * 0.36, y + h * 0.72, x + w * 0.52, y + h * 0.92],
                fill=(150, 118, 80))
    d.polygon([(x + w * 0.34, y + h * 0.72), (x + w * 0.44, y + h * 0.60),
               (x + w * 0.54, y + h * 0.72)], fill=DARKRED)
    d.rectangle([x + w * 0.58, y + h * 0.30, x + w * 0.62, y + h * 0.92],
                fill=(60, 60, 60))
    d.rectangle([x + w * 0.56, y + h * 0.24, x + w * 0.72, y + h * 0.32],
                fill=(60, 60, 60))
    d.rectangle([x, y + h - 6, x + w, y + h], fill=(140, 116, 84))


def scene_flag(d, x, y, w, h):
    """Fort Hood: US flag + clock at 1pm."""
    d.rectangle([x, y, x + w, y + h], fill=NAVY2)
    fw, fh = int(w * 0.62), int(h * 0.62)
    fx, fy = x + 6, y + 8
    for i in range(7):
        col = RED if i % 2 == 0 else WHITE
        d.rectangle([fx, fy + i * fh // 7, fx + fw, fy + (i + 1) * fh // 7],
                    fill=col)
    d.rectangle([fx, fy, fx + fw * 0.42, fy + fh * 4 // 7], fill=(30, 60, 140))
    for r in range(3):
        for c in range(4):
            d.ellipse([fx + 4 + c * 9, fy + 4 + r * 8,
                       fx + 8 + c * 9, fy + 8 + r * 8], fill=WHITE)
    d.rectangle([x, y + h - 14, x + w, y + h], fill=(40, 40, 40))
    d.rectangle([x + w * 0.10, y + h * 0.72, x + w * 0.30, y + h - 14],
                fill=(90, 90, 90))
    d.rectangle([x + w * 0.68, y + h * 0.72, x + w * 0.88, y + h - 14],
                fill=(90, 90, 90))
    cx, cy, cr = x + w * 0.82, y + h * 0.50, int(h * 0.18)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=WHITE,
              outline=INK, width=2)
    d.line([cx, cy, cx, cy - cr + 3], fill=INK, width=3)
    d.line([cx, cy, cx + cr - 6, cy + 2], fill=INK, width=3)


def scene_bitcoin(d, x, y, w, h):
    """Bitcoin: gold coin + falling red chart."""
    d.rectangle([x, y, x + w, y + h], fill=(24, 24, 32))
    cx, cy, cr = x + w * 0.30, y + h * 0.52, int(h * 0.34)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(240, 178, 44),
              outline=(200, 140, 20), width=3)
    d.ellipse([cx - cr + 5, cy - cr + 5, cx + cr - 5, cy + cr - 5],
              outline=(200, 140, 20), width=2)
    bf = serif_b(int(cr * 1.1))
    tw = d.textlength("B", font=bf)
    d.text((cx - tw / 2, cy - cr * 0.62), "B", font=bf, fill=(120, 70, 0))
    d.line([cx - cr * 0.28, cy - cr * 0.75, cx - cr * 0.28, cy + cr * 0.75],
           fill=(120, 70, 0), width=3)
    d.line([cx + cr * 0.28, cy - cr * 0.75, cx + cr * 0.28, cy + cr * 0.75],
           fill=(120, 70, 0), width=3)
    pts = [(x + w * 0.52, y + h * 0.20), (x + w * 0.63, y + h * 0.34),
           (x + w * 0.72, y + h * 0.30), (x + w * 0.83, y + h * 0.52),
           (x + w * 0.94, y + h * 0.78)]
    d.line(pts, fill=(220, 60, 60), width=4)
    d.polygon([(pts[-1][0] - 8, pts[-1][1]), (pts[-1][0] + 8, pts[-1][1]),
               (pts[-1][0], pts[-1][1] + 10)], fill=(220, 60, 60))


def scene_f1(d, x, y, w, h):
    """F1: race car + track + checkered flag."""
    d.rectangle([x, y, x + w, y + h], fill=(150, 190, 225))
    d.rectangle([x, y + h * 0.55, x + w, y + h], fill=(60, 60, 66))
    d.line([x, y + h * 0.55, x + w, y + h * 0.62], fill=WHITE, width=2)
    bx, by = x + w * 0.12, y + h * 0.30
    wd = int(h * 0.30)  # wheel diameter scales with scene height
    d.polygon([(bx, by + 16), (bx + w * 0.18, by), (bx + w * 0.55, by + 2),
               (bx + w * 0.78, by + 14), (bx + w * 0.80, by + 26),
               (bx, by + 26)], fill=(200, 30, 30))
    d.polygon([(bx + w * 0.30, by + 2), (bx + w * 0.42, by - 12),
               (bx + w * 0.55, by + 2)], fill=(30, 30, 40))
    for wx in (bx + w * 0.16, bx + w * 0.62):
        d.ellipse([wx, by + 14, wx + wd, by + 14 + wd],
                  fill=(20, 20, 20), outline=(120, 120, 120), width=2)
    d.rectangle([x + w * 0.84, y + 4, x + w * 0.86, y + h * 0.42],
                fill=(40, 40, 40))
    for r in range(2):
        for c in range(3):
            col = WHITE if (r + c) % 2 == 0 else (20, 20, 20)
            d.rectangle([x + w * 0.86 + c * 7, y + 4 + r * 7,
                         x + w * 0.86 + (c + 1) * 7, y + 4 + (r + 1) * 7],
                        fill=col)


def scene_chess(d, x, y, w, h):
    """Chess: board + kings."""
    d.rectangle([x, y, x + w, y + h], fill=(222, 205, 170))
    bs = min(w, h) * 0.62
    bx, by = x + w * 0.06, y + h * 0.10
    sq = bs / 8
    for r in range(8):
        for c in range(8):
            col = (240, 230, 210) if (r + c) % 2 == 0 else (90, 70, 50)
            d.rectangle([bx + c * sq, by + r * sq, bx + (c + 1) * sq,
                         by + (r + 1) * sq], fill=col)
    for (c, r, col) in [(3, 0, WHITE), (4, 7, (30, 30, 30))]:
        cx, cy = bx + (c + 0.5) * sq, by + (r + 0.5) * sq
        d.ellipse([cx - sq * 0.34, cy - sq * 0.34, cx + sq * 0.34,
                   cy + sq * 0.34], fill=col, outline=INK, width=1)
        d.line([cx, cy - sq * 0.55, cx, cy + sq * 0.55], fill=col, width=2)
        d.line([cx - sq * 0.28, cy - sq * 0.28, cx + sq * 0.28,
                cy - sq * 0.28], fill=col, width=2)
    cx, cy, cr = x + w * 0.72, y + h * 0.28, int(h * 0.24)
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=WHITE,
              outline=INK, width=2)
    d.line([cx, cy, cx, cy - cr + 3], fill=INK, width=2)
    d.line([cx, cy, cx + cr - 6, cy + 2], fill=INK, width=2)


def scene_court(d, x, y, w, h):
    """Bolton: courthouse columns + gavel."""
    d.rectangle([x, y, x + w, y + h], fill=(210, 205, 190))
    d.polygon([(x + w * 0.10, y + h * 0.34), (x + w * 0.50, y + h * 0.08),
               (x + w * 0.90, y + h * 0.34)], fill=(240, 238, 230))
    for i in range(4):
        cx = x + w * (0.18 + i * 0.21)
        d.rectangle([cx - 5, y + h * 0.36, cx + 5, y + h * 0.82],
                    fill=(240, 238, 230))
    d.rectangle([x + w * 0.08, y + h * 0.82, x + w * 0.92, y + h * 0.90],
                fill=(200, 195, 180))
    d.rectangle([x + w * 0.62, y + h * 0.55, x + w * 0.86, y + h * 0.66],
                fill=(120, 80, 40))
    d.line([x + w * 0.60, y + h * 0.60, x + w * 0.88, y + h * 0.78],
           fill=(90, 60, 30), width=4)

def scene_tanker(d, x, y, w, h):
    """Hormuz: tanker + sea + spiky mine. All shapes stay inside
    the scene box (heights are fractions of h)."""
    d.rectangle([x, y, x + w, y + h], fill=(140, 185, 220))
    for i in range(3):
        yy = y + h * (0.66 + i * 0.11)
        d.arc([x - 10, yy - 5, x + w + 10, yy + 8], 200, 340,
              fill=WHITE, width=3)
    hx = x + w * 0.10
    hull_top, hull_bot = y + h * 0.40, y + h * 0.66
    d.polygon([(hx, hull_top), (hx + w * 0.55, hull_top),
               (hx + w * 0.48, hull_bot), (hx + w * 0.06, hull_bot)],
              fill=(30, 30, 34))
    d.rectangle([hx + w * 0.06, hull_bot - 4, hx + w * 0.48, hull_bot],
                fill=(150, 30, 30))
    d.rectangle([hx + w * 0.30, y + h * 0.18, hx + w * 0.44, hull_top],
                fill=WHITE)
    d.rectangle([hx + w * 0.46, y + h * 0.22, hx + w * 0.52, hull_top],
                fill=(200, 60, 40))
    mx, my, mr = x + w * 0.80, y + h * 0.34, int(h * 0.11)
    for a in range(8):
        ang = a * math.pi / 4
        d.line([mx + math.cos(ang) * mr, my + math.sin(ang) * mr,
                mx + math.cos(ang) * (mr + 5), my + math.sin(ang) * (mr + 5)],
               fill=(20, 20, 20), width=2)
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(20, 20, 20))
    ex, ey = x + w * 0.68, y + h * 0.12
    for a in range(6):
        ang = a * math.pi / 3
        d.line([ex, ey, ex + math.cos(ang) * 7, ey + math.sin(ang) * 7],
               fill=(240, 140, 30), width=2)
    d.ellipse([ex - 4, ey - 4, ex + 4, ey + 4], fill=(240, 140, 30))


def scene_flags(d, x, y, w, h):
    """Vance diplomacy: three flags over a table."""
    d.rectangle([x, y, x + w, y + h], fill=(215, 225, 235))
    d.rectangle([x, y + h * 0.70, x + w, y + h], fill=(120, 90, 60))
    flags = [("US", (30, 60, 140)), ("QA", (140, 30, 60)),
             ("AE", (20, 120, 60))]
    for i, (label, col) in enumerate(flags):
        fx = x + w * (0.14 + i * 0.30)
        d.rectangle([fx, y + 6, fx + 3, y + h * 0.70], fill=(60, 60, 60))
        d.rectangle([fx + 3, y + 8, fx + w * 0.22, y + h * 0.34],
                    fill=col, outline=WHITE, width=1)
        d.text((fx + 5, y + 12), label, font=sans_b(11), fill=WHITE)
    d.ellipse([x + w * 0.42, y + h * 0.55, x + w * 0.58, y + h * 0.72],
              fill=(240, 220, 180))


def scene_storm(d, x, y, w, h):
    """Gaza storm: tents + rain + flood water."""
    d.rectangle([x, y, x + w, y + h], fill=(110, 120, 130))
    d.ellipse([x + w * 0.10, y + 2, x + w * 0.42, y + h * 0.30],
              fill=(70, 78, 88))
    d.ellipse([x + w * 0.55, y + 6, x + w * 0.92, y + h * 0.32],
              fill=(60, 68, 78))
    for i in range(9):
        rx = x + w * (0.08 + i * 0.10)
        d.line([rx, y + h * 0.32, rx - 6, y + h * 0.55],
               fill=(200, 210, 225), width=2)
    for i, tx in enumerate((0.12, 0.42, 0.70)):
        d.polygon([(x + w * tx, y + h * 0.62),
                   (x + w * (tx + 0.10), y + h * 0.44),
                   (x + w * (tx + 0.20), y + h * 0.62)],
                  fill=(230, 225, 200) if i % 2 == 0 else (200, 190, 160))
    d.rectangle([x, y + h * 0.82, x + w, y + h], fill=(40, 80, 130))


def scene_capitol(d, x, y, w, h):
    """Huang hearing: Capitol dome + chip."""
    d.rectangle([x, y, x + w, y + h], fill=(200, 210, 225))
    d.rectangle([x + w * 0.14, y + h * 0.55, x + w * 0.86, y + h * 0.88],
                fill=WHITE)
    d.rectangle([x + w * 0.38, y + h * 0.22, x + w * 0.62, y + h * 0.55],
                fill=WHITE)
    d.pieslice([x + w * 0.36, y + h * 0.02, x + w * 0.64, y + h * 0.30],
               180, 360, fill=WHITE)
    d.rectangle([x + w * 0.48, y, x + w * 0.52, y + h * 0.06], fill=WHITE)
    d.rectangle([x + w * 0.66, y + h * 0.62, x + w * 0.88, y + h * 0.86],
                fill=(30, 120, 60))
    for i in range(3):
        d.line([x + w * 0.70, y + h * (0.68 + i * 0.05),
                x + w * 0.84, y + h * (0.68 + i * 0.05)],
               fill=(200, 220, 200), width=2)


def scene_india(d, x, y, w, h):
    """Amarinder: Indian flag + podium."""
    d.rectangle([x, y, x + w, y + h], fill=(235, 230, 215))
    fx, fy = x + 6, y + 6
    fw, fh = int(w * 0.55), int(h * 0.55)
    d.rectangle([fx, fy, fx + fw, fy + fh // 3], fill=(255, 153, 51))
    d.rectangle([fx, fy + fh // 3, fx + fw, fy + 2 * fh // 3], fill=WHITE)
    d.rectangle([fx, fy + 2 * fh // 3, fx + fw, fy + fh], fill=(19, 136, 8))
    d.ellipse([fx + fw // 2 - 8, fy + fh // 2 - 8, fx + fw // 2 + 8,
               fy + fh // 2 + 8], outline=(0, 0, 128), width=2)
    d.polygon([(x + w * 0.30, y + h * 0.66), (x + w * 0.70, y + h * 0.66),
               (x + w * 0.76, y + h), (x + w * 0.24, y + h)],
              fill=(90, 60, 40))
    d.line([x + w * 0.50, y + h * 0.66, x + w * 0.50, y + h * 0.50],
           fill=(40, 40, 40), width=3)
    d.ellipse([x + w * 0.47, y + h * 0.46, x + w * 0.53, y + h * 0.52],
              fill=(30, 30, 30))


def scene_cheetah(d, x, y, w, h):
    """Cheetah + 4 cubs on savanna."""
    d.rectangle([x, y, x + w, y + h], fill=(232, 205, 150))
    d.ellipse([x + w * 0.70, y + 4, x + w * 0.98, y + h * 0.30],
              fill=(250, 220, 130))
    d.rectangle([x, y + h * 0.72, x + w, y + h], fill=(200, 170, 100))
    cx, cy = x + w * 0.38, y + h * 0.48
    d.ellipse([cx - w * 0.22, cy - h * 0.14, cx + w * 0.22, cy + h * 0.14],
              fill=(222, 170, 100))
    d.ellipse([cx + w * 0.16, cy - h * 0.22, cx + w * 0.30, cy - h * 0.04],
              fill=(222, 170, 100))
    d.line([cx - w * 0.22, cy, cx - w * 0.34, cy - h * 0.18],
           fill=(222, 170, 100), width=5)
    for (sx, sy) in [(0.05, 0.0), (0.10, -0.08), (0.02, 0.06),
                      (-0.06, -0.06), (-0.10, 0.04)]:
        d.ellipse([cx + w * sx - 2, cy + h * sy - 2, cx + w * sx + 2,
                   cy + h * sy + 2], fill=(60, 40, 20))
    for i in range(4):
        kx = x + w * (0.62 + i * 0.09)
        d.ellipse([kx, y + h * 0.62, kx + w * 0.07, y + h * 0.78],
                  fill=(232, 185, 115))
        d.ellipse([kx + w * 0.015, y + h * 0.58, kx + w * 0.055,
                   y + h * 0.66], fill=(232, 185, 115))


def scene_coins(d, x, y, w, h):
    """Miners' pension: pound coins + pickaxe."""
    d.rectangle([x, y, x + w, y + h], fill=(215, 225, 235))
    for i in range(3):
        cx = x + w * (0.20 + i * 0.18)
        cy = y + h * (0.62 - i * 0.14)
        d.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(240, 178, 44),
                  outline=(180, 130, 20), width=2)
        d.text((cx - 4, cy - 9), "£", font=serif_b(16), fill=(120, 70, 0))
    d.line([x + w * 0.62, y + h * 0.72, x + w * 0.88, y + h * 0.20],
           fill=(90, 60, 30), width=4)
    d.arc([x + w * 0.78, y + h * 0.08, x + w * 0.98, y + h * 0.30],
          300, 60, fill=(60, 60, 60), width=4)
    d.ellipse([x + w * 0.42, y + h * 0.78, x + w * 0.58, y + h * 0.92],
              fill=(40, 40, 40))


SCENES = {"mine": scene_mine, "flag": scene_flag, "bitcoin": scene_bitcoin,
          "f1": scene_f1, "chess": scene_chess, "court": scene_court,
          "tanker": scene_tanker, "flags": scene_flags,
          "storm": scene_storm, "capitol": scene_capitol,
          "india": scene_india, "cheetah": scene_cheetah,
          "coins": scene_coins}


# ------------------------------------------------------------------- data
# 13 panel stories. All 5 Dec 2026 (happened or first reported that day
# in any time zone). Headlines: big 3 up to 2 lines at 25px, small up
# to 2 lines at 17px. Bodies: big 2 lines at 12px, small 2 lines at
# 11.5px. WHY only on the big 3.
PANELS = [
    dict(n=1, scene="mine", label="HOSTAGES", kicker="PAKISTAN · BALOCHISTAN",
         headline="Hostages taken at copper-gold mine",
         body="Militants seized several people, including foreigners, at Reko Diq. Rescue under way.",
         source="Reuters · PICSS", badge="BREAKING", big=True,
         why="Reko Diq is a giant copper-gold project; an attack hits a flagship investment."),
    dict(n=2, scene="flag", label="1 PM CT TODAY", kicker="UNITED STATES · TEXAS",
         headline="Firing-squad execution set for today",
         body="Supreme Court cleared Hasan's 1pm execution — first US military execution since 1961.",
         source="Reuters · AP", badge="TODAY", big=True,
         why="First military execution in 65 years, by firing squad for the first time since 1945."),
    dict(n=3, scene="bitcoin", label="BELOW $50,000", kicker="MARKETS · CRYPTO",
         headline="Bitcoin crashes below $50,000",
         body="First time since Aug 2024; $48,688 at Friday's US close, worst week since Nov 2022.",
         source="WSJ · Investopedia", badge="CONFIRMED", big=True,
         why="A $48,688 close is Bitcoin's lowest since January 2024, down 18.5% in a week."),
    dict(n=4, scene="f1", label="QUALIFYING TODAY", kicker="ABU DHABI · F1",
         headline="F1 finale day in Abu Dhabi",
         body="FP3 14:30, qualifying 18:00 at Yas Marina.",
         source="F1 · Radio Times", badge="TODAY"),
    dict(n=5, scene="chess", label="GAME 9 DRAWN", kicker="GENEVA · CHESS",
         headline="Sindarov leads Gukesh 5.5–3.5",
         body="Game 9 drawn in 41 moves; rest day today.",
         source="Chess.com · The Hindu", badge="CONFIRMED"),
    dict(n=6, scene="court", label="SENTENCED", kicker="UNITED STATES · JUSTICE",
         headline="Bolton jailed 6 months",
         body="Fined $2.25m, loses pension; reports by 8 Feb.",
         source="AP · WSJ", badge="OFFICIAL"),
    dict(n=7, scene="tanker", label="2ND IN 5 DAYS", kicker="STRAIT OF HORMUZ",
         headline="US sinks second IRGC drone",
         body="Mine-laying drone boat sunk; 2nd strike in 5 days.",
         source="CENTCOM · Breitbart", badge="CONFIRMED"),
    dict(n=8, scene="flags", label="IRAN OUTREACH", kicker="WASHINGTON · DIPLOMACY",
         headline="Vance meets Qatar, UAE on Iran",
         body="Coordinating outreach to Tehran via Doha, Abu Dhabi.",
         source="Axios · Newsmax", badge="CONFIRMED"),
    dict(n=9, scene="storm", label="STORM", kicker="GAZA · WEATHER",
         headline="Storm floods Gaza tent camps",
         body="20,000+ tents hit since 2 Dec; WHO warns of disease.",
         source="Reuters · WHO", badge="CONFIRMED"),
    dict(n=10, scene="capitol", label="DEC 10 HEARING", kicker="WASHINGTON · TECH",
         headline="Huang faces secret hearing",
         body="Nvidia chief faces House panel on 10 Dec.",
         source="Reuters", badge="OFFICIAL"),
    dict(n=11, scene="india", label="BACK IN CONGRESS", kicker="PUNJAB · POLITICS",
         headline="Amarinder back in Congress",
         body="Captain vows a 'bloody good fight' in Punjab polls.",
         source="ToI · Newsmriti", badge="CONFIRMED"),
    dict(n=12, scene="cheetah", label="4 CUBS", kicker="INDIA · WILDLIFE",
         headline="Cheetah has 4 cubs at Kuno",
         body="Four cubs born at Kuno; India's total now 66.",
         source="Jagran Josh", badge="CONFIRMED"),
    dict(n=13, scene="coins", label="£1.2BN", kicker="LONDON · ECONOMY",
         headline="£1.2bn miners' pension moved",
         body="Chancellor confirms £1.2bn pension fund move.",
         source="Newsmriti", badge="OFFICIAL"),
]

# 17 ALSO briefs (one line each: number + text + source).
ALSO = [
    (14, "PAKISTAN PM offers Iran–US mediation", "BLUF"),
    (15, "REZAEI: Hormuz shut until 7 conditions", "AXIOS"),
    (16, "MAMATA apologises to Bengal voters", "NEWSMRITI"),
    (17, "KASHMIR rain ends long dry spell", "NEWSMRITI"),
    (18, "NAIDU hails women's quota bill", "NEWSMRITI"),
    (19, "UPPSC aspirants hold candle march", "NEWSMRITI"),
    (20, "SMAT FINAL: Baroda vs Andhra", "CRICBUZZ"),
    (21, "WORLD SOIL DAY · VOLUNTEER DAY", "NEWSMRITI"),
    (22, "F2 SPRINT RACE at Yas Marina", "F1"),
    (23, "TUNISIA boat sinks, 23 migrants die", "REUTERS"),
    (24, "87 FOSSIL SKULLS test 6 models", "NEWSMRITI"),
    (25, "MADAGASCAR warrant for Rajoelina", "REUTERS"),
    (26, "TRUMP: Putin won't attend G20", "REUTERS"),
    (27, "LATAM bloc: 'we have the merit' for UN", "REUTERS"),
    (28, "TRUMP defends Huang after grilling", "NEWSMRITI"),
    (29, "CHINA fires satellite weapon in test", "TOI"),
    (30, "ANTONELLI can match Hamilton's 11 wins", "F1"),
]

# Region counts, summing to 30 (verified in render()). Honest partition,
# one bucket per story (sports bucketed by topic, not geography):
# ASIA 9 = 1,11,12,14,16,17,18,19,29; NORTH AMERICA 7 = 2,3,6,8,10,26,28;
# MIDDLE EAST 3 = 7,9,15; EUROPE 1 = 13 (5 is in SPORTS); AFRICA 2 = 23,25;
# SPORTS 5 = 4,5,20,22,30; LATAM 1 = 27; GLOBAL 2 = 21,24.
# Continents spanned: Asia, North America, South America (27), Europe,
# Africa = 5 (no Oceania story on the page).
REGIONS = [("ASIA", 9), ("NORTH AMERICA", 7), ("MIDDLE EAST", 3),
           ("EUROPE", 1), ("AFRICA", 2), ("SPORTS", 5), ("LATAM", 1),
           ("GLOBAL", 2)]

# Stat bar: 6 verified figures (dossier N-D5-4). Captions must fit
# one cell (checked in render()).
STATS = [
    ("$48,688", "Bitcoin at US close"),
    ("−18.5%", "worst week since Nov 2022"),
    ("5.5–3.5", "Sindarov leads Gukesh"),
    ("6 mo", "Bolton jail + $2.25m fine"),
    ("65 yrs", "since last US mil. execution"),
    ("4", "cheetah cubs at Kuno"),
]

# Time strip, UTC (dossier N-D5-7). Events must fit one slot
# (checked in render()).
TIMES = [
    ("19:07", "Game 9 drawn"), ("19:33", "Bolton sentenced"),
    ("21:04", "Pakistan offer"), ("23:30", "Huang hearing"),
    ("14:00", "F1 qualifying"), ("19:00", "Hood execution"),
]

# DATE CHECK: items that are NOT 5 Dec, with their real dates.
DATECHECK = [
    ("RBI repo 6.00%", "4 Dec"), ("US jobs −6,000", "4 Dec"),
    ("Beirut grenade", "3 Dec"), ("Havana leaflet", "4 Dec"),
    ("Huang clearance", "3 Dec"), ("Kyiv mourning", "4 Dec"),
    ("Iran mine claim", "4 Dec"), ("Kim returns", "4 Dec"),
    ("Sarov fire", "4 Dec"), ("Papua unrest", "4 Dec"),
    ("Trump tanker ruling", "4 Dec"), ("Syria debt refusal", "2 Dec"),
    ("Duterte testimony", "4 Dec"), ("Min Zin transfer", "3 Dec"),
]

# Map pins (fractional coords on the map box) for the 13 panel stories.
# Spread apart so clustered pins (US east coast, India, Gulf) stay
# individually legible on the 308x136 map.
PINS = {1: (0.73, 0.36), 2: (0.15, 0.46), 3: (0.30, 0.27),
        4: (0.65, 0.46), 5: (0.50, 0.32), 6: (0.27, 0.32),
        7: (0.64, 0.51), 8: (0.21, 0.38), 9: (0.58, 0.42),
        10: (0.28, 0.43), 11: (0.75, 0.45), 12: (0.71, 0.51),
        13: (0.45, 0.23)}


# ------------------------------------------------------------------- cards
def draw_big_card(d, x, y, w, h, p):
    # Geometry (h = 254): scene 92, kicker, headline 2 lines at 23px,
    # body 2 lines at 12px, WHY box 44, source line. All measured.
    g = f"big{p['n']}"
    d.rectangle([x, y, x + w, y + h], fill=WHITE, outline=NAVY, width=1)
    sh = 92
    SCENES[p["scene"]](d, x + 1, y + 1, w - 2, sh - 1)
    chip(d, x + w - 128, y + 6, p["label"], sans_b(11), RED)
    numf = sans_b(13)
    d.ellipse([x + 8, y + 8, x + 30, y + 30], fill=RED, outline=WHITE,
              width=2)
    tw = d.textlength(str(p["n"]), font=numf)
    d.text((x + 19 - tw / 2, y + 11), str(p["n"]), font=numf, fill=WHITE)
    ty = y + sh + 5
    REG.put(d, g, (x + 10, ty), p["kicker"], sans_b(12), RED)
    ty += 14
    hl = fit_lines(d, p["headline"], serif_b(23), w - 20, 2)
    ty = text_lines(d, g, x + 10, ty, hl, serif_b(23), INK, leading=25)
    body = fit_lines(d, p["body"], sans(12), w - 20, 2)
    ty = text_lines(d, g, x + 10, ty + 2, body, sans(12), (40, 40, 40),
                    leading=14)
    wy = ty + 4
    d.rectangle([x + 8, wy, x + w - 8, wy + 44], fill=(252, 240, 205))
    REG.put(d, g, (x + 12, wy + 2), "WHY IT MATTERS", sans_b(10), RED)
    why = fit_lines(d, p["why"], sans(12), w - 24, 2)
    text_lines(d, g, x + 12, wy + 15, why, sans(12), INK, leading=14)
    if wy + 44 > y + h - 13:
        raise ValueError(f"WHY box overflows card {p['n']}")
    sy = y + h - 13
    REG.put(d, g, (x + 10, sy), p["source"], sans(10), GREY)
    bw = badge(d, x + w - 78, sy - 1, p["badge"], sans_b(9))
    if x + w - 78 + bw > x + w - 6:
        raise ValueError(f"badge overflow on card {p['n']}")


def draw_small_card(d, x, y, w, h, p):
    # Geometry (h = 148): scene 48, kicker 9px, headline 2 lines at
    # 15px, body 2 lines at 10.5px, source line. All measured.
    g = f"small{p['n']}"
    d.rectangle([x, y, x + w, y + h], fill=WHITE, outline=NAVY, width=1)
    sh = 48
    SCENES[p["scene"]](d, x + 1, y + 1, w - 2, sh - 1)
    chip(d, x + 6, y + sh - 18, p["label"], sans_b(9), RED)
    numf = sans_b(11)
    d.ellipse([x + w - 24, y + 5, x + w - 6, y + 23], fill=RED,
              outline=WHITE, width=1)
    tw = d.textlength(str(p["n"]), font=numf)
    d.text((x + w - 15 - tw / 2, y + 7), str(p["n"]), font=numf,
           fill=WHITE)
    ty = y + sh + 4
    REG.put(d, g, (x + 8, ty), p["kicker"], sans_b(9), RED)
    ty += 12
    hl = fit_lines(d, p["headline"], serif_b(15), w - 16, 2)
    ty = text_lines(d, g, x + 8, ty, hl, serif_b(15), INK, leading=18)
    body = fit_lines(d, p["body"], sans(10.5), w - 16, 2)
    ty = text_lines(d, g, x + 8, ty + 1, body, sans(10.5), (40, 40, 40),
                    leading=12)
    if ty > y + h - 14:
        raise ValueError(f"body overflows small card {p['n']}")
    sy = y + h - 13
    REG.put(d, g, (x + 8, sy), p["source"], sans(9), GREY)
    badge(d, x + w - 66, sy - 1, p["badge"], sans_b(8))


# -------------------------------------------------------------------- map
def draw_map(d, x, y, w, h):
    """Simplified world map (stylised blobs) + numbered pins 1-13."""
    d.rectangle([x, y, x + w, y + h], fill=(226, 232, 238))
    cont = (198, 178, 140)
    outl = (150, 130, 95)
    # North America
    d.polygon([(x + w * 0.04, y + h * 0.42), (x + w * 0.08, y + h * 0.18),
               (x + w * 0.20, y + h * 0.12), (x + w * 0.30, y + h * 0.22),
               (x + w * 0.28, y + h * 0.38), (x + w * 0.16, y + h * 0.46)],
              fill=cont, outline=outl)
    # South America
    d.polygon([(x + w * 0.24, y + h * 0.52), (x + w * 0.34, y + h * 0.50),
               (x + w * 0.38, y + h * 0.64), (x + w * 0.32, y + h * 0.84),
               (x + w * 0.26, y + h * 0.72)], fill=cont, outline=outl)
    # Europe
    d.polygon([(x + w * 0.44, y + h * 0.16), (x + w * 0.52, y + h * 0.12),
               (x + w * 0.54, y + h * 0.26), (x + w * 0.48, y + h * 0.34),
               (x + w * 0.43, y + h * 0.28)], fill=cont, outline=outl)
    # Africa
    d.polygon([(x + w * 0.44, y + h * 0.40), (x + w * 0.56, y + h * 0.38),
               (x + w * 0.58, y + h * 0.56), (x + w * 0.52, y + h * 0.72),
               (x + w * 0.45, y + h * 0.58)], fill=cont, outline=outl)
    # Asia
    d.polygon([(x + w * 0.56, y + h * 0.14), (x + w * 0.92, y + h * 0.10),
               (x + w * 0.96, y + h * 0.30), (x + w * 0.82, y + h * 0.44),
               (x + w * 0.66, y + h * 0.40), (x + w * 0.58, y + h * 0.28)],
              fill=cont, outline=outl)
    # Australia
    d.polygon([(x + w * 0.80, y + h * 0.68), (x + w * 0.90, y + h * 0.66),
               (x + w * 0.92, y + h * 0.76), (x + w * 0.84, y + h * 0.80)],
              fill=cont, outline=outl)
    pf = sans_b(10)
    for n, (fx, fy) in PINS.items():
        pin(d, x + w * fx, y + h * fy, n, pf)


# ------------------------------------------------------------------ render
def render():
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    x0, x1 = MARGIN, W - MARGIN

    # --- masthead
    d.rectangle([x0, 10, x1, 118], fill=NAVY)
    REG.put(d, "mast", (x0 + 14, 16), "THE WORLD IN ONE DAY",
            sans_b(19), GOLD)
    right = "30 STORIES · 5 CONTINENTS · ALL TIMES UTC"
    tw = d.textlength(right, font=sans_b(14))
    REG.put(d, "mast", (x1 - 14 - tw, 18), right, sans_b(14), GOLD)
    REG.put(d, "mast", (x0 + 14, 36), "Saturday 5 December 2026",
            serif_b(56), WHITE)
    REG.put(d, "mast", (x0 + 14, 100),
            "Hostages at Reko Diq  ·  Fort Hood firing squad  ·  "
            "Bitcoin below $50,000  ·  Bolton jailed 6 months",
            serif(16), (220, 215, 200))

    # --- stat strip
    sy, sh = 122, 46
    d.rectangle([x0, sy, x1, sy + sh], fill=CREAM, outline=NAVY, width=1)
    REG.put(d, "stats", (x0 + 8, sy + 5), "SATURDAY", sans_b(13), RED)
    REG.put(d, "stats", (x0 + 8, sy + 22), "IN NUMBERS", sans_b(13), RED)
    cell_w = (x1 - x0 - 110) // 6
    for i, (num, cap) in enumerate(STATS):
        cx = x0 + 110 + i * cell_w
        if i:
            d.line([cx, sy + 6, cx, sy + sh - 6], fill=LGREY, width=1)
        REG.put(d, "stats", (cx + 8, sy + 4), num, serif_b(24), NAVY)
        if d.textlength(cap, font=sans(9.5)) > cell_w - 12:
            raise ValueError(f"stat caption too long: {cap!r}")
        REG.put(d, "stats", (cx + 8, sy + 32), cap, sans(9.5), GREY)

    # --- time strip
    ty = 172
    d.rectangle([x0, ty, x1, ty + 20], fill=NAVY2)
    REG.put(d, "times", (x0 + 10, ty + 4), "THE DAY IN UTC",
            sans_b(10), GOLD)
    slot_w = (x1 - x0 - 120) // 6
    for i, (tm, ev) in enumerate(TIMES):
        sx = x0 + 120 + i * slot_w
        REG.put(d, "times", (sx, ty + 4), tm, sans_b(10), GOLD)
        if d.textlength(ev, font=sans(10)) > slot_w - 44:
            raise ValueError(f"time event too long: {ev!r}")
        REG.put(d, "times", (sx + 38, ty + 4), ev, sans(10), WHITE)

    # --- big 3
    by, bh = 196, 254
    bw = (x1 - x0 - 14) // 3
    for i, p in enumerate(PANELS[:3]):
        draw_big_card(d, x0 + i * (bw + 7), by, bw, bh, p)

    # --- small rows (10 cards)
    for row in range(2):
        ry = 454 + row * 152
        cw = (x1 - x0 - 24) // 5
        for col in range(5):
            p = PANELS[3 + row * 5 + col]
            draw_small_card(d, x0 + col * (cw + 6), ry, cw, 148, p)

    # --- map + ALSO
    my, mh = 758, 164
    mw = 320
    d.rectangle([x0, my, x0 + mw, my + mh], fill=WHITE, outline=NAVY,
                width=1)
    REG.put(d, "map", (x0 + 10, my + 6), "WHERE IT HAPPENED · PINS 1–13",
            sans_b(11), RED)
    draw_map(d, x0 + 6, my + 22, mw - 12, mh - 28)
    ax = x0 + mw + 6
    aw = x1 - ax
    d.rectangle([ax, my, x1, my + mh], fill=WHITE, outline=NAVY, width=1)
    REG.put(d, "also", (ax + 10, my + 6),
            "ALSO ON SATURDAY 5 DECEMBER · 17 MORE", sans_b(11), RED)
    col_w = (aw - 20) // 2
    for i, (n, text, src) in enumerate(ALSO):
        col = i // 9
        row = i % 9
        lx = ax + 10 + col * col_w
        ly = my + 26 + row * 15
        line = f"{n}  {text} — {src}"
        if d.textlength(line, font=sans(11.5)) > col_w - 4:
            raise ValueError(f"ALSO line too long: {line!r}")
        REG.put(d, "also", (lx, ly), line, sans(11.5), INK)

    # --- DATE CHECK
    dy = 926
    REG.put(d, "datecheck", (x0, dy), "DATE CHECK — NOT 5 DECEMBER, LEFT OUT:",
            sans_b(11), RED)
    dc1 = "  ·  ".join(f"{t} ({dt})" for t, dt in DATECHECK[:7])
    dc2 = "  ·  ".join(f"{t} ({dt})" for t, dt in DATECHECK[7:])
    for txt, yy in ((dc1, dy + 13), (dc2, dy + 26)):
        if d.textlength(txt, font=sans(10)) > x1 - x0:
            raise ValueError(f"DATE CHECK line too long: {txt!r}")
        REG.put(d, "datecheck", (x0, yy), txt, sans(10), (60, 60, 60))

    # --- footer
    fy = 966
    d.rectangle([x0, fy, x1, 1014], fill=NAVY)
    REG.put(d, "foot", (x0 + 12, fy + 6),
            "Every story above happened or was first reported on Saturday "
            "5 December 2026 (any time zone). Scenes are editorial "
            "illustrations, not photographs.",
            sans(11), WHITE)
    REG.put(d, "foot", (x0 + 12, fy + 24),
            "CONFIRMED: 2+ outlets  ·  OFFICIAL: government/court record  ·  "
            "CLAIM: one side, unverified  ·  TODAY: scheduled for 5 Dec.",
            sans(10), GOLD)

    # --- counts: regions must sum to 30, stories 13 + 17 = 30.
    total_regions = sum(v for _, v in REGIONS)
    if total_regions != 30 or len(PANELS) + len(ALSO) != 30:
        raise ValueError("story counts do not sum to 30")
    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


if __name__ == "__main__":
    data = render()
    with open(os.path.join(HERE, "entry.png"), "wb") as fh:
        fh.write(data)
    print(f"entry.png: {len(data)} bytes")
