// Copyright (C) 2026 YuLiangSun
// SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
// Parallel balance search: patches the per-character tables in the ROM and plays CPU mirrors of every pairing.
const fs = require('fs'), path = require('path'), os = require('os');
const { Worker, isMainThread, parentPort, workerData } = require('worker_threads');
const ROOT = path.join(__dirname, '..');
if (!isMainThread) {
  const { boot } = require('./emu');
  parentPort.on('message', ({ a, b, k, patch }) => {
    const e = boot(patch);
    e.run(30 + (k % 13) * 7); e.tap('down'); e.tap('down'); e.tap('start'); e.run(10);
    e.set('pchar', a); e.set('pchar', b, 1); e.set('rng', (17 + k * 37 + a * 5) & 255); e.set('rng', (3 + b * 11 + k) & 255, 1); e.tap('start');
    for (let i = 0; i < 30000 && e.get('gstate') !== 5; i++) e.run();
    parentPort.postMessage({ a, b, x: e.get('pwins'), y: e.get('pwins', 1) });
  });
} else {
  const pool = Array.from({ length: Math.min(64, os.cpus().length) }, () => new Worker(__filename));
  function evaluate(patch, seeds) {
    const jobs = [];
    for (let k = 0; k < seeds; k++) for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) if (a !== b) jobs.push({ a, b, k, patch });
    const w = [0, 0, 0, 0], g = [0, 0, 0, 0]; let done = 0;
    return new Promise(res => {
      const total = jobs.length;
      const feed = t => { const j = jobs.pop(); if (j) t.postMessage(j); };
      pool.forEach(t => { t.removeAllListeners('message'); t.on('message', r => {
        if (r.x !== r.y) { g[r.a]++; g[r.b]++; w[r.x > r.y ? r.a : r.b]++; }
        if (++done === total) res(w.map((v, i) => v / g[i])); else feed(t);
      }); feed(t); });
    });
  }
  (async () => {
    const names = ['HAYATO', 'SHIZUKA', 'KAGE', 'GOUKI'];
    const show = r => r.map((v, i) => `${names[i]} ${(v * 100).toFixed(0)}%`).join('  ');
    const tables = ['char_speed', 'char_reach', 'mv_dmg_adj'];
    const { boot } = require('./emu'); const l = boot().labels;
    const rom = fs.readFileSync(path.join(ROOT, 'zankon.nes'));
    const cur = {}; for (const t of tables) cur[t] = [0, 1, 2, 3].map(i => (rom[16 + l[t] - 0x8000 + i] << 24) >> 24);
    const rounds = +(process.argv[2] || 0), score = r => r.reduce((s, v) => s + (v - .5) ** 2, 0);
    let best = await evaluate(cur, 24);
    console.log('start', show(best), JSON.stringify(cur));
    for (let it = 0; it < rounds; it++) {
      const hi = best.indexOf(Math.max(...best)), lo = best.indexOf(Math.min(...best));
      if (best[hi] - best[lo] < .12) break;
      let pick = null;
      for (const [c, d] of [[hi, -1], [lo, 1]]) for (const t of tables) {
        const p = JSON.parse(JSON.stringify(cur)); p[t][c] += d * (t === 'char_reach' ? 2 : 1);
        if (t === 'char_speed' && (p[t][c] < 3 || p[t][c] > 9)) continue;
        if (Math.abs(p[t][c]) > 10) continue;
        const r = await evaluate(p, 24);
        if (score(r) < score(pick ? pick.r : best)) pick = { p, r };
      }
      if (!pick) break;
      Object.assign(cur, pick.p); best = pick.r;
      console.log('step', it, show(best), JSON.stringify(cur));
    }
    console.log('final', show(await evaluate(cur, 40)), JSON.stringify(cur));
    pool.forEach(t => t.terminate());
  })();
}
