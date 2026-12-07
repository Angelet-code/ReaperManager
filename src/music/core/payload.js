// Check of the final replace_midi payload: what REAPER will actually receive, after trackItems and whatever
// a generator did to the items afterwards. checkNotes() runs on the performed notes, before they are split
// into items; nothing downstream (the bridge's Lua inserts what it gets) looks at them again, so this is
// the last place where an impossible note can be caught.
import { createTimeline } from "./timeline.js";

const ROUND = 0.00011; // beat and len are written with 4 decimals
const OVERLAP = 0.0002; // two rounded values per note: rounding alone can reach 0.00015
const SAME_PULSE = 0.001; // one tick at 960 PPQ ≈ 0.00104 qn
const MAX_SHIFT = 0.3; // what trackItems reserves for attacks that start before a section bound

const isNum = (v) => typeof v === "number" && Number.isFinite(v);
const chanOf = (n) => n.chan ?? 0;
const r4 = (v) => +v.toFixed(4);

// Timeline of a build_beat spec ({ tempo, timesig, tempo_changes }), to place items read from disk.
export function timelineFromBuild(build, lastBar = 1) {
  const [num, den] = build.timesig || [4, 4];
  const changes = [{ bar: 1, bpm: build.tempo, num, den },
    ...(build.tempo_changes || []).map((c) => ({ bar: c.bar, bpm: c.bpm, ...(c.timesig ? { num: c.timesig[0], den: c.timesig[1] } : {}) }))];
  return createTimeline(changes, Math.max(lastBar, ...changes.map((c) => c.bar)));
}

/**
 * midi: { "<track>": [{ bar, bars, name, notes: [{ pitch, beat, len, vel?, chan? }], cc: [...] }] }.
 * o: {
 *   timeline | build   to place the items (item length, overlaps across items, comparison with the source);
 *   source             the performed notes the payload was made from: { "<track>": { notes: [{ pos, len, pitch, vel?, chan?, ks? }] } };
 *   keyswitches        { "<track>": [pitches] } or (track, note) => boolean, for payloads without a source;
 *   maxShift           how far (qn) a note may have been moved and still count as the same note (default 0.3)
 * }
 * Returns { errors, warnings, skipped, counts }. Errors and warnings are objects with code, track, bar (of the
 * item), pitch, beat (inside the item), at (absolute position, with a timeline) and message.
 *
 * Errors: non-finite · pitch · velocity · channel · beat-negative · length · outside-item · past-end ·
 *   overlap · count · missing · extra · keyswitch · cc · item.
 * Warnings: moved (a note that starts later than written because it was clamped to the start of its item).
 */
