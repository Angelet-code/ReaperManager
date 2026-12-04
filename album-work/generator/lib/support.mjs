import { voice, chordPitches } from "../../../src/music/index.js";
import { addRealizationNote } from "./orchestration.mjs";

const TUNING = [64, 59, 55, 50, 45, 40]; // cuerdas 1→6
const arpPhrase = (n) => n.origin?.phrase?.includes("arpegio");

export function prepareGuitar(p) {
  const d = p.tracks["GTR L"];
  if (!d) throw new Error("Falta GTR L");
  const notes = d.notes.filter((n) => !n.ks).sort((a, b) => a.nominalPos - b.nominalPos);
  const rnd = p.rng("GTR L", "written-velocity");
  for (const n of notes) {
    const g = n.guitar;
    if (!g || !Number.isInteger(g.string) || !Number.isInteger(g.fret)) throw new Error("Guitarra sin mástil");
    if (TUNING[g.string - 1] + g.fret !== n.pitch) throw new Error(`Afinación/traste ≠ pitch en ${n.origin?.phrase}`);
    const bar = p.timeline.barOf(n.nominalPos);
    const delicate = (bar >= 25 && bar <= 28) || (bar >= 237 && bar <= 244);
    const leadMs = delicate ? 25 : 45;
    n.pos = Math.max(0, n.nominalPos - p.timeline.ms2qn(leadMs, n.nominalPos));
    n.len = n.nominalLen; // todo el ataque se adelanta; no se crea solape en la misma cuerda
    const h = p.sectionAt(n.nominalPos);
    const movement = bar < 57 ? 1 : bar < 153 ? 2 : bar < 217 ? 3 : bar < 307 ? 4 : 5;
    const base = arpPhrase(n) ? 29 : movement === 1 || movement === 2 ? 43 : 34;
    const local = p.timeline.measureAt(n.nominalPos);
    const beat = n.nominalPos - local.qn;
    const figure = 1.6 * Math.sin(Math.PI * Math.min(1, Math.max(0, (beat + n.nominalLen * 0.5) / local.len)));
    const phraseArc = Math.max(-2, Math.min(3, (h.vib - 50) / 12));
    n.vel = Math.max(24, Math.min(58, Math.round(base + figure + phraseArc + rnd.rr(1))));
    n.chan = g.string - 1; n.keep = true;
    n.performance = { leadMs, startTime: delicate ? 20 : 0, releaseMs: delicate ? 230 : 50 };
  }
  if (!notes.length) return;
  // Sustain enclavado una sola vez; String Force llega 3 ticks (480 ppq) antes de cada nota.
  d.notes.push({ pos: Math.max(0, notes[0].pos - 0.05), len: 0.1, pitch: 24, vel: 100, chan: 0, keep: true, ks: true, articulation: "Sustain" });
  for (const n of notes) d.notes.push({
    pos: Math.max(0, n.pos - 3 / 480), len: 2 / 480, pitch: 37 - n.guitar.string,
    vel: 90, chan: n.chan, keep: true, ks: true, stringForce: true, forPitch: n.pitch
  });
  p.cc("GTR L", 0, 1, 0); // sin vibrato global ni Auto Mod heredado
}

function synthNote(p, bar, beat, len, pitch, vel) {
  const n = addRealizationNote(p, "SYN", "ReaSynth", p.pos(bar, beat), len, pitch, "support", { vel, keep: true });
  n.track = "SYN"; n.host = "SYN";
}

