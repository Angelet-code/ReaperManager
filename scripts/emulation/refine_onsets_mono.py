"""Refine score-aligned onsets of a monophonic line with its pitch track (pitch-change frames) and level dips.

usage: refine_onsets_mono.py ALIGN.json TRANSCRIPTION.json OUT.json [--win 0.07]
TRANSCRIPTION.json: transcribe_mono.py output (frames t/midi/db, 5 ms).
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('align'); ap.add_argument('trans'); ap.add_argument('out')
ap.add_argument('--win', type=float, default=0.07)
a = ap.parse_args()
A = json.load(open(a.align)); T = json.load(open(a.trans))
ft = np.array(T['frames']['t']); fm = np.array([np.nan if v is None else v for v in T['frames']['midi']]); fd = np.array(T['frames']['db'])
q = np.where(np.isfinite(fm), np.round(fm), -1)
N = A['notes']
src = []
for k, n in enumerate(N):
    t0 = n['t_dtw']; lo = np.searchsorted(ft, t0 - a.win); hi = np.searchsorted(ft, t0 + a.win)
    new = None
    if k > 0 and N[k - 1]['pitch'] != n['pitch']:
        for j in range(lo, hi):
            if q[j] == n['pitch'] and np.all(q[j:j + 6] == n['pitch']):
                # step back over the glide: first frame within 1 semitone of the target
                jj = j
                while jj > lo and np.isfinite(fm[jj - 1]) and abs(fm[jj - 1] - n['pitch']) < 1.0 and q[jj - 1] != N[k - 1]['pitch']:
                    jj -= 1
                new = ft[jj]; src.append('pitch'); break
    if new is None:
        seg = fd[lo:hi]
        if len(seg) > 4:
            j = lo + int(np.argmin(seg))
            # onset = where the level has risen 3 dB above the dip
            r = np.where(fd[j:hi] > fd[j] + 3)[0]
            new = ft[j + r[0]] if len(r) else ft[j]; src.append('dip')
        else:
            new = t0; src.append('dtw')
    n['t'] = round(float(new), 4)
# outliers vs a local linear fit (11 notes) fall back to the fit
t = np.array([n['t'] for n in N]); qn = np.array([n['qn'] for n in N])
for k in range(len(N)):
    s = slice(max(0, k - 5), min(len(N), k + 6))
    p = np.polyfit(qn[s], t[s], 1)
    if abs(t[k] - np.polyval(p, qn[k])) > 0.06:
        N[k]['t'] = round(float(np.polyval(p, qn[k])), 4); src[k] = 'fit'
for k in range(1, len(N)):
    if N[k]['t'] <= N[k - 1]['t'] + 0.03:
        N[k]['t'] = round(N[k - 1]['t'] + 0.03, 4)
for k, n in enumerate(N):
    nxt = next((m for m in N[k + 1:] if m['qn'] >= n['qn'] + n['len_qn'] - 1e-6), None)
    n['dur'] = round((nxt['t'] if nxt else n['t'] + 0.2) - n['t'], 4)
json.dump({**A, 'notes': N}, open(a.out, 'w'))
from collections import Counter
t = np.array([n['t'] for n in N]); ioi = np.diff(t)
print(Counter(src), f'IOI median {1000*np.median(ioi):.0f} ms p5 {1000*np.percentile(ioi,5):.0f} p95 {1000*np.percentile(ioi,95):.0f}')
