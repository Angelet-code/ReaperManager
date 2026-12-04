"""MIDI performance for an SSO Performance soloist from measured reference features (v2, rules of 25 nov 2026).

usage: perform_sso.py FEATURES.json MODELS.json MODEL OUT.json [--offset S] [--track NAME] [--layer A|B]
       [--fill-db X] [--shape-gain G] [--level-db D] [--rebow-dip-db X] [--legato-s S] [--vib-force zone]
       [--mic close] [--fast-range A:B] [--fast-vib zone] [--kind-override i=kind,...]
Fast passages and mic timing: reference-audio/analysis/sso_pasajes_rapidos.md (model keys "mic_timing", "fast").

Instrument-agnostic: everything instrument-specific comes from MODELS.json[MODEL] (see instruments_sso_v2.json).
Leaves perform.py untouched (old takes stay reproducible). Differences from perform.py:
- CC points are written at SOUNDING time (reference time + offset); only note-ons are anticipated.
- One uniform anticipation for every legato note (slur/rebow) so legato-to-legato inter-onset intervals are kept.
  Attacks and same-pitch repeats get their own short anticipation.
- A new attack after a different pitch always gets a written gap >= attack_min_gap (a shorter gap is read as legato).
- CC1 = slow phrase dynamic inside ONE layer (pure gain there); no per-note correction loop. The layer is global
  (--layer) or changed deliberately between passages by the caller.
- CC21 = one switch zone per note, written just before the note-on (legato) or in the gap (attack). Never swept,
  never changed while a note sounds.
- CC11 = smooth, shallow note shape (residual of the reference level over its phrase curve, 0.2 s smoothing, gain
  0.6, clipped, slope-limited). Reference transition dips are NOT copied (the legato sample has its own); optional
  +fill at slurs; small dip at bow changes with steps <= max_cc_step. After a phrase end the value holds through
  the rest and rises just before the next note.
- Velocity chosen by attack type / transition type (model zones).
OUT.json: {"track", "item": {bar, bars, name, cc_shape: "square", notes, cc}, "plan": [...], "summary": {...}}.
"""
import json, math, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('features'); ap.add_argument('models'); ap.add_argument('model'); ap.add_argument('out')
ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--track', default=None)
ap.add_argument('--layer', default=None)
ap.add_argument('--fill-db', type=float, default=None)
ap.add_argument('--shape-gain', type=float, default=None)
ap.add_argument('--level-db', type=float, default=0.0, help='global level offset applied to the CC1 target (clamped to the layer)')
ap.add_argument('--rebow-dip-db', type=float, default=None)
ap.add_argument('--legato-s', type=float, default=None)
ap.add_argument('--vib-force', default=None, help='force one vibrato zone name for every note')
ap.add_argument('--corr', default=None, help='per-note level corrections {"note_db": {i: dB}} (compare.py --corr-out), applied on CC11 only')
ap.add_argument('--corr-max-db', type=float, default=3.0, help='clip of each per-note correction (dB)')
ap.add_argument('--expr-base', type=int, default=None)
ap.add_argument('--mic', default=None, help='mic position the timing was measured for (model "mic_timing" key, e.g. close); '
                'default = the model base timing (Tree, the patch default)')
ap.add_argument('--fast-range', default=None, help='A:B reference seconds of a fast passage (eighths and faster): notes whose '
                'reference onset is in [A, B) follow the model "fast" rules (sso_pasajes_rapidos.md)')
ap.add_argument('--kind-override', default=None, help='"i=kind,..." force the transition kind of notes found defective in '
                'a render (e.g. a legato sample that arrives 150+ ms late: 46=rebow plays it with the bowed set)')
ap.add_argument('--fast-vib', default=None, help='vibrato zone held through the fast passage (no per-note CC21 flips); '
                'default = the model fast.vib for this mic')
a = ap.parse_args()

