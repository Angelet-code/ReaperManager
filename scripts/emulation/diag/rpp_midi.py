"""Extract the MIDI that is actually inside each track of a REAPER .rpp (notes, CC, pitch bend, program).

usage: rpp_midi.py PROJECT.rpp [OUT.json] [--track NAME ...]
Assumes a constant-tempo project (the emulation study runs at 60 BPM, so 1 QN = 1 s); item POSITION is added.
Output: {track: {"items": [{"pos", "notes": [{"pitch","t","len","vel","ch"}], "cc": {num: [[t, v], ...]}, "pb": [[t, v]]}]}}
"""
import sys, json, re, argparse

ap = argparse.ArgumentParser()
ap.add_argument('rpp'); ap.add_argument('out', nargs='?')
ap.add_argument('--track', action='append')
a = ap.parse_args()

lines = open(a.rpp, encoding='utf-8', errors='replace').read().splitlines()
bpm = 60.0
for ln in lines:
    s = ln.strip()
    if s.startswith('TEMPO '):
        bpm = float(s.split()[1]); break
spq = 60.0 / bpm

res = {}
track = None; item_pos = 0.0; depth = 0; stack = []
in_src = False; ppq = 960; tick = 0; cur = None; open_notes = {}
in_x = False
for ln in lines:
    s = ln.strip()
    if s.startswith('<'):
        tag = s[1:].split()[0]
        stack.append(tag)
        if tag == 'TRACK':
            track = None
        if tag == 'ITEM':
            item_pos = 0.0
        if tag == 'SOURCE' and 'MIDI' in s:
            in_src = True; tick = 0; open_notes = {}
            cur = {'pos': item_pos, 'notes': [], 'cc': {}, 'pb': [], 'pc': []}
        if in_src and tag in ('X', 'x'):
            in_x = True
            parts = s[1:].split()
            tick += int(parts[1])
        continue
    if s == '>':
        tag = stack.pop() if stack else None
        if tag in ('X', 'x'):
            in_x = False
        elif tag == 'SOURCE' and in_src:
            in_src = False
            if track is not None and (not a.track or track in a.track):
                res.setdefault(track, {'items': []})['items'].append(cur)
        continue
    if not stack:
        continue
    if stack[-1] == 'TRACK' and s.startswith('NAME '):
        nm = s[5:].strip()
        track = nm[1:-1] if nm.startswith('"') else nm
    if stack[-1] == 'ITEM' and s.startswith('POSITION '):
        item_pos = float(s.split()[1])
    if in_src and not in_x:
        if s.startswith('HASDATA'):
            ppq = int(s.split()[2])
        elif s[:2] in ('E ', 'e '):
            p = s.split()
            tick += int(p[1])
            b = [int(h, 16) for h in p[2:5]]
            t = cur['pos'] + tick / ppq * spq
            st = b[0] & 0xF0; ch = b[0] & 0x0F
            if st == 0x90 and b[2] > 0:
                if (ch, b[1]) in open_notes:  # retrigger before note-off
                    n = open_notes.pop((ch, b[1])); n['len'] = round(t - n['t'], 5); n['retrig'] = True
                n = {'pitch': b[1], 't': round(t, 5), 'vel': b[2], 'ch': ch}
                open_notes[(ch, b[1])] = n; cur['notes'].append(n)
            elif st == 0x80 or (st == 0x90 and b[2] == 0):
                n = open_notes.pop((ch, b[1]), None)
                if n is not None:
                    n['len'] = round(t - n['t'], 5)
            elif st == 0xB0:
                cur['cc'].setdefault(str(b[1]), []).append([round(t, 5), b[2]])
            elif st == 0xE0:
                cur['pb'].append([round(t, 5), (b[2] << 7 | b[1]) - 8192])
            elif st == 0xC0:
                cur['pc'].append([round(t, 5), b[1]])
for tr in res.values():
    for it in tr['items']:
        it['notes'].sort(key=lambda n: n['t'])
out = json.dumps(res)
if a.out:
    open(a.out, 'w').write(out)
for k, v in res.items():
    for it in v['items']:
        print(f"{k!r}: pos {it['pos']} notes {len(it['notes'])} cc " + ', '.join(f"{c}:{len(p)}" for c, p in sorted(it['cc'].items(), key=lambda x: int(x[0]))) + f" pb {len(it['pb'])} pc {len(it['pc'])}")
