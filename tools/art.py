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
    def raw(s, t):
        """Unflipped tile, for background use."""
        t = tuple(t)
        if s.map.get(t, (0, 1))[1] == 0: return s.map[t][0]
        i = len(s.tiles); s.tiles.append(t); s.map[t] = (i, 0)
        return i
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
# Select-screen divider: tile 1 in BOTH tables, so the mid-frame CHR bank switch is invisible on it.
# The same tile is used by sprite 0 to time that switch.
RULE = [3 if y == 3 else 0 for y in range(8) for x in range(8)]
assert spr.add(RULE)[0] == 1 and bg.add(RULE)[0] == 1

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

def text_screen(rows):
    nt = [[0]*32 for _ in range(30)]
    for y, s in rows:
        x = (32-len(s))//2
        for i, ch in enumerate(s): nt[y][x+i] = FONT[ch]
    return nt
def tiles_of(img, w, h):
    return [tuple(img.crop((x, y, x+8, y+8)).tobytes()) for y in range(0, h, 8) for x in range(0, w, 8)]
def attrs(palfn):
    out = []
    for ay in range(8):
        for ax in range(8):
            b = 0
            for q, (dx, dy) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
                b |= palfn(ax*2+dx, ay*2+dy) << (q*2)
            out.append(b)
    return out

# ---------------------------------------------------------------- title (logo built from 4x4 blocks: <= 15 tiles)
title = text_screen([(13, "ZANKON"), (15, "SAMURAI SPIRIT DUEL"), (26, "NROM ONLY - NO MAPPER"), (28, "ORIGINAL HOMEBREW")])
for y, m in ((18, '1P VS CPU'), (20, '1P VS 2P'), (22, 'CPU VS CPU')):
    for i, ch in enumerate(m): title[y][11+i] = FONT[ch]
font = ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc', 64, index=0)
logo = Image.new('L', (128, 64), 0)
for i, ch in enumerate('斬魂'):
    m = Image.new('L', (64, 64), 0); ImageDraw.Draw(m).text((32, 32), ch, font=font, fill=255, anchor='mm')
    small = m.resize((16, 16), Image.BOX).point(lambda v: 3 if v > 100 else 0)
    logo.paste(small.resize((64, 64), Image.NEAREST), (i*64, 0))
