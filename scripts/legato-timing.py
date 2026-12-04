"""Re-time SSO Performance legato and tame phrase-start spikes on an item's active take (appends a new active take).

usage: legato-timing.py ITEM_CHUNK.txt OUT.txt POS_QN PROJECT.rpp LABEL [EXCL_LO EXCL_HI]

By ear (Nov 2026, El cielo de abajo, VLN1 LEG): the generator anticipated slurs by ~110 ms (an assumed value) and
phrase attacks by ~57 ms, so slurred notes rushed. A slur transition is heard at its note-on: a soft slur
(vel < 76) moves 60 ms later and a firm bow-change slur (vel >= 76) 100 ms later; the previous note's end moves with
it (the overlap stays) and nearby CC is warped along. A short phrase-start note (vel < 20, <= 1.5 beats) is capped
at the loudest CC of the note it leads into (+3): the generator gave some phrase starts a spike that sounded too
loud. Notes inside [EXCL_LO, EXCL_HI] QN are left as they are (a passage already fixed by hand).
Env SOFT_MS / FIRM_MS override the shifts; INCL_LO / INCL_HI limit re-timing to that QN range (a second pass).
"""
import sys, re, uuid, bisect

src, dst, pos_qn, rpp, label = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4], sys.argv[5]
excl = (float(sys.argv[6]), float(sys.argv[7])) if len(sys.argv) > 7 else None
import os
SOFT_MS, FIRM_MS, FIRM_VEL = float(os.environ.get('SOFT_MS', 60)), float(os.environ.get('FIRM_MS', 100)), 76
incl = (float(os.environ['INCL_LO']), float(os.environ['INCL_HI'])) if os.environ.get('INCL_LO') else None   # only re-time here

# tempo map: BPM as a function of QN (TEMPOENVEX points: time bpm shape; shape 0 = linear ramp, 1 = square)
R = open(rpp, encoding='utf-8', errors='replace').read().split('\n')
t0 = next(i for i, x in enumerate(R) if x.strip() == '<TEMPOENVEX')
pts = []
for x in R[t0 + 1:]:
    if x.strip() == '>': break
    p = x.split()
    if p[0] == 'PT': pts.append((float(p[1]), float(p[2]), int(p[3]) if len(p) > 3 else 1))
if not pts:
    tp = next(x for x in R if x.strip().startswith('TEMPO ')).split(); pts = [(0.0, float(tp[1]), 1)]
qmap = []; q = 0.0; step = 0.01
for k, (ta, ba, sh) in enumerate(pts):
    tb = pts[k + 1][0] if k + 1 < len(pts) else ta + 1e6
    if k == 0 and ta > 0: q += ta * ba / 60
    t = ta
    while t < tb and (k + 1 < len(pts) or t < ta + 3600 * 3):
        bb = pts[k + 1][1] if k + 1 < len(pts) and sh == 0 else ba
        b = ba + (bb - ba) * (t - ta) / (tb - ta) if sh == 0 and k + 1 < len(pts) else ba
        qmap.append((q, b)); q += b / 60 * step; t += step
qkeys = [x[0] for x in qmap]
bpm_at = lambda qq: qmap[max(0, bisect.bisect_right(qkeys, qq) - 1)][1]

L = open(src).read().split('\n')
s = max(i for i, x in enumerate(L) if x == '<SOURCE MIDI'); e = next(i for i in range(s, len(L)) if L[i] == '>')
ev = []; t = 0; head = []; tail = []; i = s + 1
while i < e:
    p = L[i].split()
    if p and p[0] in ('E', 'e'):
        t += int(p[1]); sh = None
        if i + 1 < e and L[i + 1].startswith('ENV'): sh = L[i + 1]; i += 1
        ev.append([t, int(p[2], 16), int(p[3], 16), int(p[4], 16), sh])
    elif not ev: head.append(L[i])
    else: tail.append(L[i])
    i += 1
