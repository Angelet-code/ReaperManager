"""«Los Bajos» (project bars 450-545, 4/4): revision 27 nov, every change a new take on the active one."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p06'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1596.0, '06', APPLY); EXP = '06 Los Bajos'
def bq(bar, beat=1.0): return 1596 + (bar - 450) * 4 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def setcc(e, v): v = max(1, min(127, int(round(v)))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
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
    """phrases: [([(note, bar, beat, beats[, kind]), ...], gap)]; legato by overlap, a real gap after each phrase.
    Leads are the ones of this piece's validated takes F / W (starts -0.09, slurs -0.17)."""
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
WIND = dict(lead={'start': 0.09, 'slur': 0.15}, vel={'start': 7, 'slur': 54}, dip={'slur': 2})

# ---- 1) the riff, the piece's protagonist, sat at velocity 1 (old stacked balance trims)
ACC = [8, -6, -4, 0, 8, -2, -4, 7, -2]          # the design's accents on the 3+3+2
def riff_levels(spans, k=1.2, extra=None):
    def fn(evs, T, Q, ppq):
        log = []
        for a, b, v0, v1 in spans:
            lo, hi, olo, ohi, n = 127, 0, 127, 0, 0
            for bar in range(a, b):
                ns = bar_notes(evs, Q, bar); base = v0 + (v1 - v0) * (bar - a) / max(1, b - a - 1)
                if len(ns) == 9: tg = [base + ACC[i] * k + ((bar * 7 + i * 3) % 5 - 2) for i in range(9)]
                elif len(ns) == 1: tg = [base + (4 if bar % 2 == 0 else 0)]
                else: raise SystemExit(f'c.{bar}: {len(ns)} notas, esperaba 9 o 1')
                for (on, _), v in zip(ns, tg):
                    olo, ohi = min(olo, on[2][2]), max(ohi, on[2][2]); setv(on, v); lo, hi = min(lo, on[2][2]), max(hi, on[2][2]); n += 1
            log.append(f'c.{a}-{b - 1}: {n} notas, vel {olo}-{ohi} -> {lo}-{hi}')
        if extra: log += extra(evs, T, Q)
        return ['velocidades del riff con sus acentos 3+3+2 (el recorte viejo las habia dejado en 1):'] + log
    return fn
def vc_pizz474(evs, T, Q):
    on, _ = bar_notes(evs, Q, 474)[0]; old = on[2][2]; setv(on, 40); return [f'c.474 primer pizz La b2: vel {old} -> 40']

# ---- 2) scrap percussion: grooves of 458-465 and 490-505 and the booms of the drop were at velocity 1-20
def grp(p): return 'sub' if p < 30 else 'low' if p < 50 else 'mid' if p < 70 else 'st'
def perc_fix(evs, T, Q, ppq):
    ref = {}
    for bar in range(466, 473):
        for on, _ in bar_notes(evs, Q, bar): ref.setdefault((grp(on[2][1]), round((Q(on[0]) - bq(bar)) * 4)), []).append(on[2][2])
    ref = {k: sum(v) / len(v) for k, v in ref.items()}; log = []
    for a, b, d0, d1, sub in ((458, 466, -9, -4, None), (490, 505, 0, 8, (60, 68))):
        olo, ohi, lo, hi, n = 127, 0, 127, 0, 0
        for bar in range(a, b):
            fr = (bar - a) / (b - a - 1)
            for on, _ in bar_notes(evs, Q, bar):
                g = grp(on[2][1]); key = (g, round((Q(on[0]) - bq(bar)) * 4)); old = on[2][2]
                if g == 'sub': v = sub[0] + (sub[1] - sub[0]) * fr
                elif key in ref: v = ref[key] + d0 + (d1 - d0) * fr + ((bar * 5 + key[1]) % 5 - 2)
                else: v = max(old, 52 + d0)
                setv(on, v); olo, ohi, lo, hi, n = min(olo, old), max(ohi, old), min(lo, on[2][2]), max(hi, on[2][2]), n + 1
        log.append(f'c.{a}-{b - 1} groove: {n} golpes, vel {olo}-{ohi} -> {lo}-{hi} (patron de c.466-472 {d0:+d} -> {d1:+d})')
    ns = bar_notes(evs, Q, 505); fill = [70, 64, 72, 70, 76, 74, 80, 76, 84, 88]
    if len(ns) != 10: raise SystemExit(f'relleno c.505: {len(ns)} golpes')
    old = [on[2][2] for on, _ in ns]
    for (on, _), v in zip(ns, fill): setv(on, v)
    log.append(f'c.505 relleno hacia la caida: vel {old} -> {fill}')
    for bar, sv, mv in ((506, 62, 40), (508, 56, 36), (510, 58, 38), (512, 54, 34)):
        ns = bar_notes(evs, Q, bar); old = [on[2][2] for on, _ in ns]
        for on, _ in ns: setv(on, sv if grp(on[2][1]) == 'sub' else mv)
        log.append(f'c.{bar} golpes de la caida: vel {old} -> {[on[2][2] for on, _ in ns]}')
    return ['chatarra otra vez audible (mismos golpes):'] + log
