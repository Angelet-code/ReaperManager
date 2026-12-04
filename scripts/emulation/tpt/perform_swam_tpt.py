"""SWAM Trumpet performance from measured reference features (v2 rules, 25 nov 2026; sso_trompeta_reglas.md §SWAM).

usage: perform_swam_tpt.py FEATURES.json MODELS.json MODEL OUT.json [--track NAME] [--offset S] [--dyn-gain G]
       [--corr CORR.json] [--corr-max-db 3]
MODELS.json[MODEL] = instruments_trumpet.json "SWAM TPT" (dyn_db: CC11 -> dB, vib_cents: CC1 -> vibrato cents).
SWAM Trumpet: CC11 = dynamics (one continuous control: level AND brightness, ~24 dB, monotonic), CC1 (the mod wheel)
= vibrato DEPTH (0 -> 1.4 c, 20 -> 4.6, 40 -> 17.6, 60 -> 37.6 c: very steep above 30). Velocity on an overlapped
note = portamento time (< 70 glides 15-150 ms; >= 90 clean), on a detached note = attack hardness.
What the old take did wrong (tpt_offline.py --instr swam): per-note CC11 corrections from the level loop (jumps of
20-47 between notes, notches 1-127 inside notes, steps up to 72 in 20 ms) and a CC1 that jumped 4 -> 43 inside notes
(vibrato 0.5 -> 18 c). Rules here:
- CC11 = the reference phrase curve (1.5 s) + a shallow note shape (0.2 s smoothing, x0.5, clipped), at sounding
  time, slope-limited, with no per-note loop; soft entries rise from -entry_db; phrase ends fall before the breath.
- CC1 = one vibrato depth per note from the reference (x --vib-scale, clipped 3..12 c), entering after the reference vibrato delay,
  ramped (<= 2 CC per 20 ms), held through slurs; short notes never get a new swell.
- Connected notes overlap 40 ms at velocity 100 (clean); repeats re-tongue with a 40 ms gap; entries velocity by
  attack speed.
"""
import json, math, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('features'); ap.add_argument('models'); ap.add_argument('model'); ap.add_argument('out')
ap.add_argument('--track', default=None)
ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--dyn-gain', type=float, default=0.9)
ap.add_argument('--top-cc', type=int, default=100, help='CC11 at the loudest phrase (0 dB of the target)')
ap.add_argument('--corr', default=None, help='{"note_db": {i: dB}} per-note level correction on CC11 (bounded)')
ap.add_argument('--corr-max-db', type=float, default=3.0)
ap.add_argument('--vib-scale', type=float, default=1.0, help='scale of the reference vibrato extent (the CC1 table is from D4; v2n measured 0.75x the reference)')
a = ap.parse_args()

F = json.load(open(a.features)); M = json.load(open(a.models))[a.model]
notes = F['notes']; ft = np.array(F['frames']['t']); fdb = np.array(F['frames']['db']); HOP = F['hop']
OFF = a.offset
DYN = M['dyn_db']; VIB = M['vib_cents']
R = dict(connect_gap=0.12, overlap=0.04, repeat_gap=0.04, attack_min_gap=0.12, legato_s=0.04, attack_s=0.02, repeat_s=0.02,
         vel_legato=100, vel_repeat=60, vel_attack={'soft': 30, 'normal': 45, 'firm': 70, 'accent': 100},
         phrase_smooth=1.5, shape_gain=0.5, shape_smooth=0.2, shape_min=-5.0, shape_max=2.0, slope_db=0.5, step=0.02,
         entry_db=8.0, end_fall_db=6.0, end_fall_s=0.25, vib_min_c=3.0, vib_max_c=12.0, vib_short_c=3.0, vib_base_c=2.0,
         vib_ramp_s=0.35, vib_on_clip=(0.12, 0.6), vib_long_s=0.5, vib_step=2)
CORR = {int(k): float(v) for k, v in json.load(open(a.corr)).get('note_db', {}).items()} if a.corr else {}


def tab(table, x, inverse=False):
    xs = np.array([p[0] for p in table], float); ys = np.array([p[1] for p in table], float)
    if inverse:
        o = np.argsort(ys)
        return float(np.interp(x, ys[o], xs[o]))
    return float(np.interp(x, xs, ys))


