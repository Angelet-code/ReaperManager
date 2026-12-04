"""Measured vibrato extent of a render (0.25 s windows, ref_features frames 'vib') against the vibrato CC in force,
binned by CC value. Distinguishes a switch (bimodal) from a crossfade (graded) and shows where the written CC sits.

usage: vib_vs_cc.py REN_FEAT.json RPP_MIDI.json TRACK [--cc 21] [--lag 0.0]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('ren'); ap.add_argument('midi'); ap.add_argument('track')
ap.add_argument('--cc', type=int, default=21); ap.add_argument('--lag', type=float, default=0.0)
ap.add_argument('--bins', default='0,40,50,56,62,68,74,80,90,128')
a = ap.parse_args()
X = json.load(open(a.ren))
t = np.array(X['frames']['t']); v = np.array([np.nan if q is None else q for q in X['frames']['vib']], float)
m = json.load(open(a.midi))[a.track]['items'][0]['cc'][str(a.cc)]
ts = np.array([q[0] for q in m]); vs = np.array([q[1] for q in m], float)
ok = np.isfinite(v)
# the vib window is 0.25 s centred on t: take the CC averaged over that window
cc = np.array([np.mean(vs[np.clip(np.searchsorted(ts, np.linspace(tt - 0.125, tt + 0.125, 6) - a.lag, side='right') - 1, 0, len(vs) - 1)]) for tt in t[ok]])
vv = v[ok]
edges = [float(e) for e in a.bins.split(',')]
print(f'{a.track}: windows {len(vv)}; CC{a.cc} in force -> vibrato extent (cents) median [p25-p75], share of windows with extent > 10 c')
for lo, hi in zip(edges[:-1], edges[1:]):
    w = (cc >= lo) & (cc < hi)
    if w.sum() < 5:
        continue
    print(f'  CC{a.cc} {lo:3.0f}-{hi:3.0f}: n {w.sum():4d} ({100*w.mean():4.1f} %)  ext {np.median(vv[w]):5.1f} [{np.percentile(vv[w],25):4.1f}-{np.percentile(vv[w],75):4.1f}]  >10c {100*np.mean(vv[w]>10):4.0f} %')
