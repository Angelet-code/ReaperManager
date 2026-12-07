"""Take editor through the bridge (item_chunk_dump / item_chunk_set). Library: no side effects on import."""
import sys, os, json, re, uuid, subprocess, math
ROOT = r'A:\PROYECTOS\OPENCODE\Reaper Manager'
TMP = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/') + '/ed'
os.makedirs(TMP, exist_ok=True)
NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split()
def nn(p): return f"{NAMES[p%12]}{p//12-1}"
def pc(name):
    m = re.match(r'([A-G][#b]?)(-?\d)', name); return NAMES.index(m.group(1)) + 12 * (int(m.group(2)) + 1)

def send(cmd):
    p = TMP + '/cmd.json'; json.dump(cmd, open(p, 'w'))
    r = subprocess.run(['node', os.path.join(ROOT, 'bin', 'reaper-manager.js'), 'send', p], capture_output=True, text=True, cwd=ROOT)
    t = r.stdout.strip(); res = json.loads(t[t.index('{'):])
    if not res.get('ok'): raise SystemExit(f"{cmd['type']} failed: {t[:500]}")
    return res
def dump(track, index):
    out = f"{TMP}/dump_{re.sub(r'[^A-Za-z0-9]', '_', track)}_{index}.txt"
    send({'type': 'item_chunk_dump', 'track': track, 'index': index, 'out': out})
    return open(out, encoding='utf-8', errors='surrogateescape').read()
def parse(chunk):
    lines = chunk.strip('\n').split('\n'); inner = lines[1:-1]
    depth = 0; first = None; marks = []
    for i, ln in enumerate(inner):
        s = ln.strip()
        if depth == 0:
            if first is None and s.startswith('NAME '): first = i
            if s == 'TAKE' or s.startswith('TAKE '): marks.append(i)
        if s.startswith('<'): depth += 1
        elif s == '>': depth -= 1
    header = inner[:first]; b = [first] + marks + [len(inner)]; takes = []
    for j in range(len(b) - 1):
        if j == 0: takes.append({'lines': inner[b[j]:b[j+1]], 'sel': False})
        else: takes.append({'lines': inner[b[j]+1:b[j+1]], 'sel': 'SEL' in inner[b[j]].split()[1:]})
    if not any(t['sel'] for t in takes): takes[0]['sel'] = True
    return header, takes
def build(header, takes):
    out = ['<ITEM'] + header
    for j, t in enumerate(takes):
        if j: out.append('TAKE SEL' if t['sel'] else 'TAKE')
        out += t['lines']
    return '\n'.join(out + ['>']) + '\n'
def tname(t): return next(l for l in t['lines'] if l.strip().startswith('NAME ')).strip()[5:].strip('"')
def events(lines):
    i = next(k for k, l in enumerate(lines) if l.strip().startswith('<SOURCE MIDI')) + 1
    ppq = 960; tick = 0; evs = []; first = None; last = None
    while i < len(lines):
        s = lines[i].strip()
        if s.startswith('HASDATA'): ppq = int(s.split()[2])
        if re.match(r'^[Ee]m? ', s):
            p = s.split(); tick += int(p[1])
            evs.append([tick, [p[0]] + p[2:], (int(p[2], 16), int(p[3], 16), int(p[4], 16)), 'E'])
            first = i if first is None else first; last = i
        elif re.match(r'^<[Xx] ', s):
            p = s.split(); tick += int(p[1]); blk = [lines[i]]
            while lines[i].strip() != '>': i += 1; blk.append(lines[i])
            evs.append([tick, blk, None, 'X']); first = (i - len(blk) + 1) if first is None else first; last = i
        elif s == '>': break
        i += 1
    return lines[:first], evs, lines[last + 1:], ppq
