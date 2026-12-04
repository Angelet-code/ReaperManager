"""Pachelbel STRAD VN v4 / SWAM VN v4 / LLP VN v2 takes (26 nov 2026, strad_swam_llp_v4.md). User on v3: the selected
notes 27-32 (30.30-34.06 s) are far too soft with big jumps at its edges, the Strad sounds flat (no vibrato), and
"falta algo que no estás teniendo en cuenta": a real note swells and lets go before the next one.

  - level per note: reference-audio/analysis/pachelbel_targets_0_42.json level_db (REF partial body smoothed over 5
    notes, x0.5, steps <= 1.5 dB), not the per-note partial level of the mix (v3);
  - note shape: contour10 (10 equal segments of [t_k, t_k+1], dB from the note's peak, fast onset): the level curve
    passes through each segment centre, so a join goes through the old note's release into the new note's onset
    (no "louder note held" over the join any more); per-segment corrections measured on a render (--corr);
  - joins legato as v3 (Strad Virtuoso vel 100 / 60 ms overlap, SWAM vel 90 / 40 ms, LLP vel 64 / 60 ms);
  - vibrato: SWAM CC1 depth per note as v3 (+ v3's per-note factors); Strad CC14 per note (rise 0.3 s early, fall at
    the change) and CC20 64 (style with the widest long-note vibrato, lab X2); LLP CC21 is a binary switch between the
    non-vibrato (<= 64: 1-3 c) and vibrato (>= 90: 6-10 c, ~10 dB louder) sample sets (lab LLP2), so CC21 127 where the
    reference vibrates >= --llp-vib-th cents, 0 elsewhere, at the sounding change;
  - SWAM intonation by pitch bend as v3; the Strad (pitch bend = articulation) and LLP (no response) cannot.
usage: build_pachelbel_v4.py strad|swam|llp OUT.json [--corr PREFIX] [--version v4] [--join-floor dB]
Writes OUT.json ({track, version, item, plan}) and OUT_take.json ({"midi": [item]}) for midi_takes.py add.
PREFIX_level.json {i: dB}, PREFIX_shift.json {i: s earlier}, PREFIX_vib.json {i: factor}, PREFIX_shape.json {i: [10 dB]},
PREFIX_fill.json {i: dB lift at join i}.
"""
import json, os, argparse, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('inst', choices=['strad', 'swam', 'llp']); ap.add_argument('out')
ap.add_argument('--corr', default=None); ap.add_argument('--version', default=None)
ap.add_argument('--init-shift', default=None, help='v3 shift corrections to start from (PREFIX_shift.json)')
ap.add_argument('--init-vib', default=None, help='v3 vibrato factors to start from (PREFIX_vib.json)')
ap.add_argument('--join-floor', type=float, default=None, help='the CC curve never dips more than this many dB below '
                'the lower of the two body levels over [onset - floor_pre, onset + floor_post] (the transition only, so the '
                'old note keeps its release)')
ap.add_argument('--floor-pre', type=float, default=0.04); ap.add_argument('--floor-post', type=float, default=0.10)
ap.add_argument('--legato-vel', type=int, default=None)
ap.add_argument('--cc-lead', type=float, default=None, help='write the level curve this much earlier (SWAM ~0.04)')
ap.add_argument('--llp-vib-th', type=float, default=7.0); ap.add_argument('--llp-vib-offset', type=float, default=-10.0)
ap.add_argument('--llp-cc1', type=int, default=70); ap.add_argument('--strad-cc20', type=int, default=64)
ap.add_argument('--phrase-s', type=float, default=2.5); ap.add_argument('--intonation', type=float, default=1.0)
ap.add_argument('--vib-lead', type=float, default=0.3)
a = ap.parse_args()

S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']
F = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_feat_score_0_42.json')))['notes']
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
MOD = json.load(open(os.path.join(EMU, 'instruments_violin.json')))
M = MOD[{'strad': 'STRAD VN', 'swam': 'SWAM VN', 'llp': 'LLP VN'}[a.inst]]
N = len(S)
track = {'strad': 'STRAD VN', 'swam': 'SWAM VN', 'llp': 'LLP VN'}[a.inst]
version = a.version or ('v2' if a.inst == 'llp' else 'v4')
lead = a.cc_lead if a.cc_lead is not None else (0.04 if a.inst == 'swam' else 0.0)


def jload(p, default):
    try:
        return json.load(open(p))
    except (FileNotFoundError, TypeError):
        return default