F = json.load(open(a.features))
M = json.load(open(a.models))[a.model]
TM = dict(M['timing']); VEL = M['velocity']; SH = dict(M['shape']); TRN = dict(M['transition']); PH = dict(M['phrase']); EX = dict(M['expr'])
MIC = a.mic or 'tree'
LAYERS = M['layers']
if a.mic:
    TM.update(M['mic_timing'][a.mic])
    # optional per-mic models (trumpet, sso_trompeta_reglas.md): CC1 layer tables and transition fills differ by mic
    if a.mic in M.get('mic_layers', {}):
        LAYERS = M['mic_layers'][a.mic]
    TRN.update(M.get('mic_transition', {}).get(a.mic, {}))
    EX.update(M.get('mic_expr', {}).get(a.mic, {}))
    PH.update(M.get('mic_phrase', {}).get(a.mic, {}))
if a.vib_force is None and M.get('vib', {}).get('hold'):
    a.vib_force = M['vib']['hold']  # model holds one vibrato zone for the whole piece (trumpet: CC21 changes timbre)
FAST = None
if a.fast_range:
    FAST = dict(M['fast'][MIC])
    FAST['range'] = [float(v) for v in a.fast_range.split(':')]
    if a.fast_vib:
        FAST['vib'] = a.fast_vib
if a.expr_base is not None:
    EX['base'] = a.expr_base
CORR = {int(k): float(v) for k, v in json.load(open(a.corr)).get('note_db', {}).items()} if a.corr else {}
if a.shape_gain is not None:
    SH['gain'] = a.shape_gain
if a.fill_db is not None:
    TRN['fill_db'] = a.fill_db
if a.rebow_dip_db is not None:
    TRN['rebow_dip_db'] = a.rebow_dip_db
LEG_S = a.legato_s if a.legato_s is not None else TM['legato_s']
CC_DYN, CC_EXPR, CC_VIB = M['cc']['dyn'], M['cc'].get('expr'), M['cc'].get('vib')
notes = F['notes']; fr = F['frames']; HOP = F['hop']
ft = np.array(fr['t']); fdb = np.array(fr['db'])
OFF = a.offset


def tab(table, x, inverse=False):
    xs = np.array([p[0] for p in table], float); ys = np.array([p[1] for p in table], float)
    if inverse:
        o = np.argsort(ys)
        return float(np.interp(x, ys[o], xs[o]))
    return float(np.interp(x, xs, ys))


# ---------------------------------------------------------------- note plan
plan = []
for k, n in enumerate(notes):
    prev = notes[k - 1] if k else None
    tr = n.get('trans') or {}
    gap = tr.get('gap')
    if gap is None and prev is not None:
        gap = n['t'] - (prev['t'] + prev['dur'])
    kind = 'attack'
    if prev is not None and gap is not None and gap < TM['connect_gap']:
        if n['pitch'] == prev['pitch']:
            kind = 'repeat'
        elif ('slur' in n and not n['slur']) or tr.get('dip_db', 0) <= TM['rebow_dip_db']:
            kind = 'rebow'
        elif 'slur_max_iv' in VEL and abs(n['pitch'] - prev['pitch']) > VEL['slur_max_iv']:
            kind = 'rebow'  # trumpet: a wide slur is a slow portamento in the slurred set; the tongued set stays clean
        else:
            kind = 'slur'
    if kind == 'attack':
        r = VEL['attack_rules']; att = n.get('attack_s')
        att = 0.2 if att is None else att
        if att >= r['soft_if_attack_s_ge'] and (n.get('entry_db') or 0) <= r.get('soft_if_entry_db_le', 0):
            vk = 'soft'
        elif att >= r['normal_if_attack_s_ge']:
            vk = 'normal'
        elif att < r['accent_if_attack_s_lt'] and (n.get('entry_db') or -99) > r['accent_if_entry_db_gt']:
            vk = 'accent'
        else:
            vk = 'firm'
        vel = VEL['attack'][vk]
        shift = tab(TM['attack_s'], vel)
    elif kind == 'repeat':
        vel = VEL['repeat']; shift = TM['repeat_s']
    else:
        vel = VEL[kind]; shift = TM['rebow_s'] if (kind == 'rebow' and 'rebow_s' in TM) else LEG_S
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': kind, 'vel': int(vel), 'ref_t': n['t'], 'ref_end': n['t'] + n['dur'],
                 'shift': round(shift, 4), 'on': n['t'] - shift + OFF})

