// A player's vibrato drawn with pitch bend, for bowed passages of modelled strings (notes with `stroke`).
// Why: SWAM Cello 3's own vibrato (CC1 depth) is nearly a switch, measured Nov 2026: CC1 0–45 → ±5–7 cents
// (no vibrato), 60 → ±15, 80 → ±17, 100 → ±18, 127 → ±24. Ridden around that threshold it sounded "always the
// same". Here the plugin's vibrato is off (CC1 0) and the left hand is drawn note by note:
//   - long notes start straight for a moment (longer when soft or at a phrase start), then the vibrato opens
//     over ~0.3–0.5 s to the note's width;
//   - width follows intensity: narrow in soft passages, wide on the phrase's peak note;
//   - inside a slur the vibrato carries on from note to note (narrower on short notes); a shift (a leap of a
//     4th or more) stops it just before the change and it restarts on the new note;
//   - rate per note (faster with intensity), starting a little slower and settling, with small cycle-to-cycle
//     irregularity in width and period; a phrase's last note narrows and slows as it fades.
// The phase runs continuously through each phrase. Pitch bend range: o.range semitones (SWAM default 2).
import { clamp } from "../core/util.js";

export function bendVibrato(name, d, cfg, ctx, D) {
  const { timeline: { ms2qn, secs } } = ctx;
  const V = cfg.bowing.vibrato;
  const r = ctx.rng(name, "bendVibrato");
  const perCent = 8192 / (V.range * 100);
  const ns = d.notes.filter((n) => !n.ks && n.stroke !== undefined).sort((a, b) => a.pos - b.pos);
  if (!ns.length) return;
  const p0 = ns[0].pos - 0.05, pEnd = Math.max(...ns.map((n) => n.pos + n.len)) + 0.05;
  // the plugin's own vibrato off over the passage
  d.cc = d.cc.filter((c) => !((c.cc === cfg.vibrato.cc || c.cc === cfg.vibrato.rate?.cc || c.pb !== undefined) && c.pos >= p0 - 1e-6 && c.pos <= pEnd));
  d.cc.push({ pos: p0, cc: cfg.vibrato.cc, value: 0 }, { pos: p0, pb: 0 });
  // phrases (bowPhrase) with their peak note
  const phrases = new Map();
  for (const n of ns) (phrases.get(n.bowPhrase) ?? phrases.set(n.bowPhrase, []).get(n.bowPhrase)).push(n);
  for (const ph of phrases.values()) {
    const peakDyn = Math.max(...ph.map((n) => D(n.pos)));
    const longest = Math.max(...ph.map((n) => secs(n.len, n.pos)));
    let phase = r.rr(Math.PI), width = 0;
    ph.forEach((n, i) => {
      const prev = ph[i - 1], next = ph[i + 1];
      const t1 = next ? Math.min(n.pos + n.len, next.pos) : n.pos + n.len;
      const dur = secs(t1 - n.pos, n.pos);
      const dyn = D(n.pos), k = Math.max(-1, Math.min(1, (dyn - 50) / 35));
      const peak = dyn >= peakDyn - 2 && dur > 0.6 || dur === longest && dur > 1;
      const target = Math.max(4, V.width + V.widthPerK * k + (peak ? V.peakExtra : 0) + r.rr(V.widthJitter));
      const shiftIn = prev && Math.abs(n.pitch - prev.pitch) >= 5;
      const slurredIn = prev && prev.slur && Math.abs(prev.pos + prev.len - n.pos) < 0.3;
      const shiftOut = next && Math.abs(next.pitch - n.pitch) >= 5;
      const last = !next;
      const rate = V.rate + V.ratePerK * k + r.rr(V.rateJitter);
      // the shape of the width in this note (seconds from its start)
      const straight = dur < 0.3 ? 0 : !slurredIn || shiftIn ? (i === 0 ? V.delay.phrase : V.delay.attack) * (dyn < 45 ? 1.3 : 1) * (1 + r.rr(0.2)) : 0;
      const from = dur < 0.3 ? width * 0.7 : !slurredIn || shiftIn ? 0 : width * 0.6;
      const goal = dur < 0.3 ? Math.max(from, target * 0.5) : target;
      const open = dur < 0.3 ? 0.05 : V.open * (1 + r.rr(0.25));
      const widthAt = (s) => {
        let w = s < straight ? from * 0.3 : from + (goal - from) * Math.min(1, (s - straight) / open);
        if (last && dur > 0.8) w *= 1 - 0.55 * Math.max(0, (s / dur - 0.6) / 0.4); // a fading phrase end
        if (shiftOut && slurredOut(n)) w *= Math.max(0, Math.min(1, (dur - s) / V.shiftStop)); // stop before a shift
        return w;
      };
      // draw it: a point every V.stepMs, with cycle-to-cycle irregularity
      const step = ms2qn(V.stepMs, n.pos);
      let wobble = 1, per = 1;
      let lastS = 0;
      for (let p = n.pos; p < t1 - 1e-6; p += step) {
        const s = secs(p - n.pos, n.pos);
        const f = (rate - (s < 0.4 ? V.rateSettle * (1 - s / 0.4) : 0) - (last && s / dur > 0.6 ? V.rateFade : 0)) * per;
        phase += 2 * Math.PI * f * (s - lastS);
        lastS = s;
        if (phase > 2 * Math.PI) { phase -= 2 * Math.PI; wobble = 1 + r.rr(V.cycleJitter); per = 1 + r.rr(V.cycleJitter * 0.5); }
        const cents = widthAt(s) * wobble * Math.sin(phase);
        d.cc.push({ pos: p, pb: Math.round(clamp(cents * perCent, -8191, 8191, true)) });
      }
      width = widthAt(dur);
      // a rest after the note: the hand stops
      if (!next || next.pos - (n.pos + n.len) > 0.1) { d.cc.push({ pos: n.pos + n.len, pb: 0 }); width = 0; }
    });
  }
  d.cc.push({ pos: pEnd, pb: 0 });
}
const slurredOut = (n) => !!n.slur;
