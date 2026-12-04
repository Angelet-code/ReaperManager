"""Compare several renders of a mono line with the reference: the old loop metrics plus the defects found on
25 nov 2026 (brightness jumps between notes, vibrato switching on/off inside notes, transition dip timing).

usage: sso_v2_compare.py REF_FEAT.json CLEAN_NOTES.json PLAN.json OUT_DIR NAME=render.wav [NAME=render.wav ...]
PLAN.json: a perform*.py output whose plan kinds (slur/rebow) select the transitions for the profile.
Writes OUT_DIR/<NAME>_feat.json, <NAME>_notes.json and OUT_DIR/compare_summary.json; prints one table.
"""
import sys, os, json, subprocess
import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE)
ref_p, clean_p, plan_p, out = sys.argv[1:5]
items = [s.split('=', 1) for s in sys.argv[5:]]
os.makedirs(out, exist_ok=True)
R = json.load(open(ref_p)); plan = json.load(open(plan_p))['plan']
rn = R['notes']
py = sys.executable


def run(args):
    return subprocess.run([py] + args, capture_output=True, text=True).stdout


def vib_flips(F):
    """Notes (>= 0.6 s) whose body has both 'no vibrato' (< 4 c) and 'vibrato' (> 9 c) windows (frames 'vib' are sparse,
    one value per analysis window)."""
    t = np.array(F['frames']['t']); v = np.array([np.nan if q is None else q for q in F['frames']['vib']], float)
    n_fl = 0; n_long = 0; per = []
    for n in F['notes']:
        if n['dur'] < 0.6:
            continue
        n_long += 1
        w = (t >= n['t'] + 0.2) & (t <= n['t'] + n['dur'] - 0.15) & np.isfinite(v)
        vv = v[w]
        if len(vv) < 2:
            continue
        n_fl += int((vv.min() < 4) and (vv.max() > 9)); per.append(round(float(np.ptp(vv)), 1))
    return n_fl, n_long, per


def trans_profile(F, kinds=('slur', 'rebow')):
    rel = np.arange(-0.4, 0.5001, 0.005)
    sel = [k for k, p in enumerate(plan) if p['kind'] in kinds and k > 0 and rn[k - 1]['dur'] > 0.5 and rn[k]['dur'] > 0.4]
    if not sel:  # e.g. a run of short detached notes: no long legato transitions to profile
        return {'n': 0, 'min_db': None, 'min_at_ms': None, 'at_0ms': None, 'at_-160ms': None}
    t = np.array(F['frames']['t']); d = uniform_filter1d(np.array(F['frames']['db']), 6, mode='nearest')
    P = []
    for k in sel:
        tk = rn[k]['t']; v = np.interp(tk + rel, t, d); P.append(v - np.median(v))
    P = np.array(P); med = np.median(P, 0)
    j = int(np.argmin(med))
    return {'n': len(sel), 'min_db': round(float(med[j]), 1), 'min_at_ms': round(1000 * float(rel[j])),
            'at_0ms': round(float(med[int(round(0.4 / 0.005))]), 1), 'at_-160ms': round(float(med[int(round(0.24 / 0.005))]), 1)}


def contour_lag(Fr, Fx):
    HOP = 0.005
    g = np.arange(rn[0]['t'] - 0.3, rn[-1]['t'] + rn[-1]['dur'], HOP)
    s = lambda F: np.interp(g, np.array(F['frames']['t']), np.array(F['frames']['db']))
    hp = lambda v: v - uniform_filter1d(v, int(1.2 / HOP), mode='nearest')
    a_, b_ = hp(s(Fr)), hp(s(Fx))
    ins = np.zeros(len(g), bool)
    for n in rn:
        ins |= (g >= n['t']) & (g < n['t'] + n['dur'])
    best = None
    for lag in range(-80, 81):
        if lag >= 0:
            x, y, m = a_[lag:], b_[:len(b_) - lag], ins[lag:]
        else:
            x, y, m = a_[:lag], b_[-lag:], ins[:lag]
        c = np.corrcoef(x[m], y[m])[0, 1]
        if best is None or c > best[1]:
            best = (lag, c)
    c0 = np.corrcoef(a_[ins], b_[ins])[0, 1]
    return round(best[0] * 5), round(float(best[1]), 2), round(float(c0), 2)


