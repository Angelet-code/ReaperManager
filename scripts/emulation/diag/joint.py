"""Join the per-note MIDI table (midi_stats.py --json) with per-note audio metrics (render_notes.py) and test
whether timbre/level jumps follow the dynamics CC.

usage: joint.py MIDI_ROWS.json AUDIO_ROWS.json REF_AUDIO_ROWS.json [--cc 1] [--layer 88] [--min-dur 0.25]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('midi'); ap.add_argument('aud'); ap.add_argument('ref')
ap.add_argument('--cc', type=int, default=1); ap.add_argument('--layer', type=float, action='append')
ap.add_argument('--min-dur', type=float, default=0.25)
a = ap.parse_args()
M = json.load(open(a.midi)); A = json.load(open(a.aud)); R = json.load(open(a.ref))
c = a.cc
dur = np.array([x['end'] - x['t'] for x in A])
ok = dur >= a.min_dur
cm = np.array([m[f'cc{c}_mean'] for m in M]); pit = np.array([m['pitch'] for m in M], float)
br = np.array([x['bright_db'] for x in A]); rbr = np.array([x['bright_db'] for x in R])
lev = np.array([x['lev_db'] for x in A]); rlev = np.array([x['lev_db'] for x in R])
# brightness explained by pitch (+ CC): least squares
X1 = np.c_[np.ones(len(pit)), pit]; X2 = np.c_[X1, cm]
def r2(X, y, m):
    b, *_ = np.linalg.lstsq(X[m], y[m], rcond=None); res = y[m] - X[m] @ b
    return 1 - res.var() / y[m].var(), b
r2p, _ = r2(X1, br, ok); r2c, b = r2(X2, br, ok)
print(f'brightness ~ pitch: R2 {r2p:.2f}; ~ pitch + CC{c}: R2 {r2c:.2f} (slope {b[2]*10:+.2f} dB per 10 CC)')
rr2p, _ = r2(X1, rbr, ok)
# consecutive-note deltas (both notes long enough, adjacent)
adj = np.array([ok[i] and ok[i - 1] and (A[i]['t'] - A[i - 1]['end'] < 0.1) for i in range(1, len(A))])
dcc = np.diff(cm)[adj]; dbr = np.diff(br)[adj]; drbr = np.diff(rbr)[adj]; dpit = np.diff(pit)[adj]
# remove the pitch part of the brightness change using the reference's own pitch slope
print(f'adjacent note pairs: {adj.sum()}; corr(dBright, dCC{c}) render {np.corrcoef(dcc, dbr)[0,1]:+.2f}; corr(dBright render, dBright ref) {np.corrcoef(dbr, drbr)[0,1]:+.2f}')
big = np.abs(dcc) >= 30
print(f'  pairs with |dCC{c}| >= 30: {big.sum()} -> median |dBright| render {np.median(np.abs(dbr[big])):.1f} dB vs ref {np.median(np.abs(drbr[big])):.1f} dB;'
      f' pairs with |dCC{c}| < 10: {(np.abs(dcc)<10).sum()} -> render {np.median(np.abs(dbr[np.abs(dcc)<10])):.1f} vs ref {np.median(np.abs(drbr[np.abs(dcc)<10])):.1f}')
xs = np.abs(dbr) - np.abs(drbr)
print(f'  excess |dBright| render - ref: median {np.median(xs):+.1f} dB, p90 {np.percentile(xs,90):+.1f} dB')
for L in (a.layer or []):
    lo = np.array([m[f'cc{c}_min'] for m in M]); hi = np.array([m[f'cc{c}_max'] for m in M])
    inside = int(np.sum((lo < L - 5) & (hi > L + 5)))
    across = int(np.sum((cm[1:] - L) * (cm[:-1] - L) < 0))
    print(f'  layer boundary ~{L:.0f}: notes whose CC{c} crosses it inside the note {inside}/{len(M)}; consecutive notes on opposite sides {across}/{len(M)-1}')
# level: per-note error after global offset, vs CC
off = np.median(lev - rlev); err = lev - off - rlev
print(f'level error after offset {off:+.1f} dB: rms {np.sqrt(np.mean(err[ok]**2)):.1f} dB; corr(err, CC{c}) {np.corrcoef(err[ok], cm[ok])[0,1]:+.2f}')
