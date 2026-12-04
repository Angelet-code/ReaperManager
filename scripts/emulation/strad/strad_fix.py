"""Stradivari Violin rules applied to a perform.py / perform_shorts.py output (notes only; CC curves untouched
except for a global time move in shorts mode). 25 nov 2026, see reference-audio/analysis/strad_reglas.md.

usage:
  strad_fix.py IN.json OUT.json --ref REF_FEAT.json virtuoso [--att-gap 0.10] [--safe-vel 100] [--fast-vel 110]
               [--soft-vel 90] [--fast-attack-s 0.15] [--rep-gap 0.01] [--rep-vel 110] [--rep-bc -0.03]
               [--force i=vel,...] [--offset 0]
  strad_fix.py IN.json OUT.json --ref REF_FEAT.json shorts [--min-gap 0.045] [--min-len 0.03] [--shift S] [--ks 38] [--vel V]
               [--cc1-floor 80 --models INSTRUMENTS.json --inst NAME] [--offset 0]

virtuoso (Virtuoso slot, KS 36): legato-safe velocities and real gaps before attacks.
  - In Virtuoso a note that the engine reads as legato (overlap, or a gap shorter than the legato window) with velocity
    >= 105 is a portamento. So: every attack gets a written gap >= --att-gap before it (the previous note is cut,
    never lengthened), and its velocity is --fast-vel (marcato) only when the reference attack is fast
    (attack_s <= --fast-attack-s); otherwise --soft-vel (sustain attack). If the gap cannot be made (previous note
    would get shorter than 60 % of its reference length), the attack keeps the short gap and drops to --safe-vel.
  - Slurs and rebows keep their velocity (60) and overlap: never >= 105.
  - Repeated notes: gap --rep-gap, velocity --rep-vel (same pitch cannot glide); --rep-bc -0.03 sends the Bow Change
    key 30 ms before the repeat: lab batch B gives a clear re-bow (-4..-7 dB dip, then +5 dB), without it the repeat
    barely re-articulates.
  - --force i=vel overrides one note's velocity (e.g. a deliberate portamento where the reference slides).
shorts (Detache/Staccato runs): every note ends >= --min-gap before the next note-on; --shift moves notes and CC
  together to a new anticipation (the input's shift is read from its plan); optional --ks replaces the keyswitch;
  --cc1-floor 80 --models instruments_violin_shorts.json --inst "STRAD DET" keeps CC1 >= 80 (soft Detache scoops)
  and writes the missing level as CC11 at the same instants.
Writes OUT.json in the input's format, with plan[k]['fix'] describing what changed.
"""
import json, argparse, copy

ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out'); ap.add_argument('--ref', required=True)
ap.add_argument('--offset', type=float, default=0.0)
sub = ap.add_subparsers(dest='mode', required=True)
v = sub.add_parser('virtuoso')
v.add_argument('--att-gap', type=float, default=0.10); v.add_argument('--safe-vel', type=int, default=100)
v.add_argument('--fast-vel', type=int, default=110); v.add_argument('--soft-vel', type=int, default=90)
v.add_argument('--fast-attack-s', type=float, default=0.15)
v.add_argument('--rep-gap', type=float, default=None); v.add_argument('--rep-vel', type=int, default=None)
v.add_argument('--rep-bc', type=float, default=None, help='Bow Change key (50) at repeat note-on + this (e.g. -0.03)')
v.add_argument('--bc-key', type=int, default=50)
v.add_argument('--min-keep', type=float, default=0.6, help='previous note keeps at least this share of its reference length')
v.add_argument('--force', default='')
s = sub.add_parser('shorts')
s.add_argument('--min-gap', type=float, default=0.045); s.add_argument('--shift', type=float, default=None)
s.add_argument('--ks', type=int, default=None); s.add_argument('--vel', type=int, default=None)
s.add_argument('--min-len', type=float, default=0.03, help='shortest note kept when making the gap (very short IOIs)')
s.add_argument('--cc1-floor', type=int, default=None, help='raise CC1 to this floor and make up the level with CC11')
s.add_argument('--models', default=None, help='instruments JSON with short.table (CC1 -> dB) for --cc1-floor')
s.add_argument('--inst', default=None)
a = ap.parse_args()

D = json.load(open(a.inp)); R = json.load(open(a.ref))['notes']
item = D['item']; plan = D['plan']
KS_MAX = 54
ks_notes = [n for n in item['notes'] if n['pitch'] <= KS_MAX]
mel = [n for n in item['notes'] if n['pitch'] > KS_MAX]
assert len(mel) == len(plan) == len(R), (len(mel), len(plan), len(R))
mel = [dict(n) for n in mel]

