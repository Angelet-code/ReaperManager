"""Offline per-note level/brightness prediction for the SSO trumpet from the lab CC1 map (sso_tpt_lab lot A), so a
MIDI plan can be checked for note-to-note jumps before rendering.

usage: tpt_predict.py LAB_MEAS.json REF_FEAT.json OUT.json NAME=midi.json [NAME=midi.json ...] [--ren NAME=feat.json]
  LAB_MEAS   tpt_lab_measure.py output of lot A (cc1_map per pitch; Tree or Close stem)
  midi.json  a perform*.py output ({"item": {...}}) or a rpp_midi.py track ({"items": [...]})
Per note (window = reference [t, min(t+dur, next t)], body = window minus 0.15 s after the onset):
  pred_db = map_level(pitch, CC1 median in the body) + 20*log10(CC11 median / 127)
  pred_br = map_brightness(pitch, CC1)
  CC1 is read as written (Kontakt's slew is ignored: up 0.35-0.6 s, down 0.05-0.1 s), so fast CC1 moves are
  predicted more cleanly than they sound.
Output: per note predictions, error vs the reference (global median removed), jumps vs neighbours, and, if --ren
gives the measured features of a render of that MIDI, the correlation prediction/measurement (validation).
"""
import json, argparse, math
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('lab'); ap.add_argument('ref'); ap.add_argument('out'); ap.add_argument('midis', nargs='+')
ap.add_argument('--ren', action='append', default=[])
ap.add_argument('--corr-out', default=None, help='NAME=path: write {"note_db": {i: dB}} = -(predicted error) for that MIDI')
ap.add_argument('--corr-gain', type=float, default=0.7)
a = ap.parse_args()
LAB = json.load(open(a.lab))['cc1_map']
pitches = sorted(int(p) for p in LAB if sum(1 for r in LAB[p] if r['cc1'] >= 10) >= 8)  # skip floor-only pitches
rn = json.load(open(a.ref))['notes']; N = len(rn)


def grid(key):
    ccs = sorted({r['cc1'] for p in pitches for r in LAB[str(p)] if r['cc1'] >= 10})
    def col(p):
        rr = sorted([r for r in LAB[str(p)] if r['cc1'] >= 10], key=lambda r: r['cc1'])
        return [np.interp(c, [r['cc1'] for r in rr], [r[key] for r in rr]) for c in ccs]
    G = np.array([col(p) for p in pitches])
    return np.array(ccs, float), G


CC, GL = grid('db'); _, GB = grid('bright')


def mapv(G, pitch, cc1):
    col = np.array([np.interp(cc1, CC, G[i]) for i in range(len(pitches))])
    return float(np.interp(pitch, pitches, col))


def load_midi(path):
    d = json.load(open(path))
    if 'item' in d:
        it = d['item']
        cc = {}
        for c in it['cc']:
            cc.setdefault(c['cc'], []).append((c['beat'], c['value']))
        return {k: sorted(v) for k, v in cc.items()}
    it = d['items'][0]
    return {int(k): sorted((q[0], q[1]) for q in v) for k, v in it['cc'].items()}


def series_med(pts, t0, t1, default):
    if not pts:
        return default
    ts = np.array([p[0] for p in pts]); vs = np.array([p[1] for p in pts], float)
    g = np.linspace(t0, t1, 20)
    j = np.clip(np.searchsorted(ts, g, side='right') - 1, 0, len(vs) - 1)
    return float(np.median(vs[j]))


win = [(n['t'], min(n['t'] + n['dur'], rn[k + 1]['t'] if k + 1 < N else 1e9)) for k, n in enumerate(rn)]
ok = np.array([(b - a_) >= 0.2 for a_, b in win])
refl = np.array([n['mean_db'] for n in rn])
res = {}
for spec in a.midis:
    name, path = spec.split('=', 1)
    cc = load_midi(path)
    rows = []
    for k, n in enumerate(rn):
        t0, t1 = win[k]; b0 = min(t0 + 0.15, (t0 + t1) / 2)
        c1 = series_med(cc.get(1, []), b0, t1, 70); c11 = series_med(cc.get(11, []), b0, t1, 127)
        rows.append({'i': k, 'cc1': round(c1, 1), 'cc11': round(c11, 1),
                     'pred_db': round(mapv(GL, n['pitch'], c1) + 20 * math.log10(max(c11, 1) / 127), 2),
                     'pred_br': round(mapv(GB, n['pitch'], c1), 2)})
    pdb = np.array([r['pred_db'] for r in rows]); pbr = np.array([r['pred_br'] for r in rows])
    err = pdb - refl; err -= np.median(err[ok])
    jl = np.full(N, np.nan); jb = np.full(N, np.nan)
    for k in range(N):
        if ok[k]:
            nb = [j for j in (k - 1, k + 1) if 0 <= j < N and ok[j]]
            if nb:
                jl[k] = err[k] - np.mean(err[nb]); jb[k] = pbr[k] - np.mean(pbr[nb])
    out = {'rows': rows, 'err_rms': round(float(np.sqrt(np.mean(err[ok] ** 2))), 2),
           'lev_jump_abs_med_p90': [round(float(np.nanmedian(np.abs(jl))), 2), round(float(np.nanpercentile(np.abs(jl[ok]), 90)), 2)],
           'br_step_abs_med_p90': [round(float(np.nanmedian(np.abs(np.diff(pbr[ok])))), 2), round(float(np.nanpercentile(np.abs(np.diff(pbr[ok])), 90)), 2)],
           'soft_jumps': int(np.sum(jl[ok] <= -4)), 'loud_jumps': int(np.sum(jl[ok] >= 4)),
           'cc1_note_range': [float(min(r['cc1'] for r in rows)), float(max(r['cc1'] for r in rows))]}
    for rspec in a.ren:
        rname, rpath = rspec.split('=', 1)
        if rname != name:
            continue
        F = json.load(open(rpath))['notes']
        meas = np.array([F[k]['mean_db'] for k in range(N)])
        c = np.corrcoef(pdb[ok], meas[ok])[0, 1]
        dm = meas - refl; dm -= np.median(dm[ok])
        out['validation'] = {'corr_pred_meas_level': round(float(c), 3), 'corr_pred_meas_error': round(float(np.corrcoef(err[ok], dm[ok])[0, 1]), 3),
                             'slope': round(float(np.polyfit(pdb[ok], meas[ok], 1)[0]), 2)}
    if a.corr_out and a.corr_out.split('=', 1)[0] == name:
        corr = {str(k): round(float(-a.corr_gain * err[k]), 2) for k in range(N) if ok[k]}
        json.dump({'note_db': corr, 'source': 'tpt_predict.py', 'gain': a.corr_gain}, open(a.corr_out.split('=', 1)[1], 'w'))
    res[name] = out
    print(name, json.dumps({k: v for k, v in out.items() if k != 'rows'}))
json.dump(res, open(a.out, 'w'), indent=0)
