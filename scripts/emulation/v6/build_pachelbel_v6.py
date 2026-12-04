"""Pachelbel SSO SVN v6 C (25 nov 2026). User after hearing v5: notes too short / split, "le falta aire" at the joins
(attack after a gap), vibrato too wide or missing, level jumps "que parecen bug", worst from bar 7. sso_v6.md.

Changes from v5 (build_pachelbel_v5.py):
  - notes: the score-corrected list (reference-audio/analysis/pachelbel_score_0_42.json, features
    pachelbel_feat_score_0_42.json): merged split notes, the missing A4 of bar 8, no B3 subharmonic blip;
  - joins from bar 7 (--fast-from): no gaps. Every transition is legato: bow-change legato (velocity 100, note-on
    0.075 s early) where the reference dips <= --rebow-db at the join, finger legato (velocity 60, 0.115 s) elsewhere;
    leaps are no longer separate attacks (lab join1: legato velocity 100 joins at -3.5 dB median, arrives +15 ms, no
    glide even for 7-12 st; an 80 ms gap gives -6.6 dB and down to -12);
  - vibrato per note: CC21 100 when the reference's vib_c (micro_compare.py on the reference) >= --vib-th cents, else
    30; switched 3 ms before a legato note-on (in the gap for an attack); no passage hold;
  - per-note arrival (--shift-corr) and level (--level-corr) corrections measured on a render (both deterministic);
  - kept from v5: attack velocity by type (only note 0 is an attack now), per-pitch CC11 step at the sounding change,
    start floor body - 3 dB, narrow -2.5 dB dip on the slow part's velocity-80 bow changes, warm-up.
usage: build_pachelbel_v6.py [--vib-th 8] [--rebow-db -3] [--shift-corr F.json] [--level-corr F.json] [--track ...] [--out ...]
"""
import json, os, sys, copy, subprocess, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('--vib-th', type=float, default=8.0); ap.add_argument('--rebow-db', type=float, default=-3.0)
ap.add_argument('--fast-from', type=float, default=24.0)
ap.add_argument('--all-rebow', action='store_true', help='every transition from bar 7 as bow-change legato')
ap.add_argument('--kinds', default='', help='"i=kind,..." per-note kind after the rule (render-measured choice)')
ap.add_argument('--shift-corr', default=None, help='JSON {note index: seconds to move the note-on EARLIER}')
ap.add_argument('--level-corr', default=None, help='JSON {note index: dB added to CC11 over the note}')
ap.add_argument('--join-fill', default='', help='"i=dB,..." raised-cosine CC11 lift over [change - 0.06, change + 0.08] '
                'at joins measured deeper than the reference')
ap.add_argument('--vib-notes', default='', help='"i=senza|vib,..." per-note vibrato zone after the threshold rule')
ap.add_argument('--no-join-hold', dest='join_hold', action='store_false')
ap.add_argument('--gain', type=float, default=0.6); ap.add_argument('--base', type=int, default=70)
ap.add_argument('--floor-db', type=float, default=3.0); ap.add_argument('--dip-db', type=float, default=-2.5)
ap.add_argument('--track', default='SSO SVN v6 C'); ap.add_argument('--out', default=PROJ + '/gen/v6/SSO_SVN_v6_C.json')
a = ap.parse_args()
os.makedirs(os.path.dirname(a.out), exist_ok=True)

FEAT = os.path.join(ROOT, 'reference-audio/analysis/pachelbel_feat_score_0_42.json')
F = json.load(open(FEAT)); notes = F['notes']
# reference vibrato as micro_compare.py measures it (the v6 target metric), replacing ref_features' vib_ext
MB = json.load(open(PROJ + '/meas/v6/micro_before.json'))
ref_vib = {o['i']: o.get('vib_c') for o in MB['res']['REF']}
for k, n in enumerate(notes):
    n['vib_ext_rf'] = n.get('vib_ext'); n['vib_ext'] = ref_vib.get(k)
feat_v6 = os.path.join(os.path.dirname(a.out), 'feat_v6.json')
json.dump(F, open(feat_v6, 'w'))

cal = json.load(open(PROJ + '/meas/v4/cal1.json'))
lvl = {int(p): v['A'][0] for p, v in cal.items() if 'A' in v}
mean_notes = float(np.mean([lvl[n['pitch']] for n in notes]))
pitch_db = {p: -a.gain * (v - mean_notes) for p, v in lvl.items()}

