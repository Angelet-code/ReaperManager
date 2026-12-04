import { mkdirSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { buildTracks, HOST_ORDER } from "./hosts.mjs";

const write = (path, data) => { mkdirSync(join(path, ".."), { recursive: true }); writeFileSync(path, JSON.stringify(data, null, 2) + "\n"); };
const forward = (s) => s.replaceAll("\\", "/");

export function writeAuxiliaryCommands(out, harmony, sections) {
  const setup = join(out, "setup"), render = join(out, "render");
  mkdirSync(setup, { recursive: true }); mkdirSync(render, { recursive: true });
  const changes = [
    { bar: 97, label: "II-41-natural", start: 0, release: 0 },
    { bar: 161, label: "III-09-natural", start: 0, release: 0 },
    { bar: 237, label: "IV-21-delicado", start: 0.4, release: 0.02 },
    { bar: 371, label: "V-65-natural", start: 0, release: 0 }
  ];
  for (const c of changes) {
    write(join(setup, `gtr-${c.label}-start.json`), { type: "write_envelope", track: "GTR L", fx_match: "Ample Guitar L", param: "M-Start Time", points: [[c.bar, c.start, 1]] });
    write(join(setup, `gtr-${c.label}-release.json`), { type: "write_envelope", track: "GTR L", fx_match: "Ample Guitar L", param: "M-Release Time", points: [[c.bar, c.release, 1]] });
  }
  write(join(setup, "syn-inspect-params.json"), { type: "fx_params", track: "SYN", fx: 0 });
  write(join(setup, "syn-add-dc-conditional.json"), { type: "add_track_fx", track: "SYN", fx: [{ name: "JS: Filters/dc_remove" }] });
  write(join(setup, "manifest.json"), {
    order: ["build.json", "setup/gtr-*.json", "cmd/<track>.json", "save.json", "render/*.json"],
    guitar: "El build deja Auto Mod/Auto Legato off, Cycle Plus on, Instrument y ataque delicado. Aplicar los cambios por textura antes del render.",
    synth: "Inspeccionar primero los parámetros reales. syn-add-dc-conditional.json solo si Pulse Width ≠ 0,5. No se inventa el nombre del parámetro de filtro: programar III 49–52 y IV 61–64 tras identificarlo.",
    timpani: "PROVISIONAL: probar tecla→altura D=50, A=57, G=55 y la octava antes del render. No se han inventado otras correspondencias.",
    initialArticulationI02: "Antes de cargar MIDI, guardar/seleccionar Long CS en V2/VA y Long en VC/CB o confirmar la prueba same-tick en Kontakt; no anticipar el downbeat.",
    execution: "Archivos preparados únicamente; el generador no contacta con REAPER."
  });
  const root = forward(join(out, ".."));
  write(join(out, "save.json"), { type: "save_project", path: `${root}/El Atlas de la Ultima Luz.rpp` });
  write(join(render, "full.json"), { type: "render_audio", from_bar: 1, to_bar: 387, tail_ms: 5000, dir: `${root}/renders`, name: "El Atlas de la Ultima Luz - album" });
  write(join(render, "stems-full.json"), { type: "render_audio", from_bar: 1, to_bar: 387, tail_ms: 3000, dir: `${root}/renders/stems`, name: "Atlas", stems: HOST_ORDER });
  for (const m of harmony.movements) write(join(render, `movement-${m.id}.json`), {
    type: "render_audio", from_bar: m.globalStart, to_bar: m.globalEnd + 1, tail_ms: m.number === 5 ? 5000 : 1500,
    dir: `${root}/renders/movimientos`, name: `${m.id} - ${m.title}`
  });
  for (const s of sections) write(join(render, `section-${s.id}.json`), {
    type: "render_audio", from_bar: s.globalStart, to_bar: s.globalEnd + 1, tail_ms: 1500,
    dir: `${root}/renders/secciones`, name: `${s.id} - ${s.name}`
  });
}

export function createBuild(p, sections) {
  return {
    type: "build_beat", tempo: p.timeline.changes[0].bpm,
    timesig: [p.timeline.changes[0].num, p.timeline.changes[0].den],
    tempo_changes: p.timeline.changes.slice(1).map((c) => ({ bar: c.bar, bpm: c.bpm, timesig: [c.num, c.den] })),
    tracks: buildTracks(),
    markers: sections.map((s) => ({ bar: s.bar, name: s.name })),
    replace_tempo: true, replace_markers: true
  };
}
