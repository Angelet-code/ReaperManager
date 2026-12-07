import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, mkdtempSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { spawnSync } from "node:child_process";
import { fileURLToPath, pathToFileURL } from "node:url";
import {
  createPiece, createTimeline, trackItems, writeBridgeFiles, checkPayload, formatPayloadReport, timelineFromBuild,
  PayloadError, fixSamePitchOverlaps
} from "../src/music/index.js";

const ENGINE = pathToFileURL(fileURLToPath(new URL("../src/music/index.js", import.meta.url))).href;
const SCRIPT = fileURLToPath(new URL("../scripts/check-payload.mjs", import.meta.url));
const build = { tempo: 120, timesig: [4, 4], tempo_changes: [] };
const item = (bar, notes, o = {}) => ({ bar, bars: 4, name: `c.${bar}`, notes, cc: [], ...o });
const note = (pitch, beat, len, o = {}) => ({ pitch, beat, len, vel: 90, ...o });
const codes = (rows) => rows.map((e) => e.code).sort();
const tmp = () => mkdtempSync(join(tmpdir(), "rm-payload-"));

test("payload: a clean payload has no errors and says what it could not check", () => {
  const midi = { A: [item(1, [note(60, 0, 1), note(60, 1, 1), note(62, 0, 4)]), item(5, [note(60, 0, 2)])] };
  const r = checkPayload(midi, { build });
  assert.deepEqual(r.errors, []);
  assert.deepEqual(r.warnings, []);
  assert.deepEqual(r.counts, { tracks: 1, items: 2, notes: 4, cc: 0 });
  assert.equal(r.skipped.length, 2); // no source: no keyswitch check, no comparison with the performance
  assert.equal(checkPayload(midi).skipped.length, 3); // and no timeline: nothing that needs the item's place
});

test("payload: every impossible note is reported with track, item bar, pitch and beat", () => {
  const one = (n, o = { build }) => checkPayload({ TRK: [item(5, [n])] }, o).errors;
  const expectOne = (n, code) => {
    const errs = one(n);
    assert.deepEqual(codes(errs), [code], JSON.stringify(errs));
    assert.equal(errs[0].track, "TRK");
    assert.equal(errs[0].bar, 5);
    assert.equal(errs[0].pitch, n.pitch);
    assert.equal(errs[0].beat, n.beat);
    assert.match(errs[0].message, /^TRK item c\.5 /);
  };
  expectOne(note(60, 0, NaN), "non-finite");
  expectOne(note(60, Infinity, 1), "non-finite");
  expectOne(note(null, 0, 1), "non-finite");
  expectOne(note(60, 0, 1, { vel: NaN }), "non-finite");
  expectOne(note(60.5, 0, 1), "pitch");
  expectOne(note(128, 0, 1), "pitch");
  expectOne(note(-1, 0, 1), "pitch");
  expectOne(note(60, -0.01, 1), "beat-negative");
  expectOne(note(60, 0, 0), "length");
  expectOne(note(60, 0, -0.03), "length");
  expectOne(note(60, 16, 1), "outside-item"); // four 4/4 bars = 16 qn
  expectOne(note(60, 15, 1.5), "past-end");
  expectOne(note(60, 0, 1, { vel: 0 }), "velocity");
  expectOne(note(60, 0, 1, { vel: 64.5 }), "velocity");
  expectOne(note(60, 0, 1, { chan: 16 }), "channel");
  assert.match(one(note(60, 0, -0.03))[0].message, /pitch 60 beat 0 \(c\.5:0\.00\): length -0\.03/);
  // the item's length needs the tempo map: without it the note is not judged, and the report says so
  assert.deepEqual(one(note(60, 16, 1), {}), []);
  // a note that ends exactly with its item, or one rounding step past it, is fine
  assert.deepEqual(one(note(60, 15, 1)), []);
  assert.deepEqual(one(note(60, 12, 4.0001)), []);
});

