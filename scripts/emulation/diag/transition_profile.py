"""Average level profile around legato transitions (reference note time t_k = 0), render vs reference.

usage: transition_profile.py REF_FEAT.json PLAN.json NAME=FEAT.json [NAME=FEAT.json ...] [--kinds slur,rebow] [--midi RPP_MIDI.json --track T --cc 11]
Prints the median profile (dB relative to the median of [-0.6, +0.6] s) every 40 ms from -0.48 to +0.36 s, and
the number of separate dips (local minima at least 3 dB under both neighbouring maxima) per transition.
"""
import sys, json, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('plan'); ap.add_argument('items', nargs='+')
ap.add_argument('--kinds', default='slur,rebow')
ap.add_argument('--midi'); ap.add_argument('--track'); ap.add_argument('--cc', type=int, default=11)
a = ap.parse_args()
R = json.load(open(a.ref)); plan = json.load(open(a.plan))['plan']
kinds = a.kinds.split(',')
rel = np.arange(-0.6, 0.6001, 0.005)
sel = [k for k, p in enumerate(plan) if p['kind'] in kinds and k > 0
       and R['notes'][k - 1]['dur'] > 0.5 and R['notes'][k]['dur'] > 0.4]
print('transitions:', len(sel), 'kinds', kinds)


def prof(F):
    t = np.array(F['frames']['t']); d = uniform_filter1d(np.array(F['frames']['db']), 6, mode='nearest')
    out = []
    for k in sel:
        tk = R['notes'][k]['t']
        v = np.interp(tk + rel, t, d); out.append(v - np.median(v))
    return np.array(out)


def ndips(P):
    n = []
    for v in P:
        c = 0
        for j in range(8, len(v) - 8, 2):
            if v[j] == v[j - 8:j + 9].min():
                lm = v[max(0, j - 40):j].max(); rm = v[j + 1:j + 41].max() if j + 1 < len(v) else v[j]
                if lm - v[j] >= 3 and rm - v[j] >= 3:
                    c += 1
        n.append(c)
    return np.array(n)


cols = [('REF', prof(R))]
for it in a.items:
    nm, f = it.split('=', 1)
    cols.append((nm, prof(json.load(open(f)))))
if a.midi:
    m = json.load(open(a.midi))[a.track]['items'][0]['cc'][str(a.cc)]
    ts = np.array([q[0] for q in m]); vs = np.array([q[1] for q in m], float)
    P = []
    for k in sel:
        tk = R['notes'][k]['t']
        j = np.clip(np.searchsorted(ts, tk + rel, side='right') - 1, 0, len(vs) - 1)
        v = 20 * np.log10(np.maximum(vs[j], 1) / 127); P.append(v - np.median(v))
    cols.append((f'CC{a.cc}dB', np.array(P)))
show = np.arange(-0.48, 0.3601, 0.04)
idx = [int(round((s + 0.6) / 0.005)) for s in show]
print('   t(ms) ' + ' '.join(f'{nm:>9s}' for nm, _ in cols))
for s, i in zip(show, idx):
    print(f'  {1000*s:+6.0f} ' + ' '.join(f'{np.median(P[:, i]):9.1f}' for _, P in cols))
print('  min@ms ' + ' '.join(f'{1000*rel[int(np.argmin(np.median(P,0)))]:+9.0f}' for _, P in cols))
print('  dips/tr' + ' '.join(f'{np.mean(ndips(P)):9.2f}' for _, P in cols))
print('  >=2dips' + ' '.join(f'{np.mean(ndips(P) >= 2):9.2f}' for _, P in cols))
