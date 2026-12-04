import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { fileURLToPath } from "node:url";

test("out/cmd contiene exactamente un replace_midi por host, sin fuentes antiguas", () => {
  const midi = JSON.parse(readFileSync(new URL("../out/midi.json", import.meta.url), "utf8"));
  const expected = Object.keys(midi).map((track) => `${track.replace(/[^A-Z0-9]+/gi, "_")}.json`).sort();
  const actual = readdirSync(fileURLToPath(new URL("../out/cmd/", import.meta.url))).filter((f) => f.endsWith(".json")).sort();
  assert.deepEqual(actual, expected);
  assert.equal(actual.length, 21);
});
