"""Pachelbel SSO SVN take 'v7 C' (26 nov 2026, sso_v7.md). User on v6 (with LLP): "todavía está lejos... falta algo que no
estás teniendo en cuenta". What was missing, measured (expressive_compare.py): the note shape (a real note swells to a
peak ~45 % into a long note, ~65 % into an eighth, and lets go 5-6 dB before the next one; the SSO long notes grew to
the end because of the sample's own post-transition sag and v6's start floor), expressive intonation (0 in the SSO),
uniform vibrato, brightness (lab only).

Base: the v6 C plan (gen/v6/SSO_SVN_v6_C_v6h.json): score notes, transition kinds and velocities, per-note arrival
corrections, per-note CC21. Rebuilt:
  - CC1 constant (--cc1, layer A, where CC1 is only gain), so every level and shape is the CC11 curve (amplitude law,
    instant: sso_violin_reglas.md R5);
  - CC11 = level_db (pachelbel_targets_0_42.json) + per-pitch zone offset (-0.6 x cal1) + measured corrections, with the
    note shape contour10: the curve passes through every segment centre of every note (as strad/build_pachelbel_v4.py),
    a floor only on the transition itself ([t_k - floor_pre, t_k + floor_post]) and a short fill where a join is deeper
    than the reference. The SSO's own envelope (post-transition sag, sample crescendo, late-vibrato switch) is
    compensated by the per-segment correction measured on a render (v4_corr.py _shape), never by an onset ramp;
  - vibrato: CC21 per note as v6; on the slow part's vibrato notes (--late-vib) senza from the note-on, vib at
    sounding time + --late-at (lab7: the vibrato then enters ~0.2 s later);
  - intonation by pitch bend (lab7: the SSO violin follows it, +-8192 = +-100 c, linear, ~36 ms on a sounding note):
    PB = (intonation_c x --intonation) - the sample's own pitch at PB 0 (measured per note) + measured correction,
    written --pb-lead before the sounding time (attack: before the note-on).
usage: build_pachelbel_v7.py OUT.json [--corr PREFIX] [--pb-base expr.json:NAME] [...]
PREFIX_level/_shape/_fill/_shift.json from v4_corr.py; PREFIX_pb.json {i: cents} from v7_corr.py.
Writes OUT.json ({plan, item}) and OUT_take.json ({"midi": [item]}) for midi_takes.py add "SSO SVN" "v7 C".
"""
import json, os, argparse, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--corr', default=None); ap.add_argument('--skip-corr', default='', help='comma list of correction kinds not to load (level,shape,fill,shift,pb)'); ap.add_argument('--version', default='v7 C')
ap.add_argument('--base', default=PROJ + '/gen/v6/SSO_SVN_v6_C_v6h.json')
ap.add_argument('--cc1', type=int, default=75)
ap.add_argument('--floor', type=float, default=1.0); ap.add_argument('--floor-pre', type=float, default=0.06)
ap.add_argument('--floor-post', type=float, default=0.10); ap.add_argument('--floor-slope', type=float, default=0.0, help='dB/s taper of the floor outside its window (0 = hard window, v7a-f)'); ap.add_argument('--floor-ref', choices=['min', 'max'], default='min')
ap.add_argument('--gain', type=float, default=0.6, help='per-pitch zone offset factor (cal1)')
ap.add_argument('--late-vib', default='0,1,3,4,7,8,9,10', help='notes with senza -> vib inside the note ("" = none)')
ap.add_argument('--late-at', type=float, default=0.20)
ap.add_argument('--late-at-map', default='', help='"i=s,..." per-note switch time after the sounding time')
ap.add_argument('--pb', dest='pb', action='store_true', default=True); ap.add_argument('--no-pb', dest='pb', action='store_false')
ap.add_argument('--intonation', type=float, default=1.0); ap.add_argument('--pb-lead', type=float, default=0.04)
ap.add_argument('--pb-max', type=float, default=60.0)
ap.add_argument('--pb-base', default=PROJ + '/meas/v6/expressive_all.json:SSO6',
                help='expressive_compare JSON:NAME with the sample pitch at PB 0 per note')
ap.add_argument('--min-cc11', type=int, default=12)
ap.add_argument('--env', default=None, help='v7_env.py fine envelope correction (dB on a 10 ms grid)')
ap.add_argument('--fill-pre', type=float, default=0.04); ap.add_argument('--fill-post', type=float, default=0.11)
a = ap.parse_args()

S = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_score_0_42.json')))['notes']
TG = json.load(open(os.path.join(ROOT, 'reference-audio/analysis/pachelbel_targets_0_42.json')))['notes']
B = json.load(open(a.base)); plan = [dict(p) for p in B['plan']]
N = len(S)
assert len(plan) == N


