"""Lag between the note-shape level contour of a render (or of its CC11/CC1 curve) and the reference.

usage: contour_lag.py REF_FEAT.json REN_FEAT.json [--midi RPP_MIDI.json --track NAME] [--kinds PLAN.json]
Level series (5 ms frames, dB) are detrended with a 1.2 s moving average (removes the phrase dynamic), limited to
frames inside notes, and cross-correlated for lags -400..+400 ms. Printed lag = how much EARLIER the render (or the CC curve) moves than the reference (+ = early, - = late).
With --midi: the same for the CC-predicted contour 20*log10(CC11/127) (what the generator asked for).
"""
import sys, json, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('ren')
ap.add_argument('--midi'); ap.add_argument('--track'); ap.add_argument('--plan')
ap.add_argument('--cc', type=int, default=11)
a = ap.parse_args()
R = json.load(open(a.ref)); X = json.load(open(a.ren))
HOP = 0.005
g = np.arange(R['notes'][0]['t'] - 0.3, R['notes'][-1]['t'] + R['notes'][-1]['dur'], HOP)


def series(F):
    t = np.array(F['frames']['t']); d = np.array(F['frames']['db'])
    return np.interp(g, t, d)


def hp(v):
    return v - uniform_filter1d(v, int(1.2 / HOP), mode='nearest')


mask = np.zeros(len(g), bool)
kinds = json.load(open(a.plan))['plan'] if a.plan else None
masks = {'all': mask.copy()}
for k, n in enumerate(R['notes']):
    w = (g >= n['t']) & (g < n['t'] + n['dur'])
    masks['all'] |= w
    if kinds:
        masks.setdefault(kinds[k]['kind'], np.zeros(len(g), bool))
        masks[kinds[k]['kind']] |= w
r = hp(series(R)); x = hp(series(X))
cands = {'render': x}
if a.midi:
    it = json.load(open(a.midi))[a.track]['items'][0]
    p = it['cc'][str(a.cc)]
    ts = np.array([q[0] for q in p]); vs = np.array([q[1] for q in p], float)
    j = np.clip(np.searchsorted(ts, g, side='right') - 1, 0, len(vs) - 1)
    ccdb = 20 * np.log10(np.maximum(vs[j], 1) / 127)
    cands[f'CC{a.cc} curve'] = hp(ccdb)
L = int(0.4 / HOP)
for name, v in cands.items():
    for mk, m in masks.items():
        best = []
        for lag in range(-L, L + 1):
            # compare v(t + lag) with r(t): positive best lag => v is LATE; negative => v is EARLY
            if lag >= 0:
                a1, b1, mm = v[lag:], r[:len(r) - lag], m[:len(m) - lag]
            else:
                a1, b1, mm = v[:lag], r[-lag:], m[-lag:]
            if mm.sum() < 50:
                best.append(np.nan); continue
            best.append(np.corrcoef(a1[mm], b1[mm])[0, 1])
        best = np.array(best)
        i = int(np.nanargmax(best)); c0 = best[L]
        print(f'{name:12s} {mk:7s} n={int(m.sum()*HOP):3d}s  lead {-(i - L) * HOP * 1000:+5.0f} ms (corr {best[i]:.2f}; at 0 ms {c0:.2f})')
