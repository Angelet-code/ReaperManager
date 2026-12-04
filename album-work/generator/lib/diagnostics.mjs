const posOf = (n) => n.nominalPos ?? n.pos;
const lenOf = (n) => n.nominalLen ?? n.len;

const REQUIRED_REATTACKS = [
  ["I.intro", 5], ["I.desarrollo", 39], ["I.desarrollo", 41], ["I.desarrollo", 43],
  ["III.ausencia", 51], ["III.ausencia", 53], ["III.ausencia", 55],
  ["V.retransition", 41], ["V.retransition", 43], ["V.retransition", 45], ["V.retransition", 47]
];
const OFFSET = { I: 0, II: 56, III: 152, IV: 216, V: 306 };

export function validateReattacks(p) {
  const all = Object.values(p.tracks).flatMap((d) => d.notes.filter((n) => !n.ks));
  const errors = [], required = [];
  for (const [section, local] of REQUIRED_REATTACKS) {
    const movement = section.split(".")[0], bar = OFFSET[movement] + local, pos = p.pos(bar, 0);
    const notes = all.filter((n) => n.reattack && Math.abs(posOf(n) - pos) < 0.0001);
    const pass = notes.length > 0;
    required.push({ section, local, globalBar: bar, tracks: [...new Set(notes.map((n) => n.host))], pass });
    if (!pass) errors.push(`${section} c.${local}: falta reataque nominal`);
  }
  // Límites por unidad escrita, no una prohibición genérica de notas largas.
  const windows = [
    { id: "I.intro", start: 1, end: 8, maxBars: 4 },
    { id: "I.desarrollo", start: 37, end: 42, maxBars: 2 },
    { id: "III.ausencia", start: 201, end: 208, maxBars: 2 },
    { id: "V.retransition", start: 346, end: 354, maxBars: 2 }
  ];
  const acoustic = all.filter((n) => n.host && !["TIMP", "CYM 1", "GTR L", "SYN", "HARP N", "CEL"].includes(n.host));
  for (const w of windows) {
    const start = p.pos(w.start, 0), end = p.pos(w.end + 1, 0), maxQn = w.maxBars * 4;
    for (const n of acoustic.filter((n) => posOf(n) >= start - 1e-6 && posOf(n) < end - 1e-6)) {
      const max = w.id.startsWith("III") ? w.maxBars * 3 : maxQn;
      if (lenOf(n) > max + 0.001) errors.push(`${w.id}: nota ${n.host}/${n.pitch} @${posOf(n)} de ${lenOf(n).toFixed(2)} qn > unidad ${max}`);
    }
  }
  const longNotes = acoustic.map((n) => ({ host: n.host, pitch: n.pitch, nominalPos: posOf(n), nominalLen: lenOf(n),
    startFormatted: p.timeline.fmtPos(posOf(n)), endFormatted: p.timeline.fmtPos(posOf(n) + lenOf(n)),
    seconds: p.timeline.secOf(posOf(n) + lenOf(n)) - p.timeline.secOf(posOf(n)), reattack: !!n.reattack }))
    .filter((n) => n.seconds >= 8).sort((a, b) => b.seconds - a.seconds);
  return { required, longNotes, errors, pass: errors.length === 0 };
}

const M01 = [
  { track: "V2 AT::Spiccato", bars: [80, 127, 136, 292, 362], kind: "ostinato corto con reataques; no es una nota sostenida" },
  { track: "V1 PERF", bars: [36, 95, 136], kind: "melodía con múltiples onsets y cambios de arco; escucha, no corte automático" },
  { track: "TPT a2 AT::Long", bars: [363], kind: "los huecos reales R02 de 52/54/56 sustituyen la regla de compás vacío" }
];

export function classifyDiagnostics(engineReport) {
  const matched = [], operational = [];
  for (const line of engineReport.lint) {
    const hit = M01.find((m) => line.startsWith(m.track) && m.bars.some((bar) => line.includes(`c.${bar}`)));
    if (hit) matched.push({ line, track: hit.track, reason: hit.kind }); else operational.push(line);
  }
  return {
    rawLintCount: engineReport.lint.length,
    operational,
    m01: {
      matched, matchedCount: matched.length, expectedKnownCases: 9,
      classification: "diagnóstico/escucha; los casos conocidos no se borran del informe crudo",
      missingKnownCases: "Si un aviso conocido desaparece tras una corrección, no se fuerza su presencia."
    },
    m02: [
      { globalBars: [185], description: "III 34: A3 contra Bb3 en Bbmaj7/D; conservar resolución y revisar claridad" },
      { globalBars: [193], description: "III 42: A3 contra Bb3 en Bbmaj7/D; revisar duplicación antes de subir graves" },
      { globalBars: [210, 211], description: "III 59–60: Eb3 contra D3 en Eb/D; función autorizada, no cambiar el acorde" }
    ],
    i02: {
      status: "TECHNICAL_TEST_REQUIRED",
      hosts: { "V2 AT": "Long CS", "VA AT": "Long CS", "VC AT": "Long", "CB AT": "Long" },
      requirement: "Guardar/seleccionar la articulación inicial o confirmar same-tick en Kontakt; no anticipar ni mover el downbeat.",
      reason: "El orden de inserción y MIDI_Sort no demuestra cómo Kontakt procesa note-ons del mismo PPQ."
    },
    soundQualityValidated: false
  };
}