pre = a.corr
lcorr = {int(k): float(v) for k, v in jload(pre and pre + '_level.json', {}).items()}
scorr = {int(k): float(v) for k, v in (jload(pre and pre + '_shift.json', None) or jload(a.init_shift, {})).items()}
vcorr = {int(k): float(v) for k, v in (jload(pre and pre + '_vib.json', None) or jload(a.init_vib, {})).items()}
shcorr = {int(k): np.array(v, float) for k, v in jload(pre and pre + '_shape.json', {}).items()}
fillc = {int(k): float(v) for k, v in jload(pre and pre + '_fill.json', {}).items()}


def tab(t, x, inverse=False):
    xs = np.array([p[0] for p in t], float); ys = np.array([p[1] for p in t], float)
    if inverse:
        o = np.argsort(ys); return float(np.interp(x, ys[o], xs[o]))
    return float(np.interp(x, xs, ys))


tk = np.array([n['t'] for n in S]); D = np.array([(S[k + 1]['t'] if k + 1 < N else S[k]['t'] + S[k]['dur']) - S[k]['t'] for k in range(N)])
L = np.array([TG[k]['level_db'] for k in range(N)]) + np.array([lcorr.get(k, 0.0) for k in range(N)])
vib_t = np.array([TG[k]['vib_c'] if TG[k].get('vib_c') is not None else 2.0 for k in range(N)])
llp_v = vib_t >= a.llp_vib_th
if a.inst == 'llp':
    L = L + np.where(llp_v, a.llp_vib_offset, 0.0)  # vibrato set ~10 dB louder (lab LLP2); corrections on top

# ---- note plan (same timing rule as v3, per instrument)
plan = []
for k, n in enumerate(S):
    arr = F[k].get('arrive_s') or 0.08
    arr = 0.08 if arr > 0.2 else float(np.clip(arr, 0.0, 0.15))
    iv = n['pitch'] - S[k - 1]['pitch'] if k else 0
    if a.inst == 'strad':
        kind, vel, on = ('attack', 90, n['t'] - 0.08) if k == 0 else \
            ('legato', 100, n['t'] + arr - (0.115 + (0.12 if iv >= 10 else (0.03 if iv >= 5 else 0.0))))
    elif a.inst == 'swam':
        kind, vel, on = ('attack', M['attack_vel']['slow'], n['t'] - 0.069) if k == 0 else \
            ('legato', a.legato_vel or M['legato']['slur_vel'], n['t'] + arr - 0.17)
    else:
        kind, vel, on = ('attack', 64, n['t'] - 0.15) if k == 0 else ('legato', 64, n['t'] + arr - 0.11)
    on -= scorr.get(k, 0.0)
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': kind, 'vel': int(vel), 'on': round(on, 4), 'ref_t': n['t'],
                 'level_db': round(float(L[k]), 2)})
ovl = {'strad': 0.06, 'swam': M['legato']['overlap'], 'llp': 0.06}[a.inst]
notes = []
for k, p in enumerate(plan):
    off = plan[k + 1]['on'] + ovl if k + 1 < N else S[k]['t'] + S[k]['dur']
    p['off'] = round(off, 4)
    notes.append({'pitch': p['pitch'], 'beat': p['on'], 'len': round(off - p['on'], 4), 'vel': p['vel']})

# ---- level curve: through every segment centre of every note (REF time = sounding time)
px, py = [], []
for k in range(N):
    c = np.array(TG[k]['contour10'], float) + shcorr.get(k, np.zeros(10))
    c = c - c.max()
    m = float(np.median(c[1:9]))
    for j in range(10):
        px.append(tk[k] + (j + 0.5) * D[k] / 10); py.append(L[k] + c[j] - m)
    plan[k]['contour'] = [round(float(v), 1) for v in c]
px = np.array(px); py = np.array(py)
step = 0.01
t0 = plan[0]['on'] - 0.6
ts = np.arange(t0, S[-1]['t'] + S[-1]['dur'] + 0.3, step)
lev = np.interp(ts, px, py)
if a.join_floor is not None:
    for k in range(1, N):
        w = (ts >= tk[k] - a.floor_pre) & (ts < tk[k] + a.floor_post)
        lev[w] = np.maximum(lev[w], min(L[k - 1], L[k]) - a.join_floor)
# per-join fill measured on a render: raised cosine over [t_k - 0.04, t_k + 0.11] (the join minimum falls around the
# onset; the reference's hall keeps the old note ringing there, the renders dip deeper)
for k, fv in fillc.items():
    if 0 < k < N and fv > 0:
        w = (ts >= tk[k] - 0.04) & (ts < tk[k] + 0.11)
        lev[w] += fv * 0.5 * (1 - np.cos(2 * np.pi * (ts[w] - (tk[k] - 0.04)) / 0.15))