models = json.load(open(os.path.join(EMU, 'instruments_sso_v2.json')))
M = copy.deepcopy(models['SSO Solo Violin'])
M['mic_timing']['close']['attack_min_gap'] = 0.08
M.setdefault('mic_expr', {})['close'] = {'base': a.base, 'min': 25}
M['fast']['close'].update({'leap_st': 99, 'vib': ''})
M['vib']['min_note_s_for_flip'] = 0.0; M['vib']['hysteresis_cents'] = 0.0
for z in M['vib']['zones']:
    if z['name'] == 'vib':
        z['min_ref_cents'] = a.vib_th
mpath = os.path.join(HERE, 'instruments_sso_v6.json')
json.dump({'SSO Solo Violin v6 Pachelbel': M}, open(mpath, 'w'), indent=1)

# transition kinds from bar 7: legato only; bow change where the reference dips at the join
ov = {}
for k, n in enumerate(notes):
    if k == 0 or n['t'] < a.fast_from or n['pitch'] == notes[k - 1]['pitch']:
        continue
    dip = (n.get('trans') or {}).get('dip_db', 0.0)
    ov[k] = 'rebow' if (a.all_rebow or dip <= a.rebow_db) else 'slur'
for kv in filter(None, a.kinds.split(',')):
    i, kk = kv.split('='); ov[int(i)] = kk
raw = a.out.replace('.json', '_raw.json')
cmd = [sys.executable, os.path.join(EMU, 'perform_sso.py'), feat_v6, mpath, 'SSO Solo Violin v6 Pachelbel', raw,
       '--track', a.track, '--mic', 'close', '--fast-range', f'{a.fast_from}:42.5', '--rebow-dip-db', '0',
       '--kind-override', ','.join(f'{k}={v}' for k, v in sorted(ov.items()))]
print(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip())
P = json.load(open(raw)); item = P['item']; plan = P['plan']

VT = {64: 80, 66: 100, 67: 100, 71: 100}
for k, p in enumerate(plan):
    if p['kind'] == 'attack':
        p['vel'] = int(VT.get(p['pitch'], 60)); p['shift'] = 0.02; p['on'] = p['ref_t'] - 0.02
SC = {int(k): float(v) for k, v in json.load(open(a.shift_corr)).items()} if a.shift_corr else {}
LC = {int(k): float(v) for k, v in json.load(open(a.level_corr)).items()} if a.level_corr else {}
for k, v in SC.items():
    plan[k]['on'] -= v; plan[k]['shift_corr'] = v
OVL = 0.06
for k, p in enumerate(plan):  # note-offs again (legato overlap / attack gap after the re-timing)
    if k + 1 < len(plan):
        q = plan[k + 1]
        if q['kind'] in ('slur', 'rebow'):
            p['off'] = q['on'] + OVL
        elif q['kind'] == 'attack':
            p['off'] = min(p['off'], q['on'] - 0.08)
    p['off'] = max(p['off'], p['on'] + 0.05)
item['notes'] = [{'pitch': p['pitch'], 'beat': round(p['on'], 4), 'len': round(p['off'] - p['on'], 4), 'vel': p['vel']} for p in plan]

# ---- CC11 as a dB curve on a 10 ms grid
G = 0.01
cc = item['cc']
t11 = np.array([c['beat'] for c in cc if c['cc'] == 11]); v11 = np.array([c['value'] for c in cc if c['cc'] == 11], float)
o = np.argsort(t11, kind='stable'); t11, v11 = t11[o], v11[o]
g = np.arange(0.0, max(t11.max(), plan[-1]['off']) + 0.5, G)
e = 20 * np.log10(np.maximum(v11[np.clip(np.searchsorted(t11, g, side='right') - 1, 0, None)], 1) / 127)
chg = [(p['on'] - 0.005) if p['kind'] in ('attack', 'repeat') else (p['ref_t'] - 0.01) for p in plan]
pd = np.zeros_like(g)
offs = [pitch_db[p['pitch']] + LC.get(k, 0.0) for k, p in enumerate(plan)]
for k, p in enumerate(plan):
    pd[g >= chg[k]] = offs[k]
pd[g < chg[0]] = offs[0]
# legato joins: hold the higher of the two offsets over [change - 0.06, change + 0.08] (an up-step lands before the
# transition trough, a down-step after it; v6b: a down-step at the change deepened the join by 1-2 dB)
for k, p in enumerate(plan):
    if k and p['kind'] in ('slur', 'rebow') and a.join_hold:
        w = (g >= chg[k] - 0.06) & (g < chg[k] + 0.08)
        pd[w] = max(offs[k - 1], offs[k])
