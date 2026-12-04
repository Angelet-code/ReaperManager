"""«El puente roto» (project bars 372-447, 4/4): revision 27 nov, every change a new take on the active one."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p05'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1284.0, '05', APPLY); EXP = '05 El puente'
def bq(bar, beat=1.0): return 1284 + (bar - 372) * 4 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def near(Q, e, q, tol=0.12): return abs(Q(e[0]) - q) <= tol
def find(evs, Q, q, pitch, tol=0.12):
    hit = [(on, off) for on, off in notes(evs) if on[2][1] == pitch and near(Q, on, q, tol)]
    if len(hit) != 1: raise SystemExit(f'esperaba 1 nota {nn(pitch)} en {q}, hay {len(hit)}')
    return hit[0]
def clear(evs, Q, a, b, ccs):
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= 28]
    for on, off in old:
        if Q(off[0]) > b + 0.2: raise SystemExit(f'nota {nn(on[2][1])} cruza el limite {b}')
        evs.remove(on); evs.remove(off)
    last = evs[-1]
    evs[:] = [e for e in evs[:-1] if not (any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) < b)] + [last]
    return old
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f

def write_line(evs, T, phrases, curve, cc11, lead, vel, dip, vib=None, overlap=0.05):
    """phrases: [([(note, bar, beat, beats[, kind]), ...], gap)]; legato by overlap inside a phrase, a real gap after it"""
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []; f = env(curve)
    for ph, gap in phrases:
        ns = []
        for i, (n, bar, beat, ln, *k) in enumerate(ph):
            kind = 'start' if i == 0 else (k[0] if k else 'slur')
            ns.append([pc(n), bq(bar, beat) - lead[kind], None, kind, bq(bar, beat) + ln])
        for i, x in enumerate(ns): x[2] = ns[i + 1][1] + overlap if i + 1 < len(ns) else x[4] - gap
        q0, q1 = ns[0][1], ns[-1][2]
        for p, on, off, kind, _ in ns:
            new += [mk(T(on), st, p, vel[kind]), mk(T(off), st & 0x0F | 0x80, p, 0)]
            if vib:
                new.append(mk(T(on), cst, 21, vib[0]))
                if off - on >= 1.5:
                    new += [mk(T(on + 0.25 * (off - on)), cst, 21, (vib[0] + vib[1]) // 2), mk(T(on + 0.4 * (off - on)), cst, 21, vib[1])]
        lastv = None; q = q0 - 0.12
        while q <= q1 + 1e-6:
            d = 0
            for p, on, off, kind, _ in ns[1:]:
                if on <= q < on + 0.4: d = dip.get(kind, 0) * (1 - (q - on) / 0.4)
            v = max(1, min(127, round(f(q) - d)))
            if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new += [mk(T(q0 - 0.13), cst, 11, cc11), mk(T(q1 - 0.3), cst, 11, cc11 - 4), mk(T(q1 - 0.12), cst, 11, cc11 - 9)]
    evs[-1:-1] = new
    return [' '.join(n for n, *_ in ph) for ph, _ in phrases]

# leads measured on this piece's validated takes (I / X): starts -0.07, slurs -0.06, vel-80 bow changes -0.01
STR = dict(lead={'start': 0.07, 'slur': 0.06, 'bow': 0.01}, vel={'start': 7, 'slur': 50, 'bow': 80}, dip={'bow': 5, 'slur': 2})
WIND = dict(lead={'start': 0.07, 'slur': 0.05}, vel={'start': 7, 'slur': 53}, dip={'slur': 2})

def lift_job(spans, what):
    """spans: [(bar_a, bar_b, points)] add an offset envelope to CC1 (designed hairpins flattened by the old stacked trims)"""
    def fn(evs, T, Q, ppq):
        log = []
        for a, b, pts in spans:
            f = env(pts); qa, qb = bq(a) - 0.12, bq(b) - 0.1; n = 0; lo = [127, 127]; hi = [0, 0]
            for e in evs[:-1]:
                if is_cc(e, 1) and qa <= Q(e[0]) < qb:
                    v0 = e[2][2]; v = max(1, min(127, v0 + round(f(Q(e[0]))))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], 1, v); n += 1
                    lo = [min(lo[0], v0), min(lo[1], v)]; hi = [max(hi[0], v0), max(hi[1], v)]
            if not n: raise SystemExit(f'sin CC1 en c.{a}-{b}')
            log.append(f'CC1 c.{a}-{b - 1}: +{pts[0][2]}{"" if len(pts) == 1 or pts[-1][2] == pts[0][2] else " -> +" + str(pts[-1][2])}; {n} puntos, {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}')
        return [what] + log
    return fn
BUILD = (388, 404, [(388, 1, 0), (395, 4.9, 6), (396, 1, 14), (403, 4.8, 26)])
HB = (396, 404, [(396, 1, 20), (403, 4.8, 30)]); TB = (400, 404, [(400, 1, 22), (403, 4.8, 30)])
V2 = (424, 428, [(424, 1, 14)]); V3 = (428, 432, [(428, 1, 18)]); H3 = (428, 432, [(428, 1, 20)]); PED = (384, 388, [(384, 1, 14)])

# ---- 1) PIANO: the composed velocities, ported from p05_puente.mjs (what the old balance trims flattened to 1)
def M(n): return pc(n)
DES = {}
def dn(bar, beat, pitch, vel): DES[(pitch if isinstance(pitch, int) else M(pitch), round(bq(bar + 371, beat + 1), 3))] = vel
def pno(bar, beat, spec, v, lh=()):
    p = beat; k = 0
    for tok in spec.split():
        n, ln = tok.split(':'); ln = float(ln)
        if n != 'r': dn(bar, p, n, v[k % len(v)]); k += 1
        p += ln
    for b, bt, pitch, _, vv in lh: dn(b, bt, pitch, vv)
pno(1, 0, "D5:.5 A5:1 F5:.5 E5:2", [40, 46, 38, 34], [[1, 0, "D2", 4, 36], [1, 0, "A2", 4, 30]])
pno(2, 1, "C6:1.5 Bb5:.5 A5:4", [42, 36, 32], [[2, 0, "Bb1", 4, 32], [2, 0, "F2", 4, 28], [3, 0, "G2", 4, 30], [3, 0, "D3", 4, 26]])
pno(4, 0, "G5:1 F5:1 E5:2", [36, 34, 30], [[4, 0, "A1", 4, 32], [4, 0, "E2", 4, 26]])
pno(5, 0, "D5:.5 A5:1 F5:.5 E5:2", [42, 48, 40, 36], [[5, 0, "D2", 4, 36], [5, 0, "A2", 4, 32], [5, 1, "F3", 3, 24]])
pno(6, 1, "D6:1.5 C6:.5 Bb5:2 A5:2", [44, 38, 36, 32], [[6, 0, "Bb1", 4, 34], [6, 0, "F2", 4, 28], [7, 0, "G2", 4, 30], [7, 1, "E3", 3, 24]])
pno(8, 0, "C#5:4", [34], [[8, 0, "A1", 4, 34], [8, 0, "A2", 4, 30], [8, 1, "E3", 3, 24]])
PCN = {'Bbmaj7': ["D4", "A4"], 'A': ["C#4", "E4"], 'Gm7': ["D4", "F4"], 'Dm/F': ["A3", "D4"], 'Eb/G': ["Bb3", "Eb4"], 'A7': ["C#4", "G4"]}
PBN = {'Bbmaj7': "Bb1", 'A': "A1", 'Gm7': "G1", 'Dm/F': "F1", 'Eb/G': "G1", 'A7': "A1"}
for i, sym in enumerate(["Bbmaj7", "A", "Bbmaj7", "A", "Gm7", "Dm/F", "Eb/G", "A7"]):
    dn(9 + i, 0, PBN[sym], 34); dn(9 + i, 0, M(PBN[sym]) + 12, 28)
    for k, n in enumerate(PCN[sym]): dn(9 + i, 1 + k * 0.5, n, 26 + k * 2)
pno(10, 2, "E5:.5 A5:1.5", [32, 36]); pno(12, 2, "C6:1 Bb5:.5 A5:.5", [34, 30, 28]); pno(14, 2, "F5:.5 A5:.5 D6:1", [30, 32, 34])
for v in range(4):
    for i, n in enumerate(["G1", "F1", "Eb1", "D1"]):
        dn(49 + v * 4 + i, 0, M(n) + 12, 38 if v == 3 else 30); dn(49 + v * 4 + i, 0, M(n) + 24, 32 if v == 3 else 24)
pno(61, 0, "G5:.5 D6:1 Bb5:.5 A5:2", [36, 40, 32, 30]); pno(62, 1, "F6:1 Eb6:.5 D6:1.5", [34, 30, 28])
pno(63, 0, "Bb5:1 G5:1 D5:2", [30, 28, 26]); pno(64, 0, "F#5:4", [30])
for i, n in enumerate(["G1", "Eb1", "C2", "D2", "G1", "Eb1", "A1", "D2", "G1"]): dn(65 + i, 0, n, 32); dn(65 + i, 0, M(n) + 12, 26)
pno(65, 0, "G5:.5 D6:1 Bb5:.5 A5:2", [38, 44, 36, 32], [[65, 1, "Bb3", 3, 22], [65, 1.5, "D4", 2.5, 22]])
pno(66, 1, "C6:1.5 Bb5:.5 G5:1", [38, 32, 30], [[66, 1, "G3", 3, 22], [66, 1.5, "Bb3", 2.5, 22]])
pno(67, 0, "Eb5:2 D5:1 C5:1", [32, 30, 28], [[67, 1, "G3", 3, 22], [67, 1.5, "Eb4", 2.5, 22]])
pno(68, 0, "C5:2 A4:2", [30, 26], [[68, 1, "F#3", 3, 22], [68, 1.5, "C4", 2.5, 22]])
pno(69, 0, "G4:.5 D5:1 Bb4:.5 A4:2", [32, 36, 30, 28], [[69, 1, "Bb3", 3, 20]])
pno(70, 2, "Bb4:1 G4:1", [30, 26], [[70, 1, "G3", 3, 20]]); pno(71, 0, "Eb5:2 C5:2", [28, 24], [[71, 1, "G3", 3, 20]])
pno(72, 0, "C5:1 A4:1 F#4:2", [26, 24, 22], [[72, 1, "C4", 3, 20]]); pno(73, 0, "D4:1 A4:1 Bb4:8", [26, 24, 22], [[73, 0.5, "D3", 8, 20]])
SECT = [(372, 388, 20, 'piano solo y bajo los chelos'), (420, 432, 18, 'bajo de la passacaglia'), (432, 436, 0, 'variacion 4'), (436, 448, 17, 'coda')]
def piano_fix(evs, T, Q, ppq):
    log = []; stats = {s[3]: [0, 127, 0, 127, 0] for s in SECT}; miss = []
    for on, off in notes(evs):
        q = Q(on[0]); p = on[2][1]; v0 = on[2][2]
        sec = next((s for s in SECT if bq(s[0]) - 0.1 <= q < bq(s[1]) - 0.1), None)
        if not sec: miss.append((nn(p), round(q, 2))); continue
        key = min((k for k in DES if k[0] == p), key=lambda k: abs(k[1] - q), default=None)
        if key is None or abs(key[1] - q) > 0.06: miss.append((nn(p), round(q, 2))); continue
        v = max(3, DES[key] - sec[2])
        if sec[2] == 0 and v0 >= v - 8: continue          # variation 4 is at its composed level: only the crushed notes
        s = stats[sec[3]]; s[0] += 1; s[1] = min(s[1], v0); s[2] = max(s[2], v0); s[3] = min(s[3], v); s[4] = max(s[4], v); setv(on, v)
    if miss: raise SystemExit(f'notas de piano sin correspondencia en el diseno: {miss}')
    for a, b, k, name in SECT:
        s = stats[name]; log.append(f'c.{a}-{b - 1} {name}: {s[0]} notas, vel {s[1]}-{s[2]} -> {s[3]}-{s[4]} (diseno - {k})')
    return ['velocidades compuestas otra vez (el recorte viejo las habia aplastado a 1: mano izquierda, ecos de H y bajo sin forma):'] + log

# ---- 2) CB pizzicato of the ground (420-431): 10 1 1 1 1 26 27 30 1 26 14 13 -> an even ground that grows by variation
def cb_pizz(evs, T, Q, ppq):
    ns = sorted([(on, off) for on, off in notes(evs) if bq(420) - 0.1 <= Q(on[0]) < bq(432) - 0.2 and on[2][1] >= 28], key=lambda x: x[0][0])
    new = [24, 21, 22, 23, 27, 25, 26, 28, 32, 30, 31, 33]
    if len(ns) != 12: raise SystemExit(f'esperaba 12 pizz, hay {len(ns)}')
    old = [on[2][2] for on, _ in ns]
    for (on, _), v in zip(ns, new): setv(on, v)
    return [f'c.420-431 pizz del bajo de passacaglia: vel {old} -> {new}']

# ---- 3) second wave (396-403): the horns carry the tune alone, the violins leave the octave unison for a rising descant
VN_W2a = [([('F5', 396, 3, 2), ('A5', 397, 1, 1, 'bow'), ('G5', 397, 2, 2), ('E5', 397, 4, 1), ('D5', 398, 1, 2, 'bow'), ('G5', 398, 3, 1), ('Bb5', 398, 4, 1),
            ('C#6', 399, 1, 2, 'bow'), ('A5', 399, 3, 2)], 0.3)]
VN_W2b = [([('Bb5', 400, 1, 4), ('G5', 401, 1, 1, 'bow'), ('Bb5', 401, 2, 1), ('Eb6', 401, 3, 2, 'bow'), ('D6', 402, 1, 4, 'bow'), ('C#6', 403, 1, 3.75, 'bow')], 0.1)]
W2CURVE = [(396, 3, 46), (397, 2, 58), (398, 1, 50), (399, 1, 66), (399, 4.9, 54), (400, 1, 56), (400, 4, 66), (401, 3, 74), (402, 1, 76), (402, 4.9, 88), (403, 1, 88), (403, 4.7, 98)]
def vln_wave2(evs, T, Q, ppq):
    old = clear(evs, Q, bq(396) - 0.09, bq(404) - 0.09, (1, 11, 21))
    txt = write_line(evs, T, VN_W2a, W2CURVE, 112, vib=(38, 60), **STR) + write_line(evs, T, VN_W2b, W2CURVE, 114, vib=(48, 82), **STR)
    return [f'c.396-403: fuera las {len(old)} notas que doblaban a las trompas a la octava; contracanto que sube mientras las trompas cantan:', ' | '.join(txt),
            'entra en el hueco de la cabeza (c.396.3), se mueve donde la trompa aguanta, responde G-Bb-Eb un compas despues (c.401) y se queda en la sensible Do#6 sobre el redoble',
            'no pasa de Mi b6 (el techo del grito sigue siendo del grito); CC1 46 -> 98, CC11 112']
def horn_wave2(evs, T, Q, ppq):
    return lift_job([(396, 404, [(396, 1, 18), (403, 4.8, 8)])], 'c.396-403: mismas notas (la melodia de la segunda ola es ahora solo suya); sube lo que el recorte viejo le quito:')(evs, T, Q, ppq)

# ---- 4) the break (404-410): four octaves of the same cry -> violins + trumpets cry, horns answer underneath, flutes hold a high pedal
HN_BRK = [([('D4', 404, 1, 2), ('F4', 404, 3, 1), ('G4', 404, 4, 1), ('A4', 405, 1, 2), ('C5', 405, 3, 2)], 0.35),
          ([('D5', 406, 1, 1), ('Bb4', 406, 2, 1), ('G4', 406, 3, 2), ('Bb4', 407, 1, 2), ('C5', 407, 3, 1), ('Bb4', 407, 4, 1)], 0.3),
          ([('F4', 408, 1, 2), ('Bb4', 408, 3, 1), ('D5', 408, 4, 1), ('C#5', 409, 1, 1.5), ('D5', 409, 2.5, 0.5), ('E5', 409, 3, 2), ('D5', 410, 1, 1)], 0.0)]
def horn_break(evs, T, Q, ppq):
    old = clear(evs, Q, bq(404) - 0.09, bq(410) + 1.2, (1, 11))
    txt = write_line(evs, T, HN_BRK, [(404, 1, 78), (404, 4, 88), (405, 4.9, 80), (406, 1, 86), (406, 3, 92), (407, 4.9, 84), (408, 1, 88), (409, 1, 96), (409, 3, 102),
                                      (410, 1, 104), (410, 2, 100)], 100, **WIND)
    return [f'c.404-410: fuera las {len(old)} notas del grito a la octava (ya lo llevan violines y trompetas); contracanto de tenor:', ' | '.join(txt),
            'se mueve cuando el grito aguanta y aguanta cuando se mueve, casi siempre en movimiento contrario; en La7 sube Do#-Re-Mi y cae al Re del golpe; CC1 78-104, CC11 100']
FL_BRK = [([('A6', 404, 1, 7.5)], 0.0), ([('Bb6', 406, 1, 6), ('G6', 407, 3, 2)], 0.3), ([('Ab6', 408, 1, 4), ('A6', 409, 1, 5)], 0.0)]
def flutes_break(evs, T, Q, ppq):
    old = clear(evs, Q, bq(404) - 0.09, bq(410) + 1.2, (1, 11, 21))
    txt = write_line(evs, T, FL_BRK, [(404, 1, 70), (405, 4.5, 80), (406, 1, 74), (407, 4.8, 82), (408, 1, 80), (409, 4, 87), (410, 1.9, 80)], 96,
                     lead={'start': 0.05, 'slur': 0.05}, vel={'start': 92, 'slur': 95}, dip={'slur': 2}, vib=(30, 52), overlap=0.04)
    return [f'c.404-410: fuera las {len(old)} notas del grito al unisono con los violines (Re5-Mi b6, tapadas en un tutti ff); pedal agudo:', ' | '.join(txt),
            'La6 sobre Re y Fa/La, Si b6-Sol6 sobre Sol m y Mi b, La b6 (= Sol#, la sexta alemana) que resuelve a La6; respiran dos veces']

# ---- 5) R (412-419): the design names a Phrygian D-E flat shiver; the violas only held D
def vla_shiver(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(412) - 0.05, pc('D4')); end = off[0]; st = on[2][0]; v = on[2][2]
    off[0] = T(bq(414) + 0.03); new = []
    for p, a, b in (('Eb4', bq(414), bq(415)), ('D4', bq(415), bq(417)), ('Eb4', bq(417), bq(418)), ('D4', bq(418), None)):
        new += [mk(T(a - 0.02), st, pc(p), v), mk(T(b + 0.03) if b else end, st & 0x0F | 0x80, pc(p), 0)]
    evs[-1:-1] = new
    return ['c.412-419 (sul pont.): Re4 tenido -> Re4 (412-413) Mi b4 (414) Re4 (415-416) Mi b4 (417) Re4 (418-419): el temblor frigio bajo la flauta;',
            'mismas curvas CC1/CC11; el La4 de los segundos y el Re2 del contrabajo siguen']

# ---- 6) passacaglia var. 4 (432-435): the piano played the head exactly as the coda does four bars later
def piano_var4(evs, T, Q, ppq):
    old = [(on, off) for on, off in notes(evs) if bq(432) - 0.05 <= Q(on[0]) < bq(435) - 0.05 and on[2][1] >= 60]
    for on, off in old: evs.remove(on); evs.remove(off)
    new = [('G4', 432, 1, 1, 34), ('D5', 432, 2, 2, 40), ('Bb4', 432, 4, 1, 32), ('A4', 433, 1, 3, 30), ('F5', 434, 1, 2, 36), ('Eb5', 434, 3, 1, 30), ('D5', 434, 4, 1.6, 27)]
    for n, bar, beat, ln, v in new: add_note(evs, T, bq(bar, beat), ln + 0.12, pc(n), v)
    return [f'c.432-434: fuera {len(old)} notas (G5 D6 Bb5 A5 | F6 Eb6 D6 | Bb5 G5 D5: lo mismo que c.436-437 y que las var. 1 y 2);',
            'H aumentada al doble y una octava abajo: G4 D5 Bb4 | A4 (y su silencio) | F5 Eb5 D5 | el Fa#5 de c.435 se queda como estaba',
            'la coda (c.436) recupera asi el registro agudo como algo nuevo']

# ---- 7) coda (436-440): the cellos doubled the piano's bass four bars running; now a tenor line
def vc_coda(evs, T, Q, ppq):
    log = []
    for q, a, b in ((bq(437), 'Eb3', 'G3'), (bq(438), 'C3', 'Eb3'), (bq(438, 3), 'Eb3', 'G3'), (bq(440), 'G2', 'Bb3')):
        on, off = find(evs, Q, q, pc(a), 0.06); setp(on, pc(b)); setp(off, pc(b)); log.append(f'{a}->{b}')
    on, off = find(evs, Q, bq(439), pc('D3'), 0.06); end = off[0]; setp(on, pc('F#3')); setp(off, pc('F#3')); off[0] = T(bq(439, 3) + 0.04)
    st = on[2][0]; evs[-1:-1] = [mk(T(bq(439, 3) - 0.01), st, pc('C4'), 80), mk(end, st & 0x0F | 0x80, pc('C4'), 0)]
    for e in evs[:-1]:
        if is_cc(e, 1) or is_cc(e, 11):
            d = Q(e[0]) - bq(439, 3)
            if 0 <= d < 0.4:
                v = max(1, e[2][2] - round(5 * (1 - d / 0.4))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
    return ['c.436-440: Re3 | Mi b3 | Do3 Mi b3 | Re3 | Sol2  ->  Re3 | Sol3 | Mi b3 Sol3 | Fa#3 Do4 | Si b3 (' + ', '.join(log) + ', D3->F#3+C4)',
            'ya no dobla Mi b, Do, Re y Sol del bajo del piano: terceras y la septima Do4 que resuelve en Si b3; enlaza con G3 Bb3 | A3 C4 | F#3 | G3 que ya tenia',
            'mismas formas de nota y CC; solo un cambio de arco nuevo en c.439.3 (caida de 5 puntos que se recupera en 0,4 tiempos)']

N = 'N camas sin aplastar c388-431'
JOBS = [
 ('piano', 'PIANO', 2, 'P piano sin aplastar c372-447', piano_fix),
 ('pizz', 'CB', 4, 'P pizz parejo c420-431', cb_pizz),
 ('beds', 'VLN2', 4, N, lift_job([BUILD, V3], 'subida 388-403 y var. 3:')), ('beds', 'VLA', 4, N, lift_job([BUILD, V2, V3], 'subida 388-403, var. 2 y 3:')),
 ('beds', 'VC', 4, N, lift_job([BUILD, V2], 'subida 388-403 y var. 2:')), ('beds', 'CB', 4, N, lift_job([PED, BUILD], 'pedal flautando 384-387 y subida 388-403:')),
 ('beds', 'HORNS', 4, N, lift_job([HB, H3], 'segunda ola 396-403 y var. 3:')),
 ('beds', 'TROMBONES', 3, N, lift_job([TB], 'segunda ola 400-403:')), ('beds', 'TUBA', 1, N, lift_job([TB], 'segunda ola 400-403:')),
 ('wave2', 'HN LEG', 4, 'K trompas llevan el tema c396-403', horn_wave2), ('wave2', 'VLN1 LEG', 4, 'K contracanto que sube c396-403', vln_wave2),
 ('break', 'HN LEG', 4, 'L contracanto ruptura c404-410', horn_break), ('break', 'FLUTES', 2, 'L pedal agudo ruptura c404-410', flutes_break),
 ('shiver', 'VLA', 4, 'S temblor frigio c412-419', vla_shiver),
 ('var4', 'PIANO', 2, 'V var4 aumentada c432-434', piano_var4),
 ('coda', 'VC LEG', 3, 'C tenor no dobla el bajo c436-440', vc_coda)]
if __name__ == '__main__':
    for key, tr, idx, name, fn in JOBS:
        if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
    if APPLY: save(); print('\naplicado y guardado')
    else: print('\nSIMULACION')
