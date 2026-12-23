# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
"""Four 56x56 bust portraits. Colours: 0 black, 1 the fighter's colour, 2 skin, 3 white."""
from PIL import Image, ImageDraw
K, C, S, W = 0, 1, 2, 3
SIZE = 56

def spline(pts, closed=False, n=12):
    """Catmull-Rom through pts, so hair locks and jaw lines curve instead of looking like polygons."""
    p = [pts[-1]]+pts+pts[:2] if closed else [pts[0]]+pts+[pts[-1]]
    out = []
    for i in range(1, len(p)-2):
        for k in range(n):
            t = k/n
            out.append(tuple(round(.5*(2*p[i][a] + (p[i+1][a]-p[i-1][a])*t
                        + (2*p[i-1][a]-5*p[i][a]+4*p[i+1][a]-p[i+2][a])*t*t
                        + (3*p[i][a]-p[i-1][a]-3*p[i+1][a]+p[i+2][a])*t*t*t)) for a in (0, 1)))
    if not closed: out.append(pts[-1])
    return out

class Art:
    def __init__(s):
        s.im = Image.new('L', (SIZE, SIZE), K); s.d = ImageDraw.Draw(s.im)
    def fill(s, c, *pts, edge=None):
        q = spline(list(pts), True); s.d.polygon(q, fill=c)
        if edge is not None: s.d.line(q+q[:1], fill=edge)
    def poly(s, c, *pts): s.d.polygon(pts, fill=c)
    def line(s, c, *pts, w=1): s.d.line(spline(list(pts)), fill=c, width=w)
    def stamp(s, x, y, rows):
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= x+i < SIZE and 0 <= y+j < SIZE: s.im.putpixel((x+i, y+j), 'KCSW'.index(ch))

def hayato():
    a = Art()
    # high ponytail, swept back by the wind
    a.fill(C, (22, 10), (12, 4), (4, 9), (2, 20), (5, 31), (1, 42), (10, 35), (10, 22), (15, 14), edge=K)
    a.line(K, (19, 9), (10, 8), (6, 17), (8, 28), (6, 34)); a.line(K, (17, 12), (11, 15), (10, 24))
    # neck and kimono
    a.poly(S, (24, 34), (36, 32), (36, 46), (29, 50), (24, 44))
    a.poly(K, (24, 37), (29, 40), (36, 35), (36, 37), (30, 42), (24, 40))
    a.fill(C, (3, 57), (8, 47), (20, 42), (29, 50), (38, 42), (49, 47), (54, 57))
    a.line(W, (23, 42), (29, 51), (37, 41), w=3); a.line(K, (20, 43), (28, 56)); a.line(K, (40, 43), (31, 56))
    a.line(K, (10, 50), (13, 56)); a.line(K, (47, 49), (45, 56))
    # face: tapered jaw, pointed chin
    a.fill(S, (18, 16), (30, 11), (42, 16), (43, 27), (40, 33), (33, 40), (30, 40), (22, 33), (18, 25))
    a.fill(S, (16, 23), (20, 23), (20, 31), (17, 29)); a.line(K, (18, 25), (19, 27), (18, 28))
    # hair cap, sharp bangs
    a.fill(C, (15, 25), (13, 13), (19, 5), (30, 2), (41, 6), (46, 15), (44, 27), (41, 16), (30, 13), (20, 17), (18, 27), edge=K)
    a.line(K, (19, 9), (27, 5), (36, 6)); a.line(K, (22, 11), (30, 8), (40, 10))
    # headband with trailing tie
    a.poly(W, (17, 13), (30, 11), (43, 14), (43, 17), (30, 15), (17, 17))
    a.poly(W, (16, 14), (7, 16), (1, 13), (6, 19), (16, 17)); a.poly(W, (15, 17), (9, 24), (5, 24), (12, 18))
    for p in (((18, 15), (26, 15), (20, 27)), ((25, 14), (34, 14), (27, 22)), ((33, 14), (40, 16), (38, 23)), ((39, 15), (43, 17), (42, 31))):
        a.poly(C, *p); a.d.line(p[1:]+p[:1], fill=K)
    # eyes: heavy upper lid, solid iris between two whites, one catchlight
    a.stamp(20, 21, ["KKKK.....", "..KKKKKK."]); a.stamp(33, 21, [".....KKKK", ".KKKKKK.."])
    a.stamp(20, 24, ["KKKKKKKK.", ".KKKKKKKK", ".WWKWKKW.", ".WWKKKKW.", ".WWKCCKW.", "...KKKK.."])
    a.stamp(33, 24, [".KKKKKKK", "KKKKKKK.", ".WKWKKW.", ".WKKKKW.", ".WKCCKW.", "..KKKK.."])
    a.stamp(31, 31, [".K", ".K", "K."])
    a.stamp(27, 35, ["K.......", ".KKKKKKK", "..WWWW.."])
    a.line(K, (43, 24), (42, 30), (38, 36), (33, 40), (30, 40), (22, 33), (19, 27))
    # sword hilt behind the far shoulder, wrapped grip and guard
    a.d.line(((43, 47), (54, 27)), fill=W, width=4)
    for y in range(29, 45, 4):
        x = 43+round((47-y)*11/20); a.d.line(((x-2, y-1), (x+2, y+1)), fill=C)
    a.d.line(((39, 44), (48, 49)), fill=W, width=2)
    return a.im

