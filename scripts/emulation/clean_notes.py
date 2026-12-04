"""Clean a transcribe_mono.py note list: glide fragments -> next note, isolated outliers dropped,
same-pitch splits merged unless the level dips (re-bow / re-tongue).

usage: clean_notes.py RAW.json OUT.json [--t0 S --t1 S] [--frag-ms 90] [--rebow-db 5]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('raw'); ap.add_argument('out')
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=1e9)
ap.add_argument('--frag-ms', type=float, default=90); ap.add_argument('--rebow-db', type=float, default=5)
a = ap.parse_args()
d = json.load(open(a.raw))
ft = np.array(d['frames']['t']); fdb = np.array(d['frames']['db'])
N = [dict(n) for n in d['notes'] if a.t0 <= n['t'] < a.t1]
frag = a.frag_ms / 1000

changed = True
while changed:
    changed = False
    for i, n in enumerate(N):
        if n['dur'] >= frag:
            continue
        prv = N[i - 1] if i > 0 else None; nxt = N[i + 1] if i + 1 < len(N) else None
        if nxt and nxt['t'] - (n['t'] + n['dur']) < 0.03 and (abs(n['pitch'] - nxt['pitch']) <= 2 or (prv and min(prv['pitch'], nxt['pitch']) <= n['pitch'] <= max(prv['pitch'], nxt['pitch']))):
            nxt['dur'] += nxt['t'] - n['t']; nxt['t'] = n['t']; nxt['glide_in'] = True
        elif prv:
            prv['dur'] = n['t'] + n['dur'] - prv['t']
        N.pop(i); changed = True; break

out = []
for n in N:
    if out and n['pitch'] == out[-1]['pitch'] and n['t'] - (out[-1]['t'] + out[-1]['dur']) < 0.03:
        i = np.argmin(abs(ft - n['t']))
        dip = fdb[i - 8:i + 9].min() - max(fdb[i - 40:i - 12].mean(), fdb[i + 12:i + 40].mean())
        if dip > -a.rebow_db:
            out[-1]['dur'] = n['t'] + n['dur'] - out[-1]['t']; continue
        n['rebow'] = True
    out.append(n)
json.dump({'source': a.raw, 'notes': out}, open(a.out, 'w'), indent=0)
names = 'C C# D D# E F F# G G# A A# B'.split()
print(len(out), 'notes:', ' '.join(f"{names[n['pitch'] % 12]}{n['pitch'] // 12 - 1}{'*' if n.get('rebow') else ''}/{n['dur']:.2f}" for n in out))
