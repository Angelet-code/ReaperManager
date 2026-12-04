"""Per-note level correction for v10 takes, against the v10 target (phrase level x --dyn-scale around the loudest note,
not the x0.5 targets the older correctors use). Measured = body median of the render's partial envelope
(ref_envelope.py), expected = dyn_scale * (level_db - max level_db); both minus their median. The new correction is
prev - damp * error. Copies the other correction kinds (shift, pb) from --carry so the builder finds them.
usage: v10_levelcorr.py RENDER_ENV.json OUT_PREFIX [--prev PREFIX] [--carry PREFIX] [--dyn-scale 2] [--damp 0.8]
"""
import sys, os, json, argparse, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
ap = argparse.ArgumentParser()
ap.add_argument('env'); ap.add_argument('out')
ap.add_argument('--prev', default=None); ap.add_argument('--carry', default=None)
ap.add_argument('--dyn-scale', type=float, default=2.0); ap.add_argument('--damp', type=float, default=0.8)
ap.add_argument('--max-step', type=float, default=8.0)
a = ap.parse_args()
S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']; N = len(S)
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
tk = np.array([n['t'] for n in S]); D = np.array([(S[k + 1]['t'] if k + 1 < N else S[k]['t'] + S[k]['dur']) - S[k]['t'] for k in range(N)])
E = json.load(open(a.env)); e = np.array([np.nan if v is None else v for v in E['db']]); t = E['t0'] + np.arange(len(e)) * E['dt']
meas = np.array([np.nanmedian(e[(t >= tk[k] + 0.1) & (t <= tk[k] + max(0.15, D[k] - 0.03))]) for k in range(N)])
Wt = np.array([n['level_db'] for n in TG]); exp_ = a.dyn_scale * (Wt - Wt.max())
err = (meas - np.median(meas)) - (exp_ - np.median(exp_))
prev = {int(k): float(v) for k, v in json.load(open(a.prev + '_level.json')).items()} if a.prev else {}
new = {str(k): round(float(np.clip(prev.get(k, 0.0) - a.damp * err[k], -a.max_step, a.max_step)), 2) for k in range(N)}
json.dump(new, open(a.out + '_level.json', 'w'))
if a.carry:
    for kind in ('shift', 'pb'):
        src = a.carry + '_' + kind + '.json'
        if os.path.exists(src):
            shutil.copy(src, a.out + '_' + kind + '.json')
print('level error per note (dB):', ' '.join('%d:%+.1f' % (k, err[k]) for k in range(N)))
print('rms %.2f, worst %+.1f (note %d)' % (np.sqrt(np.mean(err ** 2)), err[np.argmax(np.abs(err))], int(np.argmax(np.abs(err)))))
