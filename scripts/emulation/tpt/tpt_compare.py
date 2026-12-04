"""Compare trumpet renders of Il Silenzio with the reference: note-to-note consistency (the user's «rompen / de repente
muy suaves»), level, transitions and timing.

usage: tpt_compare.py REF_FEAT.json NOTES.json PLAN.json OUT_DIR NAME=render.wav [NAME=render.wav ...]
  REF_FEAT  reference-audio/analysis/silenzio_feat.json (ref_features_informed.py on the reference mix)
  NOTES     reference-audio/analysis/silenzio_notes.json (note list for ref_features_informed.py)
  PLAN      a perform*.py output (its plan kinds select the legato transitions for the profile)
Renders are measured with the same extractors as the reference (ref_features_informed.py, render_notes.py) so levels
are comparable. Per render (notes whose window >= 0.2 s; global median of render - reference removed):
  level err rms        |render - reference| per note (dB, rms)
  jumps                the error of a note minus the mean error of its two neighbours: «suave de golpe» <= -4 dB,
                       «fuerte de golpe» >= +4 dB; brightness jump >= +5 dB = «rompe», <= -5 dB = «apagada»
  |dBright| med/p90    brightness change between consecutive notes (the reference has its own)
  attack over REF      attack accent of the render minus the reference's >= 6 dB
  trans profile        median level profile around legato note changes (min dB and where)
  contour lag          lag of the high-passed level contour vs the reference (+ = render early) and its correlation
"""
import sys, os, json, subprocess
import numpy as np
from scipy.ndimage import uniform_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); DIAG = os.path.join(EMU, 'diag')
ref_p, notes_p, plan_p, out = sys.argv[1:5]
items = [s.split('=', 1) for s in sys.argv[5:]]
os.makedirs(out, exist_ok=True)
R = json.load(open(ref_p)); plan = json.load(open(plan_p))['plan']
rn = R['notes']; N = len(rn)
py = sys.executable


