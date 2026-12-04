// Bowing for modelled solo strings (SWAM), for passages whose notes carry bow strokes (`stroke`, `bow`): the
// score says which notes share a bow (slurs) and where the bow changes; this layer plays it as a cellist would.
//   - Bow direction alternates stroke by stroke; a phrase starts down-bow unless marked up (pickups go up).
//     SWAM chooses the direction itself and only takes "Bow Start" for the first stroke after a silence, so
//     each phrase sets Bow Start just before it.
//   - Weight of the bow: a down-bow starts heavy at the frog and lightens towards the tip; an up-bow starts
//     light and grows. The bow speed (Expression, CC11) follows that inside the stroke.
//   - Bow changes inside a phrase are near-seamless (a short gap, a soft attack velocity, a small dip in speed);
//     the first stroke after a rest starts softer still. Peaks of the phrase take a little more attack.
//   - Bow pressure follows the dynamic, bites a little at the start of each detached stroke and eases at a
//     phrase end; the bow moves towards the fingerboard in soft passages and towards the bridge as it grows.
// Pressure, position and Bow Start are plugin parameters, not CC: they are returned in d.automation as
// { param, pos, value } (normalised) and written by the generator as envelopes.
import { clamp } from "../core/util.js";

export function bowStrokes(ns) {
  // strokes: consecutive notes with the same stroke id; phrases: strokes separated by rests
  const strokes = [];
  for (const n of ns) {
    if (n.stroke === undefined) continue;
    const last = strokes.at(-1);
    if (last && last.id === n.stroke) last.notes.push(n);
    else strokes.push({ id: n.stroke, notes: [n], phrase: n.bowPhrase, mark: n.bow });
  }
  return strokes;
}

// before the modeled performance: lengths of the bow changes and attack velocities
export function prepareBowing(ns, cfg) {
  const B = cfg.bowing;
  const strokes = bowStrokes(ns);
  strokes.forEach((s, i) => {
    const prev = strokes[i - 1];
    s.first = !prev || prev.phrase !== s.phrase;
    s.notes.forEach((n, k) => {
      n.slur = k < s.notes.length - 1;
      if (k === 0) n.bowAttack = s.first ? "phrase" : "change";
    });
    // a bow change is near-seamless: the stroke ends just before the next one (the modeled style cuts the gap)
    const nx = strokes[i + 1];
    if (nx && nx.phrase === s.phrase) s.notes.at(-1).gapMs = B.changeGapMs;
  });
  return strokes;
}

// after the modeled performance: velocities of the strokes, stroke shape on the expression, parameter lanes
export function playBowing(name, d, cfg, ctx, D) {
  const { secs, ms2qn } = ctx.timeline;
  const B = cfg.bowing, exCc = cfg.expression.cc;
  const r = ctx.rng(name, "bowing");
  const ns = d.notes.filter((n) => !n.ks).sort((a, b) => a.pos - b.pos);
  const strokes = bowStrokes(ns);
  if (!strokes.length) return;
  const auto = (d.automation ??= []);
  let dir = "d", phrase = null;
  const peakOf = new Map();
  for (const s of strokes) {
    const p = s.phrase;
    const top = Math.max(...s.notes.map((n) => D(n.pos)));
    if (!peakOf.has(p) || top > peakOf.get(p)) peakOf.set(p, top);
  }
  strokes.forEach((s, i) => {
    const first = s.notes[0], last = s.notes.at(-1);
    const p0 = first.pos, p1 = last.pos + last.len, len = p1 - p0;
    if (s.phrase !== phrase) {
      phrase = s.phrase;
      dir = s.mark === "u" ? "u" : "d";
      // Bow Start for the first stroke of the phrase, set in the silence before it
      auto.push({ param: B.start.param, pos: Math.max(0, p0 - ms2qn(250, p0)), value: dir === "u" ? B.start.up : B.start.down, step: true });
    } else dir = dir === "d" ? "u" : "d";
    s.dir = dir;
    const dyn = D(p0), peak = peakOf.get(s.phrase);
    const atPeak = s.notes.some((n) => D(n.pos) >= peak - 1);
    // attack: soft at a phrase start, a little firmer at a bow change, a touch more on the phrase's peak
    const v = B.velocity;
    first.vel = clamp((s.notes[0].bowAttack === "phrase" ? v.phrase : v.change) + dyn * v.perDyn + (atPeak ? v.peak : 0) + r.rr(v.jitter));
    // stroke shape on the bow speed: down-bow heavy → light, up-bow light → growing
    const [a0, a1] = dir === "d" ? B.shape.down : B.shape.up;
    for (const c of d.cc) {
      if (c.cc !== exCc || c.pos < p0 - 0.01 || c.pos > p1 + 0.01) continue;
      const x = Math.min(1, Math.max(0, (c.pos - p0) / Math.max(0.1, len)));
      c.value = clamp(c.value + a0 + (a1 - a0) * x, 0, 127);
    }
    // pressure: the dynamic, a bite at the start of a detached stroke, eased at the phrase end
    const P = B.pressure, base = (q) => P.base + (D(q) - 50) * P.perDyn;
    const endOfPhrase = !strokes[i + 1] || strokes[i + 1].phrase !== s.phrase;
    auto.push({ param: P.param, pos: p0, value: base(p0) + (s.notes[0].bowAttack === "phrase" ? P.bite * 0.5 : P.bite) });
    auto.push({ param: P.param, pos: p0 + Math.min(ms2qn(P.biteMs, p0), len * 0.3), value: base(p0) });
    if (secs(len, p0) > 1.2) auto.push({ param: P.param, pos: p0 + len * 0.6, value: base(p0 + len * 0.6) + (atPeak ? P.peak : 0) });
    auto.push({ param: P.param, pos: p1 - Math.min(ms2qn(120, p1), len * 0.2), value: base(p1) - (endOfPhrase ? P.ease : 0) });
    // contact point: towards the fingerboard when soft, towards the bridge with intensity
    const X = B.position;
    auto.push({ param: X.param, pos: p0, value: X.base + (dyn - 50) * X.perDyn });
    if (secs(len, p0) > 1.2) auto.push({ param: X.param, pos: p0 + len * 0.6, value: X.base + (D(p0 + len * 0.6) - 50) * X.perDyn });
  });
  // the plugin defaults before and after the bowed passage (an envelope holds its first and last values)
  const start = Math.max(0, strokes[0].notes[0].pos - 2);
  const end = Math.max(...strokes.map((s) => s.notes.at(-1).pos + s.notes.at(-1).len)) + 0.5;
  for (const [P, v] of [[B.pressure, B.pressure.default], [B.position, B.position.default]]) auto.push({ param: P.param, pos: start, value: v }, { param: P.param, pos: end, value: v });
  auto.push({ param: B.start.param, pos: start, value: B.start.down, step: true }, { param: B.start.param, pos: end, value: B.start.down, step: true });
  for (const a of auto) if (!a.step) a.value = Math.min(1, Math.max(0, a.value));
}
