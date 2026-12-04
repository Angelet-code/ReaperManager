"""«Mercado de neón» (project bars 548-651, 7/8 = 2+2+3): revision 27 nov, every change a new take on the active one.
Positions are (bar, eighth) with eighth 1..7; lengths in eighths."""
import sys, os, random
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p07'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1987.0, '07', APPLY); EXP = '07 Mercado'
_pc = pc
def pc(name): return _pc(name.replace('Db', 'C#').replace('Gb', 'F#').replace('D#', 'Eb').replace('G#', 'Ab').replace('A#', 'Bb'))
def bq(bar, e=1.0): return 1987 + (bar - 548) * 3.5 + (e - 1) * 0.5
def is_cc(x, num): return x[3] == 'E' and x[2][0] & 0xF0 == 0xB0 and x[2][1] == num
def find(evs, Q, q, pitch, tol=0.12):
    hit = [(on, off) for on, off in notes(evs) if on[2][1] == pitch and abs(Q(on[0]) - q) <= tol]
    if len(hit) != 1: raise SystemExit(f'esperaba 1 nota {nn(pitch)} en {q}, hay {len(hit)}')
    return hit[0]
def clear(evs, Q, a, b, ccs, cc_a=None, cc_b=None, lo=24):
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= lo]
    for on, off in old: evs.remove(on); evs.remove(off)
    ca, cb = a if cc_a is None else cc_a, b if cc_b is None else cc_b
    last = evs[-1]
    evs[:] = [x for x in evs[:-1] if not (any(is_cc(x, c) for c in ccs) and ca <= Q(x[0]) < cb)] + [last]
    return old
def cc_before(evs, Q, num, q):
    c = [x for x in evs[:-1] if is_cc(x, num) and Q(x[0]) <= q]
    return sorted(c, key=lambda x: x[0])[-1][2][2] if c else None
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f
def repitch(evs, Q, rows):
    log = []
    for bar, e, a, b in rows:
        on, off = find(evs, Q, bq(bar, e), pc(a)); setp(on, pc(b)); setp(off, pc(b)); log.append(f'c.{bar}.{e} {a}->{b}')
    return log

# ---------------------------------------------------------------- SWAM soloists (CL SOLO / OB SOLO): CC11 = air, notes on the grid
def lift(evs, T, Q, bar, e, pitch, len_e):
    """a phrase-ending note: shorter, dying away, so that real silence follows"""
    on, off = find(evs, Q, bq(bar, e), pc(pitch)); st = on[2][0]; cst = 0xB0 | (st & 0x0F)
    qon, old = Q(on[0]), Q(off[0]); L = len_e / 2
    nxt = min([Q(o[0]) for o, _ in notes(evs) if Q(o[0]) > qon + 0.05], default=1e9)
    lim = min(old + 0.02, nxt - 0.03)
    v0 = cc_before(evs, Q, 11, qon + 0.02)
    inn = [x for x in evs[:-1] if is_cc(x, 11) and qon + 0.02 < Q(x[0]) <= lim]
    pk = max(min(max([x[2][2] for x in inn] + [v0]), v0 + 12), v0 + 3)
    for x in inn: evs.remove(x)
    off[0] = T(qon + L); n = max(4, round(L / 0.0625)); new = []
    for k in range(1, n + 1):
        x = k / n; v = v0 + (pk - v0) * x / 0.4 if x < 0.4 else pk + (4 - pk) * (x - 0.4) / 0.6
        new.append(mk(T(qon + L * x), cst, 11, max(1, round(v))))
    evs[-1:-1] = new
    return f'c.{bar}: {pitch} final {2 * (old - qon):.1f} -> {len_e} corcheas y se apaga; aire despues {2 * (nxt - qon - L):.1f} corcheas'
