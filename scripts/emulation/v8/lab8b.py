"""Bow Emph. latency through link_fx_param_cc (CC90 -> parameter): bow-change pairs D5 -> E5 (velocity 100, note-on
0.075 s early), Bow Emph. switched on LEAD s before the second note-on (and off again 0.6 s after it); its signature
(lab8 W): arrival ~316 ms and a +4.8 dB bump when on, ~111 ms and +1.2 dB when off. Controls: always off / always on.
usage: lab8b.py OUT_DIR
"""
import json, os, sys, math
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
notes, ccs, segs = [], [], []
T = 3.0
for lead in ('off', 'on', 0.03, 0.06, 0.10, 0.15, 0.20, 0.30, 0.45, 0.70, 'off', 'on'):
    t0 = T; T2 = t0 + 1.2; end = T2 + 1.2
    be0 = 127 if lead == 'on' else 0
    for c, v in ((1, 70), (11, 100), (21, 100), (90, be0)):
        ccs.append({'beat': round(t0 - 0.9, 4), 'cc': c, 'value': v})
    notes.append({'pitch': 74, 'beat': round(t0 - 0.02, 4), 'len': round(T2 - 0.075 + 0.06 - t0 + 0.02, 4), 'vel': 30})
    notes.append({'pitch': 76, 'beat': round(T2 - 0.075, 4), 'len': round(end - T2 + 0.075, 4), 'vel': 100})
    if not isinstance(lead, str):
        ccs.append({'beat': round(T2 - 0.075 - lead, 4), 'cc': 90, 'value': 127})
        ccs.append({'beat': round(T2 + 0.6, 4), 'cc': 90, 'value': 0})
    segs.append({'block': 'W', 'vel': 100, 'lead': lead, 'be': lead, 'T1': round(t0, 4), 'T2': round(T2, 4), 'end': round(end, 4),
                 'notes': [[74, t0, 0, 30], [76, T2, 0, 100]]})
    T = round(end + 1.3, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 70}, {'beat': 0.0, 'cc': 11, 'value': 100}, {'beat': 0.0, 'cc': 21, 'value': 100},
       {'beat': 0.0, 'cc': 90, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab8b', 'cc_shape': 'square', 'notes': sorted(notes, key=lambda n: n['beat']), 'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars, 'be_cc': 90}, open(os.path.join(out, 'lab8.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab8b_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders', 'name': 'lab8b',
           'stems': ['JOIN A']}, open(os.path.join(out, 'render_lab8b.json'), 'w'))
print('segments', len(segs), 'bars', bars)