def emit(evs):
    out = []; prev = 0; end = evs[-1]; body = sorted(evs[:-1], key=lambda e: e[0])
    if body and end[0] < body[-1][0]: end[0] = body[-1][0]
    for tick, raw, par, kind in body + [end]:
        d = tick - prev; prev = tick
        if kind == 'E': out.append(f"        {raw[0]} {d} " + ' '.join(raw[1:]))
        else:
            h = raw[0].strip().split(); h[1] = str(d); out.append('        ' + ' '.join(h)); out += raw[1:]
    return out
def mk(tick, st, d1, d2): return [tick, ['E', f"{st:02x}", f"{d1:02x}", f"{d2:02x}"], (st, d1, d2), 'E']
def setp(e, pitch): e[1][2] = f"{pitch:02x}"; e[2] = (e[2][0], pitch, e[2][2])
def setv(e, v): v = max(1, min(127, int(v))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
def notes(evs):
    out = []; on = {}
    for e in sorted(evs[:-1], key=lambda e: e[0]):
        if e[3] != 'E': continue
        st, d1, d2 = e[2]; k = st & 0xF0
        if k == 0x90 and d2: on.setdefault(d1, []).append(e)
        elif (k == 0x80 or k == 0x90) and on.get(d1): out.append((on[d1].pop(0), e))
    return out
def overlaps(evs):
    on = {}; bad = []
    for e in sorted(evs[:-1], key=lambda e: e[0]):
        if e[3] != 'E': continue
        st, d1, d2 = e[2]; k = st & 0xF0
        if k == 0x90 and d2:
            if on.get(d1, 0) > 0: bad.append(e)
            on[d1] = on.get(d1, 0) + 1
        elif (k == 0x80 or k == 0x90) and on.get(d1, 0) > 0: on[d1] -= 1
    return bad
def note_st(evs): return next(e[2][0] for e in evs if e[3] == 'E' and e[2][0] & 0xF0 == 0x90)
def add_note(evs, T, q, length, pitch, vel):
    st = note_st(evs); evs[-1:-1] = [mk(T(q), st, pitch, vel), mk(T(q + length), st & 0x0F | 0x80, pitch, 0)]

class Piece:
    def __init__(self, q0, label, apply):
        self.q0, self.label, self.apply = q0, label, apply
    def take(self, track, index, name, edit, activate=True, expect=None):
        header, takes = parse(dump(track, index))
        cur = next(t for t in takes if t['sel']); cname = tname(cur)
        if expect and expect not in cname: raise SystemExit(f"{track}[{index}]: item inesperado «{cname}»")
        base = re.sub(r'\s*\(.*\)$', '', cname)
        pre, evs, post, ppq = events(cur['lines'])
        T = lambda q: round((q - self.q0) * ppq); Q = lambda t: self.q0 + t / ppq
        log = edit(evs, T, Q, ppq) or []
        bad = overlaps(evs)
        lines = pre + emit(evs) + post
        g = lambda: '{' + str(uuid.uuid4()).upper() + '}'
        lines = [re.sub(r'^(\s*(?:GUID|POOLEDEVTS)\s+)\{[0-9A-Fa-f-]+\}', lambda m: m.group(1) + g(), l) for l in lines]
        newname = f"{base} ({name})"
        lines = [('NAME "' + newname + '"') if l.strip().startswith('NAME ') else l for l in lines]
        print(f"\n{track}: «{cname}» -> «{newname}»{'' if activate else '  [NO activa]'}")
        for x in log: print('   ', x)
        if bad: print('    !! SOLAPES:', [(nn(e[2][1]), round(Q(e[0]), 2)) for e in bad])
        if not log: raise SystemExit('sin cambios: revisar')
        if newname in [tname(t) for t in takes]: raise SystemExit('ya existe esa toma')
        if not self.apply or bad: return
        if activate:
            for t in takes: t['sel'] = False
        takes.append({'lines': lines, 'sel': activate})
        p = TMP + '/set.txt'; open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='\n').write(build(header, takes))
        send({'type': 'item_chunk_set', 'track': track, 'index': index, 'file': p})
def save(): return send({'type': 'save_project'})
