"""Pachelbel SSO SVN take 'v8' (26 nov 2026). User on v7: "solo estás moviendo expresión y vibrato. Ni dynamics ni bow
emphasis... El vibrato lo mueves de manera binaria y el velocity también es completamente artificial".
lab8 (scripts/emulation/v8/lab8.py, 00 Calibracion/sso_fast_lab) measured the patch with waveform nulls:
  - CC21 is one sample switch at 64/65 (0-64 null -52..-59 dB, 65-127 the same sample): a CC21 curve cannot fade the
    vibrato. Pitch bend can: on the senza sample a written sine of 10/20/35 c measures 7.5/15.3/25.6 c (x0.74),
    and the senza sample is ~5 dB darker than the vibrato one (closer to the reference's tilt).
  - Dynamics (CC1): gain inside a layer, one hard layer switch between 84 and 86; crossing it on a held note restarts
    the sample (vibrato gone for ~0.8 s). Layer A = 1..84.
  - Bow Emph. is read per note-on (alternating on/off per bow change reproduces on/off note by note); on: the join is
    shallower (finger legato -3..-5 dB instead of -8..-10) and arrives 40-175 ms later; no effect on attacks.
  - Velocity inside a zone (finger 20-84, bow 85-127) does not change a legato note.
Base: build_pachelbel_v7.py (score notes, v6 plan, contour10 note shapes, per-note corrections). Changed:
  - vibrato (--vib-mode pb): CC21 held at 30 (senza samples); PB = intonation + a continuous vibrato per note with the
    reference's depth (vib_c / --vib-gain), rate (vib_hz) and a delayed, late-peaking depth envelope that dips at
    every finger change; phase continuous across notes;
  - Dynamics: CC1 carries the phrase dynamics (level_db smoothed --cc1-smooth s) in layer A (--cc1-lo..--cc1-hi),
    CC11 the rest (note shape, per-pitch zone offset, corrections), so total level = CC1 gain + CC11 gain;
  - Bow Emph. per note on CC17 (the patch's own CC, shown by right-clicking the control; lab8d: a switch between 64 and
    72, nulls -60 dB inside each side), on for --be-notes, whose note-ons move --be-shift s earlier (later arrival).
    Other CCs of the patch: Dynamics 1, Expression 11, Vibrato 21, Mute 16 (left at 0);
  - velocity follows the dynamics and the metre inside each zone (attack/finger/bow), never crossing a zone border.
usage: build_pachelbel_v8.py OUT.json [--corr PREFIX] [...]
"""
import json, os, argparse, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--corr', default=None); ap.add_argument('--skip-corr', default='', help='comma list of correction kinds not to load (level,shape,fill,shift,pb)'); ap.add_argument('--version', default='v8')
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
ap.add_argument('--vib-mode', choices=['pb', 'sample'], default='pb')
ap.add_argument('--vib-gain', type=float, default=0.74, help='measured / written vibrato depth (lab8)')
ap.add_argument('--vib-scale', type=float, default=1.0); ap.add_argument('--vib-min', type=float, default=3.0)
ap.add_argument('--vib-cap-fast', type=float, default=14.0, help='cap of the target depth on notes < 0.6 s (c)')
ap.add_argument('--vib-feat', default=PROJ + '/meas/v7/expr_v7n.json:REF', help='expressive_compare JSON:NAME with vib_c/vib_hz')
ap.add_argument('--vib-corr', default=None, help='{i: factor} per-note depth correction')
ap.add_argument('--cc1-lo', type=int, default=50); ap.add_argument('--cc1-hi', type=int, default=84)
ap.add_argument('--cc1-smooth', type=float, default=1.5)
ap.add_argument('--be-notes', default='4,8,10,13,16'); ap.add_argument('--be-shift', type=float, default=0.065)
ap.add_argument('--be-cc', type=int, default=17, help='Bow Emph. CC (SSO Solo Violin: 17; switch between 64 and 72, lab8d)')
ap.add_argument('--seed', type=int, default=8)
a = ap.parse_args()
BE = {int(x) for x in a.be_notes.split(',') if x.strip()}
RNG = np.random.default_rng(a.seed)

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
    p['on'] = round(p['on'] - scorr.get(k, 0.0) - (a.be_shift if k in BE else 0.0), 4); p['shift7'] = scorr.get(k, 0.0)
    p['be'] = k in BE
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
# ---- Dynamics (CC1) = phrase curve in layer A; CC11 = the rest. Gain law of CC1 in layer A (sso_violin_reglas R3,
# lab8 D: 78 -35.9, 82 -35.5, 84 -35.3 dB on D5), relative to CC1 75 where v7's corrections were measured.
G1 = {10: -64.6, 20: -58.7, 30: -53.2, 40: -48.6, 50: -44.4, 60: -42.0, 70: -40.8, 80: -39.8, 84: -39.45}
g1x = np.array(sorted(G1), float); g1y = np.array([G1[x] for x in sorted(G1)])
g1 = lambda c: np.interp(c, g1x, g1y)
g1inv = lambda d: np.interp(d, g1y, g1x)
ph = np.interp(ts, tk + D / 2, Wt)                  # per-note phrase level at note centres (dB)
ks = max(1, int(a.cc1_smooth / G))
ker = np.hanning(2 * ks + 1); ker /= ker.sum()
pad = np.concatenate([np.full(ks, ph[0]), ph, np.full(ks, ph[-1])])
ph = np.convolve(pad, ker, mode='valid')
cc1_c = np.clip(g1inv(g1(a.cc1_hi) + (ph - ph[ts >= plan[0]['on']].max())), a.cc1_lo, a.cc1_hi)
cc1_c = np.round(cc1_c)
lev11 = lev - (g1(cc1_c) - g1(75.0))
top = float(lev11[ts >= plan[0]['on']].max())
cc11 = np.clip(np.round(127 * 10 ** ((lev11 - top) / 20)), a.min_cc11, 127)