test("payload: items and controller events", () => {
  const bad = checkPayload({ A: [item(1, [note(60, 0, 1)], { bars: 0 }), { bar: 5, bars: 4 }], B: "x" }, { build });
  assert.deepEqual(codes(bad.errors), ["item", "item", "item"]);
  const cc = [{ beat: 0, cc: 1, value: 64 }, { beat: 1, pb: -200 }, { beat: 2, at: 90 }, { beat: 0, cc: 21, value: null }, { beat: -1, cc: 1, value: 3 }, { beat: 0, cc: 1.5, value: 3 }, { beat: 0, pb: NaN }, { beat: 0, cc: 7, value: 128 }];
  const r = checkPayload({ A: [item(1, [note(60, 0, 1)], { cc })] }, { build });
  assert.deepEqual(codes(r.errors), ["cc", "cc", "cc", "cc", "cc"]);
  assert.equal(r.counts.cc, 8);
  // items past the tempo map of a given timeline are an error, not a crash
  const tl = createTimeline([{ bar: 1, bpm: 120, num: 4, den: 4 }], 4);
  assert.deepEqual(codes(checkPayload({ A: [item(40, [note(60, 0, 1)])] }, { timeline: tl }).errors), ["item"]);
});

test("payload: the same pitch on the same track and channel may not sound twice at once", () => {
  const errs = (notes, more = []) => checkPayload({ GTR: [item(1, notes), ...more] }, { build }).errors;
  const over = errs([note(60, 0, 2), note(60, 1, 1), note(64, 0, 4)]);
  assert.deepEqual(codes(over), ["overlap"]);
  assert.equal(over[0].beat, 1);
  assert.equal(over[0].pitch, 60);
  assert.deepEqual(over[0].with, { bar: 1, beat: 0, len: 2 });
  assert.deepEqual(codes(errs([note(60, 0, 1), note(60, 0, 1)])), ["overlap"]); // a duplicate
  assert.deepEqual(errs([note(60, 0, 2, { chan: 1 }), note(60, 1, 1, { chan: 2 })]), []); // two strings
  assert.deepEqual(codes(errs([note(60, 0, 2), note(60, 1, 1, { chan: 0 })])), ["overlap"]); // no channel = channel 0
  assert.deepEqual(errs([note(60, 0, 1), note(60, 1, 1)]), []); // back to back
  assert.deepEqual(errs([note(60, 0, 1.0001), note(60, 1, 1)]), []); // 4-decimal rounding
  // a long note hides a later one behind a short one in between
  assert.deepEqual(codes(errs([note(60, 0, 4), note(60, 1, 0.5), note(60, 2, 0.5)])), ["overlap", "overlap"]);
  // across items: a note of the first item still sounding when the second one starts the same pitch
  const two = { GTR: [item(1, [note(60, 14, 3)], { bars: 5 }), item(5, [note(60, 0.5, 1)])] };
  const across = checkPayload(two, { build }).errors;
  assert.deepEqual(codes(across), ["overlap"]);
  assert.equal(across[0].bar, 5);
  assert.deepEqual(checkPayload(two).errors, []); // without the tempo map each item is judged on its own
  // a note with an impossible length is reported once, not again as an overlap
  assert.deepEqual(codes(errs([note(60, 0, -1), note(60, 0, 1)])), ["length"]);
});

