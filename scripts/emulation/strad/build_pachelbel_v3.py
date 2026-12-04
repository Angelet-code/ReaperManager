"""Pachelbel STRAD VN v3 / SWAM VN v3 (25 nov 2026, strad_swam_v3.md). User after hearing the v2/it3 takes: notes that
do not last what they should, the reference is far more continuous ("ataque al que le falta aire"), vibrato too wide or
missing, level jumps "que parecen bug", worst from bar 7.

  - notes: the score-corrected list (reference-audio/analysis/pachelbel_score_0_42.json, 45 notes);
  - joins: every transition is legato (overlap), no gaps. Strad: Virtuoso (KS 36) at velocity 100 (< 105, so never a
    portamento; lab X5: -12/+9/+7/+12 slurs arrive without slide); SWAM: overlap 0.04 at velocity 90;
  - level per note: the reference body level measured on the note's partials (micro_compare.py, REF in
    meas/v6/micro_before.json), flat inside the note (optional --shape from the reference contour), the louder of the
    two notes held over [onset - hold_pre, onset + hold_post] so the join does not dip (a step down holds the old
    level only until the onset: holding it longer gave the quieter note a loud start, 11-15 dB jumps in notes 37/40); Strad: CC1 = smoothed phrase
    level, CC11 = per-note residual as a plain gain; SWAM: CC11 (dynamics) only;
  - vibrato per note from the reference vib_c: Strad CC14 at the sounding change (acts only on notes >= ~1 s: lab
    X1-X3/Y, short legato notes give 2-6 c whatever CC14/CC20/CC1); a rise is sent --vib-lead s before the change; SWAM CC1 depth, ramped over the first 0.15 s of the note;
  - SWAM: expressive intonation, per-note pitch bend = --intonation x (reference cents - median) (SWAM VN INT);
  - corrections measured on a render: --level-corr {i: dB}, --shift-corr {i: s earlier}, --vib-corr {i: factor}.
usage: build_pachelbel_v3.py strad|swam OUT.json [--corr PREFIX] [--level-corr F] [--shift-corr F] [--vib-corr F] [--shape G]
       [--hold-pre 0.06] [--hold-post 0.08] [--fill "i=dB,..."] [--volume-db V] [--track NAME]
Writes OUT.json ({track, item, plan}), OUT_replace.json (replace_midi) and OUT_build.json (build_beat, new track).
"""
import json, os, argparse, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('inst', choices=['strad', 'swam']); ap.add_argument('out')
ap.add_argument('--track', default=None); ap.add_argument('--volume-db', type=float, default=None)
ap.add_argument('--level-corr', default=None); ap.add_argument('--shift-corr', default=None)
ap.add_argument('--vib-corr', default=None)
ap.add_argument('--corr', default=None, help='prefix: PREFIX_level.json, PREFIX_shift.json, PREFIX_vib.json')
ap.add_argument('--shape', type=float, default=None, help='reference contour gain inside the note (0 = flat)')
ap.add_argument('--hold-pre', type=float, default=0.06); ap.add_argument('--hold-post', type=float, default=0.08)
ap.add_argument('--down-post', type=float, default=0.0, help='a step DOWN holds the old level only until onset + this')
ap.add_argument('--fill', default='', help='"i=dB,..." extra raised-cosine lift over the join window of note i')
ap.add_argument('--phrase-s', type=float, default=2.5); ap.add_argument('--headroom', type=float, default=4.0)
ap.add_argument('--legato-vel', type=int, default=None); ap.add_argument('--intonation', type=float, default=1.0)
ap.add_argument('--top-cc', type=int, default=100)
ap.add_argument('--vib-lead', type=float, default=0.3, help='Strad: a CC14 RISE for note k is sent this long before its sounding change (the library vibrato builds slowly)')
a = ap.parse_args()

S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']
F = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_feat_score_0_42.json')))['notes']
REF = {o['i']: o for o in json.load(open(PROJ + '/meas/v6/micro_before.json'))['res']['REF']}
MOD = json.load(open(os.path.join(EMU, 'instruments_violin.json')))
M = MOD['STRAD VN' if a.inst == 'strad' else 'SWAM VN']
N = len(S)
track = a.track or ('STRAD VN v3' if a.inst == 'strad' else 'SWAM VN v3')
shape_gain = a.shape if a.shape is not None else (0.0 if a.inst == 'strad' else 0.4)


def load_corr(p):
    return {int(k): float(v) for k, v in json.load(open(p)).items()} if p else {}


if a.corr:
    a.level_corr = a.level_corr or a.corr + '_level.json'; a.shift_corr = a.shift_corr or a.corr + '_shift.json'
    a.vib_corr = a.vib_corr or a.corr + '_vib.json'
