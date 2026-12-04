"""Pitch (cents re. each note) and level every STEP ms after each note-on of chosen fast_lab segments.

usage: trace_segment.py SCHEDULE.json AUDIO.wav SEG[,SEG...] [--step 0.02] [--span 0.3]
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('audio'); ap.add_argument('segs')
ap.add_argument('--step', type=float, default=0.02); ap.add_argument('--span', type=float, default=0.3)
ap.add_argument('--pre', type=float, default=0.02)
a = ap.parse_args()
S = json.load(open(a.schedule))['segments']
x, sr = load(a.audio)
tf, f0, _ = yin(x, sr, fmin=180, fmax=2500, hop_s=0.005)
t, db = rms_db(x, sr, 0.005, 0.03)
for si in [int(s) for s in a.segs.split(',')]:
    s = S[si]; ns = sorted(s['notes'], key=lambda n: n[1])
    print(f"seg {si} {s['kind']} " + ' '.join(f'{k}={v}' for k, v in s.items() if k in ('ioi', 'vel', 'gap_s', 'vib', 'cc1', 'art')))
    g = np.arange(-a.pre, a.span + 1e-9, a.step)
    for k in range(1, len(ns)):
        p, on, L_, v = ns[k]
        cs = []; ls = []
        ref = np.percentile(db[(t >= on) & (t <= on + 0.5)], 90)
        for d in g:
            j = int(np.argmin(np.abs(tf - (on + d))))
            cs.append('   .' if not np.isfinite(f0[j]) else '%4d' % int(np.clip(100 * hz_to_midi(f0[j]) - 100 * p, -999, 999)))
            ls.append('%4d' % int(round(np.interp(on + d, t, db) - ref)))
        print(f'  {ns[k-1][0]}->{p} c ' + ''.join(cs))
        print(f'         dB' + ''.join(ls))
    print('       ms   ' + ''.join('%4d' % int(round(1000 * d)) for d in g))
