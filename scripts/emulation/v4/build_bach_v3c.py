"""Bach Double b1-16, SSO Solo Violin on the Close mic: SSO SVN v3 C (Performance) + SSO SVN v3 C AT (All techniques).
25 nov 2026, reference-audio/analysis/sso_v4.md.

Decision table of sso_pasajes_rapidos.md section 3 applied by what the reference does at each sixteenth (IOI ~0.105 s):
  - the reference separates (dip <= -3 dB, the median is -6.7): All techniques short (spiccato KS 1 or staccato KS 2),
    level by velocity (reference peak, SPIC v2 table), one anticipation for all, written 0.8 IOI (one-shot);
  - the reference slurs (dip > -3 dB and the previous note is not 4+ dB louder, i.e. not an accompaniment hit):
    the pair goes to the Performance track: first note = attack (velocity 50, anticipation 0.02 s, the previous
    Performance note is far away), second = fingered legato (velocity 60, overlap 60 ms, anticipation 0.09 s: the
    fast legato set at IOI <= 0.2 s arrives at ~87 ms in Close). CC1 70 fixed (layer A), CC21 100 held (Close:
    vibrato; senza in Close is irregular), Bow Emph. 0.
  - per-pitch level (Close sample zones of a whole tone, up to 8 dB between neighbours): CC11 = pure gain, offset
    -GAIN x (sample level of that pitch - mean over the notes of that track); shorts: calibration v3ccal1 (vel 90),
    Performance: Pachelbel calibration v4cal1 (block A). CC11 steps 5 ms before each note-on (shorts) or at the
    sounding change (legato).
  - Performance warm-up (silent, CC11 0) before the music: the first legatos after loading are glitched.
usage: build_bach_v3c.py [--art spic|stac] [--gain-at 1.0] [--gain-perf 0.6] [--shift-at 0.027] [--top 100]
       [--perf-expr 90] [--tag v3c]
"""
import json, os, math, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/02 Bach Double'
PACH = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('--art', default='spic'); ap.add_argument('--gain-at', type=float, default=1.0)
ap.add_argument('--gain-perf', type=float, default=0.6); ap.add_argument('--shift-at', type=float, default=0.027)
ap.add_argument('--top', type=int, default=100); ap.add_argument('--perf-expr', type=int, default=90)
ap.add_argument('--at-expr', type=int, default=90)
ap.add_argument('--slur-dip', type=float, default=-3.0); ap.add_argument('--acc-db', type=float, default=4.0)
ap.add_argument('--tag', default='v3c')
ap.add_argument('--feat', default=None, help='features with corrected onsets (fix_ref_onsets.py); default = the shared table')
a = ap.parse_args()

F = json.load(open(a.feat or os.path.join(ROOT, 'reference-audio/analysis/bach_feat_b1_16.json')))
notes = F['notes']; N = len(notes)
calS = json.load(open(PROJ + '/meas/v3c/cal_short.json'))
calP = json.load(open(PACH + '/meas/v4/cal1.json'))
KS = {'spic': 1, 'stac': 2}[a.art]; blk = {'spic': 'S', 'stac': 'T'}[a.art]
# SPIC v2 velocity table (dB re velocity 120; spiccato D5, Tree; the Close sweep agrees within the +-2 dB round robin)
TAB = np.array([[10, -39.8], [20, -30.5], [30, -23.0], [40, -17.5], [50, -13.6], [60, -10.0], [70, -7.4], [80, -5.8],
                [90, -4.1], [100, -2.2], [110, -1.0], [120, 0.0], [127, 0.8]])
inv = lambda db: float(np.interp(db, TAB[:, 1], TAB[:, 0]))
fwd = lambda v: float(np.interp(v, TAB[:, 0], TAB[:, 1]))

# ---- classify
slur = [False] * N
for k in range(1, N):
    d = (notes[k].get('trans') or {}).get('dip_db', -99)
    acc = notes[k - 1]['peak_db'] - notes[k]['peak_db'] >= a.acc_db
    slur[k] = d > a.slur_dip and not acc
perf = [False] * N
for k in range(1, N):
    if slur[k]:
        perf[k] = perf[k - 1] = True