def fade_end(evs, T, Q, bar, e, pitch):
    on, off = find(evs, Q, bq(bar, e), pc(pitch)); cst = 0xB0 | (on[2][0] & 0x0F)
    qon, qoff = Q(on[0]), Q(off[0]); a = qon + 0.55 * (qoff - qon); v0 = cc_before(evs, Q, 11, a)
    last = evs[-1]; evs[:] = [x for x in evs[:-1] if not (is_cc(x, 11) and a < Q(x[0]) <= qoff + 0.02)] + [last]
    n = max(4, round((qoff - a) / 0.0625))
    evs[-1:-1] = [mk(T(a + (qoff - a) * k / n), cst, 11, max(1, round(v0 + (4 - v0) * k / n))) for k in range(1, n + 1)]
    return f'c.{bar}: {pitch} final se apaga ({v0} -> 4)'
def make_start(evs, T, Q, bar, e, pitch, vel=82, tgt=None):
    """a note that was slurred from the previous phrase becomes a fresh attack after the breath"""
    on, off = find(evs, Q, bq(bar, e), pc(pitch)); cst = 0xB0 | (on[2][0] & 0x0F); qon = Q(on[0])
    tgt = tgt or max([x[2][2] for x in evs[:-1] if is_cc(x, 11) and qon - 0.01 <= Q(x[0]) <= qon + 0.3] or [50])
    last = evs[-1]; evs[:] = [x for x in evs[:-1] if not (is_cc(x, 11) and qon - 0.31 <= Q(x[0]) <= qon + 0.26)] + [last]
    old = on[2][2]; setv(on, vel)
    new = [mk(T(qon - 0.3), cst, 11, round(tgt * 0.5)), mk(T(qon) - 1, cst, 11, round(tgt * 0.6)), mk(T(qon + 0.125), cst, 11, round(tgt * 0.82)), mk(T(qon + 0.25), cst, 11, tgt)]
    i = evs.index(on); evs[i:i] = new[:2]; evs[-1:-1] = new[2:]
    return f'c.{bar}: {pitch} entra de nuevo tras el aire (vel {old} -> {vel}, CC11 {round(tgt * 0.6)} -> {tgt})'
def swam(evs, T, ph, lvl, inst, seed):
    """one legato phrase: ph = [(note, bar, eighth, sounding eighths)], lvl = (start, peak, end) CC11; it dies away at the end"""
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); rng = random.Random(seed); new = []
    ns = []
    for i, (n, bar, e, ln) in enumerate(ph):
        ns.append([pc(n), bq(bar, e) + (0 if i == 0 else rng.uniform(-0.012, 0.012)), ln / 2])
    q0 = ns[0][1]; q1 = ns[-1][1] + ns[-1][2]
    def tgt(q):
        x = (q - q0) / (q1 - q0)
        return lvl[0] + (lvl[1] - lvl[0]) * x / 0.45 if x < 0.45 else lvl[1] + (lvl[2] - lvl[1]) * (x - 0.45) / 0.55
    new += [mk(T(q0 - 0.3), cst, 11, round(tgt(q0) * 0.5)), mk(T(q0 - 0.3), cst, 1, 0 if inst == 'cl' else 1)]
    for i, (p, on, d) in enumerate(ns):
        lastn = i == len(ns) - 1
        off = on + d if lastn else ns[i + 1][1] + 0.07
        end = on + d if lastn else ns[i + 1][1] - 0.01
        t = tgt(on + d / 2)
        vel = 82 + rng.randint(-2, 2) if i == 0 else (97 + rng.randint(-5, 5) if d <= 0.5 else 88 + rng.randint(-4, 4))
        v0 = t * 0.6 if i == 0 else t - (6 if d <= 0.5 else 9)
        new.append(mk(T(on) - (1 if i else 0), cst, 11, max(1, round(v0))))
        new += [mk(T(on), st, p, vel), mk(T(off), st & 0x0F | 0x80, p, 0)]
        if lastn:
            n = max(4, round(d / 0.0625))
            for k in range(1, n + 1):
                x = k / n; v = v0 + (t - v0) * x / 0.4 if x < 0.4 else t + (4 - t) * (x - 0.4) / 0.6
                new.append(mk(T(on + d * x), cst, 11, max(1, round(v))))
        else:
            rise = min(0.3 if i == 0 else d * 0.6, end - on); n = max(1, round(rise / 0.125)); top = t + (2 if d >= 1 else 0)
            for k in range(1, n + 1): new.append(mk(T(on + rise * k / n), cst, 11, max(1, round(v0 + (top - v0) * k / n))))
        if inst == 'ob':                                   # delayed vibrato on CC1, as in the take it replaces
            if d <= 0.5: new.append(mk(T(on), cst, 1, 27))
            else:
                new.append(mk(T(on), cst, 1, 16))
                for k in range(1, 6): new.append(mk(T(on + d * (0.5 + 0.09 * k)), cst, 1, 16 + 6 * k))
        elif i == 1: new.append(mk(T(on), cst, 1, 4))
    evs[-1:-1] = new
    return ' '.join(n for n, *_ in ph)

