"""Before/after table for sso_v7.md (26 nov 2026). usage: v7_table.py NAME [NAME ...]  (meas/v7/{micro,expr,cmp}_NAME)
Per range (slow = notes 0-15, fast = 16-44): shape_r, shape_db, fall, peak, hole median/p10, level error rms vs level_db,
vibrato median / hits within +-5 c / variation, intonation error rms and correlation, tilt, arrival median and MAD
(metrics_vs_ref, notes 27 and 37 skipped).
"""
import json, sys, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
MS = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel/meas/v7/'
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
N = len(TG)
fall = lambda c: c[9] - max(c[3:7])


def row(name, ref=False):
    MI = json.load(open(MS + f'micro_{name}.json'))['res']; EX = json.load(open(MS + f'expr_{name}.json'))['res']
    key = 'REF' if ref else 'SSO'
    X = {o['i']: o for o in MI[key]}; XE = {o['i']: o for o in EX[key]}; RE = {o['i']: o for o in EX['REF']}; R = {o['i']: o for o in MI['REF']}
    ks = [k for k in range(N) if X.get(k, {}).get('body_db') is not None]
    e = np.array([X[k]['body_db'] - TG[k]['level_db'] for k in ks]); e = dict(zip(ks, e - np.median(e)))
    MT = None if ref else json.load(open(MS + f'cmp_{name}/metrics.json'))['SSO']['per_note']
    out = {}
    for lab, rng in (('slow', range(0, 16)), ('fast', range(16, N))):
        s = {}
        s['shape_r'] = None if ref else float(np.median([np.corrcoef(XE[k]['contour'], RE[k]['contour'])[0, 1] for k in rng if 'contour' in XE.get(k, {})]))
        s['shape_db'] = float(np.median([XE[k]['shape_db'] for k in rng if 'shape_db' in XE.get(k, {})]))
        s['fall'] = float(np.mean([fall(XE[k]['contour']) for k in rng if 'contour' in XE.get(k, {})]))
        s['peak'] = float(np.median([XE[k]['peak_pos'] for k in rng if 'peak_pos' in XE.get(k, {})]))
        h = [X[k]['hole_db'] for k in rng if X.get(k, {}).get('hole_db') is not None]
        s['hole'] = (float(np.median(h)), float(np.percentile(h, 10)))
        s['lev'] = None if ref else float(np.sqrt(np.mean([e[k] ** 2 for k in rng if k in e])))
        ok = [k for k in rng if X.get(k, {}).get('vib_c') is not None and R.get(k, {}).get('vib_c') is not None]
        s['vib'] = float(np.median([X[k]['vib_c'] for k in ok]))
        s['vib_hit'] = None if ref else f"{sum(abs(X[k]['vib_c'] - R[k]['vib_c']) <= 5 for k in ok)}/{len(ok)}"
        s['vib_cv'] = float(np.median([XE[k]['vib_cv'] for k in rng if XE.get(k, {}).get('vib_cv') is not None]))
        ie = [(XE[k]['intonation'], TG[k]['intonation_c']) for k in rng if XE.get(k, {}).get('intonation') is not None]
        s['into_rms'] = float(np.sqrt(np.mean([(a - b) ** 2 for a, b in ie])))
        s['into_r'] = float(np.corrcoef(*zip(*ie))[0, 1])
        s['tilt'] = float(np.median([XE[k]['tilt'] for k in rng if XE.get(k, {}).get('tilt') is not None]))
        if MT:
            ae = [MT[str(k)]['arr_err'] for k in rng if str(k) in MT and MT[str(k)].get('arr_err') is not None and k not in (27, 37)]
            s['arr'] = (float(np.median(ae)), float(np.median(np.abs(np.array(ae) - np.median(ae)))))
        out[lab] = s
    return out


f1 = lambda v: '—' if v is None else f'{v:.1f}'.replace('.', ',')
f2 = lambda v: '—' if v is None else f'{v:.2f}'.replace('.', ',')
rows = [('REF', row(sys.argv[1], ref=True))] + [(n, row(n)) for n in sys.argv[1:]]
for lab in ('slow', 'fast'):
    print(f'\n**{lab}**\n')
    print('| | Forma r | Profundidad | Caída | Pico | Hueco med / p10 | Nivel rms | Vibrato med | Vib ±5 c | Var. vibrato | Afinación rms / r | Brillo | Llegada med / MAD |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    for n, r in rows:
        s = r[lab]
        print(f"| {n} | {f2(s['shape_r'])} | {f1(s['shape_db'])} | {f1(s['fall'])} | {f2(s['peak'])} | {f1(s['hole'][0])} / {f1(s['hole'][1])} | "
              f"{f1(s['lev'])} | {f1(s['vib'])} | {s['vib_hit'] or '—'} | {f2(s['vib_cv'])} | {f1(s['into_rms'])} / {f2(s['into_r'])} | {f1(s['tilt'])} | "
              f"{(f1(s['arr'][0]) + ' / ' + f1(s['arr'][1])) if 'arr' in s else '—'} |")
