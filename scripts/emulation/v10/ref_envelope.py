"""Continuous level envelope of a solo line on a 10 ms grid, measured on the partials of the notes that should be
sounding (1..10, +-40 c, 46 ms STFT), so the reference's accompaniment counts little. Around each note change
([t_k - pre, t_k + post]) the old and the new note's partials are summed, so a legato join is measured as the
instrument plays it (dip included) and not as a gap between two masks.
User, 26 nov 2026, on take v9: «el movimiento de Dynamics no es natural ni correcto. ¿Podemos asemejarlo a la
envolvente de la referencia?» - this is that envelope, for the reference and for the renders (to compare).
usage: ref_envelope.py NOTES.json WAV OUT.json [--tune C] [--t0 S] [--t1 S]
OUT: {"t0", "dt", "db": [...], "tune", "wav"}
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('notes'); ap.add_argument('wav'); ap.add_argument('out')
ap.add_argument('--tune', type=float, default=0.0, help='cents (the reference: 13)')
ap.add_argument('--t0', type=float, default=0.0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--pre', type=float, default=0.12); ap.add_argument('--post', type=float, default=0.15)
a = ap.parse_args()
S = json.load(open(a.notes))['notes']
t1 = a.t1 or (S[-1]['t'] + S[-1]['dur'] + 1.0)
x, sr = load(a.wav, a.t0, t1)
DT = 0.01; nper = int(0.046 * sr)
f, t, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - int(DT * sr), nfft=8192, boundary=None, padded=False)
t = t + nper / 2 / sr + a.t0
P = np.abs(Z) ** 2


def partials(pitch):
    f0 = 440.0 * 2 ** ((pitch - 69 + a.tune / 100) / 12)
    m = np.zeros(len(f), bool)
    for h in range(1, 11):
        m |= (f >= h * f0 * 2 ** (-40 / 1200)) & (f <= h * f0 * 2 ** (40 / 1200))
    return P[m].sum(0)


E = {}
tk = np.array([n['t'] for n in S])
grid = np.arange(round(a.t0, 2), t1 - 0.05, DT)
out = np.full(len(grid), np.nan)
cur = np.clip(np.searchsorted(tk, t, side='right') - 1, 0, len(S) - 1)
tot = np.zeros(len(t))
for k in range(len(S)):
    p = S[k]['pitch']
    if p not in E:
        E[p] = partials(p)
    tot += np.where(cur == k, E[p], 0.0)
    if k > 0:                                   # join window: add the other note of the pair
        w = (t >= tk[k] - a.pre) & (t < tk[k] + a.post)
        q = S[k - 1]['pitch']
        if q not in E:
            E[q] = partials(q)
        tot += np.where(w & (cur == k), E[q], 0.0) + np.where(w & (cur == k - 1), E[p], 0.0)
db = 10 * np.log10(tot + 1e-12)
out = np.interp(grid, t, db)
out[grid < tk[0] - 0.3] = np.nan
json.dump({'t0': float(grid[0]), 'dt': DT, 'db': [None if not np.isfinite(v) else round(float(v), 2) for v in out],
           'tune': a.tune, 'wav': a.wav}, open(a.out, 'w'))
v = out[np.isfinite(out)]
print('frames', len(out), 'range %.1f..%.1f dB' % (np.percentile(v, 5), v.max()))
