import { KEYSWITCHES, PROFILES, sourceName } from "./hosts.mjs";
import { samePitchOverlapErrors, duplicateResidualErrors } from "./dedup.mjs";

const overlap = (a, b) => Math.min(a.pos + a.len, b.pos + b.len) - Math.max(a.pos, b.pos);
const nominalOverlap = (a, b) => Math.min((a.nominalPos ?? a.pos) + (a.nominalLen ?? a.len), (b.nominalPos ?? b.pos) + (b.nominalLen ?? b.len)) - Math.max(a.nominalPos ?? a.pos, b.nominalPos ?? b.pos);

export function mergeAllTechniques(p) {
  const report = { decision: "Fuentes internas por técnica fusionadas en una única pista REAPER All techniques; no se generan pistas fuente.", hosts: {}, errors: [], warnings: [] };
  const hosts = [...Object.keys(PROFILES), "TIMP"];
  for (const host of hosts) {
    const names = Object.keys(p.tracks).filter((name) => name.startsWith(`${host}::`));
    if (!names.length) continue;
    const notes = names.flatMap((source) => p.tracks[source].notes.filter((n) => !n.ks).map((n) => ({ ...n, source, technique: n.technique || source.slice(source.indexOf("::") + 2) })));
    notes.sort((a, b) => a.pos - b.pos || a.pitch - b.pitch);
    const conflicts = [];
    for (let i = 0; i < notes.length; i++) for (let j = i + 1; j < notes.length; j++) {
      const a = notes[i], b = notes[j];
      if ((b.nominalPos ?? b.pos) >= (a.nominalPos ?? a.pos) + (a.nominalLen ?? a.len) - 0.02) break;
      if (a.technique !== b.technique && nominalOverlap(a, b) > 0.02) conflicts.push(`${a.technique} ${a.pitch} × ${b.technique} ${b.pitch} @${(b.nominalPos ?? b.pos).toFixed(3)}`);
    }
    if (conflicts.length) {
      report.errors.push(...conflicts.map((x) => `${host}: técnicas incompatibles solapadas ${x}`));
      continue;
    }
    const runs = [];
    for (const n of notes) {
      let run = runs[runs.length - 1];
      if (!run || run.technique !== n.technique) {
        run = { technique: n.technique, source: n.source, start: n.pos, notes: [] };
        runs.push(run);
      }
      run.start = Math.min(run.start, n.pos); run.notes.push(n);
    }
    const outputNotes = [], switches = [], trims = [];
    runs.forEach((run, index) => {
      const key = KEYSWITCHES[host]?.[run.technique];
      if (!Number.isInteger(key)) {
        report.errors.push(`${host}: sin keyswitch autorizado para ${run.technique}`);
        return;
      }
      const pos = Math.max(0, run.start - 0.05);
      const initialDownbeat = pos === 0 && run.start < 0.05;
      // El note-off de toda técnica anterior queda antes del cambio. Esto compensa las latencias A sin solape.
      for (const previous of runs.slice(0, index).flatMap((r) => r.notes)) {
        if (previous.technique !== run.technique && previous.pos + previous.len > pos) {
          if (previous.pos >= pos - 0.01) {
            report.errors.push(`${host}: no hay espacio para note-off antes de ${run.technique} @${run.start.toFixed(3)}`);
            continue;
          }
          const oldEnd = previous.pos + previous.len;
          previous.len = pos - previous.pos - 0.005;
          trims.push({ from: previous.technique, to: run.technique, at: +pos.toFixed(4), oldEnd: +oldEnd.toFixed(4) });
        }
      }
      const ks = { pos, len: 0.1, pitch: key, vel: 100, keep: true, ks: true, chan: 0, technique: "__keyswitch", switchesTo: run.technique };
      outputNotes.push(ks);
      switches.push({ pos, pitch: key, technique: run.technique, initialDownbeat });
      if (initialDownbeat) report.warnings.push(`${host}: keyswitch inicial en tiempo cero; imposible anticiparlo sin mover el downbeat escrito`);
      outputNotes.push(...run.notes);
    });
    const runAt = (pos) => {
      let found = runs[0];
      for (const run of runs) if (run.start <= pos + 1e-6) found = run; else break;
      return found;
    };
    const ccMap = new Map();
    for (const source of names) for (const c of p.tracks[source].cc) {
      const kind = c.pb !== undefined ? "pb" : `cc${c.cc}`;
      const key = `${kind}@${c.pos.toFixed(5)}`;
      const active = runAt(c.pos)?.source;
      const old = ccMap.get(key);
      if (!old || old.source !== active && source === active || old.source === active && source === active) ccMap.set(key, { ...c, source });
    }
    const cc = [...ccMap.values()].sort((a, b) => a.pos - b.pos || (a.cc ?? -1) - (b.cc ?? -1)).map(({ source, ...c }) => c);
    // Un pasaje corto muy breve puede quedar entre dos puntos del hairpin: ancla CC11 sin borrar el carril.
    if (host !== "TIMP") runs.forEach((run, i) => {
      if (!["Spiccato", "Pizzicato", "Staccato", "Marcato Attack", "Marcato"].includes(run.technique)) return;
      const end = runs[i + 1]?.start ?? Math.max(...run.notes.map((n) => n.pos + n.len));
      if (cc.some((c) => c.cc === 11 && c.pos >= run.start - 1e-6 && c.pos < end)) return;
      const sourceCC = p.tracks[run.source].cc.filter((c) => c.cc === 11).sort((a, b) => a.pos - b.pos);
      const before = sourceCC.filter((c) => c.pos <= run.start).pop();
      const value = before?.value ?? sourceCC[0]?.value ?? 102;
      cc.push({ pos: run.start, cc: 11, value });
    });
    cc.sort((a, b) => a.pos - b.pos || (a.cc ?? -1) - (b.cc ?? -1));
    outputNotes.sort((a, b) => a.pos - b.pos || (a.ks ? 0 : 1) - (b.ks ? 0 : 1) || a.pitch - b.pitch);
    p.tracks[host] = { notes: outputNotes, cc, dyn: [] };
    for (const name of names) delete p.tracks[name];
    report.hosts[host] = {
      sources: names, notes: notes.length, keyswitches: switches.length, switches,
      noteOffTrims: trims, techniques: [...new Set(runs.map((r) => r.technique))],
      cc: cc.length
    };
  }
  return report;
}

