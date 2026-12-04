"""Pachelbel SSO SVN v4 C (25 nov 2026, reference-audio/analysis/sso_v4.md).

v4 C = v3 C (Close timing, fast passage 24-42.5 s, note 46 rebow) plus:
  1. per-pitch level: CC11 offset = -GAIN * (sample level of that pitch - mean over the piece's notes), from the
     Close calibration render (block A: separate attacks, vibrato, CC1 60; meas/v4/cal1.json). perform_sso.py
     applies it per sounding note window (expr.pitch_db). CC11 base lowered 90 -> 76 for headroom (fader -2 -> -0.5).
  2. notes where the reference separates (gap >= 50 ms and a deep dip the legato could not give in v3 C: 21, 37, 49)
     are attacks (velocity 30, anticipation 0.02 s) after a written gap of 0.08 s (0.12 'picado' overshot the dip).
     Every attack in the Close model keeps >= 0.08 s (legato overlap of the patch = 55 ms).
  3. warm-up before the music: 6 notes (attack, slur 60, bowed 80, bowed 100, repeat, slur) at 0.02-1.12 s, CC11 = 0, so
     the first legatos after loading the project (glitched: +26..+220 ms, junk pitch) are not part of the music.
usage: build_pachelbel_v4.py [--gain 0.6] [--no-warmup] [--out-tag v4]
"""
import json, os, sys, copy, subprocess, argparse
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); EMU = os.path.dirname(HERE); ROOT = os.path.dirname(os.path.dirname(EMU))
PROJ = 'A:/CERBATANA/Ableton/2026-11-25 Emulacion referencias/01 Pachelbel'
ap = argparse.ArgumentParser()
ap.add_argument('--gain', type=float, default=0.6); ap.add_argument('--no-warmup', action='store_true')
ap.add_argument('--base', type=int, default=76); ap.add_argument('--track', default='SSO SVN v4 C')
ap.add_argument('--out', default=PROJ + '/gen/v4/SSO_SVN_v4_C.json')
a = ap.parse_args()

FEAT = os.path.join(ROOT, 'reference-audio/analysis/pachelbel_feat_0_42.json')
cal = json.load(open(PROJ + '/meas/v4/cal1.json'))
notes = json.load(open(FEAT))['notes']
lvl = {int(p): v['A'][0] for p, v in cal.items() if 'A' in v}
mean_notes = float(np.mean([lvl[n['pitch']] for n in notes]))
pitch_db = {str(p): round(-a.gain * (v - mean_notes), 2) for p, v in sorted(lvl.items())}

models = json.load(open(os.path.join(EMU, 'instruments_sso_v2.json')))
M = copy.deepcopy(models['SSO Solo Violin'])
M['mic_timing']['close']['attack_min_gap'] = 0.08
M.setdefault('mic_expr', {})['close'] = {'base': a.base, 'min': 25, 'pitch_db': pitch_db}
M['_v4_doc'] = ('v4 (sso_v4.md): Close attacks keep >= 0.08 s written gap (patch legato overlap 55 ms); CC11 base 76; '
                f'pitch_db = -{a.gain} x (Close sample level per pitch - mean over the piece notes), calibration '
                'renders/v4cal1 (separate attacks, vibrato, CC1 60, CC11 100).')
M['_v4_pitch_level_close_db'] = {str(p): v for p, v in sorted(lvl.items())}
mpath = os.path.join(HERE, 'instruments_sso_v4.json')
allm = json.load(open(mpath)) if os.path.exists(mpath) else {}
allm['SSO Solo Violin v4 Pachelbel'] = M
json.dump(allm, open(mpath, 'w'), indent=1)

raw = a.out.replace('.json', '_raw.json')
cmd = [sys.executable, os.path.join(EMU, 'perform_sso.py'), FEAT, mpath, 'SSO Solo Violin v4 Pachelbel', raw,
       '--track', a.track, '--mic', 'close', '--fast-range', '24.0:42.5',
       '--kind-override', '46=rebow,21=attack,37=attack,49=attack']
print(subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip())
P = json.load(open(raw))
item = P['item']; plan = P['plan']
# picado gaps (0.12 s) before 37 and 49: shorten the previous note
GAPS = {21: 0.08, 37: 0.08, 49: 0.08}  # 0.12 ('picado') tested first: dips 2-6 dB deeper than the reference
by_on = {round(p['on'], 4): k for k, p in enumerate(plan)}
for k, g in GAPS.items():
    q = plan[k - 1]; p = plan[k]
    q['off'] = min(q['off'], p['on'] - g)
    for n in item['notes']:
        if n['pitch'] == q['pitch'] and abs(n['beat'] - round(q['on'], 4)) < 1e-6:
            n['len'] = round(q['off'] - q['on'], 4)
    p['gap_written'] = round(p['on'] - q['off'], 3)
# warm-up (silent, CC11 0)
if not a.no_warmup:
    first_cc = min(c['beat'] for c in item['cc'] if c['cc'] == 11)
    # attack, slur 60, bowed 80, bowed 100, repeat 40 (gap 50 ms), slur 60: every transition kind of the piece
    wu = [(69, 0.02, 0.28, 30), (71, 0.22, 0.48, 60), (73, 0.42, 0.68, 80), (74, 0.62, 0.82, 100), (74, 0.87, 1.04, 40),
          (76, 0.98, 1.12, 60)]
    assert wu[-1][2] + 0.4 < first_cc, first_cc
    item['notes'] = [{'pitch': p, 'beat': on, 'len': round(off - on, 4), 'vel': v} for p, on, off, v in wu] + item['notes']
    item['cc'] = [c for c in item['cc'] if not (c['beat'] == 0.0 and c['cc'] in (1, 11, 21))]
    item['cc'] += [{'beat': 0.0, 'cc': 1, 'value': 60}, {'beat': 0.0, 'cc': 11, 'value': 0}, {'beat': 0.0, 'cc': 21, 'value': 100}]
    item['cc'].sort(key=lambda c: (c['beat'], c['cc']))
    P['warmup'] = {'notes': wu, 'cc11_zero_until': first_cc}
P['summary']['v4'] = {'gain': a.gain, 'base': a.base, 'pitch_db_used': {str(n['pitch']): pitch_db[str(n['pitch'])] for n in notes},
                      'gaps': GAPS, 'warmup': not a.no_warmup}
json.dump(P, open(a.out, 'w'))
json.dump({'type': 'replace_midi', 'track': a.track, 'midi': [item]}, open(a.out.replace('.json', '_replace.json'), 'w'))
gaps = [round(1000 * (plan[k]['on'] - plan[k - 1]['off'])) for k in range(1, len(plan))]
bad = [(k + 1, g) for k, g in enumerate(gaps) if 0 <= g < 60 and plan[k + 1]['pitch'] != plan[k]['pitch']]
print('pitch_db used:', P['summary']['v4']['pitch_db_used'])
print('written gaps between different pitches in 0..60 ms (would legato):', bad)
print('attack gaps:', [(k, plan[k].get('gap_written', g)) for k, g in [(k + 1, gaps[k]) for k in range(len(gaps))] if plan[k]['kind'] == 'attack'])
