"""Per-note corrections for build_pachelbel_v3.py from one render (25 nov 2026, strad_swam_v3.md).

usage: v3_corr.py MICRO.json METRICS.json NAME OUT_PREFIX [--prev PREFIX] [--gl 0.8] [--gs 0.8] [--gv 0.8]
                  [--skip 27,37] [--only-after S]
  level  : body level (micro_compare, partials) minus the reference's, median removed -> OUT_PREFIX_level.json (dB)
  shift  : arrival error (metrics_vs_ref, onset_profile) -> OUT_PREFIX_shift.json (s earlier; late arrival = positive)
  vib    : reference vib_c / render vib_c -> OUT_PREFIX_vib.json (factor on the target depth)
Each is accumulated onto --prev (the corrections the render was made with).
"""
import json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('micro'); ap.add_argument('metrics'); ap.add_argument('name'); ap.add_argument('out')
ap.add_argument('--prev', default=None)
ap.add_argument('--gl', type=float, default=0.8); ap.add_argument('--gs', type=float, default=0.8)
ap.add_argument('--gv', type=float, default=0.8); ap.add_argument('--skip', default='27,37')
ap.add_argument('--max-shift', type=float, default=0.3)
a = ap.parse_args()
skip = {int(s) for s in a.skip.split(',') if s}
D = json.load(open(a.micro)); Mt = json.load(open(a.metrics))[a.name]['per_note']
R = {o['i']: o for o in D['res']['REF']}; X = {o['i']: o for o in D['res'][a.name]}


def prev(kind):
    if not a.prev:
        return {}
    try:
        return {int(k): float(v) for k, v in json.load(open(f'{a.prev}_{kind}.json')).items()}
    except FileNotFoundError:
        return {}


pl, ps, pv = prev('level'), prev('shift'), prev('vib')
ks = [k for k in R if k in X and R[k].get('body_db') is not None and X[k].get('body_db') is not None]
e = np.array([X[k]['body_db'] - R[k]['body_db'] for k in ks]); e -= np.median(e)
lev = dict(pl)
for k, ek in zip(ks, e):
    lev[k] = round(float(np.clip(pl.get(k, 0.0) - a.gl * ek, -15, 15)), 2)
sh = dict(ps)
for k, v in Mt.items():
    k = int(k)
    if k in skip or v.get('arr_err') is None:
        continue
    sh[k] = round(float(np.clip(ps.get(k, 0.0) + a.gs * v['arr_err'] / 1000.0, -a.max_shift, a.max_shift)), 4)
vib = dict(pv)
for k in ks:
    r, x = R[k].get('vib_c'), X[k].get('vib_c')
    if r is None or x is None:
        continue
    vib[k] = round(float(np.clip(pv.get(k, 1.0) * ((r + 1.0) / (x + 1.0)) ** a.gv, 0.1, 4.0)), 3)
for kind, d in (('level', lev), ('shift', sh), ('vib', vib)):
    json.dump({str(k): v for k, v in sorted(d.items())}, open(f'{a.out}_{kind}.json', 'w'))
print(a.name, 'level |e| med', round(float(np.median(np.abs(e))), 1), 'max', round(float(np.max(np.abs(e))), 1),
      '| shift med', round(1000 * float(np.median([v for v in sh.values()])), 0), 'ms | n', len(lev), len(sh), len(vib))
