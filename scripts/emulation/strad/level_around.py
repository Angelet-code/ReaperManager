"""Level trace (dB, 30 ms RMS) around chosen instants of a lab render, relative to the median level of a reference window.

usage: level_around.py AUDIO SCHEDULE.json --prefix L5 [--at second|mid] [--pre 0.15] [--post 0.3] [--step 0.02]
  --at second: around the note-on of the 2nd note of each group (repeated notes, re-attacks);
  --at mid:    around the middle of the 1st note (e.g. a Bow Change key sent there).
Reference = median level of the 1st note body [on + 0.15, on + 0.45 * len... before the instant - 0.05].
Prints min (dip) and its time, and the max in the 0.25 s after the instant.
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db

ap = argparse.ArgumentParser(); ap.add_argument('audio'); ap.add_argument('sched')
ap.add_argument('--prefix', default=''); ap.add_argument('--at', default='second')
ap.add_argument('--pre', type=float, default=0.15); ap.add_argument('--post', type=float, default=0.3); ap.add_argument('--step', type=float, default=0.02)
a = ap.parse_args()
N = json.load(open(a.sched))['notes']
x, sr = load(a.audio, sr_out=44100)
t, db = rms_db(x, sr, win_s=0.03)
groups = []
for n in N:
    if n['group'].startswith(a.prefix):
        if not groups or groups[-1][0] != n['group'] or n['i'] == 0:
            groups.append((n['group'], []))
        groups[-1][1].append(n)
for g, ns in groups:
    A = ns[0]
    at = ns[1]['t'] if a.at == 'second' else A['t'] + 0.5 * A['len']
    body = (t >= A['t'] + 0.15) & (t <= at - 0.06)
    ref = float(np.median(db[body]))
    w = (t >= at - a.pre) & (t <= at + a.post)
    rel = db[w] - ref; tt = t[w] - at
    j = int(np.argmin(rel)); post = (tt >= 0) & (tt <= 0.25)
    trace = ' '.join(f'{v:+.0f}' for v in rel[::int(a.step / 0.005)])
    print(f'{g:28s} dip {rel[j]:+5.1f} dB @ {1000 * tt[j]:+4.0f} ms  max after {rel[post].max():+5.1f} | {trace}')