e = e + pd
JF = {int(kv.split('=')[0]): float(kv.split('=')[1]) for kv in filter(None, a.join_fill.split(','))}
for k, db in JF.items():
    w = (g >= chg[k] - 0.06) & (g <= chg[k] + 0.08)
    e[w] += db * 0.5 * (1 - np.cos(2 * np.pi * (g[w] - chg[k] + 0.06) / 0.14))
floors = []
for k, p in enumerate(plan):
    s = chg[k]; s1 = chg[k + 1] if k + 1 < len(plan) else p['off']
    wb = (g >= s + 0.10) & (g <= min(s1 - 0.02, s + 0.8))
    if wb.sum() < 3:
        continue
    fl = float(np.percentile(e[wb], 80)) - a.floor_db
    j = np.searchsorted(g, s); raised = 0.0
    while j < len(g) and g[j] < s1 - 0.02 and e[j] < fl:
        raised = max(raised, fl - e[j]); e[j] = fl; j += 1
    if raised > 0.05:
        floors.append((k, round(raised, 1)))
dips = []
for k, p in enumerate(plan):
    if p['kind'] == 'rebow' and not p.get('fast') and a.dip_db:
        w = (g >= chg[k] - 0.05) & (g < chg[k] - 0.01)
        e[w] += a.dip_db; dips.append(k)
first11 = t11[1] if len(t11) > 1 and t11[0] == 0.0 else t11[0]
cc11 = np.clip(np.round(127 * 10 ** (e / 20)), 25, 127)
new = [c for c in cc if c['cc'] not in (11, 21)]
last = None
for tt, v in zip(g, cc11):
    if tt < first11:
        continue
    if v != last:
        new.append({'beat': round(float(tt), 4), 'cc': 11, 'value': int(v)}); last = v
# ---- CC21 per note, rebuilt after the re-timing: 3 ms before a legato note-on, in the gap before an attack
ZV = {z['name']: z['value'] for z in M['vib']['zones']}
for kv in filter(None, a.vib_notes.split(',')):
    i, z = kv.split('='); plan[int(i)]['vib'] = z
cur = None
for k, p in enumerate(plan):
    if p['vib'] == cur:
        continue
    if k == 0:
        tc = p['on'] - 0.5
    elif p['kind'] == 'attack':
        tc = max(plan[k - 1]['off'] + 0.01, p['on'] - 0.08)
    else:
        tc = p['on'] - 0.003
    new.append({'beat': round(max(1.5, tc), 4), 'cc': 21, 'value': ZV[p['vib']]}); cur = p['vib']
wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
      (76, 0.98, 1.12, 60)]
assert wu[-1][2] + 0.4 < first11, first11
item['notes'] = [{'pitch': q, 'beat': on, 'len': round(off - on, 4), 'vel': v} for q, on, off, v in wu] + item['notes']
new = [c for c in new if not (c['beat'] == 0.0 and c['cc'] in (1, 11, 21))]
new += [{'beat': 0.0, 'cc': 1, 'value': 60}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100}]
new.sort(key=lambda c: (c['beat'], c['cc']))
item['cc'] = new; item['name'] = a.track
P['summary']['v6'] = {'vib_th': a.vib_th, 'rebow_db': a.rebow_db, 'all_rebow': a.all_rebow, 'overrides': ov,
                      'kinds': {kk: sum(1 for p in plan if p['kind'] == kk) for kk in ('attack', 'slur', 'rebow', 'repeat')},
                      'vib': ''.join('V' if p['vib'] == 'vib' else '-' for p in plan), 'floors_raised': floors,
                      'narrow_dips': dips, 'shift_corr': SC, 'level_corr': LC, 'join_fill': JF, 'cc11_range': [int(cc11.min()), int(cc11.max())]}
P['plan'] = plan
json.dump(P, open(a.out, 'w'))
json.dump({'type': 'replace_midi', 'track': a.track, 'midi': [item]}, open(a.out.replace('.json', '_replace.json'), 'w'))
print(json.dumps(P['summary']['v6']))
for k, p in enumerate(plan):
    print(k, p['pitch'], p['kind'], p['vel'], p['vib'], round(p['ref_t'], 2), round(p['on'], 3), round(p['off'], 3), 'fast' if p.get('fast') else '')
