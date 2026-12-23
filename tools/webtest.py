# Copyright (C) 2026 YuLiangSun
# SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
import subprocess, time, pathlib, sys
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
srv = subprocess.Popen([sys.executable, '-m', 'http.server', '8765', '-d', str(root/'docs/demo')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(1)
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 800, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('http://localhost:8765/'); time.sleep(1)
        pg.click('text=雙 CPU 觀戰'); pg.click('#snd'); time.sleep(5)
        st = pg.evaluate('() => { const d = ctx.getImageData(0,0,256,240).data; return new Set(new Uint32Array(d.buffer)).size }')
        pg.screenshot(path=str(root/'docs/web-demo.png')); b.close()
    print('page errors', errs, 'colours on canvas', st); assert not errs and st > 6
finally:
    srv.kill()