if a.kind_override:
    for item_ in a.kind_override.split(','):
        ki, kk = item_.split('=')
        p = plan[int(ki)]
        p['kind'] = kk; p['override'] = True
        if kk in ('slur', 'rebow'):
            p['vel'] = int(VEL[kk]); p['shift'] = TM['rebow_s'] if (kk == 'rebow' and 'rebow_s' in TM) else LEG_S
        elif kk == 'attack':
            p['vel'] = int(VEL['attack']['normal']); p['shift'] = round(tab(TM['attack_s'], p['vel']), 4)
        p['on'] = p['ref_t'] - p['shift'] + OFF

# fast passages (micro-tests of 25 nov 2026, reference-audio/analysis/sso_pasajes_rapidos.md): big leaps become new
# attacks (a legato leap is a 200+ ms slide), bow changes use the bowed/accent legato set (velocity >= 85: earlier
# pitch, bow 'consonant'), slurs keep velocity 60; each kind gets the anticipation measured for this mic.
if FAST:
    fa0, fa1 = FAST['range']
    for k, p in enumerate(plan):
        p['fast'] = fa0 <= p['ref_t'] < fa1
        if not p['fast'] or k == 0:
            continue
        iv = abs(p['pitch'] - plan[k - 1]['pitch'])
        if p['kind'] in ('slur', 'rebow') and iv >= FAST['leap_st']:
            p['kind'] = 'attack'; p['leap'] = True
            p['vel'] = int(FAST['leap_vel']); p['shift'] = round(tab(TM['attack_s'], p['vel']), 4)
        elif p['kind'] == 'rebow':
            p['vel'] = int(FAST['rebow_vel']); p['shift'] = FAST['rebow_s']
        elif p['kind'] == 'slur':
            p['vel'] = int(VEL['slur']); p['shift'] = FAST['legato_s']
        p['on'] = p['ref_t'] - p['shift'] + OFF

# passages: an attack opens one, connected notes continue it
pid = -1
for p in plan:
    if p['kind'] == 'attack':
        pid += 1
    p['passage'] = max(pid, 0)

# note-offs
for k, p in enumerate(plan):
    nxt = plan[k + 1] if k + 1 < len(plan) else None
    ref_end = p['ref_end'] + OFF
    if nxt is None:
        off = ref_end
    elif nxt['kind'] in ('slur', 'rebow'):
        off = nxt['on'] + TM['overlap']
    elif nxt['kind'] == 'repeat':
        off = nxt['on'] - TM['repeat_gap']
    else:  # next is a new attack: keep a gap that cannot be read as legato
        gmin = FAST['leap_gap'] if (FAST and nxt.get('leap')) else TM['attack_min_gap']
        off = min(ref_end, nxt['on'] - gmin)
    p['off'] = max(p['on'] + 0.05, off)

# ---------------------------------------------------------------- vibrato zones (switch, per note)
zones = sorted(M['vib']['zones'], key=lambda z: z['min_ref_cents']) if CC_VIB is not None else []
zname = {z['name']: z for z in zones}
if zones:
    hyst = M['vib'].get('hysteresis_cents', 0.0)
    cur = M['vib']['default']
    for k, (p, n) in enumerate(zip(plan, notes)):
        e = n.get('vib_ext')
        if a.vib_force:
            cur = a.vib_force
        elif e is not None and (n['dur'] >= 0.3):
            cand = [z['name'] for z in zones if e >= z['min_ref_cents']][-1]
            if cand != cur:
                # hysteresis: only switch when clearly past the boundary of the candidate/current zone
                bound = max(zname[cand]['min_ref_cents'], zname[cur]['min_ref_cents'])
                if abs(e - bound) >= hyst or p['kind'] == 'attack':
                    cur = cand
        elif p['kind'] == 'attack' and e is None:
            cur = cur  # short isolated note: keep
        p['vib'] = cur
    # remove isolated short flips (A B A with B shorter than min_note_s_for_flip)
    mn = M['vib'].get('min_note_s_for_flip', 0.0)
    for k in range(1, len(plan) - 1):
        if plan[k - 1]['vib'] == plan[k + 1]['vib'] != plan[k]['vib'] and notes[k]['dur'] < mn:
            plan[k]['vib'] = plan[k - 1]['vib']
    # fast passage: one vibrato zone held through it (CC21 picks the transition set: per-note flips make the
    # legato latency jump by 60-90 ms on the Tree mic)
    if FAST and FAST.get('vib'):
        for p in plan:
            if p.get('fast'):
                p['vib'] = FAST['vib']

