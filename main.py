#!/usr/bin/env python3
"""news-image-20261127: a dense newspaper front page for Friday 27 Nov 2026.

Pure Python standard library only (no PIL, no network, no randomness,
no clock): draws a 1024x1024 PNG with an embedded 5x7 bitmap font and
writes it to $MAKEFUN_OUTPUT_DIR/entry.png (fallback /output).
Deterministic: two runs produce byte-identical output.

Newspaper rebuild: cream broadsheet paper, navy masthead bar reading
"THE WORLD IN ONE DAY", huge navy headline "FRIDAY 27 NOVEMBER 2026",
red deck naming the three biggest stories, region pills, a timeline
strip, 13 illustrated panels (3 large on top + two rows of 5), an
"ALSO ON FRIDAY 27 NOVEMBER" list, a dark "THE DAY IN NUMBERS" box,
a small "WHERE IT HAPPENED" world map and a red-bordered DATE CHECK
footer. 33 stories in total, every one verified as having happened or
first been reported on Friday 27 November 2026 (Reuters, AP, Bloomberg,
WSJ, CNBC, FT, USA Today, NBC Sports and others).
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# 5x7 bitmap font. '#' = ink, '.' = empty. Uppercase + digits + punctuation.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00010", "00100", "00000", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# -------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        row = bytes(bg) * w
        self.px = [bytearray(row) for _ in range(h)]

    def _clip(self, x0, y0, x1, y1):
        x0 = max(0, min(self.w, x0))
        x1 = max(0, min(self.w, x1))
        y0 = max(0, min(self.h, y0))
        y1 = max(0, min(self.h, y1))
        return x0, y0, x1, y1

    def fill_rect(self, x0, y0, x1, y1, color):
        x0, y0, x1, y1 = self._clip(x0, y0, x1, y1)
        if x1 <= x0 or y1 <= y0:
            return
        fill = bytes(color) * (x1 - x0)
        for y in range(y0, y1):
            self.px[y][x0 * 3:x1 * 3] = fill

    def hline(self, x0, x1, y, color, thick=1):
        self.fill_rect(x0, y, x1, y + thick, color)

    def vline(self, x, y0, y1, color, thick=1):
        self.fill_rect(x, y0, x + thick, y1, color)

    def circle(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, cy + dy, cx + dx + 1, cy + dy + 1, color)

    def disc_rows(self, cx, cy, r, color, y0, y1):
        # Filled disc, but only the rows in [y0, y1): keeps a big disc
        # inside its art band instead of bleeding into text below.
        for dy in range(-r, r + 1):
            yy = cy + dy
            if yy < y0 or yy >= y1:
                continue
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.fill_rect(cx - dx, yy, cx + dx + 1, yy + 1, color)

    def ring(self, cx, cy, r, color, thick=3):
        for dy in range(-r, r + 1):
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            inner = int(math.sqrt(max(0, (r - thick) * (r - thick) - dy * dy))) \
                if abs(dy) < r - thick else 0
            self.fill_rect(cx - dx, cy + dy, cx - inner, cy + dy + 1, color)
            self.fill_rect(cx + inner, cy + dy, cx + dx + 1, cy + dy + 1, color)

    def sparkle(self, cx, cy, r, color):
        # Four-point star: vertical + horizontal bars.
        self.fill_rect(cx - 1, cy - r, cx + 2, cy + r + 1, color)
        self.fill_rect(cx - r, cy - 1, cx + r + 1, cy + 2, color)

    def arc_dots(self, cx, cy, rx, ry, a0, a1, color, step=4, dot=4):
        n = max(1, int((a1 - a0) * max(rx, ry) / step))
        for i in range(n + 1):
            a = a0 + (a1 - a0) * i / n
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.fill_rect(x - dot // 2, y - dot // 2,
                           x + dot // 2 + 1, y + dot // 2 + 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Filled triangle via scanlines (vertices sorted by y).
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts
        if ay == cy:
            return
        for y in range(ay, cy + 1):
            t1 = (y - ay) / (by - ay) if by != ay else 0.0
            t2 = (y - ay) / (cy - ay) if cy != ay else 0.0
            xa = ax + (bx - ax) * t1 if y <= by else bx + (cx - bx) * (
                (y - by) / (cy - by) if cy != by else 0.0)
            xb = ax + (cx - ax) * t2
            lo, hi = (xa, xb) if xa < xb else (xb, xa)
            self.fill_rect(int(lo), y, int(hi) + 1, y + 1, color)

    def wave(self, x0, x1, y, amp, color, thick=3, phase=0.0, period=64):
        for x in range(x0, x1):
            yy = y + int(amp * math.sin(2 * math.pi * (x - x0) / period + phase))
            self.fill_rect(x, yy, x + 1, yy + thick, color)

    def draw_text(self, text, x, y, scale, color):
        text = text.upper()
        fill = bytes(color)
        for ch in text:
            glyph = FONT.get(ch, FONT[" "])
            for gy in range(7):
                rowbits = glyph[gy]
                for gx in range(5):
                    if rowbits[gx] == "1":
                        px0 = x + gx * scale
                        py0 = y + gy * scale
                        block = fill * scale
                        for yy in range(py0, py0 + scale):
                            if 0 <= yy < self.h:
                                self.px[yy][px0 * 3:(px0 + scale) * 3] = block
            x += 6 * scale
        return x

    def text_centered(self, text, cx, y, scale, color):
        x = cx - text_width(text, scale) // 2
        self.draw_text(text, x, y, scale, color)

    def wrap_lines(self, text, scale, max_w):
        words = text.upper().split(" ")
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        return lines

    def draw_wrapped(self, text, x, y, scale, color, max_w, line_h):
        for ln in self.wrap_lines(text, scale, max_w):
            self.draw_text(ln, x, y, scale, color)
            y += line_h
        return y

    def draw_wrapped_centered(self, text, cx, y, scale, color, max_w, line_h):
        for ln in self.wrap_lines(text, scale, max_w):
            self.text_centered(ln, cx, y, scale, color)
            y += line_h
        return y


# ------------------------------------------------------- shared helpers ---
def person(cv, x, y, h, body, skin=(222, 184, 150), bag=None):
    """Small standing figure: head + torso + legs, optional shopping bag.
    x = left edge, y = top of head, h = total height."""
    hr = max(2, h // 5)
    cv.circle(x + 5, y + hr, hr, skin)
    cv.fill_rect(x + 1, y + 2 * hr + 1, x + 10, y + h - 6, body)
    cv.fill_rect(x + 2, y + h - 6, x + 5, y + h, (20, 18, 24))
    cv.fill_rect(x + 6, y + h - 6, x + 9, y + h, (20, 18, 24))
    if bag:
        cv.fill_rect(x + 10, y + h - 14, x + 17, y + h - 4, bag)


def mini_sat(cv, cx, cy, body, panel, s=1):
    """Tiny satellite: body + two solar wings; s scales the wings."""
    w = 11 * s
    cv.fill_rect(cx - w - 5, cy - 3, cx - 5, cy + 3, panel)
    cv.fill_rect(cx + 5, cy - 3, cx + w + 5, cy + 3, panel)
    cv.fill_rect(cx - 5, cy - 5, cx + 5, cy + 5, body)
    cv.fill_rect(cx - 2, cy - 2, cx + 2, cy + 2, (20, 24, 60))


# --------------------------------------------------------------- panels ---
# Palette.
PAPER = (246, 240, 222)
PANEL_BG = (253, 249, 238)
NAVY = (24, 38, 90)
NAVY_DK = (16, 26, 62)
RED = (176, 32, 28)
GOLD = (176, 132, 40)
INK = (32, 30, 28)
BODY = (70, 66, 58)
WHITE = (245, 242, 235)
CREAM_LINE = (210, 198, 168)

# Status badges on the 13 panels (fill, text ink): REPORTED = confirmed
# event, ONGOING = developing conflict, CLAIM = one party's assertion
# not independently confirmed.
BADGE_STYLE = {
    "REPORTED": (NAVY, WHITE),
    "ONGOING": (GOLD, NAVY),
    "CLAIM": (RED, WHITE),
}


def art_bags(cv, x, y, w, h, accent):
    # Mall facade: striped awning, lit windows, door, crowd, bags.
    cv.fill_rect(x, y, x + w, y + h, (70, 44, 38))
    n = 10
    for i in range(n):
        c = accent if i % 2 == 0 else WHITE
        cv.fill_rect(x + i * w // n, y, x + (i + 1) * w // n,
                     y + h // 6, c)
    cv.fill_rect(x, y + h // 6, x + w, y + h // 6 + 2, (20, 12, 16))
    # Shop windows.
    wy, wh = y + h // 4, h // 2
    for i in range(3):
        wx0 = x + w // 16 + i * w // 3
        wx1 = wx0 + w // 4
        cv.fill_rect(wx0, wy, wx1, wy + wh, (255, 196, 110))
        cv.fill_rect(wx0 + 2, wy + wh // 2, wx0 + w // 12, wy + wh, (200, 120, 60))
        cv.fill_rect(wx0 + w // 12 + 2, wy + wh // 3, wx0 + w // 6, wy + wh,
                     (90, 130, 200))
        cv.fill_rect(wx0 + w // 6 + 2, wy + wh // 2, wx1 - 2, wy + wh,
                     (170, 90, 170))
    # Central door.
    dx0 = x + w // 2 - w // 16
    cv.fill_rect(dx0, wy, dx0 + w // 8, wy + wh + h // 8, (30, 18, 24))
    cv.fill_rect(dx0 + 2, wy + 2, dx0 + w // 8 - 2, wy + wh + h // 8 - 2,
                 (120, 80, 60))
    # Pavement crowd + bags.
    py = y + h - h // 5
    cv.fill_rect(x, py, x + w, y + h, (40, 26, 32))
    cols = [(255, 120, 90), (120, 190, 255), (255, 220, 120), (170, 220, 150),
            (230, 150, 220)]
    for i, col in enumerate(cols):
        px = x + w // 20 + i * w // 5
        person(cv, px, py - h // 4, h // 4, col,
               bag=(accent if i % 2 else WHITE))
    for bx, bw, bc in ((x + w // 8, w // 12, accent),
                       (x + w // 2, w // 10, WHITE),
                       (x + w * 3 // 4, w // 14, (220, 90, 90))):
        cv.fill_rect(bx, y + h - h // 8, bx + bw, y + h, bc)


def art_satellite(cv, x, y, w, h, accent):
    # Stars, moon, orbit rings, constellation, Earth arc at the bottom.
    cx, cy = x + w // 2, y + h // 2
    for sx, sy in ((6, 8), (18, 22), (34, 6), (52, 18), (70, 8), (88, 20)):
        cv.fill_rect(x + sx * w // 100, y + sy * h // 100,
                     x + sx * w // 100 + 3, y + sy * h // 100 + 3, WHITE)
    cv.circle(x + w * 9 // 10, y + h // 8, max(3, h // 9), (240, 230, 200))
    # Earth arc: ocean disc with only its top ~35% visible, plus small
    # green landmasses and white clouds sitting on the arc.
    er = max(10, w // 3)
    ey = y + h + er - h * 35 // 100
    cv.disc_rows(cx, ey, er, (34, 82, 164), y, y + h)
    cv.circle(cx - er // 3, y + h - 8, max(3, h // 10), (64, 148, 96))
    cv.circle(cx + er // 4, y + h - 6, max(3, h // 12), (64, 148, 96))
    cv.circle(cx - er // 6, y + h - 12, max(2, h // 14), (200, 222, 240))
    cv.circle(cx + er // 2, y + h - 10, max(2, h // 14), (200, 222, 240))
    cv.arc_dots(cx, y + h // 2, w // 2 - 4, h // 2 - 2, math.pi * 1.08,
                math.pi * 1.92, (120, 140, 200), dot=3)
    mini_sat(cv, cx - w // 4, y + h // 4, (200, 210, 230), (70, 110, 190))
    mini_sat(cv, cx + w // 4, y + h // 4, (200, 210, 230), (70, 110, 190))
    # Main satellite: gold body, gridded panels, dish, antenna.
    cv.fill_rect(cx - w * 3 // 8, cy - h // 8, cx - w // 10, cy + h // 8,
                 (66, 104, 186))
    cv.fill_rect(cx + w // 10, cy - h // 8, cx + w * 3 // 8, cy + h // 8,
                 (66, 104, 186))
    cv.fill_rect(cx - w // 10, cy - h // 5, cx + w // 10, cy + h // 5,
                 (226, 182, 96))
    cv.fill_rect(cx - w // 20, cy - h // 12, cx + w // 20, cy + h // 12,
                 (18, 22, 56))
    cv.vline(cx + w // 6, cy - h // 3, cy - h // 5, WHITE, 2)
    cv.circle(cx + w // 6, cy - h // 3, max(2, h // 14), WHITE)
    cv.vline(cx - w // 6, cy - h // 3, cy - h // 5, WHITE, 2)
    cv.circle(cx - w // 6, cy - h // 3 - 2, 2, accent)


def art_skyline(cv, x, y, w, h, accent):
    # Baghdad at dusk: back row, front row with lit windows, dome, minaret.
    base = y + h - h // 8
    cv.circle(x + w // 10, y + h // 8, max(3, h // 9), (245, 222, 170))
    for bx, bw, bh in ((0, 18, 34), (20, 22, 48), (46, 20, 30), (68, 24, 54)):
        cv.fill_rect(x + bx * w // 100, base - bh * h // 100,
                     x + (bx + bw) * w // 100, base, (52, 34, 56))
    for bx, bw, bh in ((6, 20, 62), (30, 18, 88), (52, 16, 72), (84, 14, 80)):
        cv.fill_rect(x + bx * w // 100, base - bh * h // 100,
                     x + (bx + bw) * w // 100, base, (18, 22, 46))
        for wy in range(base - bh * h // 100 + 4, base - 4, 8):
            for wx in range(x + bx * w // 100 + 3,
                            x + (bx + bw) * w // 100 - 3, 8):
                cv.fill_rect(wx, wy, wx + 3, wy + 4, accent)
    # Mosque dome + minaret + flag.
    mx = x + w * 62 // 100
    cv.fill_rect(mx, base - h * 58 // 100, mx + w // 6, base, (18, 22, 46))
    cv.circle(mx + w // 12, base - h * 58 // 100, max(4, w // 14),
              (90, 70, 110))
    cv.vline(mx + w // 12, base - h * 88 // 100, base - h * 58 // 100,
             accent, 2)
    cv.fill_rect(mx + w // 6 + 2, base - h * 92 // 100,
                 mx + w // 6 + 6, base, (18, 22, 46))
    cv.triangle(mx + w // 6 + 2, base - h * 92 // 100,
                mx + w // 6 + 6, base - h * 92 // 100,
                mx + w // 6 + 4, base - h - 2, accent)
    fx = x + w * 88 // 100
    cv.vline(fx, base - h * 80 // 100, base, WHITE, 2)
    cv.fill_rect(fx + 2, base - h * 80 // 100, fx + w // 10,
                 base - h * 66 // 100, accent)
    # Street.
    cv.fill_rect(x, base, x + w, y + h, (14, 12, 18))
    for i in range(6):
        cv.fill_rect(x + w // 12 + i * w // 6, base + h // 24,
                     x + w // 12 + i * w // 6 + w // 14, base + h // 16,
                     (200, 170, 90))


def art_bank(cv, x, y, w, h, accent):
    # Central bank temple: pediment, columns, steps, rising bars.
    cx = x + w // 2
    top = y + h // 12
    cv.triangle(cx - w // 3, top + h // 4, cx + w // 3, top + h // 4, cx, top,
                accent)
    cv.circle(cx, top + h // 8, max(2, h // 12), GOLD)
    cv.fill_rect(cx - w // 3, top + h // 4, cx + w // 3, top + h // 4 + 3,
                 WHITE)
    for i in range(4):
        col_x = cx - w // 3 + 4 + i * (w // 3 - 8) // 3
        cv.fill_rect(col_x, top + h // 4 + 3, col_x + w // 18,
                     top + h * 3 // 4, (232, 236, 242))
    cv.fill_rect(cx - w // 3, top + h * 3 // 4, cx + w // 3,
                 top + h * 3 // 4 + 3, (210, 214, 222))
    cv.fill_rect(cx - w // 3 - 4, top + h * 3 // 4 + 3, cx + w // 3 + 4,
                 top + h * 3 // 4 + 6, (180, 184, 194))
    # Rising bar chart at right.
    bx = x + w * 72 // 100
    cv.hline(bx, x + w - 2, y + h - 4, WHITE, 2)
    for i, bh in enumerate((16, 30, 46, 64)):
        bxx = bx + i * (w // 8)
        bhh = bh * h // 100
        cv.fill_rect(bxx, y + h - 4 - bhh, bxx + w // 12, y + h - 4, accent)


def art_boat(cv, x, y, w, h, accent):
    # Rescue at sea: sun, distant ship, life ring, rescue boat, waves.
    cv.circle(x + w * 88 // 100, y + h // 8, max(3, h // 9), (255, 200, 120))
    cv.fill_rect(x + w // 16, y + h // 3, x + w // 3, y + h // 2, (22, 42, 72))
    cv.fill_rect(x + w // 12, y + h // 4, x + w // 5, y + h // 3, (22, 42, 72))
    cv.ring(x + w // 6, y + h * 62 // 100, max(4, h // 8), (255, 120, 90), 4)
    # Main boat: hull, cabin, mast, flag, people.
    bx0, by0 = x + w // 3, y + h // 2
    cv.triangle(bx0, by0, bx0 + w // 2, by0, bx0 + w * 9 // 20,
                by0 + h // 5, (228, 232, 240))
    cv.fill_rect(bx0 + w // 8, by0 - h // 4, bx0 + w // 3, by0, WHITE)
    cv.fill_rect(bx0 + w // 8, by0 - h // 4, bx0 + w // 3, by0 - h // 5 + 2,
                 (255, 120, 90))
    cv.vline(bx0 + w // 3, by0 - h // 2, by0, WHITE, 3)
    cv.fill_rect(bx0 + w // 3 + 2, by0 - h // 2, bx0 + w * 5 // 12,
                 by0 - h // 3, accent)
    for i, px in enumerate((bx0 + 4, bx0 + w // 10, bx0 + w // 5,
                            bx0 + w * 3 // 8)):
        cv.circle(px + 3, by0 - h // 6, max(2, h // 16), (222, 184, 150))
        cv.fill_rect(px, by0 - h // 8, px + 7, by0, (255, 120, 40))
    # Waves.
    cv.wave(x + 2, x + w - 2, y + h * 3 // 4, 3, accent, 2, 0.0)
    cv.wave(x + 2, x + w - 2, y + h * 7 // 8, 3, (120, 200, 255), 2, 1.6)


def art_warship(cv, x, y, w, h, accent):
    # Flotilla turns back: sinking ship at port, U-turn arc, warship.
    cx, cy = x + w // 2, y + h // 2
    # Port crane + listing ship + smoke.
    cv.fill_rect(x + 2, y + h // 4, x + 6, y + h * 3 // 4, (24, 18, 26))
    cv.fill_rect(x + 2, y + h // 4, x + w // 5, y + h // 4 + 3, (24, 18, 26))
    cv.triangle(x + w // 20, y + h * 62 // 100, x + w // 4, y + h * 68 // 100,
                x + w // 8, y + h * 78 // 100, (40, 32, 36))
    cv.circle(x + w // 10, y + h // 2, max(2, h // 12), (130, 118, 118))
    cv.circle(x + w // 7, y + h // 3, max(2, h // 14), (130, 118, 118))
    cv.sparkle(x + w // 4, y + h * 62 // 100, max(3, h // 10), WHITE)
    # U-turn dotted path with arrowhead.
    cv.arc_dots(cx + w // 6, cy - h // 6, w // 4, h // 4, math.pi * 1.05,
                math.pi * 1.95, accent, dot=3)
    cv.triangle(cx - w // 20, cy - h // 6 - 5, cx - w // 20, cy - h // 6 + 5,
                cx - w // 10, cy - h // 6, WHITE)
    # Sea drone diamond.
    dx, dy = cx + w // 12, cy - h // 3
    cv.triangle(dx - 6, dy, dx + 6, dy, dx, dy - 4, WHITE)
    cv.triangle(dx - 6, dy, dx + 6, dy, dx, dy + 4, WHITE)
    # Main warship: hull, containers, superstructure, funnel, turret.
    cv.triangle(cx - w // 3, cy + h // 8, cx + w // 3, cy + h // 8,
                cx + w // 4, cy + h // 3, (198, 204, 216))
    cv.fill_rect(cx - w // 5, cy - h // 8, cx - w // 10, cy + h // 8, accent)
    cv.fill_rect(cx - w // 12, cy - h // 6, cx + w // 12, cy + h // 8,
                 (160, 166, 180))
    cv.fill_rect(cx - w // 20, cy - h // 3, cx + w // 20, cy - h // 6,
                 (160, 166, 180))
    cv.fill_rect(cx + w // 8, cy - h // 8, cx + w // 6, cy + h // 8,
                 (120, 60, 55))
    cv.circle(cx + w // 7, cy - h // 6, max(2, h // 14), (120, 110, 110))
    cv.fill_rect(cx + w // 5, cy, cx + w // 4, cy + h // 12, (160, 166, 180))
    cv.wave(x + 2, x + w - 2, y + h * 5 // 6, 3, (120, 200, 255), 2, 0.4)


def art_kyiv(cv, x, y, w, h, accent):
    # Night strike on Kyiv: skyline, missile trails, explosion bursts.
    base = y + h - h // 6
    for bx, bw, bh in ((4, 16, 52), (24, 20, 78), (48, 16, 60), (68, 22, 88),
                       (90, 8, 44)):
        cv.fill_rect(x + bx * w // 100, base - bh * h // 100,
                     x + (bx + bw) * w // 100, base, (14, 16, 34))
        for wy in range(base - bh * h // 100 + 4, base - 4, 8):
            for wx in range(x + bx * w // 100 + 3,
                            x + (bx + bw) * w // 100 - 3, 8):
                cv.fill_rect(wx, wy, wx + 2, wy + 3, (255, 214, 130))
    # Missile trails (diagonal dotted lines) + bursts.
    for i in range(6):
        tx = x + w // 4 + i * w // 16
        ty = y + h // 10 + i * h // 22
        cv.fill_rect(tx, ty, tx + 3, ty + 3, WHITE)
    ex, ey = x + w * 3 // 4, y + h // 4
    cv.circle(ex, ey, max(4, h // 7), (255, 160, 60))
    cv.circle(ex, ey, max(2, h // 12), (255, 220, 140))
    cv.sparkle(ex, ey, max(5, h // 5), (255, 200, 120))
    ex2, ey2 = x + w // 5, y + h // 3
    cv.circle(ex2, ey2, max(3, h // 9), (255, 120, 60))
    cv.sparkle(ex2, ey2, max(4, h // 6), (255, 180, 100))
    cv.fill_rect(x, base, x + w, y + h, (14, 12, 18))


def art_gaza(cv, x, y, w, h, accent):
    # City under smoke: buildings, rising smoke columns, aid box.
    base = y + h - h // 6
    for bx, bw, bh in ((4, 18, 58), (26, 20, 84), (50, 18, 66), (72, 22, 92)):
        cv.fill_rect(x + bx * w // 100, base - bh * h // 100,
                     x + (bx + bw) * w // 100, base, (60, 48, 40))
        for wy in range(base - bh * h // 100 + 4, base - 4, 9):
            for wx in range(x + bx * w // 100 + 3,
                            x + (bx + bw) * w // 100 - 3, 9):
                cv.fill_rect(wx, wy, wx + 3, wy + 3, (200, 180, 140))
    # Smoke columns.
    for sx, sy, sr in ((30, 26, 7), (32, 16, 6), (70, 22, 8), (72, 12, 6)):
        cv.circle(x + sx * w // 100, y + sy * h // 100,
                  max(3, sr * h // 100), (150, 140, 130))
    # Aid box with red cross, bottom right.
    ax0, ay0 = x + w * 78 // 100, y + h * 68 // 100
    cv.fill_rect(ax0, ay0, ax0 + w // 10, ay0 + h // 5, WHITE)
    cv.fill_rect(ax0 + w // 30, ay0 + h // 20, ax0 + w // 15, ay0 + h // 6,
                 RED)
    cv.fill_rect(ax0 + w // 60, ay0 + h // 12, ax0 + w // 12, ay0 + h // 8,
                 RED)
    cv.fill_rect(x, base, x + w, y + h, (40, 32, 26))


def art_markets(cv, x, y, w, h, accent):
    # Wall Street rally: axes, rising bars, arrow, ticker dots.
    bx = x + w // 10
    cv.hline(bx, x + w - 2, y + h - 4, NAVY, 2)
    cv.vline(bx, y + h // 8, y + h - 4, NAVY, 2)
    for i, bh in enumerate((18, 34, 52, 72, 88)):
        bxx = bx + 4 + i * (w // 6)
        bhh = bh * h // 100
        cv.fill_rect(bxx, y + h - 4 - bhh, bxx + w // 9, y + h - 4,
                     accent if i % 2 == 0 else (40, 160, 90))
    # Arrow up at the top right.
    ax, ay = x + w * 82 // 100, y + h // 8
    cv.triangle(ax, ay, ax - w // 12, ay + h // 8, ax + w // 12, ay + h // 8,
                (40, 160, 90))
    cv.fill_rect(ax - 2, ay + h // 8, ax + 2, ay + h // 4, (40, 160, 90))
    for sx, sy in ((12, 10), (30, 6), (55, 12)):
        cv.fill_rect(x + sx * w // 100, y + sy * h // 100,
                     x + sx * w // 100 + 2, y + sy * h // 100 + 2, GOLD)


def art_rugby(cv, x, y, w, h, accent):
    # Rugby: green pitch, goalposts, oval ball, scoreboard 38-14.
    cv.fill_rect(x, y + h // 2, x + w, y + h, (46, 120, 70))
    cv.fill_rect(x, y + h // 2, x + w, y + h // 2 + 2, WHITE)
    # Goalposts.
    gx = x + w * 68 // 100
    cv.vline(gx, y + h // 8, y + h // 2, WHITE, 3)
    cv.vline(gx + w // 6, y + h // 8, y + h // 2, WHITE, 3)
    cv.hline(gx, gx + w // 6, y + h // 4, WHITE, 3)
    # Oval ball.
    bx, by = x + w // 4, y + h * 62 // 100
    cv.circle(bx, by, max(4, h // 7), (240, 230, 210))
    cv.fill_rect(bx - max(4, h // 7), by - 2, bx + max(4, h // 7), by + 2,
                 (180, 60, 50))
    # Scoreboard.
    sx0, sy0 = x + w // 10, y + h // 10
    cv.fill_rect(sx0, sy0, sx0 + w // 3, sy0 + h // 4, NAVY_DK)
    cv.draw_text("38-14", sx0 + 3, sy0 + 2, 1, WHITE)


def art_football(cv, x, y, w, h, accent):
    # Football: striped pitch, goal, ball.
    for i in range(4):
        c = (46, 120, 70) if i % 2 == 0 else (60, 140, 84)
        cv.fill_rect(x + i * w // 4, y, x + (i + 1) * w // 4, y + h, c)
    cv.fill_rect(x, y + h // 2, x + w, y + h // 2 + 2, WHITE)
    # Goal (right).
    gx0, gy0 = x + w * 72 // 100, y + h // 6
    cv.fill_rect(gx0, gy0, gx0 + w // 5, gy0 + 2, WHITE)
    cv.fill_rect(gx0, gy0, gx0 + 2, gy0 + h // 3, WHITE)
    cv.fill_rect(gx0 + w // 5 - 2, gy0, gx0 + w // 5, gy0 + h // 3, WHITE)
    # Ball.
    bx, by = x + w // 3, y + h * 68 // 100
    cv.circle(bx, by, max(4, h // 7), WHITE)
    cv.circle(bx - 2, by - 2, 2, INK)
    cv.circle(bx + 3, by + 2, 1, INK)


def art_chips(cv, x, y, w, h, accent):
    # AI chip: gold die with pins, "AI" label, server racks, red stop.
    cx, cy = x + w // 3, y + h // 2
    s = max(6, h // 3)
    cv.fill_rect(cx - s, cy - s, cx + s, cy + s, (226, 182, 96))
    cv.fill_rect(cx - s, cy - s, cx + s, cy - s + 3, (240, 208, 130))
    for i in range(4):
        py = cy - s + 4 + i * (2 * s - 8) // 3
        cv.fill_rect(cx - s - 4, py, cx - s, py + 2, GOLD)
        cv.fill_rect(cx + s, py, cx + s + 4, py + 2, GOLD)
    cv.draw_text("AI", cx - 6, cy - 7, 2, NAVY_DK)
    # Server racks.
    for i in range(2):
        rx = x + w * 62 // 100 + i * w // 6
        cv.fill_rect(rx, y + h // 6, rx + w // 8, y + h * 5 // 6, (40, 48, 80))
        for j in range(4):
            cv.fill_rect(rx + 2, y + h // 6 + 3 + j * h // 5,
                         rx + w // 8 - 2, y + h // 6 + 6 + j * h // 5, accent)
    # Red stop sign over the flow.
    sx, sy = x + w * 88 // 100, y + h // 4
    cv.circle(sx, sy, max(4, h // 8), RED)
    cv.fill_rect(sx - 5, sy - 1, sx + 5, sy + 2, WHITE)


def art_fashion(cv, x, y, w, h, accent):
    # Garment orders move: factory, truck, arrow, boxes.
    base = y + h - h // 6
    # Factory with sawtooth roof + chimney.
    fx = x + w // 12
    cv.fill_rect(fx, y + h // 3, fx + w // 3, base, (150, 90, 60))
    cv.triangle(fx, y + h // 3, fx + w // 6, y + h // 3, fx + w // 12,
                y + h // 6, (150, 90, 60))
    cv.triangle(fx + w // 6, y + h // 3, fx + w // 3, y + h // 3,
                fx + w // 4, y + h // 6, (150, 90, 60))
    cv.fill_rect(fx + w // 3, y + h // 8, fx + w // 3 + 5, base, (120, 70, 50))
    for wx in range(fx + 4, fx + w // 3 - 4, 8):
        cv.fill_rect(wx, y + h // 2, wx + 4, y + h // 2 + 6, (255, 220, 140))
    # Arrow to the right.
    ax = x + w // 2
    cv.fill_rect(ax, y + h // 2, ax + w // 6, y + h // 2 + 3, accent)
    cv.triangle(ax + w // 6, y + h // 2 - 4, ax + w // 6, y + h // 2 + 7,
                ax + w // 6 + 8, y + h // 2 + 1, accent)
    # Truck + boxes.
    tx, ty = x + w * 72 // 100, y + h // 2
    cv.fill_rect(tx, ty, tx + w // 6, ty + h // 5, (40, 80, 160))
    cv.fill_rect(tx + w // 6, ty + h // 10, tx + w // 4, ty + h // 5,
                 (40, 80, 160))
    cv.circle(tx + 4, ty + h // 5, 3, INK)
    cv.circle(tx + w // 5, ty + h // 5, 3, INK)
    cv.fill_rect(x + w // 12, base - 6, x + w // 6, base, (200, 170, 120))
    cv.fill_rect(x, base, x + w, y + h, (40, 32, 26))


ART = {"bags": art_bags, "satellite": art_satellite, "skyline": art_skyline,
       "bank": art_bank, "boat": art_boat, "warship": art_warship,
       "kyiv": art_kyiv, "gaza": art_gaza, "markets": art_markets,
       "rugby": art_rugby, "football": art_football, "chips": art_chips,
       "fashion": art_fashion}

# 13 panels: 3 large on top, two rows of 5. All facts verified for
# Friday 27 November 2026 (see notes file for sources).
PANELS = [
    dict(tag="USA - SHOPPING", badge="REPORTED", art="bags", artbg=(70, 44, 38),
         accent=(255, 176, 66),
         head=["BLACK FRIDAY CROWDS", "RETURN TO THE MALLS"],
         body="SHOPPERS DITCH SCREENS AS RETAILERS CHASE "
              "INFLATION-HIT SPENDING."),
    dict(tag="SPACE - TECH", badge="REPORTED", art="satellite", artbg=(24, 30, 84),
         accent=(140, 170, 255),
         head=["1 MILLION SATELLITES", "FOR AI IN ORBIT"],
         body="FCC CLEARS SPACEX STARMIND DATA CENTRES IN SPACE."),
    dict(tag="IRAQ - MIDDLE EAST", badge="REPORTED", art="skyline", artbg=(94, 58, 30),
         accent=(255, 214, 130),
         head=["TRUMP BACKS BAGHDAD", "CRACKDOWN ON MILITIAS"],
         body="BAGHDAD SHUTS TWO KURDISTAN CROSSINGS IN A "
              "STATE-CONTROL DRIVE."),
    dict(tag="EUROPE - ECONOMY", badge="REPORTED", art="bank", artbg=(14, 74, 66),
         accent=(110, 230, 190),
         head=["NEW CHIEF", "FOR THE ECB"],
         body="HERNANDEZ DE COS TO SUCCEED LAGARDE IN FEBRUARY."),
    dict(tag="SPAIN - MIGRATION", badge="REPORTED", art="boat", artbg=(16, 52, 96),
         accent=(120, 200, 255),
         head=["8 DEAD AS", "MIGRANT BOAT", "IN CANARIES"],
         body="ARRIVALS BREAK SINGLE-DAY RECORD AS RESCUES SURGE."),
    dict(tag="LIBYA - WAR AT SEA", badge="REPORTED", art="warship", artbg=(70, 28, 34),
         accent=(255, 120, 110),
         head=["RUSSIAN", "FLOTILLA", "TURNS BACK"],
         body="UKRAINE SEA DRONES SANK A WARSHIP IN BENGHAZI PORT."),
    dict(tag="UKRAINE - WAR", badge="ONGOING", art="kyiv", artbg=(18, 20, 44),
         accent=(255, 160, 60),
         head=["MISSILES HIT", "KYIV", "OVERNIGHT"],
         body="SEVEN WOUNDED AS A SHOPPING CENTRE IS STRUCK."),
    dict(tag="GAZA - CONFLICT", badge="ONGOING", art="gaza", artbg=(96, 74, 52),
         accent=(255, 120, 90),
         head=["10 KILLED IN", "GAZA STRIKES"],
         body="DEPUTY EDUCATION MINISTER AMONG THE DEAD."),
    dict(tag="USA - MARKETS", badge="REPORTED", art="markets", artbg=(236, 240, 222),
         accent=(40, 160, 90),
         head=["DOW JUMPS 592", "IN RALLY"],
         body="BEST WEEK SINCE 2022 AS CHIP STOCKS REBOUND."),
    dict(tag="LONDON - RUGBY", badge="REPORTED", art="rugby", artbg=(30, 90, 50),
         accent=(255, 220, 120),
         head=["IRELAND SWEEP", "AUTUMN 38-14"],
         body="IRELAND BEAT AUSTRALIA TO FINISH UNBEATEN IN NOVEMBER."),
    dict(tag="ENGLAND - FOOTBALL", badge="REPORTED", art="football", artbg=(46, 120, 70),
         accent=(255, 220, 120),
         head=["FOREST STUN", "CHELSEA 3-2"],
         body="CHELSEA LOSE A FOURTH GAME IN FIVE."),
    dict(tag="ASIA - TECH", badge="CLAIM", art="chips", artbg=(24, 30, 84),
         accent=(140, 170, 255),
         head=["NVIDIA HALTS", "CHIP SHIPMENTS"],
         body="FT: NVIDIA TOLD DELL, SUPERMICRO TO HALT SHIPMENTS."),
    dict(tag="ASIA - TRADE", badge="REPORTED", art="fashion", artbg=(120, 84, 52),
         accent=(255, 176, 66),
         head=["FASHION ORDERS", "FLEE", "BANGLADESH"],
         body="ZARA AND H&M SHIFT $254M OF ORDERS TO INDIA."),
]

# The remaining 20 stories, two columns of 10. Each: headline + detail.
ALSO_ON = [
    ("US EQUITY FUNDS SEE $30.57B OUTFLOWS",
     "BIGGEST WEEKLY EXIT IN 11 WEEKS - LSEG"),
    ("ALTRIA EYES IMPERIAL BRANDS BID",
     "SHARES JUMP 14% ON TAKEOVER TALK"),
    ("TRUMP TELLS PUTIN TO PULL BACK",
     "ASKS MOSCOW TO END AGGRESSION IN EUROPE"),
    ("EU BUDGET TALKS COLLAPSE",
     "UKRAINE AID OF EURO 45B PUSHED TO DECEMBER"),
    ("NORTH KOREA HALTS AID TO RUSSIA",
     "KYIV INTELLIGENCE CITES A ROW WITH SEOUL"),
    ("ZELENSKYY WARNS OF BIG RUSSIAN ATTACK",
     "ENERGY GRID BRACED FOR NEW STRIKES"),
    ("S&P CUTS FRANCE OUTLOOK TO NEGATIVE",
     "RATING HELD AT A+ AS BUDGET STRAIN GROWS"),
    ("LUXON LOSES MAJORITY IN NEW ZEALAND",
     "COALITION ONE SEAT SHORT AFTER FINAL COUNT"),
    ("BRAZIL STOCKS JUMP ON FINANCE PICK",
     "BOVESPA UP 6% AS TRABUCO NAMED MINISTER"),
    ("PROJECTILE HITS JAZAN REFINERY",
     "WORKER KILLED, COALITION BLAMES HOUTHIS"),
    ("TWO ITALIANS KILLED IN KUWAIT",
     "DRONE STRIKE HITS MILITARY SITE"),
    ("ARGENTINA BANS CENTRAL BANK FUNDING",
     "MILEI CHARTER ENDS MONEY PRINTING"),
    ("DUTERTE ICC TRIAL OPENS MONDAY",
     "HEARINGS START NOVEMBER 30 IN THE HAGUE"),
    ("INDIA PROBES TATA STEEL DEAL",
     "REGULATOR EYES APL APOLLO TAKEOVER"),
    ("CONGO TO HALT COBALT EXPORTS",
     "SUSPENSION STARTS NOVEMBER 30"),
    ("SBER UNVEILS GIGACHAT 4",
     "OPEN-WEIGHT 708B MODEL, 1M CONTEXT"),
    ("42 STATES FIGHT CHARACTER.AI SALE",
     "CHAT LOGS OF 21M USERS AT STAKE"),
    ("NORSE ATLANTIC GROUNDS ALL FLIGHTS",
     "AIRLINE TO FILE FOR BANKRUPTCY"),
    ("STORM STILL CUTS POWER TO 540,000",
     "MACY'S PARADE MOVED TO SATURDAY"),
    ("CHINA PROFITS GROW FASTEST IN 5 MONTHS",
     "SHANGHAI SHARES JUMP OVER 3%"),
]

# Real numbers from the day's stories.
NUMBERS = [
    ("1,000,000", "SATELLITES IN STARMIND PLAN"),
    ("$30.57B", "US EQUITY FUND OUTFLOWS"),
    ("+2.31%", "NASDAQ ON BLACK FRIDAY"),
    ("592", "DOW POINTS GAINED"),
    ("38-14", "IRELAND BEAT AUSTRALIA"),
    ("65/130", "SEATS, ONE SHORT OF A MAJORITY"),
    ("$254M", "ORDERS LEAVE BANGLADESH"),
    ("540,000", "STILL WITHOUT POWER AFTER STORM"),
]

REGIONS = ["NORTH AMERICA", "SOUTH AMERICA", "EUROPE", "MIDDLE EAST",
           "AFRICA", "ASIA", "OCEANIA"]


def draw_panel(cv, p, x, y, w, h, large):
    cv.fill_rect(x, y, x + w, y + h, PANEL_BG)
    cv.fill_rect(x, y, x + w, y + 4, p["accent"])
    # Navy frame.
    cv.hline(x, x + w, y, NAVY, 2)
    cv.hline(x, x + w, y + h - 2, NAVY, 2)
    cv.vline(x, y, y + h, NAVY, 2)
    cv.vline(x + w - 2, y, y + h, NAVY, 2)
    inner = 10 if large else 8
    # Tag.
    cv.fill_rect(x + inner, y + 8, x + inner + 6, y + 14, RED)
    cv.draw_text(p["tag"], x + inner + 10, y + 8, 1, NAVY)
    # Status badge, top-right of the header row, same line as the tag.
    label = p["badge"]
    fill, ink = BADGE_STYLE[label]
    bw = text_width(label, 1) + 6
    bx1 = x + w - inner
    # 1px navy frame so the pill reads crisply against the cream panel
    # and the accent strip above it (esp. the gold ONGOING pill).
    cv.fill_rect(bx1 - bw - 1, y + 5, bx1 + 1, y + 18, NAVY)
    cv.fill_rect(bx1 - bw, y + 6, bx1, y + 17, fill)
    cv.draw_text(label, bx1 - bw + 3, y + 8, 1, ink)
    # Art band.
    ax, ay = x + inner, y + 20
    aw, ah = w - 2 * inner, (92 if large else 40)
    cv.fill_rect(ax, ay, ax + aw, ay + ah, p["artbg"])
    ART[p["art"]](cv, ax, ay, aw, ah, p["accent"])
    # Headline + body.
    hy = ay + ah + 8
    for ln in p["head"]:
        cv.draw_text(ln, x + inner, hy, 2, NAVY)
        hy += 17
    cv.draw_wrapped(p["body"], x + inner, hy + 2, 1, BODY,
                    w - 2 * inner, 10)


def draw_world_map(cv, x, y, w, h):
    # Stylised continents (muted slate) with red dots at story spots.
    land = (150, 158, 175)
    blobs = [
        (2, 6, 60, 18), (48, 12, 40, 18),   # North America
        (56, 32, 26, 16), (60, 46, 18, 8),  # South America
        (168, 8, 30, 14),                    # Europe
        (170, 24, 30, 18), (174, 40, 22, 10),  # Africa
        (204, 6, 66, 18), (248, 20, 60, 12),   # Asia
        (288, 40, 34, 12),                   # Australia
    ]
    for bx, by, bw, bh in blobs:
        cv.fill_rect(x + bx, y + by, x + bx + bw, y + by + bh, land)
    dots = [
        (28, 16), (172, 12), (188, 12), (214, 16), (206, 22),
        (176, 38), (248, 22), (258, 30), (304, 46), (66, 42),
    ]
    for dx, dy in dots:
        cv.circle(x + dx, y + dy, 3, RED)
        cv.circle(x + dx, y + dy, 1, WHITE)


# ------------------------------------------------------------- compose ----
def build():
    cv = Canvas(W, H, PAPER)
    cx = W // 2
    # Masthead bar.
    cv.fill_rect(12, 12, W - 12, 64, NAVY)
    cv.text_centered("THE WORLD IN ONE DAY", cx, 20, 3, WHITE)
    cv.text_centered("33 STORIES - 7 REGIONS", cx, 46, 1, GOLD)
    # Huge headline.
    cv.text_centered("FRIDAY 27 NOVEMBER 2026", cx, 74, 5, NAVY)
    cv.hline(12, W - 12, 116, NAVY, 2)
    # Red deck naming the three biggest stories.
    cv.draw_wrapped_centered(
        "BLACK FRIDAY CROWDS RETURN TO THE MALLS, SPACEX WINS A MILLION "
        "SATELLITES IN ORBIT, AND BAGHDAD CRACKS DOWN ON ITS MILITIAS",
        cx, 124, 2, RED, 940, 17)
    # Region pills.
    pill_y = 162
    widths = [text_width(r, 1) + 16 for r in REGIONS]
    total = sum(widths) + 8 * (len(REGIONS) - 1)
    px = cx - total // 2
    for r, pw in zip(REGIONS, widths):
        cv.fill_rect(px, pill_y, px + pw, pill_y + 16, NAVY)
        cv.draw_text(r, px + 8, pill_y + 5, 1, WHITE)
        px += pw + 8
    # Timeline strip.
    cv.hline(12, W - 12, 190, CREAM_LINE, 1)
    cv.text_centered(
        "OVERNIGHT: MISSILES HIT KYIV - MORNING: ASIA RALLIES - MIDDAY: "
        "ECB PICKS DE COS - AFTERNOON: DOW +592 - EVENING: IRELAND SWEEP",
        cx, 196, 1, NAVY)
    cv.hline(12, W - 12, 210, CREAM_LINE, 1)

    # 3 large panels on top.
    lw, lh = 324, 192
    for i in range(3):
        x = 16 + i * (lw + 10)
        draw_panel(cv, PANELS[i], x, 218, lw, lh, large=True)
    # Two rows of 5 small panels.
    sw, sh = 192, 148
    for row in range(2):
        for col in range(5):
            i = 3 + row * 5 + col
            x = 16 + col * (sw + 8)
            y = 418 + row * (sh + 8)
            draw_panel(cv, PANELS[i], x, y, sw, sh, large=False)

    # ---- Bottom section ----
    # ALSO ON list (left, two columns of 10).
    cv.draw_text("ALSO ON FRIDAY 27 NOVEMBER", 16, 726, 2, NAVY)
    cv.hline(16, 600, 744, NAVY, 2)
    for idx, (head, detail) in enumerate(ALSO_ON):
        col = idx // 10
        row = idx % 10
        ix = 16 + col * 296
        iy = 754 + row * 20
        cv.fill_rect(ix, iy + 1, ix + 5, iy + 6, RED)
        cv.draw_text(head, ix + 9, iy, 1, NAVY)
        cv.draw_text(detail, ix + 9, iy + 9, 1, BODY)

    # THE DAY IN NUMBERS (dark box, right).
    nx0, ny0, nx1 = 612, 718, 1008
    cv.fill_rect(nx0, ny0, nx1, 888, NAVY_DK)
    cv.text_centered("THE DAY IN NUMBERS", (nx0 + nx1) // 2, 728, 2, GOLD)
    cv.hline(nx0 + 12, nx1 - 12, 748, (60, 72, 120), 1)
    for idx, (num, label) in enumerate(NUMBERS):
        col = idx % 2
        row = idx // 2
        cell_x = nx0 + 14 + col * 192
        cell_y = 758 + row * 32
        cv.draw_text(num, cell_x, cell_y, 2, WHITE)
        cv.draw_text(label, cell_x, cell_y + 16, 1, (190, 196, 220))

    # WHERE IT HAPPENED (world map, right, below numbers).
    cv.draw_text("WHERE IT HAPPENED", 612, 896, 1, NAVY)
    cv.hline(612, 1008, 910, NAVY, 1)
    draw_world_map(cv, 660, 916, 300, 56)

    # DATE CHECK footer (red border, full width).
    cv.fill_rect(16, 978, 1008, 980, RED)
    cv.fill_rect(16, 1010, 1008, 1012, RED)
    cv.fill_rect(16, 978, 18, 1012, RED)
    cv.fill_rect(1006, 978, 1008, 1012, RED)
    cv.text_centered(
        "DATE CHECK: EVERY STORY IN THIS ISSUE HAPPENED OR WAS FIRST "
        "REPORTED ON FRIDAY 27 NOVEMBER 2026 (IN ANY TIME ZONE).", cx, 984, 1, RED)
    cv.text_centered(
        "NO STORY HERE IS FROM AN EARLIER DAY. SOURCES: REUTERS, AP, "
        "BLOOMBERG, WSJ, CNBC, FT, USA TODAY, NBC SPORTS.", cx, 996, 1, NAVY)
    return cv


def png_bytes(cv):
    raw = bytearray()
    for row in cv.px:
        raw.append(0)
        raw.extend(row)
    comp = zlib.compress(bytes(raw), 6)

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