def jload(p, default):
    try:
        return json.load(open(p))
    except (FileNotFoundError, TypeError):
        return default


pre = a.corr
SKIPC = set(filter(None, a.skip_corr.split(',')))
_jl = jload
jload = lambda p, d: d if (p and any(p.endswith('_' + c + '.json') for c in SKIPC)) else _jl(p, d)
lcorr = {int(k): float(v) for k, v in jload(pre and pre + '_level.json', {}).items()}
scorr = {int(k): float(v) for k, v in jload(pre and pre + '_shift.json', {}).items()}
shcorr = {int(k): np.array(v, float) for k, v in jload(pre and pre + '_shape.json', {}).items()}
fillc = {int(k): float(v) for k, v in jload(pre and pre + '_fill.json', {}).items()}
pbcorr = {int(k): float(v) for k, v in jload(pre and pre + '_pb.json', {}).items()}

# ---- timing: v6 plan + extra arrival corrections (s earlier), note-offs again
for k, p in enumerate(plan):
    p['on'] = round(p['on'] - scorr.get(k, 0.0), 4); p['shift7'] = scorr.get(k, 0.0)
OVL = 0.06
for k, p in enumerate(plan):
    if k + 1 < N:
        q = plan[k + 1]
        if q['kind'] in ('slur', 'rebow'):
            p['off'] = q['on'] + OVL
        elif q['kind'] == 'attack':
            p['off'] = min(p['off'], q['on'] - 0.08)
    p['off'] = round(max(p['off'], p['on'] + 0.05), 4)

# ---- written level per note: target + per-pitch zone offset + measured correction
cal = json.load(open(PROJ + '/meas/v4/cal1.json'))
lvl = {int(p): v['A'][0] for p, v in cal.items() if 'A' in v}
mean_notes = float(np.mean([lvl[n['pitch']] for n in S]))
pitch_db = {p: -a.gain * (v - mean_notes) for p, v in lvl.items()}
tk = np.array([n['t'] for n in S])
D = np.array([(S[k + 1]['t'] if k + 1 < N else S[k]['t'] + S[k]['dur']) - S[k]['t'] for k in range(N)])
ENV = jload(a.env, None) if a.env else None
if ENV is not None:          # the fine envelope correction supersedes the per-note level and per-segment shape ones
    lcorr, shcorr = {}, {}
Wt = np.array([TG[k]['level_db'] for k in range(N)])
Wp = np.array([pitch_db[S[k]['pitch']] for k in range(N)])
Wc = np.array([lcorr.get(k, 0.0) for k in range(N)])
G = 0.01
ts = np.arange(0.0, S[-1]['t'] + S[-1]['dur'] + 0.6, G)


def curve(levels, corr_shape):
    px, py = [], []
    for k in range(N):
        c = np.array(TG[k]['contour10'], float) + (shcorr.get(k, np.zeros(10)) if corr_shape else 0.0)
        c = c - c.max()
        m = float(np.median(c[1:9]))
        for j in range(10):
            px.append(tk[k] + (j + 0.5) * D[k] / 10); py.append(levels[k] + c[j] - m)
        if corr_shape:
            plan[k]['contour_w'] = [round(float(v), 1) for v in c]
    return np.interp(ts, np.array(px), np.array(py))


target = curve(Wt, False)            # what should sound (no zone offsets)
base = curve(Wt + Wp, False)         # + per-pitch zone offsets
if ENV is not None:
    lev = base + np.interp(ts, ENV['t0'] + ENV['dt'] * np.arange(len(ENV['r'])), np.array(ENV['r']))
else:
    lev = curve(Wt + Wp + Wc, True)
lev_pre = lev.copy()
W = (Wt + Wp + Wc) if ENV is None else np.array([float(np.median(lev[(ts >= tk[k] + 0.1) & (ts <= tk[k] + D[k] - 0.05)])) for k in range(N)])
for k in range(N):
    plan[k]['level_w'] = round(float(W[k]), 2)
for k in range(1, N):
    ref = min(W[k - 1], W[k]) if a.floor_ref == 'min' else max(W[k - 1], W[k])
    if a.floor_slope > 0:
        # held over [t_k - floor_pre, t_k + floor_post], then fading at floor_slope dB/s on both sides: no step (v7c-f:
        # a hard window end dropped the CC11 10-13 dB in 10 ms at t_k + 0.10 and made the "jumps" and holes)
        w = (ts >= tk[k] - 0.5) & (ts < tk[k] + 0.5)
        d = np.maximum(0.0, np.maximum(ts[w] - (tk[k] + a.floor_post), (tk[k] - a.floor_pre) - ts[w]))
        lev[w] = np.maximum(lev[w], ref - a.floor - a.floor_slope * d)
    else:
        w = (ts >= tk[k] - a.floor_pre) & (ts < tk[k] + a.floor_post)
        lev[w] = np.maximum(lev[w], ref - a.floor)
