import { readFileSync } from "node:fs";
import { PROFILES, sourceName } from "./hosts.mjs";

export function loadArchitecture() {
  const read = (name) => JSON.parse(readFileSync(new URL(`../../${name}`, import.meta.url), "utf8"));
  const harmony = read("01-armonia.json");
  const melodies = read("02-melodias.json");
  const tempo = harmony.movements.map((m) => ({
    bar: m.globalStart, bpm: m.tempo.equivalentQuarterBpm ?? m.tempo.bpm,
    num: Number(m.meter.split("/")[0]), den: Number(m.meter.split("/")[1])
  }));
  const sections = harmony.sections.map((s) => ({
    ...s, bar: s.globalStart, end: s.globalEnd + 1,
    name: `${harmony.movements[s.movement - 1].id} ${s.localStart}–${s.localEnd} · ${s.name}`,
    vib: Math.round(30 + s.tension.peak * 5)
  }));
  return { harmony, melodies, tempo, sections };
}

export function trackFor(host, technique) {
  return PROFILES[host] || host === "TIMP" ? sourceName(host, technique) : host;
}

export function rowsFor(harmony, section, timeline) {
  const out = [];
  for (const h of harmony.harmony.filter((x) => x.bar >= section.globalStart && x.bar <= section.globalEnd)) {
    const syms = Array.isArray(h.sym) ? h.sym : [h.sym];
    const len = timeline.barLen(h.bar) / syms.length;
    syms.forEach((sym, i) => out.push({
      ...h, sym, localBar: h.localBar, len, beat: i * len,
      pos: timeline.pos(h.bar, i * len), section: section.id
    }));
  }
  return out;
}

const one = (host, technique = "Long", role = "direction") => [{ host, technique, role }];
const both = (a, ta, b, tb, roleB = "response") => [
  { host: a, technique: ta, role: "direction" }, { host: b, technique: tb, role: roleB }
];