export function checkPayload(midi, o = {}) {
  const errors = [], warnings = [], skipped = [];
  const counts = { tracks: 0, items: 0, notes: 0, cc: 0 };
  const maxShift = o.maxShift ?? MAX_SHIFT;
  const lastBar = Math.max(1, ...Object.values(midi).flatMap((items) => (Array.isArray(items) ? items : []).map((it) => (isNum(it?.bar) && isNum(it?.bars) ? it.bar + it.bars : 1))));
  let timeline = o.timeline;
  if (!timeline && o.build?.tempo) timeline = timelineFromBuild(o.build, lastBar);
  if (!timeline) skipped.push("no timeline or build spec: item length, overlaps across items and the comparison of positions with the source were not checked");
  const isKs = typeof o.keyswitches === "function" ? o.keyswitches
    : o.keyswitches ? (t, n) => (o.keyswitches[t] || []).includes(n.pitch) : null;
  if (!o.source && !isKs) skipped.push("no source notes or keyswitch map: keyswitch placement was not checked");
  if (!o.source) skipped.push("no source notes: note count and positions were not compared with the performance");

  const where = (e) => `${e.track} item c.${e.bar}${e.pitch !== undefined ? ` pitch ${e.pitch}` : ""}${e.beat !== undefined ? ` beat ${e.beat}` : ""}${e.at ? ` (${e.at})` : ""}`;
  const add = (list, e, text) => list.push({ ...e, message: `${where(e)}: ${text}` });

  for (const [track, items] of Object.entries(midi)) {
    counts.tracks++;
    if (!Array.isArray(items)) { errors.push({ code: "item", track, message: `${track}: the track's items are not a list` }); continue; }
    const placed = []; // notes that can be placed: { item, n, start, end, valid }
    for (const item of items) {
      counts.items++;
      const base = { track, bar: item?.bar };
      if (!item || !Number.isInteger(item.bar) || item.bar < 1 || !Number.isInteger(item.bars) || item.bars < 1 || !Array.isArray(item.notes)) {
        errors.push({ code: "item", ...base, message: `${track} item c.${item?.bar}: bar ${item?.bar}, bars ${item?.bars}${Array.isArray(item?.notes) ? "" : ", no note list"} is not a valid item` });
        continue;
      }
      let p0 = 0, itemLen = null;
      if (timeline) {
        try { p0 = timeline.pos(item.bar, 0); itemLen = timeline.pos(item.bar + item.bars, 0) - p0; }
        catch (err) { errors.push({ code: "item", ...base, message: `${track} item c.${item.bar}: ${err.message}` }); continue; }
      }
      for (const n of item.notes) {
        counts.notes++;
        const e = { ...base, pitch: n.pitch, beat: n.beat };
        if (isNum(n.beat) && timeline) e.at = timeline.fmtPos(p0 + n.beat);
        const bad = ["pitch", "beat", "len"].filter((k) => !isNum(n[k])).concat(["vel", "chan"].filter((k) => n[k] !== undefined && !isNum(n[k])));
        if (bad.length) { add(errors, { code: "non-finite", ...e }, `${bad.map((k) => `${k} ${JSON.stringify(n[k]) ?? "undefined"}`).join(", ")} is not a finite number`); continue; }
        let valid = true;
        if (!Number.isInteger(n.pitch) || n.pitch < 0 || n.pitch > 127) { add(errors, { code: "pitch", ...e }, "pitch is not an integer in 0–127"); valid = false; }
        if (n.vel !== undefined && (!Number.isInteger(n.vel) || n.vel < 1 || n.vel > 127)) add(errors, { code: "velocity", ...e, vel: n.vel }, `velocity ${n.vel} is not an integer in 1–127`);
        if (n.chan !== undefined && (!Number.isInteger(n.chan) || n.chan < 0 || n.chan > 15)) { add(errors, { code: "channel", ...e, chan: n.chan }, `channel ${n.chan} is not an integer in 0–15`); valid = false; }
        if (n.beat < 0) { add(errors, { code: "beat-negative", ...e }, "starts before its item"); valid = false; }
        if (n.len <= 0) { add(errors, { code: "length", ...e, len: n.len }, `length ${n.len} (must be > 0)`); valid = false; }
        if (itemLen !== null && n.beat >= itemLen - 1e-6) { add(errors, { code: "outside-item", ...e, itemLen: r4(itemLen) }, `starts outside its item (${r4(itemLen)} qn long)`); valid = false; }
        else if (itemLen !== null && n.len > 0 && n.beat + n.len > itemLen + 0.001) add(errors, { code: "past-end", ...e, len: n.len, itemLen: r4(itemLen) }, `ends ${r4(n.beat + n.len - itemLen)} qn after its item (${r4(itemLen)} qn long): REAPER cuts it there`);
        placed.push({ item, n, start: p0 + n.beat, end: p0 + n.beat + n.len, valid, e });
      }
      for (const c of item.cc || []) {
        counts.cc++;
        const e = { ...base, beat: c?.beat };
        const kind = c?.pb !== undefined ? "pb" : c?.at !== undefined ? "at" : "cc";
        const ok = c && isNum(c.beat) && c.beat >= 0 && (kind === "pb" ? isNum(c.pb)
          : kind === "at" ? isNum(c.at) && c.at >= 0 && c.at <= 127
          : Number.isInteger(c.cc) && c.cc >= 0 && c.cc <= 127 && isNum(c.value) && c.value >= 0 && c.value <= 127);
        if (!ok) add(errors, { code: "cc", ...e }, `invalid controller event ${JSON.stringify(c)}`);
      }
    }

    // source ↔ payload: the same notes, none missing, none invented; which ones are keyswitches
    const ks = new Set();
    if (isKs) for (const a of placed) if (isKs(track, a.n)) ks.add(a);
    const src = o.source?.[track]?.notes;
    if (o.source) {
      const want = src || [];
      const fmt = (s) => `pitch ${s.pitch} at ${timeline ? timeline.fmtPos(s.pos) : `qn ${r4(s.pos)}`}`;
      let missing = [], extra = [];
      if (!timeline) {
        if (want.length !== placed.length) errors.push({ code: "count", track, payload: placed.length, source: want.length, missing: [], message: `${track}: ${placed.length} notes in the payload, ${want.length} performed (no timeline: cannot tell which)` });
      } else {
        const key = (pitch, chan, vel) => `${pitch}|${chan}|${vel}`;
        const pool = new Map();
        for (const a of placed) { const k = key(a.n.pitch, chanOf(a.n), a.n.vel); (pool.get(k) ?? pool.set(k, []).get(k)).push(a); }
        const take = (group, a) => { group.splice(group.indexOf(a), 1); return a; };
        const pending = [];
        for (const s of want) { // exact first, so a displaced note cannot steal the place of an untouched one
          const group = pool.get(key(s.pitch, chanOf(s), s.vel)) || [];
          const a = group.find((x) => Math.abs(x.start - s.pos) <= ROUND && Math.abs(x.n.len - s.len) <= ROUND);
          if (a) { take(group, a); if (s.ks) ks.add(a); } else pending.push(s);
        }
        for (const s of pending) { // then the nearest one within maxShift: trackItems keeps the end and moves the start
          const group = pool.get(key(s.pitch, chanOf(s), s.vel)) || [];
          let best = null, cost = Infinity;
          for (const x of group) {
            if (Math.abs(x.start - s.pos) > maxShift + ROUND) continue;
            const c = Math.abs(x.end - (s.pos + s.len)) + Math.abs(x.start - s.pos) * 0.001;
            if (c < cost) { cost = c; best = x; }
          }
          if (!best) { missing.push(s); continue; }
          take(group, best);
          if (s.ks) ks.add(best);
          const shift = r4(best.start - s.pos);
          const ms = Math.round((timeline.secOf(best.start) - timeline.secOf(s.pos)) * 1000);
          add(warnings, { code: "moved", ...best.e, from: timeline.fmtPos(s.pos), shift, ms, lenFrom: r4(s.len), lenTo: best.n.len, ks: !!s.ks },
            `${s.ks ? "keyswitch " : ""}written at ${timeline.fmtPos(s.pos)}, ${shift > 0 ? `starts ${shift} qn (${ms} ms) late` : shift < 0 ? `starts ${-shift} qn (${-ms} ms) early` : "same start"}; length ${r4(s.len)} → ${best.n.len}`);
        }
        extra = [...pool.values()].flat();
        if (placed.length !== want.length) {
          errors.push({ code: "count", track, payload: placed.length, source: want.length, missing: missing.map(fmt),
            message: `${track}: ${placed.length} notes in the payload, ${want.length} performed${missing.length ? `; missing: ${missing.map(fmt).join(", ")}` : ""}` });
        }
        for (const s of missing) errors.push({ code: "missing", track, pitch: s.pitch, at: timeline.fmtPos(s.pos), message: `${track}: performed ${fmt(s)} (length ${r4(s.len)}) is not in the payload` });
        for (const a of extra) add(errors, { code: "extra", ...a.e }, "is not one of the performed notes");
      }
    }

    // same track, channel and pitch sounding twice at once: the first note-off cuts the second note
    const byKey = new Map();
    for (const a of placed) if (a.valid) { const k = `${chanOf(a.n)}|${a.n.pitch}|${timeline ? "" : a.item.bar}`; (byKey.get(k) ?? byKey.set(k, []).get(k)).push(a); }
    for (const group of byKey.values()) {
      group.sort((x, y) => x.start - y.start);
      let held = group[0];
      for (const a of group.slice(1)) {
        if (a.start < held.end - OVERLAP) {
          add(errors, { code: "overlap", ...a.e, chan: chanOf(a.n), with: { bar: held.item.bar, beat: held.n.beat, len: held.n.len } },
            `overlaps the same pitch on channel ${chanOf(a.n)} that started at ${timeline ? timeline.fmtPos(held.start) : `beat ${held.n.beat}`} and lasts ${held.n.len} (by ${r4(held.end - a.start)} qn)`);
        }
        if (a.end > held.end) held = a;
      }
    }

    // a keyswitch has to arrive before the note it switches
    const sounding = placed.filter((a) => !ks.has(a));
    for (const k of ks) {
      const hit = sounding.find((a) => (timeline || a.item === k.item) && Math.abs(a.start - k.start) < SAME_PULSE);
      if (hit) add(errors, { code: "keyswitch", ...k.e, note: hit.n.pitch }, `keyswitch on the same pulse as the note it should switch (pitch ${hit.n.pitch})`);
    }
  }
  for (const t of Object.keys(o.source || {})) {
    if (!Object.hasOwn(midi, t) && o.source[t].notes?.length) errors.push({ code: "count", track: t, payload: 0, source: o.source[t].notes.length, missing: [], message: `${t}: ${o.source[t].notes.length} performed notes and no items in the payload` });
  }
  return { errors, warnings, skipped, counts };
}

