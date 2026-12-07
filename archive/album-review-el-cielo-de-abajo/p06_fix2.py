"""«Los Bajos» (project bars 450-545), second pass 27 nov after the user's ear: «El riff crece» rebuilt, harmony audit
(every clash found with all tracks sounding), the Phrygian ending and the c.505 flash undone, riff in one articulation.
Each change is a new take on the active one. Simulates without --apply."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p06'; os.makedirs(ed.TMP, exist_ok=True)
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1596.0, '06', APPLY); EXP = '06 Los Bajos'
def bq(bar, beat=1.0): return 1596 + (bar - 450) * 4 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def bar_notes(evs, Q, bar, lo=24):
    return sorted([(on, off) for on, off in notes(evs) if on[2][1] >= lo and bq(bar) - 0.12 <= Q(on[0]) < bq(bar + 1) - 0.12], key=lambda x: (x[0][0], x[0][2][1]))
def cc_before(evs, Q, q, num):
    v = None
    for e in sorted(evs[:-1], key=lambda e: e[0]):
        if is_cc(e, num) and Q(e[0]) < q: v = e[2][2]
    return v
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f
def clear(evs, Q, a, b, ccs):
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= 24]
    for on, off in old:
        if Q(off[0]) > b + 0.2: raise SystemExit(f'nota {nn(on[2][1])} cruza el limite {b}')
        evs.remove(on); evs.remove(off)
    last = evs[-1]
    evs[:] = [e for e in evs[:-1] if not (any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) < b)] + [last]
    return old
def write_line(evs, T, phrases, curve, cc11, lead, vel, dip, vib=None, overlap=0.07):
    """Legato by overlap with this piece's validated leads (takes F / W: starts -0.09, slurs -0.17)."""
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []; f = env(curve)
    for ph, gap in phrases:
        ns = []
        for i, (n, bar, beat, ln, *k) in enumerate(ph):
            kind = 'start' if i == 0 else (k[0] if k else 'slur')
            ns.append([pc(n), bq(bar, beat) - lead[kind], None, kind, bq(bar, beat) + ln, ln])
        for i, x in enumerate(ns):
            if i + 1 < len(ns): x[2] = ns[i + 1][1] - 0.04 if ns[i + 1][0] == x[0] else ns[i + 1][1] + overlap
            else: x[2] = x[4] - gap
        q0, q1 = ns[0][1], ns[-1][2]
        for i, (p, on, off, kind, _, ln) in enumerate(ns):
            v = vel[kind]
            if kind == 'start' and ln < 0.5: v = vel.get('short', v)
            if i and ns[i - 1][0] == p: v = vel.get('rep', v)
            new += [mk(T(on), st, p, v), mk(T(off), st & 0x0F | 0x80, p, 0)]
            if vib:
                new.append(mk(T(on), cst, 21, vib[0]))
                if off - on >= 1.5:
                    new += [mk(T(on + 0.25 * (off - on)), cst, 21, (vib[0] + vib[1]) // 2), mk(T(on + 0.4 * (off - on)), cst, 21, vib[1])]
        lastv = None; q = q0 - 0.12
        while q <= q1 + 1e-6:
            d = 0
            for p, on, off, kind, _, ln in ns[1:]:
                if on <= q < on + 0.4: d = dip.get(kind, 0) * (1 - (q - on) / 0.4)
            v = max(1, min(127, round(f(q) - d)))
            if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new += [mk(T(q0 - 0.13), cst, 11, cc11), mk(T(q1 - 0.3), cst, 11, cc11 - 4), mk(T(q1 - 0.12), cst, 11, cc11 - 9)]
    evs[-1:-1] = new
    return [' '.join(n for n, *_ in ph) for ph, _ in phrases]
STR = dict(lead={'start': 0.09, 'slur': 0.17, 'bow': 0.17}, vel={'start': 7, 'short': 64, 'rep': 60, 'slur': 52, 'bow': 80}, dip={'bow': 5, 'slur': 2})

def repitch(evs, Q, bar, delta, want=None):
    ns = bar_notes(evs, Q, bar)
    if len(ns) != 9: raise SystemExit(f'c.{bar}: {len(ns)} notas')
    for i, d in delta.items():
        on, off = ns[i]
        if want and NAMES[on[2][1] % 12] != want[i]: raise SystemExit(f'c.{bar} nota {i}: {nn(on[2][1])}, esperaba {want[i]}')
        setp(on, on[2][1] + d); setp(off, off[2][1] + d)
    return ' '.join(nn(on[2][1]) for on, _ in ns)
UNFLASH = {3: 4, 5: 1, 6: 2, 7: 4, 8: 3}; WF = {3: 'C#', 5: 'Ab', 6: 'F', 7: 'C#', 8: 'C'}      # D flat riff of c.505 -> the F riff again
UNFINAL = {3: 2, 5: -1, 7: 2, 8: 2}; WE = {3: 'C#', 5: 'Ab', 7: 'C#', 8: 'C'}                  # D flat riff of c.536-537 -> the Cm riff again
def one(evs, Q, a, b):
    hit = [(on, off) for on, off in notes(evs) if on[2][1] == pc(a) and bq(536) - 0.2 <= Q(on[0]) < bq(536) + 0.2]
    if len(hit) != 1: raise SystemExit(f'esperaba 1 {a} en c.536, hay {len(hit)}')
    setp(hit[0][0], pc(b)); setp(hit[0][1], pc(b)); return f'c.536-537 {a} -> {b} (Do m, como antes del final frigio)'

# ---- riff tracks: the riff bends to the theme where they met a semitone apart; c.505 and c.536-537 back to the vamp / Cm
def riff_fix(theme472=False, theme528=True, restore=False):
    def fn(evs, T, Q, ppq):
        log = []
        if restore:      # violas 490-497: the two-voice chops go, the riff an octave above the cellos comes back
            st = note_st(evs); n = 0
            for bar in range(490, 498):
                for on, off in bar_notes(evs, Q, bar): evs.remove(on); evs.remove(off)
                pit = ['C4', 'C4', 'C4', 'Eb4', 'C4', 'G4', 'F4', 'Eb4', 'D4'] if bar % 2 == 0 else ['C4', 'C4', 'C4', 'F4', 'C4', 'A4', 'G4', 'F4', 'Eb4']
                base = 66 + 10 * (bar - 490) / 15
                for i, (p, e8, ln) in enumerate(zip(pit, [0, 1, 1.5, 2, 3, 4, 5, 6, 7], [.48, .22, .25, .5, .5, .5, .5, .5, .5])):
                    q = bq(bar) + e8 / 2; v = round(base + ACC[i] * 1.2 + ((bar * 7 + i * 3) % 5 - 2))
                    evs[-1:-1] = [mk(T(q), st, pc(p), v), mk(T(q + ln), st & 0x0F | 0x80, pc(p), 0)]; n += 1
            log.append(f'c.490-497: fuera los golpes a dos voces; vuelve el riff a la octava de los chelos, en rejilla ({n} notas, vel 58-80)')
        if theme472:
            log.append('c.472 riff bajo el Re del tema (Mi b -> Re): ' + repitch(evs, Q, 472, {3: -1}, {3: 'Eb'}))
            log.append('c.473 riff bajo el Si b del tema (La -> Si b): ' + repitch(evs, Q, 473, {5: 1}, {5: 'A'}))
        log.append('c.505 vuelve el riff de Fa (fuera el Re b): ' + repitch(evs, Q, 505, UNFLASH, WF))
        if theme528:
            for bar in (528, 532): log.append(f'c.{bar} riff bajo el Re del tema (Mi b -> Re): ' + repitch(evs, Q, bar, {3: -1}, {3: 'Eb'}))
            log.append('c.533 riff bajo el Si b del tema (La -> Si b): ' + repitch(evs, Q, 533, {5: 1}, {5: 'A'}))
        log.append('c.535 (Si b) riff bajo el Re tenido del tema (Mi b de paso -> Fa): ' + repitch(evs, Q, 535, {6: 2}, {6: 'Eb'}))
        log.append('c.536-537 vuelve el riff de Do m: ' + repitch(evs, Q, 536, UNFINAL, WE) + ' | ' + repitch(evs, Q, 537, UNFINAL, WE))
        for bad in overlaps(evs):      # a repitched note meets the same pitch on the next attack: end the previous one just before
            prev = max((x for x in notes(evs) if x[0][2][1] == bad[2][1] and x[0][0] < bad[0]), key=lambda x: x[0][0])
            prev[1][0] = bad[0] - 10; log.append(f'{nn(bad[2][1])} en {Q(bad[0]):.2f}: la nota anterior acaba 10 ticks antes (sin solape)')
        return log
    return fn
ACC =[8, -6, -4, 0, 8, -2, -4, 7, -2]

def horns505(evs, T, Q, ppq):
    n = 0
    for on, off in bar_notes(evs, Q, 505):
        if on[2][1] == pc('Ab3'): setp(on, pc('A3')); setp(off, pc('A3')); n += 1
    if n != 2: raise SystemExit(f'c.505: {n} La b')
    return ['c.505 golpes La b3 -> La3 (Fa, como el resto del vamp)']
def hn_leg(evs, T, Q, ppq):
    old = clear(evs, Q, bq(498) - 0.3, bq(500) + 0.1, (1, 11))
    if len(old) != 5: raise SystemExit(f'respuesta: {len(old)} notas')
    return ['c.498-499 fuera la respuesta de trompas (Re contra el Mi b del riff, Si b contra su La): ' + ' '.join(nn(on[2][1]) for on, _ in old), one(evs, Q, 'C#4', 'C4')]
def trumpets(evs, T, Q, ppq): return [one(evs, Q, 'C#5', 'C5')]
def trombones(evs, T, Q, ppq): return [one(evs, Q, 'Ab3', 'G3'), one(evs, Q, 'C#3', 'C3')]
def pulse488(evs, T, Q, ppq):
    ns = bar_notes(evs, Q, 488)
    if len(ns) != 8 or any(on[2][1] != pc('C3') for on, _ in ns): raise SystemExit('c.488 pulso inesperado')
    for on, off in ns: setp(on, pc('G2')); setp(off, pc('G2'))
    return ['c.488 (Sol mayor, dominante): el pulso entraba en Do contra el Si de violines y flauta; ahora Sol2 y cae a Do en c.489']

# ---- VLN1 LEG: R in «El riff crece» was chromatic (F#, C#, A flat) over the Dorian vamp and its 2nd statement sat on off-16ths
R1 = [([('C5', 492, 1, .25), ('C5', 492, 1.25, .25), ('G5', 492, 1.5, 1, 'bow'), ('Eb5', 492, 2.5, .5), ('D5', 492, 3, 1)], 0.25),
      ([('A5', 493, 1, .75), ('G5', 493, 1.75, .25), ('F5', 493, 2, 3, 'bow')], 0.3),
      ([('C5', 494, 1, .25), ('C5', 494, 1.25, .25), ('G5', 494, 1.5, 1, 'bow'), ('F5', 494, 2.5, .5), ('Eb5', 494, 3, 1)], 0.25),
      ([('A5', 495, 1, .75), ('G5', 495, 1.75, .25), ('F5', 495, 2, 1, 'bow'), ('Eb5', 495, 3, 2), ('C5', 496, 1, 3.5, 'bow')], 0.3),
      ([('G5', 500, 1, .25), ('G5', 500, 1.25, .25), ('C6', 500, 1.5, 1, 'bow'), ('Bb5', 500, 2.5, .5), ('G5', 500, 3, 1)], 0.25),
      ([('A5', 501, 1, .75), ('G5', 501, 1.75, .25), ('A5', 501, 2, 3, 'bow')], 0.3),
      ([('C6', 502, 1, .25), ('C6', 502, 1.25, .25), ('G6', 502, 1.5, 1, 'bow'), ('F6', 502, 2.5, .5), ('Eb6', 502, 3, 1)], 0.25),
      ([('A6', 503, 1, .75), ('G6', 503, 1.75, .25), ('F6', 503, 2, 2, 'bow'), ('Eb6', 503, 4, 1), ('C6', 504, 1, 3.5, 'bow')], 0.3)]
RC = [(492, 1, 74), (492, 3, 84), (493, 2, 88), (493, 4.8, 70), (494, 1, 76), (494, 3, 86), (495, 2, 90), (496, 1, 88), (496, 4.4, 66),
      (500, 1, 80), (500, 3, 90), (501, 2, 94), (501, 4.8, 76), (502, 1, 84), (502, 3, 96), (503, 2, 102), (504, 1, 98), (504, 4.4, 72)]
K1 = [([('G5', 522, 4.5, .25), ('G5', 522, 4.75, .25), ('C#6', 523, 1, 1, 'bow'), ('Bb5', 523, 2, .5), ('Ab5', 523, 2.5, 1.5, 'bow')], 0.25),
      ([('Eb6', 524, 3, .75), ('D6', 524, 3.75, .25), ('C6', 524, 4, 3, 'bow'), ('Bb5', 525, 3, .5), ('Ab5', 525, 3.5, .5), ('F5', 525, 4, 1)], 0.3),
      ([('C6', 526, 4.5, .25), ('C6', 526, 4.75, .25), ('F6', 527, 1, 1, 'bow'), ('Eb6', 527, 2, .5), ('C#6', 527, 2.5, 1.5, 'bow')], 0.25),
      ([('Bb6', 528, 3, .75), ('A6', 528, 3.75, .25), ('G6', 528, 4, 3, 'bow'), ('F6', 529, 3, .5), ('Eb6', 529, 3.5, .5), ('C#6', 529, 4, 1)], 0.2)]
K2 = [([('Eb6', 530, 1, 3), ('F6', 530, 4, .5), ('G6', 530, 4.5, .5), ('F6', 531, 1, 1, 'bow'), ('G6', 531, 2, 1.5), ('A6', 531, 3.5, 1.5, 'bow'),
        ('Bb6', 532, 1, 2.5, 'bow'), ('A6', 532, 3.5, .5), ('G6', 532, 4, 1), ('F6', 533, 1, 1, 'bow'), ('G6', 533, 2, 2), ('F6', 533, 4, 1, 'bow')], 0.2),
      ([('Ab6', 534, 1, 3), ('G6', 534, 4, .5), ('Eb6', 534, 4.5, .5), ('F6', 535, 1, 2, 'bow'), ('D6', 535, 3, 1), ('F6', 535, 4, 1), ('G6', 536, 1, 7.85, 'bow')], 0.0)]
KC1 = [(522, 4.4, 80), (523, 1, 90), (523, 4, 78), (524, 3, 86), (525, 1, 90), (525, 4.8, 76), (526, 4.4, 84), (527, 1, 96), (527, 4, 84), (528, 3, 96), (529, 1, 98), (529, 4.8, 86)]
KC2 = [(530, 1, 84), (530, 3, 92), (531, 4, 98), (532, 1, 102), (532, 4.9, 94), (533, 3, 100), (533, 4.8, 92), (534, 1, 98), (534, 3, 104), (535, 1, 100), (535, 4.9, 104),
       (536, 1, 102), (537, 1, 106), (537, 3.5, 100), (537, 4.8, 84)]
def vln(evs, T, Q, ppq):
    c = [cc_before(evs, Q, bq(492) - 0.4, n) for n in (1, 11, 21)]
    old = clear(evs, Q, bq(492) - 0.3, bq(505, 3), (1, 11, 21))
    txt = write_line(evs, T, R1, RC, 118, vib=(50, 76), **STR)
    cst = 0xB0 | (note_st(evs) & 0x0F)
    evs[-1:-1] = [mk(T(bq(505, 3)), cst, n, v) for n, v in zip((1, 11, 21), c) if v is not None]
    old2 = clear(evs, Q, bq(522) - 0.2, bq(538) - 0.1, (1, 11, 21))
    t2 = write_line(evs, T, K1, KC1, 118, vib=(52, 78), **STR) + write_line(evs, T, K2, KC2, 122, vib=(56, 84), **STR)
    return [f'c.492-504 R reescrito en Do dorico y en rejilla (fuera Fa#, Do#, La b y la 2a frase a contratiempo de semicorchea; {len(old)} notas):',
            '   ' + ' | '.join(txt[:4]), '   ' + ' | '.join(txt[4:]),
            f'c.522-537 contracanto corregido ({len(old2)} notas): Fa# -> Fa en c.527; c.530 y 533 ya no cruzan al riff ni al Si b del tema; final en Sol6 (Do m)',
            '   ' + ' | '.join(t2)]

# ---- T: the riff alternated Marcato Attack (accents) and Spiccato note by note; one articulation = one attack shape
def all_spicc(marc, spic):
    def fn(evs, T, Q, ppq):
        n = 0; bars = []
        for bar in range(458, 546):
            if len(bar_notes(evs, Q, bar)) != 9: continue
            ks = [(on, off) for on, off in notes(evs) if on[2][1] == marc and bq(bar) - 0.2 <= Q(on[0]) < bq(bar + 1) - 0.2]
            for on, off in ks: setp(on, spic); setp(off, spic); n += 1
            if ks: bars.append(bar)
        return [f'{n} keyswitches de marcato -> spiccato en {len(bars)} compases de riff (c.{bars[0]}-{bars[-1]}); los acentos 3+3+2 quedan en la velocidad']
    return fn

GN = 'G armonia revisada'; TN = 'T riff todo spiccato c458-545'
JOBS = [
 ('g', 'VC', 5, GN + ' c472-537', riff_fix(theme472=True)), ('g', 'VLA', 5, GN + ' c472-537', riff_fix(theme472=True, restore=True)),
 ('g', 'CB', 5, GN + ' c505-537', riff_fix()), ('g', 'BASSOONS', 1, GN + ' c505-537', riff_fix()),
 ('g', 'HORNS', 5, GN + ' c505', horns505), ('g', 'HN LEG', 5, GN + ' c498-537', hn_leg),
 ('g', 'TRUMPETS', 4, GN + ' c536-537', trumpets), ('g', 'TROMBONES', 4, GN + ' c536-537', trombones),
 ('g', 'PULSE', 3, GN + ' c488', pulse488), ('g', 'VLN1 LEG', 5, GN + ' c492-537', vln),
 ('t', 'VC', 5, TN, all_spicc(6, 7)), ('t', 'VLA', 5, TN, all_spicc(6, 7)), ('t', 'CB', 5, TN, all_spicc(4, 5))]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only or f'{key}:{tr}' in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
