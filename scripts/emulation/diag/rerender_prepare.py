"""Write a temporary copy of an emulation .rpp for a clean re-render: identical bytes except that every
instrument track (all but KEEP, default REF) gets MUTESOLO 0 0 0, i.e. the mute/solo state the stems had
when they were first rendered. The original project is never opened or saved.

usage: rerender_prepare.py PROJECT.rpp OUT.rpp [--keep REF]
"""
import sys, re, argparse

ap = argparse.ArgumentParser()
ap.add_argument('rpp'); ap.add_argument('out'); ap.add_argument('--keep', action='append', default=None)
a = ap.parse_args()
keep = set(a.keep or ['REF'])
raw = open(a.rpp, 'rb').read()
nl = b'\r\n' if b'\r\n' in raw[:4000] else b'\n'
lines = raw.split(nl)
track_depth = None; depth = 0; name = None; done = False; changed = []
for i, ln in enumerate(lines):
    s = ln.strip()
    if s.startswith(b'<'):
        depth += 1
        if s.startswith(b'<TRACK'):
            track_depth = depth; name = None; done = False
        continue
    if s == b'>':
        if depth == track_depth: track_depth = None
        depth -= 1; continue
    if track_depth is not None and depth == track_depth:
        if s.startswith(b'NAME ') and name is None:
            name = s[5:].decode('utf-8', 'replace').strip('"')
        elif s.startswith(b'MUTESOLO ') and not done:
            done = True
            if name not in keep and s != b'MUTESOLO 0 0 0':
                indent = ln[:len(ln) - len(ln.lstrip())]
                changed.append((name, s.decode()))
                lines[i] = indent + b'MUTESOLO 0 0 0'
open(a.out, 'wb').write(nl.join(lines))
for n, old in changed: print(f'{n}: {old} -> MUTESOLO 0 0 0')
print('wrote', a.out)
