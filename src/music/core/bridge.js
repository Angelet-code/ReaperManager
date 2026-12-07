// Output for the REAPER bridge: MIDI items per track (replace_midi) and the session spec (build_beat).
import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { clamp } from "./util.js";
import { checkPayload, formatPayloadReport, PayloadError } from "./payload.js";

const EARLY = 0.3; // how far (qn) before a section bound an attack may start and still belong to the next section

// Split a performed track into items at section bounds, never cutting a note that crosses a bound.
// bounds: bars where items may start (first = 1, last = end bar + 1); names: item names by start bar.
// single: one item for the whole piece. Each item starts every CC at its curve's value (no jump at the start).
//
// An event written before a bound:
// - if it starts up to EARLY qn before it and still sounds across it, it is the anticipated attack of the next
//   section: it goes to that section's item and starts on the bound, shorter by its lead (checkPayload
//   reports it as "moved");
// - if it ends before the bound (a keyswitch ahead of a downbeat hit, the last short note of the section) it
//   stays where it was written, in its own section. A section that holds nothing else gets a short item
//   from the bar of that event, not an item over the whole silent section; before the first bound, the first
//   item reaches back to the bar of that event.
export function trackItems(d, timeline, { bounds, names = {}, single = false, title = "" }) {
  const { pos } = timeline;
  const first = bounds[0], lastB = bounds[bounds.length - 1];
  let cuts = single ? [first, lastB] : [...bounds];
  cuts = cuts.filter((b, i) => i === 0 || i === cuts.length - 1 || !d.notes.some((n) => n.pos < pos(b) - EARLY && n.pos + n.len > pos(b) + 0.01));
  const anticipates = (n, q) => n.pos >= q - EARLY && n.pos < q && n.pos + n.len > q + 1e-9;
  const out = [];
  for (let i = 0; i < cuts.length - 1; i++) {
    const b = cuts[i + 1], q0 = pos(cuts[i]), p1 = pos(b);
    const isFirst = i === 0, isLast = i === cuts.length - 2;
    const inSeg = (n) => (isFirst || n.pos >= q0 || anticipates(n, q0)) && (isLast || (n.pos < p1 && !anticipates(n, p1)));
    const own = d.notes.filter(inSeg);
    if (!own.length) continue;
    const crosses = (n) => n.pos < q0 && n.pos + n.len > q0 + 1e-9; // starts before this section and sounds into it
    const from = own.reduce((m, n) => (crosses(n) ? m : Math.min(m, n.pos)), Infinity); // first event kept where written
    let a = !isLast && own.every((n) => n.pos >= p1 - EARLY) ? b - 1 : cuts[i];
    while (a > 1 && pos(a) > from + 1e-9) a--;
    const p0 = pos(a);
    const notes = own.map((n) => {
      const at = crosses(n) ? q0 : n.pos;
      return { pitch: n.pitch, beat: +(at - p0).toFixed(4), len: +(n.len - (at - n.pos)).toFixed(4), vel: n.vel, ...(n.chan !== undefined ? { chan: n.chan } : {}) };
    });
    const ccs = d.cc.filter((c) => c.pos >= p0 - 1e-6 && (isLast || c.pos < p1 - 1e-6))
      .map((c) => (c.pb !== undefined ? { beat: +(c.pos - p0).toFixed(4), pb: c.pb } : { beat: +(c.pos - p0).toFixed(4), cc: c.cc, value: clamp(c.value, 0, 127) }));
    const nums = new Set(d.cc.filter((c) => c.cc !== undefined).map((c) => c.cc));
    for (const num of nums) {
      if (ccs.some((c) => c.cc === num && c.beat < 0.01)) continue;
      const pts = d.cc.filter((c) => c.cc === num).sort((x, y) => x.pos - y.pos);
      const before = pts.filter((c) => c.pos <= p0).pop(), after = pts.find((c) => c.pos > p0);
      let v = num === 64 ? 0 : undefined;
      if (before && after && num !== 64) v = Math.round(before.value + ((after.value - before.value) * (p0 - before.pos)) / (after.pos - before.pos));
      // the sustain pedal (CC64) always starts lifted, never inherited from the previous passage
      else if (before && num !== 64) v = before.value; else if (after && num !== 64) v = after.value;
      if (v !== undefined) ccs.unshift({ beat: 0, cc: num, value: clamp(v, 0, 127) });
    }
    // item length: up to the bound or until the last note is covered (whole bars)
    const endQ = Math.max(p1 - p0, ...notes.map((n) => n.beat + n.len)) + p0;
    let endBar = b;
    while (pos(endBar) < endQ - 1e-6) endBar++;
    out.push({ bar: a, bars: endBar - a, name: cuts.length > 2 ? names[cuts[i]] ?? `c.${cuts[i]}` : title, notes, cc: ccs });
  }
  return out;
}

export const replaceMidi = (track, items) => ({ type: "replace_midi", track, midi: items });
export const fileNameOf = (track) => track.replace(/[^A-Z0-9]+/gi, "_");

// build_beat spec from the tempo map, markers and track specs ({ name, color, folder, volume_db, pan, sends, fx }).
export function buildSpec(timeline, { tracks = [], markers = [] } = {}) {
  const [c0, ...rest] = timeline.changes;
  return {
    type: "build_beat", tempo: c0.bpm, timesig: [c0.num || 4, c0.den || 4],
    tempo_changes: rest.map((c) => ({ bar: c.bar, bpm: c.bpm, ...(c.num ? { timesig: [c.num, c.den] } : {}) })),
    tracks, markers
  };
}

// Write out/midi.json, out/cmd/<track>.json (replace_midi each) and, if given, out/build.json.
// The payload is checked first (checkPayload): with errors nothing is written and a PayloadError listing
// them is thrown, so the generator exits with a non-zero code. o: {
//   validate   "error" (default) | "warn" (list the errors and write anyway: only when the generator asks for it);
//   source     the performed notes ({ "<track>": { notes } }), to compare note count and positions;
//   timeline   the piece's timeline (else it is taken from the build spec);
//   keyswitches  { "<track>": [pitches] } or (track, note) => boolean, when there is no source;
//   log        where the lists go (default console.error) }
// Returns the report of checkPayload.
export function writeBridgeFiles(dir, midi, build, o = {}) {
  const validate = o.validate ?? "error";
  if (validate !== "error" && validate !== "warn") throw new Error(`writeBridgeFiles: validate must be "error" or "warn", got ${JSON.stringify(o.validate)}`);
  const log = o.log ?? ((line) => console.error(line));
  const report = checkPayload(midi, { timeline: o.timeline, build, source: o.source, keyswitches: o.keyswitches });
  if (report.errors.length && validate === "error") throw new PayloadError(report, dir);
  if (report.errors.length) log(`${dir}: written with impossible events because the generator asked for validate "warn"`);
  for (const line of formatPayloadReport(report, { max: 30 })) log(line);
  mkdirSync(join(dir, "cmd"), { recursive: true });
  writeFileSync(join(dir, "midi.json"), JSON.stringify(midi));
  for (const [t, its] of Object.entries(midi)) writeFileSync(join(dir, "cmd", `${fileNameOf(t)}.json`), JSON.stringify(replaceMidi(t, its)));
  if (build) writeFileSync(join(dir, "build.json"), JSON.stringify(build));
  return report;
}