def piano_drop(evs, T, Q, ppq):
    log = []
    for bar, v in ((507, 30), (509, 28), (511, 30), (513, 26)):
        ns = bar_notes(evs, Q, bar)
        if len(ns) != 2: raise SystemExit(f'piano c.{bar}: {len(ns)} notas')
        old = [on[2][2] for on, _ in ns]
        for i, (on, _) in enumerate(ns): setv(on, v if i else v - 6)
        log.append(f'c.{bar}: vel {old} -> {[on[2][2] for on, _ in ns]}')
    return ['octavas graves que contestan a los golpes de la caida (estaban en 1; diseno 40/34):'] + log

# ---- 3) the flute's echo in the drop sat at CC1 101-127 (fff timbre) where the design asks for a far echo (32 -> 24)
def flute_echo(evs, T, Q, ppq):
    n = 0; lo, hi, olo, ohi = 127, 0, 127, 0
    for e in evs[:-1]:
        if is_cc(e, 1) and bq(508) - 0.2 <= Q(e[0]) < bq(512):
            old = e[2][2]; setcc(e, 30 + (old - 66) * 0.55); n += 1; olo, ohi, lo, hi = min(olo, old), max(ohi, old), min(lo, e[2][2]), max(hi, e[2][2])
    if not n: raise SystemExit('sin CC1 en el eco')
    return [f'c.508-511 eco de H: CC1 {olo}-{ohi} -> {lo}-{hi} ({n} puntos, misma forma); notas y CC11 iguales', 'el recuerdo (c.474-489) va a CC1 8-71: el eco queda por debajo, como recuerdo lejano']

# ---- 4) brass stabs 490-505: one unison note at velocity 1 -> chords on the 3+3+2, growing; theme head at 466 entered from CC1 1
def head466(evs, Q):
    n = 0
    for e in evs[:-1]:
        if is_cc(e, 1) and bq(466) - 0.15 <= Q(e[0]) < bq(466) + 0.9 and e[2][2] < 42: setcc(e, 42 + 12 * max(0, Q(e[0]) - bq(466) + 0.1)); n += 1
    return f'c.466 cabeza del tema: la primera nota entraba desde CC1 1; ahora desde 42 ({n} puntos), como en c.470'
def stabs(add, bars, v0, v1, flash=None, head=True):
    def fn(evs, T, Q, ppq):
        st = None; n = 0; log = []
        for bar in bars:
            ns = bar_notes(evs, Q, bar)
            if len(ns) != 2: raise SystemExit(f'c.{bar}: {len(ns)} golpes')
            base = v0 + (v1 - v0) * (bar - bars[0]) / (bars[-1] - bars[0])
            for i, (on, off) in enumerate(ns):
                v = round(base + (6 if i else 0)); setv(on, v); st = on[2][0]
                if flash and bar == flash[0]: setp(on, pc(flash[1])); setp(off, pc(flash[1]))
                evs[-1:-1] = [mk(on[0], st, pc(add), v - 3), mk(off[0], st & 0x0F | 0x80, pc(add), 0)]; n += 1
        log.append(f'c.{bars[0]}-{bars[-1]} golpes en 2.5 y 4: vel 1 -> {v0}-{v1 + 6}, crecen; se anade {add} ({n} notas): terceras del vamp (Mi b en Do m, La-Do en Fa)')
        if flash: log.append(f'c.{flash[0]}: La3 -> {flash[1]} (Re b/Do: el frigio asoma antes de la caida)')
        if head: log.append(head466(evs, Q))
        return log
    return fn

