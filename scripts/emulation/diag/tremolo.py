"""Fast level modulation (tremolo, 3.5-9 Hz) inside long notes: reference vs renders vs the CC curve that was written.

usage: tremolo.py REF_FEAT.json NAME=FEAT.json ... [--midi RPP_MIDI.json --track T --cc 11 --shift 0.0] [--min-dur 0.8]
Per note body (t+0.15 .. end-0.15): std (dB) of the level after a 3.5-9 Hz band-pass. For the CC curve: the same on
20*log10(CC/127) sampled at 5 ms (what the controller alone would do to the level).
"""
import sys, json, argparse
import numpy as np
from scipy import signal

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('items', nargs='*')
ap.add_argument('--midi'); ap.add_argument('--track'); ap.add_argument('--cc', type=int, default=11)
ap.add_argument('--min-dur', type=float, default=0.8)
a = ap.parse_args()
R = json.load(open(a.ref))
HOP = 0.005
sos = signal.butter(2, [3.5, 9.0], btype='band', fs=1 / HOP, output='sos')
notes = [n for n in R['notes'] if n['dur'] >= a.min_dur]


def trem(t, d):
    out = []
    for n in notes:
        w = (t >= n['t'] + 0.15) & (t <= n['t'] + n['dur'] - 0.15)
        if w.sum() < 60:
            continue
        seg = d[w] - d[w].mean()
        out.append(float(np.std(signal.sosfiltfilt(sos, seg))))
    return np.array(out)


rows = []
for it in [f'REF={a.ref}'] + a.items:
    nm, f = it.split('=', 1)
    F = json.load(open(f))
    rows.append((nm, trem(np.array(F['frames']['t']), np.array(F['frames']['db']))))
if a.midi:
    m = json.load(open(a.midi))[a.track]['items'][0]['cc'][str(a.cc)]
    ts = np.array([q[0] for q in m]); vs = np.array([q[1] for q in m], float)
    g = np.arange(0, ts[-1], HOP)
    j = np.clip(np.searchsorted(ts, g, side='right') - 1, 0, len(vs) - 1)
    rows.append((f'CC{a.cc} curve', trem(g, 20 * np.log10(np.maximum(vs[j], 1) / 127))))
print(f'long notes (>= {a.min_dur}s): {len(notes)}; tremolo 3.5-9 Hz std dB: median / p90')
for nm, v in rows:
    print(f'  {nm:14s} {np.median(v):5.2f} / {np.percentile(v, 90):5.2f}')
