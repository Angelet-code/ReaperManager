"""Measure the attack lab (attack_lab.py) renders - sso_v4.md section 5.

usage: attack_lab_measure.py PLAN.json PERF.wav AT.wav OUT.json
Per measured note (blocks V, VB, S, R2, P2, AV):
  body     long notes: median 10 ms RMS in [on+0.4, on+1.2]; short (0.4 s): max in [on, on+0.5]
  t6, t3   first time (ms after the note-on) the level reaches body - 6 / - 3 dB, searched after the lowest point in
           [on - 0.05, on + 0.25] (pairs: the junction with the previous note)
  rise15   from the last time <= body - 15 dB (or the junction minimum if it never falls that low) to t3, in ms
  slope80  dB gained in the first 80 ms after the start of the rise
  hf       2-8 kHz band: max in [on, on + 0.12] minus its median in the body (bow 'consonant')
  acc      max level in [on, on + 0.3] minus body (accent / overshoot)
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db

plan_p, perf_w, at_w, out_p = sys.argv[1:5]
plan = json.load(open(plan_p))['plan']
HOP = 0.002
sig = {}
for tr, w in (('PERF', perf_w), ('AT', at_w)):
    x, sr = load(w)
    t, db = rms_db(x, sr, hop_s=HOP, win_s=0.01)
    sos = signal.butter(4, [2000, 8000], btype='band', fs=sr, output='sos')
    tb, hb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.01)
    sig[tr] = (t, db, tb, hb)
res = []
for p in plan:
    if p['block'] not in ('V', 'VB', 'S', 'R2', 'P2', 'AV'):
        continue
    t, db, tb, hb = sig[p['track']]
    on = p['on']; ln = p['off'] - p['on']
    long_ = ln >= 0.9
    wb = (t >= on + 0.4) & (t <= on + 1.2) if long_ else (t >= on) & (t <= on + 0.5)
    body = float(np.median(db[wb])) if long_ else float(db[wb].max())
    wj = np.where((t >= on - 0.05) & (t <= on + 0.25))[0]
    j0 = wj[int(np.argmin(db[wj]))]
    aft = np.arange(j0, len(t)); aft = aft[t[aft] <= on + 1.5]
    first = lambda th: (aft[db[aft] >= th][0] if (db[aft] >= th).any() else None)
    j6, j3 = first(body - 6), first(body - 3)
    r = dict(p)
    r.update({'body': round(body, 1), 'floor': round(float(db[j0] - body), 1)})
    if j3 is not None:
        under = np.where((t >= t[j0]) & (t <= t[j3]) & (db <= body - 15))[0]
        js = under[-1] if len(under) else j0
        k80 = min(len(t) - 1, js + int(round(0.08 / HOP)))
        r.update({'t6': round(1000 * (t[j6] - on)), 't3': round(1000 * (t[j3] - on)), 'rise15': round(1000 * (t[j3] - t[js])),
                  'slope80': round(float(db[k80] - db[js]), 1)})
    wh = (tb >= on) & (tb <= on + 0.12); whb = (tb >= on + 0.4) & (tb <= on + 1.2) if long_ else (tb >= on + 0.15) & (tb <= on + 0.35)
    r['hf'] = round(float(hb[wh].max() - np.median(hb[whb])), 1) if wh.any() and whb.any() else None
    r['acc'] = round(float(db[(t >= on) & (t <= on + 0.3)].max() - body), 1)
    res.append(r)
json.dump(res, open(out_p, 'w'), indent=0)
names = 'C C# D D# E F F# G G# A A# B'.split()
nm = lambda q: names[q % 12] + str(q // 12 - 1)
for blk in ('V', 'VB', 'AV'):
    rows = [r for r in res if r['block'] == blk]
    if not rows:
        continue
    print(f'\n## {blk}: rise -15->-3 dB (ms) / t-3 dB (ms) / hf / acc / body, per velocity')
    for dur in sorted({r.get('dur') for r in rows}, reverse=True):
        for q in sorted({r['pitch'] for r in rows}, reverse=True):
            line = [r for r in rows if r.get('dur') == dur and r['pitch'] == q]
            print(f"{nm(q):4s} {dur:.1f}s  " + '  '.join(f"v{r['vel']}:{r.get('rise15')}/{r.get('t3')}/{r['hf']}/{r['acc']}/{r['body']}" for r in line))
for blk in ('S', 'R2', 'P2'):
    rows = [r for r in res if r['block'] == blk]
    print(f'\n## {blk}')
    for r in rows:
        print(f"  {r.get('shape') or r.get('case')} v{r['vel']}: rise15 {r.get('rise15')} ms, t6 {r.get('t6')}, t3 {r.get('t3')}, slope80 {r.get('slope80')} dB, floor {r['floor']}, hf {r['hf']}, acc {r['acc']}, body {r['body']}")
