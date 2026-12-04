"""Pachelbel SSO v7: regularize the per-segment shape and fill corrections written by v4_corr.py (26 nov 2026).

usage: v7_reg.py PREFIX [--shape-max 5] [--fill-max 5]
v7c/v7d: unregularized shape corrections grew spikes (note 22: +7 / -5.6 dB on adjacent 60 ms segments) chasing
vibrato and transition noise, and the written curve then made 10-13 dB "jumps" inside eighths (the v5 "bug" sound).
Each note's 10-segment correction is smoothed with [0.25 0.5 0.25] (edges held), segment 0 (the onset) is left as it
was, and the result is clipped to +-shape_max. Fills are clipped to fill_max dB. Rewrites PREFIX_shape.json and
PREFIX_fill.json in place.
"""
import json, argparse
import numpy as np
ap = argparse.ArgumentParser()
ap.add_argument('prefix'); ap.add_argument('--shape-max', type=float, default=5.0); ap.add_argument('--fill-max', type=float, default=5.0)
a = ap.parse_args()
sh = json.load(open(a.prefix + '_shape.json'))
out = {}
for k, v in sh.items():
    c = np.array(v, float)
    p = np.concatenate([[c[1]], c[1:], [c[-1]]])
    s = c.copy()
    s[1:] = 0.25 * p[:-2] + 0.5 * p[1:-1] + 0.25 * p[2:]
    out[k] = [round(float(x), 2) for x in np.clip(s, -a.shape_max, a.shape_max)]
json.dump(out, open(a.prefix + '_shape.json', 'w'))
fi = json.load(open(a.prefix + '_fill.json'))
json.dump({k: round(min(float(v), a.fill_max), 2) for k, v in fi.items()}, open(a.prefix + '_fill.json', 'w'))
print('reg: max |shape|', max(max(abs(x) for x in v) for v in out.values()), 'fills >0:', sum(1 for v in fi.values() if v > 0))
