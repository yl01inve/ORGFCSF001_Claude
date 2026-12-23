// Copyright (C) 2026 YuLiangSun
// SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
// Headless harness around jsnes: run, press buttons, peek RAM, save screenshots.
const fs = require('fs'), path = require('path'), jsnes = require(path.join(__dirname, '../node_modules/jsnes/src/index.js'));
const root = path.join(__dirname, '..');
const labels = {};
for (const l of fs.readFileSync(path.join(root, 'build/labels.txt'), 'utf8').split('\n')) {
  const m = l.match(/^al ([0-9A-F]+) \.(\w+)/); if (m) labels[m[2]] = parseInt(m[1], 16);
}
const B = { a: 0, b: 1, select: 2, start: 3, up: 4, down: 5, left: 6, right: 7 };
function boot(patch) {
  let fb = null;
  const nes = new jsnes.NES({ onFrame: f => { fb = f; }, onAudioSample: () => {} });
  const rom = fs.readFileSync(path.join(root, 'zankon.nes'));
  for (const [name, vals] of Object.entries(patch || {})) vals.forEach((v, i) => { rom[16 + labels[name] - 0x8000 + i] = v & 255; });
  nes.loadROM(rom.toString('binary'));
  const e = {
    nes, labels,
    run(n = 1) { for (let i = 0; i < n; i++) nes.frame(); },
    down(k, p = 1) { nes.buttonDown(p, B[k]); }, up(k, p = 1) { nes.buttonUp(p, B[k]); },
    tap(k, p = 1) { e.down(k, p); e.run(3); e.up(k, p); e.run(3); },
    get(name, i = 0) { return nes.cpu.mem[labels[name] + i]; },
    set(name, v, i = 0) { nes.cpu.mem[labels[name] + i] = v; },
    shot(file) {
      const out = Buffer.alloc(256 * 240 * 3);
      for (let i = 0; i < 256 * 240; i++) { const c = fb[i]; out[i * 3] = c & 255; out[i * 3 + 1] = (c >> 8) & 255; out[i * 3 + 2] = (c >> 16) & 255; }
      fs.writeFileSync(file, Buffer.concat([Buffer.from('P6 256 240 255\n'), out]));
    },
  };
  return e;
}
module.exports = { boot };