# 1) CL SOLO: the dance tune ran phrase into phrase; every phrase now ends dying away and leaves a beat of air
def cl_air(evs, T, Q, ppq):
    log = ['c.556-571 y tutti: cada frase acaba apagandose y deja un pulso (2 corcheas) de silencio real:']
    for bar, e, p, ln, nxt in ((556, 5, 'F4', 2, None), (559, 5, 'C5', 1, None), (563, 5, 'F5', 1, (564, 1, 'F4')), (564, 5, 'F4', 2, None),
                               (567, 5, 'C5', 1, (568, 1, 'Ab5')), (620, 5, 'F4', 2, None), (623, 5, 'C5', 1, None),
                               (636, 5, 'F4', 2, None), (639, 5, 'C5', 1, None)):
        log.append(lift(evs, T, Q, bar, e, p, ln))
        if nxt: log.append(make_start(evs, T, Q, *nxt))
    return log

# 2) 572-587: the oboe repeated the clarinet's 16 bars note for note over one long note per bar -> a dialogue
CL_D = [([('F5', 574, 1, 1), ('Eb5', 574, 2, 1), ('C5', 574, 3, 1), ('Ab4', 574, 4, 1), ('Bb4', 574, 5, 1), ('C5', 574, 6, 2),
          ('D5', 575, 1, 2), ('C5', 575, 3, 1), ('Bb4', 575, 4, 1), ('C5', 575, 5, 1)], (52, 64, 56)),
        ([('F5', 578, 1, 2), ('Eb5', 578, 3, 1), ('Db5', 578, 4, 1), ('C5', 578, 5, 3),
          ('G4', 579, 1, 1), ('Bb4', 579, 2, 1), ('Eb5', 579, 3, 2), ('F5', 579, 5, 1)], (54, 66, 58)),
        ([('F3', 580, 1, 1), ('C4', 580, 2, 1), ('Ab3', 580, 3, 1), ('G3', 580, 4, 1), ('F3', 580, 5, 2)], (58, 68, 62)),
        ([('Eb4', 581, 2, 1), ('D4', 581, 3, 1), ('C4', 581, 4, 1), ('D4', 581, 5, 2.5)], (58, 68, 60)),
        ([('C5', 584, 1, 1), ('Bb4', 584, 2, 1), ('Ab4', 584, 3, 1), ('G4', 584, 4, 1), ('F4', 584, 5, 1), ('Eb4', 584, 6, 1), ('D4', 584, 7, 1),
          ('Eb4', 585, 1, 2), ('F4', 585, 3, 2), ('Bb4', 585, 5, 1)], (44, 54, 48)),
        ([('F5', 586, 1, 2), ('Eb5', 586, 3, 1), ('Db5', 586, 4, 1), ('C5', 586, 5, 3),
          ('Eb5', 587, 1, 2), ('G5', 587, 3, 2), ('C5', 587, 5, 2.6)], (46, 56, 48))]
