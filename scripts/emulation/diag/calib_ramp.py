"""Fine CC1 response inside one held note (calibration 'ramp' segment) and CC1 steps ('dyn' segments): level and
pitch-normalised brightness, to see where dynamic layers crossfade and whether level/brightness move together.

usage: calib_ramp.py SCHEDULE.json TRACK STEM.wav [--png OUT.png]
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('track'); ap.add_argument('stem'); ap.add_argument('--png')
a = ap.parse_args()
segs = json.load(open(a.schedule))[a.track]['segments']


def bright_series(x, sr, f0, t0):
    nper = 2048; hop = int(sr * 0.01)
    f, ts, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - hop, boundary=None, padded=False)
    P = np.abs(Z) ** 2 + 1e-14
    lo = (f > 0.5 * f0) & (f < 2.5 * f0); hi = f > 4.5 * f0
    return ts + t0, 10 * np.log10(P[hi].sum(0) / P[lo].sum(0))


out = {}
ramp = [s for s in segs if s['kind'] == 'ramp'][0]
p, t0n, dur, vel = ramp['notes'][0]
ccp = [(c[0], c[2]) for c in ramp['cc'] if c[1] == 1]
x, sr = load(a.stem, t0n, t0n + dur)
t, db = rms_db(x, sr, hop_s=0.01, win_s=0.05); t = t + t0n
tb, br = bright_series(x, sr, midi_to_hz(p), t0n)
cct = np.array([c[0] for c in ccp]); ccv = np.array([c[1] for c in ccp], float)
cc_at = lambda tt: ccv[np.clip(np.searchsorted(cct, tt, side='right') - 1, 0, len(ccv) - 1)]
rows = []
for lo_ in range(10, 128, 6):
    w = (cc_at(t) >= lo_) & (cc_at(t) < lo_ + 6) & (t > t0n + 0.3)
    wb = (cc_at(tb) >= lo_) & (cc_at(tb) < lo_ + 6) & (tb > t0n + 0.3)
    if w.any():
        rows.append((lo_, float(np.median(db[w])), float(np.median(br[wb])) if wb.any() else np.nan, float(db[w].min() - np.median(db[w]))))
print(f'{a.track} ramp pitch {p}: CC1 band -> level dB, brightness dB (hi/lo harmonics), deepest dip inside band')
for r in rows:
    print(f'  CC1 {r[0]:3d}-{r[0]+5:3d}: level {r[1]:6.1f}  bright {r[2]:6.1f}  dip {r[3]:5.1f}')
out['ramp'] = rows
# dyn steps: brightness per (pitch, cc)
print(' dyn steps (separate notes, vel 90): pitch cc level bright')
dyn = []
for s in segs:
    if s['kind'] != 'dyn':
        continue
    p, t0n, dur, vel = s['notes'][0]
    x, sr = load(a.stem, t0n + 0.6, t0n + dur - 0.2)
    _, d = rms_db(x, sr, hop_s=0.01, win_s=0.05)
    _, b = bright_series(x, sr, midi_to_hz(p), 0)
    dyn.append((p, s['value'], float(np.median(d)), float(np.median(b))))
for p in sorted(set(d[0] for d in dyn)):
    print('  ', p, ' | '.join(f"cc{v:3d}: {l:6.1f} dB / {b:5.1f}" for pp, v, l, b in dyn if pp == p))
out['dyn'] = dyn
if a.png:
    import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    c = cc_at(t); cb = cc_at(tb)
    ax[0].plot(c, db, '.', ms=2, label='nivel dB'); ax[0].set_xlabel('CC1'); ax[0].set_ylabel('nivel (dB)'); ax[0].set_title(f'{a.track}: barrido CC1 (nota {ramp["notes"][0][0]})')
    ax2 = ax[0].twinx(); ax2.plot(cb, br, '.', ms=2, color='C1'); ax2.set_ylabel('brillo (dB)', color='C1')
    for p in sorted(set(d[0] for d in dyn)):
        ax[1].plot([d[1] for d in dyn if d[0] == p], [d[3] for d in dyn if d[0] == p], 'o-', label=f'brillo nota {p}')
    ax[1].set_xlabel('CC1'); ax[1].set_ylabel('brillo (dB)'); ax[1].legend(); ax[1].set_title('Pasos de CC1 (notas sueltas)')
    ax3 = ax[1].twinx()
    for p in sorted(set(d[0] for d in dyn)):
        ax3.plot([d[1] for d in dyn if d[0] == p], [d[2] for d in dyn if d[0] == p], 'x--', alpha=0.5)
    ax3.set_ylabel('nivel dB (x)')
    fig.tight_layout(); fig.savefig(a.png, dpi=110)