cc = [{'beat': 0.0, 'cc': 1, 'value': int(cc1_c[0])}, {'beat': 0.0, 'cc': 11, 'value': 0},
      {'beat': 0.0, 'cc': 21, 'value': 30 if a.vib_mode == 'pb' else 100},
      {'beat': 0.0, 'cc': a.be_cc, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
t_start = 1.5  # after the warm-up
last = None; last1 = None
for tt, v, v1 in zip(ts, cc11, cc1_c):
    if tt < t_start:
        continue
    if v != last:
        cc.append({'beat': round(float(tt), 4), 'cc': 11, 'value': int(v)}); last = v
    if v1 != last1:
        cc.append({'beat': round(float(tt), 4), 'cc': 1, 'value': int(v1)}); last1 = v1
for k in range(N):
    plan[k]['cc1'] = int(np.median(cc1_c[(ts >= tk[k]) & (ts < tk[k] + D[k])]))

# ---- CC21: sample mode = v7 per-note switching; pb mode = senza samples throughout
LATE = {int(x) for x in a.late_vib.split(',') if x.strip()}
LAT = {int(kv.split('=')[0]): float(kv.split('=')[1]) for kv in filter(None, a.late_at_map.split(','))}
ZV = {'senza': 30, 'vib': 100}
if a.vib_mode == 'sample':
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

# ---- Bow Emph. per note-on (CC17 by default: the patch reads it at each note-on)
cur = 0
for k, p in enumerate(plan):
    v = 127 if k in BE else 0
    if v != cur:
        tb = p['on'] - 0.10 if k == 0 else max(plan[k - 1]['on'] + 0.02, p['on'] - 0.10)
        cc.append({'beat': round(max(t_start, tb), 4), 'cc': a.be_cc, 'value': v}); cur = v

# ---- velocity: inside the zone the plan chose, following the phrase level (and the metre in the slow part)
lv = np.array([float(np.median(ph[(ts >= tk[k]) & (ts < tk[k] + D[k])])) for k in range(N)])
z = (lv - lv.min()) / max(1e-6, lv.max() - lv.min())
for k, p in enumerate(plan):
    p['vel7'] = p['vel']
    if p['kind'] == 'attack':
        continue
    if p['vel'] >= 85:                        # bow-legato zone
        v = 90 + 18 * z[k] + RNG.normal(0, 2.5)
        p['vel'] = int(np.clip(round(v), 86, 120))
    elif p['kind'] == 'rebow':                # bow change on the firm end of the finger zone
        v = 70 + 10 * z[k] + (3 if k % 2 == 0 else 0) + RNG.normal(0, 1.5)
        p['vel'] = int(np.clip(round(v), 66, 84))
    else:                                     # slur inside a bow
        v = 48 + 22 * z[k] + (4 if k % 2 == 0 else 0) + RNG.normal(0, 2.0)
        p['vel'] = int(np.clip(round(v), 30, 82))

# ---- pitch bend: intonation (per note) + continuous vibrato (pb mode)
base_pitch = {}
if a.pb and a.pb_base:
    f, nm = a.pb_base.rsplit(':', 1)
    base_pitch = {o['i']: o.get('intonation') for o in json.load(open(f))['res'][nm]}
f, nm = a.vib_feat.rsplit(':', 1)
VF = {o['i']: o for o in json.load(open(f))['res'][nm]}
vcorr = {int(k): float(v) for k, v in (jload(a.vib_corr, {}) or {}).items()}
ton = np.zeros(N); TP = np.zeros(N)
for k, p in enumerate(plan):
    tgt = (TG[k].get('intonation_c') or 0.0) * a.intonation if a.pb else 0.0
    ton[k] = float(np.clip(tgt - (base_pitch.get(k) or 0.0) + pbcorr.get(k, 0.0), -a.pb_max, a.pb_max)) if a.pb else 0.0
    TP[k] = (p['on'] - 0.3) if k == 0 else (tk[k] - a.pb_lead)
    p['pb_c'] = round(float(ton[k]), 1); p['pb_target'] = round(tgt, 1)
tp = np.arange(t_start, tk[-1] + D[-1] + 0.5, 0.01)
idx = np.clip(np.searchsorted(TP, tp, side='right') - 1, 0, N - 1)
inton = ton[idx].astype(float)
inton[tp < TP[0]] = 0.0
for k in range(1, N):                         # 25 ms raised-cosine steps between notes
    w = (tp >= TP[k]) & (tp < TP[k] + 0.025)
    inton[w] = ton[k - 1] + (ton[k] - ton[k - 1]) * 0.5 * (1 - np.cos(np.pi * (tp[w] - TP[k]) / 0.025))
vib = np.zeros_like(tp)
if a.vib_mode == 'pb':
    snd = np.clip(np.searchsorted(tk, tp, side='right') - 1, 0, N - 1)     # note sounding at tp
    dep = np.zeros(N); rate = np.zeros(N)
    for k in range(N):
        d = VF.get(k, {}).get('vib_c') or 0.0
        d = 0.0 if d < a.vib_min else (min(d, a.vib_cap_fast) if D[k] < 0.6 else d)
        dep[k] = d * a.vib_scale * vcorr.get(k, 1.0) / a.vib_gain
        rate[k] = float(np.clip(VF.get(k, {}).get('vib_hz') or 6.0, 5.2, 7.0))
        plan[k]['vib8'] = {'target_c': round(d, 1), 'written_c': round(float(dep[k]), 1), 'hz': round(rate[k], 2)}
    u = (tp - tk[snd]) / D[snd]
    longn = D[snd] >= 0.9
    sm = lambda x: x * x * (3 - 2 * x)
    # long notes: 35 % at the change, delayed rise to full at 55 %, 85 % at the end; short: 50 % -> 100 % in 0.12 s
    e_long = np.where(u < 0.55, 0.35 + 0.65 * sm(np.clip((u - 0.08) / 0.47, 0, 1)),
                      1.0 - 0.15 * sm(np.clip((u - 0.55) / 0.45, 0, 1)))
    e_short = 0.5 + 0.5 * sm(np.clip((tp - tk[snd]) / 0.12, 0, 1))
    env = np.where(longn, e_long, e_short)
    for k in range(1, N):                     # finger change: dip to 40 % over [t_k - 0.07, t_k + 0.09]
        w = (tp >= tk[k] - 0.07) & (tp < tk[k] + 0.09)
        env[w] *= 1 - 0.6 * 0.5 * (1 - np.cos(2 * np.pi * (tp[w] - (tk[k] - 0.07)) / 0.16))
    hn = np.hanning(61); hn /= hn.sum()
    noise = np.convolve(RNG.normal(0, 1, len(tp)), hn, mode='same'); noise /= max(1e-9, noise.std())
    Adep = np.convolve(dep[snd], np.ones(7) / 7, mode='same') * env * (1 + 0.15 * noise)
    hr = np.hanning(31); hr /= hr.sum()
    r = np.convolve(rate[snd], hr, mode='same')
    h2 = np.hanning(81); h2 /= h2.sum()
    noise2 = np.convolve(RNG.normal(0, 1, len(tp)), h2, mode='same')
    r = r * (1 + 0.03 * noise2 / max(1e-9, noise2.std()))
    phase = 2 * np.pi * np.cumsum(r) * 0.01
    vib = Adep * np.sin(phase)
    vib[tp < tk[0]] = 0.0
pbv = np.clip(np.round(8192 * (inton + vib) / 100), -8192, 8191).astype(int)
lastp = None
for tt, v in zip(tp, pbv):
    if v != lastp:
        cc.append({'beat': round(float(tt), 4), 'pb': int(v)}); lastp = v

wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
notes = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu]
notes += [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]
cc.sort(key=lambda c: (c['beat'], c.get('cc', 200)))
item = {'bar': 1, 'bars': 13, 'name': a.version, 'cc_shape': 'square', 'notes': notes, 'cc': cc}
summ = {'cc1': [int(cc1_c[ts >= plan[0]['on']].min()), int(cc1_c.max())], 'vib_mode': a.vib_mode, 'be_notes': sorted(BE), 'vel': [p['vel'] for p in plan], 'cc11_range': [int(cc11[ts >= plan[0]['on']].min()), int(cc11.max())], 'top_db': round(top, 2),
        'late_vib': sorted(k for k in LATE if plan[k]['vib'] == 'vib'), 'late_at': a.late_at, 'late_at_map': LAT,
        'pb_c': [p['pb_c'] for p in plan], 'floor': [a.floor, a.floor_pre, a.floor_post, a.floor_ref, a.floor_slope], 'fill_win': [a.fill_pre, a.fill_post],
        'corr': a.corr, 'fill': {k: v for k, v in fillc.items() if v > 0}, 'shift7': {k: v for k, v in scorr.items() if v}}
curves = {'t0': 0.0, 'dt': G, 'lev_pre': [round(float(v), 3) for v in lev_pre], 'base': [round(float(v), 3) for v in base],
          'target': [round(float(v), 3) for v in target], 'written': [round(float(v - top), 3) for v in lev11], 'cc1': [int(v) for v in cc1_c]}
summ['env'] = a.env
json.dump({'version': a.version, 'item': item, 'plan': plan, 'summary': summ, 'curves': curves}, open(a.out, 'w'))
json.dump({'midi': [item]}, open(os.path.splitext(a.out)[0] + '_take.json', 'w'))
print(json.dumps(summ))
