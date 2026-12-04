"""Phrase SSO wind/brass Performance-legato lines like a player (reference: a trumpet soloist measured Nov 2026,
memory wind-phrasing-reference).

usage: wind-phrasing.py ITEM_CHUNK.txt OUT.txt POS_QN PROJECT.rpp [--vibrato]

- Phrases = runs of overlapping notes (a gap or a velocity < 20 starts one).
- Breath: a phrase longer than ~12 s gets a breath every ~8 s, taken from the end of a note >= 1 beat (250-600 ms,
  ~35 % of that note); the next note becomes a soft attack (vel 10). The player breathed this way where the score had
  no rest.
- Note shapes on CC1 and CC11 (1:1, on top of the passage's own dynamics, widened x1.3 around their local mean):
  phrase start enters ~18 low and grows; a slurred note enters ~8 low and peaks late (85 %), growing into the next;
  the phrase-final note peaks at ~45 % and fades ~30 before the breath. Short notes get proportionally less.
- A short phrase-start note is capped at the loudest CC of the note it leads into (generator spikes).
- --swam: SWAM modeled instrument: only CC11 is shaped (CC1 is vibrato depth), phrases split on gaps >= 0.4 beat
  (tongued notes stay in the phrase), a breath attack gets velocity 64 (attack hardness); no legato-timing needed.
- --vibrato: delayed vibrato on notes >= 1.5 beats (CC21 flat for the first 40 %, then +15 by the end).
The item's first take is the base; the new take «(W fraseo vientos)» is appended and made active.
"""
import sys, re, json, math, uuid, bisect

src, dst, pos_qn, rpp = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
vibrato = '--vibrato' in sys.argv
swam = '--swam' in sys.argv      # modeled (SWAM): CC11 = breath/dynamics, CC1 = vibrato depth, velocity = attack/portamento

R = open(rpp, encoding='utf-8', errors='replace').read().split('\n')
t0 = next(i for i, x in enumerate(R) if x.strip() == '<TEMPOENVEX')
pts = []
for x in R[t0 + 1:]:
    if x.strip() == '>': break
    p = x.split()
    if p[0] == 'PT': pts.append((float(p[1]), float(p[2]), int(p[3]) if len(p) > 3 else 1))
qmap = []; q = 0.0; step = 0.01
for k, (ta, ba, sh) in enumerate(pts):
    tb = pts[k + 1][0] if k + 1 < len(pts) else ta + 3600 * 3
    t = ta
    while t < tb:
        b = ba + (pts[k + 1][1] - ba) * (t - ta) / (tb - ta) if sh == 0 and k + 1 < len(pts) else ba
        qmap.append((q, b)); q += b / 60 * step; t += step
qkeys = [x[0] for x in qmap]
bpm_at = lambda qq: qmap[max(0, bisect.bisect_right(qkeys, qq) - 1)][1]

L = open(src).read().split('\n')
s = L.index('<SOURCE MIDI'); e = next(i for i in range(s, len(L)) if L[i] == '>')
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
sec = lambda tk: 60 / bpm_at(qn(tk)) / TPQ          # seconds per tick here

ons = {}; notes = []
for x in ev:
    if x[1] & 0xF0 == 0x90 and x[3] > 0: ons.setdefault(x[2], []).append(x)
    elif x[1] & 0xF0 in (0x80, 0x90) and ons.get(x[2]): notes.append([ons[x[2]].pop(0), x])
notes.sort(key=lambda n: (n[0][0], n[0][2]))
dur = lambda n: (n[1][0] - n[0][0]) / TPQ

def curve(num, default):
    pts = [(x[0], x[3]) for x in ev if x[1] == 0xB0 and x[2] == num]
    def f(tt):
        if not pts: return default
        if tt <= pts[0][0]: return pts[0][1]
        for (a0, v0), (a1, v1) in zip(pts, pts[1:]):
            if a0 <= tt <= a1: return v0 if a1 == a0 else v0 + (v1 - v0) * (tt - a0) / (a1 - a0)
        return pts[-1][1]
    return f
