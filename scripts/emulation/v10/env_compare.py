"""Compare a render's envelope (ref_envelope.py) with the reference's: correlation and rms difference after removing
the mean offset, on 150 ms-smoothed curves, per part (slow 2.2-23.4 s, fast 23.4-42 s).
usage: env_compare.py REF_ENV.json RENDER_ENV.json
"""
import sys, json
import numpy as np
arr = lambda d: np.array([np.nan if v is None else v for v in d['db']])
R = json.load(open(sys.argv[1])); E = json.load(open(sys.argv[2]))
r, e = arr(R), arr(E); n = min(len(r), len(e)); r, e = r[:n], e[:n]
t = R['t0'] + np.arange(n) * R['dt']
k = np.hanning(15); k /= k.sum()
out = {}
for part, (a, b) in (('slow', (2.2, 23.4)), ('fast', (23.4, 42.0))):
    m = (t >= a) & (t < b) & np.isfinite(r) & np.isfinite(e)
    xs, ys = np.convolve(r[m], k, 'same'), np.convolve(e[m], k, 'same')
    out[part] = {'r': round(float(np.corrcoef(xs, ys)[0, 1]), 2), 'rms_db': round(float(np.std(xs - ys)), 2)}
print('envelope vs REF', json.dumps(out))
