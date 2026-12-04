"""Compare a render with the reference, note by note, and write corrections for the next iteration.

usage: compare.py REF_FEAT.json RENDER_FEAT.json PLAN.json [--corr-in C.json] [--corr-out C.json] [--gain 0.8]
Prints: level error per note (after the global offset), phrase-curve correlation, shape/vibrato/timing differences
by transition kind. Writes cumulative per-note dB corrections (and per-kind timing shifts) for perform.py --corr.
"""
import sys, json, argparse, warnings
warnings.filterwarnings('ignore')
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('ren'); ap.add_argument('plan')
ap.add_argument('--corr-in'); ap.add_argument('--corr-out'); ap.add_argument('--gain', type=float, default=0.8)
ap.add_argument('--timing', action='store_true', help='also update per-kind shifts from pitch-arrival error')
ap.add_argument('--quiet', action='store_true')
a = ap.parse_args()
R = json.load(open(a.ref)); X = json.load(open(a.ren)); plan = json.load(open(a.plan))['plan']
rn = R['notes']; xn = X['notes']
assert len(rn) == len(xn), (len(rn), len(xn))


def arr(key, src):
    return np.array([np.nan if n.get(key) is None else n[key] for n in src], float)


lev_r = arr('mean_db', rn); lev_x = arr('mean_db', xn)
off = np.nanmedian(lev_x - lev_r)
err = (lev_x - off) - lev_r
# phrase curves over frames (voiced, smoothed 1.2 s)
def phrase(F):
    t = np.array(F['frames']['t']); d = np.array(F['frames']['db'])
    return t, uniform_filter1d(d, int(1.2 / F['hop']), mode='nearest')
tr, pr = phrase(R); tx, px = phrase(X)
lo = max(tr[0], tx[0], rn[0]['t']); hi = min(tr[-1], tx[-1], rn[-1]['t'] + rn[-1]['dur'])
g = np.arange(lo, hi, 0.05)
cr = np.interp(g, tr, pr); cx = np.interp(g, tx, px)
corr_phrase = float(np.corrcoef(cr, cx)[0, 1])
span_r = float(np.percentile(cr, 95) - np.percentile(cr, 5)); span_x = float(np.percentile(cx, 95) - np.percentile(cx, 5))
# shape correlation per note (contour 11 points)
sh = []
for a_, b_ in zip(rn, xn):
    ca = np.array(a_['contour']); cb = np.array(b_['contour'])
    if a_['dur'] > 0.3 and np.std(ca) > 0.5 and np.std(cb) > 0.5:
        sh.append(float(np.corrcoef(ca, cb)[0, 1]))
vr = arr('vib_ext', rn); vx = arr('vib_ext', xn)
ar = arr('arrive_s', rn); ax = arr('arrive_s', xn)
kinds = [p['kind'] for p in plan]
summary = {'level_offset_db': round(float(off), 2), 'level_err_rms_db': round(float(np.sqrt(np.nanmean(err ** 2))), 2),
           'phrase_corr': round(corr_phrase, 3), 'phrase_span_ref_db': round(span_r, 1), 'phrase_span_ren_db': round(span_x, 1),
           'shape_corr_median': round(float(np.median(sh)), 3) if sh else None,
           'vib_ref_median': round(float(np.nanmedian(vr)), 1), 'vib_ren_median': round(float(np.nanmedian(vx)), 1),
           'vib_abs_err_median': round(float(np.nanmedian(np.abs(vx - vr))), 1)}
bykind = {}
for k in set(kinds):
    sel = np.array([kk == k for kk in kinds])
    d = ax[sel] - ar[sel]
    entry = arr('entry_db', xn)[sel] - arr('entry_db', rn)[sel]
    bykind[k] = {'n': int(sel.sum()), 'arrive_err_ms_median': None if np.all(np.isnan(d)) else round(1000 * float(np.nanmedian(d))),
                 'arrive_err_ms_mad': None if np.all(np.isnan(d)) else round(1000 * float(np.nanmedian(np.abs(d - np.nanmedian(d))))),
                 'entry_diff_db': round(float(np.nanmedian(entry)), 1)}
summary['by_kind'] = bykind
dr = np.array([n['trans']['dip_db'] for n in rn[1:]]); dx = np.array([n['trans']['dip_db'] for n in xn[1:]])
summary['dip_ref_median'] = round(float(np.median(dr)), 1); summary['dip_ren_median'] = round(float(np.median(dx)), 1)
summary['dip_corr'] = round(float(np.corrcoef(dr, dx)[0, 1]), 3)
print(json.dumps(summary))
if not a.quiet:
    print(' i  kind   ref_db  err  | vib r/x | arr r/x ms')
    for i, (p, e) in enumerate(zip(plan, err)):
        print(f"{i:2d} {p['kind']:6s} {lev_r[i]:6.1f} {e:+5.1f} | {vr[i] if np.isfinite(vr[i]) else '-':>4} / {vx[i] if np.isfinite(vx[i]) else '-':>4} | {'' if np.isnan(ar[i]) else int(1000*ar[i])} / {'' if np.isnan(ax[i]) else int(1000*ax[i])}")
if a.corr_out:
    c = json.load(open(a.corr_in)) if a.corr_in else {'note_db': {}, 'shift': {}}
    for i, e in enumerate(err):
        if np.isfinite(e):
            c['note_db'][str(i)] = round(c['note_db'].get(str(i), 0) - a.gain * float(np.clip(e, -8, 8)), 2)
    if a.timing:
        # in-context latency by interval class for legato transitions (learned from this render)
        cls = lambda iv: 'iv0-2' if abs(iv) <= 2 else ('iv3-5' if abs(iv) <= 5 else 'iv6+')
        sv = c.setdefault('shift_iv', {})
        for cl in ('iv0-2', 'iv3-5', 'iv6+'):
            ev = [ax[i] - ar[i] for i, p in enumerate(plan) if p['kind'] in ('slur', 'rebow', 'port') and rn[i]['trans'] and cls(rn[i]['trans']['interval']) == cl and np.isfinite(ax[i] - ar[i])]
            if len(ev) >= 3:
                sv[cl] = round(sv.get(cl, 0.0) + 0.7 * float(np.median(ev)), 3)
        for k, v in bykind.items():
            if k in ('slur', 'rebow', 'port') and sv:
                continue  # legato timing handled per interval class
            if v['arrive_err_ms_median'] is not None and v['n'] >= 3:
                c['shift'][k] = round(c['shift'].get(k, 0) + 0.7 * v['arrive_err_ms_median'] / 1000, 3)
    c['ratio_scale'] = round(float(np.clip(c.get('ratio_scale', 1.0) * (1 + 0.04 * (summary['dip_ren_median'] - summary['dip_ref_median'])), 0.5, 1.25)), 3)
    if np.isfinite(summary['vib_ren_median']) and summary['vib_ren_median'] > 0.5:
        c['vib_scale'] = round(c.get('vib_scale', 1.0) * (summary['vib_ref_median'] / summary['vib_ren_median']) ** 0.7, 3)
    c['summary'] = summary
    json.dump(c, open(a.corr_out, 'w'), indent=0)