def run(args):
    r = subprocess.run([py] + args, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        print('FAILED', args[0], r.stderr[-600:], file=sys.stderr)
    return r.stdout


win = np.array([min(rn[k]['t'] + rn[k]['dur'], rn[k + 1]['t'] if k + 1 < N else 1e9) - rn[k]['t'] for k in range(N)])
ok = win >= 0.2


def jump(e):
    o = np.full(N, np.nan)
    for k in range(N):
        if ok[k]:
            nb = [e[j] for j in (k - 1, k + 1) if 0 <= j < N and ok[j]]
            if nb:
                o[k] = e[k] - np.mean(nb)
    return o


def trans_profile(F):
    rel = np.arange(-0.4, 0.5001, 0.005)
    sel = [k for k, p in enumerate(plan) if p['kind'] in ('slur', 'rebow', 'legato') and k > 0 and rn[k - 1]['dur'] > 0.5 and rn[k]['dur'] > 0.4]
    t = np.array(F['frames']['t']); d = uniform_filter1d(np.array(F['frames']['db']), 6, mode='nearest')
    P = np.array([np.interp(rn[k]['t'] + rel, t, d) - np.median(np.interp(rn[k]['t'] + rel, t, d)) for k in sel])
    med = np.median(P, 0); j = int(np.argmin(med))
    return {'n': len(sel), 'min_db': round(float(med[j]), 1), 'min_at_ms': round(1000 * float(rel[j]))}


def contour_lag(Fr, Fx):
    HOP = 0.005
    g = np.arange(rn[0]['t'] - 0.3, rn[-1]['t'] + rn[-1]['dur'], HOP)
    s_ = lambda F: np.interp(g, np.array(F['frames']['t']), np.array(F['frames']['db']))
    hp = lambda v: v - uniform_filter1d(v, int(1.2 / HOP), mode='nearest')
    a_, b_ = hp(s_(Fr)), hp(s_(Fx))
    ins = np.zeros(len(g), bool)
    for n in rn:
        ins |= (g >= n['t']) & (g < n['t'] + n['dur'])
    best = None
    for lag in range(-60, 61):
        if lag >= 0:
            x, y, m = a_[lag:], b_[:len(b_) - lag], ins[lag:]
        else:
            x, y, m = a_[:lag], b_[-lag:], ins[:lag]
        c = np.corrcoef(x[m], y[m])[0, 1]
        if best is None or c > best[1]:
            best = (lag, c)
    return best[0] * 5, round(float(best[1]), 2), round(float(np.corrcoef(a_[ins], b_[ins])[0, 1]), 2)


ref_notes_p = os.path.join(out, 'REF_notes.json')
if not os.path.exists(ref_notes_p):
    run([os.path.join(DIAG, 'render_notes.py'), R['audio'], ref_p, ref_notes_p, '--tune', '12'])
FN = json.load(open(ref_notes_p))
rows = {'REF': {'trans': trans_profile(R), 'bright_jump_med': round(float(np.nanmedian(np.abs(np.diff([q['bright_db'] for q in FN])))), 1),
                'bright_jump_p90': round(float(np.nanpercentile(np.abs(np.diff([q['bright_db'] for q in FN])), 90)), 1)}}
per_note = {}
for name, wav in items:
    fp = os.path.join(out, f'{name}_feat.json'); np_ = os.path.join(out, f'{name}_notes.json')
    run([os.path.join(EMU, 'ref_features_informed.py'), wav, notes_p, fp])
    run([os.path.join(DIAG, 'render_notes.py'), wav, ref_p, np_])
    F = json.load(open(fp)); RNs = json.load(open(np_))
    le = np.array([F['notes'][k]['mean_db'] - rn[k]['mean_db'] for k in range(N)]); le -= np.median(le[ok])
    be = np.array([RNs[k]['bright_db'] - FN[k]['bright_db'] for k in range(N)]); be -= np.median(be[ok])
    lj, bj = jump(le), jump(be)
    acc = np.array([RNs[k]['acc_db'] - FN[k]['acc_db'] for k in range(N)])
    br = np.array([q['bright_db'] for q in RNs], float)
    soft = [k for k in range(N) if ok[k] and lj[k] <= -4]; loud = [k for k in range(N) if ok[k] and lj[k] >= 4]
    brk = [k for k in range(N) if ok[k] and bj[k] >= 5]; dark = [k for k in range(N) if ok[k] and bj[k] <= -5]
    hard = [k for k in range(N) if acc[k] >= 6]
    dips = [k for k in range(N) if ok[k] and RNs[k]['dip_db'] <= -6 and FN[k]['dip_db'] > -4]
    row = {'level_err_rms': round(float(np.sqrt(np.mean(le[ok] ** 2))), 2), 'bright_err_rms': round(float(np.sqrt(np.mean(be[ok] ** 2))), 2),
           'lev_jump_med_p90': [round(float(np.nanmedian(np.abs(lj))), 2), round(float(np.nanpercentile(np.abs(lj[ok]), 90)), 2)],
           'br_jump_med_p90': [round(float(np.nanmedian(np.abs(bj))), 2), round(float(np.nanpercentile(np.abs(bj[ok]), 90)), 2)],
           'suave_de_golpe': len(soft), 'fuerte_de_golpe': len(loud), 'rompe_brillo': len(brk), 'apagada': len(dark),
           'ataque_sobre_ref': len(hard), 'bache_dentro': len(dips),
           'bright_jump_med': round(float(np.nanmedian(np.abs(np.diff(br)))), 1), 'bright_jump_p90': round(float(np.nanpercentile(np.abs(np.diff(br)), 90)), 1),
           'trans': trans_profile(F)}
    loop = run([os.path.join(EMU, 'compare.py'), ref_p, fp, plan_p, '--quiet'])
    try:
        lp = json.loads(loop.strip().splitlines()[0])
        row['phrase_corr'] = lp.get('phrase_corr'); row['shape_corr'] = lp.get('shape_corr_median'); row['vib_med'] = lp.get('vib_ren_median')
        row['vib_ref'] = lp.get('vib_ref_median')
    except Exception:
        pass
    row['contour_lag_ms'], row['contour_corr_best'], row['contour_corr_0'] = contour_lag(R, F)
    rows[name] = row
    per_note[name] = {'soft': soft, 'loud': loud, 'bright': brk, 'dark': dark, 'hard_attack': hard, 'dips': dips,
                      'lev_jump': [None if np.isnan(v) else round(float(v), 1) for v in lj], 'br_jump': [None if np.isnan(v) else round(float(v), 1) for v in bj]}

json.dump({'rows': rows, 'per_note': per_note}, open(os.path.join(out, 'tpt_compare.json'), 'w'), indent=1)
keys = [('level_err_rms', 'nivel por nota, rms dB'), ('lev_jump_med_p90', 'salto de nivel vs vecinas med/p90'),
        ('br_jump_med_p90', 'salto de brillo vs vecinas med/p90'), ('suave_de_golpe', 'notas «suave de golpe» (<= -4 dB)'),
        ('fuerte_de_golpe', 'notas «fuerte de golpe» (>= +4 dB)'), ('rompe_brillo', 'notas «rompe» (brillo >= +5 dB)'),
        ('apagada', 'notas apagadas (brillo <= -5 dB)'), ('ataque_sobre_ref', 'ataques >= 6 dB sobre la REF'),
        ('bache_dentro', 'baches <= -6 dB dentro de nota'), ('bright_jump_med', '|dbrillo| entre notas med'),
        ('bright_jump_p90', '|dbrillo| entre notas p90'), ('trans', 'perfil ligadas (min dB @ ms)'), ('phrase_corr', 'corr. de frase'),
        ('shape_corr', 'corr. forma de nota'), ('vib_med', 'vibrato med c'), ('contour_lag_ms', 'desfase contorno ms (+ = antes)'),
        ('contour_corr_0', 'corr. contorno en su sitio')]
names = list(rows)
print(f"{'métrica':40s} " + ' '.join(f'{n:>14s}' for n in names))
for k, lab in keys:
    vals = []
    for n in names:
        v = rows[n].get(k)
        if k == 'trans' and v:
            v = f"{v['min_db']}@{v['min_at_ms']}"
        vals.append(f'{str(v):>14s}')
    print(f'{lab:40s} ' + ' '.join(vals))
