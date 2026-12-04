"""lab10b: per-pitch level of SSO Solo Violin Performance (Close, senza CC21 30, CC11 127, no pitch bend) in both CC1
layers, for the pitches of Pachelbel 0-42 s: separate 2.0 s notes at CC1 60, 84, 86, 127 (set 0.6 s before), vel 40.
Track ATK PERF in 00 Calibracion/sso_fast_lab, take 'lab10b'. Measure with lab10b_measure.py (body median of the
partials, dB) -> {pitch: {cc1: dB}}.
usage: lab10b.py OUT_DIR
"""
import json, os, sys, math
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
PITCHES = [59, 62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 81]
notes, ccs, segs = [], [], []
T = 3.0
for p in PITCHES:
    for v in (60, 84, 86, 127):
        ccs.append({'beat': round(T - 0.6, 4), 'cc': 1, 'value': v})
        notes.append({'pitch': p, 'beat': round(T, 4), 'len': 2.0, 'vel': 40})
        segs.append({'pitch': p, 'cc1': v, 'T0': round(T, 4), 'end': round(T + 2.0, 4)})
        T = round(T + 2.7, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 60}, {'beat': 0.0, 'cc': 11, 'value': 127}, {'beat': 0.0, 'cc': 21, 'value': 30},
       {'beat': 0.0, 'cc': 17, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
item = {'bar': 1, 'bars': bars, 'name': 'lab10b', 'cc_shape': 'square', 'notes': notes,
        'cc': sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars}, open(os.path.join(out, 'lab10b.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab10b_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders',
           'name': 'lab10b', 'stems': ['ATK PERF']}, open(os.path.join(out, 'render_lab10b.json'), 'w'))
print('segments', len(segs), 'end %.0f s' % T)
