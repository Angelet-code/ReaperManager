"""Create the build_beat spec of an ensemble emulation project (REF audio + one track per mapped part).

usage: build_ensemble.py PIECE_DIR GEN_DIR MODELS.json MAP.json REF.wav REF_OFFSET REF_LEN OUT.json
Tracks whose model has 'fxname' (SWAM) are written to OUT_swam_<n>.json, one per file (load SWAM one at a time).
"""
import sys, os, json
piece, gen, models, mp, ref, roff, rlen, out = sys.argv[1:9]
M = json.load(open(models)); MP = json.load(open(mp))
main = [{'name': 'REF', 'items': [{'file': ref, 'bar': 1, 'offset': float(roff), 'length': float(rlen), 'loop': False, 'name': 'REF'}]}]
swam = []
for part, cfg in MP.items():
    f = os.path.join(gen, cfg['track'].replace(' ', '_') + '.json')
    if not os.path.exists(f):
        continue
    g = json.load(open(f)); m = M[cfg['model']]
    fx = {'patch': m['patch']} if m.get('patch') else {'name': m['fxname'], **({'params': m['params']} if m.get('params') else {})}
    spec = {'name': cfg['track'], 'fx': [fx], 'midi': [g['item']]}
    (swam if m.get('fxname') else main).append(spec)
json.dump({'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': main}, open(out, 'w'))
for i, s in enumerate(swam):
    json.dump({'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': [s]}, open(out.replace('.json', f'_swam_{i}.json'), 'w'))
print('main', [t['name'] for t in main], 'swam', [s['name'] for s in swam])
