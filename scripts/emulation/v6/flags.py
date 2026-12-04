"""Per-note check of a v6 render against the reference (sso_v6.md): jump / step / hole / vibrato beyond the targets.
usage: flags.py MICRO.json NAME [PLAN.json]"""
import json, sys
import numpy as np
mc = json.load(open(sys.argv[1])); nm = sys.argv[2]
plan = json.load(open(sys.argv[3]))['plan'] if len(sys.argv) > 3 else None
by = {n: {o['i']: o for o in mc['res'][n]} for n in mc['res']}
R, V = by['REF'], by[nm]
e = [V[k]['step_db'] - R[k]['step_db'] for k in V if V[k].get('step_db') is not None and R.get(k, {}).get('step_db') is not None]
med = float(np.median(e))
cnt = {'JUMP': 0, 'STEP': 0, 'HOLE': 0, 'VIB': 0}
for k in sorted(V):
    r, v = R[k], V[k]; fl = []
    if v.get('jump_db') and r.get('jump_db') and v['jump_db'] - r['jump_db'] > 3: fl.append('JUMP %.1f vs %.1f' % (v['jump_db'], r['jump_db']))
    if v.get('step_db') is not None and r.get('step_db') is not None and abs(v['step_db'] - r['step_db'] - med) > 3: fl.append('STEP %.1f vs %.1f' % (v['step_db'], r['step_db']))
    if v.get('hole_db') is not None and r.get('hole_db') is not None and v['hole_db'] - r['hole_db'] < -3: fl.append('HOLE %.1f vs %.1f' % (v['hole_db'], r['hole_db']))
    if v.get('vib_c') is not None and abs(v['vib_c'] - r['vib_c']) > 5: fl.append('VIB %.1f vs %.1f' % (v['vib_c'], r['vib_c']))
    for f in fl: cnt[f.split()[0]] += 1
    if fl: print(k, r['pitch'], (plan[k]['kind'] + ' ' + plan[k]['vib']) if plan else '', r['t'], '; '.join(fl))
print('counts', cnt)