def cl_dialogue(evs, T, Q, ppq):
    old = clear(evs, Q, bq(572) - 0.12, bq(588) - 0.12, (1, 11), lo=0)
    log = [f'c.572-587: fuera las {len(old)} notas largas (una por compas, sin respirar). Dialogo con el oboe:']
    log.append(fade_end(evs, T, Q, 571, 5, 'F5'))
    txt = [swam(evs, T, ph, lv, 'cl', 700 + i) for i, (ph, lv) in enumerate(CL_D)]
    log += ['574-575 responde a la cabeza del oboe: ' + txt[0], '578-579 cierra la primera mitad: ' + txt[1],
            '580-581 la cabeza H en el chalumeau, una octava abajo (el puesto de enfrente): ' + txt[2] + ' · ' + txt[3],
            '584-587 por sextas y terceras bajo el oboe (no al unisono): ' + txt[4] + ' | ' + txt[5]]
    # 3) B' 612-619: one long note per bar (and D5-E5 in unison with the violins) -> an answer and parallel thirds
    old = clear(evs, Q, bq(612) - 0.12, bq(620) - 0.12, (1, 11), cc_a=bq(612) - 0.5, cc_b=bq(620) - 0.2, lo=0)
    a = swam(evs, T, [('G4', 615, 5, 1), ('Bb4', 615, 6, 1), ('C5', 615, 7, 3.2)], (36, 46, 38), 'cl', 801)
    b = swam(evs, T, [('Ab4', 618, 1, 2), ('C5', 618, 3, 2), ('Eb5', 618, 5, 3), ('D5', 619, 1, 2), ('Bb4', 619, 3, 2), ('C5', 619, 5, 1)], (40, 52, 50), 'cl', 802)
    log += [f"c.612-619 (B'): fuera {len(old)} notas largas; contesta en el hueco de los violines (c.615, la respuesta que hacia la flauta a la guitarra): {a}",
            f'c.618-619 sube con los violines por terceras (antes Re-Mi al unisono) y deja 2 corcheas de aire antes de la danza: {b}']
    return log
def ob_dialogue(evs, T, Q, ppq):
    log = ['c.572-587: el oboe ya no repite los 16 compases del clarinete: canta 572-573, 576-577 y 582-587 y deja que el clarinete conteste']
    log.append(lift(evs, T, Q, 572, 5, 'F4', 2)); log.append(lift(evs, T, Q, 573, 5, 'D5', 2.5))
    a = clear(evs, Q, bq(574) - 0.12, bq(576) - 0.12, (1, 11), cc_a=bq(574) - 0.2, cc_b=bq(576) - 0.35, lo=0)
    log.append(lift(evs, T, Q, 577, 6, 'Eb5', 1.8))
    b = clear(evs, Q, bq(578) - 0.12, bq(582) - 0.12, (1, 11), cc_a=bq(578) - 0.08, cc_b=bq(582) - 0.35, lo=0)
    log.append(f'calla c.574-575 ({len(a)} notas) y c.578-581 ({len(b)} notas)')
    log.append(make_start(evs, T, Q, 582, 1, 'F5')); log.append(lift(evs, T, Q, 583, 5, 'C5', 1))
    log.append(make_start(evs, T, Q, 584, 1, 'Ab5')); log.append(fade_end(evs, T, Q, 587, 5, 'F5'))
    return log

# 4) the tutti (620-643): the clarinet doubled the violins an octave below for 24 bars without a breath
def cl_tutti(evs, T, Q, ppq):
    old = clear(evs, Q, bq(628) - 0.12, bq(636) - 0.12, (1, 11), cc_a=bq(628) - 0.03, cc_b=bq(636) - 0.35, lo=0)
    log = [make_start(evs, T, Q, 620, 1, 'F4', tgt=38), fade_end(evs, T, Q, 627, 5, 'F5')]
    log.append(f'c.628-635: calla ({len(old)} notas): la segunda vuelta es de violines y trompas; vuelve en c.636 para la ultima')
    log.append(make_start(evs, T, Q, 636, 1, 'F4'))
    return log