// Reparte las líneas compuestas en los límites de frase de 02/03. No transpone ni repara notas aquí.
export function routeLayer(phrase, bar, lead) {
  if (lead.includes("GTR")) return one("GTR L", "Sustain", "direction");
  switch (phrase) {
    case "I_intro_contorno": return one(bar <= 4 ? "FL SOLO TP" : "CL a2 AT", bar <= 4 ? "Total Performance" : "Long");
    case "I_A_llamada": return one([9, 10, 13, 14].includes(bar) ? "FL SOLO TP" : "CL a2 AT", [9, 10, 13, 14].includes(bar) ? "Total Performance" : "Long");
    case "I_Aprima_respuesta": return one(bar <= 20 ? "OB a2 AT" : "V1 PERF", bar <= 20 ? "Long" : "Performance");
    case "I_B_orquesta_29_36": return one("V1 PERF", "Performance");
    case "I_desarrollo_37_44": {
      const host = bar <= 38 ? "FL a2 AT" : bar <= 40 ? "OB a2 AT" : bar <= 42 ? "CL a2 AT" : bar === 43 ? "FL a2 AT" : "OB a2 AT";
      return one(host, "Long");
    }
    case "I_retrans_45_48": return one("V1 AT", "Marcato Attack");
    case "I_A2_apertura": return one("V1 PERF", "Performance");
    case "II_intro_carrera": return lead.includes("sin HN") ? [] : one("HN a6 AT", "Long");
    case "II_A_periodo_1":
      if ([9, 10, 13, 14].includes(bar)) return one("HN a6 AT", "Long");
      return one(bar % 2 ? "FL a2 AT" : "OB a2 AT", "Long");
    case "II_A_periodo_2":
      if (bar <= 18) return one("HN a6 AT", "Long");
      if (bar <= 20) return one("V1 PERF", "Performance");
      return one(bar === 21 ? "FL a2 AT" : bar === 22 || bar === 24 ? "OB a2 AT" : "CL a2 AT", "Long");
    case "II_Aprima_colectiva": case "II_A2_afirmacion": case "II_climax_81_88": return one("V1 PERF", "Performance");
    case "II_B_paisaje": {
      if (bar <= 44) return one("CL a2 AT", "Long");
      if (bar <= 46) return one("GTR L", "Sustain");
      if (bar <= 48) return one("VC AT", "Long");
      if (bar <= 52) return one(bar % 2 ? "FL a2 AT" : "OB a2 AT", "Long");
      return one("HN a6 AT", "Long");
    }
    case "II_desarrollo_obstaculo": {
      const host = bar <= 58 ? "FL a2 AT" : bar <= 60 ? "OB a2 AT" : bar <= 64 ? "V1 PERF" : bar <= 66 ? "OB a2 AT" : "CL a2 AT";
      return one(host, host === "V1 PERF" ? "Performance" : "Long");
    }
    case "II_retrans_69_72": return one("V1 PERF", "Performance");
    case "II_TPT_reduccion_81_88": return one("TPT a2 AT", "Marcato");
    case "II_coda_rota": {
      if (bar === 89) return one("VA AT", "Long CS");
      if (bar <= 94) return one("VC AT", "Long CS");
      return both("BSN a2 AT", "Long", "HN a6 AT", "Long", "direction");
    }
    case "III_A_lo_que_queda": return one("VC AT", "Long CS");
    case "III_recuerdo_respuesta_13_16": return one(bar <= 14 ? "OB a2 AT" : "V1 PERF", bar <= 14 ? "Long" : "Performance");
    case "III_Aprima_rota": return one(bar <= 20 ? "VA AT" : bar === 23 ? "V1 PERF" : "OB a2 AT", bar <= 20 ? "Long CS" : bar === 23 ? "Performance" : "Long");
    case "III_desarrollo_coste": return one(bar <= 28 ? "VA AT" : bar <= 32 ? "VC AT" : "CL a2 AT", bar <= 28 ? "Long CS" : "Long");
    case "III_crisis_aumentada_37_44": case "III_crisis_M3_45_48": return one("V1 PERF", "Performance");
    case "III_crisis_M2_roto_45_47": return one("HN a6 AT", "Long");
    case "III_ausencia_49_56": return one("V1 AT", "Long CS");
    case "III_eleccion_57_64": return one("OB a2 AT", "Long");
    case "IV_consecuencia_1_8": return one("VC AT", "Long CS");
    case "IV_decision_9_20": {
      if (bar <= 12) return one("HN a6 AT", "Long");
      if (bar <= 14) return one("OB a2 AT", "Long");
      if (bar <= 16) return one("VC AT", "Long");
      return both("V1 PERF", "Performance", "CL a2 AT", "Long", "direction");
    }
    case "IV_A_identidad_doria": return one("V1 PERF", "Performance");
    case "IV_desarrollo_peso_compartido": return one(bar <= 40 ? "VA AT" : bar <= 44 ? "VC AT" : bar <= 48 ? "CL a2 AT" : "HN a6 AT", "Long");
    case "IV_recon_M3_53_56": case "IV_recon_M2_61_64": return one("V1 PERF", "Performance");
    case "IV_recon_M1_57_60": return one(bar <= 58 ? "OB a2 AT" : "CL a2 AT", "Long");
    case "IV_recon_super_M1_65_68": {
      const v1 = { host: "V1 PERF", technique: "Performance", role: "direction" };
      return bar <= 66 ? [...[v1], ...one("OB a2 AT", "Long", "doubler")] : [...[v1], ...one("CL a2 AT", "Long", "doubler")];
    }
    case "IV_recon_super_M2_65_68": return one("HN a6 AT", "Long");
    case "IV_climax_expo_69_76": return bar === 76 ? both("V1 PERF", "Performance", "FL a2 AT", "Long", "doubler") : one("V1 PERF", "Performance");
    case "IV_climax_M1_aumentado_77_82": return lead.startsWith("FL") ? one("FL a2 AT", "Long", "doubler") : one("V1 PERF", "Performance");
    case "IV_climax_M2_77_82": return one("HN a6 AT", bar >= 81 ? "Long Cuivre" : "Long");
    case "IV_TPT_reduccion_77_82": return one("TPT a2 AT", "Marcato");
    case "IV_liberacion_83_90": return one(bar <= 86 ? "CL a2 AT" : "OB a2 AT", "Long");
    case "V_intro_cielo": return one(bar <= 6 ? "FL SOLO TP" : "HN a6 AT", bar <= 6 ? "Total Performance" : "Long");
    case "V_A_regreso_1": case "V_A_regreso_2": return lead.startsWith("HN") ? one("HN a6 AT", "Long", "countermelody") : one("V1 PERF", "Performance");
    case "V_B_hogar_abierto": return one(bar <= 28 ? "CL a2 AT" : bar <= 32 ? "OB a2 AT" : bar <= 36 ? "VA AT" : bar <= 38 ? "CL a2 AT" : "OB a2 AT", "Long");
    case "V_retrans_M1_41_48": return one("V1 PERF", "Performance");
    case "V_retrans_M2_41_48": return one("HN a6 AT", "Long", "countermelody");
    case "V_A2_cielo_compartido": return lead.startsWith("HN") ? one("HN a6 AT", "Long", "countermelody") : one("V1 PERF", "Performance");
    case "V_climax_57_64": return lead.startsWith("HN") ? one("HN a6 AT", "Long", "countermelody") : both("V1 PERF", "Performance", "FL a2 AT", "Long", "doubler");
    case "V_coda_respuesta_orquesta_69_72": return both("V1 PERF", "Performance", "CL a2 AT", "Long", "direction");
    case "V_coda_final_73_80": {
      if (lead.startsWith("HN")) return one("HN a6 AT", "Long", "response");
      if (lead.startsWith("FL")) return [...one("FL a2 AT", "Long", "doubler"), ...one("OB a2 AT", "Long", "doubler")];
      return one("V1 PERF", "Performance");
    }
    case "V_TPT_reduccion_49_56": case "V_TPT_reduccion_57_64": case "V_TPT_reduccion_73_80": return one("TPT a2 AT", "Long");
    default:
      if (lead.startsWith("V1 PERF director") || lead === "V1 PERF") return one("V1 PERF", "Performance");
      if (lead.startsWith("GTR")) return one("GTR L", "Sustain");
      throw new Error(`Sin ruta para ${phrase} ${bar}: ${lead}`);
  }
}

