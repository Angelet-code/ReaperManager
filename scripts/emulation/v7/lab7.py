"""Lab for Pachelbel SSO SVN v7 C (26 nov 2026; user on v6/LLP: "todavía está lejos... falta algo"). sso_v7.md section 2.
Project 00 Calibracion/sso_fast_lab, tracks JOIN A and JOIN B (both 'SSO - Solo Violin - Performance', Bow Emph. 0), the
same MIDI as a new take 'lab7' on both (midi_takes.py add). JOIN A stays Close (1/0/0); JOIN B is rendered with other
mic mixes (Close + Tree, Close + Ambient) to measure brightness and arrival cost.

usage: lab7.py OUT_DIR
Base for every segment, re-sent 0.5 s before it: CC1 80 (top of layer A), CC11 100, CC21 per block, PB 0.
Block P (pitch bend), CC21 30 (no vibrato, clean pitch):
  P1  isolated 1.0 s notes on A4 and D5, pitch bend set 0.3 s before the note: 0, +2048, -2048, +8191, -8192, +819
  P2  A4 2.0 s, pitch bend 0 -> +2048 at +1.0 s (does it follow a sounding note?)
  P3  legato A4 -> B4 (velocity 100, note-on 0.075 s early), pitch bend +2048 / -819 3 ms before the second note-on
Block B (brightness vs CC1 inside layer A): 1.2 s notes F#4 D5 F#5 with vibrato at CC1 30 / 55 / 80, D5 senza at 30 / 80.
Block L (late vibrato on slow-part notes): pairs F#5->E5, D5->C#5, C#5->B4 (finger legato velocity 60, note-on 0.115 s
  early, 1.4 s each, note A with vibrato). Note B: V0 vibrato from the start | S senza | L30 / L40 senza -> vib at
  +0.30 / +0.40 s after its sounding time | L30C as L30 + CC11 +2.6 dB raised cosine over [switch, switch + 0.16].
Block C (arrival cost of the mic mix): Pachelbel notes 16-23 at the reference IOIs, v6 rules (bow-change legato velocity
  100, note-on 0.075 s early, CC21 per note 3 ms before the note-on).
"""
import json, os, sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
notes, ccs, segs = [], [], []
T = [3.0]


def base(t, b):
    for c, v in b.items():
        if c == 'pb':
            ccs.append({'beat': round(t, 4), 'pb': int(v)})
        else:
            ccs.append({'beat': round(t, 4), 'cc': c, 'value': int(v)})


def note(p, on, off, v):
    notes.append({'pitch': p, 'beat': round(on, 4), 'len': round(off - on, 4), 'vel': int(v)})
    return [p, round(on, 4), round(off - on, 4), int(v)]


B0 = {1: 80, 11: 100, 'pb': 0}
# ---- block P
for p in (69, 74):
    for pb in (0, 2048, -2048, 8191, -8192, 819):
        t0 = T[0]; end = t0 + 1.0
        base(t0 - 0.5, {**B0, 21: 30}); ccs.append({'beat': round(t0 - 0.3, 4), 'pb': pb})
        n = note(p, t0 - 0.02, end, 60)
        segs.append({'block': 'P1', 'pitch': p, 'pb': pb, 'T1': round(t0, 4), 'end': round(end, 4), 'notes': [n]})
        base(end + 0.3, {'pb': 0})
        T[0] = round(end + 0.9, 3)
t0 = T[0]; end = t0 + 2.0
base(t0 - 0.5, {**B0, 21: 30}); n = note(69, t0 - 0.02, end, 60); ccs.append({'beat': round(t0 + 1.0, 4), 'pb': 2048})
segs.append({'block': 'P2', 'pitch': 69, 'pb': 2048, 'T1': round(t0, 4), 'tchg': round(t0 + 1.0, 4), 'end': round(end, 4)})
base(end + 0.3, {'pb': 0}); T[0] = round(end + 0.9, 3)
for pb in (2048, -819):
    t0 = T[0]; T2 = t0 + 1.0; end = T2 + 1.0
    base(t0 - 0.5, {**B0, 21: 30})
    n1 = note(69, t0 - 0.02, T2 - 0.075 + 0.06, 60); n2 = note(71, T2 - 0.075, end, 100)
    ccs.append({'beat': round(T2 - 0.078, 4), 'pb': pb})
    segs.append({'block': 'P3', 'a': 69, 'b': 71, 'pb': pb, 'T1': round(t0, 4), 'T2': round(T2, 4), 'end': round(end, 4)})
    base(end + 0.3, {'pb': 0}); T[0] = round(end + 0.9, 3)
