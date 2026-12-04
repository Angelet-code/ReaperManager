"""Turn measured reference features (ref_features.py) into a MIDI performance for one instrument model.

usage: perform.py FEATURES.json MODELS.json TRACK OUT.json [--corr CORR.json] [--offset S] [--phrase-s 1.2]
       [--top-cc N] [--no-shape] [--no-vib] [--cc-step 0.02]
OUT.json: {"track", "item": {bar, bars, name, notes, cc}, "plan": [per-note decisions]}
Project convention: 60 BPM 4/4, so 1 beat = 1 s; reference time t lands at project time t + offset.
"""
import sys, json, argparse, math
import numpy as np
from scipy.ndimage import uniform_filter1d

ap = argparse.ArgumentParser()
ap.add_argument('features'); ap.add_argument('models'); ap.add_argument('track'); ap.add_argument('out')
ap.add_argument('--corr', default=None); ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--phrase-s', type=float, default=1.2); ap.add_argument('--top-cc', type=int, default=None)
ap.add_argument('--no-shape', action='store_true'); ap.add_argument('--no-vib', action='store_true')
ap.add_argument('--cc-step', type=float, default=0.02)
ap.add_argument('--shape-gain', type=float, default=1.0)
ap.add_argument('--dyn-gain', type=float, default=1.0)
ap.add_argument('--pb-vib', type=float, default=0.0, help='add pitch-bend vibrato: fraction of the missing extent (pb range +-2 st)')
ap.add_argument('--pb-rate', type=float, default=5.8)
ap.add_argument('--latency', default=None, help='latency_tables.json entry name: per-note shift by interval/velocity/dynamics')
ap.add_argument('--lat-ref-ms', type=float, default=60, help='reference pitch-arrival offset subtracted from the table')
ap.add_argument('--intonation', type=float, default=0.0, help='per-note pitch bend = this x (note cents - global median), pb range +-2 st')
a = ap.parse_args()

F = json.load(open(a.features)); M = json.load(open(a.models))[a.track]
notes = F['notes']; fr = F['frames']
t = np.array(fr['t']); db = np.array(fr['db'])
vib = np.array([np.nan if v is None else v for v in fr['vib']])
HOP = F['hop']
corr = json.load(open(a.corr)) if a.corr else {}
corr_db = {int(k): v for k, v in corr.get('note_db', {}).items()}
shift_corr = corr.get('shift', {})


def interp_table(tab, x, inverse=False):
    xs = np.array([p[0] for p in tab], float); ys = np.array([p[1] for p in tab], float)
    if inverse:
        o = np.argsort(ys); return float(np.interp(x, ys[o], xs[o]))
    return float(np.interp(x, xs, ys))


# --- voiced mask: inside notes
inside = np.zeros(len(t), bool)
note_of = np.full(len(t), -1)
for k, n in enumerate(notes):
    end = notes[k + 1]['t'] if k + 1 < len(notes) and notes[k + 1]['t'] - (n['t'] + n['dur']) < 0.08 else n['t'] + n['dur']
    w = (t >= n['t']) & (t < end)
    inside |= w; note_of[w] = k

# --- phrase dynamic P(t): smoothed level of voiced frames (gaps bridged)
lv = db.copy()
idx = np.where(inside)[0]
lv_f = np.interp(np.arange(len(t)), idx, db[idx])
P = uniform_filter1d(lv_f, max(3, int(a.phrase_s / HOP)), mode='nearest')
# per-note corrections (dB) from a previous render, spread smoothly
C = np.zeros(len(t))
for k, v in corr_db.items():
    if 0 <= k < len(notes):
        C[note_of == k] += v
C = uniform_filter1d(C, max(3, int(0.15 / HOP)), mode='nearest')
Pmax = np.percentile(P[inside], 98)
Prel = (P - Pmax) * a.dyn_gain + C
S = db - P  # note shape relative to the phrase level

top_cc = a.top_cc or M['dyn_top_cc']
top_db = interp_table(M['dyn_db'], top_cc)

# --- latency tables (measured): legato pitch arrival by interval x velocity x dynamics, attack -6 dB by velocity x dynamics
LAT = json.load(open(__file__.replace('perform.py', 'latency_tables.json')))[a.latency] if a.latency else None


def _grid(tab, x, y):
    # tab: {x: {y: ms}} -> bilinear-ish: interpolate along y inside the two nearest x rows, then along x
    xs = sorted(float(k) for k in tab)
    def row(xk):
        r = tab[[k for k in tab if float(k) == xk][0]]
        ys = sorted(float(k) for k in r); vs = [r[[k for k in r if float(k) == yy][0]] for yy in ys]
        return float(np.interp(y, ys, vs))
    return float(np.interp(x, xs, [row(xk) for xk in xs]))


