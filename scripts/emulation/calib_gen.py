"""Calibration test MIDI for solo instruments (60 BPM, 4/4: 1 beat = 1 s, 1 bar = 4 s).

usage: calib_gen.py INSTRUMENTS.json OUT_DIR
INSTRUMENTS.json: {"tracks": [{"name","fx": <build_beat fx spec>, "dyn": cc, "expr": cc|null, "vib": cc|null,
                    "vib_rate": cc|null, "pitches": [lo, mid, hi], "base": {cc: value} }]}
Writes OUT_DIR/build.json (build_beat), OUT_DIR/schedule.json (test segments with exact note times).
Tests: dyn (dyn CC steps per pitch), expr (expr CC steps on one held note), ramp (dyn CC ramp in one note),
vib (vib CC steps), leg (overlapped pairs, velocity steps, +2 and +5 st), att (isolated notes, velocity steps),
rep (repeated detached 8ths and 16ths at 90 bpm-equivalent), rel (note lengths 0.15..1.2 s).
"""
import sys, json, os

cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
os.makedirs(out, exist_ok=True)
DYN = [1, 20, 40, 60, 80, 100, 127]
EXPR = [127, 110, 90, 70, 50, 30, 10]
VIB = [0, 25, 50, 75, 100, 127]
LEGV = [10, 30, 50, 70, 90, 110, 127]
ATTV = [20, 50, 80, 110, 127]


def schedule(tr):
    lo, mid, hi = tr['pitches']
    segs = []; t = 1.0
    def add(kind, notes, ccs, **meta):
        nonlocal t
        segs.append({'kind': kind, 'notes': notes, 'cc': ccs, **meta})
    # dyn steps: 2.5 s notes, 1 s gaps
    for p in (lo, mid, hi):
        for v in DYN:
            ccs = [(t - 0.4, tr['dyn'], v)]
            add('dyn', [(p, t, 2.5, 90)], ccs, value=v, pitch=p); t += 3.5
    # expr steps on one held 7 s note
    if tr.get('expr') is not None:
        ccs = [(t - 0.4, tr['dyn'], 90)] + [(t + i, tr['expr'], v) for i, v in enumerate(EXPR)]
        ccs.append((t + 7.3, tr['expr'], tr['base'].get(str(tr['expr']), 127)))
        add('expr', [(mid, t, 7.0, 90)], ccs, values=EXPR, pitch=mid); t += 8.5
    # dyn ramp 10 -> 127 over 6 s in one note
    ccs = [(t - 0.4, tr['dyn'], 10)] + [(t + 0.1 * k, tr['dyn'], round(10 + (117 * k / 60))) for k in range(61)]
    ccs.append((t + 6.6, tr['dyn'], 90))
    add('ramp', [(mid, t, 6.5, 90)], ccs, pitch=mid); t += 8.0
    # vibrato steps: 3 s notes
    if tr.get('vib') is not None:
        for v in tr.get('vib_steps', VIB):
            ccs = [(t - 0.4, tr['dyn'], 90), (t - 0.4, tr['vib'], v)]
            add('vib', [(mid, t, 3.0, 90)], ccs, value=v, pitch=mid); t += 4.0
        ccs = [(t, tr['vib'], tr['base'].get(str(tr['vib']), 64))]
        add('vibreset', [], ccs); t += 0.5
    # legato pairs: A 1.5 s overlapping B by 60 ms, B velocity steps, +2 and +5 st
    for iv in (2, 5):
        for v in LEGV:
            ccs = [(t - 0.4, tr['dyn'], 90)]
            add('leg', [(mid, t, 1.56, 90), (mid + iv, t + 1.5, 1.5, v)], ccs, value=v, interval=iv, t_change=t + 1.5); t += 4.0
    # attack: isolated 1.5 s notes, velocity steps, at dyn 90 and 40
    for d in (90, 40):
        for v in ATTV:
            ccs = [(t - 0.4, tr['dyn'], d)]
            add('att', [(mid, t, 1.5, v)], ccs, value=v, dyn=d, pitch=mid); t += 2.5
    # repeated detached notes: 8 x 0.333 s (gap 20%) and 16 x 0.167 s, alternating mid/mid+2
    ccs = [(t - 0.4, tr['dyn'], 90)]
    ns = [(mid + (2 if k % 2 else 0), t + k / 3, 0.8 / 3, 90) for k in range(8)]
    add('rep8', ns, ccs); t += 3.5
    ns = [(mid + (2 if k % 2 else 0), t + k / 6, 0.8 / 6, 90) for k in range(16)]
    add('rep16', ns, []); t += 3.5
    # release: lengths
    for L in (0.15, 0.3, 0.6, 1.2):
        add('rel', [(mid, t, L, 90)], [], length=L); t += L + 2.0
    return segs, t


build = {'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': []}
sched = {}
for tr in cfg['tracks']:
    segs, tend = schedule(tr)
    notes = []; ccs = []
    base_cc = [(0.0, int(k), v) for k, v in tr.get('base', {}).items()]
    for s in segs:
        for (p, ts, L, v) in s['notes']:
            notes.append({'pitch': p, 'beat': round(ts, 4), 'len': round(L, 4), 'vel': v})
        for (ts, c, v) in s['cc']:
            ccs.append({'beat': round(max(0, ts), 4), 'cc': c, 'value': int(v)})
    for (ts, c, v) in base_cc:
        ccs.append({'beat': 0.0, 'cc': c, 'value': int(v)})
    ccs.sort(key=lambda c: c['beat'])
    bars = int(tend // 4) + 2
    build['tracks'].append({'name': tr['name'], 'fx': [tr['fx']], 'midi': [{'bar': 1, 'bars': bars, 'name': 'CAL', 'cc_shape': 'square', 'notes': notes, 'cc': ccs}]})
    sched[tr['name']] = {'segments': [{k: v for k, v in s.items()} for s in segs], 'end': tend, 'bars': bars, 'cfg': tr}
json.dump(build, open(os.path.join(out, 'build.json'), 'w'))
json.dump(sched, open(os.path.join(out, 'schedule.json'), 'w'))
print({k: (round(v['end'], 1), v['bars']) for k, v in sched.items()})
