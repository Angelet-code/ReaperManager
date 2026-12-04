"""Pachelbel SSO v7: what v4_corr.py does not cover (26 nov 2026, sso_v7.md).

usage: v7_corr.py MICRO.json EXPR.json NAME OUT_PREFIX [--prev PREFIX] [--gp 0.8]
  - pitch-bend correction per note (cents, accumulated onto --prev): + gp x (intonation_c - measured intonation);
  - summary per range (slow = notes 0-15, fast = 16-44): peak_pos (median, REF), vibrato median / variation inside the
    note (vib_cv) / hits within +-5 c (micro_compare vib_c, the v6 metric), intonation error rms and correlation with the
    reference's per-note intonation, tilt (brightness).
"""
import json, os, argparse
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ap = argparse.ArgumentParser()
ap.add_argument('micro'); ap.add_argument('expr'); ap.add_argument('name'); ap.add_argument('out')
ap.add_argument('--prev', default=None); ap.add_argument('--gp', type=float, default=0.8)
a = ap.parse_args()
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
N = len(TG)
EX = json.load(open(a.expr))['res']; MI = json.load(open(a.micro))['res']
RE = {o['i']: o for o in EX['REF']}; XE = {o['i']: o for o in EX[a.name]}
R = {o['i']: o for o in MI['REF']}; X = {o['i']: o for o in MI[a.name]}
try:
    prev = {int(k): float(v) for k, v in json.load(open(a.prev + '_pb.json')).items()} if a.prev else {}
except FileNotFoundError:
    prev = {}
pb = {}
for k in range(N):
    m = XE.get(k, {}).get('intonation'); t = TG[k].get('intonation_c')
    if m is None or t is None:
        pb[k] = prev.get(k, 0.0); continue
    pb[k] = round(float(np.clip(prev.get(k, 0.0) + a.gp * (t - m), -40, 40)), 1)
json.dump({str(k): v for k, v in pb.items()}, open(a.out + '_pb.json', 'w'))


def med(v):
    v = [x for x in v if x is not None]
    return round(float(np.median(v)), 2) if v else None


out = {}
for lab, rng in (('slow', range(0, 16)), ('fast', range(16, N))):
    s = {}
    s['peak'] = [med([XE.get(k, {}).get('peak_pos') for k in rng]), med([RE.get(k, {}).get('peak_pos') for k in rng])]
    ok = [k for k in rng if X.get(k, {}).get('vib_c') is not None and R.get(k, {}).get('vib_c') is not None]
    s['vib_med'] = [med([X[k]['vib_c'] for k in ok]), med([R[k]['vib_c'] for k in ok])]
    s['vib_hit'] = f"{sum(abs(X[k]['vib_c'] - R[k]['vib_c']) <= 5 for k in ok)}/{len(ok)}"
    s['vib_cv'] = [med([XE.get(k, {}).get('vib_cv') for k in rng]), med([RE.get(k, {}).get('vib_cv') for k in rng])]
    ie = [XE[k]['intonation'] - TG[k]['intonation_c'] for k in rng if XE.get(k, {}).get('intonation') is not None]
    s['into_rms'] = round(float(np.sqrt(np.mean(np.square(ie)))), 1)
    pairs = [(XE[k]['intonation'], TG[k]['intonation_c']) for k in rng if XE.get(k, {}).get('intonation') is not None]
    s['into_r'] = round(float(np.corrcoef(*zip(*pairs))[0, 1]), 2)
    s['tilt'] = [med([XE.get(k, {}).get('tilt') for k in rng]), med([RE.get(k, {}).get('tilt') for k in rng])]
    out[lab] = s
print(a.name, 'extra', json.dumps(out))
print('into err', ' '.join(f"{k}:{XE[k]['intonation'] - TG[k]['intonation_c']:+.0f}" for k in range(N)
                           if XE.get(k, {}).get('intonation') is not None and abs(XE[k]['intonation'] - TG[k]['intonation_c']) > 6))
