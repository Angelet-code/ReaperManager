"""Write build_beat specs for an emulation project: a REF audio track + one track per generated performance.

usage: build_project.py PIECE_DIR GEN_DIR MODELS.json --ref AUDIO --ref-offset S --ref-len S [--tracks "A,B"] [--suffix ""]
Writes PIECE_DIR/build_main.json (REF + Kontakt tracks) and PIECE_DIR/build_swam_<n>.json (one SWAM track each:
SWAM must be loaded one plugin per command). Also PIECE_DIR/replace_<track>.json (replace_midi) for re-sends.
"""
import sys, os, json, argparse, re

ap = argparse.ArgumentParser()
ap.add_argument('piece'); ap.add_argument('gen'); ap.add_argument('models')
ap.add_argument('--ref'); ap.add_argument('--ref-offset', type=float, default=0); ap.add_argument('--ref-len', type=float)
ap.add_argument('--ref-start', type=float, default=0.0, help='project time where the reference item starts')
ap.add_argument('--tracks', default=None); ap.add_argument('--suffix', default='')
a = ap.parse_args()
models = json.load(open(a.models))
gen = {}
for f in sorted(os.listdir(a.gen)):
    if f.endswith('.json'):
        d = json.load(open(os.path.join(a.gen, f)))
        if 'item' in d:
            gen[d['track']] = d['item']
names = a.tracks.split(',') if a.tracks else list(gen)
main = {'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': []}
if a.ref:
    main['tracks'].append({'name': 'REF', 'items': [{'file': a.ref, 'bar': 1 + a.ref_start / 4, 'offset': a.ref_offset, 'length': a.ref_len, 'loop': False, 'name': 'REF'}]})
swams = []
for nm in names:
    it = dict(gen[nm]); it['cc_shape'] = 'linear'
    fx = {'patch': models[nm]['patch']} if models[nm].get('patch') else {'name': models[nm]['fxname']}
    spec = {'name': nm + a.suffix, 'fx': [fx], 'midi': [it]}
    (swams if 'SWAM' in (models[nm].get('patch') or models[nm].get('fxname', '')) else main['tracks']).append(spec)
    json.dump({'type': 'replace_midi', 'track': nm + a.suffix, 'midi': [it]}, open(os.path.join(a.piece, 'replace_' + re.sub(r'\W+', '_', nm + a.suffix) + '.json'), 'w'))
json.dump(main, open(os.path.join(a.piece, 'build_main.json'), 'w'))
for i, s in enumerate(swams):
    json.dump({'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': [s]}, open(os.path.join(a.piece, f'build_swam_{i}.json'), 'w'))
print('main tracks:', [t['name'] for t in main['tracks']], 'swam:', [s['name'] for s in swams])
