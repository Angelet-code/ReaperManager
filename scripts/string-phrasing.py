"""Phrase SSO strings like a player (rules and measurements in memory: sso-legato-bow-changes).

usage: string-phrasing.py ITEM_CHUNK.txt OUT.txt MODE NOTES.json [STRIP.json]
  MODE legato : Performance legato track. Plans bows (1-2 notes per bow, a note >= 2.5 beats alone, a short first
                note that leaps to a longer one alone, a downbeat starts a bow), marks bow changes with a firm slur
                (vel 80) and a CC dip, shapes every note (a new bow enters ~20 low and grows into the next note, a
                slur barely dips, phrase-final notes swell and fade), widens the passage's own dynamics x1.3 around
                its local mean, CC11 moves 1:1 with CC1, more vibrato on long notes.
  MODE section-wind: the same for wind/brass sections (enters 9 low, phrase ends fade 17).
  MODE section: All-techniques section track. Every sustained note is already a new bow: the same note breathing
                at about half size on top of the existing dynamics; short articulations untouched.
NOTES.json: {"pos_qn": item start in QN, "notes": the item's notes from the bridge's dump_midi (qn, beat, mlen)}.
STRIP.json: the section's articulation names in keyswitch order (MODE section).
The new take is appended and made active; the item's first take (the original) is the base and stays untouched.
"""
import sys, re, json, math, uuid

src, dst, mode, notes_json = sys.argv[1:5]
strip = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else []
L = open(src).read().split('\n')
meta = json.load(open(notes_json)); pos_qn = meta['pos_qn']; dump = sorted(meta['notes'], key=lambda n: n['qn'])

# base = the first take's source (the original)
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
qn = lambda tick: pos_qn + tick / TPQ

ons = {}; notes = []; ks_at = []
for x in ev:
    tt, st, a, b, _ = x
    if st & 0xF0 == 0x90 and b > 0:
        ons.setdefault(a, []).append(x)
    elif st & 0xF0 in (0x80, 0x90) and ons.get(a):
        on = ons[a].pop(0)
        if a < 24 and mode.startswith('section'): ks_at.append((on[0], a))
        else: notes.append([on, x])
notes.sort(key=lambda n: (n[0][0], n[0][2])); ks_at.sort()

def downbeat(on):
    q = qn(on[0])
    d = min(dump, key=lambda n: abs(n['qn'] - q) + (0 if n['pitch'] == on[2] else 9))
    nom = round((d['beat'] + 0.1) * 4) / 4          # undo the player's anticipation (~0.05-0.15 beat)
    return nom % d['mlen'] < 1e-6 or abs(nom - d['mlen']) < 1e-6
dur = lambda n: (n[1][0] - n[0][0]) / TPQ

def curve(num, default):
    pts = [(x[0], x[3]) for x in ev if x[1] == 0xB0 and x[2] == num]
    def f(tt):
        if not pts: return default
        if tt <= pts[0][0]: return pts[0][1]
        for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
            if t0 <= tt <= t1: return v0 if t1 == t0 else v0 + (v1 - v0) * (tt - t0) / (t1 - t0)
        return pts[-1][1]
    return f