test("payload against the performed notes: missing, invented and moved notes", () => {
  const tl = createTimeline([{ bar: 1, bpm: 120, num: 4, den: 4 }], 8);
  const perf = { A: { notes: [{ pos: 0, len: 1, pitch: 60, vel: 90 }, { pos: 4, len: 1, pitch: 62, vel: 90 }, { pos: 15.94, len: 2, pitch: 64, vel: 90 }] } };
  const same = { A: [item(1, [note(60, 0, 1), note(62, 4, 1), note(64, 15.94, 2)], { bars: 5 })] };
  assert.deepEqual(checkPayload(same, { timeline: tl, source: perf }), { errors: [], warnings: [], skipped: [], counts: { tracks: 1, items: 1, notes: 3, cc: 0 } });

  const lost = checkPayload({ A: [item(1, [note(60, 0, 1), note(64, 15.94, 2)], { bars: 5 })] }, { timeline: tl, source: perf });
  assert.deepEqual(codes(lost.errors), ["count", "missing"]);
  const count = lost.errors.find((e) => e.code === "count");
  assert.deepEqual([count.track, count.payload, count.source, count.missing], ["A", 2, 3, ["pitch 62 at c.2:0.00"]]);
  assert.match(count.message, /A: 2 notes in the payload, 3 performed; missing: pitch 62 at c\.2:0\.00/);

  const invented = checkPayload({ A: [item(1, [note(60, 0, 1), note(62, 4, 1), note(64, 15.94, 2), note(70, 8, 1)], { bars: 5 })] }, { timeline: tl, source: perf });
  assert.deepEqual(codes(invented.errors), ["count", "extra"]);
  assert.equal(invented.errors.find((e) => e.code === "extra").pitch, 70);

  // same count, another note: both sides are named
  const swapped = checkPayload({ A: [item(1, [note(60, 0, 1), note(63, 4, 1), note(64, 15.94, 2)], { bars: 5 })] }, { timeline: tl, source: perf });
  assert.deepEqual(codes(swapped.errors), ["extra", "missing"]);

  // what trackItems does today with an attack just before a section bound: it starts on the bound instead
  const clamped = checkPayload({ A: [item(1, [note(60, 0, 1), note(62, 4, 1)]), item(5, [note(64, 0, 1.94)])] }, { timeline: tl, source: perf });
  assert.deepEqual(clamped.errors, []);
  assert.deepEqual(codes(clamped.warnings), ["moved"]);
  const moved = clamped.warnings[0];
  assert.deepEqual([moved.track, moved.bar, moved.pitch, moved.beat, moved.from, moved.shift, moved.ms, moved.lenFrom, moved.lenTo], ["A", 5, 64, 0, "c.4:3.94", 0.06, 30, 2, 1.94]);
  assert.match(moved.message, /written at c\.4:3\.94, starts 0\.06 qn \(30 ms\) late; length 2 → 1\.94/);
  // further than trackItems ever moves a note: not the same note any more
  const far = checkPayload({ A: [item(1, [note(60, 0, 1), note(62, 5, 1), note(64, 15.94, 2)], { bars: 5 })] }, { timeline: tl, source: perf });
  assert.deepEqual(codes(far.errors), ["extra", "missing"]);
  // a track that was performed and never reached the payload
  assert.deepEqual(codes(checkPayload({}, { timeline: tl, source: perf }).errors), ["count"]);
  // without a timeline only the count can be compared
  assert.deepEqual(codes(checkPayload({ A: [item(1, [note(60, 0, 1)])] }, { source: perf }).errors), ["count"]);
});

test("payload: a keyswitch on the same pulse as its note", () => {
  const tl = createTimeline([{ bar: 1, bpm: 120, num: 4, den: 4 }], 8);
  const perf = { T: { notes: [{ pos: 3.94, len: 0.03, pitch: 36, vel: 100, ks: true }, { pos: 4, len: 0.6, pitch: 55, vel: 100 }, { pos: 16, len: 0.03, pitch: 36, vel: 100, ks: true }, { pos: 16, len: 0.6, pitch: 57, vel: 100 }] } };
  const midi = { T: [item(1, [note(36, 3.94, 0.03, { vel: 100 }), note(55, 4, 0.6, { vel: 100 })]), item(5, [note(36, 0, 0.03, { vel: 100 }), note(57, 0, 0.6, { vel: 100 })])] };
  const r = checkPayload(midi, { timeline: tl, source: perf });
  assert.deepEqual(codes(r.errors), ["keyswitch"]);
  assert.deepEqual([r.errors[0].track, r.errors[0].bar, r.errors[0].pitch, r.errors[0].beat, r.errors[0].note], ["T", 5, 36, 0, 57]);
  // without the source, a keyswitch map (or a function) says which notes are keyswitches
  assert.deepEqual(checkPayload(midi, { build }).errors, []);
  assert.deepEqual(codes(checkPayload(midi, { build, keyswitches: { T: [36] } }).errors), ["keyswitch"]);
  assert.deepEqual(codes(checkPayload(midi, { keyswitches: (t, n) => n.pitch < 40 }).errors), ["keyswitch"]);
  assert.ok(!checkPayload(midi, { build, keyswitches: { T: [36] } }).skipped.some((s) => /keyswitch/.test(s)));
});

