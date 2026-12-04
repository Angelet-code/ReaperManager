"""Pachelbel SSO SVN v5 C: v4 C with fast attacks whatever the note length (user, 25 nov 2026: "los ataques no
deberian depender de la duracion de la nota"). sso_v4.md section 5.

Starts from perform_sso.py (v4 model: Close timing, fast passage, note 46 rebow, 21/37/49 separated attacks with 80 ms
gaps) generated WITHOUT the per-pitch ramp and WITHOUT the wide bow-change dip, then rewrites the start of every note:
  1. attack velocity by attack type, not by the reference's attack_s (which grows with the note's swell): every
     attack ATT_VEL (lab), anticipation 0.02 s (Close);
  2. per-pitch CC11 offset (-GAIN x sample level, as v4) as a STEP at the sounding change (attacks: 5 ms before the
     note-on), not a +-0.12 s raised-cosine ramp;
  3. start floor: from the sounding change until the written CC11 curve reaches it, CC11 >= the note's body - 3 dB
     (body = p80 of the CC11 dB over [change + 0.10, min(next change, change + 0.8)]): the note shape (copied from the
     reference's swell, measured on the mix) starts at most 3 dB below and swells after the attack;
  4. bow changes (slow part, velocity 80): a narrow dip, -2.5 dB for 40 ms ending 10 ms before the sounding change,
     instead of the +-0.1 s dip with 30 dB/s recovery;
  4b. optional (--att-fill DB): CC11 bump over [note-on + 0.09, + 0.33] on attacks, filling the patch's attack sag;
  5. optional (--cc1-hold): CC1 held during [change - 0.05, change + 0.10] (lab: a 30 CC/s ramp costs <= 12 ms);
  6. warm-up as v4.
usage: build_pachelbel_v5.py [--att-vel 60] [--gain 0.6] [--base 76] [--cc1-hold] [--track "SSO SVN v5 C"] [--out ...]
"""
import json, os, sys, copy, subprocess, argparse, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('--att-vel', type=int, default=60); ap.add_argument('--att-fill', type=float, default=0.0)
ap.add_argument('--vel-table', default='{"64": 80, "66": 100, "67": 100, "71": 100}', help='per-pitch attack velocity (lab atk2: F#4/G4 slow below 80, B4 below 100, E4 better at 80)')
ap.add_argument('--fill-repeats', action='store_true')
ap.add_argument('--soft-entry', type=int, default=5, help='velocity of an entry from silence (>= 1 s rest) whose reference attack is slow (attack_s >= 0.35); 0 = no exception'); ap.add_argument('--gain', type=float, default=0.6)
ap.add_argument('--base', type=int, default=76); ap.add_argument('--cc1-hold', action='store_true')
ap.add_argument('--floor-db', type=float, default=3.0); ap.add_argument('--dip-db', type=float, default=-2.5)
ap.add_argument('--track', default='SSO SVN v5 C'); ap.add_argument('--out', default=PROJ + '/gen/v5/SSO_SVN_v5_C.json')
a = ap.parse_args()
os.makedirs(os.path.dirname(a.out), exist_ok=True)

FEAT = os.path.join(ROOT, 'reference-audio/analysis/pachelbel_feat_0_42.json')
notes = json.load(open(FEAT))['notes']
cal = json.load(open(PROJ + '/meas/v4/cal1.json'))
lvl = {int(p): v['A'][0] for p, v in cal.items() if 'A' in v}
mean_notes = float(np.mean([lvl[n['pitch']] for n in notes]))
pitch_db = {p: -a.gain * (v - mean_notes) for p, v in lvl.items()}

models = json.load(open(os.path.join(EMU, 'instruments_sso_v2.json')))
M = copy.deepcopy(models['SSO Solo Violin'])
M['mic_timing']['close']['attack_min_gap'] = 0.08
M.setdefault('mic_expr', {})['close'] = {'base': a.base, 'min': 25}
mpath = os.path.join(HERE, 'instruments_sso_v4.json')
allm = json.load(open(mpath)) if os.path.exists(mpath) else {}
allm['SSO Solo Violin v5 Pachelbel'] = M
json.dump(allm, open(mpath, 'w'), indent=1)
raw = a.out.replace('.json', '_raw.json')
cmd = [sys.executable, os.path.join(EMU, 'perform_sso.py'), FEAT, mpath, 'SSO Solo Violin v5 Pachelbel', raw,
       '--track', a.track, '--mic', 'close', '--fast-range', '24.0:42.5', '--rebow-dip-db', '0',
       '--kind-override', '46=rebow,21=attack,37=attack,49=attack']
print(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip())
P = json.load(open(raw)); item = P['item']; plan = P['plan']

VT = json.loads(a.vel_table) if a.vel_table else {}
# ---- 1. attack velocity by type; re-time attacks (Close attack anticipation 0.02 s for velocity >= 10)
for k, p in enumerate(plan):
    if p['kind'] == 'attack':
        p['vel_v4'] = p['vel']
        rest = p['ref_t'] - plan[k - 1]['ref_end'] if k else 99.0
        soft = a.soft_entry and rest >= 1.0 and (notes[k].get('attack_s') or 0) >= 0.35
        p['vel'] = a.soft_entry if soft else int(VT.get(str(p['pitch']), a.att_vel))
        p['shift'] = 0.05 if soft else 0.02; p['on'] = p['ref_t'] - p['shift']
for k, p in enumerate(plan):  # keep the >= 80 ms gap before attacks after re-timing (later note-on: gap only grows)
    if k + 1 < len(plan) and plan[k + 1]['kind'] == 'attack':
        p['off'] = min(p['off'], plan[k + 1]['on'] - 0.08)
item['notes'] = [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]