# ---------------------------------------------------------------- grids
t_start = plan[0]['on'] - 0.6
t_end = max(p['off'] for p in plan) + 0.6
ccs = []


def ref_at(tt):  # sounding time -> reference time
    return tt - OFF


# phrase curve on the reference frames (voiced frames bridged over rests)
inside = np.zeros(len(ft), bool)
for k, n in enumerate(notes):
    inside |= (ft >= n['t']) & (ft < n['t'] + n['dur'])
idx = np.where(inside)[0]
lv = np.interp(np.arange(len(ft)), idx, fdb[idx])
P = uniform_filter1d(lv, max(3, int(PH['smooth_s'] / HOP)), mode='nearest')
Pmax = float(np.percentile(P[inside], 98))

# ---- CC1: phrase dynamic inside one layer
layer_name = a.layer or M.get('layer_default', 'A')
LY = LAYERS[layer_name]
top_db = tab(LY['cc'], LY['top'])
g1 = np.arange(t_start, t_end, PH['step_s'])
target = top_db + (np.interp(ref_at(g1), ft, P) - Pmax) * PH['dyn_gain'] + a.level_db
CC1_MODE = PH.get('cc1_mode', 'gain')
if CC1_MODE == 'intensity':
    # trumpet (sso_trompeta_reglas.md): inside a layer CC1 is mostly colour (Tree: +2 dB, +8..14 dB brightness over
    # 30-80), so CC1 follows the phrase intensity linearly (span_db of phrase level = the whole layer) and CC11
    # carries the level that CC1 does not give (phrase_expr_db below).
    frac = np.clip(1 + (target - top_db) / PH['span_db'], 0, 1)
    cc1 = LY['floor'] + (LY['top'] - LY['floor']) * frac
else:
    cc1 = np.array([tab(LY['cc'], v, inverse=True) for v in target])
cc1 = np.clip(cc1, LY['floor'], LY['top'])
# rate limit
rmax = PH['rate_cc_per_s'] * PH['step_s']
for j in range(1, len(cc1)):
    cc1[j] = np.clip(cc1[j], cc1[j - 1] - rmax, cc1[j - 1] + rmax)
phrase_expr_db = None
if CC1_MODE == 'intensity':
    cc1r = np.round(cc1)
    phrase_expr_db = target - np.array([tab(LY['cc'], v) for v in cc1r])  # level still missing after CC1 (<= 0 dB)
last = None
for tt, v in zip(g1, cc1):
    v = int(round(v))
    if last is None or v != last:
        ccs.append({'beat': round(max(0.0, tt), 4), 'cc': CC_DYN, 'value': v}); last = v

