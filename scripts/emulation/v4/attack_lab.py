"""Attack lab (25 nov 2026, user: "attacks must not depend on note length; a long note can have a fast attack").
Project 00 Calibracion/sso_fast_lab (60 BPM), tracks SVN FAST (Performance, Close, Bow Emph. 0) and SVN FAST AT
(All techniques, set to Close for this batch). sso_v4.md section 5.

usage: attack_lab.py OUT_DIR
Writes OUT_DIR/attack_lab.json = {"PERF": item, "AT": item, "plan": [...]} (one item per track, same timeline).
Blocks (each note separated by silence unless it is a pair):
  V   Performance, separate attacks: velocity 5/20/30/45/60/80/100/127 x long 2.0 s / short 0.4 s x D5, B4, D4;
      CC1 60, CC11 100, CC21 100
  VB  same, long only, velocities 30/60/100, CC1 100 (layer B)
  S   CC shapes at the start of a long D5 attack (velocity 30 and 60):
        flat (CC11 100) | ramp (CC11 -7 dB -> 0 in 300 ms, as v4) | step (starts -1.5 dB, swell +1.5 dB from +90 ms)
        | cc1ramp (CC1 56 -> 64 at 30 CC/s from the note-on) | cc1hold (CC1 at 64 already)
  R   bow-change pairs C#5 -> B4 (IOI 1.0 s, overlap 60 ms, Close legato anticipation not applied: note-on = change):
        vel 80 no dip | vel 80 + v4 dip (-2.5 dB, +-0.1 s raised cosine around note-on + 0.125, slope 0.6 dB/20 ms)
        | vel 80 + narrow dip (-2.5 dB, 40 ms ending 10 ms before note-on + 0.125) | vel 100 no dip
        | separate attack after 80 ms gap, velocity 30 / 60
  P   repeats D5 D5 (gap 50 ms), second note velocity 40 / 60 / 80 / 100
  AV  All techniques long (keyswitch 0): velocity sweep as V (long and short, D5 B4 D4), CC1 60, CC11 100
"""
import json, os, sys, math

out_dir = sys.argv[1]
os.makedirs(out_dir, exist_ok=True)
perf_n, perf_cc, at_n, at_cc, plan = [], [], [], [], []
VELS = [5, 20, 30, 45, 60, 80, 100, 127]
PITCHES = [74, 71, 62]


def pn(block, p, on, ln, vel, **kw):
    perf_n.append({'pitch': p, 'beat': round(on, 4), 'len': round(ln, 4), 'vel': vel})
    plan.append(dict(block=block, track='PERF', pitch=p, on=round(on, 4), off=round(on + ln, 4), vel=vel, **kw))


def an(block, p, on, ln, vel, **kw):
    at_n.append({'pitch': p, 'beat': round(on, 4), 'len': round(ln, 4), 'vel': vel})
    plan.append(dict(block=block, track='AT', pitch=p, on=round(on, 4), off=round(on + ln, 4), vel=vel, **kw))


def cc(lst, t, num, val):
    lst.append({'beat': round(max(0.0, t), 4), 'cc': num, 'value': int(round(val))})


for lst in (perf_cc, at_cc):
    cc(lst, 0, 64, 0); cc(lst, 0, 1, 60); cc(lst, 0, 11, 100); cc(lst, 0, 21, 100)
# Performance warm-up (silent): the first legatos after loading are glitched
cc(perf_cc, 0, 11, 0)
for j, (p, v) in enumerate([(69, 30), (71, 60), (73, 80), (74, 100), (76, 60)]):
    pn('W', p, 0.05 + 0.22 * j, 0.28 if j < 4 else 0.2, v)
cc(perf_cc, 1.6, 11, 100)
t = 2.5
# V: velocity x duration x pitch
for ln, slot in ((2.0, 2.9), (0.4, 1.3)):
    for p in PITCHES:
        for v in VELS:
            pn('V', p, t, ln, v, dur=ln, cc1=60); t += slot
# VB: layer B
cc(perf_cc, t - 0.8, 1, 100)
for p in PITCHES:
    for v in (30, 60, 100):
        pn('VB', p, t, 2.0, v, dur=2.0, cc1=100); t += 2.9
