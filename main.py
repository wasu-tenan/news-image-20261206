#!/usr/bin/env python3
"""news-image-20261206: draw the front page of Sunday 6 December 2026.

One 1024x1024 PNG, standard library only (no Pillow, no network, no system
fonts). The type is an embedded 5x7 bitmap font, drawn at integer scales.
Output is fully deterministic: same input, same bytes, every run.

Layout (1024x1024):
  masthead 0-80 | KPI strip 80-112 | 3 hero cards 112-288
  24 grid cards 288-808 (4 cols x 6 rows) | map + UTC timeline 808-948
  DATE CHECK footer 948-1024
"""
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
CREAM = (247, 241, 227)     # page background
PAPER = (255, 252, 244)     # card background
INK = (26, 26, 26)          # text
SOFT = (90, 84, 70)         # secondary text
RULE = (180, 168, 140)      # hairlines
RED = (178, 34, 34)         # masthead accent / TODAY
NAVY = (31, 58, 95)         # masthead band
OCEAN = (216, 232, 242)     # map sea
LAND = (232, 220, 192)      # map land
GREEN = (46, 125, 50)       # CONFIRMED
BLUE = (31, 78, 121)        # OFFICIAL
AMBER = (180, 83, 9)        # CLAIM
WHITE = (255, 255, 255)
GOLD = (201, 162, 39)

REGION_COLOURS = {
    "N. AMERICA": (31, 78, 121),
    "LATIN AMERICA": (46, 125, 50),
    "EUROPE": (106, 27, 154),
    "MIDDLE EAST": (180, 83, 9),
    "AFRICA": (198, 40, 40),
    "ASIA-PACIFIC": (0, 105, 92),
}
BADGE_COLOURS = {
    "CONFIRMED": (46, 125, 50),
    "OFFICIAL": (31, 78, 121),
    "CLAIM": (180, 83, 9),
    "TODAY": (178, 34, 34),
}

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 35 bits: 7 rows of 5, row-major, '1' = ink.
def _g(*rows):
    return "".join(rows)

