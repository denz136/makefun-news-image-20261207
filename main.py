#!/usr/bin/env python3
"""Front page compositor for Monday 7 December 2026.

Renders a 1024x1024 PNG newspaper front page with the day's world news
and writes it to /output/entry.png (or $MAKEFUN_OUTPUT_DIR). Pure stdlib.
"""
import os
import struct
import zlib

W = 1024
H = 1024

INK = (12, 16, 26)
SLATE = (24, 32, 48)
RULE = (46, 60, 86)
PAPER = (240, 245, 252)
MUTED = (168, 184, 208)
CRIMSON = (226, 68, 60)
AMBER = (240, 158, 64)
SKY = (78, 148, 236)
JADE = (72, 190, 124)
BRASS = (238, 204, 92)

grid = bytearray()
band = bytes(INK) * W
for _ in range(H):
    grid += band


def dot(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        o = (y * W + x) * 3
        grid[o] = c[0]
        grid[o + 1] = c[1]
        grid[o + 2] = c[2]


def slab(x0, y0, x1, y1, c):
    x0 = max(0, int(x0)); y0 = max(0, int(y0))
    x1 = min(W, int(x1)); y1 = min(H, int(y1))
    if x1 <= x0 or y1 <= y0:
        return
    strip = bytes(c) * (x1 - x0)
    for yy in range(y0, y1):
        s = (yy * W + x0) * 3
        grid[s:s + len(strip)] = strip


def frame(x0, y0, x1, y1, c, t=2):
    slab(x0, y0, x1, y0 + t, c)
    slab(x0, y1 - t, x1, y1, c)
    slab(x0, y0, x0 + t, y1, c)
    slab(x1 - t, y0, x1, y1, c)


def stroke(x0, y0, x1, y1, c, t=2):
    from math import hypot, atan2, cos, sin
    n = int(hypot(x1 - x0, y1 - y0)) or 1
    h = t // 2
    a = atan2(y1 - y0, x1 - x0)
    for k in range(n + 1):
        sx = int(x0 + (x1 - x0) * k / n)
        sy = int(y0 + (y1 - y0) * k / n)
        for oy in range(-h, h + 1):
            for ox in range(-h, h + 1):
                dot(sx + ox, sy + oy, c)
    for s in (2.5, -2.5):
        ex = int(x1 - 8 * cos(a + s / 2.2))
        ey = int(y1 - 8 * sin(a + s / 2.2))
        slab(min(x1, ex), min(y1, ey), max(x1, ex) + 1, max(y1, ey) + 1, c)


def blot(cx, cy, r, c):
    for yy in range(int(cy - r), int(cy + r) + 1):
        for xx in range(int(cx - r), int(cx + r) + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                dot(xx, yy, c)


# --- 5x7 font -------------------------------------------------------------
FONT = {
 "0":("111","101","101","101","111"), "1":("010","110","010","010","111"),
 "2":("111","001","111","100","111"), "3":("111","001","111","001","111"),
 "4":("101","101","111","001","001"), "5":("111","100","111","001","111"),
 "6":("111","100","111","101","111"), "7":("111","001","010","010","010"),
 "8":("111","101","111","101","111"), "9":("111","101","111","001","111"),
 "A":("111","101","111","101","101"), "B":("110","101","110","101","110"),
 "C":("111","100","100","100","111"), "D":("110","101","101","101","110"),
 "E":("111","100","111","100","111"), "F":("111","100","111","100","100"),
 "G":("111","100","101","101","111"), "H":("101","101","111","101","101"),
 "I":("111","010","010","010","111"), "J":("001","001","001","101","111"),
 "K":("101","101","110","101","101"), "L":("100","100","100","100","111"),
 "M":("101","111","111","101","101"), "N":("110","101","101","101","101"),
 "O":("111","101","101","101","111"), "P":("111","101","111","100","100"),
 "Q":("111","101","101","111","011"), "R":("111","101","110","101","101"),
 "S":("111","100","111","001","111"), "T":("111","010","010","010","010"),
 "U":("101","101","101","101","111"), "V":("101","101","101","101","010"),
 "W":("101","101","111","111","101"), "X":("101","101","010","101","101"),
 "Y":("101","101","010","010","010"), "Z":("111","001","010","100","111"),
 " ":("000","000","000","000","000"), ".":("000","000","000","000","010"),
 ",":("000","000","000","010","100"), ":":("000","010","000","010","000"),
 "-":("000","000","111","000","000"), "/":("001","001","010","100","100"),
 "!":("010","010","010","000","010"), "%":("101","001","010","100","101"),
 "+":("000","010","111","010","000"), "$":("111","110","111","011","111"),
 "(":("010","100","100","100","010"), ")":("010","001","001","001","010"),
 "'":("010","010","000","000","000"), '"':("101","101","000","000","000"),
 ";":("000","010","000","010","100"), "?":("111","001","010","000","010"),
}


def span(s, size):
    return len(s) * 6 * size - size


def ink(s, x, y, c, size):
    for ch in s:
        rows = FONT.get(ch.upper(), FONT["?"])
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == "1":
                    for sy in range(size):
                        for sx in range(size):
                            dot(x + rx * size + sx, y + ry * size + sy, c)
        x += 6 * size


def shrink(s, limit, start):
    z = start
    while z > 1 and span(s, z) > limit:
        z -= 1
    return z


# --- masthead -------------------------------------------------------------
slab(0, 0, W, 116, (8, 12, 20))
slab(0, 116, W, 120, CRIMSON)
ink("THE WORLD WIRE", 40, 16, PAPER, 8)
ink("MONDAY 7 DECEMBER 2026", 42, 72, (150, 186, 232), 4)
ink("NO. 341 - GLOBAL EDITION", 780, 80, MUTED, 2)

# --- four front-page stories ---------------------------------------------
CX, CY, CW, CH, GAPX, GAPY = 36, 140, 464, 344, 24, 14
STORIES = (
 ("HORMUZ", CRIMSON, "IRAN HITS 5 TANKERS", (
   "REVOLUTIONARY GUARDS STRUCK FIVE OIL",
   "TANKERS ON AN 'UNAUTHORIZED' HORMUZ",
   "ROUTE; F-16 DOWNED NEAR THE STRAIT -",
   "US SOURCES POINT TO FRIENDLY FIRE")),
 ("GAMBIA", JADE, "MARBLE VOTES COUNTED", (
   "POLLS CLOSED IN THE GAMBIA'S PRESIDENTIAL",
   "ELECTION AFTER MARBLE BALLOTS; BARROW",
   "SOUGHT A THIRD TERM; OBSERVERS WATCHED",
   "AS THE NATION AWAITED THE RESULT")),
 ("TEXAS", BRASS, "FIRING SQUAD EXECUTION", (
   "FORT HOOD MASS SHOOTER NIDAL HASAN",
   "EXECUTED BY FIRING SQUAD - THE FIRST",
   "US MILITARY EXECUTION SINCE 1961;",
   "HEGSETH CALLS IT 'JUSTICE'")),
 ("SILICON", SKY, "AI CRACKS ENCRYPTION", (
   "OPENAI AND ANTHROPIC CONFIRM THEIR AI",
   "MODELS FOUND FLAWS IN INTERNET ENCRYPTION;",
   "POST-QUANTUM FIX PULLED TO 2027; BITCOIN",
   "SLUMPS TO A NEAR 3-YEAR LOW BELOW $42K")),
)

boxes = []
for i, (kick, hue, head, body) in enumerate(STORIES):
    ox = CX + (i % 2) * (CW + GAPX)
    oy = CY + (i // 2) * (CH + GAPY)
    slab(ox, oy, ox + CW, oy + CH, SLATE)
    frame(ox, oy, ox + CW, oy + CH, RULE, 1)
    tag = span(kick, 2) + 20
    slab(ox + 14, oy + 10, ox + 14 + tag, oy + 28, hue)
    ink(kick, ox + 24, oy + 15, INK, 2)
    hs = shrink(head, CW - 40, 3)
    ink(head, ox + 16, oy + 38, PAPER, hs)
    ry = oy + 38 + 7 * hs + 8
    slab(ox + 16, ry, ox + CW - 18, ry + 2, RULE)
    ry += 10
    for ln in body:
        ink(ln, ox + 16, ry, MUTED, 2)
        ry += 19
    boxes.append((i, ox, oy))

# --- artwork --------------------------------------------------------------
# Hormuz: strait choke-point with strike lanes
_, ox, oy = boxes[0]
ax, ay = ox + 200, oy + 210
slab(ax, ay, ax + 250, ay + 120, (26, 36, 54))
for b in range(52):
    slab(ax + 14 + b, ay + 22 + b, ax + 26 + b, ay + 112 - b, (46, 66, 100))
ink("STRAIT", ax + 20, ay + 56, (150, 186, 232), 2)
ink("IRAN", ax + 176, ay + 44, (170, 182, 152), 2)
blot(ax + 44, ay + 26, 6, CRIMSON)
blot(ax + 150, ay + 88, 6, AMBER)
stroke(ax + 170, ay + 30, ax + 52, ay + 34, CRIMSON, 3)
stroke(ax + 158, ay + 96, ax + 60, ay + 92, AMBER, 3)
ink("5 TANKERS STRUCK", ax + 18, ay + 100, BRASS, 1)

# Gambia: marble ballot urn
_, ox, oy = boxes[1]
ax, ay = ox + 190, oy + 208
slab(ax + 40, ay + 34, ax + 150, ay + 110, (40, 52, 76))
frame(ax + 40, ay + 34, ax + 150, ay + 110, RULE, 1)
for k in range(7):
    blot(ax + 62 + (k % 4) * 22, ay + 62 + (k // 4) * 20, 5, JADE if k % 2 else PAPER)
stroke(ax + 95, ay + 10, ax + 95, ay + 34, MUTED, 2)
ink("MARBLES IN", ax + 34, ay + 116, JADE, 1)

# Texas: tall fence against a pale sky
_, ox, oy = boxes[2]
ax, ay = ox + 180, oy + 206
slab(ax, ay + 60, ax + 270, ay + 120, (58, 52, 40))
for p in range(1, 14):
    slab(ax + p * 19, ay + 4, ax + p * 19 + 4, ay + 96, (150, 132, 104))
ink("HUNT UNIT", ax + 8, ay + 100, BRASS, 1)

# Silicon: circuit traces bending into a key
_, ox, oy = boxes[3]
ax, ay = ox + 170, oy + 206
slab(ax, ay, ax + 290, ay + 120, (18, 26, 42))
stroke(ax + 10, ay + 30, ax + 120, ay + 30, SKY, 2)
stroke(ax + 120, ay + 30, ax + 150, ay + 60, SKY, 2)
stroke(ax + 10, ay + 90, ax + 120, ay + 90, SKY, 2)
stroke(ax + 120, ay + 90, ax + 150, ay + 62, SKY, 2)
slab(ax + 154, ay + 48, ax + 230, ay + 74, (60, 80, 120))
blot(ax + 244, ay + 60, 10, BRASS)
slab(ax + 240, ay + 40, ax + 248, ay + 80, BRASS)
ink("PQC -> 2027", ax + 10, ay + 100, SKY, 1)

# --- wire briefs, two columns --------------------------------------------
slab(36, 862, W - 36, 866, RULE)
WIRE = (
 ("YEMEN", "HOUTHI DRONE DOWNED OVER RED SEA SHIPPING LANE"),
 ("ECUADOR", "EL NINO FLOODS AND LANDSLIDES DISPLACE DOZENS"),
 ("AUSTRALIA", "SURFER DIES IN SHARK ATTACK OFF NEW SOUTH WALES"),
 ("PAKISTAN", "MILITANT ATTACK ON COAL MINE KILLS EIGHT, 3 FOREIGN"),
 ("ALBANIA", "EX-DEFENCE MINISTER PROBED OVER CORRUPTION FILES"),
 ("PORTUGAL", "FLASH FLOODS INJURE FIVE IN THE AZORES ISLANDS"),
 ("SPORT", "ENGLAND CRUISE PAST UKRAINE INTO 2027 WOMEN'S WORLD CUP"),
 ("DARTS", "WDF WORLD CHAMPIONSHIPS OPEN ITS 2026 SCHEDULE"),
)
for i, (tag, ln) in enumerate(WIRE):
    col = i // 4
    row = i % 4
    x = 44 + col * 480
    y = 876 + row * 21
    ink(tag, x, y, AMBER, 2)
    ink(ln, x + span(tag, 2) + 14, y, MUTED, 2)

# --- ticker ---------------------------------------------------------------
slab(0, 984, W, H, (6, 9, 16))
slab(0, 982, W, 984, CRIMSON)
TICK = ("IRAN STRUCK 5 TANKERS IN HORMUZ", "F-16 DOWNED NEAR STRAIT, PILOT RESCUED",
        "GAMBIA AWAITS MARBLE VOTE RESULT", "HASAN EXECUTED IN TEXAS",
        "AI VENDORS FLAG ENCRYPTION FLAW", "BTC BELOW $42K", "DEC 7 2026")
line = "  |  ".join(TICK)
x = 14
for ch in line:
    rows = FONT.get(ch.upper(), FONT["?"])
    if x + 6 * 2 > W:
        break
    for ry, row in enumerate(rows):
        for rx, bit in enumerate(row):
            if bit == "1":
                for sy in range(2):
                    for sx in range(2):
                        dot(x + rx * 2 + sx, 990 + ry * 2 + sy, BRASS)
    x += 12

# --- encode ---------------------------------------------------------------
def png_bytes():
    raw = b"".join(b"\x00" + grid[y * W * 3:(y + 1) * W * 3] for y in range(H))
    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))

out = png_bytes()
outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(outdir, exist_ok=True)
with open(os.path.join(outdir, "entry.png"), "wb") as fh:
    fh.write(out)
print("entry.png:", len(out), "bytes")
