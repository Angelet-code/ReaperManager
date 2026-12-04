import { parseChord } from "../../../src/music/index.js";
import { CRITICAL, EXTRA_TRANSITIONS, INTERNAL_TRANSITIONS, ENSURE_NOTES } from "./voice-leading-data.mjs";
import { trackFor } from "./score.mjs";

const EPS = 1e-6;
const posOf = (n) => n.nominalPos ?? n.pos;
const lenOf = (n) => n.nominalLen ?? n.len;
const active = (n, pos) => posOf(n) <= pos + EPS && posOf(n) + lenOf(n) > pos + EPS;
const chan = (n) => n.chan ?? 0;

function addDirected(p, track, pos, len, pitch, original = null) {
  const host = track.split("::")[0], technique = track.includes("::") ? track.slice(track.indexOf("::") + 2) : original?.technique;
  const n = p.noteAt(track, pos, len, pitch, {
    technique, role: original?.role ?? "transition", chan: original?.chan,
    keep: original?.keep, line: false, directed: true
  });
  n.track = track; n.host = host; n.technique = technique; n.role = original?.role ?? "transition";
  n.nominalPos = pos; n.nominalLen = len; n._nominalOrder = original?._nominalOrder ?? 0;
  return n;
}

function defaultLength(d, pos, requested, timeline) {
  const bar = timeline.barOf(pos), beat = pos - timeline.pos(bar, 0);
  let len = requested ?? timeline.barLen(bar) - beat;
  const next = d.notes.map(posOf).filter((p) => p > pos + EPS).sort((a, b) => a - b)[0];
  if (next !== undefined) len = Math.min(len, next - pos);
  return Math.max(0.05, len);
}

function chooseTrack(p, host, pos, pitch) {
  const names = Object.keys(p.tracks).filter((name) => name === host || name.startsWith(`${host}::`));
  const candidates = names.map((name) => ({ name, notes: p.tracks[name].notes.filter((n) => !n.ks && active(n, pos)) }))
    .filter((x) => x.notes.length);
  if (!candidates.length) return null;
  candidates.sort((a, b) => {
    const aOnset = a.notes.some((n) => Math.abs(posOf(n) - pos) < EPS) ? 0 : 1;
    const bOnset = b.notes.some((n) => Math.abs(posOf(n) - pos) < EPS) ? 0 : 1;
    return aOnset - bOnset || Math.min(...a.notes.map((n) => Math.abs(n.pitch - pitch))) - Math.min(...b.notes.map((n) => Math.abs(n.pitch - pitch))) || a.name.localeCompare(b.name);
  });
  return candidates[0].name;
}

function cutAt(n, pos) {
  const length = pos - posOf(n);
  if (length <= EPS) return false;
  n.len = length; n.nominalLen = length; n.breath = false; n.slur = false;
  return true;
}

function forceVoice(p, track, pos, pitch, requestedLen = null, allowOrigin = false, forceOnset = false) {
  const d = p.tracks[track], sounding = d.notes.filter((n) => !n.ks && active(n, pos));
  const existing = sounding.find((n) => n.pitch === pitch);
  if (existing) {
    existing.directed = true;
    if (forceOnset && posOf(existing) < pos - EPS && !existing.origin) {
      cutAt(existing, pos);
      return addDirected(p, track, pos, defaultLength(d, pos, requestedLen, p.timeline), pitch, existing);
    }
    return existing;
  }
  const available = sounding.filter((n) => !n.voiceProtected);
  const original = available.sort((a, b) => Number(!!a.directed) - Number(!!b.directed) || Math.abs(a.pitch - pitch) - Math.abs(b.pitch - pitch))[0] ?? null;
  if (original?.origin && !allowOrigin) throw new Error(`Conducción no puede reescribir melodía ${original.origin.phrase} en ${track}`);
  const len = defaultLength(d, pos, requestedLen, p.timeline);
  if (original && Math.abs(posOf(original) - pos) < EPS) {
    original.pitch = pitch; original.nominalLen = len; original.len = len;
    original.directed = true;
    return original;
  }
  if (original) cutAt(original, pos);
  return addDirected(p, track, pos, len, pitch, original);
}