lcorr = load_corr(a.level_corr); scorr = load_corr(a.shift_corr); vcorr = load_corr(a.vib_corr)
fill = {int(k): float(v) for k, v in (s.split('=') for s in a.fill.split(',') if s)}


def tab(t, x, inverse=False):
    xs = np.array([p[0] for p in t], float); ys = np.array([p[1] for p in t], float)
    return float(np.interp(x, ys, xs)) if inverse else float(np.interp(x, xs, ys))


# ---- per-note level target (dB, relative): reference body level on the note's partials
body = np.array([REF[k]['body_db'] for k in range(N)], float)
T = body - np.max(body) + np.array([lcorr.get(k, 0.0) for k in range(N)])
tk = np.array([n['t'] for n in S])
# smoothed phrase level (duration-weighted gaussian over note centres)
cen = np.array([n['t'] + 0.5 * n['dur'] for n in S]); w_d = np.array([n['dur'] for n in S])
P = np.array([np.sum(w_d * np.exp(-0.5 * ((cen - c) / (a.phrase_s / 2)) ** 2) * T) /
              np.sum(w_d * np.exp(-0.5 * ((cen - c) / (a.phrase_s / 2)) ** 2)) for c in cen])

# ---- note plan
plan = []
for k, n in enumerate(S):
    f = F[k]
    arr = f.get('arrive_s') or 0.08
    arr = 0.08 if arr > 0.2 else float(np.clip(arr, 0.0, 0.15))  # > 0.2 s: reference measurement artefact (27, 37)
    iv = n['pitch'] - S[k - 1]['pitch'] if k else 0
    if a.inst == 'strad':
        if k == 0:
            kind, vel, on = 'attack', 90, n['t'] - 0.08
        else:
            A = 0.115 + (0.12 if iv >= 10 else (0.03 if iv >= 5 else 0.0))
            kind, vel, on = 'legato', a.legato_vel or 100, n['t'] + arr - A
    else:
        if k == 0:
            att = f.get('attack_s') or 0.2
            kind, vel, on = 'attack', (M['attack_vel']['slow'] if att > 0.4 else M['attack_vel']['normal']), n['t'] - 0.069
        else:
            kind, vel, on = 'legato', a.legato_vel or M['legato']['slur_vel'], n['t'] + arr - 0.17
    on -= scorr.get(k, 0.0)
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': kind, 'vel': int(vel), 'on': round(on, 4), 'ref_t': n['t'],
                 'iv': iv, 'level_db': round(float(T[k]), 2), 'phrase_db': round(float(P[k]), 2)})
ovl = 0.06 if a.inst == 'strad' else M['legato']['overlap']
notes = []
for k, p in enumerate(plan):
    off = plan[k + 1]['on'] + ovl if k + 1 < N else S[k]['t'] + S[k]['dur']
    p['off'] = round(off, 4)
    notes.append({'pitch': p['pitch'], 'beat': p['on'], 'len': round(off - p['on'], 4), 'vel': p['vel']})

# ---- level curve on a 10 ms grid (reference time = sounding time; CC written at that time)
step = 0.01
t0 = plan[0]['on'] - 0.6
ts = np.arange(t0, S[-1]['t'] + S[-1]['dur'] + 0.3, step)
kof = np.clip(np.searchsorted(tk, ts, side='right') - 1, 0, N - 1)
if a.inst == 'strad':
    Dk = np.minimum(P - np.max(P), 0.0)                      # CC1 part (phrase)
    Rk = T - np.max(P) - Dk                                  # CC11 part (residual), median moved to -headroom
    Rk = Rk - np.median(Rk) - a.headroom
    lev_note = Rk
else:
    lev_note = T.copy()
lev = lev_note[kof].astype(float)
# optional reference contour inside the note body
if shape_gain > 0:
    for k in range(N):
        c = np.array(F[k]['contour'], float); c = np.clip(c - c.max(), -12, 0) * shape_gain
        tq = S[k]['t'] + np.linspace(0, 1, 11) * S[k]['dur']
        w = (kof == k) & (ts >= S[k]['t'] + 0.10)
        if w.any():
            lev[w] += np.interp(ts[w], tq, c)
# join hold: the louder of the two notes over the join window, plus optional fill
for k in range(1, N):
    post = a.hold_post if lev_note[k] >= lev_note[k - 1] else a.down_post
    w = (ts >= tk[k] - a.hold_pre) & (ts < tk[k] + post)
    lev[w] = np.maximum(lev[w], max(lev_note[k - 1], lev_note[k]))
    w = (ts >= tk[k] - a.hold_pre) & (ts < tk[k] + a.hold_post)
    if fill.get(k):
        x = (ts[w] - (tk[k] - a.hold_pre)) / (a.hold_pre + a.hold_post)
        lev[w] += fill[k] * 0.5 * (1 - np.cos(2 * np.pi * x))
