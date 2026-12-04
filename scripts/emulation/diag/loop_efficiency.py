"""Did the closed loop's per-note level corrections actually move the levels? Per pair of iterations:
applied correction change (corr note_db) vs measured level change of each note in the renders.

usage: loop_efficiency.py PIECE_DIR TRACK_UNDERSCORED it0 it1 it2 ...
Slope ~1 and high correlation = the instrument obeys the correction (deterministic, monotonic control).
Low slope / correlation = the control does not act on level the way the table assumes (plateau, layer crossfades)
or the notes are not repeatable between renders (round robins, streaming glitches).
"""
import sys, json, os
import numpy as np

P, U = sys.argv[1], sys.argv[2]; its = sys.argv[3:]
lev = {}
for it in its:
    X = json.load(open(os.path.join(P, 'meas', f'{it}_{U}.json')))
    lev[it] = np.array([n['mean_db'] for n in X['notes']], float)
corr = {}
for it in its:
    f = os.path.join(P, 'gen', f'corr_{it}_{U}.json')
    if os.path.exists(f):
        c = json.load(open(f))['note_db']
        corr[it] = np.array([c.get(str(i), 0.0) for i in range(len(lev[its[0]]))], float)
print(U)
for a, b in zip(its[:-1], its[1:]):
    # render b was generated with corr_a; render a with corr_(previous) (or none)
    prev = its[its.index(a) - 1] if its.index(a) > 0 else None
    ca = corr.get(a); cp = corr.get(prev) if prev else np.zeros_like(ca)
    if ca is None:
        continue
    dc = ca - cp
    dl = lev[b] - lev[a]; dl = dl - np.median(dl)
    m = np.isfinite(dl) & np.isfinite(dc)
    s = np.polyfit(dc[m], dl[m], 1)[0]
    r = np.corrcoef(dc[m], dl[m])[0, 1]
    big = m & (np.abs(dc) >= 3)
    print(f'  {a}->{b}: notes {m.sum()}, slope {s:+.2f}, corr {r:+.2f}; notes with |correction| >= 3 dB: {big.sum()}, they moved {np.median(np.abs(dl[big])):.1f} dB (median) for {np.median(np.abs(dc[big])):.1f} dB asked')
# repeatability: notes whose own correction (and both neighbours') barely changed
print('  repeatability (notes whose correction and neighbours changed < 0.5 dB): |level change| median / p90 / max')
for a, b in zip(its[:-1], its[1:]):
    prev = its[its.index(a) - 1] if its.index(a) > 0 else None
    ca = corr.get(a)
    if ca is None:
        continue
    cp = corr.get(prev) if prev else np.zeros_like(ca)
    dc = np.abs(ca - cp)
    still = np.array([dc[max(0, i - 1):i + 2].max() < 0.5 for i in range(len(dc))])
    dl = lev[b] - lev[a]; dl = np.abs(dl - np.median(dl))
    if still.sum() >= 3:
        worst = int(np.argmax(np.where(still, dl, -1)))
        print(f'    {a}->{b}: n {still.sum():3d}  {np.median(dl[still]):.2f} / {np.percentile(dl[still], 90):.2f} / {dl[still].max():.2f} dB (worst note {worst})')