for k, fv in fillc.items():
    if 0 < k < N and fv > 0:
        w = (ts >= tk[k] - a.fill_pre) & (ts < tk[k] + a.fill_post)
        lev[w] += fv * 0.5 * (1 - np.cos(2 * np.pi * (ts[w] - (tk[k] - a.fill_pre)) / (a.fill_pre + a.fill_post)))
top = float(lev[ts >= plan[0]['on']].max())
cc11 = np.clip(np.round(127 * 10 ** ((lev - top) / 20)), a.min_cc11, 127)

cc = [{'beat': 0.0, 'cc': 1, 'value': a.cc1}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100},
      {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
t_start = 1.5  # after the warm-up
last = None
for tt, v in zip(ts, cc11):
    if tt < t_start:
        continue
    if v != last:
        cc.append({'beat': round(float(tt), 4), 'cc': 11, 'value': int(v)}); last = v

# ---- CC21 per note; late vibrato: senza from the note-on, vib at sounding time + late_at
LATE = {int(x) for x in a.late_vib.split(',') if x.strip()}
LAT = {int(kv.split('=')[0]): float(kv.split('=')[1]) for kv in filter(None, a.late_at_map.split(','))}
ZV = {'senza': 30, 'vib': 100}
cur = None
for k, p in enumerate(plan):
    late = k in LATE and p['vib'] == 'vib'
    start = 'senza' if late else p['vib']
    if start != cur:
        if k == 0:
            tc = p['on'] - 0.5
        elif p['kind'] == 'attack':
            tc = max(plan[k - 1]['off'] + 0.01, p['on'] - 0.08)
        else:
            tc = p['on'] - 0.003
        cc.append({'beat': round(max(t_start, tc), 4), 'cc': 21, 'value': ZV[start]}); cur = start
    if late:
        cc.append({'beat': round(tk[k] + LAT.get(k, a.late_at), 4), 'cc': 21, 'value': ZV['vib']}); cur = 'vib'
    p['vib7'] = ('late' if late else p['vib'])

# ---- pitch bend: intonation
base_pitch = {}
if a.pb and a.pb_base:
    f, nm = a.pb_base.rsplit(':', 1)
    base_pitch = {o['i']: o.get('intonation') for o in json.load(open(f))['res'][nm]}
for k, p in enumerate(plan):
    if not a.pb:
        p['pb_c'] = 0.0; continue
    tgt = (TG[k].get('intonation_c') or 0.0) * a.intonation
    c = float(np.clip(tgt - (base_pitch.get(k) or 0.0) + pbcorr.get(k, 0.0), -a.pb_max, a.pb_max))
    tp = (p['on'] - 0.3) if k == 0 else (tk[k] - a.pb_lead)
    cc.append({'beat': round(max(t_start, tp), 4), 'pb': int(np.clip(round(8192 * c / 100), -8192, 8191))})
    p['pb_c'] = round(c, 1); p['pb_target'] = round(tgt, 1)

wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
notes = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu]
notes += [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]
cc.sort(key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': 13, 'name': a.version, 'cc_shape': 'square', 'notes': notes, 'cc': cc}
summ = {'cc1': a.cc1, 'cc11_range': [int(cc11[ts >= plan[0]['on']].min()), int(cc11.max())], 'top_db': round(top, 2),
        'late_vib': sorted(k for k in LATE if plan[k]['vib'] == 'vib'), 'late_at': a.late_at, 'late_at_map': LAT,
        'pb_c': [p['pb_c'] for p in plan], 'floor': [a.floor, a.floor_pre, a.floor_post, a.floor_ref, a.floor_slope], 'fill_win': [a.fill_pre, a.fill_post],
        'corr': a.corr, 'fill': {k: v for k, v in fillc.items() if v > 0}, 'shift7': {k: v for k, v in scorr.items() if v}}
curves = {'t0': 0.0, 'dt': G, 'lev_pre': [round(float(v), 3) for v in lev_pre], 'base': [round(float(v), 3) for v in base],
          'target': [round(float(v), 3) for v in target], 'written': [round(float(v - top), 3) for v in lev]}
summ['env'] = a.env
json.dump({'version': a.version, 'item': item, 'plan': plan, 'summary': summ, 'curves': curves}, open(a.out, 'w'))
json.dump({'midi': [item]}, open(os.path.splitext(a.out)[0] + '_take.json', 'w'))
print(json.dumps(summ))
