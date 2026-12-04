"""«La luz que encontramos», VLN1 LEG c.294-301 (segundo himno): ataques directos y dinamica por frase.
Antes cada nota entraba ~25 puntos de CC1/CC11 por debajo y subia durante toda la nota (t(-3 dB) mediana 600 ms).
Ahora: CC11 fijo a 127, CC1 = arco de frase + entrada corta (arco nuevo -4 en 0,15 tiempos; ligada -2), CC21 sigue a la dinamica.
Notas, tiempos y velocidades intactos. Toma nueva; simula sin --apply.  OFFSET=n desplaza todo el CC1 (calibrado por render)."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p04'; os.makedirs(ed.TMP, exist_ok=True)
from ed import *
APPLY = '--apply' in sys.argv
OFFSET = int(os.environ.get('OFFSET', '0')); NAME = os.environ.get('TAKE', 'A ataques y dinamica c294-301')
P = Piece(1000.0, '04', APPLY); EXP = '04 La luz'
def bq(bar, beat=1.0): return 994 + (bar - 276) * 3 + (beat - 1)
def pos(q):
    b = int((q - 994 + 1e-6) // 3) + 276; return f"{b}:{q - bq(b) + 1:.2f}"
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
# (pitch, kind, start, mid, end, mid position)  kind: S phrase start after a rest, B new bow, L slur, +F = phrase-final (fade)
PLAN = [('E5', 'S', 58, 60, 60, .6), ('B5', 'B', 67, 68, 67, .5), ('Ab5', 'B', 67, 67, 65, .5), ('F#5', 'LF', 61, 59, 44, .5),
        ('Eb6', 'S', 61, 65, 66, .6), ('C#6', 'B', 72, 73, 72, .5), ('B5', 'B', 76, 76, 74, .5), ('Bb5', 'B', 70, 73, 71, .55),
        ('B5', 'B', 77, 79, 80, .5), ('C#6', 'L', 79, 80, 82, .5), ('Eb6', 'B', 85, 87, 90, .5), ('E6', 'B', 102, 105, 101, .45),
        ('Eb6', 'B', 88, 87, 85, .5), ('C#6', 'L', 84, 83, 81, .5), ('B5', 'B', 77, 75, 73, .5), ('Ab5', 'LF', 68, 66, 44, .4)]
STARTS = {0: (294, 1), 4: (296, 2)}   # phrase starts: written position; the note-on goes 0.19 beat (165 ms) before it
def edit(evs, T, Q, ppq):
    A, B = bq(293, 3.6), bq(302) - 0.01
    ns = sorted([(Q(on[0]), Q(off[0]), on) for on, off in notes(evs) if A <= Q(on[0]) < B], key=lambda n: n[0])
    assert [nn(n[2][2][1]) for n in ns] == [p[0] for p in PLAN], [nn(n[2][2][1]) for n in ns]
    ch = next(e[2][0] for e in evs if is_cc(e, 1)) & 15
    for i, ((q0, q1, on), pl) in enumerate(zip(ns, PLAN)):
        k = pl[1][0]
        if k == 'B': setv(on, max(86, min(104, round(88 + (pl[2] - 58) * 0.3 + (3 if abs((q0 + 0.02 - 994) % 3) < 0.1 else 0)))))   # bowed legato (85+): the new bow speaks at once
        if k == 'S': setv(on, 7)
        if k == 'L': setv(on, 50)
        if i in STARTS: on[0] = T(bq(*STARTS[i]) - 0.19)
    ns = sorted([(Q(on[0]), q1, on) for q0, q1, on in ns], key=lambda n: n[0])
    last = evs[-1]
    keep21 = lambda q: q >= bq(301, 3.8)
    evs[:] = [e for e in evs[:-1] if not ((is_cc(e, 1) or is_cc(e, 11)) and A <= Q(e[0]) < B) and not (is_cc(e, 21) and A <= Q(e[0]) < B and not keep21(Q(e[0])))] + [last]
    # breakpoints of the CC1 line
    bp = []; L = []
    for i, ((q0, q1, on), (name, kind, a, m, e, mp)) in enumerate(zip(ns, PLAN)):
        a, m, e = a + OFFSET, m + OFFSET, e + OFFSET
        nxt = ns[i + 1][0] if i + 1 < len(ns) else None
        final = kind.endswith('F'); k = kind[0]
        end = q1 if (final or nxt is None or nxt - q1 > 0.3) else nxt
        d = end - q0
        if k == 'S': bp += [(q0 - 0.25, a + 6), (q0 + 0.3, a + 6), (q0 + 0.7, a)]     # no fade-in: the level is there before the bow
        elif k == 'B': bp += [(q0 + 0.08, a)]                                           # the sample makes the bow change; CC does not dip
        else: bp += [(q0, a + 3), (q0 + 0.35, a + 3), (q0 + 0.5, a)]                    # fill the slow slur transition
        bp.append((q0 + max(d * mp, 0.75 if k != 'B' else 0.1), m))
        if final:
            bp += [(end, e), (end + 0.05, e)]            # hold the low value through the release
            if nxt is not None: bp.append((nxt - 0.3, e))
        else: bp.append((end - 0.08, e))
        L.append(f"{pos(q0)} {name} {kind} v{on[2][2]}: CC1 {a} -> {m} -> {e}")
    bp.sort()
    def val(q):
        if q <= bp[0][0]: return bp[0][1]
        for (qa, va), (qb, vb) in zip(bp, bp[1:]):
            if qa <= q <= qb: return va if qb == qa else va + (vb - va) * (q - qa) / (qb - qa)
        return bp[-1][1]
    new = [mk(T(A), 0xB0 | ch, 11, 127)]
    q = bp[0][0]; lv = None; lvib = None
    while q <= bp[-1][0] + 1e-6:
        v = max(1, min(127, round(val(q))))
        if v != lv: new.append(mk(T(q), 0xB0 | ch, 1, v)); lv = v
        q += 0.0625
    # vibrato follows the dynamics; on notes of 2 beats or more it opens during the first third
    def vib(q):
        base = 30 + (val(q) - OFFSET - 60) * 0.75
        for (q0, q1, on) in ns:
            if q0 <= q < q1 and q1 - q0 >= 1.9: base -= 6 * max(0, 1 - (q - q0) / ((q1 - q0) * 0.33))
        return max(20, min(70, round(base)))
    q = ns[0][0]
    while q < bq(301, 3.8):
        v = vib(q)
        if v != lvib: new.append(mk(T(q), 0xB0 | ch, 21, v)); lvib = v
        q += 0.125
    evs[-1:-1] = new
    c1 = [e[2][2] for e in new if e[2][1] == 1]; c21 = [e[2][2] for e in new if e[2][1] == 21]
    steps = max(abs(a - b) for a, b in zip(c1, c1[1:]))
    L.append('velocidades: ' + ' '.join(str(on[2][2]) for _, _, on in ns))
    L.append(f"CC1 {min(c1)}-{max(c1)} ({len(c1)} puntos, salto maximo {steps}) · CC11 = 127 fijo · CC21 {min(c21)}-{max(c21)} ({len(c21)} puntos) · OFFSET {OFFSET}")
    return L
VS, VB, VL = (int(os.environ.get(k, '0')) for k in ('VS', 'VB', 'VL'))   # 0 = keep the velocity
# while iterating, the take is rewritten in place (same name) instead of stacking versions
header, takes = parse(dump('VLN1 LEG', 3)); mine = [t for t in takes if tname(t).endswith(f"({NAME})")]
if mine:
    t = mine[0]; assert t['sel'], 'la toma existe pero no esta activa'
    pre, evs, post, ppq = events(t['lines']); T = lambda q: round((q - 1000.0) * ppq); Q = lambda tk: 1000.0 + tk / ppq
    log = edit(evs, T, Q, ppq); bad = overlaps(evs)
    print(f"VLN1 LEG: reescribe «{tname(t)}»"); [print('   ', x) for x in log]
    if bad: raise SystemExit('SOLAPES')
    if APPLY:
        t['lines'] = pre + emit(evs) + post
        p = ed.TMP + '/set.txt'; open(p, 'w', encoding='utf-8', errors='surrogateescape', newline='\n').write(build(header, takes))
        send({'type': 'item_chunk_set', 'track': 'VLN1 LEG', 'index': 3, 'file': p})
else:
    P.take('VLN1 LEG', 3, NAME, edit, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
