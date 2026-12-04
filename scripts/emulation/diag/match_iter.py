"""Which generated iteration (gen/<it>/<TRACK>.json) is the MIDI currently inside each RPP track?

usage: match_iter.py RPP_MIDI.json PIECE_DIR
"""
import sys, json, glob, os
import numpy as np

R = json.load(open(sys.argv[1])); P = sys.argv[2]
for tr, v in R.items():
    it = v['items'][0]
    rn = it['notes']
    u = tr.replace(' ', '_')
    best = []
    for f in sorted(glob.glob(os.path.join(P, 'gen', '*', u + '.json'))):
        g = json.load(open(f))['item']
        gn = g['notes']
        if len(gn) != len(rn):
            best.append((99, f, 'n%d' % len(gn))); continue
        dt = max(abs(a['t'] - b['beat']) for a, b in zip(rn, gn))
        dv = sum(a['vel'] != b['vel'] for a, b in zip(rn, gn))
        c1 = [c for c in g['cc'] if c['cc'] == 1]
        r1 = it['cc'].get('1', [])
        dc = abs(len(c1) - len(r1))
        if len(c1) == len(r1):
            dc = max(abs(a[1] - b['value']) for a, b in zip(r1, c1))
        best.append((dt + dv + dc, f, f'dt {dt:.4f} dvel {dv} cc1 {dc}'))
    best.sort(key=lambda x: x[0])
    print(tr, '->', [(os.path.basename(os.path.dirname(b[1])), b[2]) for b in best[:3]])