cc(perf_cc, t - 0.8, 1, 60)
t += 0.5
# S: CC shapes at the start of a long D5 attack
G = 0.02
db2cc = lambda db: 100 * 10 ** (db / 20)
for v in (30, 60):
    for shape in ('flat', 'ramp', 'step', 'cc1ramp', 'cc1hold'):
        on = t
        if shape == 'ramp':
            cc(perf_cc, on - 0.3, 11, db2cc(-7))
            for j in range(1, 16):
                cc(perf_cc, on + G * j, 11, db2cc(-7 + 7 * j / 15))
        elif shape == 'step':
            cc(perf_cc, on - 0.3, 11, db2cc(-1.5))
            for j in range(0, 16):
                cc(perf_cc, on + 0.09 + G * j, 11, db2cc(-1.5 + 1.5 * j / 15))
        elif shape == 'cc1ramp':
            cc(perf_cc, on - 0.8, 1, 56)
            for j in range(1, 9):
                cc(perf_cc, on + j / 30 * 1.0 * 1, 1, 56 + j)  # +1 CC per 1/30 s = 30 CC/s, 56 -> 64
        elif shape == 'cc1hold':
            cc(perf_cc, on - 0.8, 1, 64)
        pn('S', 74, on, 1.5, v, shape=shape, dur=1.5)
        t += 2.4
        if shape == 'ramp' or shape == 'step':
            cc(perf_cc, t - 0.5, 11, 100)
        if shape.startswith('cc1'):
            cc(perf_cc, t - 0.5, 1, 60)
t += 0.5
# R: bow-change pairs C#5 -> B4
for case in ('v80', 'v80dip', 'v80narrow', 'v100', 'att30', 'att60'):
    a0 = t
    if case.startswith('att'):
        v2 = int(case[3:])
        pn('R1', 73, a0, 1.0 - 0.08, 30, case=case)
        pn('R2', 71, a0 + 1.0, 1.0, v2, case=case, kind='attack')
    else:
        v2 = 100 if case == 'v100' else 80
        pn('R1', 73, a0, 1.0 + 0.06, 30, case=case)
        pn('R2', 71, a0 + 1.0, 1.0, v2, case=case, kind='rebow')
        tc = a0 + 1.0 + 0.125  # sounding change in Close (~125 ms after a legato note-on)
        if case == 'v80dip':
            hw = 0.1; val = 0.0; last = 0.0
            for j in range(-8, 9):
                tt = tc + G * j
                target = -2.5 * 0.5 * (1 + math.cos(math.pi * (tt - tc) / hw)) if abs(tt - tc) < hw else 0.0
                val = max(last - 0.6, min(last + 0.6, target)); last = val
                cc(perf_cc, tt, 11, db2cc(val))
            cc(perf_cc, tc + 0.4, 11, 100)
        elif case == 'v80narrow':
            cc(perf_cc, tc - 0.05, 11, db2cc(-2.5)); cc(perf_cc, tc - 0.01, 11, 100)
    t += 3.0
# P: repeats D5 D5 (gap 50 ms)
for v2 in (40, 60, 80, 100):
    pn('P1', 74, t, 0.95, 30, case=f'rep{v2}')
    pn('P2', 74, t + 1.0, 1.0, v2, case=f'rep{v2}', kind='repeat')
    t += 3.0
end_perf = t
# AV: All techniques long (keyswitch 0), same sweep as V, on the AT track
an('KS', 0, 1.0, 0.05, 100)
ta = 2.5
for ln, slot in ((2.0, 2.9), (0.4, 1.3)):
    for p in PITCHES:
        for v in VELS:
            an('AV', p, ta, ln, v, dur=ln); ta += slot
end = max(end_perf, ta) + 2
for lst in (perf_cc, at_cc):
    lst.sort(key=lambda c: (c['beat'], c['cc']))
bars = int(math.ceil(end / 4)) + 1
mk = lambda name, n, c: {'bar': 1, 'bars': bars, 'name': name, 'cc_shape': 'square', 'notes': n, 'cc': c}
json.dump({'PERF': mk('attack lab', perf_n, perf_cc), 'AT': mk('attack lab AT', at_n, at_cc), 'plan': plan, 'end': end},
          open(os.path.join(out_dir, 'attack_lab.json'), 'w'))
print('perf notes', len(perf_n), 'at notes', len(at_n), 'end', round(end, 1), 's, bars', bars)
