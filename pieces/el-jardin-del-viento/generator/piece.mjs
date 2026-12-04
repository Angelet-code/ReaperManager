import { fileURLToPath } from "node:url";
import { createPiece } from "file:///A:/PROYECTOS/OPENCODE/Reaper%20Manager/src/music/index.js";
import { TRACKS, BREATH_GROUPS, BUILD_TRACKS } from "./tracks.mjs";
import { exposition } from "./parts/exposition.mjs";
import { adventure } from "./parts/adventure.mjs";
import { dance } from "./parts/dance.mjs";
import { storm } from "./parts/storm.mjs";
import { finale } from "./parts/finale.mjs";
import { coda } from "./parts/coda.mjs";

const SECTIONS = [
  { bar: 1, name: "01 La semilla", vib: 38, rel: 92 },
  { bar: 5, name: "02 La primera pregunta", vib: 42, rel: 92 },
  { bar: 9, name: "03 El tema del jardín", vib: 46, rel: 92 },
  { bar: 17, name: "04 La respuesta", vib: 50, rel: 92 },
  { bar: 25, name: "05 La corriente despierta", vib: 46, rel: 92 },
  { bar: 33, name: "06 El tema crece", vib: 55, rel: 92 },
  { bar: 41, name: "07 La casa del viento", vib: 48, rel: 92 },
  { bar: 49, name: "08 Hacia la danza", vib: 52, rel: 92 },
  { bar: 57, name: "09 Danza de las hojas", vib: 40, rel: 90 },
  { bar: 65, name: "10 Danza: respuesta", vib: 43, rel: 90 },
  { bar: 73, name: "11 El valle baila", vib: 44, rel: 90 },
  { bar: 81, name: "12 La danza entera", vib: 48, rel: 90 },
  { bar: 89, name: "13 El cielo se cierra", vib: 28, rel: 88 },
  { bar: 97, name: "14 Fragmentos en la tormenta", vib: 30, rel: 88 },
  { bar: 105, name: "15 La segunda ola", vib: 32, rel: 88 },
  { bar: 109, name: "16 La caída", vib: 25, rel: 88 },
  { bar: 111, name: "17 Una chispa", vib: 38, rel: 90 },
  { bar: 113, name: "18 Volver a levantarse", vib: 45, rel: 92 },
  { bar: 117, name: "19 La llamada", vib: 50, rel: 92 },
  { bar: 121, name: "20 El jardín vuela", vib: 58, rel: 94 },
  { bar: 129, name: "21 Tema completo", vib: 60, rel: 94 },
  { bar: 137, name: "22 El hogar", vib: 50, rel: 92 },
  { bar: 145, name: "23 La última corriente", vib: 56, rel: 94 },
  { bar: 149, name: "24 Clímax", vib: 62, rel: 94 },
  { bar: 153, name: "25 El recuerdo", vib: 46, rel: 92 },
  { bar: 161, name: "26 El tema regresa despacio", vib: 50, rel: 92 },
  { bar: 169, name: "27 La última luz", vib: 42, rel: 92 },
  { bar: 173, name: "28 El jardín respira", vib: 36, rel: 90 }
];

export const piece = createPiece({
  title: "EL JARDÍN DEL VIENTO", seed: 20261203,
  tempo: [
    { bar: 1, bpm: 76, num: 4, den: 4 },
    { bar: 25, bpm: 112, num: 4, den: 4 },
    { bar: 57, bpm: 126, num: 6, den: 8 },
    { bar: 89, bpm: 88, num: 4, den: 4 },
    { bar: 113, bpm: 128, num: 4, den: 4 },
    { bar: 153, bpm: 70, num: 4, den: 4 }
  ],
  lastBar: 176,
  sections: SECTIONS,
  tracks: TRACKS,
  breathGroups: BREATH_GROUPS,
  balance: [
    ["VLN1 LEG", 149, 152, -1], ["FL", 149, 152, -1], ["HN LEG", 149, 152, -2],
    ["VLN1", 149, 152, -3], ["VLN2", 149, 152, -3], ["VLA", 149, 152, -3],
    ["VC", 149, 152, -3], ["CB", 149, 152, -3], ["CL", 149, 152, -3], ["BSN", 149, 152, -3],
    ["HN", 149, 152, -5], ["TBN", 149, 152, -5], ["TUBA", 149, 152, -5], ["TPT", 149, 152, -3],
    ["STR SPICC", 149, 152, -4], ["TIMP", 149, 152, -4], ["PERC", 149, 152, -5], ["CYMBALS", 149, 152, -3],
    ...["VLN1", "VLN2", "VLA", "VC", "CB", "STR SPICC"].map((t) => [t, 105, 109, -4]),
    ...["HN", "TBN", "TUBA", "TIMP", "PERC", "CYMBALS"].map((t) => [t, 105, 109, -5]),
    ...["HN LEG", "OB", "CL"].map((t) => [t, 105, 109, -2])
  ],
  options: { breaths: "shared", vibrato: "phrase", feel: { sampled: "laid-back" } }
});

exposition(piece);
adventure(piece);
dance(piece);
storm(piece);
finale(piece);
coda(piece);
if (piece.rolls?.length) piece.timpVolumeReset();
piece.perform();
const report = piece.check({ clashSkip: ["HARP", "CELESTA", "PIANO", "PERC", "CYMBALS", "STR SPICC", "STR PIZZ"] });
const midi = piece.writeBridge(fileURLToPath(new URL("../out/", import.meta.url)), {
  build: { tracks: BUILD_TRACKS, markers: SECTIONS.map((s) => ({ bar: s.bar, name: s.name })) },
  bounds: [1, ...SECTIONS.map((s) => s.bar).filter((b) => b > 1), 179]
});
for (const [track, items] of Object.entries(midi)) console.log(`${track.padEnd(12)} notes ${items.reduce((sum, item) => sum + item.notes.length, 0)} items ${items.length}`);
console.log(`duration: ${piece.timeline.secOf(piece.pos(177, 0)).toFixed(2)} s`);
console.log(`warnings: ${report.warnings.length}`); report.warnings.slice(0, 30).forEach((w) => console.log("  ·", w));
console.log(`idiom: ${report.lint.length}`); report.lint.slice(0, 30).forEach((w) => console.log("  ·", typeof w === "string" ? w : JSON.stringify(w)));
console.log(`clashes: ${report.clashes.length}`); report.clashes.slice(0, 20).forEach((w) => console.log("  ·", typeof w === "string" ? w : JSON.stringify(w)));
console.log(`errors: ${report.errors.length}`); report.errors.forEach((e) => console.log("  ✗", e));
if (report.errors.length) process.exitCode = 1;
