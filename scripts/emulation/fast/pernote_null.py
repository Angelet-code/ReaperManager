"""Per-note null test between two renders of the same schedule (25 nov 2026).
usage: pernote_null.py SCHEDULE.json A.wav B.wav [--lag-ms X]
Window per note: note-on - 0.03 s .. next note-on + 0.05 s (last note: + its length). Prints the residual (dB below
the note's own energy) and its band split (<300 Hz / 300-2k / >2k) so a changed sample shows up note by note."""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load
ap = argparse.ArgumentParser(); ap.add_argument('schedule'); ap.add_argument('a'); ap.add_argument('b')
ap.add_argument('--lag-ms', type=float, default=0.0); ap.add_argument('--min-db', type=float, default=-999)
a = ap.parse_args()
S = json.load(open(a.schedule))
x, sr = load(a.a); y, _ = load(a.b)
x = x.mean(1) if x.ndim > 1 else x; y = y.mean(1) if y.ndim > 1 else y
lag = int(round(a.lag_ms * sr / 1000))
if lag > 0: y = np.concatenate([np.zeros(lag), y])
elif lag < 0: y = y[-lag:]
n = min(len(x), len(y)); x, y = x[:n], y[:n]; r = x - y
bands = [signal.butter(4, f, btype=bt, fs=sr, output='sos') for f, bt in ((300, 'low'), ((300, 2000), 'band'), (2000, 'high'))]
xb = [signal.sosfilt(s, x) for s in bands]; rb = [signal.sosfilt(s, r) for s in bands]
def db(v): return 10 * np.log10((v ** 2).sum() + 1e-20)
out = []
for si, s in enumerate(S['segments']):
    ns = sorted(s['notes'], key=lambda q: q[1])
    for k, (p, on, L, v) in enumerate(ns):
        end = ns[k + 1][1] + 0.05 if k + 1 < len(ns) else on + L + 0.3
        i0, i1 = int((on - 0.03) * sr), int(end * sr)
        rel = db(r[i0:i1]) - db(x[i0:i1])
        bd = [round(db(rb[j][i0:i1]) - db(xb[j][i0:i1]), 1) for j in range(3)]
        out.append((s['kind'], k, p, round(on, 3), v, round(rel, 1), bd))
for o in out:
    if o[5] >= a.min_db:
        print('%-8s n%-2d p%-3d on %7.3f v%-3d  null %6.1f dB  bands(<300/300-2k/>2k) %s' % o)
