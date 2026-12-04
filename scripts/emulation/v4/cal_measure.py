"""Measure a per-pitch calibration render (cal_perf.py / cal_short.py plan) - sso_v4.md.

usage: cal_measure.py PLAN.json RENDER.wav OUT.json [--mode perf|short]
perf : per note, sustained level = median 30 ms RMS in [on+0.30, on+0.80] (attacks, blocks A/B) or
       [on+0.25, on+0.55] (legato block C), pitch arrival (first 25 ms within +-45 c) for C.
short: per note, peak 30 ms RMS in [on, on+0.15] and mean level in [on, on+0.12] (one-shots).
Prints a per-pitch table and writes {pitch: {...}}.
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('plan'); ap.add_argument('wav'); ap.add_argument('out'); ap.add_argument('--mode', default='perf')
a = ap.parse_args()
plan = json.load(open(a.plan))['plan']
x, sr = load(a.wav)
t, db = rms_db(x, sr, hop_s=0.005, win_s=0.03)
tf, f0, ap_ = yin(x, sr, fmin=180, fmax=2600, hop_s=0.005)
cents = 100 * hz_to_midi(np.where(np.isfinite(f0), f0, 1.0))
res = {}
for k, p in enumerate(plan):
    on = p['on']; key = str(p['pitch'])
    r = res.setdefault(key, {})
    if a.mode == 'short':
        w = (t >= on) & (t <= on + 0.15)
        r.setdefault(p['block'] + '_peak', []).append(round(float(db[w].max()), 2))
        w2 = (t >= on) & (t <= on + 0.12)
        r.setdefault(p['block'] + '_mean', []).append(round(float(10 * np.log10(np.mean(10 ** (db[w2] / 10)))), 2))
        continue
    if p['block'] in ('A', 'B'):
        w = (t >= on + 0.30) & (t <= on + 0.80)
        r.setdefault(p['block'], []).append(round(float(np.median(db[w])), 2))
    elif p['block'] == 'C':
        w = (t >= on + 0.25) & (t <= on + 0.55)
        prev = plan[k - 1]['pitch'] if k and plan[k - 1]['block'] == 'C' else None
        tag = 'Cup' if prev is not None and p['pitch'] > prev else ('Cdn' if prev is not None else 'C0')
        r.setdefault(tag, []).append(round(float(np.median(db[w])), 2))
        ok = np.isfinite(f0) & (np.abs(cents - 100 * p['pitch']) < 45)
        idx = np.where((tf >= on) & (tf <= on + 0.5))[0]
        arr = None
        for j in idx:
            if j + 5 < len(ok) and ok[j:j + 5].all():
                arr = round(1000 * (tf[j] - on)); break
        r.setdefault(tag + '_arr', []).append(arr)
json.dump(res, open(a.out, 'w'), indent=0)
names = 'C C# D D# E F F# G G# A A# B'.split()
for key in sorted(res, key=int):
    p = int(key); r = res[key]
    print(f"{names[p % 12] + str(p // 12 - 1):4s} {p:3d} " + ' '.join(f"{k}={v}" for k, v in r.items()))