# ---------------------------------------------------------------- sections
# 5) defect: in the last strain the wind figure was one bar late against the harmony (generator index slip):
#    D natural over D flat (642) and D flat over the F major arrival (643)
FIG = {637: ('D', 'F', 'D'), 638: ('C', 'Ab', 'C'), 639: ('D', 'F', 'D'), 640: ('C', 'Ab', 'C'), 641: ('D', 'F', 'D'), 642: ('Db', 'F', 'Db'), 643: ('C', 'A', 'C')}
def fig_fix(octv):
    def fn(evs, T, Q, ppq):
        log = []
        for bar, names in FIG.items():
            ns = sorted([(on, off) for on, off in notes(evs) if bq(bar, 5) - 0.1 <= Q(on[0]) < bq(bar + 1) - 0.1 and on[2][1] >= 24], key=lambda x: x[0][0])
            if len(ns) != 3: raise SystemExit(f'c.{bar}: esperaba 3 notas, hay {len(ns)}')
            old = ' '.join(nn(on[2][1]) for on, _ in ns)
            for (on, off), n in zip(ns, names): setp(on, pc(f'{n}{octv}')); setp(off, pc(f'{n}{octv}'))
            new = ' '.join(nn(on[2][1]) for on, _ in ns)
            if old != new: log.append(f'c.{bar}: {old} -> {new}')
        return ['c.637-643: la figura iba un compas tarde respecto a la armonia (Re natural sobre Re b en 642, Re b sobre el Fa mayor final):'] + log
    return fn
def horns_643(evs, T, Q, ppq):
    return ['c.643: Re b4 sobre Mi b y sobre el Fa mayor final (mismo desfase):'] + repitch(evs, Q, [(643, 3, 'C#4', 'Eb4'), (643, 7, 'C#4', 'F4')])
def perc_612(evs, T, Q, ppq):
    log = []
    for p, v in (('C6', 50), ('E2', 62)):
        on, _ = find(evs, Q, bq(612), pc(p)); log.append(f'c.612.1 {p} vel {on[2][2]} -> {v}'); setv(on, v)
    return ["primer golpe de B' aplastado por el recorte viejo (los demas compases estan a 52/64):"] + log
def vc_620(evs, T, Q, ppq):
    on, _ = find(evs, Q, bq(620), pc('F2')); v = on[2][2]; setv(on, 80)
    return [f'c.620.1 Fa2 pizz vel {v} -> 80: la primera nota del bajo de la danza entera estaba aplastada (el resto 72-81)']

# 6) strain 2 of the tutti (628-635): the horns leave the off-beat stabs and sing a counter-line in long notes
HN = [[('C4', 628, 3, 2), ('Eb4', 628, 5, 3), ('D4', 629, 1, 4), ('F4', 629, 5, 3), ('Ab4', 630, 1, 4), ('F4', 630, 5, 3), ('D4', 631, 1, 4)],
      [('F3', 632, 1, 2), ('Ab3', 632, 3, 2), ('C4', 632, 5, 3), ('Eb4', 633, 1, 2), ('D4', 633, 3, 2), ('F4', 633, 5, 7), ('Ab4', 634, 5, 3),
       ('Bb4', 635, 1, 2), ('G4', 635, 3, 2), ('Ab4', 635, 5, 2.2)]]