cc1, cc11 = curve(1, 64), curve(11, 127)
def avg(f, tt, beats):
    k = int(beats * 4)
    return sum(f(tt + j * TPQ // 4) for j in range(-k, k + 1)) / (2 * k + 1)
ENV = 'ENV 1 0 0'
spans = []        # (t0, t1, note shape delta(t), widen)

if mode == 'legato':
    phr = []; cur = []
    for n in notes:
        if cur and (n[0][0] >= cur[-1][1][0] or n[0][3] <= 15): phr.append(cur); cur = []
        cur.append(n)
    if cur: phr.append(cur)
    role = {}
    for P in phr:
        bows = []; b = []
        for n in P:
            if not b: b = [n]; continue
            new = (len(b) >= 2 or dur(n) >= 2.5 or dur(b[0]) >= 2.5 or downbeat(n[0])
                   or dur(b[0]) + dur(n) > 4
                   or (not bows and len(b) == 1 and dur(b[0]) < dur(n) and abs(n[0][2] - b[0][0][2]) >= 5))
            if new: bows.append(b); b = [n]
            else: b.append(n)
        bows.append(b)
        first_down = downbeat(bows[0][0][0]) and not (len(bows) > 1 and len(bows[0]) == 1 and dur(bows[0][0]) < dur(bows[1][0]))
        for j, b in enumerate(bows):
            rising = avg(cc1, b[-1][1][0], 0.5) > avg(cc1, b[0][0][0], 0.5) + 3
            up = (j % 2 == 1) if first_down else (j % 2 == 0)
            for k, n in enumerate(b):
                role[id(n[0])] = ('S' if (j == 0 and k == 0) else 'B' if k == 0 else 'L') + ('C' if up and rising else '')
        role[id(P[-1][0])] += 'F'
    for k, (on, off) in enumerate(notes):
        if role[id(on)][0] == 'B':
            on[3] = 80
            p_off = notes[k - 1][1]
            if p_off[0] > on[0]: p_off[0] = on[0] + round((p_off[0] - on[0]) * 0.75)
    nxt = {id(notes[k][0]): notes[k + 1] for k in range(len(notes) - 1)}
    def shape_for(n):
        on, off = n; r = role[id(on)]; a, z = on[0], off[0]; kk = min(1, dur(n) / 1.5)
        nn = nxt.get(id(on)); sag = nn is not None and role[id(nn[0])][0] == 'B'
        def f(tt):
            x = (tt - a) / max(1, z - a)
            if 'F' in r:
                return kk * (-10 + 16 * math.sin(min(1, x / 0.4) * math.pi / 2)) if x < 0.4 else kk * (6 - 26 * ((x - 0.4) / 0.6) ** 1.3)
            st = -20 if r[0] in 'BS' else -4
            top = 10 if 'C' in r else 4
            v = kk * (st + (top - st) * math.sin(min(1, x / 0.85) * math.pi / 2))
            left = (z - tt) / TPQ
            if sag and left < 0.25: v -= 10 * (1 - left / 0.25)
            return v
        return f
    for n in notes: spans.append((n[0][0], n[1][0], shape_for(n), 1.3))
    for on, off in notes:
        if dur((on, off)) >= 1.5:
            a = on[0] + 0.3 * (off[0] - on[0])
            for x in ev:
                if x[1] == 0xB0 and x[2] == 21 and a <= x[0] < off[0]: x[3] = min(70, x[3] + 10)
    changed = sum(1 for on, _ in notes if role[id(on)][0] == 'B')
else:
    def art_at(tt):
        a = None
        for t0, p in ks_at:
            if t0 <= tt + TPQ // 8: a = p
        return strip[a] if a is not None and a < len(strip) else 'Long'
    sustained = lambda name: name.startswith(('Long', 'Trem', 'Trill'))
    # section-wind: a tongued section note enters a little lower and a phrase end fades further (trumpet reference,
    # memory wind-phrasing-reference: phrase-final notes fade 10-15 dB before the breath)
    ST, FADE = (-9, 17) if mode == 'section-wind' else (-7, 12)
    groups = []
    for n in notes:
        if groups and n[0][0] - groups[-1][0] < TPQ // 10: groups[-1][1].append(n)
        else: groups.append([n[0][0], [n]])
    changed = 0
    for g, (g0, members) in enumerate(groups):
        if not sustained(art_at(g0)): continue
        last_off = max(m[1][0] for m in members)
        nxt_on = groups[g + 1][0] if g + 1 < len(groups) else None
        z = min(last_off, nxt_on) if nxt_on and nxt_on > g0 else last_off
        if (z - g0) / TPQ < 0.75: continue
        final = nxt_on is None or nxt_on - last_off > TPQ // 4
        kk = min(1, (z - g0) / TPQ / 2)
        def f(tt, a=g0, z=z, kk=kk, final=final):
            x = (tt - a) / max(1, z - a)
            if final:
                return kk * (-4 + 6 * math.sin(min(1, x / 0.4) * math.pi / 2)) if x < 0.4 else kk * (2 - FADE * ((x - 0.4) / 0.6) ** 1.3)
            return kk * (ST + (2 - ST) * math.sin(min(1, x / 0.85) * math.pi / 2))
        spans.append((g0, z, f, 1.0)); changed += 1

def in_span(tt): return any(a <= tt <= z for a, z, _, _ in spans)
ev = [x for x in ev if not (x[1] == 0xB0 and x[2] in (1, 11) and in_span(x[0]))]
for a, z, f, widen in spans:
    for tt in sorted(set(range(a, z, TPQ // 8)) | {a, a + 1, max(a + 1, z - 1)}):
        b1, b11 = cc1(tt), cc11(tt)
        if widen != 1.0:
            m = avg(cc1, tt, 4)
            b1 = m + (b1 - m) * widen
        dlt = f(tt)
        ev.append([tt, 0xB0, 1, max(1, min(127, round(b1 + dlt))), ENV])
        ev.append([tt, 0xB0, 11, max(1, min(127, round(b11 + dlt))), ENV])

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
take = ['TAKE SEL', f'NAME "{name} ({"W fraseo vientos" if mode == "section-wind" else "F fraseo cuerdas"})"', 'VOLPAN 1 0 1 -1', 'SOFFS 0 0',
        'PLAYRATE 1 1 0 -1 0 0.0025', 'CHANMODE 0', 'GUID {%s}' % str(uuid.uuid4()).upper()] + newsrc
lines = lines[:close] + take + lines[close:]
open(dst, 'w', newline='\n').write('\n'.join(lines))
import os
if os.environ.get("PH_DEBUG") and mode=="legato":
    for on,off in notes: print(round(qn(on[0]),2), on[2], role[id(on)], on[3])
print(json.dumps({"item": name, 'mode': mode, 'notes': len(notes), 'shaped': len(spans), 'bows_or_groups': changed}))
