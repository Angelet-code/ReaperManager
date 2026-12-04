"""Fast detached passages: per-note level from the reference peaks, via velocity or a dynamics CC.

usage: perform_shorts.py FEATURES.json MODELS.json TRACK OUT.json [--corr C.json] [--offset S]
Model fields: "short": {"mode": "vel"|"cc", "cc": n, "table": [[value, dB], ...], "ratio": 0.8, "ks": key|null,
               "shift": s, "top": value, "fixed": {cc: v}}
"""
import sys, json, argparse, math
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('features'); ap.add_argument('models'); ap.add_argument('track'); ap.add_argument('out')
ap.add_argument('--corr'); ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--dyn-gain', type=float, default=1.0)
a = ap.parse_args()
F = json.load(open(a.features)); M = json.load(open(a.models))[a.track]; S = M['short']
corr = json.load(open(a.corr)) if a.corr else {}
cdb = {int(k): v for k, v in corr.get('note_db', {}).items()}
shift = S.get('shift', 0.02) + corr.get('shift', {}).get('attack', 0.0)
notes = F['notes']
tab = np.array(S['table'], float)
o = np.argsort(tab[:, 1])
inv = lambda db: float(np.interp(db, tab[o, 1], tab[o, 0]))
fwd = lambda v: float(np.interp(v, tab[:, 0], tab[:, 1]))
pk = np.array([n['peak_db'] for n in notes])
ref_top = np.percentile(pk, 95)
top_db = fwd(S.get('top', tab[-2, 0]))
out_notes = []; ccs = []; plan = []
t0 = 0.2
if S.get('ks') is not None:
    out_notes.append({'pitch': S['ks'], 'beat': 0.1, 'len': 0.05, 'vel': 100})
for c, v in S.get('fixed', {}).items():
    ccs.append({'beat': 0.0, 'cc': int(c), 'value': v})
for k, n in enumerate(notes):
    target = top_db + a.dyn_gain * (n['peak_db'] - ref_top) + cdb.get(k, 0.0)
    val = int(round(min(127, max(1, inv(target)))))
    on = n['t'] - shift + a.offset
    nxt = notes[k + 1]['t'] - shift + a.offset if k + 1 < len(notes) else on + n['dur']
    ioi = max(0.04, nxt - on)
    L = ioi * min(0.98, S.get('ratio', 0.8) * corr.get('ratio_scale', 1.0)) if ioi < 0.25 else max(0.05, n['dur'] - 0.03)
    vel = val if S['mode'] == 'vel' else S.get('vel', 90)
    out_notes.append({'pitch': n['pitch'], 'beat': round(on, 4), 'len': round(L, 4), 'vel': int(vel)})
    if S['mode'] == 'cc':
        ccs.append({'beat': round(max(0, on - 0.012), 4), 'cc': S['cc'], 'value': val})
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': 'attack', 'vel': int(vel), 'value': val, 'on': on, 'shift': shift})
ccs.sort(key=lambda c: c['beat'])
end = max(x['beat'] + x['len'] for x in out_notes) + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': a.track, 'notes': out_notes, 'cc': ccs, 'cc_shape': 'square'}
json.dump({'track': a.track, 'item': item, 'plan': plan}, open(a.out, 'w'))
vals = [p['value'] for p in plan]
print(a.track, len(plan), 'notes; value range', min(vals), max(vals))
