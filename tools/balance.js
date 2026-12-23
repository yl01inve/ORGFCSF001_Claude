// Copyright (C) 2026 YuLiangSun
// SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
// CPU-vs-CPU round robin with varied RNG seeds; prints win rate per character.
const { boot } = require('./emu');
const N = +process.argv[2] || 3;
const names = ['HAYATO', 'SHIZUKA', 'KAGE', 'GOUKI'], wins = [0, 0, 0, 0], games = [0, 0, 0, 0];
for (let k = 0; k < N; k++) for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) {
  if (a === b) continue;
  const e = boot(); e.run(30 + k * 7); e.tap('down'); e.tap('down'); e.tap('start'); e.run(10);
  e.set('pchar', a); e.set('pchar', b, 1); e.set('rng', 17 + k * 37 + a * 5); e.set('rng', 3 + b * 11 + k, 1); e.tap('start');
  for (let i = 0; i < 30000 && e.get('gstate') !== 5; i++) e.run();
  const x = e.get('pwins'), y = e.get('pwins', 1);
  if (x !== y) { games[a]++; games[b]++; wins[x > y ? a : b]++; }
}
console.log(names.map((n, i) => `${n} ${Math.round(100 * wins[i] / games[i])}% (${wins[i]}/${games[i]})`).join('  '));