def shizuka():
    a = Art()
    # long straight hair behind
    a.fill(C, (28, 2), (43, 7), (48, 22), (48, 42), (52, 57), (28, 57), (4, 57), (8, 40), (9, 20), (15, 7), edge=K)
    for p in (((13, 20), (11, 38), (8, 55)), ((17, 36), (14, 46), (13, 56)), ((44, 20), (45, 38), (48, 55)), ((40, 40), (43, 49), (43, 56))):
        a.line(K, *p)
    a.poly(S, (25, 34), (33, 34), (33, 45), (29, 48), (25, 45))
    a.line(K, (25, 37), (29, 40), (33, 37), w=2)
    # kimono with layered collar
    a.fill(C, (10, 57), (15, 47), (24, 43), (29, 49), (34, 43), (43, 47), (47, 57))
    a.line(W, (23, 43), (29, 51), (35, 43), w=3); a.line(K, (20, 45), (29, 55), (38, 45)); a.line(W, (19, 47), (28, 56))
    for x, y in ((16, 52), (40, 51), (36, 55)):
        a.stamp(x-2, y-2, [".W.W.", "WWWWW", ".WSW.", "WWWWW", ".W.W."])
    # small oval face
    a.fill(S, (19, 17), (29, 13), (39, 17), (40, 27), (37, 33), (31, 39), (28, 39), (21, 33), (18, 26))
    # hime cut: straight bangs and cheek locks
    a.fill(C, (16, 22), (17, 10), (29, 5), (41, 10), (42, 22), (36, 19), (29, 18), (22, 19))
    a.poly(C, (18, 14), (40, 14), (40, 20), (18, 20))
    a.d.line(((18, 20), (40, 20)), fill=K)
    for x in (23, 29, 34): a.d.line(((x, 16), (x-1, 20)), fill=S if x == 29 else K)
    a.d.polygon(((15, 18), (21, 18), (20, 36), (15, 37)), fill=C, outline=K); a.d.polygon(((37, 18), (43, 18), (43, 37), (38, 36)), fill=C, outline=K)
    a.line(K, (17, 25), (17, 35)); a.line(K, (41, 25), (41, 35))
    a.line(K, (19, 10), (28, 7), (38, 9)); a.line(K, (18, 13), (28, 10), (40, 13))
    # eyes: large and soft
    a.stamp(20, 24, ["K........", ".KKKKKKK.", "KKKKKKKKK", ".WKWKKKW.", ".WKKKKKW.", ".WKKCCKW.", "..WKKKW.."])
    a.stamp(31, 24, ["........K", ".KKKKKKK.", "KKKKKKKKK", ".WKWKKKW.", ".WKKKKKW.", ".WKCCKKW.", "..WKKKW.."])
    a.stamp(29, 31, [".K", "K."])
    a.stamp(26, 34, ["K.CC.K", ".CCCC.", "..CC.."])
    a.line(K, (40, 24), (39, 31), (34, 37), (30, 39), (28, 39), (22, 34), (19, 27))
    # kanzashi flower with hanging strings
    a.stamp(37, 6, ["....WWW....", "...WWWWW...", ".WW.WWW.WW.", "WWWW.C.WWWW", "WWWWCWCWWWW", ".WW..C..WW.",
                    "...WW.WW...", "..WWWWWWW..", "..WWW.WWW.."])
    for x, n in ((45, 9), (48, 6)):
        for y in range(15, 15+n*2, 2): a.d.point((x, y), fill=W if y % 4 == 3 else C)
    return a.im

