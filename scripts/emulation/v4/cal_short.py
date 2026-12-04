"""Per-pitch calibration MIDI for SSO Solo Violin - All techniques shorts (Close mic), 25 nov 2026 (sso_v4.md).

usage: cal_short.py OUT_ITEM.json [--lo 58 --hi 88] [--vel 90] [--t0 1.0]
Blocks (60 BPM, beat = second), CC1 90, CC11 100, CC21 40 (as SSO SPIC v2):
  S  spiccato (keyswitch 1), every pitch lo..hi, velocity --vel, IOI 0.45 s, written 0.3 s
  T  staccato (keyswitch 2), same
  VS / VT  velocity sweep on D5 and B4 (20..127), spiccato / staccato
Writes {"item": ..., "plan": [{block, pitch, on, off, vel}]}.
"""
import json, argparse

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--lo', type=int, default=58); ap.add_argument('--hi', type=int, default=88)
ap.add_argument('--vel', type=int, default=90); ap.add_argument('--t0', type=float, default=1.0)
a = ap.parse_args()
notes, plan = [], []
cc = [{'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'cc': 1, 'value': 90}, {'beat': 0.0, 'cc': 11, 'value': 100},
      {'beat': 0.0, 'cc': 21, 'value': 40}]


def note(block, p, on, vel, ln=0.3):
    notes.append({'pitch': p, 'beat': round(on, 4), 'len': ln, 'vel': vel})
    if block:
        plan.append({'block': block, 'pitch': p, 'on': round(on, 4), 'off': round(on + ln, 4), 'vel': vel})


t = a.t0
for block, ks in (('S', 1), ('T', 2)):
    note(None, ks, t - 0.4, 100, 0.05)
    for p in range(a.lo, a.hi + 1):
        note(block, p, t, a.vel); t += 0.45
    t += 0.5
    for p in (74, 71):
        for v in (20, 40, 60, 80, 100, 120, 127):
            note('V' + block, p, t, v); t += 0.45
    t += 0.8
end = t + 1
item = {'bar': 1, 'bars': int(end // 4) + 2, 'name': 'cal AT', 'cc_shape': 'square', 'notes': notes, 'cc': cc}
json.dump({'item': item, 'plan': plan}, open(a.out, 'w'))
print(len(notes), 'notes, end', round(end, 1), 's, bars', item['bars'])
