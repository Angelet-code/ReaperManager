import { voice, bassNote } from "../../../src/music/index.js";
import { SECTIONS, active } from "./sections.mjs";
import { isShort, sourceName } from "./hosts.mjs";
import { rowsFor, trackFor } from "./score.mjs";

const EPS = 1e-6;
const SKIP_NEW_EVENTS = new Set([200]); // III 48: solo la cola natural ya producida.
const REATTACKS = {
  "I.intro": new Set([5]), "I.desarrollo": new Set([39, 41, 43]),
  "III.ausencia": new Set([51, 53, 55]),
  "V.retransition": new Set([41, 43, 45, 47])
};
const ROLE_OFFSET = { direction: 0, response: -8, countermelody: -8, doubler: -10, movement: -7, background: -14, bass: -10, transition: -4 };

function add(p, host, technique, pos, len, pitch, role, extra = {}) {
  if (!Number.isFinite(pos) || !Number.isFinite(len) || !(len > 0) || !Number.isFinite(pitch)) throw new Error(`Nota inválida ${host} ${pos}/${len}/${pitch}`);
  const track = trackFor(host, technique);
  const n = p.noteAt(track, pos, len, pitch, { technique, role, ...extra });
  n.track = track; n.host = host; n.technique = technique; n.role = role;
  n.nominalPos = extra.nominalPos ?? pos; n.nominalLen = extra.nominalLen ?? len;
  return n;
}

function permitted(row) {
  return !SKIP_NEW_EVENTS.has(row.bar);
}

function writePad(p, section, rows, spec) {
  let prev = null;
  const held = new Array(spec.voices).fill(null);
  for (const row of rows) {
    if (!active(spec.when, row.localBar) || !permitted(row)) continue;
    let pitches = voice(row.sym, spec.voices, spec.range[0], spec.range[1], prev, { center: spec.center, bassCovers: true });
    if (spec.host === "TBA AT") pitches = [bassNote(row.sym, spec.center, spec.range[0], spec.range[1])];
    // En BSN/TRB una tercera bajo MIDI 45 ensucia el pedal; usar el bajo del acorde en octava idónea.
    if (["BSN a2 AT", "TRB a2 AT"].includes(spec.host)) pitches = pitches.map((pitch) => pitch < 45
      ? bassNote(row.sym, spec.center + 12, spec.range[0], spec.range[1]) : pitch);
    pitches.forEach((pitch, i) => {
      const old = held[i], renew = REATTACKS[section.id]?.has(row.localBar);
      if (!renew && old && old.pitch === pitch && Math.abs(old.pos + old.len - row.pos) < 0.02) {
        old.len += row.len; old.nominalLen += row.len;
      } else {
        held[i] = add(p, spec.host, spec.tech, row.pos, row.len, pitch, "background", {
          voice: i, top: i === pitches.length - 1, acc: i === pitches.length - 1 ? 2 : 0,
          ...(renew ? { reattack: true, reattackReason: `${section.id} c.${row.localBar}` } : {})
        });
      }
    });
    prev = pitches;
  }
}

function writeBass(p, section, rows, spec) {
  let near = spec.near, last = null;
  for (const row of rows) {
    if (!active(spec.when, row.localBar) || !permitted(row)) { last = null; continue; }
    const pitch = bassNote(row.sym, near, spec.range[0], spec.range[1]);
    if (!Number.isFinite(pitch)) throw new Error(`Sin bajo ${row.sym} en ${spec.host}`);
    near = pitch;
    if (spec.rhythm === "long") {
      const renew = REATTACKS[section.id]?.has(row.localBar);
      if (!renew && last && last.pitch === pitch && Math.abs(last.pos + last.len - row.pos) < 0.02) { last.len += row.len; last.nominalLen += row.len; }
      else last = add(p, spec.host, spec.tech, row.pos, row.len, pitch, "bass", {
        acc: 2, ...(renew ? { reattack: true, reattackReason: `${section.id} c.${row.localBar}` } : {})
      });
      continue;
    }
    const count = spec.rhythm === "quarter" ? Math.max(1, Math.round(row.len)) : 2;
    for (let i = 0; i < count; i++) {
      const step = row.len / count;
      add(p, spec.host, spec.tech, row.pos + i * step, Math.min(step * 0.58, 0.62), pitch, "bass", { acc: i === 0 ? 3 : -2 });
    }
    last = null;
  }
}

