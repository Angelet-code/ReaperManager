"""Ensemble performance from an aligned score: one MIDI item per part, macro dynamics from the reference.

usage: perform_ensemble.py ALIGNED.json MACRO.json MODELS.json MAP.json OUTDIR [--corr C.json] [--offset S]
ALIGNED.json: align_score.py output (notes with part, qn, len_qn, pitch, t, dur) + optional "slurs" in the score.
MACRO.json : {"t":[...], "db":[...]} reference loudness curve (macro_dynamics.py 'curve' or a finer one).
MAP.json   : {"Vn1": {"track": "SSO VN1", "model": "SSO VN1", "offset_db": 0, "vib": 70}, ...} part -> track/model.
Each model: dyn_cc, dyn_db (relative table), vib_cc, legato {slur_vel, rebow_vel, overlap}, attack_vel, shift_*.
Corrections: {"macro_db": {"<second>": dB}} applied to every part's dynamics (smoothed), {"part_db": {part: dB}}.
"""
import sys, os, json, argparse, math
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('aligned'); ap.add_argument('macro'); ap.add_argument('models'); ap.add_argument('map'); ap.add_argument('outdir')
ap.add_argument('--corr'); ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--no-gate', action='store_true'); ap.add_argument('--dyn-gain', type=float, default=1.0); ap.add_argument('--top-cc', type=int, default=None)
a = ap.parse_args()
A = json.load(open(a.aligned)); MC = json.load(open(a.macro)); MODELS = json.load(open(a.models)); MAP = json.load(open(a.map))
corr = json.load(open(a.corr)) if a.corr else {}
mt = np.array(MC['t']); md = np.array(MC['db'])
mcorr_t = np.array(sorted(float(k) for k in corr.get('macro_db', {}))) if corr.get('macro_db') else None
mcorr_v = np.array([corr['macro_db'][k] for k in sorted(corr.get('macro_db', {}), key=float)]) if corr.get('macro_db') else None
notes = A['notes']
t_first = min(n['t'] for n in notes); t_last = max(n['t'] + n['dur'] for n in notes)
# gate the reference curve to sounding notes (any part) and bridge the rests, so attacks after silences
# start from the level of the music around them, not from the room decay
if not a.no_gate:
    act = np.zeros(len(mt), bool)
    for n in notes:
        act |= (mt >= n['t'] + 0.15) & (mt <= n['t'] + max(0.2, n['dur']) - 0.05)
    if act.sum() > 3:
        md = np.interp(mt, mt[act], md[act])
sel = (mt >= t_first - 1) & (mt <= t_last + 1)
ref_top = np.percentile(md[sel], 98)
slur_of = {}
for n in notes:
    if n.get('slur_id') is not None:
        slur_of[(n['part'], n['qn'])] = n['slur_id']


def tab(m, v, inverse=False):
    xs = np.array([p[0] for p in m['dyn_db']], float); ys = np.array([p[1] for p in m['dyn_db']], float)
    return float(np.interp(v, ys, xs)) if inverse else float(np.interp(v, xs, ys))


