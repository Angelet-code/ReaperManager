"""Measure lab10.
part A: per note, body level (median dB over [T0+0.6, end-0.2]) and brightness (partials 4-10 vs 1-3, dB), relative to
CC1 84 of the same pitch.
part B: per join, the new note's body level, the lowest level over [T2-0.15, T2+0.35] relative to the lower body
(trough), the largest 30 ms drop of the old note over [T2-0.45, T2-0.05] (a restart shows as a cut), and the waveform
null of the new note's body [T2+0.4, T2+1.2] against the control with the same target layer (same kind), gain-matched.
usage: lab10_measure.py GEN.json RENDER.wav
"""
import sys, os, json
import numpy as np
from scipy import signal
import soundfile as sf
GEN, WAV = sys.argv[1:3]
x, sr = sf.read(WAV); x = x.mean(1) if x.ndim > 1 else x
HOP = 0.005


def series(a, b, pitch):
    s = x[int(a * sr):int(b * sr)]; nper = int(0.046 * sr)
    f, t, Z = signal.stft(s, sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
    t = t + nper / 2 / sr + a; P = np.abs(Z) ** 2
    f0 = 440.0 * 2 ** ((pitch - 69) / 12)
    band = lambda h: (f >= h * f0 * 2 ** (-40 / 1200)) & (f <= h * f0 * 2 ** (40 / 1200))
    lo = sum(P[band(h)].sum(0) for h in range(1, 4)); hi = sum(P[band(h)].sum(0) for h in range(4, 11))
    return t, 10 * np.log10(lo + hi + 1e-12), 10 * np.log10(hi / (lo + 1e-20) + 1e-12)


S = json.load(open(GEN))['segments']
A = [s for s in S if s['part'] == 'A']
print('part A: pitch CC1  level_dB(rel 84)  bright_dB(rel 84)')
ref = {}
rows = []
for s in A:
    t, lev, br = series(s['T0'], s['end'], s['pitch'])
    m = (t >= s['T0'] + 0.6) & (t <= s['end'] - 0.2)
    rows.append((s['pitch'], s['cc1'], float(np.median(lev[m])), float(np.median(br[m]))))
for p, c, l, b in rows:
    if c == 84:
        ref[p] = (l, b)
for p, c, l, b in rows:
    print(f'  {p} {c:4d} {l - ref[p][0]:8.1f} {b - ref[p][1]:8.1f}   (abs {l:.1f})')


def body(seg):
    return x[int((seg['T2'] + 0.4) * sr):int((seg['T2'] + 1.2) * sr)]


B = [s for s in S if s['part'] == 'B']
print('part B: kind   from->to  off_s   new_body_dB  trough_dB  old_cut_dB  null_vs_control(to)')
for s in B:
    T2 = s['T2']
    t, l76, _ = series(T2 - 0.6, T2 + 1.3, 76); _, l74, _ = series(T2 - 0.6, T2 + 1.3, 74)
    tot = 10 * np.log10(10 ** (l76 / 10) + 10 ** (l74 / 10))
    med = lambda v, a, b: float(np.median(v[(t >= a) & (t <= b)]))
    old = med(l74, T2 - 0.55, T2 - 0.3); new = med(l76, T2 + 0.4, T2 + 1.2)
    trough = float(tot[(t >= T2 - 0.15) & (t <= T2 + 0.35)].min()) - min(old, new)
    w = (t >= T2 - 0.45) & (t <= T2 - 0.05); lw = l74[w]; k = int(0.03 / HOP)
    cut = float(min(lw[i + k] - lw[i] for i in range(len(lw) - k))) if len(lw) > k else 0.0
    ctl = next(q for q in B if q['kind'] == s['kind'] and q['from'] == s['to'] and q['to'] == s['to'])
    xa, xb = body(s), body(ctl); n = min(len(xa), len(xb)); xa, xb = xa[:n], xb[:n]
    g = float(np.dot(xa, xb) / (np.dot(xb, xb) + 1e-20))
    nl = 10 * np.log10(np.sum((xa - g * xb) ** 2) / (np.sum(xa ** 2) + 1e-20))
    print(f"  {s['kind']:6} {s['from']:3}->{s['to']:<3} {str(s['off']):6} {new:10.1f} {trough:9.1f} {cut:10.1f} {nl:10.1f} (g {g:.2f})")
