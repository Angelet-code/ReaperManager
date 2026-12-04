import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const read = (name) => JSON.parse(readFileSync(new URL(`../out/${name}`, import.meta.url), "utf8"));

test("salidas generadas: estructura, comandos y contrato MIDI", () => {
  const validation = read("validation.json"), build = read("build.json"), midi = read("midi.json");
  assert.equal(validation.status, "PASS_STATIC");
  assert.equal(validation.errors.length, 0);
  assert.equal(validation.totals.bars, 386);
  assert.equal(validation.totals.sourcePhrases, 60);
  assert.equal(validation.totals.tracks, 21);
  assert.ok(Math.abs(validation.totals.durationSeconds - 898.545455) < 0.0001);
  assert.equal(build.tracks.length, 27);
  assert.equal(build.tracks.filter((t) => t.folder === 1).length, 6);
  assert.equal(Object.keys(midi).length, 21);
  assert.ok(Object.keys(midi).every((name) => !name.includes("::")));
  for (const [track, items] of Object.entries(midi)) {
    const cmd = read(`cmd/${track.replace(/[^A-Z0-9]+/gi, "_")}.json`);
    assert.equal(cmd.type, "replace_midi");
    assert.equal(cmd.track, track);
    assert.deepEqual(cmd.midi, items);
    assert.equal(validation.tracks[track].cc, items.reduce((s, item) => s + item.cc.length, 0));
    for (const item of items) {
      assert.ok(Number.isInteger(item.bar) && item.bar >= 1 && item.bar <= 386);
      assert.ok(Number.isInteger(item.bars) && item.bars > 0);
      for (const n of item.notes) {
        assert.ok(Number.isFinite(n.beat) && n.beat >= 0);
        assert.ok(Number.isFinite(n.len) && n.len > 0);
        assert.ok(Number.isInteger(n.pitch) && n.pitch >= 0 && n.pitch <= 127);
        assert.ok(Number.isFinite(n.vel) && n.vel >= 1 && n.vel <= 127);
        if (n.chan !== undefined) assert.ok(Number.isInteger(n.chan) && n.chan >= 0 && n.chan <= 15);
      }
      for (const c of item.cc) {
        assert.ok(Number.isFinite(c.beat) && c.beat >= 0);
        if (c.pb !== undefined) assert.ok(Number.isFinite(c.pb));
        else assert.ok(Number.isInteger(c.cc) && Number.isFinite(c.value) && c.value >= 0 && c.value <= 127);
      }
    }
  }
});

test("síntesis y guitarra no reciben controles ajenos", () => {
  const midi = read("midi.json");
  assert.ok(midi.SYN.every((item) => item.cc.length === 0));
  assert.ok(midi["GTR L"].every((item) => item.cc.every((c) => c.cc === 1 && c.value === 0)));
  assert.ok(midi["V1 PERF"].every((item) => item.notes.every((n) => n.pitch >= 55)));
  assert.ok(midi["FL SOLO TP"].every((item) => item.notes.every((n) => n.pitch >= 59)));
});