# ---- CC11: smooth shallow note shape
if CC_EXPR is not None:
    S = fdb - P  # residual over the phrase curve (reference frames)
    S = S.copy()
    for k, (p, n) in enumerate(zip(plan, notes)):
        t0 = n['t']
        if p['kind'] in ('slur', 'rebow', 'repeat'):
            w = (ft >= t0 - SH['bridge_before_s']) & (ft <= t0 + SH['bridge_after_s'])
            if w.any():
                j0 = max(0, np.where(w)[0][0] - 1); j1 = min(len(ft) - 1, np.where(w)[0][-1] + 1)
                S[w] = np.interp(ft[w], [ft[j0], ft[j1]], [S[j0], S[j1]])
        else:
            w = (ft >= t0 - 0.05) & (ft <= t0 + SH['attack_freeze_s'])
            if w.any():
                j1 = min(len(ft) - 1, np.where(w)[0][-1] + 1)
                S[w] = S[j1]
    # rests: hold the end value of the previous note (filled below on the CC grid)
    Ss = uniform_filter1d(S, max(3, int(SH['smooth_s'] / HOP)), mode='nearest')
    Ss = uniform_filter1d(Ss, max(3, int(0.5 * SH['smooth_s'] / HOP)), mode='nearest')
    g2 = np.arange(t_start, t_end, SH['step_s'])
    rg = ref_at(g2)
    base_db = 20 * math.log10(EX['base'] / 127)
    shape = SH['gain'] * np.interp(rg, ft, Ss)
    # centre the shape on each passage (the residual is relative to a moving average)
    shape = np.clip(shape, SH['min_db'], SH['max_db'])
    add = np.zeros_like(g2)
    for k, (p, n) in enumerate(zip(plan, notes)):
        tk = n['t']  # sounding change (reference time)
        rdip = FAST['rebow_dip_db'] if (FAST and p.get('fast')) else TRN['rebow_dip_db']
        if p['kind'] == 'rebow' and rdip != 0:
            hw = TRN['rebow_dip_half_s']
            w = np.abs(rg - tk) < hw
            add[w] += rdip * 0.5 * (1 + np.cos(np.pi * (rg[w] - tk) / hw))
        if p['kind'] == 'slur' and TRN['fill_db'] != 0:
            L = TRN['fill_s']
            w = (rg >= tk) & (rg <= tk + L)
            add[w] += TRN['fill_db'] * np.sin(np.pi * (rg[w] - tk) / L)
    # bounded per-note level correction (CC11 only: cannot cross CC1 layers). Piecewise per sounding note window,
    # 0.12 s raised-cosine ramps centred on each sounding change, then the same slope limit as everything else.
    corr_db = np.zeros_like(g2)
    REG = EX.get('register_db_per_st', 0.0)  # optional compensation of the patch's own register slope
    PEQ = EX.get('pitch_db', {})  # trumpet: per-pitch sample level evened out (measured, same offset every time)
    if CORR or REG or PEQ:
        cm = a.corr_max_db
        vals = [float(np.clip(CORR.get(k, 0.0), -cm, cm)) - REG * (notes[k]['pitch'] - EX.get('register_ref_pitch', 70))
                + float(PEQ.get(str(notes[k]['pitch']), 0.0)) for k in range(len(notes))]
        bounds = [n['t'] for n in notes]
        for k in range(len(notes)):
            t0b = bounds[k]; t1b = bounds[k + 1] if k + 1 < len(notes) else notes[k]['t'] + notes[k]['dur'] + 0.3
            corr_db[(rg >= t0b) & (rg < t1b)] = vals[k]
        corr_db[rg < bounds[0]] = vals[0]
        corr_db[rg >= bounds[-1] + notes[-1]['dur'] + 0.3] = vals[-1]
        kr = max(1, int(round(0.12 / SH['step_s'])))
        corr_db = np.convolve(np.pad(corr_db, kr, mode='edge'), np.hanning(2 * kr + 1) / np.hanning(2 * kr + 1).sum(), mode='same')[kr:-kr]
    val_db = base_db + shape + add + corr_db
    if phrase_expr_db is not None:
        val_db = val_db + np.interp(g2, g1, phrase_expr_db)
    # phrase ends: hold through the rest, rise rest_ramp_s before the next attack sounds
    sounding = np.zeros_like(g2, bool)
    for p in plan:
        sounding |= (rg >= p['ref_t'] - 0.05) & (rg < p['ref_end'] + 0.02)
    for k, p in enumerate(plan):
        if p['kind'] != 'attack' or k == 0:
            continue
        prev_end = plan[k - 1]['ref_end']
        start_ramp = p['on'] - OFF - SH['rest_ramp_s']
        w_hold = (rg >= prev_end) & (rg < start_ramp) & ~sounding
        if not w_hold.any():
            continue
        j_end = np.searchsorted(rg, prev_end)
        hold = val_db[max(0, j_end - 1)]
        val_db[w_hold] = hold
        target_v = val_db[min(len(rg) - 1, np.searchsorted(rg, p['ref_t']))]
        w_r = (rg >= start_ramp) & (rg < p['on'] - OFF)
        if w_r.any():
            val_db[w_r] = np.linspace(hold, target_v, w_r.sum())
    # slope limit (dB per grid step), then convert to CC with a max step at rebow dips
    sl = SH['slope_db_per_step']
    for j in range(1, len(val_db)):
        val_db[j] = np.clip(val_db[j], val_db[j - 1] - sl, val_db[j - 1] + sl)
    cc11 = np.clip(127 * 10 ** (val_db / 20), EX['min'], EX['max'])
    mx = TRN['max_cc_step']
    for j in range(1, len(cc11)):
        cc11[j] = np.clip(cc11[j], cc11[j - 1] - mx, cc11[j - 1] + mx)
    last = None
    for tt, v in zip(g2, cc11):
        v = int(round(v))
        if last is None or v != last:
            ccs.append({'beat': round(max(0.0, tt), 4), 'cc': CC_EXPR, 'value': v}); last = v