test("trackItems: an event written just before a section bound", () => {
  const tl = createTimeline([{ bar: 1, bpm: 120, num: 4, den: 4 }], 8);
  const opts = { bounds: [1, 5, 9], names: { 1: "A", 5: "B" } };
  const d = {
    notes: [
      { pos: 0, len: 1, pitch: 60, vel: 80 },
      { pos: 15.75, len: 0.2, pitch: 62, vel: 70 }, // the last sixteenth of the first section
      { pos: 15.94, len: 0.03, pitch: 36, vel: 100, ks: true }, // keyswitch led 0.06 qn before the downbeat
      { pos: 15.95, len: 2, pitch: 64, vel: 80 }, // an attack anticipated 25 ms
      { pos: 16, len: 0.6, pitch: 55, vel: 100 }
    ],
    cc: []
  };
  // what ends before the bound stays where it was written; only the attack that sounds across it moves
  const midi = { T: trackItems(d, tl, opts) };
  assert.deepEqual(midi.T.map((i) => [i.bar, i.bars, i.name, i.notes.map((n) => [n.pitch, n.beat, n.len])]), [
    [1, 4, "A", [[60, 0, 1], [62, 15.75, 0.2], [36, 15.94, 0.03]]],
    [5, 4, "B", [[64, 0, 1.95], [55, 0, 0.6]]]
  ]);
  const r = checkPayload(midi, { timeline: tl, source: { T: d } });
  assert.deepEqual(r.errors, []);
  assert.deepEqual(r.warnings.map((w) => [w.bar, w.pitch, w.from, w.ms, w.ks]), [[5, 64, "c.4:3.95", 25, false]]);
  assert.deepEqual(formatPayloadReport(r), ["payload: 1 anticipated attack starts on its section bound, 25 ms later than written: T 1"]);

  // a section that only holds the keyswitch of the next downbeat: a one-bar item, with its controllers' values
  const tacet = { notes: d.notes.slice(2), cc: [{ pos: 0, cc: 1, value: 20 }, { pos: 16, cc: 1, value: 100 }] };
  const short = trackItems(tacet, tl, opts);
  assert.deepEqual(short.map((i) => [i.bar, i.bars, i.name, i.notes.map((n) => [n.pitch, n.beat, n.len]), i.cc]), [
    [4, 1, "A", [[36, 3.94, 0.03]], [{ beat: 0, cc: 1, value: 80 }]],
    [5, 4, "B", [[64, 0, 1.95], [55, 0, 0.6]], [{ beat: 0, cc: 1, value: 100 }]]
  ]);
  assert.deepEqual(checkPayload({ T: short }, { timeline: tl, source: { T: tacet } }).errors, []);

  // before the first bound (a piece that leaves bar 1 free): the first item reaches back to the keyswitch
  const lead = { notes: [{ pos: 3.94, len: 0.03, pitch: 36, vel: 100, ks: true }, { pos: 3.95, len: 2, pitch: 64, vel: 80 }, { pos: 4, len: 0.6, pitch: 55, vel: 100 }], cc: [{ pos: 3.9, cc: 1, value: 50 }] };
  const back = trackItems(lead, tl, { bounds: [2, 6, 9], names: { 2: "A", 6: "B" } });
  assert.deepEqual(back.map((i) => [i.bar, i.bars, i.name, i.notes.map((n) => [n.pitch, n.beat, n.len]), i.cc]), [
    [1, 5, "A", [[36, 3.94, 0.03], [64, 4, 1.95], [55, 4, 0.6]], [{ beat: 0, cc: 1, value: 50 }, { beat: 3.9, cc: 1, value: 50 }]]
  ]);
  assert.deepEqual(checkPayload({ T: back }, { timeline: tl, source: { T: lead } }).errors, []);
  assert.deepEqual(trackItems({ notes: lead.notes.slice(1), cc: [] }, tl, { bounds: [2, 6, 9] }).map((i) => [i.bar, i.bars, i.notes[0].beat]), [[2, 4, 0]]);

  // a keyswitch that is still held on the bound cannot stay ahead of its note: an error, never a silent fix
  const held = { notes: [{ pos: 15.95, len: 0.1, pitch: 36, vel: 100, ks: true }, { pos: 16, len: 0.6, pitch: 55, vel: 100 }, { pos: 16, len: 0.6, pitch: 57, vel: 100 }], cc: [] };
  const bad = checkPayload({ T: trackItems(held, tl, opts) }, { timeline: tl, source: { T: held } });
  assert.deepEqual(bad.errors.map((e) => [e.code, e.bar, e.pitch, e.beat]), [["keyswitch", 5, 36, 0]]);
  const text = formatPayloadReport(bad).join("\n");
  assert.match(text, /payload errors: 1 \(keyswitch 1\)/);
  assert.match(text, /payload warnings: 1 \(moved 1\)\n  T item c\.5 pitch 36 beat 0 \(c\.5:0\.00\): keyswitch written at c\.4:3\.95, starts 0\.05 qn \(25 ms\) late; length 0\.1 → 0\.05/);
  assert.ok(!/anticipated/.test(text));
  const many = checkPayload({ T: [item(1, [note(60, 0, -1), note(61, 0, -1), note(62, 0, -1)])] }, { build });
  assert.deepEqual(formatPayloadReport(many, { max: 1 }).slice(-1), ["  … and 2 more"]);
});