def kage():
    a = Art()
    # crescent behind, scarf tails flying
    a.d.ellipse((31, 0, 54, 23), fill=W); a.d.ellipse((25, -4, 48, 19), fill=K)
    a.fill(C, (18, 40), (8, 33), (1, 22), (3, 34), (0, 37), (10, 47), (18, 49))
    a.line(K, (16, 43), (8, 37), (3, 28)); a.line(W, (15, 39), (8, 32), (3, 25))
    # hood
    a.fill(C, (12, 30), (13, 14), (22, 5), (34, 5), (43, 14), (44, 32), (40, 45), (28, 50), (15, 44), edge=W)
    a.line(K, (16, 30), (16, 16), (24, 9), (34, 9), (40, 16), (41, 32))
    # opening
    a.fill(S, (18, 19), (28, 16), (39, 19), (39, 28), (29, 32), (18, 28))
    # metal brow guard
    a.poly(K, (17, 13), (40, 13), (40, 20), (17, 20))
    a.poly(W, (20, 14), (37, 14), (36, 18), (21, 18))
    a.d.line(((24, 16), (33, 16)), fill=K); a.d.point(((22, 16), (35, 16)), fill=C)
    # sharp slanted eyes
    a.stamp(19, 21, ["KKKK......", "KKKKKKK...", "..KKKKKKKK", ".KKKKKKKKK", ".WWCKKKWK.", ".WCWKKCW..", "..WCCCW...", "...KKK...."])
    a.stamp(30, 21, ["......KKKK", "...KKKKKKK", "KKKKKKKK..", "KKKKKKKKK.", ".KCKKKWWW.", "..CWKKCWW.", "...CCCWW..", "....KKK..."])
    a.poly(K, (34, 19), (40, 19), (41, 31), (38, 24)); a.line(W, (37, 20), (40, 28))
    # mask with folds
    a.fill(C, (17, 29), (24, 29), (29, 27), (34, 29), (41, 29), (38, 39), (29, 44), (19, 39))
    a.line(K, (17, 29), (24, 29), (29, 27), (34, 29), (41, 29))
    a.line(W, (29, 29), (27, 34), (28, 36))
    a.d.line(((18, 33), (29, 39), (40, 32)), fill=K); a.d.line(((21, 39), (29, 43), (37, 38)), fill=K)
    # body, armoured collar, reverse-gripped blade
    a.fill(C, (5, 57), (11, 47), (20, 44), (29, 50), (40, 45), (49, 49), (53, 57))
    a.line(K, (19, 44), (29, 51), (41, 45), w=3); a.line(W, (21, 45), (29, 50), (39, 45))
    for y in (52, 55):
        for x in range(30, 46, 4): a.stamp(x+(y % 2)*2, y, ["K.K", ".K."])
    a.d.line(((2, 38), (21, 52)), fill=K, width=6); a.d.line(((2, 38), (21, 52)), fill=W, width=3)
    a.d.line(((19, 56), (26, 47)), fill=W, width=2)
    a.fill(S, (19, 50), (25, 49), (28, 53), (24, 56), (19, 55), edge=K)
    a.line(K, (21, 52), (26, 52)); a.line(K, (21, 54), (25, 54))
    return a.im

