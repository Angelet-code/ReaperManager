import { SHORT_TECHNIQUES } from "./hosts.mjs";

const OFFSET = { I: 0, II: 56, III: 152, IV: 216, V: 306 };
const A = (id, host, movement, start, end, cuts) => ({ id, host, movement, start, end, cuts });
export const AIR_PLAN = [
  A("CL-I-49-56", "CL a2 AT", "I", 49, 56, [50, 52, 54]),
  A("CL-II-09-20", "CL a2 AT", "II", 9, 20, [12, 16]),
  A("CL-II-25-40", "CL a2 AT", "II", 25, 40, [28, 32, 35, 38]),
  A("CL-II-69-88", "CL a2 AT", "II", 69, 88, [72, 76, 80, 84]),
  A("CL-IV-53-82", "CL a2 AT", "IV", 53, 82, [56, 60, 64, 68, 72, 76, 80]),
  A("CL-V-01-25", "CL a2 AT", "V", 1, 25, [3, 6, 9, 12, 15, 18, 21, 24]),
  A("CL-V-47-56", "CL a2 AT", "V", 47, 56, [48, 51, 54]),
  A("CL-V-73-80", "CL a2 AT", "V", 73, 80, [75, 78]),
  A("HN-I-17-24", "HN a6 AT", "I", 17, 24, [18, 20, 22]),
  A("HN-I-29-36", "HN a6 AT", "I", 29, 36, [30, 32, 34]),
  A("HN-I-48-56", "HN a6 AT", "I", 48, 56, [48, 50, 52, 54]),
  A("HN-II-53-80", "HN a6 AT", "II", 53, 80, [56, 60, 64, 68, 72, 76, 79]),
  A("HN-IV-17-52", "HN a6 AT", "IV", 17, 52, [20, 24, 28, 32, 36, 40, 44, 48, 51])
];
export const AIR_CUT_COUNT = AIR_PLAN.reduce((s, p) => s + p.cuts.length, 0);

const posOf = (n) => n.nominalPos ?? n.pos;
const lenOf = (n) => n.nominalLen ?? n.len;
const active = (n, pos) => posOf(n) <= pos + 1e-6 && posOf(n) + lenOf(n) > pos + 1e-6;

export function applyAirCuts(p) {
  const cuts = [];
  for (const phrase of AIR_PLAN) for (const localBar of phrase.cuts) {
    const bar = OFFSET[phrase.movement] + localBar, barLen = p.timeline.barLen(bar), barStart = p.pos(bar, 0), barEnd = p.pos(bar + 1, 0);
    let start = barEnd - 0.5;
    const hostTracks = Object.keys(p.tracks).filter((name) => name.startsWith(`${phrase.host}::`));
    const directedInside = hostTracks.some((track) => p.tracks[track].notes.some((n) => !n.ks && n.directed && posOf(n) >= start && posOf(n) < barEnd));
    if (directedInside) start = Math.max(barStart, start - 0.5);
    const end = start + 0.5, id = `${phrase.id}/${localBar}`;
    for (const track of hostTracks) {
      const d = p.tracks[track];
      for (const n of d.notes) {
        if (n.ks || SHORT_TECHNIQUES.has(n.technique)) continue;
        if (posOf(n) >= end - 1e-6 || posOf(n) + lenOf(n) <= start + 1e-6) continue;
        const length = start - posOf(n);
        if (length <= 0.04) throw new Error(`${id}: no hay espacio para aire en ${track}`);
        n.len = length; n.nominalLen = length; n.slur = false; n.breath = true; n.airCut = id;
      }
    }
    cuts.push({ id, phrase: phrase.id, host: phrase.host, movement: phrase.movement, localBar, bar, nominalStart: start, nominalEnd: end, shifted: start < barEnd - 0.5 - 1e-6 });
  }
  return { phrases: AIR_PLAN.length, cuts, cutCount: cuts.length };
}

export function validateAir(p, report) {
  const errors = [], cuts = [];
  const all = Object.values(p.tracks).flatMap((d) => d.notes.filter((n) => !n.ks));
  for (const cut of report.cuts) {
    const hostNotes = all.filter((n) => n.host === cut.host);
    const intrusions = hostNotes.filter((n) => posOf(n) < cut.nominalEnd - 0.0001 && n.pos < cut.nominalEnd - 0.0001 && n.pos + n.len > cut.nominalStart + 0.0001);
    const next = hostNotes.filter((n) => posOf(n) >= cut.nominalEnd - 0.0001).sort((a, b) => a.pos - b.pos)[0];
    const nextStart = next?.pos ?? null;
    const previousEnd = Math.max(0, ...hostNotes.filter((n) => posOf(n) < cut.nominalEnd - 0.0001 && (nextStart === null || n.pos + n.len <= nextStart + 0.0001)).map((n) => n.pos + n.len));
    const effectiveGap = next ? next.pos - previousEnd : null;
    const others = all.filter((n) => n.host !== cut.host && active(n, cut.nominalStart + 0.25));
    const backgroundCovered = others.some((n) => n.role === "background");
    const harmonyCovered = others.some((n) => ["background", "movement"].includes(n.role));
    const bassCovered = others.some((n) => n.role === "bass");
    const pass = intrusions.length === 0 && effectiveGap !== null && effectiveGap + 1e-6 >= 0.15 && harmonyCovered && bassCovered;
    const row = { ...cut, previousEnd, nextStart, effectiveGap, intrusions: intrusions.map((n) => `${n.technique}:${n.pitch}@${n.pos}`), backgroundCovered, harmonyCovered, bassCovered, pass };
    cuts.push(row);
    if (!pass) errors.push(`${cut.id}: intrusions=${intrusions.length}, gap=${effectiveGap}, armonía=${harmonyCovered}, bajo=${bassCovered}`);
  }
  const phrases = AIR_PLAN.map((phrase) => {
    const start = p.pos(OFFSET[phrase.movement] + phrase.start, 0), end = p.pos(OFFSET[phrase.movement] + phrase.end + 1, 0);
    const notes = all.filter((n) => n.host === phrase.host && posOf(n) >= start - 1e-6 && posOf(n) < end - 1e-6);
    const actualStart = notes.length ? Math.min(...notes.map((n) => n.pos)) : null;
    const actualEnd = notes.length ? Math.max(...notes.map((n) => n.pos + n.len)) : null;
    const ownCuts = cuts.filter((c) => c.phrase === phrase.id);
    return {
      id: phrase.id, host: phrase.host, family: phrase.host.startsWith("CL") ? "woodwinds" : "brass",
      nominalStart: start, nominalEnd: end, actualStart, actualEnd,
      actualStartFormatted: actualStart === null ? null : p.timeline.fmtPos(actualStart),
      actualEndFormatted: actualEnd === null ? null : p.timeline.fmtPos(actualEnd),
      durationSeconds: actualStart === null ? 0 : p.timeline.secOf(actualEnd) - p.timeline.secOf(actualStart),
      noteCount: notes.length, cuts: ownCuts.length, pass: ownCuts.length === phrase.cuts.length && ownCuts.every((c) => c.pass)
    };
  });
  return { cuts, phrases, errors, pass: errors.length === 0 && phrases.every((p) => p.pass) };
}
