export const NOTE = (name) => {
  const pc = { C: 0, "C#": 1, Db: 1, D: 2, "D#": 3, Eb: 3, E: 4, F: 5, "F#": 6, Gb: 6, G: 7, "G#": 8, Ab: 8, A: 9, "A#": 10, Bb: 10, B: 11 };
  const m = name.match(/^([A-G](?:#|b)?)(-?\d)$/);
  if (!m) throw new Error(`Nota inválida: ${name}`);
  return 12 * (Number(m[2]) + 1) + pc[m[1]];
};

export const phrase = (text) => text.split(/\s+/).filter((x) => x && x !== "|").map((token) => {
  const [name, dur] = token.split(":");
  const len = Number(dur);
  if (!(len > 0)) throw new Error(`Duración inválida: ${token}`);
  return [name === "r" ? null : NOTE(name), len, {}];
});

export const oct = (text, amount) => text.replace(/([A-G](?:#|b)?)(-?\d+)/g, (_, name, octave) => `${name}${Number(octave) + amount}`);

export function line(p, track, bar, text, options = {}) {
  const spec = typeof text === "string" ? phrase(text) : text;
  const expected = options.beats ?? spec.reduce((s, [, len]) => s + len, 0);
  const actual = spec.reduce((s, [, len]) => s + len, 0);
  if (Math.abs(expected - actual) > 1e-6) throw new Error(`${track} c.${bar}: ${actual} qn, esperaba ${expected}`);
  return p.line(track, bar, 0, spec, { id: options.id || `${track}-${bar}`, legato: options.legato });
}

export function bars(p, track, start, lines, options = {}) {
  lines.forEach((text, i) => line(p, track, start + i, text, { ...options, beats: p.barLen(start + i), id: `${options.id || track}-${start + i}` }));
}

function padPhrases(p, track, rows, voices, lo, hi, options = {}) {
  for (let i = 0; i < rows.length; i += 4) {
    const chunk = rows.slice(i, i + 4);
    p.pad(track, chunk, voices, lo, hi, options);
    const end = chunk.at(-1).pos + chunk.at(-1).len;
    if (i + 4 < rows.length) for (const n of p.tracks[track].notes) {
      if (Math.abs(n.pos + n.len - end) < 0.03) n.len = Math.max(0.2, n.len - Math.min(0.4, n.len * 0.2));
    }
  }
}

export function pads(p, rows, level = 45, color = 0) {
  padPhrases(p, "VLN1", rows, 2, 67, 88, { center: 76 + color, bassCovers: true });
  padPhrases(p, "VLN2", rows, 2, 60, 79, { center: 68 + color, bassCovers: true });
  padPhrases(p, "VLA", rows, 3, 52, 72, { center: 61 + color, bassCovers: true });
  padPhrases(p, "VC", rows, 2, 43, 64, { center: 52, bassCovers: true });
  p.bass("CB", rows, 28, 48, { hold: false });
  p.dyn(["VLN1", "VLN2", "VLA", "VC", "CB"], [[rows[0].bar, 0, level], [rows.at(-1).bar, Math.max(0, rows.at(-1).len - 0.25), Math.max(20, level - 5)]]);
}

export function brassBeds(p, rows, level = 65) {
  padPhrases(p, "HN", rows, 3, 48, 72, { center: 60, bassCovers: true });
  padPhrases(p, "TBN", rows, 3, 43, 65, { center: 53, bassCovers: true });
  padPhrases(p, "TUBA", rows, 1, 31, 52, { center: 42, bassCovers: true });
  p.dyn(["HN", "TBN", "TUBA"], [[rows[0].bar, 0, level - 8], [rows.at(-1).bar, Math.max(0, rows.at(-1).len - 0.25), level - 12]]);
}

export function woodBeds(p, rows, level = 45) {
  padPhrases(p, "CL", rows, 2, 55, 76, { center: 65, bassCovers: true });
  padPhrases(p, "BSN", rows, 2, 40, 62, { center: 50, bassCovers: true });
  p.dyn(["CL", "BSN"], [[rows[0].bar, 0, level], [rows.at(-1).bar, Math.max(0, rows.at(-1).len - 0.25), level - 5]]);
}

export function harp(p, rows, level = 48, per = 2) {
  p.harpArp("HARP", rows, 48, 86, { per, ring: 0.8, acc: -3 });
  p.dyn("HARP", [[rows[0].bar, 0, level], [rows.at(-1).bar, Math.max(0, rows.at(-1).len - 0.25), Math.max(25, level - 8)]]);
}

export function pizz(p, rows, level = 48) {
  p.pizzBass("STR PIZZ", rows, { lo: 36, hi: 52, top: 60, acc: -4 });
  p.dyn("STR PIZZ", [[rows[0].bar, 0, level], [rows.at(-1).bar, 0, Math.max(25, level - 5)]]);
}

export function motor(p, rows, options = {}) {
  const { track = "STR SPICC", per = 2, lo = 50, hi = 79, level = 58, pattern = [0, 2, 1, 2] } = options;
  for (const row of rows) {
    if (row.sym === "-") continue;
    const tones = p.chordPitches(row.sym, lo, hi);
    const count = Math.round(row.len * per);
    for (let i = 0; i < count; i++) {
      const pitch = tones[pattern[i % pattern.length] % tones.length];
      const beat = row.beat + i / per;
      p.note(track, row.bar, beat, Math.min(0.32, 0.8 / per), pitch, { acc: i % per === 0 ? 5 : -3 });
    }
  }
  p.dyn(track, [[rows[0].bar, 0, level], [rows.at(-1).bar, 0, Math.max(25, level - 4)]]);
}

export function sparkle(p, rows, level = 40) {
  for (const row of rows) {
    if (row.sym === "-") continue;
    const tones = p.chordPitches(row.sym, 72, 100);
    p.note("CELESTA", row.bar, 0, 0.7, tones[0], { acc: -5 });
    p.note("CELESTA", row.bar, 1.5, 0.5, tones[Math.min(2, tones.length - 1)], { acc: -9 });
    if (p.barLen(row.bar) === 3) p.note("CELESTA", row.bar, 2.25, 0.35, tones[1], { acc: -10 });
  }
  p.dyn("CELESTA", [[rows[0].bar, 0, level], [rows.at(-1).bar, 0, Math.max(22, level - 8)]]);
}

export function run(p, track, bar, startBeat, pitches, dur = 0.25, level = 72) {
  pitches.forEach((pitch, i) => p.note(track, bar, startBeat + i * dur, dur * 0.88, pitch, { acc: i === pitches.length - 1 ? 8 : -3 + i }));
  p.dyn(track, [[bar, startBeat, level - 12], [bar, startBeat + pitches.length * dur, level]]);
}

export function downbeat(p, bar, sounding, strength = 90, crash = false) {
  p.timpHit(bar, 0, sounding, strength);
  p.ensembleHit(bar, 0, "low", strength - 12, { len: 1.5 });
  if (crash) p.cymHit(bar, 0, Math.min(118, strength + 8), { len: 4 });
}
