# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
import sys, pathlib, runpy
from PIL import Image
g = runpy.run_path(str(pathlib.Path(__file__).parent/'art.py'))
NES = {0x0F:(0,0,0),0x30:(255,254,255),0x16:(181,49,32),0x36:(255,204,197),0x27:(234,158,34),0x12:(66,64,255),0x1A:(12,147,0),0x00:(102,102,102),0x10:(173,173,173),0x25:(254,129,183),0x14:(146,15,160),0x26:(255,119,96),0x02:(20,18,168),0x07:(86,29,0),0x17:(152,78,0),0x37:(247,216,165)}
def tile(bank, i, a, pal, img, x, y, trans):
    t = bank.tiles[i]
    for r in range(8):
        for c in range(8):
            v = t[(7-r if a & 0x80 else r)*8 + (7-c if a & 0x40 else c)]
            if (v or not trans) and 0 <= x+c < img.width and 0 <= y+r < img.height: img.putpixel((x+c, y+r), NES[pal[v]])
spal = [[0,0x0F,0x12,0x36],[0,0x0F,0x16,0x36],[0,0x0F,0x10,0x30],[0,0x16,0x27,0x30]]
im = Image.new('RGB', (17*64, 4*72), (90, 120, 90))
for k in range(4):
    for p in range(17):
        ox, oy = p*64+28, k*72+66
        hx, hy = g['heads_off'][p]
        if hy > -100:
            for q in range(4):
                i, a = g['heads'][k][q]; tile(g['spr'], i, a, spal[k & 1], im, ox+hx+(q % 2)*8, oy+hy+(q//2)*8, True)
        for lst in (g['weapons'][k][p], g['bodies'][p]):   # body drawn after = in front, except hands
            for x, y, i, a in lst: tile(g['spr'], i, a, spal[2 if a & 3 == 2 else k & 1], im, ox+x, oy+y, True)
im.resize((im.width*2, im.height*2), 0).save('build/poses.png')
s = Image.new('RGB', (512, 240))
bp = {'stage': [[0x0F,0x30,0x16,0x27],[0x0F,0x14,0x26,0x37],[0x0F,0x07,0x16,0x27],[0x0F,0x07,0x17,0x27]], 'title': [[0x0F,0x07,0x16,0x30]]*4}
for n, ox in (('title', 0), ('stage', 256)):
    nt = g[n]; at = g[n+'_attr']
    for ty in range(30):
        for tx in range(32):
            pal = (at[(ty//4)*8+tx//4] >> (((ty//2) % 2)*4 + ((tx//2) % 2)*2)) & 3
            tile(g['bg'], nt[ty][tx], 0, bp[n][pal], s, ox+tx*8, ty*8, False)
s.resize((1024, 480), 0).save('build/screens.png')