os.makedirs(a.outdir, exist_ok=True)
for part, cfg in MAP.items():
    M = MODELS[cfg['model']]; lg = M['legato']
    pn = sorted([n for n in notes if n['part'] == part], key=lambda n: (n['qn'], n['pitch']))
    if not pn:
        continue
    plan = []
    for k, n in enumerate(pn):
        prev = pn[k - 1] if k else None
        gap = n['t'] - (prev['t'] + prev['dur']) if prev else 9
        same_chord = prev is not None and abs(prev['qn'] - n['qn']) < 1e-6
        if prev is None or gap > 0.12 or same_chord:
            kind = 'attack'
        elif prev['pitch'] == n['pitch']:
            kind = 'repeat'
        elif n.get('slur_id') is not None and n.get('slur_id') == prev.get('slur_id'):
            kind = 'slur'
        else:
            kind = 'rebow'
        vel = {'attack': M['attack_vel']['normal'], 'repeat': M['attack_vel']['normal'], 'slur': lg['slur_vel'], 'rebow': lg['rebow_vel']}[kind]
        sh = {'attack': M['shift_attack'], 'repeat': M['shift_attack'], 'slur': M['shift_slur'], 'rebow': M['shift_rebow']}[kind]
        sh += corr.get('shift', {}).get(kind, 0.0)
        plan.append({'pitch': n['pitch'], 'kind': kind, 'vel': int(vel), 'on': n['t'] - sh + a.offset, 'ref_t': n['t'], 'end': n['t'] + n['dur'] + a.offset, 'shift': sh})
    out_notes = []
    poly = any(abs(pn[i]['qn'] - pn[i - 1]['qn']) < 1e-6 for i in range(1, len(pn)))
    for k, p in enumerate(plan):
        nxt = plan[k + 1] if k + 1 < len(plan) else None
        if nxt and nxt['kind'] == 'rebow' and lg.get('rebow_gap_mode') and not poly:
            off = nxt['on'] - lg.get('rebow_gap', 0.02)
        elif nxt and nxt['kind'] in ('slur', 'rebow') and not poly:
            off = nxt['on'] + lg['overlap']
        elif nxt and nxt['on'] < p['end'] + 0.03 and not poly:
            off = nxt['on'] - 0.02
        else:
            off = p['end'] - 0.02
        out_notes.append({'pitch': p['pitch'], 'beat': round(max(0, p['on']), 4), 'len': round(max(0.05, off - p['on']), 4), 'vel': p['vel']})
    # dynamics: reference macro curve (+ part offset + corrections) through the model's table
    top_cc = a.top_cc or M['dyn_top_cc']; top_db = tab(M, top_cc)
    ts = np.arange(max(0, pn[0]['t'] - 1.0), pn[-1]['t'] + pn[-1]['dur'] + 0.5, 0.05)
    L = np.interp(ts, mt, md)
    rel = (L - ref_top) * a.dyn_gain + cfg.get('offset_db', 0) + corr.get('part_db', {}).get(part, 0.0)
    if mcorr_t is not None:
        rel += np.interp(ts, mcorr_t, mcorr_v)
    # each CC point acts on the sound of the note that lands at ts: move by the median shift of the part
    shift_med = float(np.median([p['shift'] for p in plan]))
    ccs = []
    last = None
    for tt, r in zip(ts, rel):
        v = int(round(min(127, max(1, tab(M, top_db + r, inverse=True)))))
        if last is None or abs(v - last) >= 1:
            ccs.append({'beat': round(max(0.0, tt - shift_med + a.offset), 4), 'cc': M['dyn_cc'], 'value': v}); last = v
    for c, v in M.get('fixed', {}).items():
        ccs.insert(0, {'beat': 0.0, 'cc': int(c), 'value': v})
    if M.get('vib_cc') is not None:
        ccs.insert(0, {'beat': 0.0, 'cc': M['vib_cc'], 'value': cfg.get('vib', M.get('vib_default', 64))})
    end = max(x['beat'] + x['len'] for x in out_notes) + 2
    item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': part, 'notes': out_notes, 'cc': sorted(ccs, key=lambda c: c['beat']), 'cc_shape': 'linear'}
    json.dump({'track': cfg['track'], 'part': part, 'item': item, 'plan': plan}, open(os.path.join(a.outdir, cfg['track'].replace(' ', '_') + '.json'), 'w'))
    kinds = {}
    for p in plan:
        kinds[p['kind']] = kinds.get(p['kind'], 0) + 1
    print(part, '->', cfg['track'], len(out_notes), 'notes', kinds, 'cc range', min(c['value'] for c in ccs if c['cc'] == M['dyn_cc']), max(c['value'] for c in ccs if c['cc'] == M['dyn_cc']))
