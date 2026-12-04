import test from "node:test";
import assert from "node:assert/strict";
import { deduplicateNominal, nominalDuplicateErrors } from "./lib/dedup.mjs";
import { sourceName } from "./lib/hosts.mjs";

// Los 16 pares de 06 B01, con la prioridad exigida: dirección > bajo > fondo > movimiento > respuesta.
const CASES = [
  { name: "I 7 VA F3", host: "VA AT", tech: "Long CS", pitch: 53, roles: ["movement", "background"], keep: "background" },
  { name: "II 52 OB C#5", host: "OB a2 AT", tech: "Long", pitch: 73, roles: ["response", "direction"], keep: "direction" },
  { name: "II 52 HN F#3", host: "HN a6 AT", tech: "Long", pitch: 54, roles: ["background", "direction"], keep: "direction" },
  { name: "II 53 HN B3", host: "HN a6 AT", tech: "Long", pitch: 59, roles: ["direction", "background"], keep: "direction" },
  { name: "II 56 V2 C#4", host: "V2 AT", tech: "Long", pitch: 61, roles: ["movement", "background"], keep: "background" },
  { name: "II 79 BSN E3", host: "BSN a2 AT", tech: "Long", pitch: 52, roles: ["background", "bass"], keep: "bass" },
  { name: "II 87 BSN A3", host: "BSN a2 AT", tech: "Long", pitch: 57, roles: ["bass", "background"], keep: "bass" },
  { name: "III 11 VA D3", host: "VA AT", tech: "Long CS", pitch: 50, roles: ["movement", "background"], keep: "background" },
  { name: "III 26 V2 G3", host: "V2 AT", tech: "Long CS", pitch: 55, roles: ["background", "movement"], keep: "background" },
  { name: "III 41 BSN Eb3", host: "BSN a2 AT", tech: "Long", pitch: 51, roles: ["background", "bass"], keep: "bass" },
  { name: "IV 2 VA D3", host: "VA AT", tech: "Long CS", pitch: 50, roles: ["movement", "background"], keep: "background" },
  { name: "IV 38 V2 C4", host: "V2 AT", tech: "Long", pitch: 60, roles: ["movement", "background"], keep: "background" },
  { name: "IV 42 V2 A3", host: "V2 AT", tech: "Long", pitch: 57, roles: ["background", "movement"], keep: "background" },
  { name: "IV 57 BSN E3", host: "BSN a2 AT", tech: "Long", pitch: 52, roles: ["background", "bass"], keep: "bass" },
  { name: "V 15 BSN E3", host: "BSN a2 AT", tech: "Long", pitch: 52, roles: ["background", "bass"], keep: "bass" },
  { name: "V 68 VA D3", host: "VA AT", tech: "Long CS", pitch: 50, roles: ["movement", "background"], keep: "background" }
];

for (const [index, c] of CASES.entries()) test(`B01 regresión ${String(index + 1).padStart(2, "0")}: ${c.name}`, () => {
  const track = sourceName(c.host, c.tech);
  const notes = c.roles.map((role, order) => ({ pos: 100, nominalPos: 100, len: 1, nominalLen: 1, pitch: c.pitch, chan: 0, technique: c.tech, role, _nominalOrder: order }));
  const p = { tracks: { [track]: { notes, cc: [], dyn: [] } } };
  const report = deduplicateNominal(p);
  assert.equal(report.cases, 1);
  assert.equal(p.tracks[track].notes.length, 1);
  assert.equal(p.tracks[track].notes[0].role, c.keep);
  assert.deepEqual(nominalDuplicateErrors(c.host, p.tracks[track]), []);
});