function overrideVoicing(p, host, pos, pitches, requestedLen = null, technique = null) {
  const track = technique ? trackFor(host, technique) : chooseTrack(p, host, pos, pitches[0]);
  if (!track) throw new Error(`Sin voz activa para override ${host}@${pos}`);
  const d = p.tracks[track];
  const sounding = d.notes.filter((n) => !n.ks && active(n, pos));
  if (sounding.some((n) => n.origin)) throw new Error(`Override sobre melodía escrita en ${host}@${pos}`);
  const len = defaultLength(d, pos, requestedLen, p.timeline);
  for (const n of sounding) {
    if (posOf(n) < pos - EPS) cutAt(n, pos);
  }
  d.notes = d.notes.filter((n) => n.ks || !active(n, pos) || posOf(n) < pos - EPS);
  pitches.forEach((pitch) => addDirected(p, track, pos, len, pitch, sounding[0] ?? null));
  return track;
}

function operation(entry, spec, fromTrack, toTrack, extra = {}) {
  return { entry, host: spec.host, fromTrack, toTrack, fromBar: spec.fromBar, toBar: spec.toBar,
    fromBeat: spec.fromBeat ?? 0, toBeat: spec.toBeat ?? 0, from: spec.from, to: spec.to,
    readOnly: !!spec.readOnly, allowNonChord: !!spec.allowNonChord, ...extra };
}

function applyTransition(p, spec) {
  const fromPos = p.pos(spec.fromBar, spec.fromBeat ?? 0), toPos = p.pos(spec.toBar, spec.toBeat ?? 0);
  let host = spec.host;
  let fromTrack = chooseTrack(p, host, fromPos, spec.from);
  let toTrack = chooseTrack(p, host, toPos, spec.to) || fromTrack;
  if (spec.readOnly) {
    if (!fromTrack || !toTrack) throw new Error(`Resolución escrita no encontrada ${spec.host} ${spec.fromBar}→${spec.toBar}`);
    return operation(spec.entry, spec, fromTrack, toTrack);
  }
  if (!fromTrack || !toTrack) {
    for (const candidate of ["V2 AT", "VA AT", "CL a2 AT", "HN a6 AT", "BSN a2 AT"].filter((h) => h !== spec.host)) {
      const f = chooseTrack(p, candidate, fromPos, spec.from), t = chooseTrack(p, candidate, toPos, spec.to) || f;
      if (f && t) { host = candidate; fromTrack = f; toTrack = t; break; }
    }
  }
  if (!fromTrack || !toTrack) throw new Error(`Sin pista para transición ${spec.host} ${spec.fromBar}→${spec.toBar}`);
  const effective = { ...spec, host };
  const forced = forceVoice(p, fromTrack, fromPos, spec.from, null);
  // Solo la voz seleccionada se corta; otras notas de igual altura pueden ser un common tone independiente.
  if (active(forced, toPos)) cutAt(forced, toPos);
  forced.directed = true; forced.voiceProtected = true;
  const target = forceVoice(p, toTrack, toPos, spec.to, spec.len ?? null, false, spec.from !== spec.to);
  target.directed = true; target.voiceProtected = true;
  return operation(spec.entry, effective, fromTrack, toTrack, { sourceStart: posOf(forced) });
}

