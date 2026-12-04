// A string player's vibrato for modelled solo strings (SWAM), opt-in with `vibrato.model: "human"`.
//
// Depth (vibrato.cc, CC1) is ridden through the phrase the way a player's left hand moves:
//   - a phrase starts with little vibrato and opens up into its first long note (SWAM adds its own fade-in);
//   - inside a slur it carries on: a light dip at each finger change, a deeper one on a shift (a leap of a 4th
//     or more), recovering into the note;
//   - long notes bloom to their peak at about 60 % and keep moving (a slow, small undulation, never periodic);
//   - more vibrato with intensity (dynamic, the phrase's longest and highest notes), less in soft passages;
//   - a soft phrase ending lets the vibrato die with the sound; a loud one holds it.
// Rate (vibrato.rate.cc, CC19 in SWAM v3) is set per note: faster with intensity, slower when tender, a little
// different every note, accelerating slightly into the peak of a long note and relaxing at a soft ending.
// Measured on SWAM Violin 3 (Nov 2026, renders + pitch tracking): CC19 0 → 3.0 Hz, 64 → 6.0 Hz, 127 → 8.9 Hz;
// with no CC19 the plugin kept whatever rate it had (the album's violin played at ~3 Hz).
import { clamp } from "../core/util.js";

export function humanVibrato(name, d, cfg, ctx, phrases, D, nextPos) {
  const { timeline: { ms2qn, secs } } = ctx;
  const r = ctx.rng(name, "vibrato");
  const vib = cfg.vibrato, rt = vib.rate;
  const hzToCc = (hz) => clamp((hz - rt.hzAt0) / rt.hzPerStep, 0, 127);
  for (const ph of phrases) {
    const lens = ph.map((e) => secs(e.len, e.pos));
    const longest = Math.max(...lens);
    const top = Math.max(...ph.map((e) => e.notes[0].pitch));
    let level = 0, hzPrev = null;
    ph.forEach((e, i) => {
      const n = e.notes[0], dur = lens[i], dyn = D(e.pos);
      const first = i === 0, last = i === ph.length - 1;
      const prev = ph[i - 1]?.notes[0];
      const slurredIn = !!prev && prev.slur;
      const shift = !!prev && Math.abs(n.pitch - prev.pitch) >= 5;
      const cut = nextPos(e) - 0.01;
      const at = (p) => Math.min(p, cut);
      const pt = (p, v) => d.cc.push({ pos: at(p), cc: vib.cc, value: clamp(v, 0, 127) });
      // how much this note wants: dynamic, the phrase's longest and highest notes sing more
      const weight = 1 + (dur === longest && dur > 0.8 ? 0.12 : 0) + (n.pitch === top ? 0.06 : 0);
      const target = vib.depth * (0.45 + dyn / 150) * weight * (1 + r.rr(0.06));
      const start = first ? target * 0.22 : slurredIn ? level * (shift ? 0.5 : 0.82) : level * 0.7;
      pt(e.pos, start);
      if (dur >= 0.3) {
        const s = (sec) => ms2qn(sec * 1000, e.pos);
        // recover from the start (a shift takes a little longer), bloom, keep moving
        pt(e.pos + Math.min(s(first ? 0.22 : shift ? 0.16 : 0.1), e.len * 0.3), first ? target * 0.38 : target * 0.8);
        const peakAt = e.pos + e.len * 0.6;
        pt(peakAt, target);
        if (dur > 1.2) for (let t = 0.6 + 0.32 / dur; t < 0.92; t += 0.32 / dur) pt(e.pos + e.len * t, target * (1 + r.rr(0.07)));
        const softEnd = last && dyn < 45;
        const endV = softEnd ? target * 0.4 : last ? target * 0.95 : target * 0.9;
        pt(e.pos + e.len * 0.97, endV);
        level = endV;
      } else level = Math.max(start, target * 0.6);

      if (rt?.cc != null) {
        // rate: base, intensity (±), a little different every note
        const k = Math.max(-1, Math.min(1, (dyn - 50) / 45));
        const hz = rt.base + rt.intensity * k + r.rr(rt.jitter);
        const rp = (p, h) => d.cc.push({ pos: at(p), cc: rt.cc, value: hzToCc(h) });
        if (dur >= 0.9) {
          rp(e.pos, (hzPrev ?? hz) * 0.5 + (hz - 0.3) * 0.5);
          rp(e.pos + e.len * 0.6, hz + 0.15);
          rp(e.pos + e.len * 0.97, last && dyn < 45 ? hz - 0.35 : hz);
        } else rp(e.pos, hz);
        hzPrev = hz;
      }
    });
  }
}