# smooth the steps (40 ms) so no CC step is a click
kern = np.ones(4) / 4
lev = np.convolve(np.pad(lev, (2, 1), mode='edge'), kern, mode='valid')[:len(ts)]

cc = []


def emit(num, vals, times, tol=1):
    last = None
    for tt, v in zip(times, vals):
        v = int(round(min(127, max(1, v))))
        if last is None or abs(v - last) >= tol:
            cc.append({'beat': round(max(0.0, tt), 4), 'cc': num, 'value': v}); last = v


if a.inst == 'strad':
    top_db = tab(M['dyn_db'], a.top_cc)
    cc1_note = [tab(M['dyn_db'], top_db + d, inverse=True) for d in Dk]
    emit(1, [cc1_note[k] for k in kof], ts)
    emit(11, [127 * 10 ** (min(0.0, v) / 20) for v in lev], ts)
    # CC14 per note at the SOUNDING change (reference onset + arrival): CC14 acts at once on the sounding note, and a
    # legato note-on comes 0.2-0.4 s before the change, so CC14 at note-on set the vibrato of the previous note's end
    # (v3c-f: each note's vibrato followed the NEXT note's CC14). Develops only on notes >= ~1 s (lab X/Y).
    for k, p in enumerate(plan):
        vt = (REF[k].get('vib_c') or 2.0) * vcorr.get(k, 1.0)
        v = int(round(np.clip(tab(M['vib_cents'], vt, inverse=True), 0, 127)))
        tv = t0 if k == 0 else S[k]['t'] + min(0.1, float(F[k].get('arrive_s') or 0.08))
        if k and v > plan[k - 1]['cc14']:
            tv = max(S[k]['t'] - a.vib_lead, S[k - 1]['t'] + 0.15)
        cc.append({'beat': round(max(0.0, tv), 4), 'cc': 14, 'value': v}); p['cc14'] = v
    ks = [{'pitch': 36, 'beat': round(max(0.1, t0 - 0.3), 4), 'len': 0.05, 'vel': 100}]
else:
    top_db = tab(M['dyn_db'], a.top_cc)
    emit(11, [tab(M['dyn_db'], top_db + v, inverse=True) for v in lev], ts)
    # vibrato depth CC1, ramped over [t_k, t_k + 0.15]
    vt = np.array([(REF[k].get('vib_c') or 2.0) * vcorr.get(k, 1.0) for k in range(N)])
    v1 = np.array([np.clip(tab(M['vib_cents'], v, inverse=True), 0, 127) for v in vt])
    for k, p in enumerate(plan):
        p['cc1'] = int(round(v1[k]))
    vv = v1[kof].astype(float)
    for k in range(1, N):
        w = (ts >= tk[k]) & (ts < tk[k] + 0.15)
        x = (ts[w] - tk[k]) / 0.15
        vv[w] = v1[k - 1] + (v1[k] - v1[k - 1]) * 0.5 * (1 - np.cos(np.pi * x))
    emit(1, vv, ts)
    if a.intonation:
        cm = [F[k].get('cents_med') for k in range(N)]
        g = float(np.median([c for c in cm if c is not None]))
        for k, p in enumerate(plan):
            dev = 0.0 if cm[k] is None else float(np.clip(cm[k] - g, -40, 40)) * a.intonation
            cc.append({'beat': round(max(0.0, p['on'] if k else t0), 4), 'pb': int(round(8191 * dev / 200))}); p['pb_c'] = round(dev, 1)
    ks = []
cc.sort(key=lambda c: c['beat'])
end = S[-1]['t'] + S[-1]['dur'] + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': track, 'notes': sorted(ks + notes, key=lambda n: n['beat']),
        'cc': cc, 'cc_shape': 'linear'}
json.dump({'track': track, 'item': item, 'plan': plan}, open(a.out, 'w'))
base = os.path.splitext(a.out)[0]
json.dump({'type': 'replace_midi', 'track': track, 'midi': [item]}, open(base + '_replace.json', 'w'))
vol = a.volume_db if a.volume_db is not None else (-7.0 if a.inst == 'strad' else -2.0)
json.dump({'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4],
           'tracks': [{'name': track, 'volume_db': vol, 'fx': [{'patch': M['patch']}], 'midi': [item]}]},
          open(base + '_build.json', 'w'))
print(track, 'notes', len(notes), 'cc', len(cc), 'level range', round(float(T.min()), 1), 'dB',
      'cc11', (min(c['value'] for c in cc if c.get('cc') == 11), max(c['value'] for c in cc if c.get('cc') == 11)))