# ---- 5) the riff varied in «El riff crece»: violas leave the octave doubling for chops (490-497), Phrygian flash in 505
FLASH = {3: -4, 5: -1, 6: -2, 7: -4, 8: -3}       # F-bar riff -> D flat riff (C C C Db C Ab F Db C)
FINAL = {3: -2, 5: 1, 7: -2, 8: -2}               # Cm riff -> D flat riff
def repitch(evs, Q, bar, delta):
    ns = bar_notes(evs, Q, bar)
    if len(ns) != 9: raise SystemExit(f'c.{bar}: {len(ns)} notas')
    for i, d in delta.items(): on, off = ns[i]; setp(on, on[2][1] + d); setp(off, off[2][1] + d)
    return ' '.join(nn(on[2][1]) for on, _ in ns)
def riff_var(chops=False):
    def fn(evs, T, Q, ppq):
        log = []
        if chops:
            n = 0
            for bar in range(490, 498):
                ns = bar_notes(evs, Q, bar); st = ns[0][0][2][0]; cm = bar % 2 == 0
                hi_, lo_ = (pc('Eb4'), pc('G3')) if cm else (pc('F4'), pc('A3'))
                for i, (on, off) in enumerate(ns):
                    if i in (0, 4, 7):
                        v = round(66 + (bar - 490) + (4 if i != 4 else 0)); setp(on, hi_); setp(off, hi_); setv(on, v)
                        evs[-1:-1] = [mk(on[0], st, lo_, v - 4), mk(off[0], st & 0x0F | 0x80, lo_, 0)]; n += 1
                    else: evs.remove(on); evs.remove(off)
            log += [f'c.490-497: las violas dejan de doblar el riff a la octava; golpes a dos voces en 1, 2.5 y 4 (marcato): Sol3-Mi b4 en Do m, La3-Fa4 en Fa ({n} golpes)',
                    'el riff queda en chelos y contrabajos (+ fagotes desde 494); en c.498 las violas vuelven al riff: ahi crece']
        log.append('c.505 riff con Re b (frigio) en vez de Fa: ' + repitch(evs, Q, 505, FLASH))
        return log
    return fn

# ---- 6) HN LEG: answer to R in the violins' gap (498-499), handing G to their next entry
def horn_answer(evs, T, Q, ppq):
    c1, c11 = cc_before(evs, Q, bq(498) - 0.3, 1), cc_before(evs, Q, bq(498) - 0.3, 11)
    if [x for x in notes(evs) if bq(497) <= Q(x[0][0]) < bq(500, 2)]: raise SystemExit('ya hay notas de trompa en 497-499')
    last = evs[-1]; evs[:] = [e for e in evs[:-1] if not ((is_cc(e, 1) or is_cc(e, 11)) and bq(497, 4) <= Q(e[0]) < bq(500, 1.5))] + [last]
    txt = write_line(evs, T, [([('Eb4', 498, 1, 1), ('D4', 498, 2, 1), ('C4', 498, 3, 4), ('Bb3', 499, 3, 1), ('G3', 499, 4, 1)], 0.2)],
                     [(498, 1, 62), (498, 3, 72), (499, 2, 76), (499, 4.8, 62)], 104, **WIND)
    cst = 0xB0 | (note_st(evs) & 0x0F); evs[-1:-1] = [mk(T(bq(500, 1.2)), cst, 1, c1), mk(T(bq(500, 1.2)), cst, 11, c11)]
    return [head466(evs, Q), 'c.498-499 (hueco entre las dos frases de R): ' + txt[0] + ' = la cola del tema en espejo; acaba en Sol y los violines recogen Sol5 en c.500',
            f'CC1 62-76, CC11 104; al acabar vuelven a {c1} / {c11}']

