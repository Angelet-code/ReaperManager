"""Join and vibrato lab for Pachelbel SSO SVN v6 C (25 nov 2026; user: "le falta aire", "suena a bug", vibrato
"demasiado exagerado" or missing). Project 00 Calibracion/sso_fast_lab, two NEW tracks JOIN A / JOIN B (both
'SSO - Solo Violin - Performance', Close 1/0/0, Bow Emph. 0). sso_v6.md section 2.

usage: join_lab.py OUT_DIR
Writes OUT_DIR/join_lab.json = {"A": item, "B": item, "segments": [...]} and the build/fx/render commands.
Base for every segment, re-sent 0.5 s before it on both tracks: CC1 55 (layer A), CC11 100, CC21 100.

Block J (joins): pairs taken from Pachelbel after bar 7, note 1 from silence (attack), join at T2 = t0 + 0.62 s,
note 2 held 0.62 s. Variants for the second note:
  GAP   separate attack, 80 ms gap (v5): note-on T2 - 0.02, velocity by pitch (v5 table)
  L60   finger legato: note-on T2 - 0.115, velocity 60, overlap 60 ms
  L100  bow-change legato: note-on T2 - 0.075, velocity 100, overlap 60 ms
  TW    twin track: note 2 is an attack on JOIN B (note-on T2 - 0.02); note 1 on JOIN A ends at T2 + 0.03
  TWF   as TW, note 1 ends at T2 + 0.06 and its CC11 falls 12 dB over [T2, T2 + 0.05]
Block V (vibrato depth): isolated 1.2 s notes on the Pachelbel pitches, CC21 30 / 100 with CC1 55, and CC21 100 with
CC1 100 (layer B, +-15 c in the rules doc).
Block C (CC21 per note in a slur chain): Pachelbel notes 16-23 (D4 F#4 A4 G4 F#4 D4 F#4 E4) at the reference IOIs,
velocity 60, note-on 0.115 s before the sounding time, CC21 fixed 100 | fixed 30 | per note from the reference's
vibrato (vib_c >= 7 c -> 100), switched 3 ms before each note-on.
"""
import json, os, sys

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
VT = {64: 80, 66: 100, 67: 100, 71: 100}
vt = lambda p: VT.get(p, 60)
BASE = {1: 55, 11: 100, 21: 100}
notes = {'A': [], 'B': []}
ccs = {'A': [], 'B': []}
segs = []
T = [3.0]


def base(t, b):
    for tr in 'AB':
        for c, v in b.items():
            ccs[tr].append((t, c, v))


def note(tr, p, on, off, v):
    notes[tr].append({'pitch': p, 'beat': round(on, 4), 'len': round(off - on, 4), 'vel': int(v)})
    return (p, round(on, 4), round(off - on, 4), int(v), tr)


IOI = 0.62
PAIRS = [('D4-F#4', 62, 66), ('G4-B4', 67, 71), ('D4-A4', 62, 69), ('E4-C#5', 64, 73), ('D5-F#5', 74, 78),
         ('A5-A4', 81, 69), ('A4-G4', 69, 67), ('B4-G4', 71, 67)]
for name, pa, pb in PAIRS:
    for var in ('GAP', 'L60', 'L100', 'TW', 'TWF'):
        t0 = T[0]; T2 = t0 + IOI; end = T2 + IOI
        base(t0 - 0.5, BASE)
        n = [None, None]
        if var == 'GAP':
            n[1] = note('A', pb, T2 - 0.02, end, vt(pb)); off1 = T2 - 0.02 - 0.08
        elif var in ('L60', 'L100'):
            ant, v = (0.115, 60) if var == 'L60' else (0.075, 100)
            n[1] = note('A', pb, T2 - ant, end, v); off1 = T2 - ant + 0.06
        else:
            n[1] = note('B', pb, T2 - 0.02, end, vt(pb)); off1 = T2 + (0.03 if var == 'TW' else 0.06)
            if var == 'TWF':
                for k in range(6):  # 100 -> -12 dB over 50 ms, 10 ms steps
                    ccs['A'].append((T2 + 0.01 * k, 11, int(round(100 * 10 ** (-12 * k / 5 / 20)))))
                ccs['A'].append((end + 0.3, 11, 100))
        n[0] = note('A', pa, t0 - 0.02, off1, vt(pa))
        segs.append({'block': 'J', 'pair': name, 'var': var, 'a': pa, 'b': pb, 'T1': round(t0, 4), 'T2': round(T2, 4),
                     'end': round(end, 4), 'notes': [n[0], n[1]]})
        T[0] = round(end + 1.4 + 0.5, 3)