kof = np.clip(np.searchsorted(tk, ts, side='right') - 1, 0, N - 1)
tcc = ts - lead

cc = []


def emit(num, vals, times, tol=1):
    last = None
    for tt, v in zip(times, vals):
        v = int(round(min(127, max(1, v))))
        if last is None or abs(v - last) >= tol:
            cc.append({'beat': round(max(0.0, tt), 4), 'cc': num, 'value': v}); last = v


ks = []
if a.inst == 'strad':
    cen = tk + D / 2
    P = np.array([np.sum(D * np.exp(-0.5 * ((cen - c) / (a.phrase_s / 2)) ** 2) * L) /
                  np.sum(D * np.exp(-0.5 * ((cen - c) / (a.phrase_s / 2)) ** 2)) for c in cen])
    top_db = tab(M['dyn_db'], 100)
    cc1_note = [tab(M['dyn_db'], top_db + d, inverse=True) for d in np.minimum(P - P.max(), 0.0)]
    emit(1, [cc1_note[k] for k in kof], tcc)
    g = lev - P[kof]
    g = g - g.max()
    emit(11, [127 * 10 ** (v / 20) for v in g], tcc)
    cc.append({'beat': round(max(0.0, t0 - 0.05), 4), 'cc': 20, 'value': a.strad_cc20})
    for k, p in enumerate(plan):
        v = int(round(np.clip(tab(M['vib_cents'], vib_t[k] * vcorr.get(k, 1.0), inverse=True), 0, 127)))
        tv = t0 if k == 0 else S[k]['t'] + min(0.1, float(F[k].get('arrive_s') or 0.08))
        if k and v > plan[k - 1]['cc14']:
            tv = max(S[k]['t'] - a.vib_lead, S[k - 1]['t'] + 0.15)
        cc.append({'beat': round(max(0.0, tv), 4), 'cc': 14, 'value': v}); p['cc14'] = v
    ks = [{'pitch': 36, 'beat': round(max(0.1, t0 - 0.3), 4), 'len': 0.05, 'vel': 100}]
elif a.inst == 'swam':
    top_db = tab(M['dyn_db'], 100)
    emit(11, [tab(M['dyn_db'], top_db + v - lev.max(), inverse=True) for v in lev], tcc)
    vt = np.array([vib_t[k] * vcorr.get(k, 1.0) for k in range(N)])
    v1 = np.array([np.clip(tab(M['vib_cents'], v, inverse=True), 0, 127) for v in vt])
    vv = v1[kof].astype(float)
    for k in range(1, N):
        w = (ts >= tk[k]) & (ts < tk[k] + 0.15)
        x = (ts[w] - tk[k]) / 0.15
        vv[w] = v1[k - 1] + (v1[k] - v1[k - 1]) * 0.5 * (1 - np.cos(np.pi * x))
    emit(1, vv, ts)
    for k, p in enumerate(plan):
        p['cc1'] = int(round(v1[k]))
    cm = [F[k].get('cents_med') for k in range(N)]
    gmed = float(np.median([c for c in cm if c is not None]))
    for k, p in enumerate(plan):
        dev = 0.0 if cm[k] is None else float(np.clip(cm[k] - gmed, -40, 40)) * a.intonation
        cc.append({'beat': round(max(0.0, p['on'] if k else t0), 4), 'pb': int(round(8191 * dev / 200))}); p['pb_c'] = round(dev, 1)
else:
    cc.append({'beat': round(max(0.0, t0 - 0.05), 4), 'cc': 1, 'value': a.llp_cc1})
    emit(7, [tab(M['vol_db'], v - lev.max() - 1.0, inverse=True) for v in lev], tcc)
    for k, p in enumerate(plan):
        v21 = 127 if llp_v[k] else 0
        tv = t0 if k == 0 else S[k]['t'] + min(0.1, float(F[k].get('arrive_s') or 0.08))
        cc.append({'beat': round(max(0.0, tv), 4), 'cc': 21, 'value': v21}); p['cc21'] = v21
cc.sort(key=lambda c: c['beat'])
end = S[-1]['t'] + S[-1]['dur'] + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': version, 'notes': sorted(ks + notes, key=lambda n: n['beat']),
        'cc': cc, 'cc_shape': 'linear'}
json.dump({'track': track, 'version': version, 'item': item, 'plan': plan}, open(a.out, 'w'))
json.dump({'midi': [item]}, open(os.path.splitext(a.out)[0] + '_take.json', 'w'))
print(track, version, 'notes', len(notes), 'cc', len(cc), 'level', round(float(L.min()), 1), '..', round(float(L.max()), 1))
