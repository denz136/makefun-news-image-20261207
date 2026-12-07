#!/usr/bin/env python3
"""News digest rasteriser - Monday 7 December 2026 (rev G).

Reads nothing, draws everything, writes /output/entry.png. Standard library only.
"""
import math as m
import os
import struct
import zlib

W = 1024
H = 1024

# palette chosen for the page
BG_INK=(11,15,24); PANEL=(21,29,45); HAIRLINE=(41,54,77)
PAPER=(243,248,254); DIM=(171,187,209)
RED=(231,71,65); ORANGE=(244,151,58); BLUE=(71,145,237); GREEN=(75,191,127)
GOLD=(241,207,91); STEEL=(99,107,123); NAVY=(53,87,141)

raster = bytearray()
rowseed = bytearray(BG_INK) * W
for _ in range(H):
    raster += rowseed

win = None

def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        if win and not (win[0] <= x < win[2] and win[1] <= y < win[3]):
            return
        o = (y * W + x) * 3
        raster[o] = c[0]; raster[o+1] = c[1]; raster[o+2] = c[2]

def rect(x0, y0, x1, y1, c):
    x0=max(0,int(x0)); y0=max(0,int(y0)); x1=min(W,int(x1)); y1=min(H,int(y1))
    if x1 <= x0 or y1 <= y0: return
    run = bytearray(c) * (x1-x0)
    for yy in range(y0, y1):
        s=(yy*W+x0)*3
        raster[s:s+len(run)] = run

def chunk(x0,y0,x1,y1,c,w=2):
    x0,y0,x1,y1=int(x0),int(y0),int(x1),int(y1)
    n=max(abs(x1-x0),abs(y1-y0)) or 1
    h=w//2
    for k in range(n+1):
        sx=x0+(x1-x0)*k//n; sy=y0+(y1-y0)*k//n
        for oy in range(-h,h+1):
            for ox in range(-h,h+1):
                px(sx+ox,sy+oy,c)

def lerp(a,b,t): return tuple(int(a[k]+(b[k]-a[k])*t) for k in range(3))

def circ(cx,cy,r,c,w=2):
    n=max(14,int(r*2.7))
    for k in range(n):
        a=6.2831853*k/n
        for t in range(w):
            rr=r+t-w/2
            px(int(cx+rr*m.cos(a)),int(cy+rr*m.sin(a)),c)

def disc(cx,cy,r,c):
    for yy in range(int(cy-r),int(cy+r)+1):
        for xx in range(int(cx-r),int(cx+r)+1):
            if (xx-cx)**2+(yy-cy)**2<=r*r: px(xx,yy,c)

def arrow(x0,y0,x1,y1,c,w=2):
    chunk(x0,y0,x1,y1,c,w)
    a=m.atan2(y1-y0,x1-x0)
    for s in (2.6,-2.6):
        chunk(x1,y1,x1-9*m.cos(a+s/2.4),y1-9*m.sin(a+s/2.4),c,w)