def gouki():
    a = Art()
    # wild mane: heavy locks that fall and flick outward
    a.fill(C, (28, 3), (40, 3), (47, 10), (48, 20), (55, 26), (50, 27), (53, 40), (55, 47), (45, 43), (40, 36),
           (28, 30), (16, 36), (10, 44), (0, 48), (4, 39), (5, 28), (1, 27), (8, 19), (9, 9), (16, 4))
    for p in (((24, 5), (13, 10), (9, 22), (9, 34), (3, 45)), ((20, 9), (14, 19), (14, 30), (9, 40)),
              ((33, 5), (43, 10), (46, 22), (47, 34), (53, 44)), ((37, 10), (42, 19), (42, 31), (46, 40))):
        a.line(W, *p)
    for p in (((16, 6), (8, 15), (6, 24)), ((41, 5), (49, 16), (51, 24))): a.line(K, *p)
    # broad face
    a.fill(S, (16, 14), (28, 9), (40, 14), (42, 27), (39, 36), (28, 42), (17, 36), (14, 27))
    a.line(K, (16, 30), (14, 24), (16, 14), (28, 9), (40, 14), (42, 24), (40, 30))
    a.line(K, (22, 13), (28, 15), (34, 13)); a.line(K, (24, 16), (28, 18), (32, 16))
    # thick brows and fierce eyes
    a.poly(K, (15, 18), (20, 18), (27, 23), (26, 25), (17, 22)); a.poly(K, (41, 18), (36, 18), (29, 23), (30, 25), (39, 22))
    a.stamp(17, 23, ["KKKKK....", ".WWWKKKK.", ".WWKKWWKK", "..WKKWWK.", "...KKKK.."])
    a.stamp(30, 23, ["....KKKKK", ".KKKKWWW.", "KKWWKKWW.", ".KWWKKW..", "..KKKK..."])
    a.line(W, (16, 20), (22, 22)); a.line(W, (40, 20), (34, 22))
    # scar, nose
    a.line(C, (37, 12), (34, 20), (36, 31)); a.d.line(((33, 18), (38, 20)), fill=C)
    a.stamp(24, 26, ["..K.....", "..K.....", ".K...K..", "K.K.K.K.", ".K.K.K.."])
    # beard and roaring mouth
    a.fill(K, (15, 30), (22, 33), (28, 31), (34, 33), (41, 30), (42, 40), (36, 48), (28, 45), (20, 48), (14, 40))
    a.fill(C, (21, 34), (28, 33), (35, 34), (33, 42), (28, 44), (23, 42), edge=K)
    a.fill(K, (22, 35), (28, 34), (34, 35), (32, 41), (28, 42), (24, 41))
    a.poly(W, (23, 35), (33, 35), (32, 37), (24, 37)); a.d.line(((25, 40), (31, 40)), fill=W)
    for x in (26, 29): a.d.line(((x, 35), (x, 37)), fill=K)
    a.d.point(((23, 38), (33, 38)), fill=W)
    for p in (((17, 34), (16, 40), (19, 45)), ((39, 34), (40, 40), (37, 45))): a.line(C, *p)
    # shoulders and prayer beads
    a.fill(S, (0, 57), (3, 46), (13, 42), (20, 50), (28, 49), (36, 50), (43, 42), (53, 46), (55, 57))
    a.line(K, (4, 52), (10, 48), (14, 50)); a.line(K, (52, 52), (46, 48), (42, 50))
    for x, y in ((11, 44), (14, 49), (19, 52), (25, 53), (31, 53), (37, 52), (42, 49), (45, 44)):
        a.stamp(x-3, y-3, [".KKKKK.", "KCWCCCK", "KWCCCCK", "KCCCCCK", "KCCCCCK", ".KKKKK."])
    return a.im

PORTRAITS = (hayato, shizuka, kage, gouki)

if __name__ == '__main__':
    pal = [((0, 0, 0), c, (252, 196, 168), (255, 255, 255)) for c in ((48, 80, 232), (200, 32, 24), (0, 160, 40), (120, 120, 120))]
    sheet = Image.new('RGB', (4*344, 344), (50, 50, 50)); tiles = []
    for k, fn in enumerate(PORTRAITS):
        im = fn(); rgb = Image.new('RGB', im.size)
        rgb.putdata([pal[k][v] for v in im.tobytes()])
        sheet.paste(rgb.resize((336, 336), 0), (k*344+4, 4))
        tiles.append({im.crop((x, y, x+8, y+8)).tobytes() for y in range(0, 56, 8) for x in range(0, 56, 8)})
    sheet.save('/tmp/draft/sheet.png')
    print('unique tiles per portrait', [len(t) for t in tiles], 'top', len(tiles[0] | tiles[1]), 'bottom', len(tiles[2] | tiles[3]))
