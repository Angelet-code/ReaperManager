"""Attack lab 2 (sso_v4.md section 5): per-pitch attack velocity for the Performance patch, Close.
usage: attack_lab2.py OUT.json
  A2  isolated attacks (silence 0.9 s > the 750 ms round-robin reset): every pitch Pachelbel uses x velocity
      45/60/80/100/127, note 1.0 s, CC1 60, CC11 100, CC21 100
  RR  chained attacks (gap 0.1 s, no reset): F#4 and B4, velocity 60 and 100, 4 notes each, IOI 0.6 s
"""
import json, sys, math
P = [59, 62, 64, 66, 67, 69, 71, 73, 74, 76, 78, 81]
notes, cc, plan = [], [], []
for c, v in ((64, 0), (1, 60), (11, 0), (21, 100)):
    cc.append({'beat': 0.0, 'cc': c, 'value': v})
for j, (p, v) in enumerate([(69, 30), (71, 60), (73, 80), (74, 100), (76, 60)]):  # silent warm-up
    notes.append({'pitch': p, 'beat': round(0.05 + 0.22 * j, 3), 'len': 0.28 if j < 4 else 0.2, 'vel': v})
cc.append({'beat': 1.6, 'cc': 11, 'value': 100})
t = 2.5
for p in P:
    for v in (45, 60, 80, 100, 127):
        notes.append({'pitch': p, 'beat': round(t, 3), 'len': 1.0, 'vel': v}); plan.append({'block': 'A2', 'pitch': p, 'vel': v, 'on': round(t, 3), 'off': round(t + 1.0, 3)}); t += 1.9
t += 0.5
for p in (66, 71):
    for v in (60, 100):
        for j in range(4):
            on = t + 0.6 * j
            notes.append({'pitch': p, 'beat': round(on, 3), 'len': 0.5, 'vel': v}); plan.append({'block': 'RR', 'pitch': p, 'vel': v, 'n': j, 'on': round(on, 3), 'off': round(on + 0.5, 3)})
        t += 0.6 * 4 + 1.5
end = t + 1
json.dump({'item': {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': 'attack lab 2', 'cc_shape': 'square', 'notes': notes, 'cc': cc},
           'plan': plan, 'end': end}, open(sys.argv[1], 'w'))
print(len(notes), 'notes, end', round(end, 1))