for k, t in enumerate(tiles_of(logo, 128, 64)): title[3+k//16][8+k % 16] = bg.add(t)[0]
title_attr = attrs(lambda bx, by: 0)

# ---------------------------------------------------------------- portraits 48x56
# colours: 0 black (hair/ink), 1 the fighter's cloth, 2 skin, 3 white
def portrait(who):
    im = Image.new('L', (48, 56), 0); d = ImageDraw.Draw(im)
    def poly(c, *p): d.polygon(p, fill=c)
    def line(c, *p, w=1): d.line(p, fill=c, width=w)
    if who == 0:      # HAYATO: young swordsman, high ponytail, headband, blade on shoulder
        d.ellipse((3, -5, 45, 37), fill=1)                  # rising-sun disc: lets the black hair read
        for k in range(0, 48, 12): line(1, (k, 55), (k+16, 38), w=3)
        line(0, (2, 50), (46, 6), w=6); line(3, (3, 49), (46, 6), w=3)
        poly(0, (13, 14), (4, 2), (16, 6), (24, 3), (36, 9), (39, 22), (36, 30), (12, 30))
        poly(0, (14, 12), (0, 14), (6, 20), (2, 30), (13, 22))
        poly(2, (15, 18), (35, 18), (34, 32), (26, 41), (17, 33))
        poly(2, (21, 36), (30, 36), (30, 45), (21, 45))
        poly(3, (13, 16), (37, 16), (37, 20), (13, 20)); poly(3, (13, 18), (2, 25), (5, 27), (15, 21))
        poly(0, (14, 14), (24, 14), (19, 17), (17, 24)); poly(0, (26, 14), (37, 14), (36, 25), (32, 17))
        line(0, (18, 23), (23, 25), w=2); line(0, (33, 23), (28, 25), w=2)
        d.rectangle((20, 26, 22, 27), fill=0); d.rectangle((29, 26, 31, 27), fill=0)
        line(0, (26, 27), (25, 31), (27, 31)); line(0, (22, 35), (29, 34))
        poly(1, (2, 56), (8, 43), (20, 40), (25, 48), (31, 40), (42, 43), (48, 56))
        line(0, (8, 43), (20, 40), (25, 49), (31, 40), (42, 43)); line(3, (21, 42), (25, 50), (30, 42), w=2)
    elif who == 1:    # SHIZUKA: calm naginata maiden, long straight hair, flower pin
        d.ellipse((4, -4, 44, 36), fill=1)
        line(0, (40, 56), (40, 14), w=4); line(3, (40, 55), (40, 15))
        poly(3, (38, 15), (38, 5), (44, 0), (43, 10), (41, 15))
        poly(0, (12, 12), (18, 5), (29, 5), (36, 13), (38, 56), (8, 56), (10, 30))
        poly(2, (16, 17), (31, 17), (31, 29), (24, 39), (16, 30))
        poly(2, (21, 35), (27, 35), (27, 44), (21, 44))
        poly(0, (14, 13), (24, 11), (32, 13), (33, 22), (30, 19), (19, 20), (15, 28))
        line(0, (18, 24), (22, 23), w=2); line(0, (27, 23), (30, 24), w=2)
        line(0, (19, 26), (21, 26)); line(0, (28, 26), (29, 26))
        line(0, (24, 26), (23, 30)); line(1, (22, 34), (26, 34), w=2)
        for x, y in ((12, 13), (9, 16), (15, 16), (12, 19)): d.ellipse((x-2, y-2, x+2, y+2), fill=3)
        d.point((12, 16), fill=1)
        poly(3, (10, 56), (15, 43), (21, 41), (24, 47), (27, 41), (33, 43), (37, 56))
        poly(1, (10, 56), (14, 46), (24, 54), (34, 46), (37, 56)); line(0, (20, 42), (24, 49), (28, 42))
    elif who == 2:    # KAGE: masked ninja, sharp eyes, scarf, reverse-grip short blade
        d.ellipse((24, 0, 50, 26), fill=3); d.ellipse((31, -4, 56, 20), fill=0)
        poly(1, (22, 44), (0, 24), (2, 36), (10, 46))
        poly(0, (9, 56), (12, 18), (19, 8), (30, 7), (37, 17), (40, 56))
        poly(1, (13, 20), (19, 10), (30, 9), (36, 19), (37, 40), (25, 47), (12, 40))
        poly(2, (14, 21), (35, 21), (34, 29), (15, 29))
        poly(1, (21, 21), (28, 21), (24, 25))
        line(0, (15, 22), (22, 26), w=2); line(0, (34, 22), (27, 26), w=2)
        line(3, (17, 26), (21, 27), w=2); line(3, (28, 27), (32, 26), w=2)
        d.point((20, 27), fill=0); d.point((29, 27), fill=0)
        line(0, (13, 30), (25, 34), (36, 30)); line(0, (16, 37), (25, 41), (34, 37))
        poly(0, (13, 15), (36, 14), (36, 18), (13, 19)); poly(3, (20, 14), (29, 14), (29, 18), (20, 18))
        poly(1, (4, 56), (10, 46), (24, 50), (40, 45), (46, 56))
        line(0, (10, 46), (24, 50), (40, 45), w=2)
        line(3, (2, 40), (20, 53), w=3); line(0, (17, 55), (23, 49), w=3)
        d.ellipse((18, 49, 27, 56), fill=2)
    else:             # GOUKI: bald giant, scar, huge beard, beads, roaring
        for x, y in ((0, 6), (0, 26), (8, -2), (40, -2), (48, 12), (48, 32)):
            poly(1, (24, 24), (x, y), (x+8, y+2) if y < 0 else (x, y+9))
        poly(0, (31, 40), (43, 2), (48, 4), (40, 42)); line(3, (44, 4), (36, 38), w=2)
        d.ellipse((11, 3, 37, 33), fill=2)
        d.ellipse((8, 18, 13, 27), fill=2); d.ellipse((35, 18, 40, 27), fill=2)
        line(0, (15, 7), (21, 5)); poly(3, (12, 13), (36, 13), (37, 16), (11, 16))
        poly(0, (13, 17), (23, 21), (22, 23), (13, 21)); poly(0, (35, 17), (25, 21), (26, 23), (35, 21))
        d.rectangle((16, 23, 20, 24), fill=3); d.rectangle((28, 23, 32, 24), fill=3)
        d.point((19, 23), fill=0); d.point((29, 23), fill=0)
        line(0, (30, 9), (27, 19)); line(0, (30, 27), (33, 24))
        poly(0, (10, 25), (19, 30), (24, 27), (29, 30), (38, 25), (40, 40), (32, 50), (24, 46), (16, 50), (8, 40))
        d.ellipse((17, 32, 31, 42), fill=1); d.rectangle((19, 32, 29, 34), fill=3); d.rectangle((20, 40, 28, 41), fill=3)
        poly(2, (0, 56), (3, 43), (11, 39), (16, 50), (24, 46), (32, 50), (37, 39), (45, 43), (48, 56))
        for x, y in ((8, 42), (11, 47), (16, 51), (24, 53), (32, 51), (37, 47), (40, 42)):
            d.ellipse((x-3, y-3, x+3, y+3), fill=1, outline=0)
    d.rectangle((0, 0, 47, 55), outline=3)
    return im

# ---------------------------------------------------------------- select screen
PX, PY = (8, 18), (4, 14)                                  # tile columns / rows of the 2x2 grid
HEADING = "SELECT FIGHTER"
select = text_screen([(2, HEADING)])
# the heading is above the split, so its glyphs must also exist in the sprite table
select[2] = [spr.raw(bg.tiles[n]) if n else 0 for n in select[2]]
NAMES = ('HAYATO', 'SHIZUKA', 'KAGE', 'GOUKI')
for who in range(4):
    col, row = PX[who % 2], PY[who//2]
    for k, t in enumerate(tiles_of(portrait(who), 48, 56)):
        # top pair lives in the sprite table (shown before the split), bottom pair in the background table
        select[row+k//6][col+k % 6] = spr.raw(t) if who < 2 else bg.add(t)[0]
    y = 12 if who < 2 else 22
    for i, ch in enumerate(NAMES[who]): select[y][col+(6-len(NAMES[who])+1)//2+i] = FONT[ch]
select[11] = [1]*32
for i, ch in enumerate("B - BACK"): select[28][12+i] = FONT[ch]
def sel_pal(bx, by):
    for who in range(4):
        x, y = PX[who % 2]//2, PY[who//2]//2
        if x <= bx < x+3 and y <= by < y+4: return who
    return 0
select_attr = attrs(sel_pal)

# cursor sprites: a corner bracket (flipped for all four corners) and the player numbers
CORNER = spr.add([3 if (x < 2 or y < 2) else 0 for y in range(8) for x in range(8)])[0]
DIGITS = [spr.add([3 if v else 0 for v in bg.tiles[FONT[c]]])[0] for c in '12']

# ---------------------------------------------------------------- one stage per fighter
# Shapes sit on a 4px grid so that tiles repeat: four stages have to share one 256-tile table.
def stage_image(who):
    im = Image.new('L', (256, 240), 0); d = ImageDraw.Draw(im)
    def box(c, x0, y0, x1, y1): d.rectangle((x0, y0, x1-1, y1-1), fill=c)
    def pattern(x0, y0, x1, y1, rows):
        for y in range(y0, y1):
            for x in range(x0, x1):
                ch = rows[y % 8][x % 8]
                if ch != '.': im.putpixel((x, y), int(ch))
    def disc(c, cx, cy, r):
        for y in range(cy-r, cy+r, 4):
            for x in range(cx-r, cx+r, 4):
                if (x+2-cx)**2 + (y+2-cy)**2 <= r*r: box(c, x, y, x+4, y+4)
    def peak(c, cx, top, bottom, slope):          # slope = horizontal pixels per 8px of height
        for k, y in enumerate(range(top, bottom, 8)):
            w = 8 + k*slope
            for j in range(8):
                e = j*slope//8
                box(c, cx-w-e, y+j, cx+w+e, y+j+1)
    if who == 0:      # HAYATO - Fuji at sunrise under cherry blossoms
        box(2, 0, 56, 256, 176)
        disc(3, 192, 96, 32)
        peak(1, 128, 96, 176, 16)
        peak(3, 128, 96, 112, 16)                        # snow cap follows the slopes
        for x in (104, 128, 144): box(3, x, 112, x+8, 120)
        blossom = ['..33....', '.3333...', '.3113.33', '..33.333', '.....311', '33....33', '333.....', '.3......']
        for x0, x1, y1 in ((0, 80, 72), (0, 48, 88), (0, 24, 104), (216, 256, 72)):
            pattern(x0, 48, x1, y1, blossom)
        box(1, 8, 72, 16, 176); box(1, 16, 104, 32, 112)
    elif who == 1:    # SHIZUKA - temple gate among autumn maples
        leaf = ['...2....', '2..2..2.', '.22222..', '..222...', '.22222.3', '...2..33', '.....333', '......3.']
        pattern(0, 48, 256, 88, leaf)
        for x in (0, 208): pattern(x, 88, x+48, 128, leaf)
        for y, w in ((96, 64), (128, 80)):
            box(2, 128-w, y, 128+w, y+8); box(1, 128-w+8, y+8, 128+w-8, y+16)
            box(3, 128-w-8, y-4, 128-w, y); box(3, 128+w, y-4, 128+w+8, y)
        for x in (72, 104, 144, 176): box(1, x, 112, x+8, 128); box(1, x, 144, x+8, 176)
        for x in (24, 224):
            box(1, x, 144, x+8, 176); box(2, x-8, 128, x+16, 144); box(3, x, 132, x+8, 140)
    elif who == 2:    # KAGE - bamboo grove under a crescent moon
        disc(3, 128, 96, 28); disc(0, 144, 88, 28)
        stalk = ['11222100'] * 8
        for x in (8, 32, 64, 184, 216, 240):
            pattern(x, 48, x+8, 176, stalk)
            for y in range(64 + x % 32, 176, 40): box(0, x, y, x+8, y+2); box(2, x-2, y+2, x+10, y+4)
        for x in (48, 88, 160, 200):
            for y in range(48, 176, 8): box(1, x, y, x+4, y+8)
        frond = ['........', '22......', '.222....', '..2222..', '....222.', '......2.', '........', '........']
        pattern(0, 48, 256, 64, frond)
    else:             # GOUKI - crags in a thunderstorm
        cloud = ['11111111', '11111111', '11111111', '11111111', '.111111.', '..1111..', '........', '........']
        box(1, 0, 48, 256, 64); pattern(0, 64, 256, 72, cloud)
        peak(1, 40, 104, 176, 8); peak(1, 216, 88, 176, 8); peak(2, 128, 128, 176, 16)
        for x, y in ((136, 72), (128, 80), (120, 88), (128, 96), (120, 104), (112, 112)):
            box(3, x, y, x+8, y+8)
        rain = ['......1.', '.....1..', '....1...', '........', '........', '........', '........', '........']
        pattern(64, 80, 104, 120, rain); pattern(152, 72, 184, 120, rain)
    # railing / foreground edge (palette 2) and ground (palette 3)
    box(0, 0, 176, 256, 192); box(2, 0, 192, 256, 240)
    if who == 0:
        box(2, 0, 176, 256, 184); box(3, 0, 176, 256, 177)
        for x in range(8, 256, 32): box(2, x, 184, x+8, 192)
        for y in range(192, 240, 16): box(1, 0, y, 256, y+1)
        for x in range(0, 256, 64): box(1, x, 192, x+1, 240)
    elif who == 1:
        for x in range(0, 256, 32): box(1, x+8, 176, x+24, 192); box(3, x+8, 176, x+24, 178)
        for y in range(192, 240, 16):
            box(1, 0, y, 256, y+1)
            for x in range((y//16 % 2)*16, 256, 32): box(1, x, y, x+1, y+16)
    elif who == 2:
        grass = ['...2....', '...2..2.', '.2.2..2.', '.2.22.2.', '22222222', '22222222', '22222222', '22222222']
        pattern(0, 184, 256, 192, grass)
        for y in range(200, 240, 16):
            for x in range((y//16 % 2)*32, 256, 64): box(1, x, y, x+16, y+2)
    else:
        for x in range(0, 256, 32): box(2, x+8, 184, x+24, 192)
        for y in range(200, 240, 16):
            for x in range((y//16 % 2)*24, 256, 48): box(1, x, y, x+16, y+1); box(1, x+16, y+1, x+24, y+2)
    box(1, 0, 232, 256, 240)
    return im

want = [t for who in range(4) for t in tiles_of(stage_image(who), 256, 240)]
# stage tiles, merging the closest pairs until they fit
from collections import Counter
cnt = Counter(want); room = 256 - len(bg.tiles)
uniq = [t for t in cnt if t not in bg.map]
print('stage tiles wanted', len(uniq), 'room', room)
alias = {}
if len(uniq) > room:
    import numpy as np
    A = np.array(uniq, dtype=np.int8); n = np.array([cnt[t] for t in uniq], dtype=np.int64)
    cost = (A[:, None, :] != A[None, :, :]).sum(2).astype(np.int64) * np.minimum(n[:, None], n[None, :])
    BIG = 1 << 60
    np.fill_diagonal(cost, BIG); alive = len(uniq)
    while alive > room:
        i, j = divmod(int(cost.argmin()), len(uniq))
        if n[i] < n[j]: i, j = j, i
        alias[uniq[j]] = uniq[i]; n[i] += n[j]; cost[j, :] = BIG; cost[:, j] = BIG; alive -= 1
def resolve(t):
    while t in alias: t = alias[t]
    return bg.add(t)[0]
ids = [resolve(t) for t in want]
stages = [[ids[k*960+y*32:k*960+y*32+32] for y in range(30)] for k in range(4)]
stage_attr = attrs(lambda bx, by: 0 if by < 3 else 1 if by < 11 else 2 if by < 12 else 3)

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
for k in range(4): bytes_('nt_stage%d' % k, sum(stages[k], []) + stage_attr)
table('stage_tbl', ['nt_stage%d' % k for k in range(4)])
bytes_('nt_select', sum(select, []) + select_attr)
bytes_('cur_x', [PX[w % 2]*8 for w in range(4)])
bytes_('cur_y', [PY[w//2]*8 for w in range(4)])
asm.append('CORNER = %d\nDIGIT1 = %d\nDIGIT2 = %d' % (CORNER, *DIGITS))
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