if a.mode == 'virtuoso':
    force = {int(k): int(x) for k, x in (p.split('=') for p in a.force.split(',') if p)}
    for k, (n, p) in enumerate(zip(mel, plan)):
        fix = []
        if p['kind'] == 'attack' and k > 0:
            prev = mel[k - 1]
            ref_len_prev = R[k - 1]['dur']
            want_off = n['beat'] - a.att_gap
            prev_off = prev['beat'] + prev['len']
            fast = (R[k].get('attack_s') or 0.2) <= a.fast_attack_s
            if prev_off > want_off:
                if want_off - prev['beat'] >= a.min_keep * ref_len_prev:
                    prev['len'] = round(want_off - prev['beat'], 4)
                    fix.append(f'prev cut to gap {a.att_gap:.3f}')
                    n['vel'] = a.fast_vel if fast else a.soft_vel
                else:
                    n['vel'] = min(a.safe_vel, a.soft_vel)
                    fix.append(f'no room for gap ({1000 * (n["beat"] - prev_off):.0f} ms): safe vel')
            else:
                n['vel'] = a.fast_vel if fast else a.soft_vel
                fix.append(f'gap ok ({1000 * (n["beat"] - prev_off):.0f} ms)')
        elif p['kind'] == 'repeat' and k > 0:
            if a.rep_gap is not None:
                mel[k - 1]['len'] = round(max(0.03, n['beat'] - a.rep_gap - mel[k - 1]['beat']), 4)
                fix.append(f'rep gap {a.rep_gap:.3f}')
            if a.rep_vel is not None:
                n['vel'] = a.rep_vel; fix.append(f'rep vel {a.rep_vel}')
            if a.rep_bc is not None:
                ks_notes.append({'pitch': a.bc_key, 'beat': round(n['beat'] + a.rep_bc, 4), 'len': 0.03, 'vel': 100})
                fix.append(f'bow change key at {1000 * a.rep_bc:+.0f} ms')
        elif p['kind'] in ('slur', 'rebow', 'port'):
            if n['vel'] >= 105:
                n['vel'] = a.safe_vel; fix.append('slur vel capped')
        if k in force:
            n['vel'] = force[k]; fix.append(f'forced vel {force[k]}')
        p['vel'] = n['vel']; p['fix'] = '; '.join(fix)
    # final guard: any note >= 105 must not be read as legato (overlap or gap < att_gap) unless forced
    for k in range(1, len(mel)):
        g = mel[k]['beat'] - (mel[k - 1]['beat'] + mel[k - 1]['len'])
        if mel[k]['vel'] >= 105 and g < a.att_gap - 1e-6 and k not in force and mel[k]['pitch'] != mel[k - 1]['pitch']:
            mel[k]['vel'] = a.safe_vel; plan[k]['vel'] = a.safe_vel
            plan[k]['fix'] = (plan[k].get('fix', '') + '; guard: safe vel').strip('; ')
    item['notes'] = sorted(ks_notes + mel, key=lambda n: n['beat'])
else:
    old_shift = plan[0].get('shift', 0.0)
    d = 0.0 if a.shift is None else old_shift - a.shift  # positive = later
    for n in mel:
        n['beat'] = round(n['beat'] + d, 4)
    for c in item.get('cc', []):
        c['beat'] = round(max(0.0, c['beat'] + d), 4)
    for k in range(len(mel) - 1):
        g = mel[k + 1]['beat'] - (mel[k]['beat'] + mel[k]['len'])
        if g < a.min_gap:
            mel[k]['len'] = round(max(a.min_len, mel[k + 1]['beat'] - a.min_gap - mel[k]['beat']), 4)
            plan[k]['fix'] = f'gap {1000 * g:.0f} -> {1000 * a.min_gap:.0f} ms'
    if a.vel is not None:
        for n in mel:
            n['vel'] = a.vel
    for p in plan:
        p['shift'] = a.shift if a.shift is not None else p.get('shift')
    if a.ks is not None:
        ks_notes = [dict(n, pitch=a.ks) for n in ks_notes] or [{'pitch': a.ks, 'beat': 0.1, 'len': 0.05, 'vel': 100}]
    if a.cc1_floor is not None:
        # Detache 16ths below CC1 80 scoop 40-90 ms and lose pitch (lab batches V/W); CC11 is a plain gain
        # (dB = 20 log10(CC11/127), measured) that leaves pitch clean. Keep the dynamic's level, move it to CC11.
        tab = json.load(open(a.models))[a.inst]['short']['table']
        tx = [p_[0] for p_ in tab]; ty = [p_[1] for p_ in tab]
        import numpy as np
        floor_db = float(np.interp(a.cc1_floor, tx, ty))
        out_cc = [c for c in item['cc'] if c['cc'] != 11]
        raised = 0
        for c in [c for c in out_cc if c['cc'] == 1]:
            v11 = 127
            if c['value'] < a.cc1_floor:
                v11 = int(round(127 * 10 ** ((float(np.interp(c['value'], tx, ty)) - floor_db) / 20)))
                c['value'] = a.cc1_floor; raised += 1
            out_cc.append({'beat': c['beat'], 'cc': 11, 'value': max(1, min(127, v11))})
        if not any(c['cc'] == 11 and c['beat'] <= 0.001 for c in out_cc):
            out_cc.append({'beat': 0.0, 'cc': 11, 'value': 127})
        item['cc'] = sorted(out_cc, key=lambda c: (c['beat'], c['cc']))
        print(f'cc1 floor {a.cc1_floor}: {raised} CC1 points raised, level moved to CC11')
    item['notes'] = sorted(ks_notes + mel, key=lambda n: n['beat'])
for k, n in enumerate(mel):
    plan[k]['on'] = n['beat']; plan[k]['off'] = round(n['beat'] + n['len'], 4)
json.dump(D, open(a.out, 'w'))
changed = [(p['i'], p.get('fix')) for p in plan if p.get('fix')]
print(a.mode, 'notes', len(mel), 'changed', len(changed))
for i, f in changed[:60]:
    print(f'  {i:3d}: {f}')