FONT = {
    "A": _g("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": _g("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": _g("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": _g("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": _g("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": _g("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": _g("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": _g("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": _g("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": _g("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": _g("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": _g("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": _g("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": _g("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": _g("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": _g("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": _g("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": _g("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": _g("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": _g("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": _g("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": _g("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": _g("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "X": _g("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": _g("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": _g("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "a": _g("00000", "00000", "01110", "00001", "01111", "10001", "01111"),
    "b": _g("10000", "10000", "11110", "10001", "10001", "10001", "11110"),
    "c": _g("00000", "00000", "01110", "10000", "10000", "10001", "01110"),
    "d": _g("00001", "00001", "01111", "10001", "10001", "10001", "01111"),
    "e": _g("00000", "00000", "01110", "10001", "11111", "10000", "01110"),
    "f": _g("00110", "01001", "01000", "11110", "01000", "01000", "01000"),
    "g": _g("00000", "01111", "10001", "10001", "01111", "00001", "01110"),
    "h": _g("10000", "10000", "11110", "10001", "10001", "10001", "10001"),
    "i": _g("00100", "00000", "01100", "00100", "00100", "00100", "01110"),
    "j": _g("00010", "00000", "00110", "00010", "00010", "10010", "01100"),
    "k": _g("10000", "10000", "10010", "10100", "11000", "10100", "10010"),
    "l": _g("01100", "00100", "00100", "00100", "00100", "00100", "01110"),
    "m": _g("00000", "00000", "11010", "10101", "10101", "10101", "10101"),
    "n": _g("00000", "00000", "11110", "10001", "10001", "10001", "10001"),
    "o": _g("00000", "00000", "01110", "10001", "10001", "10001", "01110"),
    "p": _g("00000", "00000", "11110", "10001", "10001", "11110", "10000"),
    "q": _g("00000", "00000", "01111", "10001", "10001", "01111", "00001"),
    "r": _g("00000", "00000", "10110", "11001", "10000", "10000", "10000"),
    "s": _g("00000", "00000", "01111", "10000", "01110", "00001", "11110"),
    "t": _g("01000", "01000", "11100", "01000", "01000", "01000", "00110"),
    "u": _g("00000", "00000", "10001", "10001", "10001", "10011", "01101"),
    "v": _g("00000", "00000", "10001", "10001", "10001", "01010", "00100"),
    "w": _g("00000", "00000", "10001", "10101", "10101", "10101", "01010"),
    "x": _g("00000", "00000", "10001", "01010", "00100", "01010", "10001"),
    "y": _g("00000", "00000", "10001", "10001", "01111", "00001", "01110"),
    "z": _g("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "0": _g("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": _g("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": _g("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": _g("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": _g("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": _g("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": _g("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": _g("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": _g("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": _g("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": _g("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": _g("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": _g("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": _g("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": _g("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": _g("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": _g("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "'": _g("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    '"': _g("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "-": _g("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "(": _g("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": _g("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": _g("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "&": _g("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "%": _g("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": _g("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "#": _g("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": _g("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "+": _g("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "*": _g("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
    "=": _g("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "_": _g("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    "[": _g("01110", "01000", "01000", "01000", "01000", "01000", "01110"),
    "]": _g("01110", "00010", "00010", "00010", "00010", "00010", "01110"),
    "<": _g("00010", "00100", "01000", "10000", "01000", "00100", "00010"),
    ">": _g("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    "|": _g("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
}

CHAR_W = 6  # advance per character, in font units


def text_w(s, sc):
    return len(s) * CHAR_W * sc - sc


# ------------------------------------------------------------------ canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pxbuf = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, len(self.pxbuf), 3):
            self.pxbuf[i] = r
            self.pxbuf[i + 1] = g
            self.pxbuf[i + 2] = b

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pxbuf[i] = c[0]
            self.pxbuf[i + 1] = c[1]
            self.pxbuf[i + 2] = c[2]

    def box(self, x, y, w, h, c):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                j = base + (xx - x0) * 3
                self.pxbuf[j] = c[0]
                self.pxbuf[j + 1] = c[1]
                self.pxbuf[j + 2] = c[2]

    def disc(self, cx, cy, r, c):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                if (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy) <= r * r:
                    self.px(xx, yy, c)

    def ring(self, cx, cy, r, c, t=2):
        for yy in range(cy - r - t, cy + r + t + 1):
            for xx in range(cx - r - t, cx + r + t + 1):
                d2 = (xx - cx) * (xx - cx) + (yy - cy) * (yy - cy)
                if (r - t) * (r - t) <= d2 <= (r + t) * (r + t):
                    self.px(xx, yy, c)

    def line(self, x1, y1, x2, y2, c, t=1):
        dx = abs(x2 - x1)
        dy = -abs(y2 - y1)
        sx = 1 if x1 < x2 else -1
        sy = 1 if y1 < y2 else -1
        err = dx + dy
        x, y = x1, y1
        while True:
            for a in range(t):
                for b in range(t):
                    self.px(x + a, y + b, c)
            if x == x2 and y == y2:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x += sx
            if e2 <= dx:
                err += dx
                y += sy

    def poly(self, pts, c):
        # even-odd scanline fill of a polygon
        ys = [p[1] for p in pts]
        for yy in range(max(0, min(ys)), min(self.h, max(ys) + 1)):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    t = (yy - y1) / (y2 - y1) if y2 != y1 else 0
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for xx in range(int(xs[k]), int(xs[k + 1]) + 1):
                    self.px(xx, yy, c)

    def frame(self, x, y, w, h, c, t=1):
        self.box(x, y, w, t, c)
        self.box(x, y + h - t, w, t, c)
        self.box(x, y, t, h, c)
        self.box(x + w - t, y, t, h, c)


# -------------------------------------------------------------------- text
def draw_text(cv, s, x, y, sc, col, bold=False):
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            raise ValueError("unknown glyph: %r" % ch)
        for row in range(7):
            for col_i in range(5):
                if glyph[row * 5 + col_i] == "1":
                    bx = x + col_i * sc
                    by = y + row * sc
                    cv.box(bx, by, sc, sc, col)
                    if bold:
                        cv.box(bx + 1, by, sc, sc, col)
        x += CHAR_W * sc
    return x


def draw_text_c(cv, s, cx, y, sc, col, bold=False):
    draw_text(cv, s, cx - text_w(s, sc) // 2, y, sc, col, bold)


def wrap(s, sc, max_w):
    words = s.split(" ")
    lines = []
    cur = ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_w(trial, sc) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def block(cv, s, x, y, sc, col, max_w, gap=2, bold=False, limit=None):
    lines = wrap(s, sc, max_w)
    if limit is not None:
        lines = lines[:limit]
    yy = y
    for ln in lines:
        draw_text(cv, ln, x, yy, sc, col, bold)
        yy += 7 * sc + gap
    return yy

# -------------------------------------------------------------------- data
# (num, region, badge, headline line 1, headline line 2, why-it-matters,
#  lon, lat) — every story dated 6 Dec 2026; see RESEARCH.md for sources.
STORIES = [
    (1, "N. AMERICA", "CONFIRMED", "HASAN EXECUTED BY", "FIRING SQUAD",
     "First US military execution in 65 years.", -97.8, 31.1),
    (2, "ASIA-PACIFIC", "CONFIRMED", "TUNNEL FIRE KILLS", "26 IN CHINA",
     "Truck blaze traps vehicles; most victims on a coach.", 120.0, 30.5),
    (3, "MIDDLE EAST", "CONFIRMED", "SAUDIS HIT HOUTHIS", "AFTER RIYADH THREAT",
     "Coalition vows 'decisive' reply as missile is downed.", 46.7, 24.7),
    (4, "MIDDLE EAST", "CONFIRMED", "F-16 DOWN NEAR", "IRAN; PILOT SAFE",
     "Jet lost over Hormuz; Iran blames friendly fire.", 56.5, 26.5),
    (5, "ASIA-PACIFIC", "CONFIRMED", "MINE ATTACK KILLS", "8 IN PAKISTAN",
     "Militants hit Barrick gold mine; 300 hostages freed.", 63.5, 29.0),
    (6, "EUROPE", "OFFICIAL", "MI6: 600,000", "RUSSIANS KILLED",
     "Spy chief: far right is Britain's top threat.", -0.1, 51.5),
    (7, "MIDDLE EAST", "CLAIM", "IRAN TAKES US BOAT", "IN THE STRAIT",
     "Second Hormuz claim in a day; US has not confirmed.", 56.5, 26.5),
    (8, "ASIA-PACIFIC", "CLAIM", "CHINA TESTED SPACE", "MISSILE SHIELD",
     "Reuters: satellite-based interception; Beijing silent.", 116.4, 39.9),
    (9, "MIDDLE EAST", "OFFICIAL", "UN OFFERS HORMUZ", "OFF-RAMP TO US",
     "Guterres: strait reopens if Iran's nuclear rights respected.", -74.0, 40.7),
    (10, "N. AMERICA", "CONFIRMED", "TRUMP NAMES WALTZ", "PRESS SECRETARY",
     "Ex-UN envoy takes the podium after Signal scandal.", -77.0, 38.9),
    (11, "N. AMERICA", "CONFIRMED", "TRUMP RENAMES", "FOREST FOR WAYNE",
     "California peak and forest to honour the film star.", -119.0, 36.0),
    (12, "N. AMERICA", "CONFIRMED", "MANGIONE ASKS FOR", "25 YEARS MAX",
     "Sentencing plea in the health-CEO murder case.", -74.0, 40.7),
    (13, "N. AMERICA", "TODAY", "DEMOCRATS TIE IRAN", "WAR TO SHUTDOWN",
     "Congress links war powers to the funding deadline.", -77.0, 38.9),
    (14, "EUROPE", "CONFIRMED", "RUSSIA HITS KYIV;", "2 DEAD, POWER HIT",
     "Missiles strike Naftogaz sites in three regions.", 30.5, 50.4),
    (15, "EUROPE", "CONFIRMED", "CARNEY TO GET TOP", "EU PRIZE",
     "Charlemagne Prize for bridging the Atlantic.", 6.1, 50.8),
    (16, "EUROPE", "TODAY", "OSCE IN LEADERSHIP", "CRISIS",
     "Europe's security body cannot pick a chief.", 16.4, 48.2),
    (17, "LATIN AMERICA", "CONFIRMED", "STONES THROWN AT", "MACHADO CONVOY",
     "Venezuela opposition leader attacked; no injuries.", -69.0, 9.5),
    (18, "LATIN AMERICA", "CONFIRMED", "LULA, MILEI CLASH", "OVER TARIFFS",
     "Mercosur split on how to answer Washington.", -56.2, -34.9),
    (19, "LATIN AMERICA", "CONFIRMED", "WILDFIRE SMOKE", "OVER BOGOTA",
     "Blaze on the Mosquera-Bosa edge chokes the capital.", -74.1, 4.7),
    (20, "AFRICA", "TODAY", "GAMBIA VOTES FOR", "PRESIDENT",
     "Economy and migration dominate the ballot.", -16.6, 13.5),
    (21, "AFRICA", "CONFIRMED", "23 MIGRANTS DIE", "OFF TUNISIA",
     "Boat sinks on a Mediterranean crossing.", 10.5, 36.5),
    (22, "AFRICA", "CONFIRMED", "30 KILLED IN", "NIGERIA RAIDS",
     "Attacks on Plateau villages; deadliest this year.", 8.9, 9.9),
    (23, "ASIA-PACIFIC", "CONFIRMED", "CHINA FIRES WATER", "CANNON AT SHIP",
     "Philippine vessel targeted in the South China Sea.", 114.0, 12.0),
    (24, "ASIA-PACIFIC", "TODAY", "FIRST SNOW FALLS", "ON KASHMIR",
     "Snowfall breaks weeks of haze and smog.", 74.8, 34.1),
    (25, "MIDDLE EAST", "CONFIRMED", "SYRIA CHIEF LANDS", "IN DOHA",
     "Sharaa joins leaders at Doha Forum 2026.", 51.5, 25.3),
    (26, "MIDDLE EAST", "CONFIRMED", "RAIN FLOODS GAZA", "SHELTERS",
     "Storms hit 20,000+ tents in the strip.", 34.5, 31.5),
    (27, "N. AMERICA", "CONFIRMED", "DRAKE'S FORTNITE", "SHOW: 19M WATCH",
     "Record live-event audience in the game.", -78.6, 35.8),
]

TIMELINE = [
    ("00:10", "US confirms F-16 down; pilot rescued"),
    ("00:30", "BBC: 8 killed in the Pakistan mine attack"),
    ("00:40", "Xinhua: tunnel fire toll confirmed at 26 in China"),
    ("01:23", "Carney to receive the Charlemagne Prize"),
    ("01:35", "Trump names Waltz press secretary"),
    ("01:49", "OSCE leadership crisis deepens"),
]

EXCLUDED = ("Spain election (30 Nov) | Kim-Xi Beijing talks (2 Dec) | "
            "Nvidia 10-Q delay (5 Dec) | G20 invite row (5 Dec) | "
            "Gonzalez returns to Venezuela (4 Dec) | "
            "Black Ferns beat Australia (5 Dec)")

# pins drawn on the map: story numbers (heroes in red, the rest in ink)
PIN_NUMS = [1, 2, 3, 4, 5, 6, 8, 14, 17, 20, 21, 25]

# rough continent outlines, (lon, lat) points
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 71), (-105, 68), (-90, 69), (-82, 66),
     (-76, 62), (-65, 60), (-55, 47), (-60, 44), (-70, 42), (-75, 35),
     (-80, 26), (-83, 30), (-87, 21), (-90, 15), (-94, 16), (-97, 16),
     (-105, 20), (-110, 24), (-114, 29), (-120, 34), (-124, 40),
     (-125, 48), (-132, 56), (-145, 60), (-158, 58), (-166, 60)],
    [(-79, 9), (-72, 11), (-62, 9), (-52, 5), (-50, 0), (-44, -3),
     (-35, -8), (-39, -15), (-41, -22), (-48, -28), (-53, -33),
     (-58, -38), (-65, -41), (-70, -50), (-74, -44), (-73, -37),
     (-72, -20), (-77, -12), (-81, -6), (-81, 1)],
    [(-10, 36), (-9, 43), (-2, 48), (-1, 51), (3, 53), (8, 57),
     (11, 59), (18, 56), (21, 55), (24, 59), (28, 61), (30, 62),
     (30, 70), (25, 71), (18, 69), (12, 65), (6, 62), (5, 58),
     (-2, 50), (-5, 48), (-10, 44), (-9, 38)],
    [(-17, 15), (-16, 21), (-10, 31), (-5, 35), (3, 37), (10, 37),
     (19, 32), (25, 32), (32, 31), (34, 28), (37, 22), (39, 18),
     (43, 12), (48, 11), (51, 11), (48, 2), (41, -5), (40, -12),
     (36, -18), (33, -26), (29, -32), (26, -34), (19, -35), (17, -32),
     (15, -27), (12, -18), (9, -8), (9, -1), (9, 4), (2, 6),
     (-8, 5), (-13, 8), (-17, 12)],
    [(30, 70), (40, 68), (50, 69), (60, 69), (68, 72), (80, 73),
     (95, 76), (110, 74), (125, 73), (140, 72), (155, 70), (170, 67),
     (178, 65), (170, 60), (162, 56), (158, 52), (150, 59), (142, 54),
     (141, 46), (135, 43), (130, 38), (127, 35), (122, 31), (120, 27),
     (118, 22), (110, 20), (109, 12), (105, 9), (103, 2), (100, 7),
     (98, 10), (94, 17), (91, 22), (88, 22), (86, 20), (82, 16),
     (80, 13), (77, 8), (76, 10), (73, 16), (70, 20), (66, 25),
     (62, 25), (58, 26), (56, 26), (54, 27), (52, 28), (50, 30),
     (48, 30), (44, 29), (42, 28), (40, 32), (39, 35), (36, 36),
     (33, 36), (30, 36)],
    [(113, -22), (114, -30), (116, -35), (124, -33), (130, -32),
     (136, -35), (140, -38), (146, -39), (150, -37), (153, -32),
     (153, -27), (150, -23), (146, -19), (142, -15), (142, -11),
     (137, -12), (132, -12), (130, -13), (126, -14), (122, -17),
     (118, -20), (114, -22)],
]

MAP_LABELS = [
    ("N. AMERICA", -100, 52), ("S. AMERICA", -60, -14),
    ("EUROPE", -18, 52), ("AFRICA", 18, 4),
    ("ASIA", 95, 52), ("OCEANIA", 138, -28),
]


# ------------------------------------------------------------- hero scenes
def scene_justice(cv, x, y, w, h):
    # dawn sky over Fort Hood: flag stripes below, scales of justice above
    for i in range(h):
        t = i / max(1, h - 1)
        r = int(20 + 40 * t)
        g = int(30 + 50 * t)
        b = int(70 + 60 * t)
        cv.box(x, y + i, w, 1, (r, g, b))
    for sx, sy in ((12, 10), (40, 22), (70, 8), (110, 18), (150, 9),
                   (190, 20), (230, 11), (270, 16), (300, 8)):
        cv.disc(x + sx % w, y + sy, 2, WHITE)
    # flag stripes
    fy = y + h - 30
    for i in range(6):
        cv.box(x, fy + i * 5, w, 5, RED if i % 2 == 0 else WHITE)
    cv.box(x, fy, 130, 30, NAVY)
    for r_ in range(3):
        for c_ in range(6):
            cv.disc(x + 10 + c_ * 20, fy + 6 + r_ * 9, 2, WHITE)
    # scales of justice
    cx, cy = x + w // 2, y + 14
    cv.box(cx - 2, cy, 4, 52, GOLD)
    cv.line(cx - 46, cy + 8, cx + 46, cy + 8, GOLD, 2)
    cv.disc(cx, cy + 2, 4, GOLD)
    for sgn in (-1, 1):
        px = cx + sgn * 46
        cv.line(px, cy + 8, px - 14, cy + 30, GOLD, 1)
        cv.line(px, cy + 8, px + 14, cy + 30, GOLD, 1)
        cv.line(px - 14, cy + 30, px + 14, cy + 30, GOLD, 2)
        cv.disc(px, cy + 33, 3, GOLD)
    cv.box(x, y + h - 15, w, 15, (10, 16, 40))
    draw_text_c(cv, "FORT HOOD, TEXAS", x + w // 2, y + h - 13, 1, WHITE, True)


def scene_tunnel(cv, x, y, w, h):
    # expressway tunnel mouth at night, flames inside, road below
    cv.box(x, y, w, h, (28, 28, 34))
    cv.poly([(x + 20, y + h), (x + 60, y + 18), (x + w - 60, y + 18),
             (x + w - 20, y + h)], (58, 58, 66))
    cv.poly([(x + 45, y + h), (x + 80, y + 30), (x + w - 80, y + 30),
             (x + w - 45, y + h)], (12, 12, 16))
    # flames
    for fx, fh, col in ((130, 44, (255, 120, 20)), (160, 58, (255, 180, 40)),
                        (190, 40, (255, 120, 20)), (145, 30, (255, 220, 90))):
        cv.poly([(x + fx - 12, y + h - 34), (x + fx, y + h - 34 - fh),
                 (x + fx + 12, y + h - 34)], col)
    cv.disc(x + 160, y + h - 40, 16, (255, 200, 80))
    # smoke
    for sx, sy, sr in ((110, 26, 9), (140, 16, 12), (180, 20, 10), (210, 12, 8)):
        cv.disc(x + sx, y + sy, sr, (150, 150, 155))
    # road + dashes
    cv.box(x, y + h - 22, w, 22, (70, 70, 76))
    for dx in range(0, w, 34):
        cv.box(x + dx, y + h - 12, 18, 3, (240, 230, 200))
    cv.box(x, y + h - 15, w, 15, (12, 12, 16))
    draw_text_c(cv, "EASTERN CHINA", x + w // 2, y + h - 13, 1, WHITE, True)


def scene_riyadh(cv, x, y, w, h):
    # Riyadh skyline at night, interceptor streaks above
    for i in range(h):
        t = i / max(1, h - 1)
        cv.box(x, y + i, w, 1, (int(12 + 18 * t), int(16 + 22 * t),
                                int(40 + 40 * t)))
    for sx, sy in ((20, 12), (55, 24), (90, 10), (140, 18), (200, 8),
                   (250, 20), (290, 12)):
        cv.disc(x + sx, y + sy, 2, WHITE)
    # crescent moon
    cv.disc(x + w - 46, y + 16, 11, (240, 230, 190))
    cv.disc(x + w - 41, y + 13, 10, (16, 22, 52))
    # interceptor streaks
    cv.line(x + 40, y + 58, x + 150, y + 12, (255, 200, 90), 2)
    cv.line(x + 90, y + 62, x + 210, y + 16, (255, 230, 160), 2)
    cv.disc(x + 150, y + 12, 4, (255, 220, 120))
    cv.disc(x + 210, y + 16, 4, (255, 240, 180))
    # skyline
    base = y + h
    for bx, bw, bh in ((0, 34, 44), (38, 26, 62), (68, 30, 38),
                       (102, 22, 70), (128, 34, 50), (166, 26, 66),
                       (196, 30, 42), (230, 28, 58), (262, 30, 46),
                       (296, 26, 60)):
        cv.box(x + bx, base - bh, bw, bh, (24, 24, 30))
        for wy in range(base - bh + 6, base - 4, 10):
            for wx in range(x + bx + 5, x + bx + bw - 4, 9):
                cv.px(wx, wy, (255, 210, 110))
    cv.box(x, y + h - 15, w, 15, (14, 16, 30))
    draw_text_c(cv, "RIYADH", x + w // 2, y + h - 13, 1, WHITE, True)


HERO_SCENES = [scene_justice, scene_tunnel, scene_riyadh]

# -------------------------------------------------------------------- cards
def badge_pill(cv, x, y, label, col):
    w = text_w(label, 1) + 10
    cv.box(x, y, w, 11, col)
    draw_text(cv, label, x + 5, y + 2, 1, WHITE, True)
    return w


def number_disc(cv, cx, cy, num, col, r=9):
    cv.disc(cx, cy, r, col)
    cv.ring(cx, cy, r, WHITE, 1)
    s = str(num)
    draw_text(cv, s, cx - text_w(s, 1) // 2, cy - 4, 1, WHITE, True)


def hero_card(cv, x, y, w, h, story):
    num, region, badge, h1, h2, why, _lon, _lat = story
    rc = REGION_COLOURS[region]
    cv.box(x, y, w, h, PAPER)
    cv.frame(x, y, w, h, RULE, 1)
    HERO_SCENES[num - 1](cv, x + 1, y + 1, w - 2, 84)
    ky = y + 92
    number_disc(cv, x + 14, ky + 5, num, RED, 9)
    draw_text(cv, region, x + 28, ky + 1, 1, rc, True)
    bw = text_w(badge, 1) + 10
    badge_pill(cv, x + w - bw - 6, ky, badge, BADGE_COLOURS[badge])
    draw_text(cv, "6 DEC", x + w - bw - 6 - text_w("6 DEC", 1) - 8, ky + 1, 1,
              SOFT, True)
    ty = ky + 18
    draw_text(cv, h1, x + 8, ty, 2, INK, True)
    draw_text(cv, h2, x + 8, ty + 16, 2, INK, True)
    wy = ty + 36
    block(cv, why, x + 8, wy, 1, SOFT, w - 16, gap=2, limit=2)


def grid_card(cv, x, y, w, h, story):
    num, region, badge, h1, h2, why, _lon, _lat = story
    rc = REGION_COLOURS[region]
    cv.box(x, y, w, h, PAPER)
    cv.frame(x, y, w, h, RULE, 1)
    cv.box(x, y, 4, h, rc)
    ky = y + 7
    number_disc(cv, x + 14, ky + 5, num, rc, 8)
    draw_text(cv, region, x + 26, ky + 1, 1, rc, True)
    bw = text_w(badge, 1) + 10
    badge_pill(cv, x + w - bw - 5, ky, badge, BADGE_COLOURS[badge])
    draw_text(cv, "6 DEC", x + w - bw - 5 - text_w("6 DEC", 1) - 7, ky + 1, 1,
              SOFT, True)
    ty = ky + 17
    draw_text(cv, h1, x + 8, ty, 2, INK, True)
    draw_text(cv, h2, x + 8, ty + 15, 2, INK, True)
    wy = ty + 32
    block(cv, why, x + 8, wy, 1, SOFT, w - 16, gap=2, limit=2)


# ---------------------------------------------------------------------- map
def lonlat_to_xy(lon, lat, x, y, w, h):
    px = x + int((lon + 180.0) / 360.0 * w)
    py = y + int((80.0 - lat) / 135.0 * h)
    return px, py


def draw_map(cv, x, y, w, h):
    cv.box(x, y, w, h, OCEAN)
    cv.frame(x, y, w, h, RULE, 1)
    for poly in CONTINENTS:
        pts = [lonlat_to_xy(lon, lat, x, y, w, h) for lon, lat in poly]
        cv.poly(pts, LAND)
        # outline
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            cv.line(x1, y1, x2, y2, (120, 110, 85), 1)
    for label, lon, lat in MAP_LABELS:
        lx, ly = lonlat_to_xy(lon, lat, x, y, w, h)
        draw_text(cv, label, lx - text_w(label, 1) // 2, ly, 1, (90, 80, 60),
                  True)
    by_num = {s[0]: s for s in STORIES}
    placed = []
    for num in PIN_NUMS:
        s = by_num[num]
        px, py = lonlat_to_xy(s[6], s[7], x, y, w, h)
        cx, cy = px, py
        for dx, dy in ((0, 0), (0, 20), (24, 0), (-24, 0), (0, -20),
                       (24, 20), (-24, 20), (24, -20), (-24, -20)):
            tx_, ty_ = px + dx, py + dy
            if all((tx_ - qx) ** 2 + (ty_ - qy) ** 2 >= 20 * 20
                   for qx, qy in placed):
                cx, cy = tx_, ty_
                break
        if (cx, cy) != (px, py):
            cv.line(px, py, cx, cy, INK, 1)
        col = RED if num <= 3 else INK
        number_disc(cv, cx, cy, num, col, 9)
        placed.append((cx, cy))


# ------------------------------------------------------------------- layout
def paint():
    cv = Canvas(W, H, CREAM)
    cv.frame(0, 0, W, H, INK, 2)

    # masthead
    cv.box(0, 2, W, 78, NAVY)
    draw_text_c(cv, "THE WORLD ON SUNDAY", W // 2, 12, 7, WHITE, True)
    strap = "SUNDAY 6 DECEMBER 2026  |  27 DATED STORIES  |  6 REGIONS"
    draw_text_c(cv, strap, W // 2, 62, 2, (255, 220, 120), True)

    # KPI strip
    kpis = [("27", "STORIES"), ("6", "REGIONS"), ("19", "CONFIRMED"),
            ("2", "OFFICIAL"), ("2", "CLAIM"), ("4", "TODAY")]
    seg = W // len(kpis)
    for i, (num, label) in enumerate(kpis):
        cx = seg * i + seg // 2
        draw_text_c(cv, num, cx, 82, 3, RED, True)
        draw_text_c(cv, label, cx, 106, 1, SOFT, True)
        if i:
            cv.box(seg * i, 84, 1, 30, RULE)
    cv.box(0, 118, W, 1, RULE)

    # heroes
    for i in range(3):
        hero_card(cv, 16 + i * 335, 126, 322, 168, STORIES[i])

    # grid: 4 cols x 6 rows
    for i, story in enumerate(STORIES[3:]):
        col = i % 4
        row = i // 4
        gx = 16 + col * 248
        gy = 302 + row * 88
        grid_card(cv, gx, gy, 232, 80, story)

    # map + timeline band
    draw_map(cv, 16, 830, 624, 118)
    tx = 656
    draw_text(cv, "6 DECEMBER - UTC TIMELINE", tx, 834, 1, INK, True)
    cv.box(tx, 846, 352, 1, RULE)
    ty = 852
    for t, ev in TIMELINE:
        draw_text(cv, t, tx, ty, 1, RED, True)
        draw_text(cv, ev, tx + 42, ty, 1, INK)
        ty += 14
    draw_text(cv, "All times UTC. Events as first reported on 6 Dec.",
              tx, ty + 2, 1, SOFT)

    # DATE CHECK footer
    cv.box(0, 956, W, 1, RULE)
    draw_text(cv, "DATE CHECK - LEFT OUT, NOT 6 DEC:", 16, 964, 2, RED, True)
    block(cv, EXCLUDED, 16, 982, 1, SOFT, W - 32, gap=2, limit=2)
    foot = ("Every story above happened or was first reported Sunday 6 December "
            "2026 (UTC). Sources: AP, Reuters, BBC, AFP, Xinhua, Al Jazeera, "
            "Sky News, Variety.")
    draw_text(cv, foot, 16, 1006, 1, SOFT)

    return cv


# ---------------------------------------------------------------------- png
def encode_png(cv):
    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
        return out

    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.pxbuf[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode_png(paint())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
