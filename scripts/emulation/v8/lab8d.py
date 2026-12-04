"""Bow Emph. on CC17 (user, 26 nov 2026: right-click on the control shows #17): is it continuous? Track ATK PERF
(SSO Solo Violin Performance, Close, no envelopes) in 00 Calibracion/sso_fast_lab. Each segment: CC17 set 0.5 s before
an attack D5 (vel 30) + legato to E5 (bow change vel 100, or finger slur vel 60), note-on 0.075 s early.
usage: lab8d.py OUT_DIR    (measure: lab8d_measure.py)
"""
import json, os, sys, math
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
notes, ccs, segs = [], [], []
T = 3.0
PLAN = [('bow', 100, v) for v in (0, 16, 32, 48, 56, 64, 72, 80, 88, 96, 104, 112, 127, 0, 64, 127)] + \
       [('finger', 60, v) for v in (0, 32, 48, 64, 72, 80, 96, 127, 0, 127)]
for kind, vel, v in PLAN:
    t0 = T; T2 = t0 + 1.0; end = T2 + 1.0
    for cc, x in ((1, 70), (11, 100), (21, 100), (17, v)):
        ccs.append({'beat': round(t0 - 0.5, 4), 'cc': cc, 'value': x})
    notes.append({'pitch': 74, 'beat': round(t0 - 0.02, 4), 'len': round(T2 - 0.075 + 0.06 - t0 + 0.02, 4), 'vel': 30})
    notes.append({'pitch': 76, 'beat': round(T2 - 0.075, 4), 'len': round(end - T2 + 0.075, 4), 'vel': vel})
    segs.append({'kind': kind, 'vel': vel, 'cc17': v, 'T1': round(t0, 4), 'T2': round(T2, 4), 'end': round(end, 4)})
    T = round(end + 1.2, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 70}, {'beat': 0.0, 'cc': 11, 'value': 100}, {'beat': 0.0, 'cc': 21, 'value': 100},
       {'beat': 0.0, 'cc': 17, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab8d', 'cc_shape': 'square', 'notes': sorted(notes, key=lambda n: n['beat']), 'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars}, open(os.path.join(out, 'lab8d.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab8d_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders', 'name': 'lab8d',
           'stems': ['ATK PERF']}, open(os.path.join(out, 'render_lab8d.json'), 'w'))
print('segments', len(segs), 'end %.0f s' % T)