for p in (62, 64, 66, 67, 69, 71, 73, 74, 78, 81):
    for c21, c1 in ((30, 55), (100, 55), (100, 100)):
        t0 = T[0]; end = t0 + 1.2
        base(t0 - 0.5, {1: c1, 11: 100, 21: c21})
        n0 = note('A', p, t0 - 0.02, end, vt(p))
        segs.append({'block': 'V', 'pitch': p, 'cc21': c21, 'cc1': c1, 'T1': round(t0, 4), 'end': round(end, 4), 'notes': [n0]})
        T[0] = round(end + 1.0 + 0.5, 3)

# Pachelbel notes 16-23 (score list): times re note 16, reference vibrato (micro_before.json, REF vib_c)
CH = [(62, 0.0, 1.9), (66, 0.8282, 15.5), (69, 1.2672, 3.6), (67, 2.0105, 18.8), (66, 2.5842, 4.9), (62, 3.1728, 1.5),
      (66, 3.8513, 17.8), (64, 4.3751, 13.2)]
for var in ('fix100', 'fix30', 'pernote'):
    t0 = T[0]
    base(t0 - 0.5, {1: 55, 11: 100, 21: 30 if var == 'fix30' else 100})
    ns = []
    for k, (p, tr, vc) in enumerate(CH):
        ts = t0 + tr
        nxt = t0 + CH[k + 1][1] if k + 1 < len(CH) else ts + 0.6
        on = ts - (0.02 if k == 0 else 0.115)
        off = (nxt - 0.115 + 0.06) if k + 1 < len(CH) else nxt
        if var == 'pernote':
            ccs['A'].append((round(on - 0.003, 4) if k else round(t0 - 0.4, 4), 21, 100 if vc >= 7 else 30))
        ns.append(note('A', p, on, off, vt(p) if k == 0 else 60))
    end = t0 + CH[-1][1] + 0.6
    segs.append({'block': 'C', 'var': var, 'T1': round(t0, 4), 'end': round(end, 4), 'sound': [round(t0 + q[1], 4) for q in CH],
                 'ref_vib': [q[2] for q in CH], 'notes': ns})
    T[0] = round(end + 1.4 + 0.5, 3)

# silent warm-up on both tracks (first pass after loading), as v4
wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
end = T[0] + 1
bars = int(end // 4) + 2
items = {}
for tr in 'AB':
    nn = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu] + notes[tr]
    cc = [{'beat': 0.0, 'cc': 1, 'value': 55}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100},
          {'beat': 0.0, 'cc': 64, 'value': 0}]
    cc += [{'beat': round(max(1.5, t), 4), 'cc': c, 'value': int(v)} for (t, c, v) in ccs[tr]]
    cc.sort(key=lambda c: (c['beat'], c['cc']))
    items[tr] = {'bar': 1, 'bars': bars, 'name': f'JOIN {tr}', 'cc_shape': 'square', 'notes': nn, 'cc': cc}
json.dump({'A': items['A'], 'B': items['B'], 'segments': segs, 'end': end, 'bars': bars},
          open(os.path.join(out, 'join_lab.json'), 'w'), indent=0)
json.dump({'type': 'build_beat', 'tracks': [{'name': f'JOIN {tr}', 'fx': [{'patch': 'SSO - Solo Violin - Performance'}],
                                             'midi': [items[tr]]} for tr in 'AB']}, open(os.path.join(out, 'build.json'), 'w'))
for tr in 'AB':
    json.dump({'type': 'fx_params', 'track': f'JOIN {tr}', 'fx': 0,
               'params': {'Bow Emph.': 0, 'Mic 1 level': 1, 'Mic 2 level': 0, 'Mic 3 level': 0}},
              open(os.path.join(out, f'fx_{tr}.json'), 'w'))
    json.dump({'type': 'replace_midi', 'track': f'JOIN {tr}', 'midi': [items[tr]]}, open(os.path.join(out, f'replace_{tr}.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 2000, 'dir': PROJ + '/renders', 'name': 'join1',
           'stems': ['JOIN A', 'JOIN B']}, open(os.path.join(out, 'render1.json'), 'w'))
print('segments', len(segs), 'end %.1f s, bars %d, notes A %d B %d' % (end, bars, len(items['A']['notes']), len(items['B']['notes'])))