export function writePlacements(p, melodies) {
  const ledger = [];
  const coverage = new Map();
  const sequences = new Map();
  for (const movement of melodies.movements) {
    const themes = new Map(movement.themes.map((t) => [t.id, t]));
    for (const placement of movement.placements) {
      for (const layer of placement.layers) {
        const theme = themes.get(layer.phrase);
        if (!theme) throw new Error(`Frase inexistente: ${layer.phrase}`);
        const a = layer.startBar ?? placement.startBar, b = layer.endBar ?? placement.endBar;
        const tr = layer.transposition ?? 0;
        theme.notes.forEach(([sourcePitch, len, opts = {}], sourceIndex) => {
          const localBar = opts.bar;
          if (sourcePitch === null || localBar < a || localBar > b) return;
          const routes = routeLayer(theme.id, localBar, layer.lead);
          for (const route of routes) {
            const pitch = sourcePitch + tr;
            const global = movement._globalOffset + localBar - 1;
            const track = trackFor(route.host, route.technique);
            const n = p.noteAt(track, p.pos(global, opts.beat), len, pitch, {
              chan: opts.string ? opts.string - 1 : undefined,
              keep: route.host === "GTR L",
              technique: route.technique, role: route.role,
              line: route.host !== "GTR L", sourceIndex,
              origin: { phrase: theme.id, placement: placement.section, layer: layer.variation, movement: movement.id, localBar, beat: opts.beat, transposition: tr, sourcePitch }
            });
            n.track = track; n.host = route.host;
            n.nominalPos = n.pos; n.nominalLen = n.len;
            if (route.host === "GTR L") n.guitar = { ...opts };
            ledger.push({ track, host: route.host, technique: route.technique, role: route.role, phrase: theme.id, sourceIndex, movement: movement.id, localBar, globalBar: global, beat: opts.beat, sourcePitch, pitch, len, transposition: tr });
            (sequences.get(track) ?? sequences.set(track, []).get(track)).push(n);
            const key = `${theme.id}/${sourceIndex}`;
            coverage.set(key, (coverage.get(key) ?? 0) + 1);
          }
        });
      }
    }
  }
  // Legato se decide dentro de cada asignación, no a través de un relevo de instrumento.
  for (const ns of sequences.values()) {
    ns.sort((a, b) => a.nominalPos - b.nominalPos || a.pitch - b.pitch);
    ns.forEach((n, i) => {
      const prev = ns[i - 1], next = ns[i + 1];
      n.start = !prev || prev.nominalPos + prev.nominalLen < n.nominalPos - 1e-6;
      n.slur = !!next && next.nominalPos <= n.nominalPos + n.nominalLen + 1e-6;
    });
  }
  return { ledger, coverage, sequences };
}

export function prepareMovements(melodies, harmony) {
  for (const movement of melodies.movements) {
    const hm = harmony.movements.find((m) => m.id === movement.id);
    movement._globalOffset = hm?.globalStart;
    if (!Number.isFinite(movement._globalOffset)) throw new Error(`Movimiento sin offset: ${movement.id}`);
  }
}