HN_CC1 = [[(628, 3, 60), (630, 1, 84), (631, 1, 72), (631, 5, 46)], [(632, 1, 62), (633, 5, 80), (634, 5, 90), (635, 1, 94), (635, 7.2, 72)]]
def horn_counter(evs, T, Q, ppq):
    c11, c1 = cc_before(evs, Q, 11, bq(628)), cc_before(evs, Q, 1, bq(628))
    if c11 is None or c1 is None: raise SystemExit('HORNS: sin CC antes de c.628')
    old = clear(evs, Q, bq(628) - 0.1, bq(636) - 0.1, (1, 11))
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []
    new += [mk(T(bq(628, 3) - 0.14), st, 0, 100), mk(T(bq(628, 3) - 0.10), st & 0x0F | 0x80, 0, 0)]        # KS long (C-1)
    for ph, pts in zip(HN, HN_CC1):
        f = env(pts); ns = [(pc(n), bq(bar, e) - 0.06, bq(bar, e) + ln / 2) for n, bar, e, ln in ph]
        for i, (p, on, end) in enumerate(ns):
            off = ns[i + 1][1] - 0.02 if i + 1 < len(ns) else end
            new += [mk(T(on), st, p, 70 + (i * 7) % 6), mk(T(off), st & 0x0F | 0x80, p, 0)]
        q0, q1 = ns[0][1], ns[-1][2]; q = q0 - 0.1; lastv = None
        new.append(mk(T(q0 - 0.12), cst, 11, 102))
        while q <= q1 + 1e-6:
            d = 0
            for p, on, end in ns[1:]:
                if on <= q < on + 0.3: d = 4 * (1 - (q - on) / 0.3)
            v = max(1, min(127, round(f(q) - d)))
            if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new += [mk(T(q1 - 0.3), cst, 11, 96), mk(T(q1 - 0.12), cst, 11, 88)]
    # back to the stabs exactly as they were: staccato keyswitch and the CC values that were in force before the passage
    new += [mk(T(bq(636) + 0.3), cst, 11, c11), mk(T(bq(636) + 0.3), cst, 1, c1),
            mk(T(bq(636, 3) - 0.14), st, 4, 100), mk(T(bq(636, 3) - 0.10), st & 0x0F | 0x80, 4, 0)]
    evs[-1:-1] = new
    return [f'c.628-635: fuera {len(old)} golpes a contratiempo (la figura de oboes y flautas ya marca el 3); contracanto cantado en notas largas:',
            ' '.join(n for n, *_ in HN[0]) + '  (respira 3 corcheas)  ' + ' '.join(n for n, *_ in HN[1]),
            'se mueve en el grupo de 3, donde la melodia aguanta; terceras y sextas con los violines en los tiempos fuertes; sube contra la escala que baja (c.632)',
            'KS largo en c.628 y staccato otra vez en c.636; CC1 60-94 por frase, CC11 102; al acabar devuelve CC11 ' + str(c11) + ' / CC1 ' + str(c1) + ' (los valores que tenian los golpes)']

# 7) last strain (636-639): the 7th time of the head over the same Fm - Bb vamp -> motif A (the floor of the Bajos) as bass:
#    F - Eb | D | Db | C  =  Fm Fm/Eb | Bb/D | Dbmaj7 | Bb/C, then Fm7 | Bb | Db | Eb-F as before
def lament(rows, what):
    def fn(evs, T, Q, ppq): return [what] + repitch(evs, Q, rows)
    return fn
L_VC = [(636, 5, 'C3', 'Eb2'), (637, 1, 'Bb2', 'D2'), (637, 5, 'F3', 'Bb2'), (638, 1, 'F2', 'Db2'), (638, 5, 'C3', 'Ab2'), (639, 1, 'Bb2', 'C2'), (639, 5, 'F3', 'G2')]
L_TB = [(636, 5, 'F3', 'Eb3'), (637, 1, 'Bb2', 'D3'), (637, 5, 'Bb2', 'D3'), (638, 1, 'F3', 'Db3'), (638, 5, 'F3', 'Db3'), (639, 1, 'Bb2', 'C3'), (639, 5, 'Bb2', 'C3')]
L_HP = [(636, 5, 'C4', 'Eb3'), (637, 1, 'Bb3', 'D3'), (637, 5, 'F4', 'Bb3'), (638, 1, 'F3', 'Db3'), (638, 3, 'C5', 'Db5'), (638, 5, 'C4', 'Ab3'), (638, 7, 'C5', 'Db5'),
        (639, 1, 'Bb3', 'C3'), (639, 5, 'F4', 'G3')]
L_VA = [(638, 3, 'C4', 'Db4'), (638, 7, 'C4', 'Db4')]
L_PU = [(639, 3, 'Ab3', 'Bb3'), (639, 6, 'Eb4', 'D4')]
LW = 'c.636-639: bajo de lamento (motivo A) bajo la ultima cabeza: Fa - Mi b | Re | Re b | Do  (Fm - Fm/Mi b | Si b/Re | Re bmaj7 | Si b/Do):'

