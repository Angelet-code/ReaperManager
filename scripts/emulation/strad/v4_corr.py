"""Pachelbel v4 takes: summary against the targets and per-note corrections for build_pachelbel_v4.py (26 nov 2026).

usage: v4_corr.py MICRO.json EXPRESSIVE.json METRICS.json NAME OUT_PREFIX [--prev PREFIX] [--gl 0.8] [--gs 0.8]
                  [--gv 0.6] [--gc 0.7] [--no-vib] [--summary-only]
Summary per range (slow = notes 0-15, fast = 16-44), the orchestrator's targets:
  shape_r    median correlation of the render's 10-segment note contour with the REF's (>= 0.8)
  shape_db   median contour depth (max - min of segments 1-9; REF 8.8 / 7.5, +-2 dB)
  fall       mean of (last segment - max of segments 3-6) (REF -6.3 / -4.9; target -4..-6)
  hole       median / p10 of the join hole (micro_compare; median >= -4.5)
  lev_err    rms / max of body level vs level_db after removing the median offset (+-1.5 dB)
  edges      body step into note 27 (30.30 s) and into note 33 (34.14 s) vs the level_db step (<= 1.5 dB)
Corrections (accumulated onto --prev): _level (dB), _shift (s earlier), _vib (factor), _shape ({i: 10 dB}),
_fill (dB lift at join i where the hole is deeper than --hole-target).
"""
import json, os, argparse
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ap = argparse.ArgumentParser()
ap.add_argument('micro'); ap.add_argument('expr'); ap.add_argument('metrics'); ap.add_argument('name'); ap.add_argument('out')
ap.add_argument('--prev', default=None)
ap.add_argument('--gl', type=float, default=0.8); ap.add_argument('--gs', type=float, default=0.8)
ap.add_argument('--gv', type=float, default=0.6); ap.add_argument('--gc', type=float, default=0.7)
ap.add_argument('--no-vib', action='store_true'); ap.add_argument('--summary-only', action='store_true')
ap.add_argument('--skip', default='27,37'); ap.add_argument('--hole-target', type=float, default=-3.5)
a = ap.parse_args()
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
N = len(TG)
MI = json.load(open(a.micro))['res']; EX = json.load(open(a.expr))['res']; MT = json.load(open(a.metrics))[a.name]['per_note']
R = {o['i']: o for o in MI['REF']}; X = {o['i']: o for o in MI[a.name]}
RE = {o['i']: o for o in EX['REF']}; XE = {o['i']: o for o in EX[a.name]}
fall = lambda c: c[9] - max(c[3:7])

# level vs level_db
ks = [k for k in range(N) if X.get(k, {}).get('body_db') is not None]
e = np.array([X[k]['body_db'] - TG[k]['level_db'] for k in ks]); off = float(np.median(e)); e = e - off
E = dict(zip(ks, e))
summ = {}
for lab, rng in (('slow', range(0, 16)), ('fast', range(16, N))):
    s = {}
    rr = [np.corrcoef(XE[k]['contour'], RE[k]['contour'])[0, 1] for k in rng if 'contour' in XE.get(k, {}) and 'contour' in RE.get(k, {})]
    s['shape_r'] = round(float(np.median(rr)), 2)
    s['shape_db'] = round(float(np.median([XE[k]['shape_db'] for k in rng if 'shape_db' in XE.get(k, {})])), 1)
    s['shape_db_ref'] = round(float(np.median([RE[k]['shape_db'] for k in rng if 'shape_db' in RE.get(k, {})])), 1)
    s['fall'] = round(float(np.mean([fall(XE[k]['contour']) for k in rng if 'contour' in XE.get(k, {})])), 1)
    s['fall_ref'] = round(float(np.mean([fall(RE[k]['contour']) for k in rng if 'contour' in RE.get(k, {})])), 1)
    h = [X[k]['hole_db'] for k in rng if X.get(k, {}).get('hole_db') is not None]
    s['hole'] = [round(float(np.median(h)), 1), round(float(np.percentile(h, 10)), 1)]
    le = np.array([E[k] for k in rng if k in E])
    s['lev_err'] = [round(float(np.sqrt(np.mean(le ** 2))), 1), round(float(np.max(np.abs(le))), 1)]
    ok = [k for k in rng if X.get(k, {}).get('vib_c') is not None and R[k].get('vib_c') is not None]
    s['vib_hit'] = f"{sum(abs(X[k]['vib_c'] - R[k]['vib_c']) <= 5 for k in ok)}/{len(ok)}"
    s['vib_med'] = round(float(np.median([X[k]['vib_c'] for k in ok])), 1)
    summ[lab] = s