export function applyVoiceLeading(p) {
  const operations = [], critical = [];
  for (const spec of EXTRA_TRANSITIONS) operations.push(applyTransition(p, spec));
  for (const spec of INTERNAL_TRANSITIONS) {
    const op = applyTransition(p, spec); op.internal = true;
    const fromPos = p.pos(op.fromBar, op.fromBeat), toPos = p.pos(op.toBar, op.toBeat);
    const sources = p.tracks[op.host]?.notes.filter((n) => !n.ks && n.pitch === op.from && active(n, fromPos)) || [];
    const target = p.tracks[op.host]?.notes.find((n) => !n.ks && n.pitch === op.to && Math.abs(posOf(n) - toPos) < 0.0002);
    for (const n of sources) { n.voiceProtected = true; n.directed = true; }
    if (target) { target.role = "transition"; target.voiceProtected = true; target.directed = true; }
    operations.push(op);
  }
  for (const spec of CRITICAL) {
    const fromPos = p.pos(spec.fromBar, spec.fromBeat), toPos = p.pos(spec.toBar, spec.toBeat);
    const fromTrack = overrideVoicing(p, spec.host, fromPos, spec.fromNotes, null, spec.technique);
    const toTrack = fromPos === toPos ? fromTrack : overrideVoicing(p, spec.host, toPos, spec.toNotes, null, spec.technique);
    critical.push({ ...spec, fromPos, toPos, fromTrack, toTrack });
    for (const [from, to] of spec.maps) operations.push(operation(spec.entry, {
      host: spec.host, fromBar: spec.fromBar, toBar: spec.toBar, fromBeat: spec.fromBeat, toBeat: spec.toBeat,
      from, to, readOnly: false
    }, fromTrack, toTrack, { critical: true }));
  }
  for (const spec of ENSURE_NOTES) {
    const pos = p.pos(spec.fromBar, spec.fromBeat), track = chooseTrack(p, spec.host, pos, spec.to);
    if (!track) throw new Error(`Sin voz para confirmar ${spec.host}@${pos}`);
    forceVoice(p, track, pos, spec.to, spec.len);
    operations.push(operation(spec.entry, spec, track, track, { ensure: true }));
  }
  return { operations, critical };
}

function activePitch(p, host, pos, pitch, requireOnset = false) {
  const d = p.tracks[host];
  if (!d) return false;
  return d.notes.some((n) => !n.ks && n.pitch === pitch && active(n, pos) && (!requireOnset || Math.abs(posOf(n) - pos) < 0.0002));
}

function exactActivePitches(p, host, pos) {
  return [...new Set((p.tracks[host]?.notes || []).filter((n) => !n.ks && active(n, pos)).map((n) => n.pitch))].sort((a, b) => a - b);
}

const BASS_LINKS = [
  [3, 23, 24, 9, 2], [9, 95, 96, 9, 2], [14, 152, 153, 9, 2], [16, 172, 173, 9, 2],
  [17, 180, 181, 2, 7], [21, 216, 217, 9, 2], [25, 264, 265, 2, 7], [27, 297, 298, 9, 2, 1.5, 0],
  [31, 334, 335, 2, 7], [33, 368, 369, 9, 2], [35, 380, 381, 9, 2], [35, 385, 386, 9, 2],
  [6, 56, 57, 9, 2], [28, 306, 307, 9, 2]
];

