#!/usr/bin/env python3
"""Generate CHR-ROM (8KB) and data tables for the game. All art is original and procedural."""
import math, random, pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
BUILD = ROOT / 'build'; BUILD.mkdir(exist_ok=True)

# ---------------------------------------------------------------- tile banks
class Bank:
    def __init__(s, flips):
        s.tiles = [tuple([0]*64)]; s.map = {s.tiles[0]: (0, 0)}; s.flips = flips
    def add(s, t):
        t = tuple(t)
        if t in s.map: return s.map[t]
        i = len(s.tiles); s.tiles.append(t); s.map[t] = (i, 0)
        if s.flips:
            h = tuple(t[y*8+7-x] for y in range(8) for x in range(8))
            v = tuple(t[(7-y)*8+x] for y in range(8) for x in range(8))
            hv = tuple(t[63-k] for k in range(64))
            for f, a in ((h, 0x40), (v, 0x80), (hv, 0xC0)): s.map.setdefault(f, (i, a))
        return s.map[t]
    def chr(s):
        assert len(s.tiles) <= 256, len(s.tiles)
        out = bytearray()
        for t in s.tiles + [tuple([0]*64)]*(256-len(s.tiles)):
            for plane in (1, 2):
                for y in range(8):
                    out.append(sum((1 if t[y*8+x] & plane else 0) << (7-x) for x in range(8)))
        return bytes(out)

spr = Bank(True)
bg = Bank(False)

# ---------------------------------------------------------------- sprite parts
OX, OY, SZ = 64, 64, 128
def canvas():
    im = Image.new('L', (SZ, SZ), 0); return im, ImageDraw.Draw(im)
def P(*pts): return [(OX+x, OY+y) for x, y in pts]
def outline(im):
    src = im.copy(); a = src.load(); b = im.load()
    for y in range(1, SZ-1):
        for x in range(1, SZ-1):
            if not a[x, y] and (a[x-1, y] or a[x+1, y] or a[x, y-1] or a[x, y+1]): b[x, y] = 1
    return im

def cut(im, pal, anchor=None):
    """Slice a part into 8x8 sprites. Each row picks its own x origin, so a row of width w costs
    only ceil(w/8) sprites: this is what keeps us under the 8-sprites-per-scanline limit."""
    box = im.getbbox()
    if not box: return []
    offs = range(8) if anchor is None else [0 if anchor == 'top' else (box[1]-box[3]) % 8]
    best = None
    for oy in offs:
        cells = []
        for y in range(box[1]-oy, box[3], 8):
            row = im.crop((0, y, SZ, y+8)); rb = row.getbbox()
            x = rb[0] if rb else SZ
            while rb and x < rb[2]:
                sub = row.crop((x, 0, rb[2], 8)).getbbox()
                if not sub: break
                x += sub[0]
                cells.append((x, y, list(row.crop((x, 0, x+8, 8)).tobytes()))); x += 8
        if best is None or len(cells) < len(best): best = cells
    out = []
    for x, y, t in best:
        i, a = spr.add(t)
        out.append((x-OX, y-OY, i, a | pal))
    return out

def limb(d, a, b, w, c):
    d.line(P(a, b), fill=c, width=w)
    for p in (a, b):
        x, y = P(p)[0]; r = w//2-0.5
        d.ellipse((x-r, y-r, x+r, y+r), fill=c)

