"""Per-pitch level calibration MIDI for an SSO Solo Violin Performance track (Close mic), 25 nov 2026 (sso_v4.md).

usage: cal_perf.py OUT_ITEM.json [--lo 58 --hi 88] [--cc1 60] [--t0 2.0]
Blocks (60 BPM, beat = second):
  A  separate attacks, vibrato (CC21 100), every pitch lo..hi, note 0.9 s, IOI 1.3 s, velocity 30
  B  separate attacks, senza (CC21 30), D4..B4, same timing
  W  warm-up legato pair (the first legatos after loading the patch are glitched), CC11 0
  C  chromatic legato scale up lo..hi and down hi..lo, vibrato, IOI 0.6 s, overlap 60 ms, velocity 60
CC1 fixed (layer A, pure gain), CC11 100. Writes {"item": ..., "plan": [{block, pitch, on, off}]}.
"""
import json, argparse

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--lo', type=int, default=58); ap.add_argument('--hi', type=int, default=88)
ap.add_argument('--cc1', type=int, default=60); ap.add_argument('--t0', type=float, default=2.0)
a = ap.parse_args()

notes, cc, plan = [], [], []
cc += [{'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'cc': 1, 'value': a.cc1}, {'beat': 0.0, 'cc': 11, 'value': 100},
       {'beat': 0.0, 'cc': 21, 'value': 100}]


def note(block, p, on, off, vel):
    notes.append({'pitch': p, 'beat': round(on, 4), 'len': round(off - on, 4), 'vel': vel})
    plan.append({'block': block, 'pitch': p, 'on': round(on, 4), 'off': round(off, 4), 'vel': vel})


t = a.t0
for p in range(a.lo, a.hi + 1):
    note('A', p, t, t + 0.9, 30); t += 1.3
t += 0.2
cc.append({'beat': round(t - 0.1, 4), 'cc': 21, 'value': 30})
for p in range(62, 72):
    note('B', p, t, t + 0.9, 30); t += 1.3
# warm-up legato with CC11 0 (and the CC21 back to vibrato in the gap)
t += 0.3
cc.append({'beat': round(t - 0.1, 4), 'cc': 21, 'value': 100})
cc.append({'beat': round(t - 0.05, 4), 'cc': 11, 'value': 0})
note('W', 69, t, t + 0.6 + 0.06, 30); note('W', 71, t + 0.6, t + 1.2 + 0.06, 60); note('W', 73, t + 1.2, t + 1.8, 60)
t += 3.0
cc.append({'beat': round(t - 0.5, 4), 'cc': 11, 'value': 100})
seq = list(range(a.lo, a.hi + 1)) + list(range(a.hi - 1, a.lo - 1, -1))
for j, p in enumerate(seq):
    on = t + 0.6 * j
    off = on + 0.6 + 0.06 if j + 1 < len(seq) else on + 1.2
    note('C', p, on, off, 30 if j == 0 else 60)
end = max(n['beat'] + n['len'] for n in notes) + 2
cc.sort(key=lambda c: (c['beat'], c['cc']))
item = {'bar': 1, 'bars': int(end // 4) + 2, 'name': 'cal', 'cc_shape': 'square', 'notes': notes, 'cc': cc}
json.dump({'item': item, 'plan': plan}, open(a.out, 'w'))
print(len(notes), 'notes, end', round(end, 1), 's, bars', item['bars'])
