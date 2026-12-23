// Copyright (C) 2026 YuLiangSun
// SPDX-License-Identifier: GPL-3.0-only (with attribution term, see NOTICE)
// Automated checks: header, modes, every move, full matches for all 16 pairings, lag and vblank budget.
const fs = require('fs'), path = require('path');
const { boot } = require('./emu');
const rom = fs.readFileSync(path.join(__dirname, '../zankon.nes'));
let fails = 0;
const ok = (c, m) => { console.log((c ? 'PASS ' : 'FAIL ') + m); if (!c) fails++; };
ok(rom.length === 16 + 32768 + 8192 && rom[4] === 2 && rom[5] === 1 && (rom[6] >> 4) === 0 && (rom[7] >> 4) === 0, 'iNES: mapper 0, 32K PRG, 8K CHR');

function start(modeDowns, c1 = 0, c2 = 1) {
  const e = boot(); e.run(30);
  for (let i = 0; i < modeDowns; i++) e.tap('down');
  e.tap('start'); e.run(10); e.set('pchar', c1); e.set('pchar', c2, 1); e.tap('start'); e.run(130);
  return e;
}
for (const [n, name] of [[0, '1P vs CPU'], [1, '1P vs 2P'], [2, 'CPU vs CPU']]) {
  const e = start(n); ok(e.get('gstate') === 3 && e.get('mode') === n, name + ' reaches fight');
}
{ // select screen: 2P moves on the grid with up/down, and a finished match returns to it
  const e = boot(); e.run(30); e.tap('down'); e.tap('start'); e.run(10);
  e.tap('down'); e.tap('down', 2); e.tap('right', 2);
  ok(e.get('pchar') === 2 && e.get('pchar', 1) === 0, '2P grid: up/down changes row');
  e.tap('start'); e.run(130); e.set('pwins', 1); e.set('hp', 0, 1); e.run(300); e.tap('start'); e.run(20);
  ok(e.get('gstate') === 1, 'match end returns to the select screen');
}
{ // the message text (row 8) must be visible on every stage, at every point of the palette effects
  const bad = [];
  for (let c = 0; c < 4; c++) {
    const e = start(1, (c + 1) % 4, c);
    for (let i = 0; i < 260; i++) { e.run(); const v = e.nes.ppu.vramMem[0x3F07]; if (v === 0x0F) { bad.push(c); break; } }
  }
  ok(bad.length === 0, `message colour is never black (bad stages: [${bad}])`);
}
{ // a knockout announces K.O. (the HUD redraw must not clobber the message id)
  const e = start(1); e.set('hp', 0, 1); e.run(8);
  const rev = {}; for (const m of fs.readFileSync(path.join(__dirname, '../build/charmap.inc'), 'utf8').matchAll(/charmap (\d+), (\d+)/g)) rev[m[2]] = String.fromCharCode(+m[1]);
  let text = ''; for (let i = 0; i < 16; i++) text += rev[e.nes.ppu.vramMem[0x2108 + i]] || '?';
  ok(text.trim() === 'K.O. !', `knockout banner "${text.trim()}"`);
}
// every player move, in 2P mode so the opponent is passive
function move(name, inputs, gap, check) {
  const e = start(1); e.set('px', 100); e.set('px', 100 + gap, 1);
  if (name.startsWith('super')) e.set('prage', 64);
  for (const [keys, frames] of inputs) { keys.forEach(k => e.down(k)); e.run(frames); keys.forEach(k => e.up(k)); }
  const seen = new Set(); for (let i = 0; i < 90; i++) { e.run(); if (e.get('pstate') === 2) seen.add(e.get('pmove')); }
  ok(check(e, seen), `${name}: moves=[${[...seen]}] p2hp=${e.get('hp', 1)}`);
}
const hit = id => (e, s) => e.get('hp', 1) < 96;
move('light slash', [[['a'], 3]], 34, hit(0));
move('heavy slash', [[['right', 'a'], 3]], 40, hit(1));
move('thrust kick', [[['b'], 3]], 40, hit(2));
move('low slash', [[['down', 'a'], 3]], 36, hit(3));
move('sweep', [[['down', 'b'], 3]], 36, hit(4));
move('throw', [[['right', 'b'], 3]], 26, hit(9));
move('air slash', [[['up', 'right'], 12], [['a'], 3]], 60, hit(5));
move('wave (down, forward+A)', [[['down'], 4], [['right', 'a'], 3]], 130, hit(6));
move('rush (down, back+B)', [[['down'], 4], [['left', 'b'], 3]], 80, hit(7));
move('super (A+B, full rage)', [[['a', 'b'], 3]], 60, (e) => e.get('hp', 1) <= 70);
{ // blocking
  const e = start(1); e.set('px', 100); e.set('px', 136, 1); e.down('right', 2); e.run(2); e.tap('a'); e.run(30);
  ok(e.get('hp', 1) === 96, 'holding back blocks a light slash');
}
// winner banner must name the fighter who actually won (checked for both sides), and audio must be audible
for (const loser of [0, 1]) {
  const e = start(1, 0, 3); e.set('hp', 0, loser); e.run(140);
  const nt = e.nes.ppu.vramMem; let text = '';
  const rev = {}; for (const m of fs.readFileSync(path.join(__dirname, '../build/charmap.inc'), 'utf8').matchAll(/charmap (\d+), (\d+)/g)) rev[m[2]] = String.fromCharCode(+m[1]);
  for (let i = 0; i < 16; i++) text += rev[nt[0x2000 + 8 * 32 + 8 + i]] || '?';
  ok(text.trim() === ['GOUKI WINS', 'HAYATO WINS'][loser], `winner banner "${text.trim()}"`);
}
{ const e = start(2); let lo = 1, hi = -1; e.nes.opts.onAudioSample = v => { lo = Math.min(lo, v); hi = Math.max(hi, v); }; e.nes.papu.onAudioSample = e.nes.opts.onAudioSample; e.run(300); ok(hi - lo > 0.05, `audio output range ${(hi - lo).toFixed(2)}`); }
// full matches
let lag = 0, frames = 0, worstLine = 0;
const wins = [0, 0, 0, 0], games = [0, 0, 0, 0]; let finished = 0, len = 0;
for (let a = 0; a < 4; a++) for (let b = 0; b < 4; b++) {
  const e = start(2, a, b);
  let dma = 0; const mm = e.nes.mmap, w = mm.write.bind(mm);
  mm.write = (ad, v) => { if (ad === 0x4014) dma++; if (ad === 0x2001 && v && e.nes.cpu.mem[e.labels.gstate]) worstLine = Math.max(worstLine, e.nes.ppu.scanline); return w(ad, v); };
  let i = 0, last = 3;
  while (i < 30000 && e.get('gstate') !== 5) {
    const before = dma; e.run(); i++;
    if (e.get('gstate') === 3 && last === 3) { frames++; if (dma === before) lag++; }
    last = e.get('gstate');
  }
  len += i;
  if (e.get('gstate') === 5) {
    finished++;
    const w0 = e.get('pwins'), w1 = e.get('pwins', 1);
    if (a !== b && w0 !== w1) { games[a]++; games[b]++; wins[w0 > w1 ? a : b]++; }
  }
}
ok(finished === 16, `16/16 CPU matches finish (${finished}), average ${(len / 16 / 60).toFixed(0)}s`);
ok(lag / frames < 0.005, `lag frames ${lag}/${frames}`);
ok(worstLine <= 19, `latest PPU update ends on vblank line ${worstLine} (limit 19)`);
console.log('win rate HAYATO/SHIZUKA/KAGE/GOUKI:', wins.map((v, i) => games[i] ? Math.round(100 * v / games[i]) + '%' : '-').join(' '));
process.exit(fails ? 1 : 0);
