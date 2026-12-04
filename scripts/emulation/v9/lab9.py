"""lab9: how fast does SSO Solo Violin Performance follow Dynamics (CC1) compared with Expression (CC11)?
v9a (all dynamics on CC1, CC11 fixed at 127) lost the note shapes: the render followed the written curve ~250 ms late.
Track ATK PERF (SSO Solo Violin Performance, Close) in 00 Calibracion/sso_fast_lab, take 'lab9'. Held D5/E5 notes on
the senza sample (CC21 30, no pitch bend); in each segment one control steps down at T+1.5 s and back up at T+2.7 s
(or ramps over 0.3 s), the other stays at its top. The CC11 steps are sized to the same dB as the CC1 ones with lab8's
gain law (CC11 taken as linear amplitude).
usage: lab9.py OUT_DIR    (measure: lab9_measure.py OUT_DIR/lab9.json RENDER.wav)
"""
import json, os, sys, math
import numpy as np
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
G1 = {1: -69.9, 10: -64.6, 20: -58.7, 30: -53.2, 40: -48.6, 50: -44.4, 60: -42.0, 70: -40.8, 80: -39.8, 84: -39.45}
gx = np.array(sorted(G1), float); gy = np.array([G1[k] for k in sorted(G1)])
g1 = lambda c: float(np.interp(c, gx, gy))
cc11_for = lambda c1: int(round(127 * 10 ** ((g1(c1) - g1(84)) / 20)))
PLAN = []
for pitch in (74, 76):
    PLAN += [('cc1', 'step', 30, pitch), ('cc11', 'step', 30, pitch), ('cc1', 'step', 60, pitch),
             ('cc11', 'step', 60, pitch), ('cc1', 'ramp', 30, pitch), ('cc11', 'ramp', 30, pitch)]
notes, ccs, segs = [], [], []
T = 3.0
for ctl, shape, low, pitch in PLAN:
    t0 = T; ta, tb = t0 + 1.5, t0 + 2.7; end = t0 + 4.0
    lo1 = low if ctl == 'cc1' else 84
    lo11 = cc11_for(low) if ctl == 'cc11' else 127
    ccs += [{'beat': round(t0 - 0.5, 4), 'cc': 1, 'value': 84}, {'beat': round(t0 - 0.5, 4), 'cc': 11, 'value': 127}]
    num, lowv = (1, lo1) if ctl == 'cc1' else (11, lo11)
    top = 84 if ctl == 'cc1' else 127
    if shape == 'step':
        ccs += [{'beat': round(ta, 4), 'cc': num, 'value': lowv}, {'beat': round(tb, 4), 'cc': num, 'value': top}]
    else:                                   # 0.3 s linear ramps down and up, 10 ms steps
        for j in range(31):
            f = j / 30
            ccs.append({'beat': round(ta + 0.01 * j, 4), 'cc': num, 'value': int(round(top + (lowv - top) * f))})
            ccs.append({'beat': round(tb + 0.01 * j, 4), 'cc': num, 'value': int(round(lowv + (top - lowv) * f))})
    notes.append({'pitch': pitch, 'beat': round(t0, 4), 'len': round(end - t0, 4), 'vel': 40})
    segs.append({'ctl': ctl, 'shape': shape, 'low': low, 'cc1_low': lo1, 'cc11_low': lo11, 'pitch': pitch,
                 'want_db': round(g1(low) - g1(84), 2), 'T0': round(t0, 4), 'Ta': round(ta, 4), 'Tb': round(tb, 4),
                 'end': round(end, 4)})
    T = round(end + 1.0, 3)
bars = int(math.ceil(T / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 84}, {'beat': 0.0, 'cc': 11, 'value': 127}, {'beat': 0.0, 'cc': 21, 'value': 30},
       {'beat': 0.0, 'cc': 17, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = sorted(cc0 + ccs, key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab9', 'cc_shape': 'square', 'notes': notes, 'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': T, 'bars': bars}, open(os.path.join(out, 'lab9.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab9_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 1500, 'dir': PROJ + '/renders', 'name': 'lab9',
           'stems': ['ATK PERF']}, open(os.path.join(out, 'render_lab9.json'), 'w'))
print('segments', len(segs), 'end %.0f s' % T, 'cc11 for 30/60:', cc11_for(30), cc11_for(60))