def lat_lookup(kind, iv, vel, dyn):
    if kind in ('attack', 'repeat'):
        return _grid(LAT['attack_ms'], dyn, vel) / 1000.0 * 0.8
    per_dyn = []
    for dk in sorted(LAT['legato_ms'], key=float):
        tab = LAT['legato_ms'][dk]
        ivs = sorted(int(k) for k in tab)
        ivc = min(ivs, key=lambda k: (abs(k - iv), -k)) if iv not in ivs else iv
        if iv not in ivs and (iv > 0) == (ivc > 0):
            # interpolate between neighbours of the same direction
            same = [k for k in ivs if (k > 0) == (iv > 0)]
            ms = float(np.interp(abs(iv), [abs(k) for k in sorted(same, key=abs)], [_grid({'0': tab[str(k)]}, 0, vel) for k in sorted(same, key=abs)]))
        else:
            ms = _grid({'0': tab[str(ivc)]}, 0, vel)
        per_dyn.append((float(dk), ms))
    ms = float(np.interp(dyn, [p[0] for p in per_dyn], [p[1] for p in per_dyn]))
    return max(0.0, (ms - a.lat_ref_ms) / 1000.0)


# --- note plan
plan = []
items_notes = []
lg = M['legato']
for k, n in enumerate(notes):
    tr = n.get('trans') or {}
    prev = notes[k - 1] if k else None
    gap = tr.get('gap', 9)
    kind = 'attack'
    if prev is not None and gap < 0.08:
        if n['pitch'] == prev['pitch']:
            kind = 'repeat'
        elif 'slur' in n and not n['slur']:
            kind = 'rebow'  # wind: tongued legato (score has no slur)
        elif tr.get('dip_db', 0) <= -7:
            kind = 'rebow'
        elif n.get('glide_in') and (n.get('arrive_s') or 0) > 0.12:
            kind = 'port'
        else:
            kind = 'slur'
    if kind in ('attack', 'repeat'):
        att = n.get('attack_s') or 0.2
        vel = M['attack_vel']['slow'] if att > 0.4 else (M['attack_vel']['accent'] if att < 0.06 and n['entry_db'] > -4 else M['attack_vel']['normal'])
        shift = M['shift_attack']
    elif kind == 'slur':
        vel = lg['slur_vel']; shift = M['shift_slur']
    elif kind == 'rebow':
        vel = lg['rebow_vel']; shift = M['shift_rebow']
    else:
        vel = lg['port_vel']; shift = M['shift_port']
    if LAT is not None and kind in ('slur', 'rebow', 'port', 'attack', 'repeat'):
        dyn_now = interp_table(M['dyn_db'], top_db + float(np.interp(n['t'], t, Prel)), inverse=True)
        shift = lat_lookup(kind, n['pitch'] - prev['pitch'] if prev is not None else 0, vel, dyn_now)
    shift += shift_corr.get(kind, 0.0)
    if kind in ('slur', 'rebow', 'port') and corr.get('shift_iv') and prev is not None:
        ivc = abs(n['pitch'] - prev['pitch'])
        shift += corr['shift_iv'].get('iv0-2' if ivc <= 2 else ('iv3-5' if ivc <= 5 else 'iv6+'), 0.0)
    on = n['t'] - shift + a.offset
    plan.append({'i': k, 'pitch': n['pitch'], 'kind': kind, 'vel': int(vel), 'on': on, 'ref_t': n['t'], 'shift': shift})

