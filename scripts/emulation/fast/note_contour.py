"""Median level contour inside notes (normalised time) for several renders vs the reference.

usage: note_contour.py REF_FEAT.json NAME=audio.wav [...] [--t0 S --t1 S] [--abs-ms]
Per note: window [t_k, t_k1] (t_k1 = next reference onset), level (30 ms RMS) sampled at 0..100 % in 10 % steps,
relative to the note's max. With --abs-ms, sampled at 0,25,50,...,400 ms after t_k instead.
Prints the median contour per render, the median peak position and the median 'swell' (level at 80 % minus 10 %).
"""
import sys, os, json, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db

ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('items', nargs='+')
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--abs-ms', action='store_true'); ap.add_argument('--min-ioi', type=float, default=0.3)
ap.add_argument('--max-ioi', type=float, default=9.0)
a = ap.parse_args()
rn = json.load(open(a.feat))['notes']
sel = [k for k, n in enumerate(rn[:-1]) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)
       and a.min_ioi <= rn[k + 1]['t'] - n['t'] <= a.max_ioi]
fr = np.arange(0, 1.0001, 0.1) if not a.abs_ms else np.arange(0, 0.4001, 0.025)
print('notes', len(sel), 'grid', 'pct' if not a.abs_ms else 'ms', [int(round(100 * f)) if not a.abs_ms else int(round(1000 * f)) for f in fr])
for it in a.items:
    name, path = it.split('=', 1)
    x, sr = load(path, 0, rn[-1]['t'] + rn[-1]['dur'] + 1)
    t, db = rms_db(x, sr, hop_s=0.005, win_s=0.03); db = uniform_filter1d(db, 3, mode='nearest')
    C = []; pk = []
    for k in sel:
        t0 = rn[k]['t']; t1 = rn[k + 1]['t']
        w = (t >= t0) & (t <= t1)
        mx = db[w].max()
        pk.append((t[w][np.argmax(db[w])] - t0) / (t1 - t0))
        g = t0 + fr * (t1 - t0) if not a.abs_ms else t0 + fr
        C.append(np.interp(g, t, db) - mx)
    C = np.array(C); m = np.median(C, 0)
    sw = np.median(C[:, 8] - C[:, 1]) if not a.abs_ms else np.nan
    print(f'{name:>7}', ' '.join(f'{v:5.1f}' for v in m), f'| peak@{np.median(pk):.2f} swell(80-10%) {sw:+.1f}')