// Lines for a console: the errors, then the warnings, at most `max` of each.
export function formatPayloadReport(report, { max = 60 } = {}) {
  const lines = [];
  const list = (title, rows) => {
    if (!rows.length) return;
    lines.push(title);
    rows.slice(0, max).forEach((r) => lines.push(`  ${r.message}`));
    if (rows.length > max) lines.push(`  … and ${rows.length - max} more`);
  };
  const count = (rows, by) => Object.entries(rows.reduce((m, r) => ({ ...m, [r[by]]: (m[r[by]] || 0) + 1 }), {})).map(([c, n]) => `${c} ${n}`).join(", ");
  list(`payload errors: ${report.errors.length} (${count(report.errors, "code")})`, report.errors);
  // An anticipated attack that starts on its section bound is what trackItems does on purpose: one line for
  // all of them. Anything else that moved (a keyswitch, a note that lost most of its length) is listed.
  const usual = report.warnings.filter(isAnticipation), rest = report.warnings.filter((w) => !isAnticipation(w));
  if (usual.length) {
    const ms = usual.map((w) => w.ms).sort((x, y) => x - y);
    const late = ms[0] === ms[ms.length - 1] ? `${ms[0]} ms later than written` : `${ms[0]}–${ms[ms.length - 1]} ms later than written (median ${ms[ms.length >> 1]} ms)`;
    lines.push(`payload: ${usual.length} anticipated ${usual.length === 1 ? "attack starts on its section bound" : "attacks start on their section bound"}, ${late}: ${count(usual, "track")}`);
  }
  list(`payload warnings: ${rest.length} (${count(rest, "code")})`, rest);
  return lines;
}

const isAnticipation = (w) => w.code === "moved" && !w.ks && w.shift > 0 && w.lenTo >= w.lenFrom / 2;

export class PayloadError extends Error {
  constructor(report, context = "") {
    super(`${context ? `${context}: ` : ""}the MIDI payload has ${report.errors.length} impossible ${report.errors.length === 1 ? "event" : "events"}; nothing was written\n${formatPayloadReport({ ...report, warnings: [] }).join("\n")}`);
    this.name = "PayloadError";
    this.report = report;
  }
}
