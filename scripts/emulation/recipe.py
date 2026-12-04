"""Summarise generated MIDI as reusable recipes: CC contour per note class (normalised note time 0..1),
velocity and timing offsets by transition kind.

usage: recipe.py GEN.json [--min-dur 0.9] [--max-dur 99]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('gen'); ap.add_argument('--min-dur', type=float, default=0.9); ap.add_argument('--max-dur', type=float, default=99)
a = ap.parse_args()
G = json.load(open(a.gen)); it = G['item']; plan = G['plan']
notes = [n for n in it['notes'] if n['pitch'] > 11]
ccnums = sorted({c['cc'] for c in it['cc'] if 'cc' in c})
series = {k: (np.array([c['beat'] for c in it['cc'] if c.get('cc') == k]), np.array([c['value'] for c in it['cc'] if c.get('cc') == k])) for k in ccnums}
print('track', G['track'], '| notes', len(notes))
kinds = {}
for p in plan:
    kinds.setdefault(p['kind'], []).append(p)
for k, ps in kinds.items():
    print(f"  {k:7s} n={len(ps):3d} vel {sorted(set(p['vel'] for p in ps))} note-on earlier by {1000*np.median([p['shift'] for p in ps]):.0f} ms")
sel = [n for n in notes if a.min_dur <= n['len'] <= a.max_dur]
print(f'  notes with {a.min_dur}-{a.max_dur} s: {len(sel)}')
for k in ccnums:
    t, v = series[k]
    if len(t) < 2:
        continue
    prof = []
    for n in sel:
        q = np.linspace(n['beat'], n['beat'] + n['len'], 11)
        prof.append(np.interp(q, t, v))
    if not prof:
        continue
    P = np.array(prof)
    print(f"  CC{k:<3d} median contour 0..100%: " + ' '.join(f'{x:4.0f}' for x in np.median(P, axis=0)) +
          f" | p10/p90 of note means {np.percentile(P.mean(1),10):.0f}/{np.percentile(P.mean(1),90):.0f}")