for k, p in enumerate(plan):
    n = notes[k]
    nxt = plan[k + 1] if k + 1 < len(plan) else None
    ref_end = n['t'] + n['dur'] + a.offset
    if nxt and nxt['kind'] in ('slur', 'rebow', 'port'):
        off = nxt['on'] + lg['overlap']
    elif nxt and nxt['kind'] == 'rebow' and lg.get('rebow_gap_mode'):
        off = nxt['on'] - lg.get('rebow_gap', 0.03)
    elif nxt and nxt['kind'] == 'repeat':
        off = nxt['on'] - lg.get('rebow_gap', 0.01)
    elif nxt and nxt['on'] - ref_end < 0.03:
        off = nxt['on'] - 0.015
    else:
        off = ref_end
    p['off'] = off
    items_notes.append({'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(max(0.03, off - p['on']), 4), 'vel': p['vel']})

# --- CC curves (sampled on the reference timeline, then moved by the same shift as the note they belong to:
# a curve point inside note k is written shift_k earlier, so the CC acts on the sound that lands at t)
step = a.cc_step
ts = np.arange(max(0, notes[0]['t'] - 0.6), notes[-1]['t'] + notes[-1]['dur'] + 0.4, step)
fi = np.clip(np.round((ts - t[0]) / HOP).astype(int), 0, len(t) - 1)
shift_at = np.array([plan[note_of[i]]['shift'] if note_of[i] >= 0 else 0.0 for i in fi])
shift_at = uniform_filter1d(shift_at, 5, mode='nearest')

ccs = {}


def emit(cc, values):
    pts = []; last = None
    for tt, sh, v in zip(ts, shift_at, values):
        v = int(round(min(127, max(0, v))))
        if last is None or abs(v - last) >= 1:
            pts.append({'beat': round(max(0.0, tt - sh + a.offset), 4), 'cc': cc, 'value': v}); last = v
    ccs[cc] = pts


Pr = Prel[fi]
Sr = S[fi] * a.shape_gain
# shape: relative to the local maximum (±0.4 s) so CC11 peaks near 127 and dips for entries/exits
Smax = np.array([Sr[max(0, j - int(0.4 / step)):j + int(0.4 / step) + 1].max() for j in range(len(Sr))])
Srel = np.clip(Sr - Smax, -24, 0)
# library already shapes transitions: freeze the shape 70 ms around every reference onset
for n in notes:
    w = (ts > n['t'] - 0.07) & (ts < n['t'] + 0.07)
    if w.any():
        j0 = max(0, np.where(w)[0][0] - 1); j1 = min(len(ts) - 1, np.where(w)[0][-1] + 1)
        Srel[w] = np.interp(ts[w], [ts[j0], ts[j1]], [Srel[j0], Srel[j1]])
if a.no_shape:
    Srel[:] = 0

if M.get('vol_cc') is None or M.get('shape_on') == 'dyn':
    # single dynamics controller: phrase level + shape on one CC
    target = top_db + Pr + Srel
    emit(M['dyn_cc'], [interp_table(M['dyn_db'], v, inverse=True) for v in target])
    if M.get('vol_cc') is not None:
        ccs[M['vol_cc']] = [{'beat': 0.0, 'cc': M['vol_cc'], 'value': M.get('vol_fixed', 127)}]
else:
    emit(M['dyn_cc'], [interp_table(M['dyn_db'], top_db + v, inverse=True) for v in Pr])
    if M.get('vol_law') == 'amp':
        emit(M['vol_cc'], [127 * 10 ** (s / 20) for s in Srel])
    else:
        base = interp_table(M['vol_db'], M.get('vol_base', 127))
        emit(M['vol_cc'], [interp_table(M['vol_db'], base + s, inverse=True) for s in Srel])

if M.get('vib_cc') is not None and not a.no_vib:
    vf = vib[fi]
    ok = np.isfinite(vf)
    vfi = np.interp(np.arange(len(vf)), np.where(ok)[0], vf[ok]) if ok.any() else np.zeros(len(vf))
    vfi = uniform_filter1d(vfi, max(3, int(0.15 / step)), mode='nearest') * corr.get('vib_scale', 1.0)
    emit(M['vib_cc'], [max(M.get('vib_base', 0) if e < 2 else 0, interp_table(M['vib_cents'], e, inverse=True)) for e in vfi])

if a.pb_vib > 0 and M.get('vib_cc') is not None:
    lib_max = max(v for _, v in M['vib_cents'])
    vf = vib[fi]; ok = np.isfinite(vf)
    vfi = np.interp(np.arange(len(vf)), np.where(ok)[0], vf[ok]) if ok.any() else np.zeros(len(vf))
    vfi = uniform_filter1d(vfi, max(3, int(0.15 / step)), mode='nearest')
    extra = np.clip(vfi - lib_max, 0, 40) * a.pb_vib
    ph = 0.0; pbs = []
    for j, (tt, sh) in enumerate(zip(ts, shift_at)):
        ph += 2 * np.pi * a.pb_rate * step
        if fi[j] >= 0 and note_of[fi[j]] >= 0:
            pbs.append({'beat': round(max(0.0, tt - sh + a.offset), 4), 'pb': int(round(8191 * extra[j] * np.sin(ph) / 200))})
    ccs['pb'] = pbs
if a.intonation > 0:
    cm = [n.get('cents_med') for n in notes]
    g = float(np.median([c for c in cm if c is not None]))
    pbs = []
    for k, (n, p) in enumerate(zip(notes, plan)):
        c = cm[k]
        dev = 0.0 if c is None else float(np.clip(c - g, -40, 40)) * a.intonation
        pbs.append({'beat': round(max(0.0, p['on'] - 0.005), 4), 'pb': int(round(8191 * dev / 200))})
    ccs['pb'] = pbs
cc_list = sorted([p for v in ccs.values() for p in v], key=lambda c: c['beat'])
end = max(nn['beat'] + nn['len'] for nn in items_notes) + 2
item = {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': a.track, 'notes': items_notes, 'cc': cc_list}
json.dump({'track': a.track, 'item': item, 'plan': plan}, open(a.out, 'w'))
kinds = {}
for p in plan:
    kinds[p['kind']] = kinds.get(p['kind'], 0) + 1
print(a.track, 'notes', len(items_notes), 'cc pts', len(cc_list), kinds)