export function validateVoiceLeading(p, harmony, report) {
  const errors = [], operations = [];
  for (const op of report.operations) {
    const fromPos = p.pos(op.fromBar, op.fromBeat), toPos = p.pos(op.toBar, op.toBeat);
    const opErrors = [];
    const fromOk = activePitch(p, op.host, fromPos, op.from);
    const toOk = activePitch(p, op.host, toPos, op.to, op.from !== op.to && !op.ensure);
    if (!fromOk) opErrors.push(`origen ${op.from} ausente`);
    if (!toOk) opErrors.push(`destino ${op.to} ausente o sin ataque`);
    if (!op.internal && !op.readOnly && !op.allowNonChord) {
      const h = harmony.harmony[op.toBar - 1], syms = Array.isArray(h.sym) ? h.sym : [h.sym];
      const sym = syms[syms.length > 1 && op.toBeat >= p.timeline.barLen(op.toBar) / 2 - EPS ? 1 : 0];
      const chord = parseChord(sym), pc = ((op.to % 12) + 12) % 12;
      if (!chord.pcs.includes(pc) && pc !== chord.bass) opErrors.push(`destino ${op.to} no pertenece a ${sym}`);
    }
    if (!op.ensure && op.from !== op.to) {
      const d = p.tracks[op.host];
      const candidates = d?.notes.filter((n) => !n.ks && n.pitch === op.from
        && (op.sourceStart === undefined || Math.abs(posOf(n) - op.sourceStart) < 0.0002)) || [];
      const lingering = candidates.some((n) => posOf(n) < toPos - EPS && posOf(n) + lenOf(n) > toPos + 0.0002);
      if (lingering) opErrors.push(`origen ${op.from} persiste sobre el destino`);
    }
    operations.push({ ...op, fromPos, toPos, pass: opErrors.length === 0, errors: opErrors });
    errors.push(...opErrors.map((e) => `VL${String(op.entry).padStart(2, "0")} ${op.host} ${op.fromBar}→${op.toBar}: ${e}`));
  }
  const criticalErrors = [];
  for (const c of report.critical) {
    const fromActual = exactActivePitches(p, c.host, c.fromPos), toActual = exactActivePitches(p, c.host, c.toPos);
    const fromExpected = [...new Set(c.fromNotes)].sort((a, b) => a - b), toExpected = [...new Set(c.toNotes)].sort((a, b) => a - b);
    if (JSON.stringify(fromActual) !== JSON.stringify(fromExpected)) criticalErrors.push(`${c.host}@${c.fromBar}: ${fromActual} ≠ ${fromExpected}`);
    if (JSON.stringify(toActual) !== JSON.stringify(toExpected)) criticalErrors.push(`${c.host}@${c.toBar}: ${toActual} ≠ ${toExpected}`);
  }
  errors.push(...criticalErrors.map((e) => `voicing crítico: ${e}`));
  const bass = [];
  for (const [entry, fromBar, toBar, fromPc, toPc, fromBeat = 0, toBeat = 0] of BASS_LINKS) {
    const fromPos = p.pos(fromBar, fromBeat), toPos = p.pos(toBar, toBeat);
    const bassNotes = Object.values(p.tracks).flatMap((d) => d.notes.filter((n) => !n.ks && n.role === "bass"));
    const fromOk = bassNotes.some((n) => n.pitch % 12 === fromPc && active(n, fromPos));
    const toOk = bassNotes.some((n) => n.pitch % 12 === toPc && active(n, toPos));
    const row = { entry, fromBar, toBar, fromBeat, toBeat, fromPc, toPc, pass: fromOk && toOk };
    bass.push(row); if (!row.pass) errors.push(`bajo VL${entry} ${fromBar}→${toBar}: ${fromOk}/${toOk}`);
  }
  const entries = harmony.voiceLeading.map((source, i) => {
    const index = i + 1, ops = operations.filter((op) => op.entry === index), bassOps = bass.filter((b) => b.entry === index);
    return {
      index, movement: source.movement, globalBars: source.globalBars, type: source.type,
      applicability: "aplicable: transiciones from→to y/o bajo verificados por voz",
      operationCount: ops.length, bassCount: bassOps.length,
      pass: ops.length + bassOps.length > 0 && [...ops, ...bassOps].every((op) => op.pass),
      operations: ops.map((op) => ({ host: op.host, from: op.from, to: op.to, fromBar: op.fromBar, toBar: op.toBar, pass: op.pass, errors: op.errors })),
      note: "La validación se limita a las conducciones explícitas enumeradas en operations; las observaciones de forma y melodía conservan además los invariantes globales de placements, armonía y silencios."
    };
  });
  const coverage = entries.every((e) => e.pass);
  return { operations, entries, bass, criticalErrors, errors, coverage, directedCount: operations.length };
}