# ---- plan
plan = []
for k, n in enumerate(notes):
    prev = notes[k - 1] if k else None
    gap = (n.get('trans') or {}).get('gap')
    if gap is None and prev is not None:
        gap = n['t'] - (prev['t'] + prev['dur'])
    kind = 'attack'
    if prev is not None and gap is not None and gap < R['connect_gap']:
        kind = 'repeat' if n['pitch'] == prev['pitch'] else 'legato'
    if kind == 'attack':
        att = n.get('attack_s') or 0.2; ent = n.get('entry_db') or -10
        vk = 'soft' if att >= 0.35 else ('normal' if att >= 0.12 else ('accent' if ent > -4 else 'firm'))
        vel, sh = R['vel_attack'][vk], R['attack_s']
    elif kind == 'repeat':
        vel, sh = R['vel_repeat'], R['repeat_s']
    else:
        vel, sh = R['vel_legato'], R['legato_s']
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': kind, 'vel': vel, 'ref_t': n['t'], 'ref_end': n['t'] + n['dur'],
                 'shift': sh, 'on': n['t'] - sh + OFF})
for k, p in enumerate(plan):
    nxt = plan[k + 1] if k + 1 < len(plan) else None
    if nxt is None:
        off = p['ref_end'] + OFF
    elif nxt['kind'] == 'legato':
        off = nxt['on'] + R['overlap']
    elif nxt['kind'] == 'repeat':
        off = nxt['on'] - R['repeat_gap']
    else:
        off = min(p['ref_end'] + OFF, nxt['on'] - R['attack_min_gap'])
    p['off'] = max(p['on'] + 0.05, off)
    p['phrase_end'] = nxt is None or nxt['kind'] == 'attack'

# ---- CC11: phrase curve + shallow shape, at sounding time
inside = np.zeros(len(ft), bool)
for n in notes:
    inside |= (ft >= n['t']) & (ft < n['t'] + n['dur'])
idx = np.where(inside)[0]
lv = np.interp(np.arange(len(ft)), idx, fdb[idx])
P = uniform_filter1d(lv, max(3, int(R['phrase_smooth'] / HOP)), mode='nearest')
Pmax = float(np.percentile(P[inside], 98))
S = fdb - P
for p, n in zip(plan, notes):  # bridge transitions: never copy the reference dip at a note change
    t0 = n['t']
    w = (ft >= t0 - 0.08) & (ft <= t0 + (0.2 if p['kind'] != 'attack' else 0.0))
    if w.any() and p['kind'] != 'attack':
        j0 = max(0, np.where(w)[0][0] - 1); j1 = min(len(ft) - 1, np.where(w)[0][-1] + 1)
        S[w] = np.interp(ft[w], [ft[j0], ft[j1]], [S[j0], S[j1]])
Ss = uniform_filter1d(uniform_filter1d(S, max(3, int(R['shape_smooth'] / HOP)), mode='nearest'), max(3, int(0.5 * R['shape_smooth'] / HOP)), mode='nearest')
t_start = plan[0]['on'] - 0.6; t_end = max(p['off'] for p in plan) + 0.6
g = np.arange(t_start, t_end, R['step']); rg = g - OFF
top_db = tab(DYN, a.top_cc)
val = top_db + (np.interp(rg, ft, P) - Pmax) * a.dyn_gain + np.clip(R['shape_gain'] * np.interp(rg, ft, Ss), R['shape_min'], R['shape_max'])
# soft entries: rise from -entry_db over the reference attack time; phrase ends: fall before the breath
for p, n in zip(plan, notes):
    if p['kind'] == 'attack':
        L = float(np.clip(n.get('attack_s') or 0.2, 0.08, 0.5))
        w = (rg >= p['ref_t'] - 0.02) & (rg < p['ref_t'] + L)
        val[w] -= R['entry_db'] * (1 - (rg[w] - (p['ref_t'] - 0.02)) / (L + 0.02))
    if p['phrase_end']:
        e = p['ref_end']
        w = (rg >= e - R['end_fall_s']) & (rg < e)
        val[w] -= R['end_fall_db'] * (rg[w] - (e - R['end_fall_s'])) / R['end_fall_s']
