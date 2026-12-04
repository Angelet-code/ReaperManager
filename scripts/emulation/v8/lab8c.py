"""Which MIDI CC drives Bow Emph. (and Mute) in SSO Solo Violin Performance? (26 nov 2026; user: "Has hecho el bow emph
binario y no está integrado en los CC midi"). One segment per candidate CC: the CC goes to 127 0.5 s before an attack
D5 (vel 30) + bow-change legato to E5 (vel 100, note-on 0.075 s early), back to 0 after the segment. Bow Emph. on shows
as a late arrival (~316 ms instead of ~110 ms) and a +4.8 dB bump (lab8 W); Mute as a level/brightness change.
Skipped CCs: 0/32 (bank, UACC articulation), 1/11/21 (known), 6/38/96-101 (RPN/NRPN), 64 (sustain), 119 (internal
speed), 120-127 (channel mode). Track ATK PERF 2 (no envelopes) in 00 Calibracion/sso_fast_lab.
usage: lab8c.py OUT_DIR
"""
import json, os, sys, math
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
SKIP = {0, 1, 6, 11, 21, 32, 38, 64, 96, 97, 98, 99, 100, 101, 119} | set(range(120, 128))
CANDS = [None] + [c for c in range(2, 120) if c not in SKIP] + [None]
notes, ccs, segs = [], [], []
T = 3.0
for c in CANDS:
    t0 = T; T2 = t0 + 1.0; end = T2 + 1.0
    for cc, v in ((1, 70), (11, 100), (21, 100)):
        ccs.append({'beat': round(t0 - 0.8, 4), 'cc': cc, 'value': v})
    if c is not None:
        ccs.append({'beat': round(t0 - 0.5, 4), 'cc': c, 'value': 127})
        ccs.append({'beat': round(end + 0.3, 4), 'cc': c, 'value': 0})
    notes.append({'pitch': 74, 'beat': round(t0 - 0.02, 4), 'len': round(T2 - 0.075 + 0.06 - t0 + 0.02, 4), 'vel': 30})
    notes.append({'pitch': 76, 'beat': round(T2 - 0.075, 4), 'len': round(end - T2 + 0.075, 4), 'vel': 100})
    segs.append({'cc': c, 'T1': round(t0, 4), 'T2': round(T2, 4), 'end': round(end, 4)})
    T = round(end + 1.2, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 70}, {'beat': 0.0, 'cc': 11, 'value': 100}, {'beat': 0.0, 'cc': 21, 'value': 100},
       {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab8c', 'cc_shape': 'square', 'notes': sorted(notes, key=lambda n: n['beat']), 'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars}, open(os.path.join(out, 'lab8c.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab8c_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders', 'name': 'lab8c',
           'stems': ['ATK PERF 2']}, open(os.path.join(out, 'render_lab8c.json'), 'w'))
print('segments', len(segs), 'end %.0f s' % T, 'bars', bars)
