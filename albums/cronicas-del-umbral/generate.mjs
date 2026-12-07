import { createPiece, buildSpec, checkPayload, formatPayloadReport, PayloadError } from "../../src/music/index.js";
import { writeFileSync, mkdirSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(fileURLToPath(import.meta.url));
const OUT = join(ROOT, "out");
mkdirSync(OUT, { recursive: true });

const tempo = [
  { bar: 1, bpm: 82, num: 4, den: 4 },
  { bar: 65, bpm: 94, num: 4, den: 4 },
  { bar: 129, bpm: 70, num: 4, den: 4 },
  { bar: 185, bpm: 108, num: 4, den: 4 },
  { bar: 257, bpm: 76, num: 4, den: 4 },
];
const pieces = [
  { n: 1, title: "I. La piedra del cielo", start: 1, end: 64, key: "D dorio", influence: "Zelda" },
  { n: 2, title: "II. Señal de valor", start: 65, end: 128, key: "E dorio", influence: "Digimon" },
  { n: 3, title: "III. Lo que queda de nosotros", start: 129, end: 184, key: "D menor / dorio", influence: "Arcane" },
  { n: 4, title: "IV. La ciudad bajo la piel", start: 185, end: 256, key: "C dorio", influence: "Arcane / Digimon" },
  { n: 5, title: "V. El umbral recuerda", start: 257, end: 320, key: "D dorio → D mayor", influence: "Síntesis / Zelda" },
];
const sections = [];
for (const q of pieces) {
  sections.push({ bar: q.start, name: q.title, vib: 48 });
  for (let b = q.start + 8; b <= q.end; b += 8) sections.push({ bar: b, name: `${q.n}.${(b - q.start) / 8 + 1}`, vib: b >= q.end - 15 ? 70 : 52 });
}
sections.push({ bar: 321, name: "FIN", vib: 40 });

const declarations = {
  "FL SOLO": { profile: "spitfire-sso/flutes", style: "sampled-legato", instrument: "flute", overrides: { range: { practical: [62, 93], full: [60, 96] }, vibrato: { cc: 21, scale: 1, onset: 0.35 }, latency: { attackMs: 55, slurMs: 65, jitterMs: 7 }, velocity: { attack: { base: 8, perDyn: 0 }, slurMap: { fast: 65, mid: 58, slow: 50, slowLeap: 42, fastSec: 0.22, midSec: 0.45, jitter: 4, leapJitter: 3 } } } },
  "FLUTES": { profile: "spitfire-sso/flutes" },
  "OBOES": { profile: "spitfire-sso/oboes" },
  "CLARINETS": { profile: "spitfire-sso/clarinets" },
  "BASSOONS": { profile: "spitfire-sso/bassoons" },
  "HN LEGATO": { profile: "spitfire-sso/horns-legato" },
  "HORNS": { profile: "spitfire-sso/horns" },
  "HORNS STAC": { profile: "spitfire-sso/horns-short" },
  "TRUMPETS": { profile: "spitfire-sso/trumpets" },
  "TRUMPETS STAC": { profile: "spitfire-sso/trumpets-short" },
  "TROMBONES": { profile: "spitfire-sso/trombones" },
  "TROMBONES STAC": { profile: "spitfire-sso/trombones-short" },
  "TUBA": { profile: "spitfire-sso/tuba" },
  "TUBA STAC": { profile: "spitfire-sso/tuba-short" },
  "VLN I LEG": { profile: "spitfire-sso/violins-1-legato" },
  "VLN II": { profile: "spitfire-sso/violins-2" },
  "VLN II SPIC": { profile: "spitfire-sso/violins-2-short" },
  "VLN II PIZZ": { profile: "spitfire-sso/violins-2-short" },
  "VLN II TREM": { profile: "spitfire-sso/violins-2" },
  "VIOLAS": { profile: "spitfire-sso/violas" },
  "VIOLAS SPIC": { profile: "spitfire-sso/violas-short" },
  "VIOLAS PIZZ": { profile: "spitfire-sso/violas-short" },
  "VIOLAS TREM": { profile: "spitfire-sso/violas" },
  "CELLI": { profile: "spitfire-sso/celli" },
  "CELLI SPIC": { profile: "spitfire-sso/celli-short" },
  "CELLI PIZZ": { profile: "spitfire-sso/celli-short" },
  "BASSES": { profile: "spitfire-sso/basses" },
  "BASSES SPIC": { profile: "spitfire-sso/basses-short" },
  "BASSES PIZZ": { profile: "spitfire-sso/basses-short" },
  "SOLO CELLO": { profile: "spitfire-sso/solo-cello-legato" },
  "GUITAR": { profile: "ample/guitar-l" },
  "HARP": { style: "sampled-short", instrument: "harp", family: "plucked", overrides: { range: { practical: [36, 96], full: [23, 104] }, humanize: { ms: 4 }, velocity: { offset: -12, jitter: 2, minLenQn: 0.15 }, expression: { cc: null } } },
  "CELESTE": { style: "sampled-short", instrument: "celesta", family: "keys", overrides: { range: { practical: [48, 96], full: [34, 103] }, humanize: { ms: 3 }, velocity: { offset: -18, jitter: 2, minLenQn: 0.2 }, expression: { cc: null } } },
  "TIMPANI": { style: "percussion", instrument: "timpani", overrides: { humanize: { ms: 2 }, velocity: { jitter: 2, keepJitter: 0 } } },
  "CYMBAL": { style: "percussion", instrument: "suspended_cymbal", overrides: { humanize: { ms: 0 }, velocity: { jitter: 0, keepJitter: 0 } } },
  "SYN TEXTURE": { style: "sampled-long", family: "synth", overrides: { range: { practical: [36, 96], full: [24, 108] }, latency: { attackMs: 20, jitterMs: 2 }, vibrato: { cc: null }, expression: { cc: 11, lift: 0, phrase: { start: 80, peak: 94, hold: 88, end: 82 } }, dynamics: { cc: 1, layerMap: [0.65, 0], drift: [1, 1] } } },
  "SYN PULSE": { style: "sampled-short", family: "synth", overrides: { range: { practical: [36, 96], full: [24, 108] }, humanize: { ms: 2 }, velocity: { offset: -18, jitter: 2, minLenQn: 0.1 }, expression: { cc: null } } },
  "SYN SUB": { style: "sampled-long", family: "synth", overrides: { range: { practical: [24, 55], full: [20, 60] }, latency: { attackMs: 10, jitterMs: 0 }, vibrato: { cc: null }, expression: { cc: 11, lift: 0, phrase: { start: 75, peak: 88, hold: 82, end: 78 } }, dynamics: { cc: 1, layerMap: [0.55, 0], drift: [0, 0] } } },
};
const p = createPiece({ title: "Crónicas del Umbral", seed: 301126, tempo, lastBar: 321, sections, tracks: declarations, breathGroups: { woods: ["FL SOLO", "FLUTES", "OBOES", "CLARINETS", "BASSOONS"], brass: ["HN LEGATO", "HORNS"] }, options: { breaths: "shared", vibrato: "phrase", feel: { sampled: "on-beat" } } });

const tracks = Object.keys(declarations);
for (const t of tracks) p.dyn(t, [[1, 0, 42], [64, 0, 70], [65, 0, 58], [128, 0, 82], [129, 0, 38], [184, 0, 54], [185, 0, 55], [256, 0, 94], [257, 0, 48], [304, 0, 86], [321, 0, 36]]);

const nearest = (pc, target) => { let x = pc + 12 * Math.round((target - pc) / 12); while (x < target - 6) x += 12; while (x > target + 6) x -= 12; return x; };
const clampRange = (n, lo, hi) => { while (n < lo) n += 12; while (n > hi) n -= 12; return n; };
function chordAt(bar, root, pcs, len = 8, level = 0, color = {}) {
  const quality = pcs.map(x => ((x % 12) + 12) % 12);
  const bass = clampRange(root, 28, 43);
  p.note("BASSES", bar, 0, len - 0.12, bass, { acc: level > 1 ? 5 : 0 });
  p.note("CELLI", bar, 0, len - 0.08, clampRange(root + 12, 36, 55), { acc: level > 1 ? 3 : 0 });
  const va = [nearest(quality[0] + 48, 57), nearest((quality[2] ?? quality[0]) + 48, 64)];
  p.chord("VIOLAS", bar, 0, len - 0.08, va);
  const v2 = [nearest((quality[1] ?? quality[0]) + 60, 67), nearest((quality[3] ?? quality[2] ?? quality[0]) + 60, 74)];
  p.chord("VLN II", bar, 0, len - 0.08, v2);
  if (color.horns) p.chord("HORNS", bar, 0, len - 0.15, [nearest(quality[0] + 48, 55), nearest((quality[1] ?? quality[2]) + 48, 62)]);
  if (color.trombones) p.chord("TROMBONES", bar, 0, len - 0.15, [clampRange(root + 12, 40, 52), nearest((quality[1] ?? quality[0]) + 48, 57)]);
  if (color.tuba) p.note("TUBA", bar, 0, len - 0.15, clampRange(root, 28, 45));
}
function ostinato(track, bar, root, pcs, { beats = 8, rate = 0.5, octave = 60, accent = 8, pattern = [0, 2, 1, 2, 0, 2, 1, 2] } = {}) {
  for (let b = 0; b < beats; b += rate) {
    const absolute = p.pos(bar, b);
    if (absolute % 16 >= 14) continue; // un compás de cada cuatro deja dos tiempos de aire y cambio de arco
    const idx = Math.round(b / rate), pc = pcs[pattern[idx % pattern.length] % pcs.length];
    const limits = track.startsWith("VIOLAS") ? [48, 84] : track.startsWith("CELLI") ? [36, 76] : track.startsWith("VLN") ? [55, 91] : [36, 96];
    const pitch = clampRange(nearest(pc + octave, octave + (idx % 4 === 2 ? 7 : 2)), ...limits);
    p.noteAt(track, p.pos(bar, b), rate * 0.74, pitch, { acc: idx % Math.round(1 / rate) === 0 ? accent : 0 });
  }
}
function pizzBass(bar, root, beats = 8, level = 0) {
  for (let b = 0; b < beats; b += 2) {
    p.note("BASSES PIZZ", bar, b, 0.65, clampRange(root, 28, 45), { acc: b === 0 ? 8 + level : 0 });
    p.note("CELLI PIZZ", bar, b, 0.55, clampRange(root + 12, 40, 55), { acc: b === 0 ? 5 : 0 });
  }
}
function harpFigure(bar, root, pcs, beats = 8, soft = 0) {
  const seq = [0, 1, 2, 3, 2, 1, 2, 1];
  for (let b = 0; b < beats; b += 0.5) {
    const i = Math.round(b * 2), pc = pcs[seq[i % seq.length] % pcs.length];
    p.note("HARP", bar, b, 1.8, nearest(pc + 48, 48 + i * 2), { vel: 34 + soft + Math.round(5 * Math.sin(Math.PI * (b % 4) / 4)) });
  }
}
function celestaMotif(bar, root, tr = 0) {
  const head = [[0, 1.5], [7, 0.5], [5, 1], [3, 1]];
  head.forEach(([iv, len], i) => p.note("CELESTE", bar, [0, 1.5, 2, 3][i], len, root + iv + tr + 24, { vel: 36 + i * 3 }));
}
function line(track, bar, beat, notes, tr = 0) { return p.line(track, bar, beat, notes, { tr }); }
function hit(bar, root, strength = 100) {
  p.note("TIMPANI", bar, -0.05, 0.1, 0, { ks: true, vel: 100, keep: true });
  p.note("TIMPANI", bar, 0, 0.4, root + 24, { vel: strength });
  p.note("CYMBAL", bar, 0, 2, 48, { vel: Math.min(115, strength) });
}
function roll(bar, root, beats = 4, a = 34, b = 100) {
  p.note("TIMPANI", bar, -0.05, 0.1, 2, { ks: true, vel: 100, keep: true });
  p.note("TIMPANI", bar, 0, beats, root + 24, { vel: 94, keep: true });
  p.ramp("TIMPANI", p.pos(bar, 0), a, p.pos(bar, beats), b, 1, 0.25);
}
function guitarNote(bar, beat, len, midi, string, fret, vel = 45) {
  p.note("GUITAR", bar, beat - 0.065, len + 0.04, midi, { vel, chan: string - 1, keep: true, guitar: { string, fret } });
}
function guitarTheme(start, tr = 0, variant = 0) {
  // Posiciones V–IX; cuerda 1 = canal 0. Bajos abiertos permiten los cambios de posición.
  const melody = [
    [0, 0, 1.5, 74, 2, 5, 45], [0, 1.5, 0.5, 81, 1, 5, 48], [0, 2, 1, 78, 1, 2, 46], [0, 3, 0.75, 76, 1, 0, 42],
    [1, 0, 0.5, 77, 1, 1, 44], [1, 0.5, 1.5, 76, 1, 0, 47], [1, 2.5, 0.5, 74, 2, 5, 43], [1, 3, 1, 71, 2, 2, 40],
    [2, 0, 1.5, 69, 3, 2, 44], [2, 1.5, 0.5, 74, 2, 5, 46], [2, 2, 1, 78, 1, 2, 48], [2, 3, 1, 81, 1, 5, 50],
    [3, 0, 1.75, 79, 1, 3, 46], [3, 2, 0.75, 78, 1, 2, 42], [3, 3, 1, 76, 1, 0, 39],
  ];
  for (const [db, b, len, n, s, f, v] of melody) guitarNote(start + db, b, len, n + tr, s, f + Math.round(tr / 2), v + variant);
  for (let b = 0; b < 4; b++) {
    guitarNote(start + b, 0, 3.8, [50, 48, 47, 50][b] + tr, [4, 5, 5, 4][b], [0, 3, 2, 0][b], 31 + variant);
    guitarNote(start + b, 1, 2.7, [57, 55, 55, 57][b] + tr, 3, 2, 29 + variant);
    guitarNote(start + b, 2, 1.7, [62, 60, 59, 62][b] + tr, 3, 0, 30 + variant);
  }
}

// I — La piedra del cielo. Guitarra y celesta presentan la célula; la orquesta la descubre por capas.
guitarTheme(2);
celestaMotif(1, 50);
const prog1 = [
  [50, [2, 5, 9, 0]], [50, [2, 5, 9, 0]], [48, [0, 4, 7, 11]], [47, [11, 2, 5, 9]],
  [45, [9, 0, 2, 5]], [43, [7, 11, 2, 5]], [48, [0, 4, 7, 11]], [45, [9, 0, 2, 4]],
];
for (let i = 0; i < 8; i++) chordAt(1 + i * 8, ...prog1[i], 8, i > 4 ? 1 : 0, { horns: i >= 2 });
for (let b = 9; b <= 32; b += 8) {
  const r = [50, 48, 47, 45][((b - 9) / 8) % 4], pcs = [2, 5, 9, 0].map(x => (x + (r - 50) + 12) % 12);
  harpFigure(b, r, pcs); pizzBass(b, r);
}
line("FL SOLO", 9, 0, [[74,1.5],[81,.5],[78,1],[76,1],[null,.5],[77,.5],[76,1.5],[74,.5],[71,1],[null,1],[69,1.5],[74,.5],[78,1],[81,2],[79,1.5],[78,.5],[76,1],[null,1],[74,1.5],[81,.5],[83,1],[81,1],[78,1.5],[76,.5],[74,2],[null,2]], 0);
line("OBOES", 17, 0, [[74,1],[81,1],[78,.5],[76,1.5],[null,1],[77,.5],[79,.5],[81,1],[78,1],[76,1],[null,1],[69,1],[74,1],[78,1],[81,2],[79,1],[78,1],[76,2]], 0);
line("HN LEGATO", 33, 0, [[62,1.5],[69,.5],[66,1],[64,1],[null,.5],[65,.5],[64,1.5],[62,.5],[59,1],[null,1],[57,1.5],[62,.5],[66,1],[69,2],[67,1.5],[66,.5],[64,2],[null,1],[62,1],[69,1],[71,1],[69,1],[66,1],[64,1],[62,2]], 0);
for (let b = 33; b < 49; b += 2) { ostinato("VIOLAS SPIC", b, 50, [2,5,9,0], { octave: 48, accent: 7 }); ostinato("VLN II SPIC", b, 50, [2,5,9,0], { octave: 60, accent: 5 }); }
line("VLN I LEG", 49, 0, [[74,1.5],[81,.5],[78,1],[76,1],[77,.5],[81,.5],[83,2],[81,1],[78,1],[76,1],[74,1],[null,1],[69,1.5],[74,.5],[78,1],[81,1],[83,1],[86,2],[85,1],[83,1],[81,1],[78,1],[76,2],[74,2]], 0);
for (let b = 49; b <= 57; b += 4) { chordAt(b, b === 53 ? 43 : 50, b === 53 ? [7,11,2,5] : [2,5,9,0], 4, 2, { horns: true, trombones: true, tuba: true }); hit(b, b === 53 ? 43 : 50, 96); }
roll(60, 45, 4, 38, 105); line("FL SOLO", 60, 0, [[74,.5],[76,.5],[78,.5],[81,.5],[83,.5],[85,.5],[86,1]], 0);
chordAt(61, 50, [2,5,9,0], 4, 2, { horns: true, trombones: true, tuba: true }); hit(61, 50, 112);
guitarTheme(61, 0, -8); celestaMotif(63, 50);

// II — Señal de valor. E dorio, pulso luminoso y respuesta heroica; cromatismo de Arcane en el puente.
const roots2 = [40,36,38,40,43,36,38,40];
const pcs2 = [[4,7,11,2],[0,4,7,11],[2,5,9,0],[4,7,11,2],[7,11,2,4],[0,4,7,11],[2,5,9,0],[4,7,11,1]];
for (let i = 0; i < 8; i++) {
  const b = 65 + i * 8;
  chordAt(b, roots2[i], pcs2[i], 8, i >= 5 ? 2 : 1, { horns: true, trombones: i >= 4, tuba: i >= 5 });
  ostinato("VLN II SPIC", b, roots2[i], pcs2[i], { octave: 60, accent: 9 });
  ostinato("VIOLAS SPIC", b, roots2[i], pcs2[i], { octave: 48, accent: 7 });
  pizzBass(b, roots2[i]);
  if (i >= 2) harpFigure(b, roots2[i], pcs2[i], 8, 6);
}
line("HN LEGATO", 65, 0, [[64,1],[71,1],[68,.5],[66,1.5],[null,.5],[67,.5],[68,1],[71,1],[73,2],[71,1],[68,1],[66,1],[null,1],[61,1],[64,1],[68,1],[71,1.5],[73,.5],[76,2],[73,1],[71,1],[68,1],[66,2]], 0);
line("VLN I LEG", 73, 0, [[76,1.5],[83,.5],[80,1],[78,1],[79,.5],[80,.5],[83,1],[85,2],[83,1],[80,1],[78,1],[76,1],[null,1],[73,1],[76,1],[80,1],[83,1],[85,1],[88,2],[85,1],[83,1],[80,1],[78,2]], 0);
line("TRUMPETS", 81, 0, [[64,1],[71,1],[68,1],[66,1],[null,1],[67,.5],[68,.5],[71,1],[73,2],[76,1],[73,1],[71,1],[68,1],[66,2],[null,2]], 0);
for (const b of [81,89,97,105,113,121]) { hit(b, roots2[Math.min(7, Math.floor((b - 65) / 8))], b >= 113 ? 108 : 92); }
line("OBOES", 89, 0, [[76,1],[78,1],[76,.5],[73,1.5],[null,1],[71,1],[68,1],[66,2],[64,1],[66,1],[68,1],[71,2],[null,2]], 0);
line("FL SOLO", 97, 0, [[76,.5],[78,.5],[80,.5],[83,.5],[85,1],[83,1],[80,1],[78,1],[76,2],[null,1],[73,1],[76,1],[80,1],[83,1],[85,1],[88,3]], 0);
for (let b = 113; b <= 121; b += 4) {
  p.chord("HORNS STAC", b, 3, .35, [64,68,71], { vel: 108 }); p.chord("TRUMPETS STAC", b, 3.5, .3, [71,76,80], { vel: 112 });
}
roll(124, 40, 4, 45, 112); chordAt(125, 40, [4,7,11,2], 4, 2, { horns: true, trombones: true, tuba: true }); hit(125, 40, 114);
line("VLN I LEG", 125, 0, [[88,2],[85,1],[83,1],[80,2],[78,1],[76,3]], 0);

// III — Lo que queda de nosotros. Menor con sexta dórica como recuerdo; cello, guitarra y aire.
guitarTheme(130, 0, -10);
const prog3 = [[38,[2,5,9,0]],[34,[10,2,5,8]],[31,[7,10,2,5]],[33,[9,0,4,7]],[38,[2,5,8,0]],[36,[0,4,7,11]],[31,[7,11,2,4]]];
for (let i = 0; i < prog3.length; i++) chordAt(129 + i * 8, ...prog3[i], 8, 0, { horns: i === 3 });
line("SOLO CELLO", 137, 0, [[50,1.5],[57,.5],[53,1],[52,1],[null,1],[53,.5],[55,.5],[57,1],[55,1],[53,2],[null,1],[50,1],[53,1],[57,1],[60,2],[58,1],[57,1],[55,1],[53,2],[null,2],[50,1.5],[57,.5],[60,1],[62,1],[60,1],[58,1],[57,2],[55,1],[53,2],[50,2]], 0);
line("FL SOLO", 153, 0, [[74,1.5],[81,.5],[77,1],[76,2],[null,1],[77,1],[79,1],[81,2],[79,1],[77,1],[76,2],[null,2],[69,1],[74,1],[77,1],[81,2],[79,1],[77,1],[76,3]], 0);
for (let b = 153; b <= 169; b += 8) { p.chord("VLN II TREM", b, 0, 7.8, [62,65,69]); p.chord("VIOLAS TREM", b, 0, 7.8, [50,57]); }
line("HN LEGATO", 169, 0, [[57,2],[60,1],[62,1],[60,2],[57,1],[55,1],[53,2],[52,1],[50,3],[null,1]], 0);
p.chord("SYN TEXTURE", 129, 0, 55.5, [50,57,62,65]); p.note("SYN SUB", 129, 0, 55.5, 38);
line("GUITAR", 177, 0, [[74,2],[null,1],[81,1],[78,1],[76,2],[null,2],[69,1],[74,1],[78,1],[76,4]], 0);
// Sustituye la digitación de esta coda por posiciones abiertas estables.
for (const n of p.tracks.GUITAR.notes.filter(n => n.pos >= p.pos(177,0))) { n.chan = n.pitch >= 74 ? 0 : 1; }

// IV — La ciudad bajo la piel. Ostinato irregular por acentos, no por exceso de notas; motivo fragmentado.
const prog4 = [[36,[0,3,7,10]],[34,[10,2,5,8]],[39,[7,10,2,5]],[36,[0,3,7,10]],[32,[8,0,3,7]],[34,[10,2,5,8]],[31,[7,10,2,4]],[36,[0,3,7,11]],[36,[0,4,7,10]]];
for (let i = 0; i < prog4.length; i++) {
  const b = 185 + i * 8;
  chordAt(b, ...prog4[i], 8, i >= 5 ? 2 : 1, { horns: i >= 2, trombones: i >= 5, tuba: i >= 5 });
  ostinato("VIOLAS SPIC", b, prog4[i][0], prog4[i][1], { octave: 48, accent: 10, pattern: [0,2,1,2,3,2,1,2] });
  ostinato("CELLI SPIC", b, prog4[i][0], prog4[i][1], { octave: 36, rate: 1, accent: 7, pattern: [0,0,1,0] });
  if (i < 5) ostinato("SYN PULSE", b, prog4[i][0], prog4[i][1], { octave: 48, rate: .5, accent: 4 });
}
line("CLARINETS", 185, 0, [[60,1.5],[67,.5],[63,1],[62,1],[null,1],[63,1],[65,1],[67,1],[70,2],[67,1],[65,1],[63,2],[null,1],[58,1],[60,1],[63,1],[67,2],[65,1],[63,1],[62,3]], 0);
line("SOLO CELLO", 193, 0, [[48,1],[55,1],[51,.5],[50,1.5],[null,1],[51,.5],[53,.5],[55,1],[58,2],[55,1],[53,1],[51,2],[null,1],[48,1],[51,1],[55,1],[58,1],[60,1],[62,2],[60,1],[58,1],[55,3]], 0);
for (let b = 201; b <= 217; b += 8) { p.chord("VLN II TREM", b, 0, 7.8, [60,63,67]); p.chord("VIOLAS TREM", b, 0, 7.8, [55,58]); }
line("HN LEGATO", 209, 0, [[60,1],[67,1],[63,1],[62,1],[null,1],[63,.5],[65,.5],[67,1],[70,1],[72,2],[70,1],[67,1],[65,1],[63,2],[null,1],[60,1],[63,1],[67,1],[70,1],[72,1],[75,3]], 0);
line("TRUMPETS", 225, 0, [[60,.75],[67,.25],[63,1],[62,1],[65,.75],[67,.25],[70,1],[72,2],[70,1],[67,1],[65,1],[63,1],[62,2],[60,2]], 0);
for (const b of [209,217,225,233,241,249]) { hit(b, 36, b >= 241 ? 112 : 96); }
for (let b = 225; b <= 249; b += 4) { p.chord("HORNS STAC", b, 2.5, .3, [55,60,63], { vel: 106 }); p.chord("TROMBONES STAC", b, 3, .3, [48,55,58], { vel: 110 }); }
roll(252, 36, 4, 40, 116); chordAt(253, 36, [0,4,7,11], 4, 2, { horns: true, trombones: true, tuba: true }); hit(253, 36, 116);
line("VLN I LEG", 253, 0, [[72,2],[75,1],[79,1],[77,2],[75,1],[72,1],[70,2]], 0);

// V — El umbral recuerda. Reexposición variada, superposición de la célula y cadena de mediants hacia D mayor.
guitarTheme(258, 0, -5);
const prog5 = [[38,[2,5,9,0]],[36,[0,4,7,11]],[35,[11,2,5,9]],[33,[9,0,2,4]],[31,[7,11,2,5]],[36,[0,4,7,9]],[33,[9,1,4,7]],[38,[2,6,9,1]]];
for (let i = 0; i < prog5.length; i++) {
  const b = 257 + i * 8;
  chordAt(b, ...prog5[i], 8, i >= 5 ? 2 : 1, { horns: true, trombones: i >= 4, tuba: i >= 5 });
  if (i >= 1) harpFigure(b, prog5[i][0], prog5[i][1], 8, i * 2);
  if (i >= 2 && i <= 4) ostinato("VIOLAS SPIC", b, prog5[i][0], prog5[i][1], { octave: 48, accent: 7 });
}
line("FL SOLO", 265, 0, [[74,1.5],[81,.5],[78,1],[76,1],[null,.5],[77,.5],[79,1],[81,1],[83,2],[81,1],[78,1],[76,2],[null,1],[69,1],[74,1],[78,1],[81,1],[83,1],[86,3],[85,1],[83,1],[81,2]], 0);
line("SOLO CELLO", 265, 0, [[50,4],[53,4],[55,4],[57,4],[60,4],[58,4],[57,4],[53,4]], 0);
line("HN LEGATO", 281, 0, [[62,1.5],[69,.5],[66,1],[64,1],[65,.5],[67,.5],[69,1],[71,1],[74,2],[71,1],[69,1],[66,2],[null,1],[64,1],[66,1],[69,1],[71,1],[72,1],[74,3]], 0);
line("VLN I LEG", 289, 0, [[74,1],[81,1],[78,.5],[76,1.5],[null,.5],[77,.5],[79,1],[81,1],[83,1],[86,2],[85,1],[83,1],[81,1],[78,1],[76,2],[null,1],[74,1.5],[81,.5],[83,1],[86,1],[88,2],[86,1],[83,1],[81,2]], 0);
line("TRUMPETS", 305, 0, [[74,1],[81,1],[78,1],[76,1],[77,1],[79,1],[81,2],[83,2],[81,1],[79,1],[78,1],[76,1],[74,2],[71,2]], 0);
for (const b of [289,297,305,313]) { hit(b, b === 297 ? 43 : 50, b >= 305 ? 114 : 100); }
roll(312, 45, 4, 40, 110);
chordAt(313, 50, [2,6,9,1], 8, 2, { horns: true, trombones: true, tuba: true }); hit(313, 50, 116);
line("VLN I LEG", 313, 0, [[86,2],[83,1],[81,1],[78,2],[76,1],[74,3]], 0);
line("FL SOLO", 313, 0, [[74,4],[78,2],[81,2],[86,4]], 0);
celestaMotif(317, 50); p.note("HARP", 317, 0, 3.5, 74, { vel: 36 }); p.note("GUITAR", 317, 1, 2.5, 74, { vel: 34, chan: 1, keep: true });

p.perform();
const report = p.check({ clashSkip: ["TIMPANI", "CYMBAL", "SYN TEXTURE", "SYN PULSE", "SYN SUB", "GUITAR", "HARP", "CELESTE"] });
writeFileSync(join(OUT, "validation.json"), JSON.stringify(report, null, 2));
writeFileSync(join(OUT, "plan.json"), JSON.stringify({ title: "Crónicas del Umbral", durationSeconds: p.timeline.secOf(p.pos(321, 0)), pieces, sections, motif: "D5–A5–F#5–E5: cuarta ascendente, tercera descendente, paso descendente; silencios como cuarto elemento", harmonicLanguage: "Dorio, interchange menor/dorio, mediants cromáticas, extensiones 9/11, pedal de dominante y apertura final a D mayor" }, null, 2));

const midi = p.toBridge({ bounds: [1, ...sections.map(s => s.bar).filter(b => b > 1), 323] });
// Combina técnicas de una sección en una pista All techniques y antepone keyswitches reales del patch cargado.
const mergeMap = {
  "HORNS": [["HORNS",0],["HORNS STAC",4]],
  "TRUMPETS": [["TRUMPETS",0],["TRUMPETS STAC",4]],
  "TROMBONES": [["TROMBONES",0],["TROMBONES STAC",4]],
  "TUBA": [["TUBA",0],["TUBA STAC",4]],
  "VLN II": [["VLN II",0],["VLN II SPIC",7],["VLN II PIZZ",14],["VLN II TREM",21]],
  "VIOLAS": [["VIOLAS",0],["VIOLAS SPIC",7],["VIOLAS PIZZ",14],["VIOLAS TREM",21]],
  "CELLI": [["CELLI",0],["CELLI SPIC",7],["CELLI PIZZ",14]],
  "BASSES": [["BASSES",0],["BASSES SPIC",5],["BASSES PIZZ",11]],
};
for (const [dest, sources] of Object.entries(mergeMap)) {
  const items = [];
  for (let si = 0; si < sources.length; si++) {
    const [src, ks] = sources[si];
    const higher = sources.slice(si + 1).flatMap(([other]) => (midi[other] || []).flatMap(it => it.notes.map(n => ({ a:(it.bar-1)*4+n.beat, b:(it.bar-1)*4+n.beat+n.len }))));
    for (const item of midi[src] || []) {
      const copy = structuredClone(item);
      copy.notes = copy.notes.filter(n => {
        const a = (item.bar-1)*4+n.beat, b = a+n.len;
        return !higher.some(h => a < h.b-.01 && b > h.a+.01);
      });
      if (!copy.notes.length) continue;
      copy.notes.push({ pitch: ks, beat: Math.max(0, copy.notes[0].beat - .05), len: .04, vel: 100 });
      items.push(copy);
    }
  }
  midi[dest] = items.sort((a,b) => a.bar - b.bar);
  for (const [src] of sources) if (src !== dest) delete midi[src];
}
// Ample: String Force antes de cada nota y canal = cuerda. Los bajos usan canales 3–5; melodía 0–2.
for (const item of midi.GUITAR || []) {
  const forced = [];
  for (const n of item.notes) {
    const chan = n.chan ?? (n.pitch >= 64 ? 0 : 3);
    forced.push({ pitch: 36 - chan, beat: Math.max(0, n.beat - .06), len: .03, vel: 90, chan });
    forced.push({ ...n, chan });
  }
  item.notes = forced;
}
// Lo que recibirá REAPER, tras la fusión de técnicas y los String Force: si hay eventos imposibles no se escribe nada.
const KS = { GUITAR: (n) => n.pitch >= 31 && n.pitch <= 36 && n.len <= 0.031 };
for (const [dest, sources] of Object.entries(mergeMap)) { const ks = new Set(sources.map(([, k]) => k)); KS[dest] = (n) => ks.has(n.pitch) && n.len <= 0.041; }
const payload = checkPayload(midi, { timeline: p.timeline, keyswitches: (track, n) => KS[track]?.(n) ?? false });
for (const line of formatPayloadReport(payload, { max: 30 })) console.error(line);
// Pendiente de decidir por oído: los keyswitches de un item que empieza con nota en el beat 0 caen en el mismo
// pulso que la nota (Math.max(0, beat - .05)). Se listan, pero no bloquean la escritura; cualquier otro error sí.
const blocking = payload.errors.filter((e) => e.code !== "keyswitch");
if (payload.errors.length > blocking.length) console.error(`AVISO: ${payload.errors.length - blocking.length} keyswitches en el mismo pulso que su nota (ver lista arriba)`);
if (blocking.length) throw new PayloadError({ ...payload, errors: blocking }, OUT);
writeFileSync(join(OUT, "midi.json"), JSON.stringify(midi));
mkdirSync(join(OUT, "cmd"), { recursive: true });
for (const [track, items] of Object.entries(midi)) writeFileSync(join(OUT, "cmd", `${track.replace(/[^A-Z0-9]+/gi,"_")}.json`), JSON.stringify({ type: "replace_midi", track, midi: items }));

const patch = {
  "FL SOLO":"SSO - Flute Solo - Total Performance", "FLUTES":"SSO - Flutes a2 - All techniques", "OBOES":"SSO - Oboes a2 - All techniques", "CLARINETS":"SSO - Clarinets a2 - All techniques", "BASSOONS":"SSO - Bassoons a2 - All techniques",
  "HN LEGATO":"SSO - Horns a2 - Performance", "HORNS":"SSO - Horns a6 - All techniques", "TRUMPETS":"SSO - Trumpets a2 - All techniques", "TROMBONES":"SSO - Tenor Trombones a2 - All techniques", "TUBA":"SSO - Tuba Solo - All techniques",
  "TIMPANI":"SSO - Timpani", "CYMBAL":"SSO - Cymbal Med", "SOLO CELLO":"SSO - Solo Cello - Performance", "GUITAR":"VST3:Ample Guitar L (Ample Sound)", "HARP":"SSO - Harp - Normale", "CELESTE":"SSO - Celeste",
  "VLN I LEG":"SSO - Violins 1 - Performance", "VLN II":"SSO - Violins 2 - All techniques", "VIOLAS":"SSO - Violas - All techniques", "CELLI":"SSO - Celli - All techniques", "BASSES":"SSO - Basses - All techniques",
  "SYN TEXTURE":"CDA - TEXTURE", "SYN PULSE":"CDA - PULSE", "SYN SUB":"CDA - SUB",
};
const groups = [
  ["WOODWINDS","#6fb36f",["FL SOLO","FLUTES","OBOES","CLARINETS","BASSOONS"]],
  ["BRASS","#d9a23a",["HN LEGATO","HORNS","TRUMPETS","TROMBONES","TUBA"]],
  ["PERCUSSION","#8a8a8a",["TIMPANI","CYMBAL"]],
  ["SOLOISTS & COLOUR","#c58fe0",["GUITAR","SOLO CELLO","HARP","CELESTE"]],
  ["STRINGS","#c85a5a",["VLN I LEG","VLN II","VIOLAS","CELLI","BASSES"]],
  ["SYNTH SUPPORT","#3d3d7a",["SYN TEXTURE","SYN PULSE","SYN SUB"]],
];
const buildTracks = [];
for (const [name,color,names] of groups) {
  buildTracks.push({ name, color, folder: 1, volume_db: 0 });
  names.forEach((n,i) => buildTracks.push({ name:n, color, folder:i===names.length-1?-1:0, fx: patch[n].startsWith("VST3") ? [{ fx:patch[n], params:{ "S-Auto Mod Tog":0, "Auto Legato":0, "Cycle Plus Tog":1, "M-Start Time":0.4, "M-Release Time":0.02 } }] : [], volume_db: n.startsWith("SYN") ? -12 : n === "GUITAR" ? -3 : 0 }));
}
const markers = sections.map(s => ({ bar:s.bar, name:s.name }));
const build = buildSpec(p.timeline, { tracks:buildTracks, markers });
build.replace_tempo = true; build.replace_markers = true;
writeFileSync(join(OUT,"build.json"),JSON.stringify(build));
writeFileSync(join(OUT,"patches.json"),JSON.stringify(patch,null,2));
const summary = { errors:report.errors.length, warnings:report.warnings.length, lint:report.lint.length, clashes:report.clashes.length, durationSeconds:p.timeline.secOf(p.pos(321,0)), tracks:Object.keys(midi).length, notes:Object.values(midi).flatMap(x=>x).reduce((a,i)=>a+i.notes.length,0), cc:Object.values(midi).flatMap(x=>x).reduce((a,i)=>a+i.cc.length,0) };
writeFileSync(join(OUT,"summary.json"),JSON.stringify(summary,null,2));
console.log(JSON.stringify(summary,null,2));
if (report.errors.length) { console.error(report.errors.slice(0,30).join("\n")); process.exitCode = 2; }