# ---- CC21: switch per note
n_vib_changes = 0
if zones:
    first = plan[0]
    ccs.append({'beat': round(max(0.0, first['on'] - 0.5), 4), 'cc': CC_VIB, 'value': zname[first['vib']]['value']})
    for k in range(1, len(plan)):
        p, q = plan[k], plan[k - 1]
        if p['vib'] == q['vib']:
            continue
        if p['kind'] == 'attack':
            tc = max(q['off'] + 0.01, p['on'] - M['vib']['attack_lead_s'])
        elif p['kind'] == 'repeat':
            tc = max(q['off'] + 0.005, p['on'] - 0.01)
        else:
            tc = p['on'] - M['vib']['legato_lead_s']
        ccs.append({'beat': round(max(0.0, tc), 4), 'cc': CC_VIB, 'value': zname[p['vib']]['value']})
        n_vib_changes += 1

ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
ccs.sort(key=lambda c: (c['beat'], c['cc']))
item_notes = [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]
end = max(n['beat'] + n['len'] for n in item_notes) + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': a.track or a.model, 'cc_shape': 'square', 'notes': item_notes, 'cc': ccs}

# ---------------------------------------------------------------- checks
kinds = {}
for p in plan:
    kinds[p['kind']] = kinds.get(p['kind'], 0) + 1
ioi_err = []
for k in range(1, len(plan)):
    if plan[k]['kind'] in ('slur', 'rebow') and plan[k - 1]['kind'] in ('slur', 'rebow'):
        ioi_err.append(abs((plan[k]['on'] - plan[k - 1]['on']) - (plan[k]['ref_t'] - plan[k - 1]['ref_t'])))
gaps_attack = [plan[k]['on'] - plan[k - 1]['off'] for k in range(1, len(plan)) if plan[k]['kind'] == 'attack']
c1 = [c['value'] for c in ccs if c['cc'] == CC_DYN]; c11 = [c['value'] for c in ccs if c['cc'] == CC_EXPR]
c11_steps = np.abs(np.diff(c11)) if len(c11) > 1 else np.array([0])
summary = {'notes': len(plan), 'kinds': kinds, 'layer': layer_name, 'cc1_range': [min(c1), max(c1)],
           'cc11_range': [min(c11), max(c11)] if c11 else None, 'cc11_max_step': int(c11_steps.max()),
           'vib_changes': n_vib_changes, 'vib_zones': {z: sum(1 for p in plan if p.get('vib') == z) for z in zname},
           'legato_ioi_max_err_ms': round(1000 * max(ioi_err), 1) if ioi_err else None,
           'min_gap_before_attack_ms': round(1000 * min(gaps_attack)) if gaps_attack else None,
           'legato_s': LEG_S, 'rebow_s': TM.get('rebow_s'), 'cc1_mode': CC1_MODE, 'dyn_gain': PH['dyn_gain'], 'vib_hold': a.vib_force, 'mic': MIC, 'fast': None if not FAST else {
               'range': FAST['range'], 'notes': sum(1 for p in plan if p.get('fast')), 'leaps': sum(1 for p in plan if p.get('leap')),
               'vib': FAST.get('vib'), 'legato_s': FAST['legato_s'], 'rebow_s': FAST['rebow_s'], 'rebow_vel': FAST['rebow_vel']},
           'expr_base': EX['base'], 'register_db_per_st': EX.get('register_db_per_st', 0.0), 'pitch_eq': bool(EX.get('pitch_db')), 'corr_notes': len(CORR), 'fill_db': TRN['fill_db'], 'rebow_dip_db': TRN['rebow_dip_db'], 'shape_gain': SH['gain']}
json.dump({'track': a.track or a.model, 'item': item, 'plan': plan, 'summary': summary}, open(a.out, 'w'))
print(json.dumps(summary))
