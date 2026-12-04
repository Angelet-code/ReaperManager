// trackItems() reserva 0,3 qn para ataques anticipados, pero un keyswitch puede quedar completo antes
// del límite y terminar con longitud negativa al recortarlo. Reasignamos esos eventos al item anterior,
// conservando posición y duración absolutas. No se alteran alturas, velocities ni controles.
export function repairEarlyEvents(midi, tracks, timeline) {
  const report = { movedEvents: 0, byTrack: {}, unresolved: [] };
  for (const [track, items] of Object.entries(midi)) {
    const used = new Set();
    if (items.length) {
      const first = items[0], p0 = timeline.pos(first.bar, 0);
      const early = tracks[track].notes.filter((n) => n.pos < p0 - 1e-6 && n.pos >= p0 - 0.3001
        && first.notes.some((out) => out.beat === 0 && out.pitch === n.pitch && out.vel === n.vel && (out.chan ?? 0) === (n.chan ?? 0)));
      if (early.length) {
        const firstPos = Math.min(...early.map((n) => n.pos)), bar = timeline.barOf(firstPos), start = timeline.pos(bar, 0);
        const cc = tracks[track].cc.filter((c) => c.pos >= start - 1e-6 && c.pos < p0 - 1e-6).map((c) => c.pb !== undefined
          ? { beat: +(c.pos - start).toFixed(4), pb: c.pb }
          : { beat: +(c.pos - start).toFixed(4), cc: c.cc, value: c.value });
        items.unshift({ bar, bars: first.bar - bar, name: `${first.name} · entrada`, notes: [], cc });
        report.leadIns ??= [];
        report.leadIns.push({ track, bar });
      }
    }
    for (let i = 1; i < items.length; i++) {
      const item = items[i], previous = items[i - 1], p0 = timeline.pos(item.bar, 0);
      const move = [];
      item.notes = item.notes.filter((out) => {
        if (out.beat !== 0) return true;
        const candidates = tracks[track].notes.filter((n, index) => !used.has(index) && n.pos < p0 - 1e-6 && n.pos >= p0 - 0.3001
          && n.pitch === out.pitch && n.vel === out.vel && (n.chan ?? 0) === (out.chan ?? 0));
        candidates.sort((a, b) => Math.abs(a.pos - p0) - Math.abs(b.pos - p0));
        const original = candidates[0];
        if (!original) return true;
        used.add(tracks[track].notes.indexOf(original));
        move.push({ out, original });
        return false;
      });
      for (const { original } of move) {
        previous.notes.push({
          pitch: original.pitch, beat: +(original.pos - timeline.pos(previous.bar, 0)).toFixed(4),
          len: +original.len.toFixed(4), vel: original.vel,
          ...(original.chan !== undefined ? { chan: original.chan } : {})
        });
        const end = original.pos + original.len;
        while (timeline.pos(previous.bar + previous.bars, 0) < end - 1e-6) previous.bars++;
        report.movedEvents++;
        report.byTrack[track] = (report.byTrack[track] ?? 0) + 1;
      }
      if (move.length) previous.notes.sort((a, b) => a.beat - b.beat || a.pitch - b.pitch);
    }
    // Ningún item vacío debe quedar solo porque su único keyswitch pertenecía al pasaje anterior.
    midi[track] = items.filter((item) => item.notes.length || item.cc.length);
  }
  return report;
}