export function writeSynth(p, harmony) {
  const at = (bar) => harmony.harmony[bar - 1];
  // I 33–36: resonancia aguda sostenida, no pulso.
  for (let bar = 33; bar <= 36; bar++) {
    const pitches = voice(at(bar).sym, 2, 72, 88, null, { center: 79, bassCovers: true });
    pitches.forEach((pitch, i) => synthNote(p, bar, 0, 3.75, pitch, 25 + (bar - 33) * 2 - i * 3));
  }
  // II 1–8 y 57–64: pulso medio/agudo subordinado al ostinato, sin melodía.
  for (const [a, b] of [[57, 64], [113, 120]]) for (let bar = a; bar <= b; bar++) {
    const pitches = voice(at(bar).sym, 3, 64, 84, null, { center: 73, bassCovers: true });
    for (let beat = 0; beat < 4; beat++) {
      const pick = [0, 1, 2, 1][beat];
      const arc = 2 * Math.sin(Math.PI * (beat + 0.5) / 4);
      synthNote(p, bar, beat, 0.22, pitches[pick], Math.round(27 + (bar - a) * 0.45 + arc));
    }
  }
  // III 37–44: textura media; 49–52: retirada de nivel mientras el filtro se cierra en setup posterior.
  for (let bar = 189; bar <= 196; bar++) {
    const pitches = voice(at(bar).sym, 2, 60, 79, null, { center: 68, bassCovers: true });
    pitches.forEach((pitch, i) => synthNote(p, bar, 0, 2.7, pitch, 22 + Math.round((bar - 189) * 0.8) - i * 3));
  }
  for (let bar = 201; bar <= 204; bar++) {
    const pitches = voice(at(bar).sym, 2, 62, 79, null, { center: 68, bassCovers: true });
    pitches.forEach((pitch, i) => synthNote(p, bar, 0, 2.65, pitch, 27 - (bar - 201) * 2 - i * 3));
  }
  // IV 53–60 pulso; 61–64 crecimiento subordinado. La apertura de filtro requiere el parámetro real.
  for (let bar = 269; bar <= 276; bar++) {
    const pitches = voice(at(bar).sym, 3, 64, 84, null, { center: 73, bassCovers: true });
    for (let beat = 0; beat < 3; beat += 0.5) {
      const i = Math.round(beat * 2), arc = 2 * Math.sin(Math.PI * (beat + 0.25) / 3);
      synthNote(p, bar, beat, 0.18, pitches[[0, 1, 2, 1, 2, 1][i]], Math.round(25 + (bar - 269) * 0.65 + arc));
    }
  }
  for (let bar = 277; bar <= 280; bar++) {
    const pitches = voice(at(bar).sym, 2, 64, 84, null, { center: 74, bassCovers: true });
    pitches.forEach((pitch, i) => synthNote(p, bar, 0, 2.7, pitch, 28 + (bar - 277) * 2 - i * 3));
  }
}

function harpWindow(p, harmony, a, b, meter) {
  const track = "HARP N";
  p.cc(track, p.pos(a, 0), 64, 127);
  for (let bar = a; bar <= b; bar++) {
    const tones = chordPitches(harmony.harmony[bar - 1].sym, 48, 76);
    const onsets = meter === 3 ? [0, 1, 2] : [0, 1, 2, 3];
    onsets.forEach((beat, i) => {
      const pitch = tones[(i + bar) % tones.length];
      const arc = 3 * Math.sin(Math.PI * (i + 0.5) / onsets.length);
      const n = addRealizationNote(p, track, "Normale", p.pos(bar, beat), 0.5, pitch, "movement", { vel: Math.round(31 + arc + ((bar - a) % 3)), keep: true });
      n.track = track; n.host = track;
    });
  }
  p.cc(track, p.pos(b + 1, 0), 64, 0);
}

export function writeColours(p, harmony) {
  harpWindow(p, harmony, 29, 36, 4);       // I 29–36
  harpWindow(p, harmony, 245, 252, 3);     // IV 29–36
  harpWindow(p, harmony, 299, 302, 3);     // IV 83–86
  harpWindow(p, harmony, 331, 338, 4);     // V 25–32
  // Dos ataques solos en V 1–8, sin convertirlos en arpegio.
  for (const [bar, velocity] of [[307, 30], [311, 34]]) {
    const tone = chordPitches(harmony.harmony[bar - 1].sym, 60, 76)[0];
    const n = addRealizationNote(p, "HARP N", "Normale", p.pos(bar, 0), 2, tone, "transition", { vel: velocity, keep: true });
    n.track = "HARP N"; n.host = "HARP N";
  }
  for (const [local, velocity] of [[25, 34], [28, 38]]) {
    const bar = 306 + local;
    const pitch = voice(harmony.harmony[bar - 1].sym, 1, 76, 92, null, { center: 82, bassCovers: true })[0];
    const n = addRealizationNote(p, "CEL", "Celeste", p.pos(bar, 0), 1.5, pitch, "response", { vel: velocity, keep: true });
    n.track = "CEL"; n.host = "CEL";
  }
}

