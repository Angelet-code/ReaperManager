import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createTimeline } from "../../src/music/index.js";

const read = (name) => JSON.parse(readFileSync(new URL(`../out/${name}`, import.meta.url), "utf8"));

test("I03: las nuevas puertas B01–B04 e I01 están activas", () => {
  const v = read("validation.json");
  for (const name of [
    "B01.deduplicacion_nominal_antes_de_perform", "B01.cero_solapes_igual_altura_canal",
    "B01.cero_residuales_0_04", "I03.cero_solapes_cortos_igual_altura",
    "B02.transiciones_from_to_sin_solape", "B04.conduccion_dirigida_35_entradas",
    "B03.aire_CL_HN_0_5_qn_y_0_15_s_real", "I01.reataques_y_duracion_por_nota"
  ]) assert.equal(v.checks[name]?.pass, true, name);
  assert.equal(v.voiceLeading.entries.length, 35);
  assert.ok(v.voiceLeading.entries.every((e) => e.pass && e.operationCount + e.bassCount > 0));
  assert.equal(v.air.cuts.length, 59);
  assert.ok(v.air.cuts.every((c) => c.effectiveGap >= 0.15 && c.harmonyCovered && c.bassCovered));
  assert.ok(v.air.phrases.every((p) => p.actualStartFormatted && p.actualEndFormatted && p.noteCount > 0));
  assert.equal(v.diagnostics.m01.matchedCount, 9);
});

test("B02: los seis casos exactos y las demás inserciones son transiciones válidas", () => {
  const v = read("validation.json");
  const internal = v.voiceLeading.operations.filter((o) => o.internal);
  assert.equal(internal.length, 13);
  assert.ok(internal.every((o) => o.pass));
  for (const bar of [36, 44, 92, 306, 330, 374]) assert.ok(internal.some((o) => o.fromBar === bar && o.pass));
});

test("MIDI final: cero solapes de igual altura/canal y cero residuales de 0,04 qn", () => {
  const midi = read("midi.json");
  const timeline = createTimeline([
    { bar: 1, bpm: 84, num: 4, den: 4 }, { bar: 57, bpm: 132, num: 4, den: 4 },
    { bar: 153, bpm: 60, num: 3, den: 4 }, { bar: 217, bpm: 90, num: 6, den: 8 },
    { bar: 307, bpm: 100, num: 4, den: 4 }
  ], 388);
  for (const [track, items] of Object.entries(midi)) {
    if (!track.includes("AT") && track !== "TIMP") continue;
    const notes = items.flatMap((item) => item.notes.map((n) => ({ ...n, pos: timeline.pos(item.bar, 0) + n.beat })));
    assert.ok(notes.every((n) => Math.abs(n.len - 0.04) > 1e-8), track);
    const groups = new Map();
    for (const n of notes) {
      const key = `${n.chan ?? 0}|${n.pitch}`;
      (groups.get(key) ?? groups.set(key, []).get(key)).push(n);
    }
    for (const group of groups.values()) {
      group.sort((a, b) => a.pos - b.pos);
      for (let i = 1; i < group.length; i++) {
        assert.ok(group[i].pos >= group[i - 1].pos + group[i - 1].len - 0.0002,
          `${track}: ${group[i - 1].pitch} solapa en ${group[i].pos}`);
      }
    }
  }
});
