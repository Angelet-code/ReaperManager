"""«El taller de los relojes» (project bars 76-179, 6/8): revision 27 nov, every change a new take."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(298.0, '02', APPLY)
EXP = '02 El taller'
def bq(bar, eighth=1.0): return 292 + (bar - 74) * 3 + (eighth - 1) / 2
def at(Q, e, bar, eighth, tol=0.12): return abs(Q(e[0]) - bq(bar, eighth)) <= tol
def inbar(Q, e, b0, b1): return bq(b0) - 0.06 <= Q(e[0]) < bq(b1 + 1) - 0.06
def real(e): return e[2][1] >= 28     # not a keyswitch

BASS = {120: 'E2', 121: 'D2', 122: 'A2', 123: 'D3', 124: 'C3', 125: 'A2', 126: 'F2', 127: 'G2'}   # Em7 Dm7 Am7 Dm7 | Cmaj9 Am7 F G

def harp(evs, T, Q, ppq):
    log = []; hb = {120: 'E3', 121: 'D3', 122: 'A2', 124: 'C3', 125: 'A2'}
    for on, off in notes(evs):
        if inbar(Q, on, 120, 127):
            v0 = on[2][2]; setv(on, 55 if v0 < 5 else v0 + 26)
            for b, n in hb.items():
                if at(Q, on, b, 1) and Q(off[0]) - Q(on[0]) > 2:
                    log.append(f"c.{b}: bajo {nn(on[2][1])} -> {n}"); setp(on, pc(n)); setp(off, pc(n))
        if at(Q, on, 144, 1) and on[2][2] < 20: log.append(f"c.144: {nn(on[2][1])} vel {on[2][2]} -> 55"); setv(on, 55)
    return log + ['c.120-127: velocidades +26 (14-31 -> 40-57)']

def bassoons(evs, T, Q, ppq):
    log = []
    for on, off in notes(evs):
        if inbar(Q, on, 120, 127) and real(on):
            b = int((Q(on[0]) + 0.06 - 292) // 3) + 74; p = pc(BASS[b])
            if p != on[2][1]: log.append(f"c.{b}: {nn(on[2][1])} -> {BASS[b]}"); setp(on, p); setp(off, p)
            v0 = on[2][2]; setv(on, 54 if v0 < 5 else v0 + 24)
        if at(Q, on, 144, 1) and real(on) and on[2][2] < 20: log.append(f"c.144: vel {on[2][2]} -> 56"); setv(on, 56)
    return log + ['c.120-127: velocidades +24']

def vc(evs, T, Q, ppq):
    log = []; lv = {112: 70, 113: 68, 114: 66, 115: 66, 116: 68, 117: 66, 118: 64, 119: 66, 120: 62, 121: 60, 122: 58, 123: 60, 124: 62, 125: 60, 126: 58, 127: 60}
    for on, off in notes(evs):
        if not real(on): continue
        for b, v in lv.items():
            if at(Q, on, b, 1):
                if b >= 120:
                    p = pc(BASS[b])
                    if p != on[2][1]: log.append(f"c.{b}: {nn(on[2][1])} -> {BASS[b]}"); setp(on, p); setp(off, p)
                setv(on, v)
        if at(Q, on, 144, 1) and on[2][2] < 20: log.append(f"c.144: vel {on[2][2]} -> 32"); setv(on, 32)
    return log + ['pizz c.112-119 a 64-70 (antes 75 -> 46 en caida), c.120-127 a 58-62 (antes 1-18)']

def vla_ep(evs, T, Q, ppq):
    log = []
    for on, off in notes(evs):
        if real(on) and inbar(Q, on, 105, 108):
            p = on[2][1]; np_ = p - (6 if p % 12 == 11 else 5)
            log.append(f"{nn(p)}->{nn(np_)}"); setp(on, np_); setp(off, np_)
    return ['c.105-108 una cuarta abajo (septimas paralelas con VLN1 -> decimas): ' + ' '.join(log)]

def vla_lv(evs, T, Q, ppq):
    lv = {112: 62, 113: 60, 114: 58, 115: 58, 116: 60, 117: 58, 118: 58, 119: 60, 120: 56, 121: 54, 122: 54, 123: 52, 124: 56, 125: 54, 126: 54, 127: 56}
    n = 0
    for on, off in notes(evs):
        for b, v in lv.items():
            if real(on) and at(Q, on, b, 4): setv(on, v); n += 1
    return [f'pizz c.112-127 nivelado ({n} notas; antes 69 -> 45 y 15 -> 1)']

def celesta(evs, T, Q, ppq):
    tri = {120: 'D6 B5 G5', 121: 'C6 A5 F5', 122: 'C6 G5 E5', 123: 'A5 F5 D5', 124: 'D6 B5 G5', 125: 'G5 E5 C5', 126: 'C6 A5 F5', 127: 'D6 B5 G5'}
    old = [(on, off) for on, off in notes(evs) if inbar(Q, on, 120, 127)]
    for on, off in old: evs.remove(on); evs.remove(off)
    for b, s in tri.items():
        for k, n in enumerate(s.split()): add_note(evs, T, bq(b, 1 + 2 * k), 0.4, pc(n), [40, 35, 37][k] + (b % 2))
    return [f'c.120-127: {len(old)} notas a contratiempo -> hemiolia de 3 negras por compas (triadas descendentes), vel 35-41']

def horns(evs, T, Q, ppq):
    a, b = bq(120) - 0.2, bq(128) - 0.3
    cc = sorted([e for e in evs if e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == 1], key=lambda e: e[0])
    st = cc[0][2][0]; val = lambda q: ([e[2][2] for e in cc if Q(e[0]) <= q] or [1])[-1]
    va, vb = val(a), val(b); n = 0
    for e in cc:
        if a < Q(e[0]) <= b: e[1][3] = f"{min(127, e[2][2] + 22):02x}"; e[2] = (e[2][0], 1, min(127, e[2][2] + 22)); n += 1
    evs[-1:-1] = [mk(T(a), st, 1, va + 22), mk(T(b) + 1, st, 1, vb)]
    return [f'CC1 c.120-127: +22 en {n} puntos (antes 1-16, ahora 23-38)']

def vln2_ep(evs, T, Q, ppq):
    st = note_st(evs)
    evs[-1:-1] = [mk(T(bq(104) - 0.06), st, 14, 100), mk(T(bq(104) - 0.02), st & 0x0F | 0x80, 14, 0)]
    seq = {104: ('E4', 'A4'), 105: ('D4', 'G4'), 106: ('C4', 'F4'), 107: ('B3', 'E4')}
    for b, (x, y) in seq.items():
        add_note(evs, T, bq(b, 3), 0.45, pc(x), 62); add_note(evs, T, bq(b, 6), 0.45, pc(y), 58)
    ks = [e for e in evs if e[3] == 'E' and e[2][0] & 0xF0 == 0x90 and e[2][1] < 28 and bq(108) - 0.15 < Q(e[0]) < bq(108) + 0.05]
    if not ks: raise SystemExit('VLN2: falta el keyswitch de c.108')
    return ['c.104-107: pizzicato en las corcheas 3 y 6 (Mi-La, Re-Sol, Do-Fa, Si-Mi): con VLN1/VLA quedan las seis corcheas del reloj',
            f'keyswitch pizz antes de c.104; el de c.108 ({nn(ks[0][2][1])}) ya devuelve el arco']

def canon(evs, T, Q, ppq):
    a, b, c = bq(160) - 0.2, bq(164) - 0.2, bq(165) - 0.02; d = round(3 * ppq)
    dead = [(on, off) for on, off in notes(evs) if b <= Q(on[0]) < c]
    for on, off in dead: evs.remove(on); evs.remove(off)
    ncc = len(evs)
    evs[:] = [e for e in evs[:-1] if not (e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and b <= Q(e[0]) < c)] + [evs[-1]]
    n = 0
    for e in evs[:-1]:
        if a <= Q(e[0]) < b: e[0] += d; n += 1
    return [f'c.160-163: la frase entra un compas despues que los violines ({n} eventos +3 negras): canon a la octava',
            f'c.164: fuera la cabeza repetida ({" ".join(nn(o[2][1]) for o, _ in dead)}); la trompa termina su La y respira antes de c.165']

JOBS = [
 ('harm', 'HARP', 1, 'H rearmonizado c120-127', harp), ('harm', 'BASSOONS', 0, 'H rearmonizado c120-127', bassoons),
 ('harm', 'VC', 1, 'H rearmonizado c120-127', vc), ('ep', 'VLA', 1, 'D episodio en decimas c105-108', vla_ep),
 ('harm', 'VLA', 1, 'H pizz nivelado c112-127', vla_lv), ('harm', 'CELESTA', 1, 'H hemiolia c120-127', celesta),
 ('harm', 'HORNS', 1, 'H trompas presentes c120-127', horns), ('ep', 'VLN2', 1, 'E episodio con pizz c104-107', vln2_ep),
 ('canon', 'HN LEG', 1, 'K canon a un compas c160-164', canon)]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
