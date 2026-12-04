"""Level drops inside notes that the MIDI does not explain (sample-loading / streaming glitch candidates).

usage: unexplained.py REF_FEAT.json RPP_MIDI.json TRACK CALIB.json CALIB_TRACK NAME=REN_FEAT.json [NAME=...] [--vol-cc 11]
Predicted level(t) = dyn table(CC1(t), pitch) [calibration steps, interpolated in pitch] + 20*log10(CC11(t)/127).
Per note a constant offset is fitted (median residual of the body). A drop = residual < -DEPTH dB for >= 40 ms inside
the body (t+0.2 .. end-0.25 s, i.e. away from the library's own legato/attack shapes). Each drop is checked in every
render given (same MIDI timing across iterations): present in all = deterministic (MIDI/library), in one only = suspect.
"""
import sys, json, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('midi'); ap.add_argument('track'); ap.add_argument('calib'); ap.add_argument('ctrack')
ap.add_argument('rens', nargs='+'); ap.add_argument('--vol-cc', type=int, default=11)
ap.add_argument('--depth', type=float, default=5.0); ap.add_argument('--dyn-cc', type=int, default=1)
a = ap.parse_args()
R = json.load(open(a.ref))['notes']
it = json.load(open(a.midi))[a.track]['items'][0]
cal = json.load(open(a.calib))[a.ctrack]['dyn']
pitches = sorted(set(c['pitch'] for c in cal))
tab = {p: (np.array([c['cc'] for c in cal if c['pitch'] == p], float), np.array([c['db'] for c in cal if c['pitch'] == p], float)) for p in pitches}


def ldyn(cc, p):
    vals = [np.interp(cc, *tab[q]) for q in pitches]
    return np.interp(p, pitches, np.array(vals), left=None, right=None) if len(pitches) > 1 else vals[0]


def curve(num, g, default):
    pts = it['cc'].get(str(num))
    if not pts:
        return np.full(len(g), default, float)
    ts = np.array([q[0] for q in pts]); vs = np.array([q[1] for q in pts], float)
    return vs[np.clip(np.searchsorted(ts, g, side='right') - 1, 0, len(vs) - 1)]


def analyse(F):
    t = np.array(F['frames']['t']); d = uniform_filter1d(np.array(F['frames']['db']), 4, mode='nearest')
    c1 = curve(a.dyn_cc, t, 100); c11 = curve(a.vol_cc, t, 127) if a.vol_cc else np.full(len(t), 127.0)
    drops = []; resid_sd = []
    for k, n in enumerate(R):
        e = min(n['t'] + n['dur'], R[k + 1]['t'] if k + 1 < len(R) else 1e9)
        w = (t >= n['t'] + 0.2) & (t <= e - 0.25)
        if w.sum() < 16:
            continue
        pred = np.array([ldyn(c, n['pitch']) for c in c1[w]]) + 20 * np.log10(np.maximum(c11[w], 1) / 127)
        r = d[w] - pred; r = r - np.median(r); resid_sd.append(np.std(r))
        bad = r < -a.depth
        j = 0
        while j < len(bad):
            if bad[j]:
                j0 = j
                while j < len(bad) and bad[j]:
                    j += 1
                if (j - j0) * 0.005 >= 0.04:
                    tt = t[w][j0]
                    drops.append({'i': k, 't': round(float(tt), 2), 'dur_ms': int((j - j0) * 5), 'depth': round(float(r[j0:j].min()), 1),
                                  'pred_change': round(float(pred[j0:j].min() - np.median(pred)), 1)})
            else:
                j += 1
    return drops, np.array(resid_sd)


res = {}
for s in a.rens:
    nm, f = s.split('=', 1)
    res[nm] = analyse(json.load(open(f)))
names = list(res)
print(f'{a.track}: drops below predicted level by > {a.depth} dB for >= 40 ms inside note bodies')
for nm in names:
    dr, sd = res[nm]
    print(f'  {nm:10s}: {len(dr):3d} drops in {len(set(d["i"] for d in dr))} notes; within-note residual sd median {np.median(sd):.1f} dB')
base = names[0]
print(f'  drops of {base} and whether the same note drops in the other renders:')
for d in res[base][0]:
    others = [nm for nm in names[1:] if any(o['i'] == d['i'] and abs(o['t'] - d['t']) < 0.3 for o in res[nm][0])]
    print(f"    note {d['i']:3d} t {d['t']:7.2f}  {d['dur_ms']:4d} ms  {d['depth']:6.1f} dB  (MIDI-predicted change there {d['pred_change']:+.1f})  also in: {','.join(others) or '-'}")