test("writeBridgeFiles: a payload with impossible notes is not written unless the generator asks for a warning", () => {
  const dir = tmp();
  try {
    const bad = { "VLN 1": [item(1, [note(60, 0, 1)]), item(5, [note(62, 0, -0.03)])] };
    assert.throws(() => writeBridgeFiles(join(dir, "a"), bad, build), (err) => {
      assert.ok(err instanceof PayloadError);
      assert.equal(err.report.errors.length, 1);
      assert.match(err.message, /1 impossible event; nothing was written/);
      assert.match(err.message, /VLN 1 item c\.5 pitch 62 beat 0 \(c\.5:0\.00\): length -0\.03/);
      return true;
    });
    assert.ok(!existsSync(join(dir, "a")), "nothing on disk");

    const lines = [];
    const report = writeBridgeFiles(join(dir, "b"), bad, build, { validate: "warn", log: (l) => lines.push(l) });
    assert.equal(report.errors.length, 1);
    assert.ok(lines.some((l) => /validate "warn"/.test(l)) && lines.some((l) => /length -0\.03/.test(l)), lines.join("\n"));
    assert.equal(JSON.parse(readFileSync(join(dir, "b", "cmd", "VLN_1.json"), "utf8")).type, "replace_midi");

    const quiet = [];
    const good = { "VLN 1": [item(1, [note(60, 0, 1)])] };
    const ok = writeBridgeFiles(join(dir, "c"), good, build, { log: (l) => quiet.push(l) });
    assert.deepEqual([ok.errors, ok.warnings, quiet], [[], [], []]);
    assert.deepEqual(JSON.parse(readFileSync(join(dir, "c", "midi.json"), "utf8")), good);
    assert.deepEqual(JSON.parse(readFileSync(join(dir, "c", "build.json"), "utf8")), build);
    assert.throws(() => writeBridgeFiles(join(dir, "d"), good, build, { validate: false }), /validate must be "error" or "warn"/);
    assert.deepEqual(timelineFromBuild({ tempo: 90, timesig: [4, 4], tempo_changes: [{ bar: 3, bpm: 60, timesig: [6, 8] }] }, 4).pos(4), 11);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("engine: writeBridge compares the payload with the performance and fails on an impossible note", () => {
  const dir = tmp();
  const make = () => {
    const piece = createPiece({ seed: 3, title: "T", tempo: [{ bar: 1, bpm: 72, num: 4, den: 4 }], lastBar: 8,
      sections: [{ bar: 1, name: "A", vib: 50 }, { bar: 5, name: "B", vib: 50 }],
      tracks: { TIMP: { profile: "symphony-series/timpani" }, STR: { profile: "albion-one/strings-high-octave-legato" } } });
    piece.line("STR", 1, 0, piece.mel("A4:4 C5:4 E5:4 r:4 | C5:4 E5:4 A5:8"));
    piece.dyn("STR", [[1, 0, 70], [8, 0, 70]]);
    return piece;
  };
  try {
    const clean = make();
    clean.timpHit(2, 0, 38, 100);
    clean.check();
    const lines = [];
    const midi = clean.toBridge();
    const report = writeBridgeFiles(join(dir, "clean"), midi, null, { timeline: clean.timeline, source: clean.tracks, log: (l) => lines.push(l) });
    assert.deepEqual(report.errors, []);
    assert.deepEqual(report.skipped, []);
    assert.deepEqual(clean.checkBridge(midi).errors, []);
    // the legato attack of section B is written before bar 5 and lands on it: listed, not silent
    assert.ok(report.warnings.some((w) => w.code === "moved" && w.track === "STR" && w.bar === 5 && w.ms > 0), JSON.stringify(report.warnings));
    assert.ok(lines.some((l) => /^payload: \d+ anticipated attacks? starts? on (its|their) section bound/.test(l)), lines.join("\n"));

    // a timpani hit on the downbeat of section B: its keyswitch stays ahead of the bound, in section A
    const log = console.error;
    const hit = make();
    hit.timpHit(5, 0, 38, 100);
    hit.check();
    console.error = () => {};
    let written;
    try { written = hit.writeBridge(join(dir, "hit")); } finally { console.error = log; }
    assert.deepEqual(hit.payload.errors, []);
    assert.deepEqual(written.TIMP.map((i) => [i.bar, i.bars, i.name, i.notes.map((n) => n.pitch)]), [[4, 1, "A", [36]], [5, written.TIMP[1].bars, "B", [50]]]);
    assert.ok(written.TIMP[0].notes[0].beat > 3.9 && written.TIMP[0].notes[0].len > 0);

    // a keyswitch written so that it is still held on the bound lands on the pulse of its note
    const broken = make();
    broken.note("TIMP", 5, -0.05, 0.1, 36, { ks: true, vel: 100 });
    broken.note("TIMP", 5, 0, 0.6, 38, { vel: 100 });
    assert.deepEqual(broken.check().errors, []); // the performed notes are fine: only the payload is wrong
    assert.throws(() => broken.writeBridge(join(dir, "broken")), (err) => err instanceof PayloadError && /TIMP item c\.5 pitch 36 beat 0 \(c\.5:0\.00\): keyswitch on the same pulse/.test(err.message));
    assert.ok(!existsSync(join(dir, "broken")));
    const again = make();
    again.note("TIMP", 5, -0.05, 0.1, 36, { ks: true, vel: 100 });
    again.note("TIMP", 5, 0, 0.6, 38, { vel: 100 });
    again.check();
    console.error = () => {};
    try { again.writeBridge(join(dir, "warned"), { validate: "warn" }); } finally { console.error = log; }
    assert.ok(again.payload.errors.some((e) => e.code === "keyswitch" && e.track === "TIMP"));
    assert.ok(existsSync(join(dir, "warned", "cmd", "TIMP.json")));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("a generator whose payload is impossible exits with a non-zero code and the list of cases", () => {
  const dir = tmp();
  try {
    const out = join(dir, "out").replaceAll("\\", "/");
    const code = `import { createPiece } from ${JSON.stringify(ENGINE)};
const piece = createPiece({ seed: 3, tempo: [{ bar: 1, bpm: 72, num: 4, den: 4 }], lastBar: 8,
  sections: [{ bar: 1, name: "A", vib: 50 }, { bar: 5, name: "B", vib: 50 }], tracks: { TIMP: { profile: "symphony-series/timpani" } } });
piece.note("TIMP", 5, -0.05, 0.1, 36, { ks: true, vel: 100 });
piece.note("TIMP", 5, 0, 0.6, 38, { vel: 100 });
piece.check();
piece.writeBridge(${JSON.stringify(out)}, process.argv[2] ? { validate: process.argv[2] } : {});
console.log("written");`;
    writeFileSync(join(dir, "gen.mjs"), code);
    const fail = spawnSync(process.execPath, [join(dir, "gen.mjs")], { encoding: "utf8" });
    assert.notEqual(fail.status, 0);
    assert.match(fail.stderr, /PayloadError/);
    assert.match(fail.stderr, /TIMP item c\.5 pitch 36 beat 0 \(c\.5:0\.00\): keyswitch on the same pulse/);
    assert.ok(!/written/.test(fail.stdout) && !existsSync(join(dir, "out")));
    const warn = spawnSync(process.execPath, [join(dir, "gen.mjs"), "warn"], { encoding: "utf8" });
    assert.equal(warn.status, 0, warn.stderr);
    assert.match(warn.stderr, /TIMP item c\.5 pitch 36 beat 0/);
    assert.ok(/written/.test(warn.stdout) && existsSync(join(dir, "out", "cmd", "TIMP.json")));
  } finally { rmSync(dir, { recursive: true, force: true }); }
});

test("fixSamePitchOverlaps: says what it removed and trimmed, and leaves other channels alone", () => {
  const d = { notes: [
    { pos: 0, len: 2, pitch: 60, vel: 80 }, { pos: 1, len: 1, pitch: 60, vel: 70 }, { pos: 1.002, len: 1, pitch: 60, vel: 60 }, // trim, keep, duplicate
    { pos: 4, len: 2, pitch: 64, chan: 1 }, { pos: 5, len: 2, pitch: 64, chan: 2 }, // the same pitch on two strings
    { pos: 8, len: 1, pitch: 67, chan: 3 }, { pos: 8, len: 1, pitch: 67, chan: 4 }, // a unison on two strings
    { pos: 12, len: 1, pitch: 72 }, { pos: 12.03, len: 1, pitch: 72 } // too close to trim clean: the 0.04 floor
  ], cc: [] };
  const fix = fixSamePitchOverlaps(d);
  assert.equal(fix.notes, d.notes);
  assert.equal(d.notes.length, 8);
  assert.deepEqual(fix.removed, [{ pos: 1.002, pitch: 60, chan: 0, len: 1, vel: 60 }]);
  assert.deepEqual(fix.trimmed.map((t) => [t.pos, t.pitch, t.chan, t.from, +t.to.toFixed(4), t.next, t.residual]),
    [[0, 60, 0, 2, 0.98, 1, false], [12, 72, 0, 1, 0.04, 12.03, true]]);
  assert.deepEqual(d.notes.filter((n) => n.chan).map((n) => n.len), [2, 2, 1, 1]);
  const again = fixSamePitchOverlaps(d); // nothing left to do
  assert.deepEqual([again.removed, again.trimmed], [[], []]);
  // on one channel the same notes are trimmed and deduplicated, as before
  const one = { notes: [{ pos: 4, len: 2, pitch: 64, chan: 1 }, { pos: 5, len: 2, pitch: 64, chan: 1 }, { pos: 8, len: 1, pitch: 67, chan: 1 }, { pos: 8, len: 1, pitch: 67, chan: 1 }], cc: [] };
  const fixOne = fixSamePitchOverlaps(one);
  assert.deepEqual([fixOne.removed.length, fixOne.trimmed.length, one.notes.length], [1, 1, 3]);

  // the engine's check() passes it on: a list per track and a line in the warnings
  const piece = createPiece({ seed: 1, tempo: [{ bar: 1, bpm: 72, num: 4, den: 4 }], lastBar: 4, tracks: { S: { profile: "albion-one/strings-short-spiccato" } } });
  piece.note("S", 1, 0, 2, 60, { keep: true });
  piece.note("S", 1, 1, 1, 60, { keep: true });
  piece.dyn("S", [[1, 0, 70]]);
  const report = piece.check();
  assert.equal(report.overlapFixes.S.trimmed.length + report.overlapFixes.S.removed.length, 1);
  assert.ok(report.warnings.some((w) => /^S: same pitch and channel overlapping: \d+ duplicates dropped, \d+ notes trimmed/.test(w)), report.warnings.join("; "));
});

test("check-payload script: lists the cases of a folder on disk and sets the exit code", () => {
  const dir = tmp();
  try {
    const write = (name, midi) => {
      mkdirSync(join(dir, name, "cmd"), { recursive: true });
      writeFileSync(join(dir, name, "build.json"), JSON.stringify(build));
      for (const [t, items] of Object.entries(midi)) writeFileSync(join(dir, name, "cmd", `${t}.json`), JSON.stringify({ type: "replace_midi", track: t, midi: items }));
    };
    write("bad", { TIMP: [item(5, [note(36, 0, -0.03), note(55, 0, 0.6)])] });
    write("good", { TIMP: [item(5, [note(36, 0, 0.03), note(55, 0.06, 0.6)])] });
    const run = (...a) => spawnSync(process.execPath, [SCRIPT, ...a], { encoding: "utf8" });
    const bad = run(join(dir, "bad"));
    assert.equal(bad.status, 1);
    assert.match(bad.stdout, /1 tracks, 1 items, 2 notes, 0 controller events — 1 errors/);
    assert.match(bad.stdout, /TIMP item c\.5 pitch 36 beat 0 \(c\.5:0\.00\): length -0\.03/);
    assert.equal(run(join(dir, "good")).status, 0);
    assert.equal(run(join(dir, "good", "cmd")).status, 0); // the cmd folder itself, build.json next to it
    const ks = run(join(dir, "good"), join(dir, "bad"), "--ks", "TIMP=36", "--json");
    assert.equal(ks.status, 1);
    const reports = JSON.parse(ks.stdout);
    assert.deepEqual(reports.map((r) => r.errors.map((e) => e.code).sort()), [[], ["keyswitch", "length"]]);
    assert.equal(run().status, 2);
    assert.equal(run(join(dir, "nope")).status, 2);
  } finally { rmSync(dir, { recursive: true, force: true }); }
});