function timp(p, bar, beat, len, key, technique, velocity, rollFrom = null, rollTo = null) {
  const pos = Math.max(0, p.pos(bar, beat) - p.timeline.ms2qn(10, p.pos(bar, beat)));
  const n = addRealizationNote(p, "TIMP", technique, pos, len, key, "transition", { vel: velocity, keep: true, provisionalPitch: true });
  n.track = `TIMP::${technique}`; n.host = "TIMP"; n.nominalPos = p.pos(bar, beat); n.nominalLen = len;
  if (rollTo !== null) p.ramp(n.track, pos, rollFrom, pos + len, rollTo, 1, 0.25);
}
const hit = (p, bar, key, velocity = 82, beat = 0) => timp(p, bar, beat, 0.45, key, "hit", velocity);
// El redoble de II 69–72 dominó su primera medición; solo esa preparación reduce capa CC1 y ataque.
// Los demás redobles conservan su interpretación: sus clímaxes ya superaban las secciones precedentes.
const roll = (p, bar, beat, len, key, from, to) => {
  const restrained = bar === 125;
  const level = (v) => restrained ? Math.round(v * 0.55) : v;
  return timp(p, bar, beat, Math.max(0.1, len - 0.03), key, "roll", restrained ? 65 : 80, level(from), level(to));
};

function cymKs(p, pos) {
  p.tracks["CYM 1"].notes.push({ pos: Math.max(0, pos - 0.05), len: 0.1, pitch: 38, vel: 100, keep: true, ks: true });
}
function cymNote(p, bar, beat, len, pitch, velocity) {
  const pos = p.pos(bar, beat); cymKs(p, pos);
  p.tracks["CYM 1"].notes.push({ pos, len, pitch, vel: velocity, keep: true });
}
function cymSwell(p, endBar, lenQn, peak, withHit) {
  const start = p.pos(endBar, 0) - lenQn, end = p.pos(endBar, 0);
  cymNote(p, endBar, -lenQn, lenQn + 1.1, 55, 76);
  p.ramp("CYM 1", start, 10, start + lenQn * 0.6, Math.round(peak * 0.5), 1, 0.25);
  p.ramp("CYM 1", start + lenQn * 0.6, Math.round(peak * 0.5), end - 0.02, peak, 1, 0.25);
  p.ramp("CYM 1", end, peak, end + 1.05, Math.round(peak * 0.35), 1, 0.25);
  if (withHit) cymNote(p, endBar, 0, 3, 48, Math.min(112, peak));
}

export function writePercussion(p) {
  p.score.track("CYM 1");
  // Mapa PROVISIONAL solicitado: teclas D=50, A=57, G=55; salida presumiblemente una octava abajo.
  hit(p, 45, 57, 72); hit(p, 47, 57, 80); roll(p, 48, 0, 3.35, 57, 50, 86);
  hit(p, 49, 50, 88); hit(p, 53, 50, 90); roll(p, 53, 1, 7, 50, 62, 82);
  hit(p, 57, 50, 72); hit(p, 61, 50, 80);
  roll(p, 125, 0, 15.35, 57, 58, 96); // II 69–72, termina antes de la última corchea.
  hit(p, 137, 50, 102); hit(p, 141, 50, 94); roll(p, 143, 0, 7.8, 57, 70, 94);
  roll(p, 197, 0, 8.8, 57, 55, 98);   // III 45–47, nada nuevo en 48.
  hit(p, 285, 50, 88); hit(p, 293, 55, 98); roll(p, 296, 0, 5.8, 57, 64, 110); hit(p, 298, 50, 112);
  cymSwell(p, 298, 3, 112, true);      // IV 81 swell → 82 golpe.
  hit(p, 351, 57, 76); roll(p, 353, 0, 7.8, 57, 58, 96); // V 45 y 47–48.
  cymSwell(p, 355, 8, 92, true);       // V 47–49, golpe solo en 49.
  hit(p, 355, 50, 90); hit(p, 363, 55, 96); hit(p, 367, 55, 100); roll(p, 368, 0, 7.8, 57, 62, 92);
  hit(p, 379, 55, 78); hit(p, 386, 50, 84);
}