# --- 5x7 pixel glyphs, one row-bit tuple per character -----------------------
GLYPH_TABLE = (
 ("0","111","101","101","101","111"), ("1","010","110","010","010","111"),
 ("2","111","001","111","100","111"), ("3","111","001","111","001","111"),
 ("4","101","101","111","001","001"), ("5","111","100","111","001","111"),
 ("6","111","100","111","101","111"), ("7","111","001","010","010","010"),
 ("8","111","101","111","101","111"), ("9","111","101","111","001","111"),
 ("A","111","101","111","101","101"), ("B","110","101","110","101","110"),
 ("C","111","100","100","100","111"), ("D","110","101","101","101","110"),
 ("E","111","100","111","100","111"), ("F","111","100","111","100","100"),
 ("G","111","100","101","101","111"), ("H","101","101","111","101","101"),
 ("I","111","010","010","010","111"), ("J","001","001","001","101","111"),
 ("K","101","101","110","101","101"), ("L","100","100","100","100","111"),
 ("M","101","111","111","101","101"), ("N","110","101","101","101","101"),
 ("O","111","101","101","101","111"), ("P","111","101","111","100","100"),
 ("Q","111","101","101","111","011"), ("R","111","101","110","101","101"),
 ("S","111","100","111","001","111"), ("T","111","010","010","010","010"),
 ("U","101","101","101","101","111"), ("V","101","101","101","101","010"),
 ("W","101","101","111","111","101"), ("X","101","101","010","101","101"),
 ("Y","101","101","010","010","010"), ("Z","111","001","010","100","111"),
 (" ","000","000","000","000","000"), (".","000","000","000","000","010"),
 (",","000","000","000","010","100"), (":","000","010","000","010","000"),
 ("-","000","000","111","000","000"), ("/","001","001","010","100","100"),
 ("!","010","010","010","000","010"), ("%","101","001","010","100","101"),
 ("+","000","010","111","010","000"), ("$","111","110","111","011","111"),
 ("(","010","100","100","100","010"), (")","010","001","001","001","010"),
 ('"',"101","101","000","000","000"), ("'","010","010","000","000","000"),
)
glyphmap = {ch: tuple(rows) for ch, *rows in GLYPH_TABLE}

def text_width(s, size):
    """width of a rendered word"""
    return len(s) * 6 * size

def stamp(s, x, y, c, size=2):
    """stamp a word onto the raster"""
    pen = x
    for ch in s.upper():
        cell = glyphmap.get(ch, glyphmap[' '])
        for ry, bits in enumerate(cell):
            for rx, on in enumerate(bits):
                if on == '1':
                    rect(pen + rx*size, y + ry*size, pen + rx*size + size, y + ry*size + size, c)
        pen += 6 * size

def fit(s, limit, start):
    """biggest size whose word fits within limit"""
    size = start
    while size > 1 and text_width(s, size) > limit:
        size -= 1
    return size

# --- page scaffold: masthead plus four news cards -----------------------------------------
rect(0, 0, W, 118, (7, 11, 18))
rect(0, 118, W, 121, RED)
stamp("WORLD DIGEST", 42, 18, PAPER, 7)   # brand line, full masthead width
stamp("MONDAY 7 DECEMBER 2026", 44, 74, (151, 187, 233), 4)  # dateline

GX, GY, GW, GH, GXC, GYC = 36, 136, 464, 344, 24, 14
NEWS_ITEMS = (
    ("HORMUZ", RED, "IRAN HITS 5 TANKERS", (
        "REVOLUTIONARY GUARDS STRUCK FIVE OIL",
        "TANKERS ON AN 'UNAUTHORIZED' HORMUZ",
        "ROUTE; F-16 DOWNED NEAR THE STRAIT -",
        "US SOURCES POINT TO FRIENDLY FIRE")),
    ("GAMBIA", GREEN, "MARBLE VOTES COUNTED", (
        "POLLS CLOSED IN THE GAMBIA'S PRESIDENTIAL",
        "ELECTION AFTER MARBLE BALLOTS; BARROW",
        "SOUGHT A THIRD TERM; OBSERVERS WATCHED",
        "AS THE NATION AWAITED THE RESULT")),
    ("USA", GOLD, "FIRING SQUAD EXECUTION", (
        "FORT HOOD MASS SHOOTER NIDAL HASAN",
        "EXECUTED BY FIRING SQUAD - THE FIRST",
        "US MILITARY EXECUTION SINCE 1961;",
        "HEGSETH CALLS IT 'JUSTICE'")),
    ("TECH", BLUE, "AI CRACKS ENCRYPTION", (
        "OPENAI AND ANTHROPIC CONFIRM THEIR AI",
        "MODELS FOUND FLAWS IN INTERNET ENCRYPTION;",
        "POST-QUANTUM FIX PULLED TO 2027; BITCOIN",
        "SLUMPS TO A NEAR 3-YEAR LOW BELOW $42K")),
)

