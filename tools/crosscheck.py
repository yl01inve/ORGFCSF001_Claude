#!/usr/bin/env python3
# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
"""Second-emulator check with cynes (cycle accurate): boot, idle into attract mode, then play CPU vs CPU."""
import sys, pathlib
from cynes import *
from PIL import Image
root = pathlib.Path(__file__).resolve().parent.parent
labels = {l.split()[2][1:]: int(l.split()[1], 16) for l in open(root/'build/labels.txt')}
nes = NES(str(root/'zankon.nes'))
def run(n=1, pad=0):
    for _ in range(n):
        nes.controller = pad; f = nes.step()
    return f.copy()
def tap(b): run(4, b); return run(4)
g = lambda n, i=0: nes[labels[n] + i]
shots = [run(40)]
tap(NES_INPUT_DOWN); tap(NES_INPUT_DOWN); tap(NES_INPUT_START); run(20); shots.append(tap(NES_INPUT_START))
states = set()
for i in range(12000):
    f = run(); states.add(g('gstate'))
    if i in (200, 500, 900): shots.append(f)
    if g('gstate') == 5: break
assert not nes.has_crashed
print('states', sorted(states), 'wins', g('pwins'), g('pwins', 1), 'frames', i)
sheet = Image.new('RGB', (256*len(shots), 240))
for k, s in enumerate(shots): sheet.paste(Image.fromarray(s), (k*256, 0))
sheet.resize((sheet.width*2, 480), 0).save(root/'build/cynes.png')
ok = 5 in states
# pause in a 1P game, then attract mode from an idle title screen
nes = NES(str(root/'zankon.nes')); run(40); tap(NES_INPUT_START); tap(NES_INPUT_START); run(150)
tap(NES_INPUT_START); c = g('clock'); run(200); paused = g('paused') == 1 and g('clock') == c
tap(NES_INPUT_START); run(130); resumed = g('clock') < c
nes = NES(str(root/'zankon.nes')); run(900); demo = g('demo') == 1 and g('gstate') in (2, 3)
tap(NES_INPUT_START); run(10); back = g('gstate') == 0
print('pause', paused, 'resume', resumed, 'attract', demo, 'attract exit', back)
sys.exit(0 if ok and paused and resumed and demo and back else 1)