cc1, cc11 = curve(1, 64), curve(11, 127)
def avg(f, tt, beats):
    k = int(beats * 4)
    return sum(f(tt + j * TPQ // 4) for j in range(-k, k + 1)) / (2 * k + 1)

# phrases
phr = []; cur = []
for n in notes:
    gap = TPQ * 0.4 if swam else 0     # a tongued note inside a SWAM phrase leaves a short gap: not a breath
    if cur and (n[0][0] >= cur[-1][1][0] + gap or (not swam and n[0][3] < 20)): phr.append(cur); cur = []
    cur.append(n)
if cur: phr.append(cur)
# breaths in long phrases
breaths = 0; split = []
for P in phr:
    length = sum(sec(n[0][0]) * (n[1][0] - n[0][0]) for n in P[:-1]) + sec(P[-1][0][0]) * (P[-1][1][0] - P[-1][0][0])
    if length <= 12 or len(P) < 3: split.append(P); continue
    start = P[0][0][0]; last_cut = 0; cur = [P[0]]
    for k in range(1, len(P)):
        prev, n = P[k - 1], P[k]
        since = sum(sec(m[0][0]) * (m[1][0] - m[0][0]) for m in cur)
        rest = sum(sec(m[0][0]) * (m[1][0] - m[0][0]) for m in P[k:])
        if since >= 8 and rest >= 3 and dur(prev) >= 1:
            br = min(0.6, max(0.25, 0.35 * dur(prev) * 60 / bpm_at(qn(prev[0][0]))))
            prev[1][0] = min(prev[1][0], n[0][0]) - round(br / sec(prev[0][0]))
            n[0][3] = 64 if swam else 10; breaths += 1
            split.append(cur); cur = []
        cur.append(n)
    split.append(cur)
phr = split

ENV = 'ENV 1 0 0'
role = {}
for P in phr:
    for k, n in enumerate(P): role[id(n[0])] = 'S' if k == 0 else 'L'
    role[id(P[-1][0])] += 'F'
# cap generator spikes on short phrase-start notes
for k, (on, off) in enumerate(notes):
    if role[id(on)][0] == 'S' and k + 1 < len(notes) and dur((on, off)) <= 1.5:
        a, z = notes[k + 1][0][0], notes[k + 1][1][0]
        for num in ((11,) if swam else (1, 11)):
            inside = [x[3] for x in ev if x[1] == 0xB0 and x[2] == num and a <= x[0] <= z]
            if inside:
                cap = max(inside) + 3
                for x in ev:
                    if x[1] == 0xB0 and x[2] == num and on[0] <= x[0] < a and x[3] > cap: x[3] = cap
cc1, cc11 = curve(1, 64), curve(11, 127)

def shape_for(n):
    on, off = n; r = role[id(on)]; a, z = on[0], off[0]; kk = min(1, dur(n) / 1.5)
    st = -18 if r[0] == 'S' else -8
    def f(tt):
        x = (tt - a) / max(1, z - a)
        if 'F' in r:
            if x < 0.45: return kk * (st + (5 - st) * math.sin(x / 0.45 * math.pi / 2))
            return kk * (5 - 35 * ((x - 0.45) / 0.55) ** 1.3)
        return kk * (st + (6 - st) * math.sin(min(1, x / 0.85) * math.pi / 2))
    return f
nxt_on = {id(notes[k][0]): notes[k + 1][0][0] for k in range(len(notes) - 1)}
# a span ends where the next note starts: in the legato overlap only the new note's shape is written
spans = [(n[0][0], min(n[1][0], max(n[0][0] + 1, nxt_on.get(id(n[0]), n[1][0]))), shape_for(n)) for n in notes]
def in_span(tt): return any(a <= tt <= z for a, z, _ in spans)
ev = [x for x in ev if not (x[1] == 0xB0 and x[2] in ((11,) if swam else (1, 11)) and in_span(x[0]))]
for a, z, f in spans:
    for tt in sorted(set(range(a, z, TPQ // 8)) | {a, a + 1, max(a + 1, z - 1)}):
        dl = f(tt)
        if swam:
            m = avg(cc11, tt, 4)
            ev.append([tt, 0xB0, 11, max(1, min(127, round(m + (cc11(tt) - m) * 1.3 + dl))), ENV]); continue
        m = avg(cc1, tt, 4); b1 = m + (cc1(tt) - m) * 1.3
        ev.append([tt, 0xB0, 1, max(1, min(127, round(b1 + dl))), ENV])
        ev.append([tt, 0xB0, 11, max(1, min(127, round(cc11(tt) + dl))), ENV])
if vibrato and swam:
    # delayed vibrato on SWAM: CC1 (depth) at 40 % for the first 40 % of a long note, then growing to 115 %
    longn = [(n[0][0], n[1][0]) for n in notes if dur(n) >= 1.5]
    ev = [x for x in ev if not (x[1] == 0xB0 and x[2] == 1 and any(a <= x[0] <= z for a, z in longn))]
    for a, z in longn:
        for tt in range(a, z, TPQ // 8):
            x = (tt - a) / (z - a); k = 0.4 if x < 0.4 else 0.4 + 0.75 * (x - 0.4) / 0.6
            ev.append([tt, 0xB0, 1, max(0, min(127, round(cc1(tt) * k))), ENV])
elif vibrato:
    v21 = curve(21, 0)
    ev = [x for x in ev if not (x[1] == 0xB0 and x[2] == 21 and any(a <= x[0] <= z and dur(n) >= 1.5 for n in notes for a, z in [(n[0][0], n[1][0])]))]
    for n in notes:
        if dur(n) < 1.5: continue
        a, z = n[0][0], n[1][0]
        for tt in range(a, z, TPQ // 8):
            x = (tt - a) / (z - a)
            ev.append([tt, 0xB0, 21, max(0, min(127, round(v21(tt) + (0 if x < 0.4 else 15 * (x - 0.4) / 0.6)))), ENV])

ev.sort(key=lambda x: (x[0], 0 if x[1] == 0xB0 else (1 if x[1] & 0xF0 == 0x80 or (x[1] & 0xF0 == 0x90 and x[3] == 0) else 2)))
out = []; last = 0
for tt, st, a, b, sh in ev + [end_evt]:
    out.append(f"E {tt - last} {st:02x} {a:02x} {b:02x}"); last = tt
    if sh: out.append(sh)
newsrc = ['<SOURCE MIDI'] + [h for h in head if not h.startswith('POOLEDEVTS')] + out + \
         [re.sub(r'\{.*\}', '{%s}' % str(uuid.uuid4()).upper(), x) if x.startswith('GUID') else x for x in tail] + ['>']
name = next(x for x in L[:s] if x.startswith('NAME ')).split('"')[1].replace(' (A original)', '')
lines = [('TAKE' if x.startswith('TAKE SEL') else x) for x in L]
if not any(x.startswith('TAKE') for x in L):
    lines = [(f'NAME "{name} (A original)"' if x.startswith('NAME ') and k < s else x) for k, x in enumerate(lines)]
close = len(lines) - 1
while lines[close] != '>': close -= 1
take = ['TAKE SEL', f'NAME "{name} (W fraseo vientos)"', 'VOLPAN 1 0 1 -1', 'SOFFS 0 0',
        'PLAYRATE 1 1 0 -1 0 0.0025', 'CHANMODE 0', 'GUID {%s}' % str(uuid.uuid4()).upper()] + newsrc
open(dst, 'w', newline='\n').write('\n'.join(lines[:close] + take + lines[close:]))
print(json.dumps({'item': name, 'notes': len(notes), 'phrases': len(phr), 'breaths': breaths}))
