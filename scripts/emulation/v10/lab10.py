"""lab10: SSO Solo Violin Performance, Dynamics (CC1) up to 127. User, 26 nov 2026: «las partes más fuertes de la
referencia corresponderán a la dinámica más fuerte que nos permita el plugin». Layer B (85-127) was never used.
Track ATK PERF (Close, CC11 127, CC21 30 = senza, no pitch bend) in 00 Calibracion/sso_fast_lab, take 'lab10'.
  part A - gain law: separate 2.2 s notes on D5 and E5 at CC1 40, 60, 70, 80, 84, 86, 90, 100, 110, 120, 127 (CC1 set
           0.6 s before each note-on).
  part B - layer change at a legato join: D5 -> E5 (bow change vel 100, finger vel 60), old note at CC1 80, new at 110
           (and the reverse), with the CC1 step at -0.30, -0.15, 0.00, +0.05 s from the new note-on; controls with
           CC1 80 and 110 on both notes.
usage: lab10.py OUT_DIR    (measure: lab10_measure.py OUT_DIR/lab10.json RENDER.wav)
"""
import json, os, sys, math
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
notes, ccs, segs = [], [], []
T = 3.0
for pitch in (74, 76):
    for v in (40, 60, 70, 80, 84, 86, 90, 100, 110, 120, 127):
        ccs.append({'beat': round(T - 0.6, 4), 'cc': 1, 'value': v})
        notes.append({'pitch': pitch, 'beat': round(T, 4), 'len': 2.2, 'vel': 40})
        segs.append({'part': 'A', 'pitch': pitch, 'cc1': v, 'T0': round(T, 4), 'end': round(T + 2.2, 4)})
        T = round(T + 3.0, 3)
for kind, vel in (('bow', 100), ('finger', 60)):
    for a_, b_ in ((80, 80), (110, 110), (80, 110), (110, 80)):
        offs = (None,) if a_ == b_ else (-0.30, -0.15, 0.0, 0.05)
        for off in offs:
            t0 = T; T2 = t0 + 1.6; end = T2 + 1.6
            ccs.append({'beat': round(t0 - 0.6, 4), 'cc': 1, 'value': a_})
            if off is not None:
                ccs.append({'beat': round(T2 - 0.075 + off, 4), 'cc': 1, 'value': b_})
            notes.append({'pitch': 74, 'beat': round(t0, 4), 'len': round(T2 - 0.075 + 0.06 - t0, 4), 'vel': 40})
            notes.append({'pitch': 76, 'beat': round(T2 - 0.075, 4), 'len': round(end - T2 + 0.075, 4), 'vel': vel})
            segs.append({'part': 'B', 'kind': kind, 'from': a_, 'to': b_, 'off': off, 'T1': round(t0, 4), 'T2': round(T2, 4),
                         'end': round(end, 4)})
            T = round(end + 1.4, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 80}, {'beat': 0.0, 'cc': 11, 'value': 127}, {'beat': 0.0, 'cc': 21, 'value': 30},
       {'beat': 0.0, 'cc': 17, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab10', 'cc_shape': 'square', 'notes': sorted(notes, key=lambda n: n['beat']),
        'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars}, open(os.path.join(out, 'lab10.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab10_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders',
           'name': 'lab10', 'stems': ['ATK PERF']}, open(os.path.join(out, 'render_lab10.json'), 'w'))
print('segments', len(segs), 'end %.0f s' % T)
