import { PROFILES, SHORT_TECHNIQUES } from "./hosts.mjs";

export const ROLE_PRIORITY = {
  direction: 100, transition: 96, countermelody: 90, doubler: 88,
  bass: 80, background: 70, movement: 60, response: 40, support: 30
};
const priority = (n) => ROLE_PRIORITY[n.role] ?? 50;
const nominalPos = (n) => n.nominalPos ?? n.pos;
const channel = (n) => n.chan ?? 0;
const keyOf = (n) => `${channel(n)}|${n.pitch}|${nominalPos(n).toFixed(6)}`;

// Antes de perform: el host/técnica ya están representados por la fuente interna. Los eventos exactamente
// coincidentes no llegan a humanizarse por separado. No se aplica a GTR, TIMP ni a Performance/TP.
export function deduplicateNominal(p) {
  const report = { removed: [], byTrack: {}, cases: 0 };
  for (const [track, d] of Object.entries(p.tracks)) {
    const host = track.split("::")[0];
    if (!PROFILES[host] || host === "TIMP") continue;
    const groups = new Map();
    d.notes.filter((n) => !n.ks).forEach((n, order) => {
      n._nominalOrder ??= order;
      const key = keyOf(n);
      (groups.get(key) ?? groups.set(key, []).get(key)).push(n);
    });
    const remove = new Set();
    for (const group of groups.values()) {
      if (group.length < 2) continue;
      group.sort((a, b) => priority(b) - priority(a) || (b.nominalLen ?? b.len) - (a.nominalLen ?? a.len) || a._nominalOrder - b._nominalOrder);
      const keep = group[0];
      for (const n of group.slice(1)) {
        remove.add(n);
        report.removed.push({ track, host, technique: n.technique, chan: channel(n), pitch: n.pitch, nominalPos: nominalPos(n), keptRole: keep.role, removedRole: n.role, keptLength: keep.nominalLen ?? keep.len, removedLength: n.nominalLen ?? n.len });
        report.byTrack[track] = (report.byTrack[track] ?? 0) + 1;
      }
    }
    if (remove.size) d.notes = d.notes.filter((n) => !remove.has(n));
    report.cases += remove.size;
  }
  return report;
}

// Después de perform y antes de p.check(): separa reataques de igual altura sin crear la residual de 0,04 qn
// del fixer general. Los legatos de Performance/TP son entre alturas distintas y no se modifican aquí.
export function repairPerformedSamePitch(p) {
  const report = { trimmed: [], removed: [] };
  for (const [track, d] of Object.entries(p.tracks)) {
    const host = track.split("::")[0];
    if (!PROFILES[host]) continue;
    const groups = new Map();
    for (const n of d.notes.filter((n) => !n.ks)) {
      const key = `${channel(n)}|${n.pitch}`;
      (groups.get(key) ?? groups.set(key, []).get(key)).push(n);
    }
    for (const notes of groups.values()) {
      notes.sort((a, b) => a.pos - b.pos || priority(b) - priority(a));
      for (let i = 0; i < notes.length - 1; i++) {
        const a = notes[i], b = notes[i + 1];
        if (Math.abs(a.pos - b.pos) < 0.0001) {
          // Si la humanización reunió dos onsets, sobrevive una sola nota según la misma prioridad nominal.
          const loser = priority(a) >= priority(b) ? b : a;
          report.removed.push({ track, pitch: a.pitch, pos: a.pos, role: loser.role });
          loser._removeSamePitch = true;
          continue;
        }
        const end = a.pos + a.len;
        if (end <= b.pos + 0.0001) continue;
        const length = b.pos - a.pos - 0.005;
        if (length <= 0.005 || Math.abs(length - 0.04) < 1e-6) {
          // No fabricar una residual: se retira el ataque menos importante si no hay espacio real.
          const loser = priority(a) >= priority(b) ? a : b;
          loser._removeSamePitch = true;
          report.removed.push({ track, pitch: a.pitch, pos: loser.pos, role: loser.role, reason: "sin espacio para note-off" });
        } else {
          a.len = length;
          report.trimmed.push({ track, pitch: a.pitch, from: a.pos, to: b.pos, len: length });
        }
      }
      d.notes = d.notes.filter((n) => !n._removeSamePitch);
    }
  }
  return report;
}

export function samePitchOverlapErrors(host, d) {
  const errors = [];
  const notes = d.notes.filter((n) => !n.ks).sort((a, b) => a.pos - b.pos || a.pitch - b.pitch);
  for (let i = 0; i < notes.length; i++) for (let j = i + 1; j < notes.length; j++) {
    const a = notes[i], b = notes[j];
    if (b.pos >= a.pos + a.len - 0.0001) break;
    const overlap = Math.min(a.pos + a.len, b.pos + b.len) - Math.max(a.pos, b.pos);
    if (a.pitch === b.pitch && channel(a) === channel(b) && overlap > 0.0001) {
      errors.push(`${host}: igual altura/canal ${a.pitch} ch${channel(a)} solapan ${overlap.toFixed(4)} qn @${b.pos.toFixed(4)}`);
    }
  }
  return errors;
}

export function duplicateResidualErrors(host, d) {
  return d.notes.filter((n) => !n.ks && Math.abs(n.len - 0.04) < 1e-6)
    .map((n) => `${host}: residual prohibida 0,04 qn ${n.pitch} @${n.pos.toFixed(4)}`);
}

export function nominalDuplicateErrors(host, d) {
  const seen = new Map(), errors = [];
  for (const n of d.notes.filter((n) => !n.ks)) {
    const key = keyOf(n);
    if (seen.has(key)) errors.push(`${host}: duplicado nominal ${key}`);
    seen.set(key, n);
  }
  return errors;
}

export function shortOverlapErrors(host, d) {
  const errors = [];
  const notes = d.notes.filter((n) => !n.ks && SHORT_TECHNIQUES.has(n.technique)).sort((a, b) => a.pos - b.pos || a.pitch - b.pitch);
  for (let i = 0; i < notes.length; i++) for (let j = i + 1; j < notes.length; j++) {
    const a = notes[i], b = notes[j];
    if (b.pos >= a.pos + a.len - 0.0001) break;
    if (a.pitch === b.pitch && channel(a) === channel(b)) errors.push(`${host}: solape corto ${a.pitch} @${b.pos.toFixed(4)}`);
  }
  return errors;
}