end_evt = ev.pop()
TPQ = int(next(h for h in head if h.startswith('HASDATA')).split()[2])
qn = lambda tk: pos_qn + tk / TPQ
ons = {}; notes = []
for x in ev:
    if x[1] & 0xF0 == 0x90 and x[3] > 0: ons.setdefault(x[2], []).append(x)
    elif x[1] & 0xF0 in (0x80, 0x90) and ons.get(x[2]): notes.append([ons[x[2]].pop(0), x])
notes.sort(key=lambda n: n[0][0])
ccs = [x for x in ev if x[1] == 0xB0 and x[2] in (1, 11, 21)]
orig = {id(n[0]): (n[0][0], n[1][0]) for n in notes}
moved = capped = 0
for k, (on, off) in enumerate(notes):
    q0 = qn(on[0])
    if excl and excl[0] <= q0 <= excl[1]: continue
    if incl and not (incl[0] <= q0 <= incl[1]): continue
    if on[3] < 20:
        if k + 1 < len(notes) and (off[0] - on[0]) / TPQ <= 1.5:
            nx_on, nx_off = notes[k + 1][0][0], notes[k + 1][1][0]
            for num in (1, 11):
                inside = [x[3] for x in ccs if x[2] == num and nx_on <= x[0] <= nx_off]
                if not inside: continue
                cap = max(inside) + 3
                for x in ccs:
                    if x[2] == num and on[0] <= x[0] < nx_on and x[3] > cap: x[3] = cap; capped += 1
        continue
    if k and notes[k - 1][1][0] <= on[0] and os.environ.get('REATTACK'):
        # a note re-attacked inside a phrase (short gap) that the generator anticipated like a slur (~110 ms):
        # bring it to the attack anticipation (~55 ms), as the phrase starts (heard as rushing, «En la azotea»)
        gap = (on[0] - notes[k - 1][1][0]) / TPQ
        grid = round(q0 * 4) / 4; early = (grid - q0) * 60000 / bpm_at(q0)
        if gap < 0.3 and 80 < early < 140:
            on[0] += round((early - 55) / 60000 * bpm_at(q0) * TPQ); moved += 1
        continue
    if not (k and notes[k - 1][1][0] > on[0]): continue        # not slurred in
    ms = FIRM_MS if on[3] >= FIRM_VEL else SOFT_MS
    if not ms: continue
    D = round(ms / 60000 * bpm_at(q0) * TPQ)
    D = min(D, (off[0] - on[0]) // 2)
    if D <= 0: continue
    W = max(TPQ // 4, 2 * D); c = on[0]
    for x in ccs:
        if abs(x[0] - c) < W: x[0] += round(D * (1 - abs(x[0] - c) / W))
    on[0] += D; notes[k - 1][1][0] = max(notes[k - 1][1][0] + D, on[0] + 1); moved += 1
ev.sort(key=lambda x: (x[0], 0 if x[1] == 0xB0 else (1 if x[1] & 0xF0 == 0x80 or (x[1] & 0xF0 == 0x90 and x[3] == 0) else 2)))
out = []; last = 0
for tt, st, a, b, sh in ev + [end_evt]:
    out.append(f"E {tt - last} {st:02x} {a:02x} {b:02x}"); last = tt
    if sh: out.append(sh)
newsrc = ['<SOURCE MIDI'] + [h for h in head if not h.startswith('POOLEDEVTS')] + out + \
         [re.sub(r'\{.*\}', '{%s}' % str(uuid.uuid4()).upper(), x) if x.startswith('GUID') else x for x in tail] + ['>']
name = next(x for x in L if x.startswith('NAME ')).split('"')[1].replace(' (A original)', '')
lines = [('TAKE' if x.startswith('TAKE SEL') else x) for x in L]
close = len(lines) - 1
while lines[close] != '>': close -= 1
take = ['TAKE SEL', f'NAME "{name} ({label})"', 'VOLPAN 1 0 1 -1', 'SOFFS 0 0',
        'PLAYRATE 1 1 0 -1 0 0.0025', 'CHANMODE 0', 'GUID {%s}' % str(uuid.uuid4()).upper()] + newsrc
open(dst, 'w', newline='\n').write('\n'.join(lines[:close] + take + lines[close:]))
import json
print(json.dumps({'item': name, 'notes': len(notes), 'moved': moved, 'capped_points': capped}))
