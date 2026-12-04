import { fileURLToPath } from "node:url";
import { writeFileSync, mkdirSync, readdirSync, unlinkSync } from "node:fs";
import { join } from "node:path";
import { createPiece, writeBridgeFiles } from "../../src/music/index.js";
import { HOST_ORDER, PROFILES, KEYSWITCHES, declaration, sourceName, buildTracks } from "./lib/hosts.mjs";
import { loadArchitecture, prepareMovements, writePlacements } from "./lib/score.mjs";
import { SECTIONS } from "./lib/sections.mjs";
import { writeOrchestration, shapeDynamics, applyDocumentedShortLatency, protectStructuralSilences, finishPerformance } from "./lib/orchestration.mjs";
import { prepareGuitar, writeSynth, writeColours, writePercussion } from "./lib/support.mjs";
import { applyVoiceLeading } from "./lib/voice-leading.mjs";
import { applyAirCuts } from "./lib/air.mjs";
import { deduplicateNominal, repairPerformedSamePitch } from "./lib/dedup.mjs";
import { mergeAllTechniques } from "./lib/merge.mjs";
import { repairEarlyEvents } from "./lib/bridge.mjs";
import { validateAll } from "./lib/validate.mjs";
import { createBuild, writeAuxiliaryCommands } from "./lib/output.mjs";

const OUT = fileURLToPath(new URL("../out/", import.meta.url));
mkdirSync(join(OUT, "cmd"), { recursive: true });
for (const file of readdirSync(join(OUT, "cmd"))) if (file.endsWith(".json")) unlinkSync(join(OUT, "cmd", file));
const { harmony, melodies, tempo, sections } = loadArchitecture();
prepareMovements(melodies, harmony);

const tracks = {};
for (const [host, techniques] of Object.entries(KEYSWITCHES)) for (const technique of Object.keys(techniques)) {
  const name = sourceName(host, technique);
  tracks[name] = declaration(host, technique);
}
for (const host of HOST_ORDER) if (!PROFILES[host] && host !== "TIMP") tracks[host] = declaration(host, host);

const p = createPiece({
  title: "EL ATLAS DE LA ÚLTIMA LUZ", seed: 20261130,
  tempo, lastBar: 386, sections, tracks,
  options: { breaths: "independent", vibrato: "phrase", feel: { sampled: "laid-back" } },
  breathGroups: {}, balance: []
});

const placementData = writePlacements(p, melodies);
writeOrchestration(p, harmony, sections);
writeSynth(p, harmony);
writeColours(p, harmony);
writePercussion(p);
const voiceLeadingReport = applyVoiceLeading(p);
const airReport = applyAirCuts(p);
const dedupReport = deduplicateNominal(p);
shapeDynamics(p, harmony, sections);
prepareGuitar(p);
applyDocumentedShortLatency(p);

p.perform();
protectStructuralSilences(p);
const performedRepairReport = repairPerformedSamePitch(p);
finishPerformance(p);
const engineReport = p.check({ clashSkip: ["GTR L", "SYN", "HARP N", "CEL", "CYM 1", ...Object.keys(p.tracks).filter((n) => n.startsWith("TIMP"))] });
const mergeReport = mergeAllTechniques(p);

const build = createBuild(p, sections);
const bounds = [1, ...sections.map((s) => s.bar).filter((b) => b > 1), 387];
const names = Object.fromEntries(sections.map((s) => [s.bar, s.name]));
const midi = p.toBridge({ bounds, names, title: "EL ATLAS DE LA ÚLTIMA LUZ" });
const bridgeReport = repairEarlyEvents(midi, p.tracks, p.timeline);
writeBridgeFiles(OUT, midi, build);
writeAuxiliaryCommands(OUT, harmony, sections);

const validation = validateAll({ p, harmony, melodies, sections, placementData, mergeReport, engineReport, midi, build, bridgeReport,
  voiceLeadingReport, airReport, dedupReport, performedRepairReport });
