// Per track of a perf catalog with trackGroups (e.g. reference-midi/balfe-sso.json): correlation of CC1 and CC11
// while notes sound, their mean difference, CC21 use, and a pooled fit CC1 = k·CC11 + off per group.
// Usage: node scripts/cc-pair-fit.mjs reference-midi/balfe-sso.json
import { readFileSync } from "node:fs";
import { dirname, resolve, basename } from "node:path";

function readSmf(buf) {
  let p = 14; const division = buf.readUInt16BE(12); const tracks = [];
  while (p < buf.length) {
    const id = buf.toString("latin1", p, p + 4); const len = buf.readUInt32BE(p + 4); p += 8; const end = p + len;
    if (id !== "MTrk") { p = end; continue; }
    let tick = 0, status = 0, name = ""; const ev = [];
    const vlq = () => { let v = 0, b; do { b = buf[p++]; v = (v << 7) | (b & 0x7f); } while (b & 0x80); return v; };
    while (p < end) {
      tick += vlq(); let s = buf[p]; if (s & 0x80) p++; else s = status;
      if (s === 0xff) { const t = buf[p++]; const l = vlq(); if (t === 3 && !name) name = buf.toString("latin1", p, p + l).trim(); p += l; continue; }
      if (s === 0xf0 || s === 0xf7) { p += vlq(); continue; }
      status = s; const hi = s & 0xf0; const a = buf[p++]; const b = hi === 0xc0 || hi === 0xd0 ? 0 : buf[p++];
      if (hi === 0x90 && b > 0) ev.push({ tick, on: a }); else if (hi === 0x80 || hi === 0x90) ev.push({ tick, off: a });
      else if (hi === 0xb0) ev.push({ tick, cc: a, v: b });
    }
    p = end; tracks.push({ name, ev });
  }
  return { division, tracks };
}
const corr = (x, y) => { const n = x.length, mx = x.reduce((a, b) => a + b) / n, my = y.reduce((a, b) => a + b) / n;
  let sxy = 0, sx = 0, sy = 0; for (let i = 0; i < n; i++) { sxy += (x[i] - mx) * (y[i] - my); sx += (x[i] - mx) ** 2; sy += (y[i] - my) ** 2; }
  return sx && sy ? sxy / Math.sqrt(sx * sy) : null; };

const catPath = resolve(process.argv[2]); const cat = JSON.parse(readFileSync(catPath, "utf8"));
const byGroup = {};
for (const e of cat.files) {
  const smf = readSmf(readFileSync(resolve(dirname(catPath), e.path)));
  for (const tr of smf.tracks) {
    if (!new RegExp(e.tracks, "i").test(tr.name)) continue;
    const rule = e.trackGroups.find((r) => new RegExp(r.match, "i").test(tr.name)); if (!rule) continue;
    // sample CC1/CC11/CC21 every 1/8 quarter while any note sounds
    let c1 = null, c11 = null, c21 = null, held = 0; const x = [], y = []; let vib = 0, n = 0;
    const step = smf.division / 8; let next = 0;
    for (const ev of tr.ev) {
      while (next < ev.tick) { if (held > 0 && c1 != null && c11 != null) { x.push(c1); y.push(c11); } if (held > 0) { n++; if (c21 != null) vib++; } next += step; }
      if (ev.on != null) held++; else if (ev.off != null) held = Math.max(0, held - 1);
      else if (ev.cc === 1) c1 = ev.v; else if (ev.cc === 11) c11 = ev.v; else if (ev.cc === 21) c21 = ev.v;
    }
    if (x.length < 40) continue;
    const r = corr(x, y); const d = x.reduce((a, v, i) => a + (y[i] - v), 0) / x.length;
    const s1 = Math.sqrt(x.reduce((a, v) => a + (v - x.reduce((p, q) => p + q) / x.length) ** 2, 0) / x.length);
    const s11 = Math.sqrt(y.reduce((a, v) => a + (v - y.reduce((p, q) => p + q) / y.length) ** 2, 0) / y.length);
    (byGroup[rule.group] ||= []).push({ file: basename(e.path), name: tr.name, r, d, s1, s11, vib: n ? vib / n : 0, x, y });
  }
}
const med = (a) => { const s = a.filter((v) => v != null).sort((p, q) => p - q); return s.length ? s[Math.floor(s.length / 2)] : null; };
for (const [g, rows] of Object.entries(byGroup)) {
  console.log(`${g}: ${rows.length} pistas | corr(CC1,CC11) mediana ${med(rows.map((r) => r.r))?.toFixed(2)} | CC11−CC1 mediana ${med(rows.map((r) => r.d))?.toFixed(0)} | sd CC1 ${med(rows.map((r) => r.s1))?.toFixed(0)} sd CC11 ${med(rows.map((r) => r.s11))?.toFixed(0)} | pistas con CC21 ${rows.filter((r) => r.vib > 0.5).length}`);
  // pooled least squares CC1 = k·CC11 + off, over tracks where both lanes move (sd >= 3)
  const X = [], Y = []; for (const r of rows) if (r.s1 >= 3 && r.s11 >= 3) { X.push(...r.y); Y.push(...r.x); }
  if (X.length > 50) {
    const mx = X.reduce((a, b) => a + b) / X.length, my = Y.reduce((a, b) => a + b) / Y.length;
    let sxy = 0, sxx = 0; for (let i = 0; i < X.length; i++) { sxy += (X[i] - mx) * (Y[i] - my); sxx += (X[i] - mx) ** 2; }
    const k = sxy / sxx; const q = (p) => [...X].sort((a, b) => a - b)[Math.floor(p * (X.length - 1))];
    console.log(`   ajuste CC1 = ${k.toFixed(2)}·CC11 ${my - k * mx >= 0 ? "+" : "−"} ${Math.abs(my - k * mx).toFixed(0)} (n=${X.length}, CC11 p10–p90 ${q(0.1)}–${q(0.9)})`);
  }
  console.log("   corr por pista: " + rows.map((r) => (r.r == null ? "–" : r.r.toFixed(2))).join(" "));
}
