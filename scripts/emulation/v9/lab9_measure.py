"""Measure lab9: per segment, the level drop after the step down (dB, median of [Ta+0.8, Tb-0.05] vs [Ta-0.5, Ta-0.05]),
the times for 10/50/90 % of it after Ta, and the same on the way back up after Tb; plus the waveform null of the low
stretch against the CC11 twin (same pitch, shape and dB), gain-matched, to see whether CC1 also changes the timbre.
usage: lab9_measure.py GEN.json RENDER.wav
"""
import sys, json
import numpy as np
import soundfile as sf
GEN, WAV = sys.argv[1:3]
x, sr = sf.read(WAV); x = x.mean(1) if x.ndim > 1 else x
H = int(0.005 * sr)


def env(a, b):
    s = x[int(a * sr):int(b * sr)]; n = len(s) // H
    e = 20 * np.log10(np.sqrt(np.mean(s[:n * H].reshape(n, H) ** 2, 1)) + 1e-12)
    return a + np.arange(n) * H / sr + H / sr / 2, e


def times(t, e, t0, start, stop):
    d = stop - start; res = []
    for f in (0.1, 0.5, 0.9):
        thr = start + f * d
        hit = np.where((t >= t0) & ((e <= thr) if d < 0 else (e >= thr)))[0]
        res.append(round((t[hit[0]] - t0) * 1000) if len(hit) else None)
    return res


S = json.load(open(GEN))['segments']
print('ctl   shape  low pitch  want_dB  got_dB  down 10/50/90 ms     up 10/50/90 ms     null_vs_cc11')
for s in S:
    t, e = env(s['T0'] + 0.3, s['end'] - 0.05)
    med = lambda a, b: float(np.median(e[(t >= a) & (t <= b)]))
    hi = med(s['Ta'] - 0.5, s['Ta'] - 0.05); lo = med(s['Ta'] + 0.8, s['Tb'] - 0.05); hi2 = med(s['Tb'] + 0.8, s['end'] - 0.1)
    dn = times(t, e, s['Ta'], hi, lo); up = times(t, e, s['Tb'], lo, hi2)
    nl = ''
    if s['ctl'] == 'cc1':
        tw = next(q for q in S if q['ctl'] == 'cc11' and q['shape'] == s['shape'] and q['low'] == s['low'] and q['pitch'] == s['pitch'])
        a0 = s['Ta'] + 0.8; b0 = s['Tb'] - 0.05
        xa = x[int(a0 * sr):int(b0 * sr)]; xb = x[int((tw['Ta'] + 0.8) * sr):int((tw['Ta'] + 0.8 + b0 - a0) * sr)]
        n = min(len(xa), len(xb)); xa, xb = xa[:n], xb[:n]
        g = float(np.dot(xa, xb) / (np.dot(xb, xb) + 1e-20))
        nl = '%.1f dB (gain %.2f)' % (10 * np.log10(np.sum((xa - g * xb) ** 2) / (np.sum(xa ** 2) + 1e-20)), g)
    print(f"{s['ctl']:5} {s['shape']:5} {s['low']:4} {s['pitch']:5} {s['want_db']:8.1f} {lo - hi:7.1f}  {str(dn):18} {str(up):18} {nl}")
