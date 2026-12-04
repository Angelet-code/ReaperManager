"""Macro-dynamics of an ensemble recording: loudness curve, crescendo / diminuendo segments and their shapes.

usage: macro_dynamics.py AUDIO.wav OUT.json [--t0 S --t1 S] [--min-db 5] [--smooth 1.5]
Loudness: K-weighting approximation (high-shelf +4 dB above 1.5 kHz, high-pass 60 Hz), 400 ms RMS, hop 100 ms,
smoothed. A crescendo = a rise of >= min-db with reversals < 1.5 dB. Shape: 'late' share = fraction of the rise
in the last 30 % of its duration; curvature = (mid value - straight line) / rise.
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('out')
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--min-db', type=float, default=5); ap.add_argument('--smooth', type=float, default=1.5)
ap.add_argument('--rev', type=float, default=1.5)
a = ap.parse_args()
x, sr = load(a.audio, a.t0, a.t1, sr_out=22050)
sos = signal.butter(2, 60, 'highpass', fs=sr, output='sos'); y = signal.sosfilt(sos, x)
b, aa = signal.iirfilter(2, 1500, btype='highpass', fs=sr); hs = signal.lfilter(b, aa, y)
y = y + (10 ** (4 / 20) - 1) * hs
hop = int(0.1 * sr); win = int(0.4 * sr)
n = (len(y) - win) // hop
L = np.array([10 * np.log10(np.mean(y[i * hop:i * hop + win] ** 2) + 1e-12) for i in range(n)])
t = a.t0 + (np.arange(n) * hop + win / 2) / sr
gate = L > np.percentile(L, 95) - 45
Ls = uniform_filter1d(np.where(gate, L, np.percentile(L, 5)), max(1, int(a.smooth / 0.1)), mode='nearest')


def segments(sign):
    segs = []; i = 0
    while i < n - 1:
        j = i; ext = i
        while j + 1 < n:
            j += 1
            if sign * (Ls[j] - Ls[ext]) > 0:
                ext = j
            elif sign * (Ls[ext] - Ls[j]) > a.rev:
                break
        rise = sign * (Ls[ext] - Ls[i])
        quiet = np.percentile(Ls, 8) + 3
        from_silence = (sign > 0 and Ls[i] < quiet) or (sign < 0 and Ls[ext] < quiet)
        if rise >= a.min_db and ext - i >= 10 and not from_silence:
            seg = Ls[i:ext + 1]; tt = t[i:ext + 1]
            u = (tt - tt[0]) / (tt[-1] - tt[0])
            lin = Ls[i] + (Ls[ext] - Ls[i]) * u
            mid = int(len(seg) / 2)
            curv = float(sign * (seg[mid] - lin[mid]) / rise)
            k70 = int(0.7 * (len(seg) - 1))
            late = float(sign * (Ls[ext] - seg[k70]) / rise)
            segs.append({'t0': round(float(t[i]), 2), 't1': round(float(t[ext]), 2), 'dur': round(float(t[ext] - t[i]), 2),
                         'db0': round(float(Ls[i]), 1), 'db1': round(float(Ls[ext]), 1), 'delta': round(float(rise), 1),
                         'rate_db_s': round(float(rise / (t[ext] - t[i])), 2), 'curv': round(curv, 2), 'late_share': round(late, 2)})
            i = ext
        else:
            i += 1
    return segs


cr = segments(+1); dm = segments(-1)
pct = np.percentile(Ls[gate], [5, 50, 95])
out = {'audio': a.audio, 'range_db_p5_p50_p95': [round(float(v), 1) for v in pct], 'crescendos': cr, 'diminuendos': dm,
       'curve': {'t': [round(float(v), 2) for v in t[::5]], 'db': [round(float(v), 1) for v in Ls[::5]]}}
json.dump(out, open(a.out, 'w'))


def summ(s, name):
    if not s:
        print(name, 'none'); return
    d = np.array([q['dur'] for q in s]); r = np.array([q['delta'] for q in s]); c = np.array([q['curv'] for q in s]); l = np.array([q['late_share'] for q in s])
    print(f"{name}: n={len(s)} dur med {np.median(d):.1f}s [{np.percentile(d,10):.1f}-{np.percentile(d,90):.1f}] delta med {np.median(r):.1f} dB [{np.percentile(r,10):.1f}-{np.percentile(r,90):.1f}] rate {np.median(r/d):.2f} dB/s curv med {np.median(c):+.2f} late30% share {np.median(l):.2f}")


print(os.path.basename(a.audio), 'range p5/p50/p95', out['range_db_p5_p50_p95'], 'span', round(float(pct[2] - pct[0]), 1))
summ(cr, ' cresc'); summ(dm, ' dim')
