"""«La luz que encontramos» (project bars 278-369, 3/4): revision 27 nov, every change a new take."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1000.0, '04', APPLY); EXP = '04 La luz'
def bq(bar, beat=1.0): return 994 + (bar - 276) * 3 + (beat - 1)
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

def write_line(evs, T, phrases, curve, cc11, lead, vel, dip, vib=None):
    """phrases: [([(note, bar, beat, beats[, kind]), ...], gap)]; legato by overlap inside a phrase, a real gap after it"""
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []; f = env(curve)
    for ph, gap in phrases:
        ns = []
        for i, (n, bar, beat, ln, *k) in enumerate(ph):
            kind = 'start' if i == 0 else (k[0] if k else 'slur')
            ns.append([pc(n), bq(bar, beat) - lead[kind], None, kind, bq(bar, beat) + ln])
        for i, x in enumerate(ns): x[2] = ns[i + 1][1] + 0.05 if i + 1 < len(ns) else x[4] - gap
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

STR = dict(lead={'start': 0.08, 'slur': 0.06, 'bow': 0.02}, vel={'start': 7, 'slur': 50, 'bow': 80}, dip={'bow': 5, 'slur': 2})
WIND = dict(lead={'start': 0.08, 'slur': 0.07}, vel={'start': 7, 'slur': 54}, dip={'slur': 2})

# ---- 1) c.325: the chorale's last bar turns to the dominant (B) instead of sitting on E before the hymn arrives on E
def dom_vln2(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(325) - 0.05, pc('E4')); prev = find(evs, Q, bq(324) - 0.05, pc('F#4'))
    prev[1][0] = on[0] - round(0.03 * ppq); setp(on, pc('F#4')); setp(off, pc('F#4'))
    return ['c.325: Mi4 -> Fa#4 (quinta de Si; el Fa#4 anterior se corta antes para re-atacar)']
def dom_vla(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(325) - 0.05, pc('Ab3')); nxt = find(evs, Q, bq(326) - 0.06, pc('B3'))
    setp(on, pc('B3')); setp(off, pc('B3')); off[0] = nxt[0][0] - round(0.03 * ppq)
    return ['c.325: Sol#3 -> Si3 (el La#3 de c.324 resuelve subiendo: el #4 lidio)']
def dom_bass(old, new):
    def fn(evs, T, Q, ppq):
        on, off = find(evs, Q, bq(324) - 0.06, pc(old))
        if not near(Q, off, bq(326) - 0.02): raise SystemExit('bajo: la nota no dura dos compases')
        off[0] = T(bq(325) - 0.02); add_note(evs, T, bq(325) - 0.05, 3.03, pc(new), 66)
        return [f'c.324-325: {old} de dos compases -> {old} (c.324) + {new} (c.325): Fa#/Mi - Si - Mi']
    return fn
def dom_choir(evs, T, Q, ppq):
    for a, b in (('Ab3', 'Eb4'), ('E4', 'F#4')):
        on, off = find(evs, Q, bq(325), pc(a), 0.06); setp(on, pc(b)); setp(off, pc(b))
    return ['c.325: Sol#3 Si3 Mi4 -> Si3 Re#4 Fa#4']
def dom_harp(evs, T, Q, ppq):
    for a, b, d in (('E3', 'B2', 0), ('Ab3', 'F#3', 0.08), ('E4', 'B3', 0.16)):
        on, off = find(evs, Q, bq(325) + d, pc(a), 0.05); setp(on, pc(b)); setp(off, pc(b))
    add_note(evs, T, bq(325) + 0.24, 2.8, pc('Eb4'), 42)
    return ['c.325: acorde rodado Mi3 Sol#3 Mi4 -> Si2 Fa#3 Si3 Re#4']

# ---- 2) beds of A' (326-341): CC1 sat at 1-28 from the old stacked balance trims (-11.5 dB), lower than the first hymn
def lift(evs, T, Q, ppq):
    f = env([(326, 1, 16), (333, 1, 16), (335, 1, 10), (341, 3, 10), (342, 1, 0)]); a, b = bq(326) - 0.065, bq(342); n = 0; lo = [127, 127]; hi = [0, 0]
    for e in evs[:-1]:
        if is_cc(e, 1) and a <= Q(e[0]) < b:
            v0 = e[2][2]; v = min(127, v0 + round(f(Q(e[0])))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], 1, v); n += 1
            lo = [min(lo[0], v0), min(lo[1], v)]; hi = [max(hi[0], v0), max(hi[1], v)]
    return [f'CC1 c.326-341: +16 (c.326-333) -> +10 (c.335-341), a 0 en c.342; {n} puntos, {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}']

# ---- 3) A' second phrase (334-341): the horns take the lead with H in E major, the violins float a descant above
HN_LEAD = [([('E4', 334, 1, 1), ('B4', 334, 2, 2), ('Ab4', 335, 1, 1), ('F#4', 335, 2, 2)], 0.3),
           ([('Eb5', 336, 2, 2), ('C#5', 337, 1, 2), ('B4', 337, 3, 1)], 0.25),
           ([('C#5', 338, 1, 2), ('E5', 338, 3, 1), ('C#5', 339, 1, 1), ('A4', 339, 2, 1), ('F#4', 339, 3, 1)], 0.3),
           ([('E4', 340, 1, 1), ('B4', 340, 2, 2), ('Ab4', 341, 1, 2.2)], 0.0)]
def horn_lead(evs, T, Q, ppq):
    old = clear(evs, Q, bq(334) - 0.09, bq(342) - 0.09, (1, 11))
    txt = write_line(evs, T, HN_LEAD, [(334, 1, 50), (335, 1, 64), (335, 3.9, 52), (336, 2, 56), (337, 1, 70), (337, 3.9, 56), (338, 1, 60), (338, 3, 74),
                                       (339, 3.9, 58), (340, 1, 58), (340, 2.5, 68), (341, 3.3, 44)], 112, **WIND)
    return [f'c.334-341: fuera las {len(old)} blancas con puntillo de relleno; las trompas cantan H en Mi mayor (la melodia):', ' | '.join(txt),
            'respiraciones reales entre las 4 frases; CC1 50-74 por arcos, CC11 112']
VN_DESC = [([('Ab5', 334, 1, 3), ('Bb5', 335, 1, 3, 'bow'), ('B5', 336, 1, 1), ('Ab5', 336, 2, 2, 'bow'), ('E5', 337, 1, 2), ('Ab5', 337, 3, 1, 'bow'),
             ('A5', 338, 1, 4), ('C#6', 339, 2, 4, 'bow'), ('B5', 340, 3, 3)], 0.1)]
def vln_descant(evs, T, Q, ppq):
    old = clear(evs, Q, bq(334) - 0.09, bq(342) - 0.08, (1, 11, 21))
    txt = write_line(evs, T, VN_DESC, [(334, 1, 40), (336, 1, 54), (337, 3.9, 44), (339, 2, 58), (340, 3, 52), (341, 3.9, 38)], 100, vib=(42, 62), **STR)
    return [f'c.334-341: fuera la 2a frase original ({len(old)} notas: la que en c.294-301 no gustaba); contracanto largo sobre las trompas:', ' | '.join(txt),
            'La#5 -> Si5 (el #4 lidio que resuelve), movimiento contrario a las trompas; CC1 40-58, CC11 100 (por debajo de la melodia)']

# ---- 4) climax (342-349): horns were at CC1 1-45 (old trims, -14.5 dB) on one note a bar; now a real counter-line
HN_CLIMAX = [([('Ab4', 342, 2, 2), ('F#4', 343, 1, 1), ('Bb4', 343, 2, 2), ('B4', 344, 1, 2.7)], 0.1),
             ([('E5', 345, 1, 2), ('C#5', 345, 3, 1), ('A4', 346, 1, 2), ('E5', 346, 3, 1)], 0.3),
             ([('C#5', 347, 1, 2), ('Eb5', 347, 3, 1), ('E5', 348, 1, 1.5), ('Eb5', 348, 2.5, 1.5), ('B4', 349, 1, 3)], 0.15)]
def horn_climax(evs, T, Q, ppq):
    old = clear(evs, Q, bq(342) - 0.09, bq(350) - 0.02, (1, 11))
    txt = write_line(evs, T, HN_CLIMAX, [(342, 2, 66), (343, 3, 78), (344, 3.6, 72), (345, 1, 84), (345, 2, 88), (346, 3.9, 76), (347, 1, 74), (348, 1, 80),
                                         (348, 3, 70), (349, 1.5, 60), (349, 3.9, 36)], 118, **WIND)
    return [f'c.342-349: fuera las {len(old)} notas largas (CC1 1-45); contracanto que se mueve donde la melodia aguanta:', ' | '.join(txt),
            'decimas con los violines en la cima (Mi5 bajo Sol#6, c.345); el 4-3 de Si (Mi5 -> Re#5, c.348) es suyo; CC1 66-88 -> 36 al final']

# ---- 5) flute: no folded octaves, out when the horns lead, back with answers after the peak
def flute_clean(evs, T, Q, ppq):
    b6 = find(evs, Q, bq(329, 3) - 0.06, pc('B6')); cs = find(evs, Q, bq(330) - 0.06, pc('C#6')); b6b = find(evs, Q, bq(330, 3) - 0.07, pc('B6'))
    for e in cs + b6b: evs.remove(e)
    b6[1][0] = b6b[1][0]
    a, b = bq(329, 3) + 0.1, bq(331) - 0.075; last = evs[-1]; cst = 0xB0 | (note_st(evs) & 0x0F)
    evs[:] = [e for e in evs[:-1] if not ((is_cc(e, 1) or is_cc(e, 11)) and a <= Q(e[0]) < b)] + [last]
    f = env([(329, 3.1, 56), (330, 2, 66), (330, 3.9, 60)]); q = a; new = [mk(T(a), cst, 11, 127)]; lastv = None
    while q < b:
        v = round(f(q))
        if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
        q += 0.125
    evs[-1:-1] = new
    old = clear(evs, Q, bq(334) - 0.09, bq(337), ())
    return ['c.329-330: Si6 ligado 4 tiempos (antes Do#6 -> Si6, un salto de 7a por el plegado de octava del generador)',
            f'c.334-336: fuera {len(old)} notas (doblaba a saltos la frase que ya no esta y se cortaba en mitad); la flauta calla mientras cantan las trompas']
FL_ANS = [([('E6', 346, 2, 0.5), ('A6', 346, 2.5, 0.5), ('Ab6', 346, 3, 1), ('F#6', 347, 1, 2)], 0.2),
          ([('B5', 348, 2, 0.5), ('Eb6', 348, 2.5, 0.5), ('F#6', 348, 3, 1), ('Ab6', 349, 1, 3)], 0.4)]
def flute_answers(evs, T, Q, ppq):
    clear(evs, Q, bq(346, 2) - 0.2, bq(350) - 0.02, (1, 11, 21))
    txt = write_line(evs, T, FL_ANS, [(346, 2, 52), (347, 1, 68), (347, 3, 48), (348, 2, 54), (349, 1.5, 70), (349, 3.9, 36)], 122, vib=(30, 55),
                     lead={'start': 0.08, 'slur': 0.07}, vel={'start': 7, 'slur': 50}, dip={'slur': 2})
    return ['c.346-349: la flauta vuelve en los huecos de la melodia (antes callaba en todo el climax):', ' | '.join(txt),
            'cuarta que sube y pasos; acaba en Sol#6 (la tercera arriba, abierta) sobre el Mi5 de los violines']

JOBS = [
 ('dom', 'VLN2', 3, 'D dominante c325', dom_vln2), ('dom', 'VLA', 3, 'D dominante c325', dom_vla),
 ('dom', 'VC', 3, 'D dominante c325', dom_bass('E3', 'B2')), ('dom', 'CB', 3, 'D dominante c325', dom_bass('E2', 'B1')),
 ('dom', 'CHOIR', 2, 'D dominante c325', dom_choir), ('dom', 'HARP', 3, 'D dominante c325', dom_harp),
 ('beds', 'VLN2', 3, 'N camas sin aplastar c326-341', lift), ('beds', 'VLA', 3, 'N camas sin aplastar c326-341', lift),
 ('beds', 'VC', 3, 'N camas sin aplastar c326-341', lift), ('beds', 'CB', 3, 'N camas sin aplastar c326-341', lift),
 ('lead', 'HN LEG', 3, 'K trompas cantan H c334-341', horn_lead), ('lead', 'VLN1 LEG', 3, 'K contracanto sobre trompas c334-341', vln_descant),
 ('climax', 'HN LEG', 3, 'L contracanto climax c342-349', horn_climax),
 ('flute', 'FL SSO', 3, 'F sin saltos c330 y calla c334-336', flute_clean), ('climax', 'FL SSO', 3, 'G respuestas climax c346-349', flute_answers)]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