rows = {}
for name, wav in [('REF', None)] + items:
    if name == 'REF':
        F = R
        notes_p = os.path.join(out, 'REF_notes.json')
        if not os.path.exists(notes_p):
            run([os.path.join(HERE, 'render_notes.py'), R['audio'], ref_p, notes_p])
    else:
        fp = os.path.join(out, f'{name}_feat.json')
        run([os.path.join(EMU, 'ref_features.py'), wav, clean_p, fp])
        F = json.load(open(fp))
        notes_p = os.path.join(out, f'{name}_notes.json')
        run([os.path.join(HERE, 'render_notes.py'), wav, ref_p, notes_p])
    N = json.load(open(notes_p))
    br = np.array([q['bright_db'] for q in N], float)
    row = {'bright_jump_med': round(float(np.nanmedian(np.abs(np.diff(br)))), 1),
           'bright_jump_p90': round(float(np.nanpercentile(np.abs(np.diff(br)), 90)), 1),
           'dips_lt6': int(sum(1 for q in N if q['dip_db'] is not None and q['dip_db'] < -6)),
           'rises': int(sum(q['rises'] for q in N)), 'hf_am_med': round(float(np.nanmedian([q['hf_am_db'] or np.nan for q in N])), 2)}
    fl, nl, per = vib_flips(F)
    row['vib_flip_notes'] = f'{fl}/{nl}'
    row['vib_note_range_med'] = round(float(np.median(per)), 1) if per else None
    row['trans'] = trans_profile(F)
    if name != 'REF':
        cmp_out = run([os.path.join(EMU, 'compare.py'), ref_p, fp, plan_p, '--quiet'])
        try:
            row['loop'] = json.loads(cmp_out.strip().splitlines()[0])
        except Exception:
            row['loop'] = {'raw': cmp_out[:300]}
        row['contour_lag_ms'], row['contour_corr_best'], row['contour_corr_0'] = contour_lag(R, F)
        # arrival error (pitch arrival vs reference) for every legato note, and per kind
        ax = np.array([np.nan if n.get('arrive_s') is None else n['arrive_s'] for n in F['notes']], float)
        ar = np.array([np.nan if n.get('arrive_s') is None else n['arrive_s'] for n in rn], float)
        on_err = []
        for k, (x, r) in enumerate(zip(F['notes'], rn)):
            if k and plan[k]['kind'] in ('slur', 'rebow'):
                on_err.append((x.get('arrive_s') or np.nan) - (r.get('arrive_s') or np.nan))
        on_err = np.array(on_err, float)
        if np.isfinite(on_err).any():
            row['legato_arrive_err_ms_med'] = round(1000 * float(np.nanmedian(on_err)))
            row['legato_arrive_err_ms_mad'] = round(1000 * float(np.nanmedian(np.abs(on_err - np.nanmedian(on_err)))))
        # every note: pitch arrival error, and share of notes whose pitch arrives > 80 ms after the reference's (or never)
        all_err = ax - ar
        row['arrive_err_ms_med'] = round(1000 * float(np.nanmedian(all_err))) if np.isfinite(all_err).any() else None
        row['arrive_err_ms_mad'] = round(1000 * float(np.nanmedian(np.abs(all_err - np.nanmedian(all_err))))) if np.isfinite(all_err).any() else None
        cm = np.array([np.nan if n.get('cents_med') is None else n['cents_med'] for n in F['notes']], float)
        row['pitch_ok'] = f"{int(np.sum(np.abs(cm) < 50))}/{len(cm)}"
        row['late_notes'] = f"{int(sum(1 for x, r in zip(ax, ar) if np.isfinite(r) and (not np.isfinite(x) or x > r + 0.08)))}/{int(np.isfinite(ar).sum())}"
    rows[name] = row

json.dump(rows, open(os.path.join(out, 'compare_summary.json'), 'w'), indent=1)
keys = [('loop.level_err_rms_db', 'nivel/nota rms dB'), ('loop.phrase_corr', 'corr. frase'), ('loop.shape_corr_median', 'corr. forma nota'),
        ('loop.vib_ren_median', 'vibrato med c (ref %.1f)' % rows.get(items[0][0], {}).get('loop', {}).get('vib_ref_median', float('nan')) if items else ''),
        ('loop.dip_ren_median', 'bache transición med dB'), ('bright_jump_med', '|dbrillo| entre notas med'), ('bright_jump_p90', '|dbrillo| p90'),
        ('vib_flip_notes', 'notas con vibrato on/off dentro'), ('vib_note_range_med', 'rango vibrato dentro de nota med c'),
        ('trans.min_db', 'perfil ligadas: mínimo dB'), ('trans.min_at_ms', 'perfil ligadas: mínimo en ms'), ('trans.at_-160ms', 'perfil a -160 ms'),
        ('contour_lag_ms', 'desfase contorno ms (+ = antes)'), ('contour_corr_0', 'corr. contorno en su sitio'),
        ('legato_arrive_err_ms_med', 'llegada ligadas: error med ms'), ('legato_arrive_err_ms_mad', 'llegada ligadas: dispersión ms'),
        ('arrive_err_ms_med', 'llegada todas: error med ms'), ('arrive_err_ms_mad', 'llegada todas: dispersión ms'),
        ('late_notes', 'notas que llegan >80 ms tarde'), ('pitch_ok', 'notas con la altura bien (±50 c)'),
        ('dips_lt6', 'baches < -6 dB dentro de nota'), ('rises', 'resubidas > 5 dB'), ('hf_am_med', 'aleteo 2-6 kHz med dB')]


def get(d, k):
    for part in k.split('.'):
        if not isinstance(d, dict) or part not in d:
            return None
        d = d[part]
    return d


names = list(rows)
print(f"{'métrica':38s} " + ' '.join(f'{n:>12s}' for n in names))
for k, lab in keys:
    print(f'{lab:38s} ' + ' '.join(f"{str(get(rows[n], k)):>12s}" for n in names))
