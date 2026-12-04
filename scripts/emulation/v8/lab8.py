"""Lab for the SSO Solo Violin controls (26 nov 2026; user: "solo estás moviendo expresión y vibrato. Ni dynamics ni
bow emphasis... El vibrato lo mueves de manera binaria y el velocity también es completamente artificial").
Project 00 Calibracion/sso_fast_lab, track JOIN A ('SSO - Solo Violin - Performance', Close mic). New take 'lab8'.
Bow Emph. is driven by CC90 through REAPER parameter modulation (link_fx_param_cc), so it can change per note.

usage: lab8.py OUT_DIR
Blocks (every segment re-sends its base 0.5 s before; base CC1 70, CC11 100, CC90 0, PB 0):
  V   CC21 per note: D5 2.5 s, attack vel 30, CC21 0/30/50/60/64/65/70/85/100/127 and 100 again (round-robin null)
  VR  CC21 ramp inside a 6 s D5: 20 -> 127 over +1..+5 s, then 127 -> 20
  PB  pitch-bend vibrato on the senza sample (CC21 30): D5 and B4 4 s, 5.6 Hz sine, written depth 10 / 20 / 35 c,
      onset +0.3 s with a 0.6 s fade-in; reference notes with the vibrato sample (CC21 100) and plain senza
  D   CC1 across the layer border: D5 2.5 s at CC1 78/82/84/86/88/92, senza and vibrato; ramps 60 -> 110 / 110 -> 60
      inside a 6 s D5 (vibrato)
  E   Bow Emph. (CC90): six 0.8 s notes D5 C#5 B4 A4 B4 C#5, bow-change legato (vel 100, note-on 0.075 s early):
      off / on / alternating (on for notes 2, 4, 6, switched 0.15 s before their note-on); finger legato (vel 60)
      off / on; attack after silence (vel 30) off / on
  W   bowed-legato velocity: D5 -> E5 at 86 / 100 / 115 / 127, Bow Emph. off and on
"""
import json, os, sys, math

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/00 Calibracion/sso_fast_lab'
BE_CC = 90
notes, ccs, segs = [], [], []
T = [3.0]
B0 = {1: 70, 11: 100, 21: 30, BE_CC: 0, 'pb': 0}


def base(t, b):
    for c, v in b.items():
        if c == 'pb':
            ccs.append({'beat': round(t, 4), 'pb': int(v)})
        else:
            ccs.append({'beat': round(t, 4), 'cc': c, 'value': int(v)})


def cc(t, c, v):
    ccs.append({'beat': round(t, 4), 'cc': c, 'value': int(round(v))})


def note(p, on, off, v):
    notes.append({'pitch': p, 'beat': round(on, 4), 'len': round(off - on, 4), 'vel': int(v)})
    return [p, round(on, 4), round(off - on, 4), int(v)]


def iso(block, p, dur, b, **meta):
    """isolated note at T, base b re-sent 0.5 s before; returns (t0, end)"""
    t0 = T[0]; end = t0 + dur
    base(t0 - 0.5, {**B0, **b})
    n = note(p, t0 - 0.02, end, b.get('vel', 30))
    segs.append({'block': block, 'pitch': p, 'T1': round(t0, 4), 'end': round(end, 4), 'notes': [n], **meta})
    T[0] = round(end + 1.0, 3)
    return t0, end


# ---- V: CC21 per note
for v in (0, 30, 50, 60, 64, 65, 70, 85, 100, 127, 100):
    iso('V', 74, 2.5, {21: v}, cc21=v)
# ---- VR: CC21 ramps inside a note
for a, b in ((20, 127), (127, 20)):
    t0, end = iso('VR', 74, 6.0, {21: a}, cc21_from=a, cc21_to=b, ramp=[1.0, 5.0])
    for k in range(81):
        cc(t0 + 1.0 + k * 0.05, 21, a + (b - a) * k / 80)
# ---- PB: pitch-bend vibrato on the senza sample
RATE = 5.6
for p in (74, 71):
    for depth in (10, 20, 35):
        t0, end = iso('PB', p, 4.0, {21: 30}, depth_c=depth, rate=RATE)
        tt = t0 + 0.3
        while tt < end - 0.05:
            env = min(1.0, (tt - t0 - 0.3) / 0.6)
            c = depth * env * math.sin(2 * math.pi * RATE * (tt - t0 - 0.3))
            ccs.append({'beat': round(tt, 4), 'pb': int(round(8192 * c / 100))})
            tt += 0.01
        base(end + 0.1, {'pb': 0})
    iso('PBref', p, 4.0, {21: 100}, kind='vib_sample')
    iso('PBref', p, 4.0, {21: 30}, kind='senza')