# ---- CC11 as a dB curve on a 10 ms grid (the item is square/stepped)
G = 0.01
cc = item['cc']
t11 = np.array([c['beat'] for c in cc if c['cc'] == 11]); v11 = np.array([c['value'] for c in cc if c['cc'] == 11], float)
o = np.argsort(t11, kind='stable'); t11, v11 = t11[o], v11[o]
g = np.arange(0.0, max(t11.max(), plan[-1]['off']) + 0.5, G)
e = 20 * np.log10(np.maximum(v11[np.clip(np.searchsorted(t11, g, side='right') - 1, 0, None)], 1) / 127)
e0 = e.copy()
# sounding change of each note: reference onset (legato/rebow), note-on - 5 ms (attack/repeat)
chg = [(p['on'] - 0.005) if p['kind'] in ('attack', 'repeat') else (p['ref_t'] - 0.01) for p in plan]
# ---- 2. per-pitch step
pd = np.zeros_like(g)
for k, p in enumerate(plan):
    pd[g >= chg[k]] = pitch_db[p['pitch']]
pd[g < chg[0]] = pitch_db[plan[0]['pitch']]
e = e + pd
# ---- 3. start floor
floors = []
for k, p in enumerate(plan):
    s = chg[k]; s1 = chg[k + 1] if k + 1 < len(plan) else p['off']
    wb = (g >= s + 0.10) & (g <= min(s1 - 0.02, s + 0.8))
    if wb.sum() < 3:
        continue
    body = float(np.percentile(e[wb], 80)); fl = body - a.floor_db
    j = np.searchsorted(g, s)
    raised = 0.0
    while j < len(g) and g[j] < s1 - 0.02 and e[j] < fl:
        raised = max(raised, fl - e[j]); e[j] = fl; j += 1
    if raised > 0.05:
        floors.append((k, round(raised, 1)))
# ---- 4. narrow bow-change dip (velocity-80 rebows of the slow part; the fast part's velocity-100 set has none)
dips = []
for k, p in enumerate(plan):
    if p['kind'] == 'rebow' and not p.get('fast') and a.dip_db:
        w = (g >= chg[k] - 0.05) & (g < chg[k] - 0.01)
        e[w] += a.dip_db; dips.append(k)
# ---- 4b. attack fill: every Performance attack (velocity >= 20) sits 4-9 dB under its body from ~80 to ~280 ms
# after the note-on (attack transient -> sustain crossfade of the patch, measured on every pitch, sso_v4.md 5); CC11
# is instantaneous gain, so a raised-cosine bump of --att-fill dB over [on + 0.09, on + 0.33] fills it
fills = []
if a.att_fill:
    for k, p in enumerate(plan):
        if (p['kind'] == 'attack' or (a.fill_repeats and p['kind'] == 'repeat')) and p['vel'] >= 20:
            w = (g >= p['on'] + 0.09) & (g <= p['on'] + 0.33)
            if k + 1 < len(plan):
                w &= g < chg[k + 1] - 0.01  # never into the next note
            e[w] += a.att_fill * 0.5 * (1 - np.cos(2 * np.pi * (g[w] - p['on'] - 0.09) / 0.24))
            fills.append(k)
# keep the warm-up silent (CC11 0 before the first CC11 point of the music)
first11 = t11[1] if len(t11) > 1 and t11[0] == 0.0 else t11[0]
cc11 = np.clip(np.round(127 * 10 ** (e / 20)), 25, 127)
new = [c for c in cc if c['cc'] != 11]
last = None
for tt, v in zip(g, cc11):
    if tt < first11:
        continue
    if v != last:
        new.append({'beat': round(float(tt), 4), 'cc': 11, 'value': int(v)}); last = v
# ---- 5. CC1 hold around note starts
if a.cc1_hold:
    t1 = np.array([c['beat'] for c in new if c['cc'] == 1]); v1 = np.array([c['value'] for c in new if c['cc'] == 1], float)
    o = np.argsort(t1, kind='stable'); t1, v1 = t1[o], v1[o]
    g1 = np.arange(0.0, g[-1], G)
    c1 = v1[np.clip(np.searchsorted(t1, g1, side='right') - 1, 0, None)]
    for s in chg:
        w = (g1 >= s - 0.05) & (g1 <= s + 0.10)
        if w.any():
            c1[w] = c1[np.where(w)[0][0]]
    new = [c for c in new if c['cc'] != 1]
    last = None
    for tt, v in zip(g1, c1):
        if v != last:
            new.append({'beat': round(float(tt), 4), 'cc': 1, 'value': int(v)}); last = v
# ---- 6. warm-up (as v4)
wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
assert wu[-1][2] + 0.4 < first11, first11
item['notes'] = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu] + item['notes']
new = [c for c in new if not (c['beat'] == 0.0 and c['cc'] in (1, 11, 21))]
new += [{'beat': 0.0, 'cc': 1, 'value': 60}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100}]
new.sort(key=lambda c: (c['beat'], c['cc']))
item['cc'] = new; item['name'] = a.track
P['summary']['v5'] = {'att_vel': a.att_vel, 'gain': a.gain, 'base': a.base, 'cc1_hold': a.cc1_hold, 'floor_db': a.floor_db,
                      'floors_raised': floors, 'narrow_dips': dips, 'att_fill': a.att_fill, 'filled': fills,
                      'attack_vel': {k: p['vel'] for k, p in enumerate(plan) if p['kind'] == 'attack'}, 'cc11_range': [int(cc11.min()), int(cc11.max())]}
P['plan'] = plan
json.dump(P, open(a.out, 'w'))
json.dump({'type': 'replace_midi', 'track': a.track, 'midi': [item]}, open(a.out.replace('.json', '_replace.json'), 'w'))
print(json.dumps(P['summary']['v5']))