# 8) hairpins flattened by the old stacked trims
def lift_cc1(spans, what, only_below=None):
    def fn(evs, T, Q, ppq):
        log = []
        for a, b, pts in spans:
            f = env(pts); n = 0; lo = [127, 127]; hi = [0, 0]
            for x in evs[:-1]:
                if is_cc(x, 1) and a <= Q(x[0]) < b and (only_below is None or x[2][2] < only_below):
                    v0 = x[2][2]; v = max(1, min(127, v0 + round(f(Q(x[0]))))); x[1][3] = f"{v:02x}"; x[2] = (x[2][0], 1, v); n += 1
                    lo = [min(lo[0], v0), min(lo[1], v)]; hi = [max(hi[0], v0), max(hi[1], v)]
            if not n: raise SystemExit('sin CC1 en el tramo')
            log.append(f'CC1 +{pts[0][2]} -> +{pts[-1][2]}: {n} puntos, {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}')
        return [what] + log
    return fn
TUTTI = [(bq(620) - 0.12, bq(644) - 0.1, [(620, 1, 18), (628, 1, 20), (636, 1, 22), (643, 7, 22)])]
BEDS = [(bq(612) - 0.12, bq(620) - 0.3, [(612, 1, 12), (619, 7, 16)])]
NB = "N camas de B' sin aplastar c612-619"
WB = "c.612-619: las camas estaban en CC1 1-30 (diseno 32 -> 50, crecen hacia la danza):"

JOBS = [
 ('fig', 'OBOES', 1, 'X figura con la armonia c637-643', fig_fix(5)), ('fig', 'FLUTES', 3, 'X figura con la armonia c637-643', fig_fix(6)),
 ('fig', 'HORNS', 6, 'X notas del final c643', horns_643),
 ('hits', 'PERC', 3, 'X primer golpe c612', perc_612), ('hits', 'VC', 6, 'X primer pizz c620', vc_620),
 ('air', 'CL SOLO', 1, 'R frases con aire c556-571 c620-643', cl_air),
 ('dialogue', 'OB SOLO', 0, 'D dialogo con el clarinete c572-587', ob_dialogue),
 ('dialogue', 'CL SOLO', 1, 'D dialogo con el oboe c572-587 y terceras c612-619', cl_dialogue),
 ('tutti', 'CL SOLO', 1, 'T calla en la segunda vuelta c628-635', cl_tutti),
 ('tutti', 'HORNS', 6, 'C contracanto segunda vuelta c628-635', horn_counter),
 ('beds', 'VLN2', 6, NB, lift_cc1(BEDS, WB, 60)), ('beds', 'VLA', 6, NB, lift_cc1(BEDS, WB, 60)),
 ('beds', 'VC', 6, NB, lift_cc1(BEDS, WB, 60)), ('beds', 'CB', 6, NB, lift_cc1(BEDS, WB, 60)),
 ('vln', 'VLN1 LEG', 6, 'N violines del tutti sin aplastar c620-643',
  lift_cc1(TUTTI, "c.620-643: la melodia de la danza entera estaba en CC1 35-65, por debajo de B' (80-110); el diseno la queria por encima (62 -> 90):")),
 ('lament', 'VC', 6, 'L bajo de lamento c636-639', lament(L_VC, LW)), ('lament', 'TROMBONES', 5, 'L bajo de lamento c636-639', lament(L_TB, LW)),
 ('lament', 'HARP', 4, 'L bajo de lamento c636-639', lament(L_HP, LW)), ('lament', 'VLA', 6, 'L bajo de lamento c636-639', lament(L_VA, 'c.638: Re b en el acorde (Re bmaj7):')),
 ('lament', 'PULSE', 4, 'L bajo de lamento c636-639', lament(L_PU, 'c.639: el ostinato no choca con Si b/Do:'))]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