function rhythm(row, kind, localBar) {
  const at = (fraction, len) => [{ at: row.pos + row.len * fraction, len: Math.min(len, row.len * (1 - fraction)) }];
  if (kind === "inner") return [{ at: row.pos, len: row.len, pick: localBar % 2 }];
  if (kind === "inner6") return row.len >= 2.5 ? [{ at: row.pos, len: 1.35, pick: 0 }, { at: row.pos + 1.5, len: 1.35, pick: 1 }] : [{ at: row.pos, len: row.len, pick: 0 }];
  if (kind === "attacks") return localBar === 46 ? [] : [{ at: row.pos, len: 0.45, pick: 0 }];
  const step = kind === "eighth" ? 0.5 : kind === "quarter" ? 1 : kind === "half" ? 2 : kind === "six8" ? 0.5 : kind === "two6" ? 1.5 : row.len;
  const out = [];
  for (let x = 0; x < row.len - EPS; x += step) {
    const len = kind === "two6" ? Math.min(0.95, row.len - x) : kind === "half" ? Math.min(1.25, row.len - x) : Math.min(step * 0.72, row.len - x);
    out.push({ at: row.pos + x, len, pick: Math.round(x / step) });
  }
  return out.length ? out : at(0, row.len);
}

function writeMovement(p, section, rows, spec) {
  for (const row of rows) {
    if (!active(spec.when, row.localBar) || !permitted(row)) continue;
    const pitches = voice(row.sym, 3, spec.range[0], spec.range[1], null, { center: spec.center, bassCovers: true });
    for (const event of rhythm(row, spec.rhythm, row.localBar)) {
      const pick = spec.pattern[event.pick % spec.pattern.length] % pitches.length;
      add(p, spec.host, spec.tech, event.at, event.len, pitches[pick], "movement", { acc: event.pick % Math.max(1, Math.round(row.len)) === 0 ? 3 : -1 });
    }
  }
}

function writeResponse(p, section, rows, spec) {
  let prev = null;
  for (const localBar of spec.bars) {
    const row = rows.find((r) => r.localBar === localBar && r.beat === 0);
    if (!row || !permitted(row)) continue;
    const pitches = voice(row.sym, 2, spec.range[0], spec.range[1], prev, { center: (spec.range[0] + spec.range[1]) / 2, bassCovers: true });
    prev = pitches;
    const meter = row.len;
    const shape = meter <= 3 && section.id.startsWith("III")
      ? [[1.5, 0.5], [2, 0.85]]
      : meter === 3
        ? [[1.5, 0.5], [2, 0.5], [2.5, 0.42]]
        : [[2, 0.5], [2.5, 0.5], [3, 0.82]];
    shape.forEach(([beat, len], i) => {
      const index = (i + spec.variant) % 2;
      add(p, spec.host, spec.tech, row.pos + beat, len, pitches[index], spec.host === "V1 PERF" ? "response" : "response", { line: true, start: i === 0, slur: i < shape.length - 1 });
    });
  }
}

function writeSpecialContinuity(p) {
  // III 49–52: D/A únicamente en VC/CB; F queda exclusivamente en la línea V1 AT.
  // Las antiguas resoluciones addInternal viven ahora en voice-leading.mjs con from→to.
  for (let local = 49; local <= 52; local++) {
    const bar = 152 + local;
    add(p, "VC AT", "Long", p.pos(bar, 0), 1.5, 50, "bass", { acc: -4 });
    add(p, "VC AT", "Long", p.pos(bar, 1.5), 1.5, 57, "bass", { acc: -5 });
  }
}

export function writeOrchestration(p, harmony, sections) {
  const present = new Set();
  for (const section of sections) {
    const spec = SECTIONS[section.id];
    if (!spec) throw new Error(`Sección sin realización: ${section.id}`);
    const rows = rowsFor(harmony, section, p.timeline);
    for (const pad of spec.pads) { writePad(p, section, rows, pad); present.add(`${section.id}:fondo`); }
    for (const bass of spec.bass) { writeBass(p, section, rows, bass); present.add(`${section.id}:bajo`); }
    for (const movement of spec.movement) { writeMovement(p, section, rows, movement); present.add(`${section.id}:movimiento`); }
    for (const response of spec.responses) { writeResponse(p, section, rows, response); present.add(`${section.id}:respuesta`); }
  }
  writeSpecialContinuity(p);
  return present;
}

