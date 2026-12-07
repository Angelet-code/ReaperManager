"""«El puente roto», second round (27 nov) after the user's first listen:
violins' melody too loud / attacks (up to marker 39 = bar 396), harmony from bar 400, the cut in the middle, piano floor."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from p05_fix import *      # Piece P (own scratch dir), bq, clear, write_line, find, env, STR ...

VSTR = dict(lead=STR['lead'], vel=STR['vel'], dip={'bow': 4, 'slur': 2})

# ---- 1) VLN1 LEG «La subida» 388-395: composed level (CC1 42-64, it was 48-101), one arch per phrase instead of a swell on
#         every note, and the repeated A5|A5, E5|E5 over the barline tied (a legato patch stumbles on a re-struck unison)
SUB = [([('D5', 388, 1, 1), ('A5', 388, 2, 2, 'bow'), ('F5', 388, 4, 1), ('E5', 389, 1, 3, 'bow')], 0.3),
       ([('C6', 390, 1, 2), ('Bb5', 390, 3, 1), ('A5', 390, 4, 4.5, 'bow')], 0.3),
       ([('G5', 392, 1, 2), ('F5', 392, 3, 1), ('E5', 392, 4, 4, 'bow')], 0.5),
       ([('D5', 394, 1, 1), ('F5', 394, 2, 1), ('A5', 394, 3, 1, 'bow'), ('Bb5', 394, 4, 1), ('A5', 395, 1, 3.5)], 0.3)]
def vln_subida(evs, T, Q, ppq):
    old = clear(evs, Q, bq(388) - 0.1, bq(396) - 0.09, (1, 11, 21))
    txt = write_line(evs, T, SUB, [(388, 1, 40), (388, 2, 46), (389, 1, 52), (389, 3.7, 42), (390, 1, 48), (390, 4, 56), (391, 2, 58), (391, 4.2, 44),
                                   (392, 1, 48), (392, 4, 54), (393, 2, 54), (393, 3.5, 42), (394, 1, 50), (394, 4, 62), (395, 1, 64), (395, 4.2, 48)],
                     108, vib=(34, 56), **VSTR)
    return [f'c.388-395: mismas notas de la melodia ({len(old)} -> 15: La5|La5 y Mi5|Mi5 sobre la barra ahora ligadas, no reatacadas):', ' | '.join(txt),
            'CC1 40-64 (antes 48-101, el nivel del diseno era 42-64), CC11 108 (antes 107-127): un arco por frase en vez de un regulador en cada nota',
            'entradas directas al nivel de la frase; cambios de arco con caida de 4 puntos; adelantos del legato como estaban (inicio 0,07, ligadura 0,06)']

# ---- the same writing for the passacaglia violins (424-431): CC1 swung 27-99 inside every bar
PAS2 = [([('G5', 424, 1, 0.5), ('D6', 424, 1.5, 1, 'bow'), ('Bb5', 424, 2.5, 0.5), ('A5', 424, 3, 1.5, 'bow')], 0.15),
        ([('F6', 425, 1, 1), ('Eb6', 425, 2, 0.5), ('D6', 425, 2.5, 2.5, 'bow')], 0.2),
        ([('G5', 426, 1.5, 0.5), ('Bb5', 426, 2, 0.5), ('D6', 426, 2.5, 0.5, 'bow'), ('C6', 426, 3, 1), ('Bb5', 426, 4, 1, 'bow'), ('A5', 427, 1, 3, 'bow')], 0.2)]
PAS3 = [([('D5', 428, 1, 0.5), ('G5', 428, 1.5, 1, 'bow'), ('Bb5', 428, 2.5, 0.5), ('A5', 428, 3, 1.5, 'bow')], 0.15),
        ([('C6', 429, 1, 1), ('Bb5', 429, 2, 0.5), ('A5', 429, 2.5, 2.5, 'bow')], 0.2),
        ([('G5', 430, 1.5, 0.5), ('Bb5', 430, 2, 0.5), ('Eb6', 430, 2.5, 0.5, 'bow'), ('D6', 430, 3, 1), ('C6', 430, 4, 1, 'bow'), ('A5', 431, 1, 3, 'bow')], 0.2)]
def vln_passac(evs, T, Q, ppq):
    old = clear(evs, Q, bq(424) - 0.1, bq(432) - 0.02, (1, 11, 21))
    txt = write_line(evs, T, PAS2, [(424, 1, 46), (424, 3, 54), (425, 1, 54), (425, 2.5, 58), (425, 4.8, 46), (426, 1.5, 48), (426, 3, 54), (427, 1, 50), (427, 3.8, 34)],
                     108, vib=(34, 58), **VSTR)
    txt += write_line(evs, T, PAS3, [(428, 1, 54), (428, 3, 62), (429, 1, 62), (429, 2.5, 68), (429, 4.8, 56), (430, 1.5, 60), (430, 2.5, 72), (431, 1, 62), (431, 3.8, 42)],
                      110, vib=(40, 66), **VSTR)
    return [f'c.424-431: mismas {len(old)} notas (var. 2 y 3); misma escritura que en c.388-395:', ' | '.join(txt),
            'CC1 46-58 (var. 2) y 54-72 (var. 3), los niveles del diseno; antes 27-99 con un regulador en cada nota']

# ---- 2) harmony 400-403: A -> Eb/G for two bars (V -> Neapolitan, with the melody's D on top of the E flat chord)
#         becomes Gm6 | Eb/G | Bb7 | A: an inner chromatic line E - Eb - D - C# (the lament) into the break
def harm_vln2(evs, T, Q, ppq):
    prev = find(evs, Q, bq(399) - 0.057, pc('E4'), 0.03); on, off = find(evs, Q, bq(400) - 0.056, pc('Eb4'), 0.03); end = off[0]
    prev[1][0] = on[0] - round(0.03 * ppq); setp(on, pc('E4')); setp(off, pc('E4')); off[0] = T(bq(401) + 0.03)
    st = on[2][0]; evs[-1:-1] = [mk(T(bq(401) - 0.03), st, pc('Eb4'), on[2][2]), mk(end, st & 0x0F | 0x80, pc('Eb4'), 0)]
    return ['c.400: Mi b4 -> Mi4 (Sol m6), c.401: Mi b4 (napolitana); el Sol4 de arriba sigue tenido; c.402 Re4, c.403 Mi4 como estaban']
def harm_horns(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(400) - 0.056, pc('Eb4'), 0.03); setp(on, pc('E4')); setp(off, pc('E4'))
    return ['c.400: Sol3 Si b3 Mi b4 -> Sol3 Si b3 Mi4; la voz de arriba baja por semitonos Mi4 - Mi b4 - Re4 - Do#4 (c.400-403)']
def harm_pulse(evs, T, Q, ppq):
    ns = [(on, off) for on, off in notes(evs) if bq(400) - 0.05 <= Q(on[0]) < bq(401) - 0.05]
    if len(ns) != 16 or any(on[2][1] not in (pc('Eb3'), pc('Eb4')) for on, _ in ns): raise SystemExit('pulso c.400 inesperado')
    for on, off in ns: setp(on, on[2][1] - 8); setp(off, off[2][1] - 8)
    return ['c.400: corcheas Mi b3/Mi b4 -> Sol2/Sol3 (la fundamental de Sol m, como en c.398); c.401 sigue en Mi b']
def harm_hn(evs, T, Q, ppq):
    a = find(evs, Q, bq(400, 3) - 0.035, pc('Eb5'), 0.04); b = find(evs, Q, bq(401) - 0.035, pc('D5'), 0.04); c = find(evs, Q, bq(401, 2.5) - 0.036, pc('C5'), 0.04)
    nxt = find(evs, Q, bq(401, 3) - 0.073, pc('Bb4'), 0.04)
    for (on, off), p in ((a, 'D5'), (b, 'Eb5'), (c, 'D5')): setp(on, pc(p)); setp(off, pc(p))
    c[1][0] = nxt[0][0] + round(0.04 * ppq)
    return ['c.400-401: Sol4 Si b4 Mi b5 | Re5 Do5 Si b4  ->  Sol4 Si b4 Re5 | Mi b5 Re5 Si b4',
            'la cima Mi b5 cae ahora sobre su acorde (antes Re5 tenido contra Mi b = septima mayor en el tiempo fuerte); ritmo y CC iguales']

# ---- 3) the cut (410-412): hit, a whole bar of nothing, then another world. A thread across it:
#         the basses' low D comes out from under the hit and IS the pedal of «La rota»; the piano leaves the open fifth D-A
#         of H hanging in the silent bar, and the flute answers it at 413 with R's broken fifth (D - A flat)
def cb_thread(evs, T, Q, ppq):
    ks = find(evs, Q, bq(412) - 0.117, 2, 0.03); on, off = find(evs, Q, bq(412) - 0.057, pc('D2'), 0.03)
    a, b = bq(410, 2.45), bq(412) - 0.058; last = evs[-1]; cst = 0xB0 | (note_st(evs) & 0x0F)
    v1 = next(e[2][2] for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, 1) and Q(e[0]) >= b)
    c11 = next(e[2][2] for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, 11) and Q(e[0]) >= b)
    c21 = next(e[2][2] for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, 21) and Q(e[0]) >= b)
    evs[:] = [e for e in evs[:-1] if not ((is_cc(e, 1) or is_cc(e, 11) or is_cc(e, 21)) and a <= Q(e[0]) < b)] + [last]
    d = ks[1][0] - ks[0][0]; ks[0][0] = T(bq(410, 2.5) - 0.06); ks[1][0] = ks[0][0] + d; on[0] = T(bq(410, 2.5))
    new = [mk(T(a), cst, 11, c11), mk(T(a), cst, 21, c21)]; q = a; lastv = None
    while q < b:
        v = round(5 + (v1 - 5) * ((q - a) / (b - a)) ** 1.5)
        if v != lastv: new.append(mk(T(q), cst, 1, v)); lastv = v
        q += 0.125
    evs[-1:-1] = new
    return [f'c.410.2½-411: el Re2 flautando de «La rota» empieza aqui (antes en c.412), bajo la cola del golpe: CC1 5 -> {v1} de la nada, CC11 {c11}',
            'es la misma nota tenida que ya sonaba hasta c.419: no hay reataque en c.412']
def piano_thread(evs, T, Q, ppq):
    add_note(evs, T, bq(411, 3), 1.6, pc('D5'), 20); add_note(evs, T, bq(411, 3.5), 5.4, pc('A5'), 26)
    return ['c.411.3: Re5 - La5 (la cabeza de H, la quinta justa) a solas en el compas de silencio; el La5 se queda sonando hasta c.413,',
            'donde la flauta contesta Re5 - La b5: la quinta rota de R. El piano no sonaba desde c.387']

# ---- 4) piano floor: the inner notes my first take left at 3-5
def piano_floor(evs, T, Q, ppq):
    n = 0
    for on, off in notes(evs):
        if on[2][2] <= 7: setv(on, 8); n += 1
    return [f'{n} notas interiores (diseno 20-24, quedaban en 3-7) -> vel 8: suenan, y siguen por debajo de la melodia']

JOBS2 = [
 ('vln', 'VLN1 LEG', 4, 'M subida a su nivel c388-395', vln_subida), ('vln2', 'VLN1 LEG', 4, 'M2 passacaglia a su nivel c424-431', vln_passac),
 ('harm', 'VLN2', 4, 'A armonia Solm6 c400', harm_vln2), ('harm', 'HORNS', 4, 'A armonia Solm6 c400', harm_horns),
 ('harm', 'PULSE', 2, 'A armonia Solm6 c400', harm_pulse), ('harm', 'HN LEG', 4, 'A cima sobre su acorde c400-401', harm_hn),
 ('join', 'CB', 4, 'U hilo de Re c410-412', cb_thread), ('join', 'PIANO', 2, 'U quinta de H en el silencio c411', piano_thread),
 ('floor', 'PIANO', 2, 'Q notas interiores audibles', piano_floor)]
if __name__ == '__main__':
    for key, tr, idx, name, fn in JOBS2:
        if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
    if APPLY: save(); print('\naplicado y guardado')
    else: print('\nSIMULACION')
