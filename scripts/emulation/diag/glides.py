"""Audible glide (portamento) at each legato transition: time the pitch spends between the old and the new note
(leaving the old note by > 35 cents until reaching the new one within 35 cents), from ref_features frames 'midi'.

usage: glides.py REF_FEAT.json PLAN.json NAME=FEAT.json ...
"""
import sys, json
import numpy as np

R = json.load(open(sys.argv[1])); plan = json.load(open(sys.argv[2]))['plan']
items = [('REF', R)] + [(s.split('=', 1)[0], json.load(open(s.split('=', 1)[1]))) for s in sys.argv[3:]]
sel = [k for k, p in enumerate(plan) if k > 0 and p['kind'] in ('slur', 'rebow', 'port') and R['notes'][k]['pitch'] != R['notes'][k - 1]['pitch']]
print(f'legato transitions with a pitch change: {len(sel)}')
print('  name      glide ms median  p75   max   transitions with glide > 80 ms / > 150 ms')
for nm, F in items:
    t = np.array(F['frames']['t']); m = np.array([np.nan if v is None else v for v in F['frames']['midi']], float)
    gl = []
    for k in sel:
        p0 = R['notes'][k - 1]['pitch']; p1 = R['notes'][k]['pitch']; tk = R['notes'][k]['t']
        w = (t > tk - 0.45) & (t < tk + 0.35)
        tt = t[w]; mm = m[w]
        on_old = np.where(np.abs(mm - p0) < 0.35)[0]; on_new = np.where(np.abs(mm - p1) < 0.35)[0]
        if len(on_old) == 0 or len(on_new) == 0:
            continue
        last_old = on_old[on_old < on_new[-1]]
        if len(last_old) == 0:
            continue
        lo = last_old[-1]; first_new = on_new[on_new > lo]
        if len(first_new) == 0:
            continue
        gl.append(1000 * (tt[first_new[0]] - tt[lo]))
    gl = np.array(gl)
    print(f'  {nm:8s}  {np.median(gl):6.0f}  {np.percentile(gl,75):6.0f} {gl.max():6.0f}   {np.sum(gl>80):2d} / {np.sum(gl>150):2d}  (of {len(gl)})')