export function validateMergedTrack(host, d) {
  const errors = [];
  const notes = d.notes.filter((n) => !n.ks).sort((a, b) => a.pos - b.pos || a.pitch - b.pitch);
  const switches = d.notes.filter((n) => n.ks).sort((a, b) => a.pos - b.pos);
  for (let i = 0; i < switches.length; i++) {
    const ks = switches[i], affected = notes.find((n) => n.technique === ks.switchesTo && n.pos >= ks.pos - 1e-6);
    if (!affected) errors.push(`${host}: keyswitch sin nota ${ks.switchesTo}`);
    else if (ks.pos > 0 && Math.abs(affected.pos - ks.pos - 0.05) > 0.0002) errors.push(`${host}: lead de keyswitch incorrecto en ${ks.switchesTo}`);
    if (ks.len !== 0.1 || ks.vel !== 100) errors.push(`${host}: keyswitch debe durar 0.10 qn y velocity 100`);
    const next = switches[i + 1];
    if (next && next.pos < ks.pos + ks.len - 1e-6) errors.push(`${host}: keyswitches simultáneos`);
    for (const n of notes) if (n.technique !== ks.switchesTo && n.pos < ks.pos && n.pos + n.len > ks.pos + 1e-6) errors.push(`${host}: note-off tardío antes de ${ks.switchesTo}`);
  }
  for (let i = 0; i < notes.length; i++) for (let j = i + 1; j < notes.length; j++) {
    if (notes[j].pos >= notes[i].pos + notes[i].len) break;
    if (notes[i].technique !== notes[j].technique && overlap(notes[i], notes[j]) > 0.005) errors.push(`${host}: técnicas aún simultáneas ${notes[i].technique}/${notes[j].technique}`);
  }
  return [...errors, ...samePitchOverlapErrors(host, d), ...duplicateResidualErrors(host, d)];
}
