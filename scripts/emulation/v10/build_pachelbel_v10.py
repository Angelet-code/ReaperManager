"""Pachelbel SSO SVN take 'v10' (26 nov 2026), from build_pachelbel_v9.py. User on v9: «Está mejor, desde luego. Sin
embargo, creo que el movimiento de Dynamics no es natural ni correcto. ¿Podemos asemejarlo a la envolvente de la
referencia?»
Changes from v9 (--dyn ref, default):
  - the level curve is the reference's own envelope (ref_envelope.py: partials of the sounding notes, old + new note
    summed over each join, 10 ms), smoothed --env-smooth s, plus the per-note offsets (per-pitch zone level + measured
    level corrections) as smooth steps over --off-smooth s. No contour10 shapes, floors, fills or shape corrections.
  - CC1 = that curve through the gain law, written --cc1-lead s early (the patch smooths CC1 ~0.13/0.20 s; lab9), no
    inverse spikes by default (--cc1-comp lead).
  - the vibrato depth follows the same curve.
--dyn contour gives v9 exactly.
--- v9 notes ---
Pachelbel SSO SVN take 'v9' (26 nov 2026), from build_pachelbel_v8.py. User: "Expression, déjalo a tope todo el rato
porque es el volumen... En su lugar, usaremos Dynamics. Y el vibrato debería ir más o menos junto a la dinámica. El bow
emphasis no creo que deba ser binario, pero no lo toques de momento".
Changes from v8:
  - CC11 = --expr (127) all the time; CC1 (Dynamics) plays the whole written level (phrase, note shapes, per-pitch
    offsets, corrections) inside layer A: the loudest point sits at --cc1-hi (84, top of layer A), the rest follows the
    measured gain law G1 (extrapolated below CC1 10). CC1 never crosses into layer B (85+), so no held note restarts.
  - vibrato depth (pitch bend on the senza samples) follows the dynamics: per note with --vib-gamma-note dB of depth per
    dB of the note's phrase level (the reference's slow part: 2.2, r 0.64), inside the note with --vib-gamma-in dB per
    dB of the smoothed note shape. Notes the reference does not vibrate (< --vib-min c, mostly the open D4/A4 strings)
    stay without vibrato. A short onset (--vib-onset s) and the finger-change dip are kept; the rate is v8's.
  - Bow Emph. (CC17) and velocities exactly as v8.
--- v8 notes (kept) ---
User on v7: "solo estás moviendo expresión y vibrato. Ni dynamics ni bow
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
ap.add_argument('out'); ap.add_argument('--corr', default=None); ap.add_argument('--skip-corr', default='', help='comma list of correction kinds not to load (level,shape,fill,shift,pb)'); ap.add_argument('--version', default='v10')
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
ap.add_argument('--vib-mode', choices=['pb', 'sample', 'cc21', 'cc21fit'], default='pb',
                help="cc21: the patch's own vibrato, CC21 held at --cc21 (a switch at 64/65), no pitch-bend vibrato (v11)")
ap.add_argument('--cc21', type=int, default=100)
ap.add_argument('--cc21-thr', type=float, default=10.0)
ap.add_argument('--cc21-ramp', type=float, default=0.04)
ap.add_argument('--vib-gain', type=float, default=0.74, help='measured / written vibrato depth (lab8)')
ap.add_argument('--vib-scale', type=float, default=1.0); ap.add_argument('--vib-min', type=float, default=3.0)
ap.add_argument('--vib-cap-fast', type=float, default=14.0, help='cap of the target depth on notes < 0.6 s (c)')
ap.add_argument('--vib-feat', default=PROJ + '/meas/v7/expr_v7n.json:REF', help='expressive_compare JSON:NAME with vib_c/vib_hz')
ap.add_argument('--vib-corr', default=None, help='{i: factor} per-note depth correction')
ap.add_argument('--cc1-lo', type=int, default=1); ap.add_argument('--cc1-hi', type=int, default=84)
ap.add_argument('--cc1-smooth', type=float, default=1.5, help='smoothing of the phrase curve used for velocities')
ap.add_argument('--expr', type=int, default=127, help='CC11, constant')
ap.add_argument('--dyn', choices=['ref', 'contour'], default='ref')
ap.add_argument('--dyn-mode', choices=['env', 'phrase'], default='env', help='phrase: one smooth phrase line (v13)')
ap.add_argument('--phrase-smooth', type=float, default=0.8, help='s, Hann smoothing of the phrase line')
ap.add_argument('--no-intonation', action='store_true', help='pitch bend only for the vibrato, no tuning moves')
ap.add_argument('--vib-floor', type=float, default=0.0, help='min depth of vibrating notes, x the median depth')
ap.add_argument('--vib-open', type=float, default=0.0, help='depth of the notes the reference does not vibrate, x median')
ap.add_argument('--vib-on0', type=float, default=0.4, help='vibrato share at the note change (rises to 1 in --vib-onset)')
ap.add_argument('--vib-dip', type=float, default=0.6, help='depth dip at each finger change (0.6 = to 40 %%)')
ap.add_argument('--vib-xsmooth', type=float, default=0.03, help='s, smoothing of the depth across notes')
ap.add_argument('--vib-env-smooth', type=float, default=0.0, help='s, smoothing of the onset/dip envelope')
ap.add_argument('--ref-env', default=os.path.join(ROOT, 'reference-audio/analysis/pachelbel_ref_env_0_42.json'))
ap.add_argument('--env-smooth', type=float, default=0.10, help='s, Hann smoothing of the reference envelope')
ap.add_argument('--off-smooth', type=float, default=0.12, help='s, smoothing of the per-note offset steps')
ap.add_argument('--env-scale', type=float, default=1.0, help='scale of the reference within-note shape (1 = as is)')
ap.add_argument('--layer-b', type=float, default=2.0, help='width of the layer B span (2 = the measured mean '
                'L127-L86, ~3.3 dB); 0 = v9 mapping (ceiling --cc1-ceiling in layer A)')
ap.add_argument('--dyn-scale', type=float, default=2.0, help='phrase-level range factor (targets were x0.5)')
ap.add_argument('--layer-thr', type=float, default=1.0, help='dB under the loudest phrase level still on layer B')
ap.add_argument('--layer-margin', type=float, default=2.0, help='dB a note may miss in its phrase layer before it moves')
ap.add_argument('--layer-switch', type=float, default=0.20, help='s before the next note-on for a layer change')
ap.add_argument('--cal-layers', default=PROJ + '/meas/v10/cal_layers.json', help='lab10b per-pitch levels at CC1 60/84/86/127')
ap.add_argument('--cc1-comp', choices=['none', 'lead', 'inverse'], default='lead',
                help="compensate the patch's own CC1 smoothing (lab9: one pole on the CC value, tau 0.13 s down / "
                     "0.20 s up): 'lead' writes the curve --cc1-lead s early, 'inverse' writes y + tau dy/dt")
ap.add_argument('--cc1-lead', type=float, default=0.12)
ap.add_argument('--cc1-tau-down', type=float, default=0.13); ap.add_argument('--cc1-tau-up', type=float, default=0.20)
ap.add_argument('--cc1-ceiling', type=float, default=80.0, help='CC1 of the loudest point, below 84 to leave room '
                'for the compensation to push up')
ap.add_argument('--vib-gamma-note', type=float, default=2.0, help='dB of vibrato depth per dB of note level')
ap.add_argument('--vib-gamma-in', type=float, default=1.0, help='dB of vibrato depth per dB inside the note')
ap.add_argument('--vib-ref-c', type=float, default=None, help='depth (c, measured) at the median note level; default: '
                'median of the reference notes that vibrate')
ap.add_argument('--vib-onset', type=float, default=0.18, help='s for the vibrato to settle after the change')
ap.add_argument('--vib-in-smooth', type=float, default=0.15, help='s, smoothing of the note shape that drives it')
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


def hsmooth(v, sec, dt=0.01):
    k = max(1, int(sec / dt)); h = np.hanning(2 * k + 1); h /= h.sum()
    return np.convolve(np.concatenate([np.full(k, v[0]), v, np.full(k, v[-1])]), h, mode='valid')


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
# ---- Dynamics (CC1) plays the whole written level inside layer A; CC11 constant. Gain law of CC1 in layer A
# (sso_violin_reglas R3, lab8 D), below CC1 10 extrapolated with the 10-20 slope (not measured).
G1 = {1: -69.9, 10: -64.6, 20: -58.7, 30: -53.2, 40: -48.6, 50: -44.4, 60: -42.0, 70: -40.8, 80: -39.8, 84: -39.45}
g1x = np.array(sorted(G1), float); g1y = np.array([G1[x] for x in sorted(G1)])
g1 = lambda c: np.interp(c, g1x, g1y)
g1inv = lambda d: np.interp(d, g1y, g1x)
if a.dyn == 'ref':
    # the reference's own envelope, smoothed, plus smooth per-note offsets (zone level + level corrections)
    RE = json.load(open(a.ref_env))
    rr = np.array([np.nan if v is None else v for v in RE['db']]); tr = RE['t0'] + np.arange(len(rr)) * RE['dt']
    ok = np.isfinite(rr)
    renv = np.interp(ts, tr[ok], rr[ok])
    kr = max(1, int(a.env_smooth / G)); hr_ = np.hanning(2 * kr + 1); hr_ /= hr_.sum()
    renv = np.convolve(np.concatenate([np.full(kr, renv[0]), renv, np.full(kr, renv[-1])]), hr_, mode='valid')
    # The raw per-note levels of the mix are not the violin (accompaniment, pitch-dependent masks; the user heard
    # 30.3-34.1 s far too soft with v4): the note levels come from the curated targets (level_db), the shape inside
    # each note from the envelope. curve = envelope - smooth(note median of the envelope) + smooth(target level).
    nidx = np.clip(np.searchsorted(tk, ts, side='right') - 1, 0, N - 1)
    rmed = np.array([float(np.median(renv[(ts >= tk[k] + 0.1) & (ts <= tk[k] + max(0.15, D[k] - 0.03))]))
                     for k in range(N)])
    ko = max(1, int(a.off_smooth / G)); ho = np.hanning(2 * ko + 1); ho /= ho.sum()
    sstep = lambda vk: np.convolve(np.concatenate([np.full(ko, vk[nidx][0]), vk[nidx], np.full(ko, vk[nidx][-1])]),
                                   ho, mode='valid')
    shape_in = a.env_scale * (renv - sstep(rmed))     # within-note shape of the reference (joins included)
    if a.dyn_mode == 'phrase':                        # v13 (user: «estabiliza mucho más el control de Dynamics… da la
        shape_in = np.zeros_like(renv)                # sensación de que vibra»): no within-note shape, no join dips
    target = sstep(Wt) + shape_in                     # what should sound
    if a.dyn_mode == 'phrase':
        target = hsmooth(target, a.phrase_smooth)
    lev = sstep(Wt + Wp + Wc) + shape_in              # + per-pitch zone offsets and measured level corrections
ph = np.interp(ts, tk + D / 2, Wt)                  # per-note phrase level at note centres (dB), for velocities
ks = max(1, int(a.cc1_smooth / G))
ker = np.hanning(2 * ks + 1); ker /= ker.sum()
pad = np.concatenate([np.full(ks, ph[0]), ph, np.full(ks, ph[-1])])
ph = np.convolve(pad, ker, mode='valid')
music = ts >= plan[0]['on']
top = float(lev[music].max())
y_want = g1inv(g1(a.cc1_ceiling) + (lev - top))     # CC1 value that should be in effect (after the patch smoothing)


def cc1_smooth(c):                                   # lab9 model of the patch: one pole on the CC value
    y = np.empty_like(c); y[0] = c[0]
    for i in range(1, len(c)):
        tau = a.cc1_tau_down if c[i] < y[i - 1] else a.cc1_tau_up
        y[i] = y[i - 1] + (1 - math.exp(-G / tau)) * (c[i] - y[i - 1])
    return y


layers = None
if a.dyn == 'ref' and a.layer_b > 0:
    # Dynamics as intensity (user: «las partes más fuertes de la referencia corresponderán a la dinámica más fuerte que
    # nos permita el plugin»): I = the reference curve in dB from its loudest NOTE (0 = loudest note, peaks above clip).
    # Per note one layer: B (CC1 86-127) when the note sits in the top span of B, else A (1-84); the layer changes only
    # between notes, --layer-switch s before the next note-on (lab10: clean new note, no restart, no deeper join).
    # Zone compensation per pitch and layer from lab10b (senza, CC11 127), applied at --gain (partial, as v8).
    CAL = json.load(open(a.cal_layers))['levels']
    Lc = {int(q): {int(c): v for c, v in d.items()} for q, d in CAL.items()}
    PP = sorted({S[k]['pitch'] for k in range(N)})
    mA = float(np.mean([Lc[q][84] for q in PP])); mB = float(np.mean([Lc[q][127] for q in PP]))
    ZA = np.array([Lc[S[k]['pitch']][84] - mA for k in range(N)]); ZB = np.array([Lc[S[k]['pitch']][127] - mB for k in range(N)])
    spanB = float(np.mean([Lc[q][127] - Lc[q][86] for q in PP])) * a.layer_b / 2.0
    LA = {1: -30.45, 10: -25.15, 20: -19.25, 30: -13.75, 40: -9.15, 50: -4.95, 60: -2.55, 70: -1.35, 80: -0.35, 84: 0.0}
    LBr = {86: 0.0, 90: 0.4, 100: 1.9, 110: 2.3, 120: 3.0, 127: 3.4}            # lab10 D5, shape of layer B
    ax = np.array(sorted(LA), float); ay = np.array([LA[c] for c in sorted(LA)]) - spanB   # A top (84) at -spanB
    bx = np.array(sorted(LBr), float); by = -spanB + spanB * np.array([LBr[c] for c in sorted(LBr)]) / 3.4
    # phrase part x --dyn-scale (the targets were compressed x0.5 around the mean; 2 = the reference's own range)
    Imus = a.dyn_scale * (sstep(Wt) - float(np.max(Wt))) + shape_in + sstep(Wc)
    if a.cc1_comp == 'lead':
        Imus = np.interp(ts + a.cc1_lead, ts, Imus)
    sw = np.array([p['on'] for p in plan]) - a.layer_switch
    seg = np.clip(np.searchsorted(sw, ts, side='right') - 1, 0, N - 1)
    RA = Imus - a.gain * ZA[seg]; RB = Imus - a.gain * ZB[seg]
    if a.dyn_mode == 'phrase':                       # one smooth phrase line: the per-note steps (zone offsets,
        RA = hsmooth(RA, a.phrase_smooth); RB = hsmooth(RB, a.phrase_smooth)   # corrections) become slopes
    # layer by PHRASE (the 1.5 s smoothed phrase level, as the velocities), not per note: per-note choices alternated
    # A/B note by note (timbre jumps). B = phrases within --layer-thr dB of the loudest.
    layers = []
    for k in range(N):
        m = (ts >= tk[k]) & (ts < tk[k] + D[k])
        phk = float(np.median(ph[m])) - float(np.max(ph[music & (ts < tk[-1] + D[-1])]))
        lay = 'B' if phk >= -a.layer_thr else 'A'
        # exception: a note whose level its phrase layer cannot reach by > --layer-margin dB goes to the other layer
        # (the hot C#5 zone sits +5.5 dB over the mean even at CC1 86; A5 is -7.9 dB even at CC1 84)
        mb = (seg == k) & (ts >= tk[k] + 0.1) & (ts <= tk[k] + max(0.15, D[k] - 0.05))
        if mb.any():
            rb, ra = float(np.median(RB[mb])), float(np.median(RA[mb]))
            if lay == 'B' and rb < -spanB - a.layer_margin:
                lay = 'A'
            elif lay == 'A' and ra > -spanB + a.layer_margin:
                lay = 'B'
        layers.append(lay)
        plan[k]['layer'] = layers[k]; plan[k]['phrase_db'] = round(phk, 2)
    isB = np.array([layers[k] == 'B' for k in seg])
    cA = np.interp(RA, ay, ax); cB = np.interp(RB, by, bx)          # np.interp clips at the ends of each layer
    cc1_f = np.where(isB, np.clip(cB, 86, 127), np.clip(cA, a.cc1_lo, 84))
    cc1_c = np.round(cc1_f)
    sim_db = np.where(isB, np.interp(cc1_smooth(cc1_c), bx, by) + a.gain * ZB[seg],
                      np.interp(cc1_smooth(cc1_c), ax, ay) + a.gain * ZA[seg])
    want_db = Imus
    cc1_sim = {'rms_db': round(float(np.sqrt(np.mean((sim_db - want_db)[music & (ts < tk[-1] + D[-1])] ** 2))), 2),
               'clipped_pct': round(float(np.mean(((RB > 0) & isB)[music])) * 100, 1), 'spanB': round(spanB, 2)}
else:
    if a.cc1_comp == 'lead':
        cc1_f = np.interp(ts + a.cc1_lead, ts, y_want)
    elif a.cc1_comp == 'inverse':
        dy = np.gradient(y_want, G)
        cc1_f = y_want + np.where(dy < 0, a.cc1_tau_down, a.cc1_tau_up) * dy
    else:
        cc1_f = y_want
    cc1_c = np.round(np.clip(cc1_f, a.cc1_lo, a.cc1_hi))
    sim_db = g1(cc1_smooth(cc1_c)) - g1(a.cc1_ceiling); want_db = lev - top
    cc1_sim = {'rms_db': round(float(np.sqrt(np.mean((sim_db - want_db)[music & (ts < tk[-1] + D[-1])] ** 2))), 2),
               'clipped_pct': round(float(np.mean(((cc1_f < a.cc1_lo) | (cc1_f > a.cc1_hi))[music])) * 100, 1)}
lev11 = lev                                          # what is written (dB, top = 0 after - top)
cc11 = np.full_like(ts, a.expr)

t_start = 1.5  # after the warm-up, which CC1 0 keeps silent (CC11 stays at --expr from the start)
cc = [{'beat': 0.0, 'cc': 1, 'value': 0}, {'beat': 0.0, 'cc': 11, 'value': a.expr}, {'beat': 0.0, 'cc': 21, 'value': a.cc21 if a.vib_mode == 'cc21' else 30},  # cc[2], cc21fit sets it
      {'beat': 0.0, 'cc': a.be_cc, 'value': 0}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
last1 = None
for tt, v1 in zip(ts, cc1_c):
    if tt < t_start:
        continue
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

if a.vib_mode == 'cc21fit':
    # The patch's own vibrato fitted note by note to the reference (user, 26 nov: «el vibrato encájalo, no lo dejes
    # fijo»). In SSO Solo Violin Performance CC21 is a switch at 64/65 (lab8 nulls; the Feb 2024 manual describes a
    # crossfade for the section patches, it does not cover the 2025 solo strings). State per note: vib when the
    # reference vibrates it by >= --cc21-thr c (the vib samples measure 19-26 c, senza 1-5 c), else senza. The value
    # inside each state follows the reference's depth (only the side of 64 is heard). Changes 3 ms before the note-on
    # (as v7's legato switches), never inside a note; ramps of --cc21-ramp s.
    fvf, nvf = a.vib_feat.rsplit(':', 1)
    VFc = {o['i']: o for o in json.load(open(fvf))['res'][nvf]}
    refc = np.array([float(VFc.get(k, {}).get('vib_c') or 0.0) for k in range(N)])
    on = refc >= a.cc21_thr
    val = np.where(on, 65 + 62 * np.clip((refc - a.cc21_thr) / (30.0 - a.cc21_thr), 0, 1),
                   np.round(60 * np.clip(refc / a.cc21_thr, 0, 1)))
    val = np.round(val).astype(int)
    cc[2]['value'] = int(val[0])
    for k in range(1, N):
        if val[k] == val[k - 1]:
            continue
        te = plan[k]['on'] - 0.003
        for j in range(4):                    # short ramp ending at te, so the side of 64 is right at the note-on
            f = (j + 1) / 4
            cc.append({'beat': round(te - a.cc21_ramp * (1 - f), 4), 'cc': 21,
                       'value': int(round(val[k - 1] + (val[k] - val[k - 1]) * f))})
    for k in range(N):
        plan[k]['cc21'] = int(val[k]); plan[k]['vib_state'] = 'vib' if on[k] else 'senza'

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
    ton[k] = float(np.clip(tgt - (base_pitch.get(k) or 0.0) + pbcorr.get(k, 0.0), -a.pb_max, a.pb_max)) if (a.pb and not a.no_intonation) else 0.0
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
    vibr = np.zeros(N, bool); rate = np.zeros(N)
    for k in range(N):
        vibr[k] = (VF.get(k, {}).get('vib_c') or 0.0) >= a.vib_min      # the reference vibrates it (not an open string)
        rate[k] = float(np.clip(VF.get(k, {}).get('vib_hz') or 6.0, 5.2, 7.0))
    # the dynamics that drive the depth: the sounding target (phrase level + note shapes, no per-pitch zone offsets),
    # smoothed so that the vibrato follows the swell of the note and not every 10 ms wiggle
    Lt = np.interp(tp, ts, target)
    ksm = max(1, int(a.vib_in_smooth / 0.01)); hk = np.hanning(2 * ksm + 1); hk /= hk.sum()
    Ls = np.convolve(np.concatenate([np.full(ksm, Lt[0]), Lt, np.full(ksm, Lt[-1])]), hk, mode='valid')
    Wn = np.array([float(np.median(target[(ts >= tk[k] + 0.1) & (ts <= tk[k] + max(0.15, D[k] - 0.05))]))
                   for k in range(N)])                 # per-note level of the curve that drives the dynamics
    Lref = float(np.median(Wn[vibr]))
    Dref = a.vib_ref_c or float(np.median([VF[k]['vib_c'] for k in range(N) if vibr[k] and k in VF]))
    fac_db = a.vib_gamma_note * (Wn[snd] - Lref) + a.vib_gamma_in * (Ls - Wn[snd])
    dep_c = Dref * a.vib_scale * np.clip(10 ** (fac_db / 20), 0.3, 2.5)          # measured cents wanted
    dep_c = np.where(D[snd] < 0.6, np.minimum(dep_c, a.vib_cap_fast), dep_c)
    # floor (user, v12: «no reduzcas el vibrato hasta la nada del todo en casi ningún caso»): vibrating notes keep at
    # least --vib-floor of the median depth, the ones the reference leaves still (open strings) --vib-open of it
    base_c = Dref * a.vib_scale
    dep_c = np.where(vibr[snd], np.maximum(dep_c, a.vib_floor * base_c), a.vib_open * base_c)
    sm = lambda x: x * x * (3 - 2 * x)
    env = a.vib_on0 + (1 - a.vib_on0) * sm(np.clip((tp - tk[snd]) / a.vib_onset, 0, 1))   # settles after the change
    for k in range(1, N):                     # finger change: dip to 40 % over [t_k - 0.07, t_k + 0.09]
        w = (tp >= tk[k] - 0.07) & (tp < tk[k] + 0.09)
        env[w] *= 1 - a.vib_dip * 0.5 * (1 - np.cos(2 * np.pi * (tp[w] - (tk[k] - 0.07)) / 0.16))
    hn = np.hanning(61); hn /= hn.sum()
    noise = np.convolve(RNG.normal(0, 1, len(tp)), hn, mode='same'); noise /= max(1e-9, noise.std())
    Adep = hsmooth(dep_c / a.vib_gain, a.vib_xsmooth) * hsmooth(env, a.vib_env_smooth) * (1 + 0.10 * noise)
    for k in range(N):
        m = snd == k
        plan[k]['vib9'] = {'vibrates': bool(vibr[k]), 'ref_c': (VF.get(k, {}).get('vib_c')),
                           'want_c': round(float(np.median(dep_c[m])), 1) if m.any() else 0.0, 'hz': round(rate[k], 2)}
    vib_info = {'Dref_c': round(Dref, 2), 'Lref_db': round(Lref, 2), 'gamma_note': a.vib_gamma_note,
                'gamma_in': a.vib_gamma_in, 'no_vib': [k for k in range(N) if not vibr[k]]}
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
summ = {'cc1': [int(cc1_c[ts >= plan[0]['on']].min()), int(cc1_c.max())], 'vib_mode': a.vib_mode, 'be_notes': sorted(BE), 'vel': [p['vel'] for p in plan], 'cc11': a.expr, 'top_db': round(top, 2),
        'vib': vib_info if a.vib_mode == 'pb' else None, 'vib_states': ''.join('V' if p.get('vib_state') == 'vib' else '-' for p in plan), 'cc1_comp': a.cc1_comp, 'cc1_sim': cc1_sim, 'layers': ''.join(layers) if layers else None,
        'late_vib': sorted(k for k in LATE if plan[k]['vib'] == 'vib'), 'late_at': a.late_at, 'late_at_map': LAT,
        'pb_c': [p['pb_c'] for p in plan], 'floor': [a.floor, a.floor_pre, a.floor_post, a.floor_ref, a.floor_slope], 'fill_win': [a.fill_pre, a.fill_post],
        'corr': a.corr, 'fill': {k: v for k, v in fillc.items() if v > 0}, 'shift7': {k: v for k, v in scorr.items() if v}}
curves = {'t0': 0.0, 'dt': G, 'lev_pre': [round(float(v), 3) for v in lev_pre], 'base': [round(float(v), 3) for v in base],
          'target': [round(float(v), 3) for v in target], 'written': [round(float(v - top), 3) for v in lev11], 'cc1': [int(v) for v in cc1_c]}
summ['env'] = a.env
json.dump({'version': a.version, 'item': item, 'plan': plan, 'summary': summ, 'curves': curves}, open(a.out, 'w'))
json.dump({'midi': [item]}, open(os.path.splitext(a.out)[0] + '_take.json', 'w'))
print(json.dumps(summ))