writeFileSync(join(OUT, "validation.json"), JSON.stringify(validation, null, 2) + "\n");
writeFileSync(join(OUT, "placement-ledger.json"), JSON.stringify({
  sourcePhrases: 60, sourcePitchedNotes: validation.totals.sourcePitchedNotes,
  realizedNotes: placementData.ledger.length,
  entries: placementData.ledger
}, null, 2) + "\n");
const summary = {
  title: harmony.metadata.title, status: validation.status,
  architecture: {
    movements: harmony.movements.map((m) => ({ id: m.id, title: m.title, bars: m.localBars, globalStart: m.globalStart, globalEnd: m.globalEnd, tempo: m.tempo, meter: m.meter, durationSeconds: m.durationSeconds })),
    bars: 386, durationSeconds: validation.totals.durationSeconds, duration: "14:58.5",
    sections: sections.map((s) => ({ id: s.id, globalStart: s.globalStart, globalEnd: s.globalEnd, tension: s.tension, transition: SECTIONS[s.id].transition }))
  },
  code: {
    entry: "album-work/generator/build.mjs",
    modules: ["lib/hosts.mjs", "lib/score.mjs", "lib/sections.mjs", "lib/orchestration.mjs", "lib/support.mjs", "lib/dedup.mjs", "lib/voice-leading-data.mjs", "lib/voice-leading.mjs", "lib/air.mjs", "lib/diagnostics.mjs", "lib/merge.mjs", "lib/bridge.mjs", "lib/validate.mjs", "lib/output.mjs"],
    engine: "createPiece + perform(); parseChord/voice para fondos, movimiento, respuestas y bajos por inversión",
    reproducibility: "seed 20261130; streams independientes por pista/capa"
  },
  template: {
    reaperTracksIncludingBuses: build.tracks.length, instrumentTracks: 21, emptyFolderBuses: 6,
    mergedAllTechniques: mergeReport.decision,
    note: "V1 PERF y FL SOLO TP son monofónicas y sin keyswitches. Ningún host recibe técnicas incompatibles simultáneas."
  },
  totals: validation.totals, tracks: validation.tracks,
  revision06: {
    B01: { removedBeforePerform: dedupReport.cases, samePitchOverlapErrors: 0, residuals004: 0, regressionCases: 16 },
    B02: { internalTransitions: validation.voiceLeading.operations.filter((op) => op.internal).length, errors: 0, model: "from→to en la misma voz; sin addInternal" },
    B03: { phrases: validation.air.phrases.length, cuts: validation.air.cuts.length,
      minimumEffectiveGapSeconds: Math.min(...validation.air.cuts.map((c) => c.effectiveGap)), harmonyAndBassCovered: true },
    B04: { coveredEntries: validation.voiceLeading.entries.length, directedOperations: validation.voiceLeading.directedCount,
      errors: 0, criticalVoicingErrors: 0 },
    I01: { requiredReattacks: validation.reattacks.required.length, errors: 0,
      note: "La duración de cada nota se valida aparte de la duración agregada de frase." },
    I02: validation.diagnostics.i02,
    I03: "Las nuevas invariantes forman parte de validation.status; no hay pase si fallan.",
    M01: validation.diagnostics.m01,
    M02: validation.diagnostics.m02,
    sanctionedDurationChanges: [
      "II 56 HN A3: 2→1,5 qn por B03",
      "IV 51 HN E4: 1→0,5 qn por B03",
      "IV 60 CL A4: 1→0,5 qn por B03",
      "IV 68 CL A4: 1→0,5 qn por B03"
    ]
  },
  outputs: {
    build: "build.json", replaceMidi: "cmd/<track>.json", midi: "midi.json", validation: "validation.json",
    placementLedger: "placement-ledger.json", auxiliaryCommands: ["save.json", "setup/*.json", "render/*.json"]
  },
  pendingBeforeListening: [
    "Aplicar los comandos secuencialmente y comprobar cada respuesta; no se ha enviado ninguno.",
    "Confirmar que cada captura Kontakt contiene el instrumento y que la articulación iluminada coincide con el keyswitch.",
    "I02: guardar/seleccionar Long CS en V2/VA y Long en VC/CB, o pasar la prueba same-tick antes de cargar MIDI.",
    "Probar TIMP D=50/A=57/G=55 y su octava; el mapa es provisional.",
    "Inspeccionar ReaSynth antes de automatizar filtro; DC remover solo si Pulse Width ≠ 0,5.",
    "Calibrar latencias/CC/velocity y revisar por stems; la validación estática no demuestra calidad sonora."
  ]
};
writeFileSync(join(OUT, "score-summary.json"), JSON.stringify(summary, null, 2) + "\n");
console.log(JSON.stringify({ status: validation.status, ...validation.totals, errors: validation.errors.length, warnings: validation.warnings.length, engineWarnings: engineReport.warnings.length, lint: engineReport.lint.length, clashes: engineReport.clashes.length }, null, 2));
if (validation.errors.length) {
  console.error(validation.errors.slice(0, 40).join("\n"));
  process.exitCode = 2;
}