# ---- 7) climax: the violins doubled the horns' theme two octaves up for 16 bars -> R as counter-melody, then a descant
K1 = [([('G5', 522, 4.5, .25), ('G5', 522, 4.75, .25), ('C#6', 523, 1, 1, 'bow'), ('Bb5', 523, 2, .5), ('Ab5', 523, 2.5, 1.5, 'bow')], 0.25),
      ([('Eb6', 524, 3, .75), ('D6', 524, 3.75, .25), ('C6', 524, 4, 3, 'bow'), ('Bb5', 525, 3, .5), ('Ab5', 525, 3.5, .5), ('F5', 525, 4, 1)], 0.3),
      ([('C6', 526, 4.5, .25), ('C6', 526, 4.75, .25), ('F#6', 527, 1, 1, 'bow'), ('Eb6', 527, 2, .5), ('C#6', 527, 2.5, 1.5, 'bow')], 0.25),
      ([('Bb6', 528, 3, .75), ('A6', 528, 3.75, .25), ('G6', 528, 4, 3, 'bow'), ('F6', 529, 3, .5), ('Eb6', 529, 3.5, .5), ('C#6', 529, 4, 1)], 0.2)]
K2 = [([('Eb6', 530, 1, 3), ('D6', 530, 4, .5), ('Eb6', 530, 4.5, .5), ('F6', 531, 1, 1, 'bow'), ('G6', 531, 2, 1), ('A6', 531, 3, 2, 'bow'),
        ('Bb6', 532, 1, 2.5, 'bow'), ('A6', 532, 3.5, .5), ('G6', 532, 4, 1), ('F6', 533, 1, 1, 'bow'), ('G6', 533, 2, 1), ('A6', 533, 3, 2, 'bow')], 0.2),
      ([('Ab6', 534, 1, 3), ('G6', 534, 4, .5), ('Eb6', 534, 4.5, .5), ('F6', 535, 1, 2, 'bow'), ('D6', 535, 3, 1), ('F6', 535, 4, 1), ('G6', 536, 1, 7.85, 'bow')], 0.0)]
KC1 = [(522, 4.4, 80), (523, 1, 90), (523, 4, 78), (524, 3, 86), (525, 1, 90), (525, 4.8, 76), (526, 4.4, 84), (527, 1, 96), (527, 4, 84), (528, 3, 96), (529, 1, 98), (529, 4.8, 86)]
KC2 = [(530, 1, 84), (530, 3, 92), (531, 4, 98), (532, 1, 102), (532, 4.9, 94), (533, 3, 100), (533, 4.8, 92), (534, 1, 98), (534, 3, 104), (535, 1, 100), (535, 4.9, 104),
       (536, 1, 102), (537, 1, 106), (537, 3.5, 100), (537, 4.8, 84)]
def vln_climax(evs, T, Q, ppq):
    old = clear(evs, Q, bq(522) - 0.2, bq(538) - 0.1, (1, 11, 21))
    txt = write_line(evs, T, K1, KC1, 118, vib=(52, 78), **STR) + write_line(evs, T, K2, KC2, 122, vib=(56, 84), **STR)
    return [f'c.522-537: fuera las {len(old)} notas que doblaban el tema de las trompas dos octavas arriba (y luego a las trompetas una octava arriba)',
            'c.522-529, R como contracanto (el motivo de la rota es dueno del agudo): entra cuando la trompa aguanta o calla, y su Do# cae en el golpe de Re b:', '   ' + ' | '.join(txt[:4]),
            'c.530-537, cuando entran las trompetas con el tema: descant cantado que aguanta cuando el tema se mueve y se mueve cuando aguanta:', '   ' + ' | '.join(txt[4:]),
            'techo Si b6 (c.528 y 532); CC1 76-106, CC11 118/122, vibrato CC21 52-84']

