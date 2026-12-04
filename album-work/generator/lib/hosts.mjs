// Plantilla cerrada de 03-orquestacion.md. Las fuentes por técnica son internas al motor;
// merge.mjs las fusiona antes de crear los comandos replace_midi.

export const HOST_ORDER = [
  "FL SOLO TP", "FL a2 AT", "OB a2 AT", "CL a2 AT", "BSN a2 AT",
  "HN a6 AT", "TPT a2 AT", "TRB a2 AT", "TBA AT", "TIMP", "CYM 1",
  "HARP N", "CEL", "V1 PERF", "V1 AT", "V2 AT", "VA AT", "VC AT", "CB AT",
  "GTR L", "SYN"
];

export const PATCHES = {
  "FL SOLO TP": "SSO - Flute Solo - Total Performance",
  "FL a2 AT": "SSO - Flutes a2 - All techniques",
  "OB a2 AT": "SSO - Oboes a2 - All techniques",
  "CL a2 AT": "SSO - Clarinets a2 - All techniques",
  "BSN a2 AT": "SSO - Bassoons a2 - All techniques",
  "HN a6 AT": "SSO - Horns a6 - All techniques",
  "TPT a2 AT": "SSO - Trumpets a2 - All techniques",
  "TRB a2 AT": "SSO - Tenor Trombones a2 - All techniques",
  "TBA AT": "SSO - Tuba Solo - All techniques",
  TIMP: "SSO - Timpani",
  "CYM 1": "Symphony Series - Cymbal 1",
  "HARP N": "SSO - Harp - Normale",
  CEL: "SSO - Celeste",
  "V1 PERF": "SSO - Violins 1 - Performance",
  "V1 AT": "SSO - Violins 1 - All techniques",
  "V2 AT": "SSO - Violins 2 - All techniques",
  "VA AT": "SSO - Violas - All techniques",
  "VC AT": "SSO - Celli - All techniques",
  "CB AT": "SSO - Basses - All techniques",
  "GTR L": "VST3:Ample Guitar L (Ample Sound)",
  SYN: "ReaSynth"
};

export const PROFILES = {
  "FL a2 AT": ["flutes", "flutes-short"], "OB a2 AT": ["oboes", "oboes-short"],
  "CL a2 AT": ["clarinets", "clarinets-short"], "BSN a2 AT": ["bassoons", "bassoons-short"],
  "HN a6 AT": ["horns", "horns-short"], "TPT a2 AT": ["trumpets", "trumpets-short"],
  "TRB a2 AT": ["trombones", "trombones-short"], "TBA AT": ["tuba", "tuba-short"],
  "V1 AT": ["violins-1", "violins-1-short"], "V2 AT": ["violins-2", "violins-2-short"],
  "VA AT": ["violas", "violas-short"], "VC AT": ["celli", "celli-short"],
  "CB AT": ["basses", "basses-short"]
};

// Solo el vocabulario autorizado por 03; el índice es la tecla MIDI, no UACC.
export const KEYSWITCHES = {
  "V1 AT": { Long: 0, "Long CS": 1, "Marcato Attack": 7, Spiccato: 8, Pizzicato: 15 },
  "V2 AT": { Long: 0, "Long CS": 1, "Marcato Attack": 6, Spiccato: 7, Pizzicato: 14, Tremolo: 21 },
  "VA AT": { Long: 0, "Long CS": 1, "Marcato Attack": 6, Spiccato: 7, Pizzicato: 14, Tremolo: 21 },
  "VC AT": { Long: 0, "Long CS": 1, Spiccato: 7 },
  "CB AT": { Long: 0, Spiccato: 5, Pizzicato: 11 },
  "FL a2 AT": { Long: 0, Marcato: 6, Tenuto: 7, Staccato: 8 },
  "OB a2 AT": { Long: 0, Marcato: 2, Staccato: 3 },
  "CL a2 AT": { Long: 0, Tenuto: 3, Staccato: 4 },
  "BSN a2 AT": { Long: 0, Tenuto: 4, Staccato: 5 },
  "HN a6 AT": { Long: 0, "Long Cuivre": 1, Marcato: 2, Tenuto: 3, Staccato: 4 },
  "TPT a2 AT": { Long: 0, Marcato: 2, Tenuto: 3 },
  "TRB a2 AT": { Long: 0, "Long Cuivre": 1, Marcato: 2, Tenuto: 3 },
  "TBA AT": { Long: 0, Marcato: 2, Tenuto: 3 },
  TIMP: { hit: 0, roll: 2 }
};

export const SHORT_TECHNIQUES = new Set(["Spiccato", "Pizzicato", "Staccato", "Marcato Attack", "Marcato"]);
export const isShort = (technique) => SHORT_TECHNIQUES.has(technique);
export const sourceName = (host, technique) => `${host}::${technique}`;
export const isSource = (name) => name.includes("::");

const shortOverrides = {
  humanize: { ms: 6 },
  expression: { cc: 11, hairpin: { center: 102, perDyn: 0.24, floor: 86 } },
  velocity: { offset: 0, jitter: 4, keepJitter: 1, minLenQn: 0.06 },
  trim: { method: "cc11-and-velocity", cc11Floor: 86, velPerDb: 3 }
};

