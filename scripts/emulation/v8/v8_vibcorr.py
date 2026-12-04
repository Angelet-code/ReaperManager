"""Per-note vibrato depth correction for build_pachelbel_v8.py --vib-corr: factor = target / measured (vib_c of
expressive_compare on the render), accumulated onto --prev, gain --g, clipped to [0.5, 2.0]. Notes without a target
(target < 3 c) are skipped. usage: v8_vibcorr.py EXPR.json NAME BUILD.json OUT.json [--prev P.json] [--g 0.7]
"""
import json, argparse
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument('expr'); ap.add_argument('name'); ap.add_argument('build'); ap.add_argument('out')
ap.add_argument('--prev', default=None); ap.add_argument('--g', type=float, default=0.7)
a = ap.parse_args()
X = {o['i']: o for o in json.load(open(a.expr))['res'][a.name]}
R = {o['i']: o for o in json.load(open(a.expr))['res']['REF']}
plan = json.load(open(a.build))['plan']
prev = {int(k): v for k, v in json.load(open(a.prev)).items()} if a.prev else {}
out, rows = {}, []
for k, p in enumerate(plan):
    t = (p.get('vib8') or {}).get('target_c', 0)
    m = X.get(k, {}).get('vib_c')
    f0 = prev.get(k, 1.0)
    if t >= 3 and m:
        f = f0 * (t / max(m, 0.5)) ** a.g
        out[k] = round(float(np.clip(f, 0.5, 2.0)), 3)
        rows.append((k, t, m, R.get(k, {}).get('vib_c'), out[k]))
    elif k in prev:
        out[k] = f0
json.dump(out, open(a.out, 'w'))
err = [abs(m - t) for _, t, m, _, _ in rows]
print('vib: notes', len(rows), 'median |err| %.1f c' % np.median(err) if err else '', 'worst',
      sorted(rows, key=lambda r: -abs(r[2] - r[1]))[:5])
