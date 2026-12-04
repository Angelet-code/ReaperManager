import { checkMonophonic, parseChord } from "../../../src/music/index.js";
import { HOST_ORDER, PROFILES, RANGES, KEYSWITCHES, PATCHES, SHORT_TECHNIQUES } from "./hosts.mjs";
import { validateMergedTrack } from "./merge.mjs";
import { samePitchOverlapErrors, duplicateResidualErrors, nominalDuplicateErrors, shortOverlapErrors } from "./dedup.mjs";
import { validateVoiceLeading } from "./voice-leading.mjs";
import { validateAir, AIR_CUT_COUNT } from "./air.mjs";
import { validateReattacks, classifyDiagnostics } from "./diagnostics.mjs";

const EPS = 1e-5;
const countBy = (items, fn) => items.reduce((m, x) => m.set(fn(x), (m.get(fn(x)) ?? 0) + 1), new Map());
const objectOf = (map) => Object.fromEntries([...map].map(([k, v]) => [k, v]));

export function validateAll({ p, harmony, melodies, sections, placementData, mergeReport, engineReport, midi, build, bridgeReport,
  voiceLeadingReport, airReport, dedupReport, performedRepairReport }) {
  const errors = [], warnings = [], checks = {};
  const check = (name, ok, detail = null) => {
    checks[name] = { pass: !!ok, ...(detail === null ? {} : { detail }) };
    if (!ok) errors.push(`${name}${detail ? `: ${typeof detail === "string" ? detail : JSON.stringify(detail)}` : ""}`);
  };
  const duration = p.timeline.secOf(p.pos(387, 0));
  check("timeline.386_barras", harmony.harmony.length === 386 && harmony.harmony.every((h, i) => h.bar === i + 1));
  check("timeline.36_secciones", sections.length === 36);
  check("timeline.60_partes", melodies.movements.reduce((s, m) => s + m.themes.length, 0) === 60);
  check("timeline.tempo_map", JSON.stringify(p.timeline.changes.map((c) => [c.bar, c.bpm, c.num, c.den])) === JSON.stringify([[1, 84, 4, 4], [57, 132, 4, 4], [153, 60, 3, 4], [217, 90, 6, 8], [307, 100, 4, 4]]));
  check("timeline.duracion", Math.abs(duration - 898.545455) < 0.0001, duration);

  const expectedNotes = [];
  const themes = new Map();
  for (const m of melodies.movements) for (const t of m.themes) {
    themes.set(t.id, t);
    t.notes.forEach((n, i) => { if (n[0] !== null) expectedNotes.push(`${t.id}/${i}`); });
  }
  const missing = expectedNotes.filter((key) => !placementData.coverage.get(key));
  check("placements.cobertura_completa", missing.length === 0, { expected: expectedNotes.length, missing: missing.slice(0, 20) });
  const actualPlaced = Object.values(p.tracks).flatMap((d) => d.notes.filter((n) => n.origin && !n.ks));
  const ledgerKey = (x) => `${x.phrase ?? x.origin?.phrase}/${x.sourceIndex ?? x.origin?.sourceIndex}/${x.host}/${x.pitch}`;
  const expectedMap = countBy(placementData.ledger, ledgerKey), actualMap = countBy(actualPlaced, ledgerKey);
  const ledgerErrors = [];
  for (const key of new Set([...expectedMap.keys(), ...actualMap.keys()])) if (expectedMap.get(key) !== actualMap.get(key)) ledgerErrors.push(`${key}: ${expectedMap.get(key) ?? 0}→${actualMap.get(key) ?? 0}`);
  check("placements.notas_tras_perform_y_merge", ledgerErrors.length === 0, { realized: placementData.ledger.length, errors: ledgerErrors.slice(0, 20) });
  const badPlaced = [];
  for (const n of actualPlaced) {
    const t = themes.get(n.origin.phrase), source = t?.notes[n.sourceIndex];
    const normalDuration = source && Math.abs(n.nominalLen - source[1]) <= EPS;
    const sanctionedAir = source && n.airCut && Math.abs(n.nominalLen - (source[1] - 0.5)) <= EPS;
    if (!source || n.pitch !== source[0] + n.origin.transposition || (!normalDuration && !sanctionedAir)) badPlaced.push({
      phrase: n.origin.phrase, sourceIndex: n.sourceIndex, host: n.host, pitch: n.pitch,
      localBar: n.origin.localBar, beat: n.origin.beat, expectedLen: source?.[1], actualLen: n.nominalLen, airCut: n.airCut ?? null
    });
  }
  check("placements.alturas_duraciones_transposiciones", badPlaced.length === 0, badPlaced.slice(0, 20));

  // Correcciones de realización R01–R03, verificadas sobre las notas con procedencia.
  const noVC4546 = !actualPlaced.some((n) => n.host === "VC AT" && n.origin.movement === "II" && n.origin.localBar >= 45 && n.origin.localBar <= 46);
  check("R01.VC_no_dobla_GTR_II_45_46", noVC4546);
  const noEvent = (label, predicate) => check(label, !actualPlaced.some(predicate));
  noEvent("R02.II_TPT_85_aire_2qn", (n) => n.host === "TPT a2 AT" && n.origin.phrase === "II_TPT_reduccion_81_88" && n.origin.localBar === 85 && n.origin.beat < 2);
  noEvent("R02.IV_FL_80_reposo", (n) => n.host === "FL a2 AT" && n.origin.phrase === "IV_climax_M1_aumentado_77_82" && n.origin.localBar === 80);
  for (const [bar, beat] of [[52, 0], [54, 0], [60, 0], [61, 0]]) noEvent(`R02.V_TPT_${bar}_aire`, (n) => n.host === "TPT a2 AT" && n.origin.movement === "V" && n.origin.localBar === bar && (bar !== 61 || n.origin.beat >= beat) && (bar === 61 || Math.abs(n.origin.beat - beat) < EPS));
  noEvent("R02.V_TPT_76_aire", (n) => n.host === "TPT a2 AT" && n.origin.localBar === 76 && n.origin.beat === 0);
  noEvent("R03.I_OB_18_beat_3_5", (n) => n.host === "OB a2 AT" && n.origin.localBar === 18 && n.origin.beat === 3.5);
  noEvent("R03.III_CL_34_beat_2_5", (n) => n.host === "CL a2 AT" && n.origin.localBar === 34 && n.origin.beat === 2.5);
  noEvent("R03.V_maderas_76_reposo", (n) => ["FL a2 AT", "OB a2 AT"].includes(n.host) && n.origin.phrase === "V_coda_final_73_80" && n.origin.localBar === 76);

  const allNotes = Object.entries(p.tracks).flatMap(([track, d]) => d.notes.map((n) => ({ ...n, track })));
  const inWindow = (a, b) => allNotes.filter((n) => !n.ks && n.pos >= a - EPS && n.pos < b - EPS);
  check("silencios.I_48_ultimo_medio_pulso", inWindow(p.pos(48, 3.5), p.pos(49, 0)).length === 0);
  check("silencios.II_72_ultima_corchea", inWindow(p.pos(128, 3.5), p.pos(129, 0)).length === 0);
  check("silencios.III_48_sin_nuevos_eventos", inWindow(p.pos(200, 0), p.pos(201, 0)).length === 0);
  const airWindows = [
    ["R03_real.I_OB_18", ["OB a2 AT"], 18, 3.5, 19, 0],
    ["R02_real.II_TPT_85", ["TPT a2 AT"], 141, 0, 141, 2],
    ["R03_real.III_CL_34", ["CL a2 AT"], 186, 2.5, 187, 0],
    ["R02_real.IV_FL_80", ["FL a2 AT"], 296, 0, 297, 0],
    ["R02_real.V_TPT_52", ["TPT a2 AT"], 358, 0, 358, 1],
    ["R02_real.V_TPT_54", ["TPT a2 AT"], 360, 0, 360, 1],
    ["R02_real.V_TPT_56_salida", ["TPT a2 AT"], 362, 3, 363, 0],
    ["R02_real.V_TPT_60", ["TPT a2 AT"], 366, 0, 366, 1],
    ["R02_real.V_TPT_61", ["TPT a2 AT"], 367, 0, 368, 0],
    ["R02_real.V_TPT_76", ["TPT a2 AT"], 382, 0, 382, 1],
    ["R03_real.V_maderas_76", ["FL a2 AT", "OB a2 AT"], 382, 0, 383, 0],
    ["R02_real.V_TPT_79", ["TPT a2 AT"], 385, 0, 386, 0]
  ];
  for (const [name, hosts, a, b, c, d] of airWindows) {
    const intrusions = allNotes.filter((n) => !n.ks && hosts.includes(n.track) && n.pos >= p.pos(a, b) - EPS && n.pos < p.pos(c, d) - EPS);
    check(name, intrusions.length === 0, intrusions.map((n) => `${n.track}:${n.pitch}@${n.pos}`));
  }

  const invalid = allNotes.filter((n) => !Number.isFinite(n.pos) || !Number.isFinite(n.len) || !(n.len > 0) || !Number.isInteger(n.pitch) || n.pitch < 0 || n.pitch > 127 || !Number.isFinite(n.vel) || n.vel < 1 || n.vel > 127 || n.pos < -EPS);
  check("midi.notas_finitas_y_no_negativas", invalid.length === 0, invalid.slice(0, 5));
  const invalidCC = Object.entries(p.tracks).flatMap(([track, d]) => d.cc.filter((c) => c.pos < -EPS || !Number.isFinite(c.pos) || (c.pb === undefined && (!Number.isInteger(c.cc) || !Number.isFinite(c.value) || c.value < 0 || c.value > 127))).map((c) => ({ track, ...c })));
  check("midi.cc_finitos", invalidCC.length === 0, invalidCC.slice(0, 5));

  const rangeErrors = [], articulationErrors = [];
  for (const [track, d] of Object.entries(p.tracks)) for (const n of d.notes) {
    if (n.ks) continue;
    const host = n.host || track;
    if (host === "TIMP") { if (![50, 55, 57].includes(n.pitch)) rangeErrors.push(`${track}: TIMP tecla no autorizada ${n.pitch}`); continue; }
    if (host === "CYM 1") { if (![48, 50, 55].includes(n.pitch)) rangeErrors.push(`${track}: CYM nota no autorizada ${n.pitch}`); continue; }
    const practical = RANGES[host];
    if (practical && (n.pitch < practical[0] || n.pitch > practical[1])) rangeErrors.push(`${track}: ${n.pitch} fuera de ${practical.join("–")} @${p.timeline.fmtPos(n.pos)}`);
    if (PROFILES[host]) {
      const base = p.registry.libraries["spitfire-sso"].patches[PROFILES[host][0]];
      const index = KEYSWITCHES[host]?.[n.technique];
      const strip = base?.articulations?.strip?.[index];
      if (!strip || strip[0] !== n.technique) articulationErrors.push(`${track}: índice/técnica no coincide ${n.technique}/${index}`);
      else if (n.pitch < strip[1] || n.pitch > strip[2]) articulationErrors.push(`${track}: ${n.pitch} fuera del rango de ${n.technique} [${strip[1]},${strip[2]}]`);
    }
  }
  check("rangos.tras_realizacion", rangeErrors.length === 0, rangeErrors.slice(0, 30));
  check("rangos.por_articulacion_y_keyswitch_real", articulationErrors.length === 0, articulationErrors.slice(0, 30));

  for (const track of ["V1 PERF", "FL SOLO TP"]) {
    const mono = checkMonophonic(track, p.tracks[track], p.timeline).errors;
    check(`monofonia.${track}`, mono.length === 0, mono.slice(0, 10));
    check(`performance.${track}_sin_keyswitches`, !p.tracks[track].notes.some((n) => n.ks));
  }
  const mergedErrors = [...Object.keys(PROFILES), "TIMP"].filter((host) => p.tracks[host]).flatMap((host) => validateMergedTrack(host, p.tracks[host]));
  check("tecnicas.keyswitches_y_note_off", mergedErrors.length === 0 && mergeReport.errors.length === 0, [...mergeReport.errors, ...mergedErrors].slice(0, 30));

  const atHosts = Object.keys(PROFILES).filter((host) => p.tracks[host]);
  const nominalDup = atHosts.flatMap((host) => nominalDuplicateErrors(host, p.tracks[host]));
  const samePitch = atHosts.flatMap((host) => samePitchOverlapErrors(host, p.tracks[host]));
  const residual04 = atHosts.flatMap((host) => duplicateResidualErrors(host, p.tracks[host]));
  const shortOverlaps = atHosts.flatMap((host) => shortOverlapErrors(host, p.tracks[host]));
  check("B01.deduplicacion_nominal_antes_de_perform", nominalDup.length === 0 && dedupReport.cases >= 16,
    { removedBeforePerform: dedupReport.cases, residualDuplicates: nominalDup.slice(0, 20), removed: dedupReport.removed });
  check("B01.cero_solapes_igual_altura_canal", samePitch.length === 0, samePitch.slice(0, 30));
  check("B01.cero_residuales_0_04", residual04.length === 0, residual04.slice(0, 20));
  check("I03.cero_solapes_cortos_igual_altura", shortOverlaps.length === 0, shortOverlaps.slice(0, 30));

  const voiceLeading = validateVoiceLeading(p, harmony, voiceLeadingReport);
  check("B02.transiciones_from_to_sin_solape", voiceLeading.operations.filter((op) => op.internal || op.ensure).every((op) => op.pass),
    voiceLeading.operations.filter((op) => (op.internal || op.ensure) && !op.pass));
  check("B04.conduccion_dirigida_35_entradas", voiceLeading.coverage && voiceLeading.errors.length === 0, {
    entries: voiceLeading.entries, directedCount: voiceLeading.directedCount,
    errors: voiceLeading.errors.slice(0, 60), criticalErrors: voiceLeading.criticalErrors
  });
  const air = validateAir(p, airReport);
  check("B03.aire_CL_HN_0_5_qn_y_0_15_s_real", air.pass && air.cuts.length === AIR_CUT_COUNT, {
    plannedCuts: AIR_CUT_COUNT, errors: air.errors, cuts: air.cuts, phrases: air.phrases
  });
  const reattacks = validateReattacks(p);
  check("I01.reataques_y_duracion_por_nota", reattacks.pass, { required: reattacks.required, errors: reattacks.errors });
  const diagnostics = classifyDiagnostics(engineReport);
  check("M01.diagnostico_no_oculta_casos", diagnostics.m01.matchedCount <= diagnostics.m01.expectedKnownCases,
    { matched: diagnostics.m01.matched, operational: diagnostics.operational });

  const guitar = p.tracks["GTR L"], gtrNotes = guitar.notes.filter((n) => !n.ks);
  const guitarErrors = [];
  for (const n of gtrNotes) {
    const g = n.guitar;
    if (!g || n.pitch !== [64, 59, 55, 50, 45, 40][g.string - 1] + g.fret || n.chan !== g.string - 1) guitarErrors.push(`mástil/canal en ${n.origin?.phrase}`);
    const forces = guitar.notes.filter((k) => k.stringForce && k.forPitch === n.pitch && k.chan === n.chan && Math.abs(k.pos - (n.pos - 3 / 480)) < 0.0002);
    if (forces.length !== 1) guitarErrors.push(`String Force ${n.origin?.phrase}@${n.pos}`);
    if (n.vel > 70) guitarErrors.push(`velocity ${n.vel}`);
  }
  check("guitarra.194_notas_afinacion_string_force", gtrNotes.length === 194 && guitarErrors.length === 0, { notes: gtrNotes.length, errors: guitarErrors.slice(0, 15) });
  check("guitarra.sustain_24_unico", guitar.notes.filter((n) => n.ks && n.pitch === 24).length === 1);
  const stringOverlap = [];
  for (let chan = 0; chan < 6; chan++) {
    const ns = gtrNotes.filter((n) => n.chan === chan).sort((a, b) => a.pos - b.pos);
    for (let i = 1; i < ns.length; i++) if (ns[i].pos < ns[i - 1].pos + ns[i - 1].len - 0.01) stringOverlap.push(`canal ${chan} @${ns[i].pos}`);
  }
  check("guitarra.sin_solapes_en_misma_cuerda", stringOverlap.length === 0, stringOverlap.slice(0, 15));
  const arpCounts = objectOf(countBy(gtrNotes.filter((n) => n.origin?.phrase?.includes("arpegio")), (n) => n.origin.phrase));
  check("guitarra.arpegios_exactos_32_64_48", arpCounts.I_B_arpegio_25_28 === 32 && arpCounts.II_B_arpegio_41_48 === 64 && arpCounts.IV_A_arpegio_21_28 === 48 && Object.keys(arpCounts).length === 3, arpCounts);

  const synthCC = p.tracks.SYN.cc;
  const synthNotes = p.tracks.SYN.notes.filter((n) => !n.ks);
  const synthBars = new Set(synthNotes.map((n) => p.timeline.barOf(n.nominalPos)));
  const allowedSynth = new Set();
  for (const [a, b] of [[33, 36], [57, 64], [113, 120], [189, 196], [201, 204], [269, 280]]) for (let bar = a; bar <= b; bar++) allowedSynth.add(bar);
  check("sintesis.sin_cc_sso_ni_graves", synthCC.length === 0 && synthNotes.every((n) => n.pitch >= 60));
  check("sintesis.solo_ventanas_autorizadas", [...synthBars].every((b) => allowedSynth.has(b)) && ![...synthBars].some((b) => b >= 307));
  const inLocalWindow = (n, movement, ranges) => n.origin?.movement === movement && ranges.some(([a, b]) => n.origin.localBar >= a && n.origin.localBar <= b);
  const tptNotes = p.tracks["TPT a2 AT"].notes.filter((n) => !n.ks);
  check("reserva.TPT_solo_ventanas", tptNotes.every((n) => inLocalWindow(n, "II", [[81, 88]]) || inLocalWindow(n, "IV", [[77, 82]]) || inLocalWindow(n, "V", [[49, 64], [73, 80]])));
  check("reserva.TPT_onsets_reales_en_ventanas", tptNotes.every((n) => {
    const bar = p.timeline.barOf(n.pos);
    return bar >= 137 && bar <= 144 || bar >= 293 && bar <= 298 || bar >= 355 && bar <= 370 || bar >= 379 && bar <= 386;
  }));
  const gtrPlaced = p.tracks["GTR L"].notes.filter((n) => !n.ks);
  check("reserva.GTR_solo_ventanas", gtrPlaced.every((n) => inLocalWindow(n, "I", [[25, 28]]) || inLocalWindow(n, "II", [[41, 48]]) || inLocalWindow(n, "III", [[9, 12]]) || inLocalWindow(n, "IV", [[21, 28]]) || inLocalWindow(n, "V", [[65, 68]])));
  const cuivre = Object.values(p.tracks).flatMap((d) => d.notes.filter((n) => !n.ks && n.technique === "Long Cuivre"));
  check("reserva.Cuivre_solo_IV_81_82", cuivre.every((n) => {
    const bar = p.timeline.barOf(n.nominalPos ?? n.pos); return bar >= 297 && bar <= 298;
  }));

  const ccRules = [];
  for (const [track, d] of Object.entries(p.tracks)) {
    const host = track.split("::")[0];
    const allowed = host === "GTR L" ? new Set([1]) : host === "HARP N" ? new Set([64]) : ["CEL", "SYN"].includes(host) ? new Set() : ["CL a2 AT", "HN a6 AT", "TPT a2 AT", "TRB a2 AT", "TBA AT"].includes(host) ? new Set([1, 11]) : new Set([1, 11, 21]);
    for (const c of d.cc) if (c.cc !== undefined && !allowed.has(c.cc)) ccRules.push(`${track}: CC${c.cc}`);
    if (host === "FL SOLO TP") for (const c of d.cc) if (c.cc === 21 && c.value < 10) ccRules.push(`${track}: flutter accidental ${c.value}`);
  }
  check("cc.mapa_por_patch", ccRules.length === 0, ccRules.slice(0, 20));
  const shortWithout11 = [];
  for (const host of Object.keys(PROFILES)) {
    const d = p.tracks[host]; if (!d) continue;
    const switches = d.notes.filter((n) => n.ks).sort((a, b) => a.pos - b.pos);
    switches.forEach((ks, i) => {
      if (!SHORT_TECHNIQUES.has(ks.switchesTo)) return;
      const end = switches[i + 1]?.pos ?? Infinity;
      if (!d.cc.some((c) => c.cc === 11 && c.pos >= ks.pos - EPS && c.pos < end)) shortWithout11.push(`${host}:${ks.switchesTo}@${ks.pos}`);
    });
  }
  check("cc.CC11_conservado_en_shorts", shortWithout11.length === 0, shortWithout11);
  const flat = [], clones = [], signatures = new Map();
  for (const [track, d] of Object.entries(p.tracks)) {
    const cc1 = d.cc.filter((c) => c.cc === 1).sort((a, b) => a.pos - b.pos);
    if (cc1.length > 8 && new Set(cc1.map((c) => c.value)).size < 4) flat.push(track);
    if (cc1.length > 8) {
      const sig = cc1.map((c) => `${c.pos.toFixed(2)}:${c.value}`).join("|");
      if (signatures.has(sig)) clones.push(`${signatures.get(sig)}=${track}`); else signatures.set(sig, track);
    }
    const ns = d.notes.filter((n) => !n.ks);
    if (ns.length > 5 && new Set(ns.map((n) => n.vel)).size < 2) flat.push(`${track}:velocity`);
  }
  check("interpretacion.sin_carriles_planos", flat.length === 0, flat);
  check("interpretacion.sin_curvas_CC1_clonadas", clones.length === 0, clones);

  const sectionCoverage = [];
  for (const s of sections) {
    const ns = allNotes.filter((n) => !n.ks && (n.nominalPos ?? n.pos) >= p.pos(s.globalStart, 0) - EPS && (n.nominalPos ?? n.pos) < p.pos(s.globalEnd + 1, 0) - EPS);
    const roles = new Set(ns.map((n) => n.role));
    const row = { id: s.id, direction: roles.has("direction"), background: roles.has("background"), bass: roles.has("bass"), movement: roles.has("movement"), response: roles.has("response") || roles.has("countermelody"), transition: sections.find((x) => x.id === s.id)?.name };
    sectionCoverage.push(row);
    if (!row.direction || !row.background || !row.bass) errors.push(`funciones.${s.id}: direction=${row.direction}, background=${row.background}, bass=${row.bass}`);
  }
  checks["funciones.direccion_fondo_bajo_por_seccion"] = { pass: sectionCoverage.every((s) => s.direction && s.background && s.bass), detail: sectionCoverage };

  const chordErrors = [];
  for (const h of harmony.harmony) for (const sym of Array.isArray(h.sym) ? h.sym : [h.sym]) { try { parseChord(sym); } catch (e) { chordErrors.push(`${h.bar}:${sym}:${e.message}`); } }
  check("armonia.386_simbolos_parseables", chordErrors.length === 0, chordErrors);
  const nonChord = [];
  for (const n of allNotes) {
    if (n.ks || n.origin || n.directed || n.role === "transition" || !["background", "bass", "movement", "response", "countermelody", "doubler", "support"].includes(n.role)) continue;
    const nominal = n.nominalPos ?? n.pos, bar = p.timeline.barOf(nominal), h = harmony.harmony[bar - 1];
    const syms = Array.isArray(h.sym) ? h.sym : [h.sym];
    const beat = nominal - p.pos(bar, 0), sym = syms[syms.length > 1 && beat >= p.timeline.barLen(bar) / 2 - EPS ? 1 : 0];
    const ch = parseChord(sym), pc = ((n.pitch % 12) + 12) % 12;
    if (!ch.pcs.includes(pc) && pc !== ch.bass) nonChord.push(`${n.track}:${n.pitch} sobre ${sym} @${p.timeline.fmtPos(nominal)} (${n.role})`);
  }
  check("armonia.notas_generadas_pertenecen_al_acorde", nonChord.length === 0, nonChord.slice(0, 40));
  const lowErrors = [], lowWarnings = [];
  const lowEligible = allNotes.filter((n) => !n.ks && !["TIMP", "CYM 1", "GTR L", "SYN", "HARP N", "CEL"].includes(n.track)
    && !SHORT_TECHNIQUES.has(n.technique));
  for (const h of harmony.harmony) {
    const count = Array.isArray(h.sym) ? h.sym.length : 1, len = p.timeline.barLen(h.bar) / count;
    for (let i = 0; i < count; i++) {
      const at = p.pos(h.bar, i * len) + Math.min(0.05, len * 0.1);
      const low = lowEligible.filter((n) => (n.nominalPos ?? n.pos) <= at && (n.nominalPos ?? n.pos) + (n.nominalLen ?? n.len) > at && n.pitch < 45);
      const pcs = new Set(low.map((n) => n.pitch % 12));
      if (pcs.size >= 3) lowErrors.push(`c.${h.bar}: ${pcs.size} clases bajo 45`);
      for (let a = 0; a < low.length; a++) for (let b = a + 1; b < low.length; b++) {
        const gap = Math.abs(low[a].pitch - low[b].pitch);
        if (gap > 0 && gap < 4) lowErrors.push(`c.${h.bar}: ${low[a].track}/${low[b].track} intervalo ${gap}`);
        else if (gap >= 4 && gap < 7) lowWarnings.push(`c.${h.bar}: ${low[a].track}/${low[b].track} intervalo ${gap}`);
      }
    }
  }
  check("verticalidad.sin_barro_objetivo_bajo_45", lowErrors.length === 0, [...new Set(lowErrors)].slice(0, 30));
  checks["verticalidad.intervalos_4_6_revisar"] = { pass: true, detail: [...new Set(lowWarnings)].slice(0, 30) };

  const tracks = {};
  for (const host of HOST_ORDER) {
    const d = p.tracks[host] || { notes: [], cc: [] }, pitched = d.notes.filter((n) => !n.ks);
    tracks[host] = {
      patch: PATCHES[host], notes: pitched.length, keyswitchesOrStringForce: d.notes.length - pitched.length,
      cc: (midi[host] || []).reduce((s, item) => s + item.cc.length, 0), ccProgrammed: d.cc.length,
      ccByController: objectOf(countBy((midi[host] || []).flatMap((item) => item.cc).filter((c) => c.cc !== undefined), (c) => `CC${c.cc}`)),
      items: midi[host]?.length ?? 0, pitchRange: pitched.length ? [Math.min(...pitched.map((n) => n.pitch)), Math.max(...pitched.map((n) => n.pitch))] : null,
      techniques: [...new Set(pitched.map((n) => n.technique).filter(Boolean))]
    };
  }
  const instrumentTracks = build.tracks.filter((t) => HOST_ORDER.includes(t.name));
  const buses = build.tracks.filter((t) => t.folder === 1);
  check("plantilla.21_hosts_y_6_buses_vacios", instrumentTracks.length === 21 && buses.length === 6 && buses.every((t) => !t.fx?.length && !t.midi?.length));
  check("plantilla.patches_en_build", instrumentTracks.every((t) => t.fx?.length && t.fx.every((f) => f.patch || f.name)));
  check("salida.un_replace_midi_por_host", Object.keys(midi).length === 21 && HOST_ORDER.every((h) => Object.hasOwn(midi, h)));
  const bridgeNotes = Object.values(midi).flatMap((items) => items.flatMap((item) => item.notes));
  const bridgeInvalid = bridgeNotes.filter((n) => !Number.isFinite(n.beat) || n.beat < 0 || !Number.isFinite(n.len) || n.len <= 0 || !Number.isFinite(n.vel));
  check("salida.bridge_sin_eventos_recortados", bridgeInvalid.length === 0, bridgeInvalid.slice(0, 20));
  check("salida.bridge_conserva_todas_las_notas", bridgeNotes.length === allNotes.length, { bridge: bridgeNotes.length, performed: allNotes.length });
  const expectedAbsolute = allNotes.map((n) => ({ track: n.track, pos: n.pos, len: n.len, pitch: n.pitch, vel: n.vel, chan: n.chan ?? 0 }));
  const actualAbsolute = Object.entries(midi).flatMap(([track, items]) => items.flatMap((item) => item.notes.map((n) => ({
    track, pos: p.pos(item.bar, 0) + n.beat, len: n.len, pitch: n.pitch, vel: n.vel, chan: n.chan ?? 0
  }))));
  const remaining = new Map();
  for (const n of actualAbsolute) {
    const key = `${n.track}|${n.pitch}|${n.vel}|${n.chan}`;
    (remaining.get(key) ?? remaining.set(key, []).get(key)).push(n);
  }
  const timingErrors = [];
  for (const [index, a] of expectedAbsolute.entries()) {
    const key = `${a.track}|${a.pitch}|${a.vel}|${a.chan}`, group = remaining.get(key) || [];
    let best = -1, cost = Infinity;
    for (let i = 0; i < group.length; i++) {
      const b = group[i], c = Math.abs(a.pos - b.pos) + Math.abs(a.len - b.len);
      if (c < cost) { cost = c; best = i; }
    }
    const b = best >= 0 ? group[best] : null;
    if (!b || Math.abs(a.pos - b.pos) > 0.00011 || Math.abs(a.len - b.len) > 0.00011) timingErrors.push({ index, expected: a, actual: b });
    else group.splice(best, 1);
  }
  for (const group of remaining.values()) for (const n of group) timingErrors.push({ expected: null, actual: n });
  check("salida.bridge_posiciones_duraciones_absolutas", timingErrors.length === 0, timingErrors.slice(0, 5));
  const bridgeCC = Object.values(midi).flatMap((items) => items.flatMap((item) => item.cc));
  check("salida.bridge_cc_finitos", bridgeCC.every((c) => Number.isFinite(c.beat) && c.beat >= 0 && (c.pb !== undefined ? Number.isFinite(c.pb) : Number.isInteger(c.cc) && Number.isFinite(c.value))));

  warnings.push(...mergeReport.warnings);
  warnings.push("Latencias SSO y curvas CC→dB son hipótesis/perfiles previos hasta calibrar las capturas cargadas.");
  warnings.push("TIMP D=50/A=57/G=55 es provisional y requiere prueba tecla→altura/octava.");
  warnings.push("La calidad sonora, la inteligibilidad temática y el balance real no se validan sin render y escucha humana.");
  return {
    status: errors.length ? "ERROR" : "PASS_STATIC", errors, warnings, checks,
    totals: {
      bars: 386, durationSeconds: duration, duration: "14:58.5", tracks: HOST_ORDER.length,
      sourcePhrases: 60, sourcePitchedNotes: expectedNotes.length, realizedPlacementNotes: actualPlaced.length,
      performedNotes: allNotes.filter((n) => !n.ks).length,
      outputNotesIncludingKeyswitches: allNotes.length,
      cc: bridgeCC.length,
      ccProgrammed: Object.values(p.tracks).reduce((s, d) => s + d.cc.length, 0),
      items: Object.values(midi).reduce((s, items) => s + items.length, 0)
    },
    tracks, sectionCoverage,
    engine: engineReport,
    merge: mergeReport,
    bridge: bridgeReport,
    dedup: dedupReport,
    performedRepairs: performedRepairReport,
    voiceLeading, air, reattacks, diagnostics,
    soundQualityValidated: false
  };
}