corr_db = np.zeros_like(g)
if CORR:
    for k, n in enumerate(notes):
        t1 = notes[k + 1]['t'] if k + 1 < len(notes) else n['t'] + n['dur'] + 0.3
        corr_db[(rg >= n['t']) & (rg < t1)] = float(np.clip(CORR.get(k, 0.0), -a.corr_max_db, a.corr_max_db))
    kr = max(1, int(round(0.12 / R['step'])))
    h = np.hanning(2 * kr + 1); h /= h.sum()
    corr_db = np.convolve(np.pad(corr_db, kr, mode='edge'), h, mode='same')[kr:-kr]
val = val + corr_db
# rests: hold the value reached at the phrase end, then go to the next entry value just before the note-on
sounding = np.zeros_like(g, bool)
for p in plan:
    sounding |= (rg >= p['ref_t'] - 0.05) & (rg < p['ref_end'] + 0.02)
for k, p in enumerate(plan):
    if p['kind'] != 'attack' or k == 0:
        continue
    pe = plan[k - 1]['ref_end']
    w = (rg >= pe) & (rg < p['on'] - OFF - 0.03) & ~sounding
    if w.any():
        val[w] = val[max(0, np.searchsorted(rg, pe) - 1)]
for j in range(1, len(val)):
    val[j] = np.clip(val[j], val[j - 1] - R['slope_db'], val[j - 1] + R['slope_db'])
cc11 = np.clip(np.array([tab(DYN, v, inverse=True) for v in val]), 1, 127)
ccs = []
last = None
for tt, v in zip(g, cc11):
    v = int(round(v))
    if last is None or v != last:
        ccs.append({'beat': round(max(0.0, tt), 4), 'cc': 11, 'value': v}); last = v

# ---- CC1: vibrato depth per note, delayed entry, held through slurs
cents = np.full_like(g, R['vib_base_c'])
cur = R['vib_base_c']
for k, (p, n) in enumerate(zip(plan, notes)):
    t0 = p['ref_t']; t1 = plan[k + 1]['ref_t'] if k + 1 < len(plan) else p['ref_end']
    w = (rg >= t0) & (rg < t1)
    long_ = n['dur'] >= R['vib_long_s']
    target = float(np.clip(a.vib_scale * n['vib_ext'] if n.get('vib_ext') is not None else R['vib_short_c'], R['vib_min_c'], R['vib_max_c']))
    if p['kind'] in ('attack', 'repeat'):
        cur = R['vib_base_c']
    if not long_:
        cur = min(cur, max(R['vib_short_c'], target))
        cents[w] = cur
        continue
    von = float(np.clip(n.get('vib_on_s') if n.get('vib_on_s') is not None else 0.3, *R['vib_on_clip']))
    start = cur if p['kind'] == 'legato' else R['vib_base_c']
    tt = rg[w] - t0
    ramp = np.clip((tt - von) / R['vib_ramp_s'], 0, 1)
    cents[w] = start + (target - start) * ramp
    cur = target
cc1 = np.array([tab(VIB, c, inverse=True) for c in cents])
for j in range(1, len(cc1)):
    cc1[j] = np.clip(cc1[j], cc1[j - 1] - R['vib_step'], cc1[j - 1] + R['vib_step'])
last = None
for tt, v in zip(g, cc1):
    v = int(round(v))
    if last is None or v != last:
        ccs.append({'beat': round(max(0.0, tt), 4), 'cc': 1, 'value': v}); last = v
ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
ccs.sort(key=lambda c: (c['beat'], c['cc']))
item_notes = [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]
end = max(x['beat'] + x['len'] for x in item_notes) + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': a.track or a.model, 'cc_shape': 'linear', 'notes': item_notes, 'cc': ccs}
kinds = {}
for p in plan:
    kinds[p['kind']] = kinds.get(p['kind'], 0) + 1
c11v = [c['value'] for c in ccs if c['cc'] == 11]; c1v = [c['value'] for c in ccs if c['cc'] == 1]
summary = {'notes': len(plan), 'kinds': kinds, 'cc11_range': [min(c11v), max(c11v)], 'cc11_max_step': int(np.abs(np.diff(c11v)).max()),
           'cc1_range': [min(c1v), max(c1v)], 'vib_cents_range': [round(float(cents.min()), 1), round(float(cents.max()), 1)],
           'corr_notes': len(CORR), 'vib_scale': a.vib_scale, 'dyn_gain': a.dyn_gain, 'top_cc': a.top_cc}
json.dump({'track': a.track or a.model, 'item': item, 'plan': plan, 'summary': summary}, open(a.out, 'w'))
print(json.dumps(summary))
