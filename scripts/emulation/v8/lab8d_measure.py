"""Measure lab8d: per segment arrival of E5 (ms after the sounding time), bump on D5 before the change, trough of the
join, bow noise (2-8 kHz between the partials, dB re the partials) over [T2 - 0.15, T2 + 0.25], and the waveform null
of the transition window [T2 - 0.3, T2 + 0.6] against the same kind at CC17 0 and 127.
usage: lab8d_measure.py GEN.json RENDER.wav
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load
GEN, WAV = sys.argv[1:3]
HOP = 0.005
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'lab8_measure.py')).read()
exec(src[src.index('def series'):src.index('def vib_track')])


def noise(a, b, pitch):
    x, sr = load(WAV, a, b)
    f, t, Z = signal.stft(x, sr, nperseg=2048, noverlap=1536)
    P = (np.abs(Z) ** 2).sum(1)
    wide = np.zeros(len(f), bool)
    for p in (74, 76):
        f0 = 440.0 * 2 ** ((p - 69) / 12)
        for h in range(1, 60):
            wide |= (f >= h * f0 * 2 ** (-60 / 1200)) & (f <= h * f0 * 2 ** (60 / 1200))
    hf = (f >= 2000) & (f <= 8000)
    return 10 * np.log10(P[hf & ~wide].sum() / (P[hf & wide].sum() + 1e-20) + 1e-20)


def null(sa, sb):
    xa, sr = load(WAV, sa['T2'] - 0.3, sa['T2'] + 0.6); xb, _ = load(WAV, sb['T2'] - 0.3, sb['T2'] + 0.6)
    n = min(len(xa), len(xb)); xa, xb = xa[:n], xb[:n]
    return 10 * np.log10(np.sum((xa - xb) ** 2) / (np.sum(xa ** 2) + 1e-20) + 1e-20)


S = json.load(open(GEN))['segments']
ref0 = {k: next(s for s in S if s['kind'] == k and s['cc17'] == 0) for k in ('bow', 'finger')}
ref1 = {k: next(s for s in S if s['kind'] == k and s['cc17'] == 127) for k in ('bow', 'finger')}
print('kind   cc17  arrival_ms  bump_dB  trough_dB  noise_dB  null_vs_0  null_vs_127')
for s in S:
    T2 = s['T2']; a, b = T2 - 0.35, T2 + 0.6
    t, lev, tilt, c = series(a, b, 76); _, lev0, _, _ = series(a, b, 74)
    med = lambda v, x, y: float(np.median(v[(t >= x) & (t <= y)]))
    prev = med(lev0, T2 - 0.3, T2 - 0.18); body = med(lev, T2 + 0.4, T2 + 0.55)
    m_old = (t >= T2 - 0.2) & (t <= T2 + 0.05)
    tot = 10 * np.log10(10 ** (lev / 10) + 10 ** (lev0 / 10)); m_tr = (t >= T2 - 0.1) & (t <= T2 + 0.3)
    arr = t[(t >= T2 - 0.2) & (lev > lev0 + 3)]
    print(f"{s['kind']:6} {s['cc17']:5} {round(float((arr[0] - T2) * 1000)) if len(arr) else '-':>10} "
          f"{lev0[m_old].max() - prev:8.1f} {tot[m_tr].min() - max(body, prev):10.1f} {noise(T2 - 0.15, T2 + 0.25, 76):9.1f} "
          f"{null(s, ref0[s['kind']]):10.1f} {null(s, ref1[s['kind']]):11.1f}")
