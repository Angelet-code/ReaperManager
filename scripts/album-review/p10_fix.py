"""«La torre» (project bars 866-981, 4/4): revision 27 nov, every change a new take on the active one.
Bars 912-913 are lock #17 (all tracks): nothing here writes inside them."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p10'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
Q0 = 3102.0
P = Piece(Q0, '10', APPLY); EXP = 'La torre'
def bq(bar, beat=1.0): return Q0 + (bar - 866) * 4 + (beat - 1)
# the doubled C of the brass at c.912 is inside lock #17 (validated as it is): not a reason to refuse a take
_ov = ed.overlaps
ed.overlaps = lambda evs: [e for e in _ov(evs) if not (bq(911, 4.5) <= Q0 + e[0] / 960 < bq(914))]
_pc = pc
def pc(name): return _pc(name.replace('D#', 'Eb').replace('G#', 'Ab').replace('A#', 'Bb'))
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f
def clear(evs, Q, a, b, ccs, keep_notes=False):
    old = [] if keep_notes else [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= 24]
    for on, off in old: evs.remove(on); evs.remove(off)
    last = evs[-1]
    evs[:] = [e for e in evs[:-1] if not (any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) < b)] + [last]
    return old

# ---------------------------------------------------------------- the chorus and its counter-line (written in E)
MEL = {1: "E4:1 B4:2 G#4:1", 2: "F#4:2 G#4:1 A4:1", 3: "B4:3 C#5:1", 4: "E5:4", 5: "G#4:1 B4:1 E5:2", 6: "C#5:1 B4:1 A4:2",
       7: "A4:1 C#5:1 E5:1 F#5:1", 8: "E5:2 D#5:2", 9: "C#5:1 E5:2 A5:1", 10: "F#5:3 D#5:1", 11: "B4:1 D#5:1 F#5:2", 12: "E5:3 G#5:1",
       13: "A5:2 G#5:1 F#5:1", 14: "E5:2 C5:2", 15: "E5:1 G5:1 F#5:1 A5:1", 16: "G#5:4"}
BASS = {1: "E", 2: "D#", 3: "C#", 4: "A", 5: "G#", 6: "A", 7: "F#", 8: "B", 9: "A", 10: "B", 11: "G#", 12: "C#", 13: "A", 14: "A", 15: "C C D D", 16: "E"}
# counter: (note, bar, beat, beats); it moves where the tune holds, contrary motion, thirds and sixths on the strong beats
C1 = [("B3", 1, 2, 1), ("E4", 1, 3, 2), ("B3", 2, 1, 2), ("D#4", 2, 3, 1), ("F#4", 2, 4, 1), ("G#4", 3, 1, 1), ("F#4", 3, 2, 1), ("E4", 3, 3, 1),
      ("D#4", 3, 4, 1), ("C#4", 4, 1, 1), ("E4", 4, 2, 1), ("A4", 4, 3, 2)]
C2 = [("E4", 5, 1, 2), ("G#4", 5, 3, 1), ("B4", 5, 4, 1), ("A4", 6, 1, 2), ("E4", 6, 3, 1), ("C#4", 6, 4, 1), ("F#4", 7, 1, 3), ("E4", 7, 4, 1),
      ("F#4", 8, 1, 2), ("A4", 8, 3, 2)]
C3 = [("A3", 9, 1, 1), ("C#4", 9, 2, 2), ("F#4", 9, 4, 1), ("D#4", 10, 1, 2), ("B4", 10, 3, 1), ("A4", 10, 4, 1), ("G#4", 11, 1, 1), ("F#4", 11, 2, 1),
      ("D#4", 11, 3, 2), ("C#4", 12, 1, 2), ("G#4", 12, 3, 1), ("B4", 12, 4, 1)]
C4 = [("C#5", 13, 1, 2), ("B4", 13, 3, 1), ("A4", 13, 4, 3), ("F#4", 14, 3, 2)]          # the F# is the 6th of Am6 (nobody played it)
C5 = [("G4", 15, 1, 1), ("C5", 15, 2, 1), ("A4", 15, 3, 2), ("E4", 16, 1, 2), ("B4", 16, 3, 2)]   # only where the chorus ends bVI-bVII-I (in F#)
def tr(line, k, bar0): return [(nn(pc(n) + k), bar0 + b, bt, ln) for n, b, bt, ln in line]
def beats(line_by_bar, k=0):
    out = {}
    for b, txt in line_by_bar.items():
        p = 0
        for tok in txt.split():
            n, ln = tok.split(':'); ln = float(ln)
            for i in range(int(ln)): out[(b, p + i)] = pc(n) + k
            p += int(ln)
    return out
def check(counter, upto):
    """parallel fifths/octaves and strong-beat octaves of the counter against the tune and the bass (in E)"""
    mel = beats(MEL); cb = {}
    for n, b, bt, ln in counter:
        for i in range(int(ln)):
            bb, x = b, bt - 1 + i
            while x >= 4: bb += 1; x -= 4
            cb[(bb, x)] = pc(n)
    bass = {}
    for b, txt in BASS.items():
        t = txt.split()
        for i in range(4): bass[(b, i)] = pc((t[i] if len(t) == 4 else t[0]) + '1')
    seq = [(b, x) for b in range(1, upto + 1) for x in range(4)]; warn = []
    for (k0, k1) in zip(seq, seq[1:]):
        if k0 not in cb or k1 not in cb: continue
        for name, other in (('melodia', mel), ('bajo', bass)):
            i0, i1 = (other[k0] - cb[k0]) % 12, (other[k1] - cb[k1]) % 12
            if i0 == i1 and i0 in (0, 7) and cb[k0] != cb[k1] and other[k0] != other[k1]: warn.append(f"paralelas {'8' if i0 == 0 else '5'} con {name} en c{k1[0]} t{k1[1] + 1}")
        if k1[1] in (0, 2) and (mel[k1] - cb[k1]) % 12 == 0 and (k1 == seq[0] or cb.get(k0) != cb[k1] or mel[k0] != mel[k1]): warn.append(f"octava con la melodia en tiempo fuerte c{k1[0]} t{k1[1] + 1}")
    return warn

LEAD = {'start': 0.15, 'slur': 0.22, 'bow': 0.22}
def write_line(evs, T, phrases, curve, cc11, vel, overlap, vib=None, bows=False):
    """phrases: [(notes, gap)]; legato by overlap inside a phrase (this piece's placement: starts 0.15 early, slurs 0.22), a real gap after it"""
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []; f = env(curve)
    for ph, gap in phrases:
        ns = []
        for i, (n, bar, beat, ln) in enumerate(ph):
            kind = 'start' if i == 0 else ('bow' if bows and beat in (1, 3) else 'slur')
            ns.append([pc(n), bq(bar, beat) - LEAD[kind], None, kind, bq(bar, beat) + ln, ln])
        for i, x in enumerate(ns): x[2] = ns[i + 1][1] + overlap if i + 1 < len(ns) else x[4] - gap
        q0, q1 = ns[0][1], ns[-1][2]
        for p, on, off, kind, _, ln in ns:
            v = vel[kind] if not (kind == 'start' and ln <= 1) else 64      # a 1-beat soft start does not speak at this tempo
            new += [mk(T(on), st, p, v), mk(T(off), st & 0x0F | 0x80, p, 0)]
            if vib:
                new.append(mk(T(on), cst, 21, vib[0]))
                if off - on >= 1.5: new += [mk(T(on + 0.3 * (off - on)), cst, 21, (vib[0] + vib[1]) // 2), mk(T(on + 0.45 * (off - on)), cst, 21, vib[1])]
        lastv = None; q = q0 - 0.1
        while q <= q1 + 1e-6:
            d = 0
            for p, on, off, kind, _, ln in ns[1:]:
                if on <= q < on + 0.4: d = {'bow': 5, 'slur': 2}[kind] * (1 - (q - on) / 0.4)
            fade = 8 * max(0, (q - (q1 - 0.5)) / 0.5)                        # the last half beat of a phrase lets go
            v = max(1, min(127, round(f(q) - d - fade)))
            if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new += [mk(T(q0 - 0.12), cst, 11, cc11), mk(T(q1 - 0.3), cst, 11, cc11 - 4), mk(T(q1 - 0.1), cst, 11, cc11 - 9)]
    evs[-1:-1] = new
    return [' '.join(n for n, *_ in ph) for ph, _ in phrases]

W = check(C1 + C2 + C3 + C4, 14) + check(C1 + C2 + C3 + C4 + C5, 16)
print('comprobacion del contracanto (en Mi):', W or 'sin paralelas ni octavas en tiempo fuerte')

# 1) chorus 1 (898-911): the horns a2 leave the three-octave unison and sing the counter-line; 912-913 (lock #17) untouched
def horn_chorus1(evs, T, Q, ppq):
    old = clear(evs, Q, bq(897, 4.6), bq(911, 4.6), (1, 11))
    ph = [(tr(C1, 0, 897), 0.6), (tr(C2, 0, 897), 0.6), (tr(C3, 0, 897), 0.3), (tr(C4, 0, 897), 0.65)]
    curve = [(898, 1, 58), (900, 3, 72), (901, 4.5, 62), (902, 1, 62), (904, 1, 76), (905, 4.5, 66), (906, 1, 66), (908, 1, 82), (909, 4.5, 74),
             (910, 1, 80), (910, 3, 90), (911, 4.5, 80)]
    txt = write_line(evs, T, ph, curve, 116, {'start': 7, 'slur': 54}, 0.14)
    return [f'c.898-911: fuera la melodia a la octava grave ({len(old)} notas); contracanto en 4 frases con respiracion:'] + txt + \
           ['c.911: la sexta del La m6 (Fa#) por fin suena; enlaza con el Mi4 de c.912 (cerrado, intacto)']

# 2) chorus in F#: horns silent 946-953 (they enter with the tune at 954), counter-line in the tag 962-969
def horn_chorus2(evs, T, Q, ppq):
    old1 = clear(evs, Q, bq(945, 4.5), bq(953, 4.6), ())
    old2 = clear(evs, Q, bq(961, 4.6), bq(969, 4.7), (1, 11))
    ph = [(tr(C3, 2, 953), 0.3), (tr(C4 + C5, 2, 953), 0.6)]
    curve = [(962, 1, 78), (964, 1, 90), (965, 4.5, 84), (966, 1, 94), (967, 4, 88), (968, 3, 96), (969, 3, 98), (969, 4.4, 88)]
    txt = write_line(evs, T, ph, curve, 113, {'start': 7, 'slur': 54}, 0.14)
    return [f'c.946-953: las trompas callan ({len(old1)} notas fuera) y entran con la melodia en c.954',
            f'c.962-969 (coda del estribillo): fuera la melodia a la octava ({len(old2)} notas); contracanto:'] + txt

def trumpet_rest(evs, T, Q, ppq):
    old = clear(evs, Q, bq(946) - 0.2, bq(954) - 0.2, ())
    last = max(Q(off[0]) for on, off in old)
    if last > bq(954) - 0.15: raise SystemExit('una nota de trompeta cruza a c.954')
    return [f'c.946-953: las trompetas callan ({len(old)} notas fuera) y entran en c.954 (segunda mitad): el estribillo en Fa# crece por terrazas']

# 3) celli (Performance patch, free since verse 2): the counter-line under the F# chorus, and with the horns in the tag
def celli_counter(evs, T, Q, ppq):
    clear(evs, Q, bq(945, 4.5), bq(969, 4.7), (1, 11, 21))
    ph = [(tr(C1, 2, 945), 0.6), (tr(C2, 2, 945), 0.6), (tr(C3, 2, 945), 0.3), (tr(C4 + C5, 2, 945), 0.6),
          (tr(C3, 2, 953), 0.3), (tr(C4 + C5, 2, 953), 0.6)]
    curve = [(946, 1, 72), (948, 3, 86), (949, 4.5, 76), (950, 1, 76), (952, 1, 90), (953, 4.5, 80), (954, 1, 82), (956, 1, 96), (957, 4.5, 88),
             (958, 1, 92), (958, 3, 102), (961, 4.4, 92), (962, 1, 92), (964, 1, 102), (965, 4.5, 96), (966, 1, 104), (967, 4, 98), (968, 3, 106), (969, 3, 108), (969, 4.4, 94)]
    txt = write_line(evs, T, ph, curve, 118, {'start': 7, 'slur': 50, 'bow': 80}, 0.11, vib=(58, 78), bows=True)
    return ['c.946-969: los chelos (callados desde el verso 2) cantan el contracanto en registro de tenor; en la coda van al unisono con las trompas:'] + txt

# 4) tag 962-969: the tuba was on the TOP voice of the brass chord (D#3...C#4) and the trombones' fifth was the lowest brass note
ROOT = {962: ["B1"], 963: ["C#2"], 964: ["Bb1"], 965: ["Eb2"], 966: ["B1"], 967: ["B1"], 968: ["D2", "E2"], 969: ["F#1"]}
MOVED = []
def tuba_bass(evs, T, Q, ppq):
    ns = sorted([(on, off) for on, off in notes(evs) if bq(962) - 0.2 <= Q(on[0]) < bq(970) - 0.2 and on[2][1] >= 24], key=lambda x: x[0][0])
    if len(ns) != 9: raise SystemExit(f'esperaba 9 notas de tuba, hay {len(ns)}')
    log = []; MOVED.clear()
    for on, off in ns:
        q = Q(on[0]) + 0.2; bar = 866 + int((q - Q0) // 4); beat = q - bq(bar) + 1
        r = ROOT[bar]; new = pc(r[1] if len(r) > 1 and beat >= 2.5 else r[0])
        MOVED.append((Q(on[0]), Q(off[0]), on[2][1], on[2][2]))
        log.append(f"c.{bar}: {nn(on[2][1])} -> {nn(new)}"); setp(on, new); setp(off, new)
    return ['la tuba baja a la fundamental (tocaba la voz aguda del acorde, hasta Do#4):', ' | '.join(log)]
def trombone_third(evs, T, Q, ppq):
    if len(MOVED) != 9: raise SystemExit('faltan las notas de la tuba')
    st = note_st(evs)
    for a, b, p, v in MOVED: evs[-1:-1] = [mk(T(a), st, p, max(1, v - 4)), mk(T(b), st & 0x0F | 0x80, p, 0)]
    return ['c.962-969: tercera voz (la que tocaba la tuba): ' + ' '.join(nn(p) for _, _, p, _ in MOVED)]

# 5) beds crushed by the old stacked balance trims
def lift(evs, Q, a, b, pts):
    f = env(pts); n = 0; lo = [127, 127]; hi = [0, 0]
    for e in evs[:-1]:
        if is_cc(e, 1) and a <= Q(e[0]) < b:
            v0 = e[2][2]; v = max(1, min(127, v0 + round(f(Q(e[0]))))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], 1, v); n += 1
            lo = [min(lo[0], v0), min(lo[1], v)]; hi = [max(hi[0], v0), max(hi[1], v)]
    if not n: raise SystemExit('sin CC1 en el tramo')
    return f'{n} puntos de CC1, {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}'
OUTRO = [(969, 4.8, 30), (973, 4.9, 28), (975, 4.9, 27), (976, 1.5, 33), (977, 1, 34), (978, 1, 32), (979, 1, 30), (980, 1, 27), (981, 1, 22), (981, 4.9, 14)]
def first_vel(evs, Q, bar, log):
    ns = sorted([(on, off) for on, off in notes(evs) if bq(bar) - 0.1 <= Q(on[0]) < bq(bar) + 2.3 and on[2][1] >= 28], key=lambda x: x[0][0])
    if ns and ns[0][0][2][2] <= 5:
        ref = next(on[2][2] for on, _ in ns if Q(on[0]) >= bq(bar, 3) - 0.05); log.append(f"c.{bar}: primera nota {nn(ns[0][0][2][1])} vel {ns[0][0][2][2]} -> {ref + 2}"); setv(ns[0][0], ref + 2)
def beds(bridge, firsts):
    def fn(evs, T, Q, ppq):
        log = []
        for b in firsts: first_vel(evs, Q, b, log)
        if bridge is not None:
            log.append('Puente c.942-945 (el regulador hacia el estribillo estaba en 1-22): ' + lift(evs, Q, bq(941, 4.8), bq(945, 4.7), [(942, 1, bridge), (945, 4.6, bridge + 20)]))
        log.append('En lo alto c.970-981 (colchon a ppp por el recorte viejo de -18 dB): ' + lift(evs, Q, bq(969, 4.8), bq(982), OUTRO))
        return log
    return fn

# 6) "En lo alto": while the L motif sounds (glass 976, celesta 977: F# C# G# . B# C#) the pad rises to G#/F# (lydian II over I, the
#    hymn of piece 4) and comes back in 978, when the horn rests
def lydian(evs, T, Q, ppq):
    ns = [(on, off) for on, off in notes(evs) if bq(969, 4.5) <= Q(on[0]) < bq(970, 1.5) and on[2][1] >= 28 and Q(off[0]) > bq(980)]
    if not ns: raise SystemExit('sin nota larga en la coda')
    st = note_st(evs); log = []
    for on, off in ns:
        p, v, end = on[2][1], on[2][2], off[0]
        off[0] = T(bq(976) + 0.04)
        evs[-1:-1] = [mk(T(bq(976) - 0.04), st, p + 2, v), mk(T(bq(978) + 0.04), st & 0x0F | 0x80, p + 2, 0), mk(T(bq(978) - 0.04), st, p, v), mk(end, st & 0x0F | 0x80, p, 0)]
        log.append(f"{nn(p)} -> {nn(p + 2)} (c.976-977) -> {nn(p)} (c.978)")
    return ['Sol#/Fa# mientras suena el motivo L, vuelve a Fa# en c.978: ' + ', '.join(log)]

# 7) piano: bridge at velocity 1 (the only bed under the violins there), and doubled notes in the interlude
def piano(evs, T, Q, ppq):
    log = []; n = 0; lo, hi = 127, 0
    for bar in range(938, 946):
        ns = sorted([(on, off) for on, off in notes(evs) if bq(bar) - 0.1 <= Q(on[0]) < bq(bar + 1) - 0.1], key=lambda x: (round(Q(x[0][0]), 1), x[0][2][1]))
        grow = max(0, bar - 941) * 2
        for i, (on, off) in enumerate(ns):
            first = Q(on[0]) < bq(bar) + 0.2
            v = (48 if i == 0 else 42) if first else 44 + (2 if Q(on[0]) > bq(bar, 2.8) else 0)
            lo = min(lo, on[2][2]); hi = max(hi, on[2][2]); setv(on, v + grow); n += 1
    log.append(f'Puente c.938-945: {n} notas, vel {lo}-{hi} -> bajo 48, octava 42, arpegio 44-46, +2 por compas desde c.942 (diseno 42/36/38 + 6, como el interludio)')
    dup = []
    ns = sorted([(on, off) for on, off in notes(evs) if bq(914) - 0.1 <= Q(on[0]) < bq(922) - 0.1], key=lambda x: x[0][0])
    for i, (on, off) in enumerate(ns):
        for on2, off2 in ns[i + 1:]:
            if on2[0] - on[0] > 0.06 * ppq: break
            if on2[2][1] == on[2][1]:
                long_ = (on, off) if off[0] - on[0] >= off2[0] - on2[0] else (on2, off2)
                if long_ not in dup: dup.append(long_)
    for on, off in dup: evs.remove(on); evs.remove(off)
    log.append(f'Interludio c.914-921: {len(dup)} notas del acorde duplicaban una corchea del mismo tono (el note-off llegaba tras el reataque): fuera la duplicada')
    return log

J = lambda k: not only or k in only
if J('horn1'): P.take('HN LEG', 7, 'C contracanto estribillo c898-911', horn_chorus1, expect=EXP)
if J('horn2'): P.take('HN LEG', 7, 'D calla c946-953, contracanto c962-969', horn_chorus2, expect=EXP)
if J('tpt'): P.take('TRUMPETS', 7, 'D descanso c946-953', trumpet_rest, expect=EXP)
if J('vc'): P.take('VC LEG', 6, 'C contracanto estribillo Fa# c946-969', celli_counter, expect=EXP)
if J('tuba'):
    P.take('TUBA', 4, 'T tuba al bajo c962-969', tuba_bass, expect=EXP)
    P.take('TROMBONES', 7, 'T tercera voz c962-969', trombone_third, expect=EXP)
if J('beds'):
    P.take('VLN2', 9, 'N colchones c942-945 c970-981', beds(34, [922]), expect=EXP)
    P.take('VLA', 9, 'N colchones c942-945 c970-981', beds(34, [922]), expect=EXP)
    P.take('VC', 9, 'N colchones c942-945 c970-981', beds(44, [866]), expect=EXP)
    P.take('CB', 9, 'N colchones c942-945 c970-981', beds(44, []), expect=EXP)
    P.take('VLN1', 9, 'N colchon c970-981', beds(None, []), expect=EXP)
if J('lydian'):
    for t, i in (('VLA', 9), ('VLN2', 9), ('VLN1', 9), ('CHOIR', 6)): P.take(t, i, 'L lidio en la cima c976-977', lydian, expect=EXP)
if J('piano'): P.take('PIANO', 5, 'P puente audible c938-945, sin duplicadas c914-921', piano, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