const hash = (s) => [...s].reduce((a, c) => ((a * 33) ^ c.charCodeAt(0)) >>> 0, 5381);

export function shapeDynamics(p, harmony, sections) {
  const byTrack = new Map();
  for (const [track, d] of Object.entries(p.tracks)) {
    if (["GTR L", "SYN", "HARP N", "CEL", "CYM 1"].includes(track) || track.startsWith("TIMP")) continue;
    for (const n of d.notes.filter((n) => !n.ks)) {
      const bar = p.timeline.barOf(n.nominalPos ?? n.pos);
      const section = sections.find((s) => bar >= s.globalStart && bar <= s.globalEnd);
      if (!section) continue;
      const key = `${track}|${section.id}`;
      if (!byTrack.has(key)) byTrack.set(key, { track, section, roles: new Set() });
      byTrack.get(key).roles.add(n.role || "background");
    }
  }
  for (const { track, section, roles } of byTrack.values()) {
    const role = roles.has("direction") ? "direction" : roles.has("countermelody") ? "countermelody" : roles.has("response") ? "response" : roles.has("movement") ? "movement" : roles.has("bass") ? "bass" : "background";
    const offset = (ROLE_OFFSET[role] ?? -8) + (hash(`${track}/${section.id}`) % 5) - 2;
    const pts = [];
    for (const h of harmony.harmony.filter((x) => x.section === section.id)) {
      const value = Math.max(15, Math.min(112, 20 + h.tension * 8 + offset));
      pts.push([h.bar, 0, value]);
      pts.push([h.bar, p.timeline.barLen(h.bar) * 0.55, Math.max(15, Math.min(112, value + 2 + (hash(track) % 3)))]);
    }
    pts.push([section.globalEnd + 1, 0, Math.max(15, Math.min(112, 20 + section.tension.end * 8 + offset))]);
    p.dyn(track, pts);
  }
}

export function applyDocumentedShortLatency(p) {
  for (const [track, d] of Object.entries(p.tracks)) {
    const host = track.split("::")[0];
    if (!track.includes("::") || host === "TIMP") continue;
    for (const n of d.notes) {
      if (n.ks || !isShort(n.technique)) continue;
      n.nominalPos ??= n.pos; n.nominalLen ??= n.len;
      n.pos = Math.max(0, n.pos - p.timeline.ms2qn(10, n.pos));
    }
  }
}

export function protectStructuralSilences(p) {
  // Las compensaciones de latencia no pueden invadir el aire escrito del compás anterior.
  const written = [
    [48, 3.5, 49, 0], [128, 3.5, 129, 0], [200, 0, 201, 0],
    [18, 3.5, 19, 0], [141, 0, 141, 2], [186, 2.5, 187, 0],
    [296, 0, 297, 0], [299, 0, 301, 0],
    [358, 0, 358, 1], [360, 0, 360, 1], [362, 3, 363, 0], [366, 0, 366, 1],
    [367, 0, 368, 0], [382, 0, 383, 0], [382, 0, 382, 1], [385, 0, 386, 0],
    [57, 0, 61, 0], [317, 0, 319, 0], [321, 0, 327, 0], [229, 0, 233, 0],
    [136, 0, 137, 0], [292, 0, 293, 0], [354, 0, 355, 0], [378, 0, 379, 0]
  ];
  const boundaries = written.map(([a, b, c, d]) => ({ start: p.pos(a, b), end: p.pos(c, d) }));
  for (const d of Object.values(p.tracks)) for (const n of d.notes) {
    if (n.ks) continue;
    for (const { start, end } of boundaries) {
      if ((n.nominalPos ?? n.pos) >= end - EPS && n.pos >= start - EPS && n.pos < end) {
        const oldEnd = n.pos + n.len;
        n.pos = end; n.len = Math.max(0.04, oldEnd - end);
      }
    }
  }
}

export function finishPerformance(p) {
  // Ninguna zona 0–9 en TP: sería flutter, no vibrato.
  for (const c of p.tracks["FL SOLO TP"]?.cc || []) if (c.cc === 21) c.value = Math.max(12, Math.min(95, c.value));
  for (const d of Object.values(p.tracks)) {
    for (const c of d.cc) if (c.value !== undefined && !Number.isFinite(c.value)) throw new Error("CC no finito");
    for (const n of d.notes) {
      n.host ??= n.track?.split("::")[0];
      n.track ??= "";
    }
  }
}

export { add as addRealizationNote, sourceName };
