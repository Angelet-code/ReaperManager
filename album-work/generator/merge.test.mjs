import test from "node:test";
import assert from "node:assert/strict";
import { mergeAllTechniques, validateMergedTrack } from "./lib/merge.mjs";

test("fusión All techniques: keyswitch real, note-off previo y CC11 en shorts", () => {
  const p = { tracks: {
    "V2 AT::Long": {
      notes: [{ pos: 1, len: 1.1, nominalPos: 1, nominalLen: 1, pitch: 60, vel: 80, technique: "Long" }],
      cc: [{ pos: 1, cc: 1, value: 60 }, { pos: 1, cc: 11, value: 110 }]
    },
    "V2 AT::Spiccato": {
      notes: [{ pos: 2.05, len: 0.3, nominalPos: 2.05, nominalLen: 0.3, pitch: 62, vel: 70, technique: "Spiccato" }],
      cc: [] // el adaptador debe anclar CC11 incluso en un pasaje mínimo
    }
  } };
  const report = mergeAllTechniques(p);
  assert.deepEqual(report.errors, []);
  assert.equal(p.tracks["V2 AT::Long"], undefined);
  const merged = p.tracks["V2 AT"];
  const ks = merged.notes.find((n) => n.ks && n.switchesTo === "Spiccato");
  assert.equal(ks.pitch, 7);
  assert.ok(Math.abs(ks.pos - 2) < 1e-8);
  assert.equal(ks.len, 0.1);
  assert.ok(merged.notes.find((n) => n.technique === "Long").pos + merged.notes.find((n) => n.technique === "Long").len < ks.pos);
  assert.ok(merged.cc.some((c) => c.cc === 11 && c.pos >= ks.pos));
  assert.deepEqual(validateMergedTrack("V2 AT", merged), []);
});

test("fusión All techniques: rechaza técnicas incompatibles simultáneas", () => {
  const p = { tracks: {
    "VA AT::Long": { notes: [{ pos: 4, len: 2, nominalPos: 4, nominalLen: 2, pitch: 60, vel: 80, technique: "Long" }], cc: [] },
    "VA AT::Pizzicato": { notes: [{ pos: 5, len: 0.3, nominalPos: 5, nominalLen: 0.3, pitch: 62, vel: 70, technique: "Pizzicato" }], cc: [] }
  } };
  const report = mergeAllTechniques(p);
  assert.equal(report.errors.length, 1);
  assert.match(report.errors[0], /incompatibles/);
});
