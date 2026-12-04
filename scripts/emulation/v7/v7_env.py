"""Pachelbel SSO v7: fine envelope correction measured on a render (26 nov 2026, sso_v7.md section 3).

usage: v7_env.py RENDER.wav BUILD.json OUT_env.json [--gain 0.7] [--fine-s 0.03] [--coarse-s 0.15] [--fine-until 0.35]
Why: after every legato transition the SSO sample peaks at the arrival (~0.10 s) and sags 5-9 dB at 0.12-0.20 s (the
crossfade into the sustain sample); a slow note's sample also crescendos to its end. Per-segment corrections (60-140 ms
segments, v4_corr.py) cannot follow the sag's edge, and v7c-e measured 6-12 dB "jumps" inside notes there.
How: on the note's own partials (46 ms STFT, hop 5 ms), on a 10 ms grid, inside [t_k + 0.06, t_k+1 - 0.06] (the joins
stay with the floor and fill), error e(t) = level - target curve (BUILD.json curves.target, i.e. level_db + contour10)
- global median. Smoothed per note: 30 ms in the note's first --fine-until seconds (and up to the late-vibrato switch +
0.3 s), 150 ms after it (a boxcar with its zero at ~6.7 Hz: the vibrato's amplitude ripple is left alone). New
correction = (written - base curve of BUILD.json) - gain x smoothed error, linear across the joins, clipped +-9 dB.
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ap = argparse.ArgumentParser()
ap.add_argument('render'); ap.add_argument('build'); ap.add_argument('out')
ap.add_argument('--gain', type=float, default=0.7); ap.add_argument('--fine-s', type=float, default=0.03)
ap.add_argument('--coarse-s', type=float, default=0.15); ap.add_argument('--fine-until', type=float, default=0.35)
ap.add_argument('--clip', type=float, default=9.0); ap.add_argument('--pre', type=float, default=0.06)
ap.add_argument('--post', type=float, default=0.06)
a = ap.parse_args()
S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']
N = len(S)
B = json.load(open(a.build)); C = B['curves']; plan = B['plan']; summ = B['summary']
dt = C['dt']; ts = C['t0'] + dt * np.arange(len(C['base']))
base = np.array(C['base']); target = np.array(C['target']); lev_pre = np.array(C['lev_pre'])
r_prev = lev_pre - base
late_map = {int(k): float(v) for k, v in (summ.get('late_at_map') or {}).items()}

x, sr = load(a.render)
nper = int(0.046 * sr); hop = int(0.005 * sr)
f, tf, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - hop, nfft=8192, boundary=None, padded=False)
tf = tf + nper / 2 / sr; P = np.abs(Z) ** 2


def smooth(v, n):
    if n <= 1:
        return v.copy()
    c = np.concatenate([[0.0], np.cumsum(v)]); out = np.empty_like(v); h = n // 2
    for i in range(len(v)):
        lo, hi = max(0, i - h), min(len(v), i + h + 1); out[i] = (c[hi] - c[lo]) / (hi - lo)
    return out


wins = []
for k in range(N):
    t = S[k]['t']; tn = S[k + 1]['t'] if k + 1 < N else t + S[k]['dur']
    w = np.where((ts >= t + a.pre) & (ts <= tn - a.post))[0]
    if len(w) < 5:
        continue
    hz = 440 * 2 ** ((S[k]['pitch'] - 69) / 12); m = np.zeros(len(f), bool)
    for h in range(1, 11):
        if h * hz < sr / 2 - 500:
            m |= (f >= h * hz * 2 ** (-40 / 1200)) & (f <= h * hz * 2 ** (40 / 1200))
    fr = (tf >= ts[w[0]] - 0.05) & (tf <= ts[w[-1]] + 0.05)
    E = np.interp(ts[w], tf[fr], 10 * np.log10(P[m][:, fr].sum(0) + 1e-12))
    wins.append((k, w, E - target[w]))
cglob = float(np.median(np.concatenate([e for _, _, e in wins])))
rt, rv = [], []
stats = {'slow': [], 'fast': []}
for k, w, e in wins:
    e = e - cglob
    t = S[k]['t']; rel = ts[w] - t
    fu = a.fine_until
    if plan[k].get('vib7') == 'late':
        fu = max(fu, late_map.get(k, summ.get('late_at', 0.2)) + 0.3)
    wf = np.clip((fu + 0.05 - rel) / 0.1, 0.0, 1.0)
    s = wf * smooth(e, int(round(a.fine_s / dt))) + (1 - wf) * smooth(e, int(round(a.coarse_s / dt)))
    rt.extend(ts[w]); rv.extend(r_prev[w] - a.gain * s)
    stats['slow' if k < 16 else 'fast'].append(float(np.sqrt(np.mean(e ** 2))))
r = np.clip(np.interp(ts, np.array(rt), np.array(rv)), -a.clip, a.clip)
json.dump({'t0': float(ts[0]), 'dt': dt, 'r': [round(float(v), 3) for v in r]}, open(a.out, 'w'))
print('env: error rms per note, median slow %.2f fast %.2f dB; correction range %.1f..%.1f dB; global offset %.1f'
      % (np.median(stats['slow']), np.median(stats['fast']), r.min(), r.max(), cglob))