# ---- D: CC1 across the layer border
for vib in (30, 100):
    for v in (78, 82, 84, 86, 88, 92):
        iso('D', 74, 2.5, {1: v, 21: vib}, cc1=v, cc21=vib)
for a, b in ((60, 110), (110, 60)):
    t0, end = iso('DR', 74, 6.0, {1: a, 21: 100}, cc1_from=a, cc1_to=b, ramp=[1.0, 5.0])
    for k in range(81):
        cc(t0 + 1.0 + k * 0.05, 1, a + (b - a) * k / 80)
# ---- E: Bow Emph.
PHR = [74, 73, 71, 69, 71, 73]


def phrase(block, vel, be, **meta):
    t0 = T[0]
    base(t0 - 0.5, {**B0, 21: 100, BE_CC: 127 if be == 'on' else 0})
    ns = []; tk = [t0 + 0.8 * j for j in range(len(PHR))]; end = tk[-1] + 0.8
    for j, p in enumerate(PHR):
        on = t0 - 0.02 if j == 0 else tk[j] - 0.075
        off = (tk[j + 1] - 0.075 + 0.06) if j + 1 < len(PHR) else end
        ns.append(note(p, on, off, 30 if j == 0 else vel))
        if be == 'alt' and j > 0:
            cc(tk[j] - 0.075 - 0.15, BE_CC, 127 if j % 2 == 1 else 0)
    segs.append({'block': block, 'vel': vel, 'be': be, 'T': [round(x, 4) for x in tk], 'T1': round(t0, 4),
                 'end': round(end, 4), 'notes': ns, **meta})
    T[0] = round(end + 1.2, 3)


for be in ('off', 'on', 'alt'):
    phrase('E', 100, be)
for be in ('off', 'on'):
    phrase('Ef', 60, be)
for be in (0, 127):
    iso('Ea', 74, 1.5, {21: 100, BE_CC: be}, be=be)
# ---- W: bowed-legato velocity
for be in (0, 127):
    for v in (86, 100, 115, 127):
        t0 = T[0]; T2 = t0 + 1.2; end = T2 + 1.2
        base(t0 - 0.5, {**B0, 21: 100, BE_CC: be})
        n1 = note(74, t0 - 0.02, T2 - 0.075 + 0.06, 30); n2 = note(76, T2 - 0.075, end, v)
        segs.append({'block': 'W', 'vel': v, 'be': be, 'T1': round(t0, 4), 'T2': round(T2, 4), 'end': round(end, 4),
                     'notes': [n1, n2]})
        T[0] = round(end + 1.0, 3)

end = T[0]
bars = int(math.ceil(end / 4.0)) + 1
cc0 = [{'beat': 0.0, 'cc': 1, 'value': 70}, {'beat': 0.0, 'cc': 11, 'value': 100}, {'beat': 0.0, 'cc': 21, 'value': 30},
       {'beat': 0.0, 'cc': BE_CC, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
cc_all = cc0 + [dict(c, beat=round(max(1.5, c['beat']), 4)) for c in ccs]
cc_all.sort(key=lambda c: (c['beat'], c.get('cc', 200)))
nn = sorted(notes, key=lambda n: n['beat'])
item = {'bar': 1, 'bars': bars, 'name': 'lab8', 'cc_shape': 'square', 'notes': nn, 'cc': cc_all}
json.dump({'item': item, 'segments': segs, 'end': end, 'bars': bars, 'be_cc': BE_CC}, open(os.path.join(out, 'lab8.json'), 'w'), indent=0)
json.dump({'midi': [item]}, open(os.path.join(out, 'lab8_take.json'), 'w'))
json.dump({'type': 'render_audio', 'from_bar': 1, 'to_bar': bars, 'tail_ms': 2000, 'dir': PROJ + '/renders', 'name': 'lab8',
           'stems': ['JOIN A']}, open(os.path.join(out, 'render_lab8.json'), 'w'))
json.dump({'type': 'link_fx_param_cc', 'filter': {'type': 'name_equals', 'value': 'JOIN A'}, 'slot': 1,
           'param': 'Bow Emph.', 'cc': BE_CC}, open(os.path.join(out, 'link_be.json'), 'w'))
print('segments', len(segs), 'end %.1f s, bars %d, notes %d, cc %d' % (end, bars, len(nn), len(cc_all)))
