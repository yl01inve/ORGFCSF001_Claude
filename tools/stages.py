# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
"""One stage per fighter from a shared 8x8 kit (floor, roof, pillar, window) plus a few signature tiles.
Palette bands: y48-111 sky, y112-175 middle, y176-239 ground. Colour 0 is black."""
import math
from PIL import Image, ImageDraw

def stage_image(who):
    im = Image.new('L', (256, 240), 0); d = ImageDraw.Draw(im)
    def box(c, x0, y0, x1, y1): d.rectangle((x0, y0, x1-1, y1-1), fill=c)
    def stamp(x, y, rows):                       # '.' leaves the pixel alone
        for j, r in enumerate(rows):
            for i, ch in enumerate(r):
                if ch != '.' and 0 <= x+i < 256: im.putpixel((x+i, y+j), int(ch))
    def area(x0, y0, x1, y1, rows):
        for y in range(y0, y1, len(rows)):
            for x in range(x0, x1, len(rows[0])): stamp(x, y, rows)

    # ---- shared kit
    def floor():
        box(2, 0, 176, 256, 240)
        for y, h, step, off in ((176, 8, 32, 0), (184, 8, 32, 16), (192, 16, 48, 8), (208, 16, 64, 32), (224, 16, 64, 0)):
            box(1, 0, y, 256, y+1); box(3, 0, y+1, 256, y+2)
            for x in range(off, 256, step): box(1, x, y+1, x+1, y+h); box(3, x+1, y+2, x+2, y+h-1)
    TILE = ['11000011', '00100100', '00011000', '00000000', '22000022', '00200200', '00022000', '00000000']
    EAVE = ['33333333', '22222222', '11111111', '23322332', '22222222', '00000000', '.3300...', '.2200...']
    def roof(x0, x1, y0, y1): area(x0, y0, x1, y1, TILE); area(x0, y1, x1, y1+8, EAVE)
    def pillar(x, y0, y1, c=2): area(x, y0, x+8, y1, ['0%d3%d%d%d10' % (c, c, c, c)]*8)
    def window(x0, y0, x1, y1):
        area(x0, y0, x1, y1, ['11111111'] + ['13331333']*3 + ['11111111'] + ['13331333']*3)
        box(0, x0, y0, x1, y0+2); box(0, x0, y1-2, x1, y1)

    if who == 0:      # HAYATO - Fuji at sunset, cherry blossoms
        box(1, 0, 48, 256, 176)
        area(0, 64, 256, 72, ['12111211', '11111111', '11121112', '11111111']*2)
        area(0, 72, 256, 80, ['21212121', '12121212']*4)
        box(2, 0, 80, 256, 176)
        d.ellipse((184, 64, 223, 103), fill=3)
        for k in range(10):                       # 2:1 slopes repeat as two tiles per side
            y = 96+k*8; w = 16+k*16
            d.polygon([(128-w, y+8), (128-w+16, y), (127+w-16, y), (127+w, y+8)], fill=1)
            box(3, 128-w+15, y, 128-w+16, y+1); box(3, 127+w-16, y, 127+w-15, y+1)
        for y, w in ((96, 16), (104, 32)): d.polygon([(128-w, y+8), (128-w+16, y), (127+w-16, y), (127+w, y+8)], fill=3)
        area(96, 112, 160, 120, ['33333333', '33333333', '.333333.', '..3333..', '...33...', '........', '........', '........'])
        bloom = ['00300030', '03330333', '00313003', '30030033', '33300003', '31300300', '03003330', '00000300']
        for x0, x1, y1 in ((0, 72, 64), (0, 48, 80), (0, 24, 96), (232, 256, 64)): area(x0, 48, x1, y1, bloom)
        bird = ['........', '.0....0.', '000..000', '..0000..', '...00...', '........', '........', '........']
        for x, y in ((152, 72), (168, 80), (80, 88)): stamp(x, y, bird)
        box(2, 72, 136, 184, 144); box(3, 72, 136, 184, 137); box(0, 72, 143, 184, 144)
        box(2, 80, 152, 176, 160); box(3, 80, 152, 176, 153)
        for x in (88, 160): pillar(x, 144, 176)
        roof(0, 48, 136, 152); roof(208, 256, 136, 152)
        for x0 in (0, 208):
            window(x0, 160, x0+48, 176)
            for x in (x0, x0+40): pillar(x, 160, 176)
    elif who == 1:    # SHIZUKA - temple corridor under autumn maples
        leaf = ['00020000', '02022020', '00222200', '22222222', '00222200', '02200220', '00010000', '00001000']
        leaf2 = ['01000300', '00103330', '01113300', '11111000', '00111030', '01001333', '00000330', '00000000']
        area(0, 48, 256, 56, leaf); area(0, 56, 256, 64, leaf2)
        for x in (0, 8, 40, 48, 112, 136, 200, 208, 240, 248): stamp(x, 64, leaf)
        for x in (16, 32, 120, 128, 216): stamp(x, 64, leaf2)
        for x in (0, 248, 128): stamp(x, 72, leaf2)
        for x0, n in ((0, 6), (232, 6)):
            for k in range(n):
                for x in range(x0, x0+24, 8):
                    if k < 4 or (x//8+k) % 2: stamp(x, 64+k*8, leaf if (x//8+k) % 2 else leaf2)
        fall = ['........', '...2....', '..222...', '.22222..', '...22...', '....1...', '........', '........']
        for x, y in ((48, 80), (88, 72), (152, 80), (200, 72), (112, 80), (64, 72), (176, 72), (32, 88), (216, 80), (128, 72)): stamp(x, y, fall)
        roof(32, 224, 88, 112)
        window(0, 120, 256, 168)
        for x in range(0, 256, 48): pillar(x, 120, 176)
        pillar(248, 120, 176)
        box(2, 0, 112, 256, 120); box(3, 0, 112, 256, 113); box(0, 0, 119, 256, 120)
        area(0, 168, 256, 176, ['33333333', '22222222', '00200020', '00200020', '00200020', '00200020', '22222222', '00000000'])
    elif who == 2:    # KAGE - bamboo grove under a crescent moon
        d.ellipse((104, 56, 151, 103), fill=3); d.ellipse((120, 48, 167, 95), fill=0)
        star = ['........', '...3....', '..333...', '...3....', '........', '........', '........', '........']
        dot = ['........', '........', '........', '........', '.....3..', '........', '........', '........']
        for x, y in ((56, 72), (168, 104), (96, 128), (144, 144), (80, 152), (200, 96), (24, 88), (112, 112)): stamp(x, y, dot)
        for x, y in ((96, 56), (176, 72), (72, 96), (152, 120)): stamp(x, y, star)
        stalk = ['01222310']*8
        joint = ['01222310', '01222310', '13333331', '00000000', '12222221', '01222310', '01222310', '01222310']
        for x, off in ((8, 0), (32, 24), (64, 8), (184, 16), (216, 32), (240, 0)):
            area(x, 48, x+8, 176, stalk)
            for y in range(64+off, 176, 40): stamp(x, y, joint)
        for x in (48, 88, 160, 200): area(x, 48, x+8, 176, ['00110000']*8)
        for x in (80, 96, 144, 176): area(x, 120, x+8, 176, ['00110000']*8)
        frond = ['00000000', '33000000', '02220000', '00222200', '00002222', '00000220', '00000000', '00000000']
        frond2 = [r[::-1] for r in frond]
        for x in (0, 16, 40, 72, 176, 192, 232): stamp(x, 56, frond)
        for x in (24, 56, 168, 224, 248): stamp(x, 72, frond2)
        for x in (88, 152): stamp(x, 120, frond)
        for x in (72, 136): stamp(x, 144, frond)
        for x in (16, 224): stamp(x, 104, frond); stamp(x-16 if x > 16 else x+32, 128, frond2)
    else:             # GOUKI - crags in a thunderstorm
        cloud = ['11111111']*8
        cloud2 = ['11111111', '11111111', '01111110', '00111100', '00000000', '00000000', '00000000', '00000000']
        box(1, 0, 48, 256, 56); area(0, 56, 256, 64, cloud); area(0, 64, 256, 72, cloud2)
        rain = ['......1.', '.....1..', '....1...', '........', '........', '........', '........', '........']
        rain2 = ['........', '........', '........', '........', '..1.....', '.1......', '1.......', '........']
        for y in range(72, 144, 8):
            for x in range(0, 256, 8):
                k = (x//8*5 + y//8*3) % 11
                if k < 2: stamp(x, y, rain if k == 0 else rain2)
        # solid bolt on 45 degree edges, so the diagonal tiles repeat
        d.polygon([(152, 72), (159, 72), (136, 95), (151, 95), (135, 111), (128, 111), (136, 103), (120, 103)], fill=2)
        ridge = ['22111111', '22211111', '22221111', '22111111', '21111111', '22211111', '22111111', '21111111']
        def peak(cx, top):                       # 45 degree crags: lit left face, shaded right face
            for y in range(top, 176, 8):
                w = y-top+8
                d.polygon([(cx-w, y+7), (cx-w+7, y), (cx+w-8, y), (cx+w-1, y+7)], fill=2)
                d.polygon([(cx, y+7), (cx, y), (cx+w-8, y), (cx+w-1, y+7)], fill=1)
                box(0, cx-w, y+7, cx-w+1, y+8); box(0, cx+w-1, y+7, cx+w, y+8)
                if y > top: stamp(cx, y, ridge)
        peak(40, 112); peak(216, 112); peak(128, 136)
    if who == 1: floor()                          # stone paving
    elif who == 0:                                # dojo planks
        plank = ['11111111', '33333333'] + ['22222222']*6
        joint = ['11111111', '33313333'] + ['22213222']*6
        for y in range(176, 240, 8):
            area(0, y, 256, y+8, plank)
            for x in range((y//8*40) % 96, 256, 96): stamp(x, y, joint)
    elif who == 2:                                # forest floor
        box(1, 0, 176, 256, 240)
        area(0, 176, 256, 184, ['00020000', '00020020', '02022020', '02022220', '22222222', '22222222', '22222222', '11111111'])
        tuft = ['11111111', '11111111', '11211121', '11211211', '12212211', '11111111', '11111111', '11111111']
        for y in range(192, 240, 16):
            for x in range((y//16 % 2)*16, 256, 32): stamp(x, y, tuft); stamp((x+88) % 256, y+8, tuft)
    else:                                         # cracked rock
        box(2, 0, 176, 256, 240)
        area(0, 176, 256, 184, ['33333333', '11111111'] + ['22222222']*6)
        crack = ['22222222', '22122222', '22212222', '22211222', '22222122', '22222213', '22222222', '22222222']
        pebble = ['22222222', '22222222', '22233222', '22311122', '22211122', '22222222', '22222222', '22222222']
        for y in range(184, 240, 8):
            for x in range((y//8*24+40) % 112, 256, 112): stamp(x, y, pebble)
            for x in range((y//8*56) % 80, 256, 80): stamp(x, y, crack)
    return im