summ['edges'] = {k: {'render_step': X[k].get('step_db'), 'target_step': round(TG[k]['level_db'] - TG[k - 1]['level_db'], 1),
                     'hole': X[k].get('hole_db'), 'jump_prev': X[k - 1].get('jump_db'), 'jump': X[k].get('jump_db')} for k in (27, 33)}
summ['sel_27_32_err'] = [round(float(E[k]), 1) for k in range(27, 33) if k in E]
print(a.name, json.dumps(summ))
if a.summary_only:
    raise SystemExit


def prev(kind, default):
    try:
        return json.load(open(f'{a.prev}_{kind}.json')) if a.prev else default
    except FileNotFoundError:
        return default


pl = {int(k): v for k, v in prev('level', {}).items()}; ps = {int(k): v for k, v in prev('shift', {}).items()}
pv = {int(k): v for k, v in prev('vib', {}).items()}; pc = {int(k): np.array(v, float) for k, v in prev('shape', {}).items()}
pf = {int(k): v for k, v in prev('fill', {}).items()}
lev = {k: round(float(np.clip(pl.get(k, 0.0) - a.gl * E[k], -15, 15)), 2) for k in range(N) if k in E}
skip = {int(s) for s in a.skip.split(',') if s}
sh = dict(ps)
for k, v in MT.items():
    k = int(k)
    # robust: an arrival error > 100 ms is usually a measurement flip (SWAM: +115 then -60 ms on the same note), and one
    # pass moves a note-on at most 30 ms
    if k not in skip and v.get('arr_err') is not None and abs(v['arr_err']) <= 100:
        d = float(np.clip(a.gs * v['arr_err'] / 1000.0, -0.03, 0.03))
        sh[k] = round(float(np.clip(ps.get(k, 0.0) + d, -0.3, 0.3)), 4)
vib = dict(pv)
if not a.no_vib:
    for k in range(N):
        r, x = R.get(k, {}).get('vib_c'), X.get(k, {}).get('vib_c')
        if r is not None and x is not None:
            vib[k] = round(float(np.clip(pv.get(k, 1.0) * ((r + 1.0) / (x + 1.0)) ** a.gv, 0.1, 4.0)), 3)
shp = {}
for k in range(N):
    c0 = pc.get(k, np.zeros(10))
    if 'contour' in XE.get(k, {}):
        tgt = np.array(TG[k]['contour10'], float); tgt = tgt - tgt.max()
        mea = np.array(XE[k]['contour'], float)
        d = tgt - mea; d[0] = 0.0
        d = d - np.median(d[1:])                     # level is handled by _level
        c0 = np.clip(c0 + a.gc * d, -8, 8)
    shp[k] = [round(float(v), 2) for v in c0]
fil = {}
for k in range(1, N):
    h = X.get(k, {}).get('hole_db'); f0 = pf.get(k, 0.0)
    if h is None:
        fil[k] = f0; continue
    tgt = min(a.hole_target, (R.get(k, {}).get('hole_db') or a.hole_target) + 1.0)  # not fuller than the reference
    f1 = f0 + 0.7 * (tgt - h) if h < tgt else f0 - 0.5 * (h - tgt)
    fil[k] = round(float(np.clip(f1, 0.0, 6.0)), 2)
for kind, d in (('level', lev), ('shift', sh), ('vib', vib), ('shape', shp), ('fill', fil)):
    json.dump({str(k): v for k, v in sorted(d.items())}, open(f'{a.out}_{kind}.json', 'w'))