role = []
for k in range(N):
    if not perf[k]:
        role.append('short')
    elif k + 1 < N and slur[k + 1] and perf[k + 1] and not slur[k]:
        role.append('p_attack')
    elif slur[k]:
        role.append('p_slur')
    else:
        role.append('p_attack')

# ---- shorts (All techniques)
pk = np.array([n['peak_db'] for n in notes]); ref_top = np.percentile(pk, 95); top_db = fwd(a.top)
lvS = {int(p): v[blk + '_peak'][0] for p, v in calS.items() if blk + '_peak' in v}
idx_s = [k for k in range(N) if role[k] == 'short']
mS = float(np.mean([lvS[notes[k]['pitch']] for k in idx_s]))
at_notes = [{'pitch': KS, 'beat': 0.5, 'len': 0.05, 'vel': 100}]
at_cc = [{'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'cc': 1, 'value': 90}, {'beat': 0.0, 'cc': 21, 'value': 40}]
plan = []
last11 = None
for k in idx_s:
    n = notes[k]
    on = n['t'] - a.shift_at
    nxt = notes[k + 1]['t'] - a.shift_at if k + 1 < N else on + n['dur']
    ioi = max(0.04, nxt - on)
    L = ioi * 0.8 if ioi < 0.25 else max(0.05, n['dur'] - 0.03)
    vel = int(round(min(127, max(1, inv(top_db + (n['peak_db'] - ref_top))))))
    pdb = -a.gain_at * (lvS[n['pitch']] - mS)
    v11 = int(round(min(127, max(20, a.at_expr * 10 ** (pdb / 20)))))
    if v11 != last11:
        at_cc.append({'beat': round(max(0.0, on - 0.005), 4), 'cc': 11, 'value': v11}); last11 = v11
    at_notes.append({'pitch': n['pitch'], 'beat': round(on, 4), 'len': round(L, 4), 'vel': vel})
    plan.append({'i': k, 'role': 'short', 'pitch': n['pitch'], 'on': round(on, 4), 'vel': vel, 'cc11': v11, 'pitch_db': round(pdb, 2)})

# ---- Performance pairs
lvP = {int(p): v['A'][0] for p, v in calP.items() if 'A' in v}
idx_p = [k for k in range(N) if role[k] != 'short']
mP = float(np.mean([lvP[notes[k]['pitch']] for k in idx_p])) if idx_p else 0.0
SH = {'p_attack': 0.02, 'p_slur': 0.09}
VEL = {'p_attack': 80, 'p_slur': 60}  # 80: accent, -6 dB at 36 ms (50 rose too slowly for a 0.1 s note)
pn = []
for k in idx_p:
    pn.append({'i': k, 'role': role[k], 'pitch': notes[k]['pitch'], 'on': notes[k]['t'] - SH[role[k]], 'vel': VEL[role[k]]})
# the slur note-on must come >= 45 ms after its attack's note-on (IOI 0.075: 0.09 vs 0.02 anticipation put it 5 ms
# after, and the slur never sounded): split the deficit between both notes
for j in range(1, len(pn)):
    p, q = pn[j], pn[j - 1]
    if p['role'] == 'p_slur' and q['i'] == p['i'] - 1 and p['on'] - q['on'] < 0.045:
        d = 0.045 - (p['on'] - q['on'])
        q['on'] -= d / 2; p['on'] += d / 2; q['squeezed'] = p['squeezed'] = round(d, 3)
for j, p in enumerate(pn):
    k = p['i']
    nxt_same_group = j + 1 < len(pn) and pn[j + 1]['role'] == 'p_slur' and pn[j + 1]['i'] == k + 1
    if nxt_same_group:
        p['off'] = pn[j + 1]['on'] + 0.06
    else:
        nxt_t = notes[k + 1]['t'] - a.shift_at if k + 1 < N else notes[k]['t'] + notes[k]['dur']
        p['off'] = nxt_t + 0.02
        if j + 1 < len(pn):  # never closer than 80 ms to the next Performance attack (legato overlap = 55 ms)
            p['off'] = min(p['off'], pn[j + 1]['on'] - 0.08)
    p['off'] = max(p['off'], p['on'] + 0.05)
wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
p_notes = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu]
p_cc = [{'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'cc': 1, 'value': 60}, {'beat': 0.0, 'cc': 11, 'value': 0},
        {'beat': 0.0, 'cc': 21, 'value': 100}]
LAYA = np.array([[10, -64.6], [20, -58.7], [30, -53.2], [40, -48.6], [50, -44.4], [60, -42.0], [70, -40.8], [80, -39.8]])
groups = {}
for p in pn:  # pair id = index of its attack
    gid = p['i'] if p['role'] == 'p_attack' else max(q['i'] for q in pn if q['role'] == 'p_attack' and q['i'] < p['i'])
    p['gid'] = gid; groups.setdefault(gid, []).append(p)
gpk = {g: float(np.mean([notes[q['i']]['peak_db'] for q in qs])) for g, qs in groups.items()}
gmax = max(gpk.values()) if gpk else 0.0
for g, qs in groups.items():
    # pair dynamic on CC1 inside layer A (pure gain there), set 0.4 s before the pair while the track is silent
    c1 = int(round(np.clip(np.interp(-39.8 + (gpk[g] - gmax), LAYA[:, 1], LAYA[:, 0]), 30, 80)))
    prev_off = max([q['off'] for q in pn if q['on'] < qs[0]['on']], default=1.2)
    # Kontakt slews CC1 (~0.6 s up): set it 1 s before the pair, after the previous Performance note
    p_cc.append({'beat': round(max(prev_off + 0.05, qs[0]['on'] - 1.0), 4), 'cc': 1, 'value': c1})
    for q in qs:
        q['cc1'] = c1
for p in pn:
    k = p['i']
    pdb = -a.gain_perf * (lvP[p['pitch']] - mP)
    dyn = notes[k]['peak_db'] - gpk[p['gid']]  # note inside its pair
    v11 = int(round(min(127, max(20, a.perf_expr * 10 ** ((pdb + dyn) / 20)))))
    t11 = (p['on'] - 0.005) if p['role'] == 'p_attack' else notes[k]['t']  # legato: at the sounding change
    p_cc.append({'beat': round(t11, 4), 'cc': 11, 'value': v11})
    p_notes.append({'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']})
    plan.append({'i': k, 'role': p['role'], 'pitch': p['pitch'], 'on': round(p['on'], 4), 'off': round(p['off'], 4),
                 'vel': p['vel'], 'cc1': p['cc1'], 'cc11': v11, 'pitch_db': round(pdb, 2)})
plan.sort(key=lambda q: q['i'])
for lst in (at_cc, p_cc):
    lst.sort(key=lambda c: (c['beat'], c['cc']))
end = max(n['beat'] + n['len'] for n in at_notes + p_notes) + 2
mk = lambda name, nts, ccs: {'bar': 1, 'bars': int(math.ceil(end / 4)) + 1, 'name': name, 'cc_shape': 'square', 'notes': nts, 'cc': ccs}
itemA = mk('SSO SVN v3 C AT', at_notes, at_cc); itemP = mk('SSO SVN v3 C', p_notes, p_cc)
out = PROJ + f'/gen/v3c/{a.tag}_{a.art}.json'
summary = {'art': a.art, 'shorts': len(idx_s), 'perf_notes': len(idx_p), 'pairs': [k for k in range(N) if role[k] == 'p_slur'],
           'vel_range': [min(q['vel'] for q in plan if q['role'] == 'short'), max(q['vel'] for q in plan if q['role'] == 'short')],
           'cc11_at_range': [min(q['cc11'] for q in plan if q['role'] == 'short'), max(q['cc11'] for q in plan if q['role'] == 'short')],
           'cc11_perf': [q['cc11'] for q in plan if q['role'] != 'short'], 'cc1_perf': [q['cc1'] for q in plan if q['role'] == 'p_attack'], 'args': vars(a)}
json.dump({'plan': plan, 'items': {'AT': itemA, 'PERF': itemP}, 'summary': summary}, open(out, 'w'))
json.dump({'type': 'replace_midi', 'track': 'SSO SVN v3 C AT', 'midi': [itemA]}, open(out.replace('.json', '_replace_AT.json'), 'w'))
json.dump({'type': 'replace_midi', 'track': 'SSO SVN v3 C', 'midi': [itemP]}, open(out.replace('.json', '_replace_PERF.json'), 'w'))
print(json.dumps(summary))