# legs: origin = between the feet on the ground; returns waist position
LEGS = {  # waist(x,y), back foot, front foot
    'stand':  ((0, -22), (-7, -2), (7, -2)),
    'walk1':  ((0, -23), (-3, -2), (5, -3)),
    'walk2':  ((0, -21), (-8, -2), (8, -2)),
    'crouch': ((0, -13), (-7, -2), (7, -2)),
    'jump':   ((0, -22), (-7, -9), (6, -6)),
    'lunge':  ((2, -18), (-14, -2), (13, -2)),
}
def draw_legs(name):
    (wx, wy), back, front = LEGS[name]
    im, d = canvas()
    for (fx, fy), side in ((back, -1), (front, 1)):
        knee = ((wx+fx)//2 + (3*side if name in ('crouch', 'jump') else 0), (wy+fy)//2)
        d.polygon(P((wx-4*(side < 0)-1, wy), (wx+4*(side > 0)+1, wy), (knee[0]+4, knee[1]),
                    (fx+3, fy-2), (fx-3, fy-2), (knee[0]-4, knee[1])), fill=2)
        d.rectangle([P((fx-2, fy-1))[0], P((fx+2, fy+1))[0]], fill=3)
    d.line(P((wx, wy+5), ((back[0]+front[0])//2, (wy+max(back[1], front[1]))//2+4)), fill=1, width=1)
    for (fx, fy) in (back, front):
        d.line(P(((wx+fx)//2, wy+7), (fx-1, fy-4)), fill=1, width=1)  # hakama pleats
    outline(im)
    im.paste(0, (0, 0, SZ, OY+wy))
    return im

# torso: origin = waist. hand = grip position, angle = blade direction (deg, ccw from forward)
TORSO = {
    'ready':   dict(lean=1,  hand=(9, -6),   angle=45,  elbow=(2, -7)),
    'windup':  dict(lean=-2, hand=(-7, -20), angle=135, elbow=(5, -14)),
    'slash':   dict(lean=5,  hand=(17, -10), angle=0,  elbow=(11, -11)),
    'low':     dict(lean=4,  hand=(14, -3),  angle=315, elbow=(8, -8)),
    'guard':   dict(lean=0,  hand=(9, -11), angle=90,  elbow=(3, -6)),
    'hurt':    dict(lean=-6, hand=(-13, -6), angle=225, elbow=(-12, -13)),
    'victory': dict(lean=0,  hand=(9, -21),  angle=90,  elbow=(10, -12)),
}
def draw_torso(name):
    v = TORSO[name]; L = v['lean']
    im, d = canvas()
    d.polygon(P((-5, 0), (5, 0), (L+6, -12), (L+4, -15), (L-4, -15), (L-6, -12)), fill=2)
    d.polygon(P((L-2, -15), (L+3, -15), (L+1, -9)), fill=3)     # collar
    d.line(P((L-3, -15), (L+1, -8)), fill=1); d.line(P((L+4, -15), (L+1, -8)), fill=1)
    d.rectangle([P((-5, -3))[0], P((5, -1))[0]], fill=1)          # obi
    d.point(P((-1, -2), (0, -2), (3, -2)), fill=3)
    sh = (L+2, -12); el = v['elbow']; h = v['hand']
    im2, d2 = canvas()
    limb(d2, sh, el, 6, 2); limb(d2, el, h, 4, 3)
    x, y = P(h)[0]; d2.ellipse((x-2, y-2, x+2, y+2), fill=3)
    outline(im2)
    outline(im)
    im.paste(im2, (0, 0), im2.point(lambda p: 255 if p else 0))
    im.paste(0, (0, OY, SZ, SZ))
    return im

WEAPONS = ['katana', 'naginata', 'kodachi', 'nodachi']
# Weapons are chains of reusable 8x8 segments. Only E, N and NE are stored; the PPU flip bits give the rest.
def seg(base, part):
    dx, dy = {'E': (1, 0), 'N': (0, -1), 'NE': (.7071, -.7071)}[base]
    t = []
    for y in range(8):
        for x in range(8):
            u, v = x-3.5, y-3.5
            al = u*dx + v*dy; pe = -u*dy + v*dx           # along / across
            full = 5.7 if base == 'NE' else 4
            r = (al + full)/(2*full); ap = abs(pe); c = 0   # r: 0 at tail, 1 at head
            if part in ('blade', 'tip'):
                if part == 'tip' and r > .6: c = 3 if ap < (1-r)*3 else 1 if ap < (1-r)*3+1 else 0
                else: c = 3 if -1.2 < pe < .2 else 2 if .2 <= pe < 1.1 else 1 if ap < 2 else 0
            elif part in ('thick', 'thicktip'):
                w0 = 1.6 if base == 'NE' else 2.2
                w = w0 if part == 'thick' or r < .5 else w0*(1-r)*2
                c = 3 if -w < pe < w*.4 else 2 if w*.4 <= pe < w else 1 if ap < w+1 else 0
            elif part == 'hilt':
                c = 2 if ap < 1.1 else 1 if ap < 2 else 0
                if .5 < r < .75 and ap < 3.2: c = 3
            elif part == 'pole':
                c = 2 if ap < 1.1 else 1 if ap < 2 else 0
            elif part == 'glaive':
                w = 3.4 if r < .6 else 3.4*(1-r)*2.5
                c = 3 if -w < pe < .8 else 2 if .8 <= pe < 1.6 and r < .7 else 1 if -w-1 < pe < 2.2 else 0
                if r < .15 and ap < 3: c = 2
            t.append(c)
    return t
SHAPE = {'katana': ['hilt', 'blade', 'tip'], 'naginata': ['pole', 'pole', 'pole', 'glaive'],
         'kodachi': ['hilt', 'tip'], 'nodachi': ['hilt', 'thick', 'thick', 'thicktip']}
DIRS = {0: ('E', 0, 1, 0), 45: ('NE', 0, 1, -1), 90: ('N', 0, 0, -1), 135: ('NE', 0x40, -1, -1),
        180: ('E', 0x40, -1, 0), 225: ('NE', 0xC0, -1, 1), 270: ('N', 0x80, 0, 1), 315: ('NE', 0x80, 1, 1)}
def weapon(kind, hand, ang):
    base, flip, dx, dy = DIRS[ang]; out = []
    parts = SHAPE[kind]; first = -1 if kind == 'naginata' else 0
    for k, part in enumerate(parts):
        if part == 'hilt': continue
        i, a = spr.add(seg(base, part.replace('thicktip', 'tip').replace('thick', 'blade') if base == 'NE' else part))
        out.append((hand[0]+(k+first)*8*dx-4, hand[1]+(k+first)*8*dy-4, i, a ^ flip | 2))
    return out

# heads 16x16 : . empty  k outline/hair  c cloth  s skin
HEADS = {
'hayato': ["....kk..........","...kkkk.........","....kkkkkk......","...kkkkkkkkk....",
           "..kkkkkkkkkkk...","..kkccccccccck..",".ck.kkssssssk...","cc..kkssksskk...",
           "c...kkssksssk...","....kkssssssk...","....kkssssskk...",".....kssskksk...",
           "......ksssssk...",".......kkkkk....",".......kssk.....","................"],
'shizuka':["................",".....kkkkk......","...cckkkkkkk....","..cccckkkkkkk...",
           "...cckkkkkkkk...","..kkckkkssskk...","..kkkkksssssk...",".kkkkkssksskk...",
           ".kkkkkssksssk...",".kkkkkssssssk...","kkkkkksssscsk...","kkkkk.kssssk....",
           "kkkk...kkkk.....","kkk....kssk.....",".kk.............","................"],
'kage':   ["................","......kkkk......","....kkcccckk....","...kcccccccck...",
           "..kcccccccccck..","..kcccsssssssk..","..kccsssksskk...","..kccssskssk....",
           "..kcccccccccck..",".ccccccccccck...","cccccccccccck...","cc..kcccccck....",
           "c....kkccck.....",".......kkk......",".......kcck.....","................"],
'gouki':  [".....kkkkkk.....","...kksssssskk...","..kssssssssssk..","..kccccccccccck.",
           ".ksssssssssssk..",".ksskssskkkskk..",".kksssssskssk...",".kkssssskkssk...",
           "..kkssssssssk...","..kkkkkksskkk...","..kkkkkkkkkkkk..","...kkkkkkkkkk...",
           "....kkkkkkkk....",".....kkkkkk.....","......kkkk......","................"],
}
def head_tiles(rows):
    cm = {'.': 0, 'k': 1, 'c': 2, 's': 3}
    rows = ['.'*16] + rows[:15]           # chin rests on the collar, no shared sprite row
    out = []
    for q in range(4):
        t = [cm[rows[(q//2)*8+y][(q % 2)*8+x]] for y in range(8) for x in range(8)]
        out.append(spr.add(t))
    return out

# pose: legs, torso, extra torso dy
POSES = [('stand','ready',0), ('walk1','ready',0), ('walk2','ready',0), ('crouch','ready',0), ('jump','ready',0),
         ('stand','windup',0), ('lunge','slash',0), ('crouch','guard',0), ('crouch','low',0), ('stand','guard',0),
         ('crouch','guard',1), ('walk2','hurt',0), (None,None,0), ('stand','victory',0), ('lunge','ready',0),
         ('jump','low',0), ('stand','ready',1)]

def draw_down():
    im, d = canvas()
    d.polygon(P((-8, -9), (10, -8), (18, -4), (18, -1), (-8, -1)), fill=2)
    d.line(P((-2, -5), (16, -4)), fill=1)
    d.rectangle([P((18, -4))[0], P((22, -1))[0]], fill=3)
    d.ellipse([P((-20, -11))[0], P((-9, -1))[0]], fill=3)
    d.pieslice([P((-22, -12))[0], P((-10, 0))[0]], 90, 270, fill=1)
    d.line(P((-6, -2), (6, -2)), fill=3, width=2)
    return outline(im)

body_cache = {}
def body(legs, torso, dy):
    if legs is None: return cut(draw_down(), 0)
    wx, wy = LEGS[legs][0]
    if (legs, 'L') not in body_cache: body_cache[(legs, 'L')] = cut(draw_legs(legs), 0, 'top')
    if (torso, 'T') not in body_cache: body_cache[(torso, 'T')] = cut(draw_torso(torso), 0, 'bottom')
    t = [(x+wx, y+wy+dy, i, a) for x, y, i, a in body_cache[(torso, 'T')]]
    return t + body_cache[(legs, 'L')]

bodies, heads_off, weapons = [], [], [[] for _ in WEAPONS]
for legs, torso, dy in POSES:
    bodies.append(body(legs, torso, dy))
    if legs is None:
        heads_off.append((0, -128))
    else:
        wx, wy = LEGS[legs][0]; L = TORSO[torso]['lean']
        heads_off.append((wx+L-8, wy+dy-32))
for k, kind in enumerate(WEAPONS):
    for legs, torso, dy in POSES:
        if legs is None:
            weapons[k].append(weapon(kind, (10, -4), 0)); continue
        v = TORSO[torso]; wx, wy = LEGS[legs][0]
        weapons[k].append(weapon(kind, (v['hand'][0]+wx, v['hand'][1]+wy+dy), v['angle']))
heads = [head_tiles(HEADS[n]) for n in ('hayato', 'shizuka', 'kage', 'gouki')]

# ---------------------------------------------------------------- effects (palette 3: red, orange, white)
def fx(fn, w=32, h=32):
    im, d = canvas(); fn(d); return cut(im, 3)
def f_arc(d):
    d.pieslice([P((-18, -16))[0], P((12, 16))[0]], -80, 70, fill=3)
    d.pieslice([P((-24, -15))[0], P((7, 15))[0]], -85, 80, fill=0)
def f_spark(d):
    for k in range(8):
        a = k*math.pi/4; r = 11 if k % 2 == 0 else 7
        d.line(P((0, 0), (r*math.cos(a), r*math.sin(a))), fill=3 if k % 2 == 0 else 2, width=2)
def f_blood(d):
    rnd = random.Random(7)
    for _ in range(16):
        x, y = rnd.randint(-8, 8), rnd.randint(-8, 8); r = rnd.choice((0, 1, 1, 2))
        d.ellipse([P((x-r, y-r))[0], P((x+r, y+r))[0]], fill=1)
def f_wave(d):
    d.pieslice([P((-12, -10))[0], P((8, 10))[0]], -100, 100, fill=3)
    d.pieslice([P((-18, -9))[0], P((3, 9))[0]], -100, 100, fill=0)
    d.line(P((-10, -4), (-1, -4)), fill=2); d.line(P((-12, 3), (1, 3)), fill=2)
def f_orb(d):
    d.ellipse([P((-7, -7))[0], P((7, 7))[0]], fill=1)
    d.ellipse([P((-4, -5))[0], P((6, 5))[0]], fill=2)
    d.ellipse([P((0, -3))[0], P((5, 2))[0]], fill=3)
    d.line(P((-13, -3), (-6, -3)), fill=2); d.line(P((-11, 3), (-5, 3)), fill=1)
def f_dust(d):
    for x, y, r in ((-6, 0, 3), (0, -2, 4), (6, 1, 2)):
        d.ellipse([P((x-r, y-r))[0], P((x+r, y+r))[0]], outline=3)
def f_cursor(d):
    d.polygon(P((-4, -4), (4, 0), (-4, 4)), fill=3)
effects = [fx(f_arc), fx(f_spark), fx(f_blood), fx(f_wave), fx(f_orb), fx(f_dust), fx(f_cursor)]

# ---------------------------------------------------------------- background
FONT = {}
glyphs = {
'0':"01110 10011 10101 10101 11001 10001 01110",'1':"00100 01100 00100 00100 00100 00100 01110",
'2':"01110 10001 00001 00110 01000 10000 11111",'3':"11110 00001 00001 01110 00001 00001 11110",
'4':"00010 00110 01010 10010 11111 00010 00010",'5':"11111 10000 11110 00001 00001 10001 01110",
'6':"00110 01000 10000 11110 10001 10001 01110",'7':"11111 00001 00010 00100 01000 01000 01000",
'8':"01110 10001 10001 01110 10001 10001 01110",'9':"01110 10001 10001 01111 00001 00010 01100",
'A':"01110 10001 10001 11111 10001 10001 10001",'B':"11110 10001 10001 11110 10001 10001 11110",
'C':"01110 10001 10000 10000 10000 10001 01110",'D':"11100 10010 10001 10001 10001 10010 11100",
'E':"11111 10000 10000 11110 10000 10000 11111",'F':"11111 10000 10000 11110 10000 10000 10000",
'G':"01110 10001 10000 10111 10001 10001 01111",'H':"10001 10001 10001 11111 10001 10001 10001",
'I':"01110 00100 00100 00100 00100 00100 01110",'J':"00111 00010 00010 00010 00010 10010 01100",
'K':"10001 10010 10100 11000 10100 10010 10001",'L':"10000 10000 10000 10000 10000 10000 11111",
'M':"10001 11011 10101 10101 10001 10001 10001",'N':"10001 10001 11001 10101 10011 10001 10001",
'O':"01110 10001 10001 10001 10001 10001 01110",'P':"11110 10001 10001 11110 10000 10000 10000",
'R':"11110 10001 10001 11110 10100 10010 10001",'S':"01111 10000 10000 01110 00001 00001 11110",
'T':"11111 00100 00100 00100 00100 00100 00100",'U':"10001 10001 10001 10001 10001 10001 01110",
'V':"10001 10001 10001 10001 10001 01010 00100",'W':"10001 10001 10001 10101 10101 10101 01010",
'X':"10001 10001 01010 00100 01010 10001 10001",'Y':"10001 10001 01010 00100 00100 00100 00100",
'Z':"11111 00001 00010 00100 01000 10000 11111",'.':"00000 00000 00000 00000 00000 01100 01100",
'!':"00100 00100 00100 00100 00100 00000 00100",'-':"00000 00000 00000 11111 00000 00000 00000",
'>':"01000 00100 00010 00001 00010 00100 01000",'<':"00010 00100 01000 10000 01000 00100 00010",
}
for ch, g in glyphs.items():
    t = [0]*64
    for y, row in enumerate(g.split()):
        for x, b in enumerate(row):
            if b == '1':
                t[y*8+x+1] = 3
    FONT[ch] = bg.add(t)[0]
FONT[' '] = 0
# HP / rage bar tiles: 0..8 pixels filled
BARS = []
for n in range(9):
    t = [0]*64
    for x in range(8):
        t[8+x] = t[48+x] = 1
        for y in range(2, 6): t[y*8+x] = 3 if x < n else 2
        if x < n: t[16+x] = 1
    BARS.append(bg.add(t)[0])
RBARS = []
for n in range(9):
    t = [0]*64
    for x in range(8):
        t[8+x] = t[48+x] = 1
        if x < n:
            for y in range(2, 6): t[y*8+x] = 2
    RBARS.append(bg.add(t)[0])
t = [0]*64
for y in range(8):
    for x in range(8):
        if abs(x-3.5)+abs(y-3.5) <= 3.5: t[y*8+x] = 3 if abs(x-3.5)+abs(y-3.5) > 1.5 else 2
WINMARK = bg.add(t)[0]

# title logo (two kanji) on nametable 1
def text_screen(rows):
    nt = [[0]*32 for _ in range(30)]
    for y, s in rows:
        x = (32-len(s))//2
        for i, ch in enumerate(s): nt[y][x+i] = FONT[ch]
    return nt
title = text_screen([(13, "ZANKON"), (15, "SAMURAI SPIRIT DUEL"), (26, "NROM ONLY - NO MAPPER"), (28, "ORIGINAL HOMEBREW")])
for y, m in ((18, '1P VS CPU'), (20, '1P VS 2P'), (22, 'CPU VS CPU')):
    for i, ch in enumerate(m): title[y][11+i] = FONT[ch]
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 62, index=0)
logo = Image.new('L', (128, 64), 0); ld = ImageDraw.Draw(logo)
for i, ch in enumerate('斬魂'):
    m = Image.new('1', (64, 64), 0); ImageDraw.Draw(m).text((32, 32), ch, font=font, fill=1, anchor='mm')
    px = m.load()
    for y in range(64):
        for x in range(64):
            if px[x, y]: logo.putpixel((i*64+x, y), 2 if y > 30 else 3)
            elif any(0 <= x+a < 64 and 0 <= y+b < 64 and px[x+a, y+b] for a in (-2, 0, 2) for b in (-2, 0, 2)):
                logo.putpixel((i*64+x, y), 1)

# stage picture (palette indices 0..3)
W, H = 256, 240
st = Image.new('L', (W, H), 0); d = ImageDraw.Draw(st); px = st.load()
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
def grad(y0, y1, c0, c1, steps=4):
    for y in range(y0, y1):
        lv = int((y-y0)/(y1-y0)*steps+0.5)/steps*16
        for x in range(W): px[x, y] = c1 if BAYER[y % 4][x % 4] < lv else c0
grad(48, 80, 0, 1); grad(80, 136, 1, 2); d.rectangle((0, 136, 255, 175), fill=2)
d.ellipse((152, 68, 215, 131), fill=3)                                # sun / moon
d.polygon([(8, 168), (80, 88), (112, 88), (184, 168)], fill=1)        # mount
d.polygon([(80, 88), (112, 88), (128, 106), (116, 102), (108, 112), (98, 100), (88, 110), (80, 101), (66, 104)], fill=3)
for cx, cy in ((24, 72), (200, 120), (112, 68)):
    for k, (a, w) in enumerate(((0, 40), (-8, 56), (8, 32))):
        d.rectangle((cx+a-8, cy+k*3, cx+a-8+w, cy+k*3+1), fill=3 if cy < 100 else 1)
# pagoda silhouette
for k in range(4):
    y = 96+k*20; w = 14+k*4
    d.polygon([(32-w-10, y+10), (32-w//2, y), (32+w//2, y), (32+w+10, y+10)], fill=0)
    d.rectangle((32-w+4, y+10, 32+w-4, y+20), fill=0)
    for x in range(32-w+9, 32+w-8, 8): d.rectangle((x, y+13, x+2, y+17), fill=3)
d.rectangle((31, 80, 33, 96), fill=0)
# torii
d.polygon([(168, 112), (256, 112), (248, 121), (176, 121)], fill=0)
d.rectangle((180, 128, 244, 133), fill=0)
for x in (188, 228): d.rectangle((x, 120, x+8, 175), fill=0)
d.rectangle((208, 121, 215, 128), fill=0)
rnd = random.Random(3)
for x in range(0, 256, 8):                                             # distant pines
    h = rnd.choice((8, 12, 16))
    d.polygon([(x-4, 176), (x+4, 176-h), (x+12, 176)], fill=0)
# railing (palette 2)
d.rectangle((0, 176, 255, 191), fill=0)
d.rectangle((0, 177, 255, 180), fill=2); d.line((0, 177, 255, 177), fill=3)
d.rectangle((0, 186, 255, 188), fill=1)
for x in range(0, 256, 32):
    d.rectangle((x+12, 178, x+19, 191), fill=2); d.line((x+13, 178, x+13, 191), fill=3)
    d.rectangle((x+13, 176, x+18, 177), fill=3)
# plank floor (palette 3)
d.rectangle((0, 192, 255, 239), fill=2)
for y in (192, 200, 210, 222): d.line((0, y, 255, y), fill=1); d.line((0, y+1, 255, y+1), fill=3)
for k, (y0, y1) in enumerate(((192, 200), (200, 210), (210, 222), (222, 240))):
    for x in range((k*24) % 64, 256, 64): d.line((x, y0, x, y1), fill=1)
d.rectangle((0, 232, 255, 239), fill=1)
for x in range(0, 256, 16): d.line((x, 234, x+7, 234), fill=2)

def tiles_of(img, w, h):
    return [tuple(img.crop((x, y, x+8, y+8)).tobytes()) for y in range(0, h, 8) for x in range(0, w, 8)]
logo_t = tiles_of(logo, 128, 64)
for k, t in enumerate(logo_t): title[3+k//16][8+k % 16] = bg.add(t)[0]
# stage tiles, merging the closest pairs until they fit
want = tiles_of(st, W, H)
from collections import Counter
cnt = Counter(want); room = 256 - len(bg.tiles)
uniq = [t for t in cnt if t not in bg.map]
alias = {}
def dist(a, b): return sum(x != y for x, y in zip(a, b))
while len(uniq) > room:
    best = min(((dist(a, b)*min(cnt[a], cnt[b]), i, j) for i, a in enumerate(uniq) for j, b in enumerate(uniq) if i < j))
    _, i, j = best
    if cnt[uniq[i]] < cnt[uniq[j]]: i, j = j, i
    keep, drop = uniq[i], uniq[j]
    alias[drop] = keep; cnt[keep] += cnt[drop]; uniq.pop(j)
def resolve(t):
    while t in alias: t = alias[t]
    return bg.add(t)[0]
ids = [resolve(t) for t in want]
stage = [ids[y*32:y*32+32] for y in range(30)]

def attrs(palfn):
    out = []
    for ay in range(8):
        for ax in range(8):
            b = 0
            for q, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                b |= palfn(ax*2+dx, ay*2+dy) << (q*2)
            out.append(b)
    return out
stage_attr = attrs(lambda bx, by: 0 if by < 3 else 1 if by < 11 else 2 if by < 12 else 3)
title_attr = attrs(lambda bx, by: 0)

# ---------------------------------------------------------------- DPCM samples
def dpcm(samples):
    level, bits = 32, []
    for s in samples:
        b = 1 if s > level else 0
        level = min(63, level+1) if b else max(0, level-1)
        bits.append(b)
    n = (len(bits)//8 - 1)//16*16 + 1
    return bytes(sum(bits[i*8+k] << k for k in range(8)) for i in range(n))
R = 33144
rnd = random.Random(11)
thud = [32 + 31*math.exp(-i/1500)*(math.sin(2*math.pi*(140-i*0.02)*i/R) + 0.6*(rnd.random()-0.5)*math.exp(-i/400)) for i in range(6000)]
clang = [32 + 24*math.exp(-i/1800)*(math.sin(2*math.pi*2210*i/R)+math.sin(2*math.pi*3330*i/R)*0.7+(rnd.random()-0.5)*math.exp(-i/200)) for i in range(5200)]
samples = [dpcm(thud), dpcm(clang)]

# ---------------------------------------------------------------- output
(BUILD/'chr.bin').write_bytes(spr.chr() + bg.chr())
asm = ['; generated by tools/art.py']
def bytes_(label, data):
    asm.append(label + ':')
    for i in range(0, len(data), 16):
        asm.append('  .byte ' + ','.join('$%02X' % (v & 255) for v in data[i:i+16]))
def meta(label, lst):
    data = []
    for x, y, i, a in lst: data += [y, i, a, x]
    bytes_(label, data + [0x80])
def table(label, names):
    asm.append(label + ':'); asm.append('  .word ' + ','.join(names))
asm.append('.segment "RODATA"')
for i, m in enumerate(bodies): meta('body%d' % i, m)
for k in range(4):
    for i, m in enumerate(weapons[k]): meta('weap%d_%d' % (k, i), m)
for i, m in enumerate(effects): meta('fx%d' % i, m)
table('body_tbl', ['body%d' % i for i in range(len(POSES))])
table('weap_tbl', ['weap%d_%d' % (k, i) for k in range(4) for i in range(len(POSES))])
table('fx_tbl', ['fx%d' % i for i in range(len(effects))])
bytes_('head_x', [h[0] for h in heads_off]); bytes_('head_y', [h[1] for h in heads_off])
bytes_('head_tile', [t for h in heads for t, a in h]); bytes_('head_attr', [a for h in heads for t, a in h])
bytes_('nt_stage', sum(stage, []) + stage_attr)
bytes_('nt_title', sum(title, []) + title_attr)
bytes_('bar_tiles', BARS)
bytes_('rbar_tiles', RBARS)
bytes_('jump_arc', [round(4*54*t*(36-t)/1296) for t in range(37)])
asm.append('WINMARK = %d' % WINMARK)
for i, s in enumerate(samples):
    asm.append('.segment "DMC"'); asm.append('.align 64'); bytes_('smp%d' % i, s)
    asm.append('SMP%d_LEN = %d' % (i, (len(s)-1)//16))
(BUILD/'data.inc').write_text('\n'.join(asm) + '\n')
cm = ['.charmap %d, %d' % (ord(c), v) for c, v in FONT.items()]
(BUILD/'charmap.inc').write_text('\n'.join(cm) + '\n')
print('sprite tiles', len(spr.tiles), 'bg tiles', len(bg.tiles), 'merged', len(alias))