# ---- 8) the ending: A flat - B flat - Cm tutti with roll and crash -> the tutti lands on D flat over C (Phrygian) and the tonic
#        only arrives at 538, pp, in the cellos' riff
def final_riff(evs, T, Q, ppq):
    log = ['c.536-537 riff sobre Re b (Do pedal): ' + repitch(evs, Q, 536, FINAL) + ' | ' + repitch(evs, Q, 537, FINAL)]
    for bad in overlaps(evs):      # a repitched note now meets the same pitch on the next attack: end it just before
        prev = max((x for x in notes(evs) if x[0][2][1] == bad[2][1] and x[0][0] < bad[0]), key=lambda x: x[0][0])
        prev[1][0] = bad[0] - 10; log.append(f'{nn(bad[2][1])} en {Q(bad[0]):.2f}: la nota anterior acaba 10 ticks antes (sin solape)')
    return log
def final_note(pairs, what):
    def fn(evs, T, Q, ppq):
        log = []
        for a, b in pairs:
            hit = [(on, off) for on, off in notes(evs) if on[2][1] == pc(a) and bq(536) - 0.2 <= Q(on[0]) < bq(536) + 0.2]
            if len(hit) != 1: raise SystemExit(f'esperaba 1 {a} en c.536, hay {len(hit)}')
            setp(hit[0][0], pc(b)); setp(hit[0][1], pc(b)); log.append(f'{a} -> {b}')
        return [f'c.536-537 {what}: ' + ', '.join(log)]
    return fn

PN = 'P riff sin aplastar c458-505'; VN = 'V riff variado c490-505'; EN = 'E final frigio c536-537'
JOBS = [
 ('levels', 'VC', 5, PN, riff_levels([(458, 466, 60, 64), (466, 474, 58, 64), (490, 506, 72, 82)], extra=vc_pizz474)),
 ('levels', 'VLA', 5, PN, riff_levels([(462, 474, 54, 58), (490, 506, 66, 76)])),
 ('levels', 'CB', 5, PN, riff_levels([(458, 474, 54, 54), (490, 506, 64, 74)])),
 ('levels', 'BASSOONS', 1, 'P riff sin aplastar c494-505', riff_levels([(494, 506, 56, 66)], k=1.0)),
 ('levels', 'PERC', 2, 'P chatarra sin aplastar c458-512', perc_fix),
 ('levels', 'PIANO', 3, 'P piano de la caida c507-513', piano_drop),
 ('echo', 'FL SSO', 5, 'E eco lejano c508-511', flute_echo),
 ('stabs', 'TROMBONES', 4, 'S golpes con acorde c490-504', stabs('Eb3', list(range(490, 505, 2)), 62, 76)),
 ('stabs', 'HORNS', 5, 'S golpes con acorde c491-505', stabs('C4', list(range(491, 506, 2)), 58, 74, flash=(505, 'Ab3'), head=False)),
 ('var', 'VLA', 5, VN, riff_var(chops=True)), ('var', 'VC', 5, VN, riff_var()), ('var', 'CB', 5, VN, riff_var()), ('var', 'BASSOONS', 1, 'V riff variado c505', riff_var()),
 ('answer', 'HN LEG', 5, 'H respuesta a R c498-499', horn_answer),
 ('climax', 'VLN1 LEG', 5, 'K contracanto climax c522-537', vln_climax),
 ('final', 'VC', 5, EN, final_riff), ('final', 'VLA', 5, EN, final_riff), ('final', 'CB', 5, EN, final_riff), ('final', 'BASSOONS', 1, EN, final_riff),
 ('final', 'HN LEG', 5, EN, final_note([('C4', 'C#4')], 'trompas')), ('final', 'TRUMPETS', 4, EN, final_note([('C5', 'C#5')], 'trompetas')),
 ('final', 'TROMBONES', 4, EN, final_note([('G3', 'Ab3'), ('C3', 'C#3')], 'trombones')), ('final', 'VLN1 LEG', 5, EN, final_note([('G6', 'Ab6')], 'violines'))]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only or f'{key}:{tr}' in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