export function declaration(host, technique) {
  if (host === "V1 PERF") return { profile: "spitfire-sso/violins-1-legato", overrides: { dynamics: { layerMap: [1, 0] } } };
  if (host === "FL SOLO TP") return {
    profile: "spitfire-sso/flutes", style: "sampled-legato", instrument: "flute", ensemble: false,
    overrides: {
      range: { practical: [62, 93], full: [59, 98] },
      dynamics: { layerMap: [1, 0] },
      vibrato: { cc: 21, scale: 1, onset: 0.6 },
      latency: { attackMs: 60, slurMs: 55, jitterMs: 7, status: "A" },
      legato: { mode: "overlap-mono", overlapMs: 40, releaseGapMs: 30, staccatoGapMs: 120 },
      velocity: { attack: { base: 8, perDyn: 0 }, slurMap: { fast: 66, mid: 58, slow: 50, slowLeap: 42, fastSec: 0.22, midSec: 0.45, jitter: 4, leapJitter: 3 } }
    }
  };
  if (PROFILES[host]) {
    const short = isShort(technique);
    return {
      profile: `spitfire-sso/${PROFILES[host][short ? 1 : 0]}`,
      overrides: { ...(short ? shortOverrides : { release: { cc: null } }), dynamics: { layerMap: [1, 0] } }
    };
  }
  if (host === "GTR L") return {
    profile: "ample/guitar-l", stamina: false,
    overrides: {
      humanize: { ms: 0 }, expression: { cc: null },
      velocity: { offset: 0, jitter: 0, keepJitter: 0, minLenQn: 0.03 }
    }
  };
  if (host === "SYN") return {
    profile: "reaper/reasynth", stamina: false,
    overrides: {
      range: { practical: [60, 96], full: [55, 100] }, humanize: { ms: 0 },
      expression: { cc: null }, velocity: { offset: 0, jitter: 0, keepJitter: 0, minLenQn: 0.05 }
    }
  };
  if (host === "HARP N") return {
    style: "sampled-short", instrument: "harp", family: "harp", stamina: false,
    overrides: {
      range: { practical: [36, 96], full: [23, 104] }, humanize: { ms: 0 }, expression: { cc: null },
      velocity: { offset: 0, jitter: 0, keepJitter: 1, minLenQn: 0.08 }
    }
  };
  if (host === "CEL") return {
    style: "sampled-short", instrument: "celesta", family: "keyboards", stamina: false,
    overrides: {
      range: { practical: [48, 96], full: [34, 103] }, humanize: { ms: 0 }, expression: { cc: null },
      velocity: { offset: 0, jitter: 0, keepJitter: 0, minLenQn: 0.1 }
    }
  };
  if (host === "TIMP") return {
    style: "percussion", instrument: "timpani", stamina: false,
    overrides: {
      range: { practical: [47, 75], full: [47, 75] }, humanize: { ms: 0 },
      velocity: { jitter: 0, keepJitter: 0 },
      keyswitches: { mode: "latch", leadQn: 0.05, len: 0.1, vel: 100, map: KEYSWITCHES.TIMP, status: "D" }
    }
  };
  if (host === "CYM 1") return {
    profile: "symphony-series/cymbal-1", stamina: false,
    overrides: { humanize: { ms: 0 }, velocity: { jitter: 0, keepJitter: 0 } }
  };
  throw new Error(`Sin declaración: ${host}/${technique}`);
}

export const RANGES = {
  "FL SOLO TP": [62, 93], "FL a2 AT": [62, 93], "OB a2 AT": [60, 86], "CL a2 AT": [50, 86],
  "BSN a2 AT": [36, 70], "HN a6 AT": [41, 74], "TPT a2 AT": [55, 81], "TRB a2 AT": [40, 70],
  "TBA AT": [28, 55], "V1 PERF": [55, 93], "V1 AT": [55, 93], "V2 AT": [55, 91],
  "VA AT": [48, 84], "VC AT": [36, 76], "CB AT": [28, 50], "GTR L": [40, 84],
  "SYN": [60, 96], "HARP N": [36, 96], "CEL": [48, 96]
};

export const GROUPS = [
  { name: "WOODWINDS", color: "#6fb36f", tracks: ["FL SOLO TP", "FL a2 AT", "OB a2 AT", "CL a2 AT", "BSN a2 AT"] },
  { name: "BRASS", color: "#d9a23a", tracks: ["HN a6 AT", "TPT a2 AT", "TRB a2 AT", "TBA AT"] },
  { name: "PERCUSSION", color: "#8a8a8a", tracks: ["TIMP", "CYM 1"] },
  { name: "COLOUR", color: "#c58fe0", tracks: ["HARP N", "CEL"] },
  { name: "STRINGS", color: "#c85a5a", tracks: ["V1 PERF", "V1 AT", "V2 AT", "VA AT", "VC AT", "CB AT"] },
  { name: "SUPPORT", color: "#5c6fbd", tracks: ["GTR L", "SYN"] }
];

export function buildTracks() {
  const out = [];
  for (const group of GROUPS) {
    out.push({ name: group.name, color: group.color, folder: 1, volume_db: 0, fx: [] });
    group.tracks.forEach((name, i) => {
      let fx;
      if (name === "GTR L") fx = [{ name: PATCHES[name], params: {
        "S-Auto Mod Tog": 0, "Auto Legato": 0, "Cycle Plus Tog": 1, "Play Mode": 0,
        "M-Start Time": 0.4, "M-Release Time": 0.02
      } }];
      else if (name === "SYN") fx = [{ name: "ReaSynth" }];
      else fx = [{ patch: PATCHES[name] }];
      out.push({ name, color: group.color, folder: i === group.tracks.length - 1 ? -1 : 0, volume_db: 0, fx });
    });
  }
  return out;
}
