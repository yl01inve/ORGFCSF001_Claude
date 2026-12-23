# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
import sys, glob
from PIL import Image, ImageDraw
fs = sys.argv[2:]; cols = 4
s = Image.new('RGB', (512*cols, 492*((len(fs)+cols-1)//cols)), (60, 0, 60))
for i, f in enumerate(fs):
    s.paste(Image.open(f).resize((512, 480), 0), (i % cols*512, i//cols*492+12))
    ImageDraw.Draw(s).text((i % cols*512+4, i//cols*492), f, fill=(255, 255, 0))
s.save(sys.argv[1])
