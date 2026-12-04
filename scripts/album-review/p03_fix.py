"""«En la azotea» (project bars 182-275, 4/4): revision 27 nov, every change a new take."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
from ed import *
import ed
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(618.0, '03', APPLY); EXP = '03 En la azotea'
def bq(bar, beat=1.0): return 610 + (bar - 180) * 4 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num

# 1) last chorus: the horns leave the unison with the cellos and sing a counter-line (contrary motion, thirds and
#    sixths on the strong beats, moving where the tune holds; the 4-3 of the A7sus4 is theirs)
PHRASES = [
 [('D4', 254, 1, 1), ('F#4', 254, 2, 1), ('A4', 254, 3, 3), ('B4', 255, 2, 1), ('C#5', 255, 3, 2)],
 [('D5', 256, 1, 3), ('C#5', 256, 4, 1), ('F#4', 257, 1, 2), ('A4', 257, 3, 2)],
 [('D5', 258, 1, 2), ('E5', 258, 3, 2), ('A4', 259, 1, 2), ('D5', 259, 3, 2)],
 [('B4', 260, 1, 2), ('G4', 260, 3, 2), ('D5', 261, 1, 2), ('C#5', 261, 3, 2)],
 [('D4', 262, 1, 1), ('F#4', 262, 2, 1), ('A4', 262, 3, 3), ('B4', 263, 2, 1), ('C#5', 263, 3, 2)],
 [('D5', 264, 1, 3), ('C#5', 264, 4, 1), ('F#4', 265, 1, 2), ('Bb4', 265, 3, 2)],
 [('G4', 266, 1, 2), ('D5', 266, 3, 4), ('Bb4', 267, 3, 2)],
 [('A4', 268, 1, 2), ('F#4', 268, 3, 2), ('Bb4', 269, 1, 2), ('C5', 269, 3, 1), ('E5', 269, 4, 1)]]
ARCH = [(32, 46, 38), (38, 50, 36), (40, 54, 44), (44, 52, 34), (40, 54, 44), (46, 58, 44), (48, 62, 50), (50, 58, 66)]
def horn_counter(evs, T, Q, ppq):
    a, b = bq(254) - 0.2, bq(270) - 0.02; st = note_st(evs)
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b]
    for on, off in old: evs.remove(on); evs.remove(off)
    last = evs[-1]
    evs[:] = [e for e in evs[:-1] if not ((is_cc(e, 1) or is_cc(e, 11)) and a <= Q(e[0]) < b)] + [last]
    cst = 0xB0 | (st & 0x0F); new = []
    for ph, (s, p, e) in zip(PHRASES, ARCH):
        q0 = bq(ph[0][1], ph[0][2]); q1 = bq(ph[-1][1], ph[-1][2]) + ph[-1][3]; br = 0.3
        for i, (n, bar, beat, ln) in enumerate(ph):
            on = bq(bar, beat) - 0.10
            off = (bq(ph[i + 1][1], ph[i + 1][2]) - 0.10 + 0.05) if i + 1 < len(ph) else q1 - br
            new += [mk(T(on), st, pc(n), 22 if i == 0 else 55), mk(T(off), st & 0x0F | 0x80, pc(n), 0)]
        pk = q0 + (q1 - q0) * 0.6; lastv = None; q = q0 - 0.15
        while q <= q1 - br + 1e-6:
            v = round(s + (p - s) * (q - q0 + 0.15) / (pk - q0 + 0.15)) if q < pk else round(p + (e - p) * (q - pk) / (q1 - br - pk))
            if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new += [mk(T(q0 - 0.16), cst, 11, 92), mk(T(q1 - br - 0.25), cst, 11, 88), mk(T(q1 - br - 0.1), cst, 11, 78)]
    evs[-1:-1] = new
    return [f'c.254-269: fuera el unisono con los chelos ({len(old)} notas); contracanto nuevo en 8 frases de 2 compases:',
            ' | '.join(' '.join(n for n, *_ in ph) for ph in PHRASES[:4]), ' | '.join(' '.join(n for n, *_ in ph) for ph in PHRASES[4:]),
            'CC1 por frase (32-66, arco a 60 %), respiracion real de 0,3 negras entre frases']

def timp(evs, T, Q, ppq):
    log = []
    for on, off in notes(evs):
        if abs(Q(on[0]) - bq(198)) < 0.1 and on[2][1] >= 36 and on[2][2] <= 5:
            log.append(f"c.198: golpe {nn(on[2][1])} vel {on[2][2]} -> 50 (el redoble de plato de c.197 llegaba a la nada)"); setv(on, 50)
    return log

def guitar(evs, T, Q, ppq):
    log = []; on = {}
    for e in sorted(evs[:-1], key=lambda e: e[0]):
        if e[3] != 'E': continue
        st, d1, d2 = e[2]; k = st & 0xF0
        if k == 0x90 and d2: on.setdefault(d1, []).append(e)
        elif k == 0x80 or (k == 0x90 and d2 == 0):
            q = on.get(d1, [])
            if len(q) > 1:
                log.append(f"{nn(d1)} c.{int((Q(q[1][0]) - 610) // 4) + 180}: el note-off llegaba tras el reataque"); e[0] = q[1][0] - round(0.03 * ppq)
            if q: q.pop(0)
    return log

def splice_M(track, idx, with_cc1):
    header, takes = parse(dump(track, idx))
    cur = next(t for t in takes if t['sel']); src = next(t for t in takes if 'M ritmo cantado' in tname(t))
    pre, evs, post, ppq = events(cur['lines']); _, sev, _, sppq = events(src['lines'])
    assert ppq == sppq
    Q = lambda t: 618.0 + t / ppq; a, b = bq(198) - 0.2, bq(214) - 0.2
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= 28]
    new = [(on, off) for on, off in notes(sev) if a <= Q(on[0]) < b and on[2][1] >= 28]
    if [o[2][1] for o, _ in sorted(old, key=lambda x: x[0][0])] != [o[2][1] for o, _ in sorted(new, key=lambda x: x[0][0])]:
        raise SystemExit(f'{track}: las notas de M y de la toma activa no coinciden en altura')
    moved = sum(1 for (o, _), (n, _) in zip(sorted(old, key=lambda x: x[0][0]), sorted(new, key=lambda x: x[0][0])) if abs(o[0] - n[0]) > 0.02 * ppq)
    for on, off in old: evs.remove(on); evs.remove(off)
    add = [list(x) for pair in new for x in pair]
    if with_cc1:
        last = evs[-1]; evs[:] = [e for e in evs[:-1] if not (is_cc(e, 1) and a <= Q(e[0]) < b)] + [last]
        add += [list(e) for e in sev if is_cc(e, 1) and a <= Q(e[0]) < b]
    evs[-1:-1] = add
    name = re.sub(r'\s*\(.*\)$', '', tname(cur)) + ' (M3 estribillo 1 con ritmo cantado)'
    print(f"\n{track}: «{tname(cur)}» + notas{' y CC1' if with_cc1 else ''} de «{tname(src)}» c.198-213 -> «{name}»  [NO activa]")
    print(f"    {len(new)} notas, {moved} cambian de sitio (ataques en su sitio y ritmo cantado de c.200-201 / 208-209)")
    if overlaps(evs): raise SystemExit('solapes')
    if not APPLY: return
    lines = pre + emit(evs) + post
    g = lambda: '{' + str(uuid.uuid4()).upper() + '}'
    lines = [re.sub(r'^(\s*(?:GUID|POOLEDEVTS)\s+)\{[0-9A-Fa-f-]+\}', lambda m: m.group(1) + g(), l) for l in lines]
    lines = [('NAME "' + name + '"') if l.strip().startswith('NAME ') else l for l in lines]
    takes.append({'lines': lines, 'sel': False})
    p = ed.TMP + '/set.txt'; open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='\n').write(build(header, takes))
    send({'type': 'item_chunk_set', 'track': track, 'index': idx, 'file': p})

if not only or 'horn' in only: P.take('HN LEG', 2, 'C contracanto ultimo estribillo', horn_counter, expect=EXP)
if not only or 'timp' in only: P.take('TIMP', 2, 'T golpe de c198', timp, expect=EXP)
if not only or 'gtr' in only: P.take('GUITARRA', 1, 'T sin solapes', guitar, expect=EXP)
if not only or 'M' in only:
    splice_M('VLN1 LEG', 2, True); splice_M('FL SSO', 2, False)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')