# ---- block B
for p, c21, c1 in [(q, 100, c) for q in (66, 74, 78) for c in (30, 55, 80)] + [(74, 30, 30), (74, 30, 80)]:
    t0 = T[0]; end = t0 + 1.2
    base(t0 - 0.5, {1: c1, 11: 100, 21: c21, 'pb': 0})
    note(p, t0 - 0.02, end, 60)
    segs.append({'block': 'B', 'pitch': p, 'cc21': c21, 'cc1': c1, 'T1': round(t0, 4), 'end': round(end, 4)})
    T[0] = round(end + 1.0, 3)
# ---- block L
PAIRS = [('F#5-E5', 78, 76), ('D5-C#5', 74, 73), ('C#5-B4', 73, 71)]
for name, pa, pb_ in PAIRS:
    for var in ('V0', 'S', 'L30', 'L40', 'L30C'):
        t0 = T[0]; T2 = t0 + 1.4; end = T2 + 1.4
        base(t0 - 0.5, {**B0, 21: 100})
        on2 = T2 - 0.115
        note(pa, t0 - 0.02, on2 + 0.06, 80); note(pb_, on2, end, 60)
        sw = None
        if var != 'V0':
            ccs.append({'beat': round(on2 - 0.003, 4), 'cc': 21, 'value': 30})
        if var.startswith('L'):
            sw = T2 + (0.30 if var.startswith('L30') else 0.40)
            ccs.append({'beat': round(sw, 4), 'cc': 21, 'value': 100})
        if var == 'L30C':
            for k in range(17):  # +2.6 dB raised cosine over [sw, sw + 0.16], 10 ms steps
                x = k / 16
                db = 2.6 * 0.5 * (1 - __import__('math').cos(2 * 3.141592653589793 * x))
                ccs.append({'beat': round(sw + 0.01 * k, 4), 'cc': 11, 'value': int(round(100 * 10 ** (db / 20)))})
        segs.append({'block': 'L', 'pair': name, 'var': var, 'a': pa, 'b': pb_, 'T1': round(t0, 4), 'T2': round(T2, 4),
                     'sw': None if sw is None else round(sw, 4), 'end': round(end, 4)})
        T[0] = round(end + 1.2, 3)
# ---- block C (v6 rules), sounding times re note 16, reference vibrato (targets vib_c)
CH = [(62, 0.0, 1.9), (66, 0.8282, 15.5), (69, 1.2672, 3.6), (67, 2.0105, 18.8), (66, 2.5842, 4.9), (62, 3.1728, 1.5),
      (66, 3.8513, 17.8), (64, 4.3751, 13.2)]
t0 = T[0]
base(t0 - 0.5, {**B0, 21: 30})
ns = []
for k, (p, tr, vc) in enumerate(CH):
    ts = t0 + tr
    nxt = t0 + CH[k + 1][1] if k + 1 < len(CH) else ts + 0.6
    on = ts - (0.02 if k == 0 else 0.075)
    off = (nxt - 0.075 + 0.06) if k + 1 < len(CH) else nxt
    ccs.append({'beat': round(on - 0.003, 4) if k else round(t0 - 0.4, 4), 'cc': 21, 'value': 100 if vc >= 8 else 30})
    ns.append(note(p, on, off, 80 if k == 0 else 100))
end = t0 + CH[-1][1] + 0.6
segs.append({'block': 'C', 'T1': round(t0, 4), 'end': round(end, 4), 'sound': [round(t0 + q[1], 4) for q in CH],
             'ref_vib': [q[2] for q in CH], 'notes': ns})
T[0] = round(end + 1.5, 3)

wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
end = T[0]
bars = int(end // 4) + 2
nn = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu] + notes
cc = [{'beat': 0.0, 'cc': 1, 'value': 80}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100},
      {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc += [dict(c, beat=round(max(1.5, c['beat']), 4)) for c in ccs]
cc.sort(key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': bars, 'name': 'lab7', 'cc_shape': 'square', 'notes': nn, 'cc': cc}
json.dump({'item': item, 'segments': segs, 'end': end, 'bars': bars}, open(os.path.join(out, 'lab7.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab7_take.json'), 'w'))
for nm, mics in (('close', (1, 0, 0)), ('t30', (1, 0.3, 0)), ('t50', (1, 0.5, 0)), ('a30', (1, 0, 0.3))):
    json.dump({'type': 'fx_params', 'track': 'JOIN B', 'fx': 0,
               'params': {'Mic 1 level': mics[0], 'Mic 2 level': mics[1], 'Mic 3 level': mics[2]}},
              open(os.path.join(out, f'micB_{nm}.json'), 'w'))
for nm, stems in (('lab7a', ['JOIN A', 'JOIN B']), ('lab7b', ['JOIN B']), ('lab7c', ['JOIN B'])):
    json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 2000, 'dir': PROJ + '/renders', 'name': nm,
               'stems': stems}, open(os.path.join(out, f'render_{nm}.json'), 'w'))
print('segments', len(segs), 'end %.1f s, bars %d, notes %d, cc %d' % (end, bars, len(nn), len(cc)))
