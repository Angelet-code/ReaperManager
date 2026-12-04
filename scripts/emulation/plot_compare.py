"""PNG of level curves (and pitch deviation) of a reference vs renders, for visual checks.

usage: plot_compare.py OUT.png T0 T1 REF_FEAT.json [LABEL=RENDER_FEAT.json ...] [--norm]
Each *_FEAT.json is a ref_features(_informed).py output; curves are 60 ms smoothed and aligned to the reference
by the median level offset over the window.
"""
import sys, json
import numpy as np
from scipy.ndimage import uniform_filter1d
from PIL import Image, ImageDraw

out, T0, T1, ref = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
others = [x.split('=', 1) for x in sys.argv[5:] if '=' in x]
W, H = 1600, 700
COLORS = [(0, 0, 0), (220, 50, 50), (40, 120, 220), (30, 160, 60), (200, 120, 0), (150, 60, 200)]


def curves(path):
    F = json.load(open(path)); t = np.array(F['frames']['t']); d = np.array(F['frames']['db'])
    c = np.array([np.nan if v is None else v for v in F['frames']['cents']])
    d = uniform_filter1d(d, 12, mode='nearest')
    w = (t >= T0) & (t <= T1)
    return t[w], d[w], c[w], F['notes']


img = Image.new('RGB', (W, H), 'white'); dr = ImageDraw.Draw(img)
X = lambda t: int(40 + (t - T0) / (T1 - T0) * (W - 60))
tr, dref, cref, notes = curves(ref)
lo, hi = np.percentile(dref, 2) - 3, dref.max() + 3
Y = lambda v: int(20 + (hi - v) / (hi - lo) * 430)
YC = lambda c: int(560 - c * 4)
for n in notes:
    if T0 <= n['t'] <= T1:
        dr.line([(X(n['t']), 15), (X(n['t']), 455)], fill=(225, 225, 225))
for s in range(int(T0), int(T1) + 1):
    dr.text((X(s), 2), str(s), fill=(120, 120, 120))
for k in range(0, 40, 6):
    dr.text((2, Y(hi - 3 - k)), f'-{k}', fill=(120, 120, 120)); dr.line([(30, Y(hi - 3 - k)), (W, Y(hi - 3 - k))], fill=(240, 240, 240))
dr.line([(30, YC(0)), (W, YC(0))], fill=(200, 200, 200)); dr.text((2, YC(20)), '+20c', fill=(120, 120, 120)); dr.text((2, YC(-20)), '-20c', fill=(120, 120, 120))
series = [('REF', tr, dref, cref)]
for lab, p in others:
    t, d, c, _ = curves(p)
    di = np.interp(tr, t, d)
    off = np.median(di - dref)
    series.append((lab, t, d - off, c))
for i, (lab, t, d, c) in enumerate(series):
    col = COLORS[i % len(COLORS)]
    pts = [(X(a), Y(b)) for a, b in zip(t, d)]
    dr.line(pts, fill=col, width=2 if i == 0 else 1)
    cc = [(X(a), YC(np.clip(b, -40, 40))) for a, b in zip(t, c) if np.isfinite(b)]
    for p in cc[::2]:
        dr.point(p, fill=col)
    dr.text((W - 220, 20 + 14 * i), lab, fill=col)
img.save(out)
print(out)