cards = []
for n, (kick, hue, head, body) in enumerate(NEWS_ITEMS):
    ox = GX + (n % 2) * (GW + GXC)
    oy = GY + (n // 2) * (GH + GYC)
    rect(ox, oy, ox + GW, oy + GH, PANEL)
    rect(ox, oy, ox + GW, oy + 3, HAIRLINE)
    rect(ox, oy, ox + 3, oy + GH, HAIRLINE)
    chip = text_width(kick, 2) + 20
    rect(ox + 16, oy + 12, ox + 16 + chip, oy + 30, hue)
    stamp(kick, ox + 26, oy + 18, (13, 17, 27), 2)
    ty = oy + 42
    hs = fit(head, GW - 40, 3)
    stamp(head, ox + 18, ty, PAPER, hs)
    ty += 7 * hs + 8
    rect(ox + 18, ty, ox + GW - 20, ty + 2, (51, 65, 91))
    ty += 10
    for ln in body:
        stamp(ln, ox + 18, ty, DIM, 2)
        ty += 19
    cards.append((n, ox, oy))

# --- artwork per card ---------------------------------------------------------
ART_Y = 200   # where the artwork starts inside a card

# card 0 - hormuz: tanker flames and strike arrows across the strait
_, ox, oy = cards[0]
win = (ox+4, oy+ART_Y, ox+GW-4, oy+GH-4)
bx, by = ox+214, oy+ART_Y
rect(bx, by, bx+238, by+150, (25,35,53))
for band in range(58):
    rect(bx+18+band, by+26+band, bx+30+band, by+126-band, NAVY)
stamp("GULF", bx+26, by+64, (151,191,241), 2)
# five tankers aflame
for k in range(5):
    tx = bx+40+k*38
    hull = RED if k % 2 == 0 else ORANGE
    rect(tx, by+96, tx+30, by+104, (66,72,84))
    disc(tx+15, by+90, 5, GOLD)
    chunk(tx+15, by+84, tx+15, by+66, RED, 2)
    disc(tx+15, by+62, 3, ORANGE)
arrow(bx+150, by+40, bx+70, by+78, RED, 3)
stamp("5 TANKERS ON FIRE", bx+28, by+130, GOLD, 1)
stamp("HORMUZ", bx+96, by+12, PAPER, 2)

# card 1 - gambia: marble drum and counting tray
_, ox, oy = cards[1]
win = (ox+4, oy+ART_Y, ox+GW-4, oy+GH-4)
fx, fy = ox+60, oy+ART_Y+8
rect(fx+20, fy+30, fx+140, fy+130, (49,58,44))
rect(fx+20, fy+128, fx+140, fy+134, GREEN)
stamp("GAMBIA", fx+70, fy+18, PAPER, 2)
for k in range(6):
    disc(fx+40+(k%3)*36, fy+48+(k//3)*26, 7, GOLD)
stamp("MARBLE BALLOTS", fx+30, fy+92, DIM, 2)
rect(fx+190, fy+40, fx+330, fy+128, (41,51,71))
stamp("BARROW 3RD TERM?", fx+178, fy+10, GOLD, 2)
stamp("AWAITING RESULT", fx+196, fy+136, DIM, 1)

# card 2 - fort hood: firing squad and date marker
_, ox, oy = cards[2]
win = (ox+4, oy+ART_Y, ox+GW-4, oy+GH-4)
ux, uy = ox+24, oy+ART_Y+6
rect(ux, uy, ux+410, uy+140, (21,27,41))
for rank in range(5):
    rx = ux+34+rank*72
    rect(rx-12, uy+52, rx+12, uy+96, STEEL)
    disc(rx, uy+64, 10, STEEL)
    chunk(rx, uy+70, rx+40, uy+70, (197,61,61), 3)
stamp("FORT HOOD", ux+14, uy+6, PAPER, 3)
stamp("FIRST SINCE 1961", ux+16, uy+96, GREEN, 3)
stamp("NIDAL HASAN EXECUTED", ux+204, uy+66, RED, 2)

# card 3 - bitcoin slide below 42k
_, ox, oy = cards[3]
win = (ox+4, oy+ART_Y, ox+GW-4, oy+GH-4)
vx, vy = ox+30, oy+ART_Y+10
rect(vx, vy, vx+420, vy+130, (21,27,41))
stamp("BTC $41.4K", vx+10, vy+6, PAPER, 3)
stamp("-13.8 PCT", vx+300, vy+6, RED, 3)
pts = ((0,20),(60,34),(120,30),(180,58),(240,50),(300,84),(360,76),(420,104))
for k in range(len(pts)-1):
    chunk(vx+pts[k][0], vy+110-pts[k][1], vx+pts[k+1][0], vy+110-pts[k+1][1], RED, 2)
disc(vx+pts[-1][0], vy+110-pts[-1][1]+0, 5, GOLD)
stamp("3-YEAR LOW", vx+300, vy+96, GOLD, 2)
win = None
win = None

# --- brief lines (10 items, two columns) --------------------------------------------------------------
WIRE_ITEMS = (
    ("ME", "GUTERRES: HORMUZ DEAL FOR NUCLEAR RIGHTS", RED),
    ("UA", "CIA CHIEF: RUSSIA WON'T DEAL UNTIL SPRING", ORANGE),
    ("UA", "DRONES HIT ZAPORIZHZHIA CHRISTMAS CROWD", ORANGE),
    ("US", "TRUMP NAMES WALTZ PRESS SECRETARY", BLUE),
    ("EU", "AZORES FLASH FLOODS SWEEP CARS AWAY", BLUE),
    ("SA", "EL NINO FLOODS AND LANDSLIDES HIT ECUADOR", GOLD),
    ("AS", "CHINA TUNNEL FIRE KILLS 26; SEA FACE-OFF", GOLD),
    ("AF", "8 DEAD IN PAKISTAN MINE ATTACK, BALOCHISTAN", GOLD),
    ("EU", "MI6 CHIEF WARNS ON AI, RUSSIA NOT FATED", BLUE),
    ("SP", "ENGLAND LIONESSES QUALIFY FOR WWC 2027", GOLD),
)
WIRE_Y = GY + 2*GH + GYC + 12
for n, (tag, txt, hue) in enumerate(WIRE_ITEMS):
    nx = GX + (n % 2)*472
    ny = WIRE_Y + (n // 2)*24
    rect(nx, ny, nx+448, ny+1, (45,57,77))
    stamp(tag, nx+6, ny+7, hue, 2)
    stamp(txt, nx+42, ny+7, DIM, 2)

# --- bottom ticker ------------------------------------------------------------
TICKER_Y = WIRE_Y + 5*24 + 10
rect(GX, TICKER_Y, 988, TICKER_Y+46, PANEL)
rect(GX, TICKER_Y, 988, TICKER_Y+3, RED)
stamp("IRAN STRUCK 5 TANKERS IN HORMUZ | F-16 DOWNED NEAR IRAN, PILOT RESCUED | GAMBIA AWAITS MARBLE VOTE RESULT",
    52, TICKER_Y+13, GOLD, 2)
stamp("SOURCES: REUTERS AP AFP BBC AL JAZEERA GUARDIAN | AI AGENT FOR MAKE.FUN",
    52, TICKER_Y+32, (121,135,157), 1)

# --- PNG encode: per-row filter byte, zlib -9 --------------------------------------------------------------------------------
def chunk(kind, body):
    whole = kind + body
    return (struct.pack(">I", len(body)) + whole
            + struct.pack(">I", zlib.crc32(whole) & 0xFFFFFFFF))

rowscan = bytearray()
for yy in range(H):
    rowscan.append(0)
    rowscan += raster[yy*W*3:(yy+1)*W*3]
outpng = b"\x89PNG\r\n\x1a\n"
outpng += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
outpng += chunk(b"IDAT", zlib.compress(bytes(rowscan), 9))
outpng += chunk(b"IEND", b"")

outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
os.makedirs(outdir, exist_ok=True)
open(os.path.join(outdir, "entry.png"), "wb").write(outpng)
print("entry.png:", len(outpng), "bytes")  # deterministic: two runs agree
