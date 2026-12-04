"""Correct reference onsets that are off from the reference's own pitch arrival (sso_v4.md, Bach b1-16).

usage: fix_ref_onsets.py FEAT.json ONSET.json OUT.json [--min-ms 30 --max-ms 150]
ONSET.json: onset_profile.py output containing a REF entry. A note whose REF pitch arrives between min and max ms
away from its table onset (|arr|; -300 ms artefacts = pitch already present are ignored) gets t += arr and the
previous note's dur adjusted so the table stays contiguous. Writes the corrected features (frames unchanged).
"""
import json, argparse
ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('onset'); ap.add_argument('out')
ap.add_argument('--min-ms', type=float, default=30); ap.add_argument('--max-ms', type=float, default=150)
a = ap.parse_args()
F = json.load(open(a.feat)); R = {o['i']: o for o in json.load(open(a.onset))['res']['REF']}
fixed = {}
for k, n in enumerate(F['notes']):
    ar = R.get(k, {}).get('arr_ms')
    if ar is not None and a.min_ms <= abs(ar) <= a.max_ms:
        n['t_table'] = n['t']; n['t'] = round(n['t'] + ar / 1000, 4); fixed[k] = ar
for k in range(len(F['notes']) - 1):
    n, m = F['notes'][k], F['notes'][k + 1]
    if k in fixed or (k + 1) in fixed:
        n['dur'] = round(max(0.02, m['t'] - n['t']), 4)
F['onset_fix'] = {'from': a.onset, 'notes_ms': fixed}
json.dump(F, open(a.out, 'w'))
print('fixed', len(fixed), fixed)
