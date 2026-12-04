"""«La luz que encontramos»: balance by MIDI from the measured stems (out/p04_medida/r1). Every change a new take «M medido»."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p04'; os.makedirs(ed.TMP, exist_ok=True)
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(1000.0, '04', APPLY); EXP = '04 La luz'
def bq(bar, beat=1.0): return 994 + (bar - 276) * 3 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def cc_before(evs, Q, q, num):
    v = [e[2][2] for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, num) and Q(e[0]) < q]
    return v[-1] if v else None
def setcc(e, v): v = max(0, min(127, int(round(v)))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
def scale(evs, T, Q, num, b0, b1, fn, log, what):
    """apply fn to CC num in [bar b0, bar b1+1), with an explicit value at the start and the original value restored at the end"""
    a, b = bq(b0) - 0.1, bq(b1 + 1) - 0.1
    va, vb = cc_before(evs, Q, a, num), cc_before(evs, Q, b, num)
    ch = next(e[2][0] for e in evs if is_cc(e, num)) & 15
    inside = [e for e in evs[:-1] if is_cc(e, num) and a <= Q(e[0]) < b]
    lo = [127, 127]; hi = [0, 0]
    for e in inside:
        v0 = e[2][2]; setcc(e, fn(v0)); lo = [min(lo[0], v0), min(lo[1], e[2][2])]; hi = [max(hi[0], v0), max(hi[1], e[2][2])]
    new = []
    if va is not None: new.append(mk(T(a), 0xB0 | ch, num, max(0, min(127, round(fn(va))))))
    if vb is not None: new.append(mk(T(b), 0xB0 | ch, num, vb))
    evs[-1:-1] = new
    log.append(f"c.{b0}-{b1} CC{num} {what}: {len(inside)} puntos" + (f", {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}" if inside else f", valor fijo {va} -> {new[0][2][2]}"))
mul = lambda k: (lambda v: v * k)
add = lambda d: (lambda v: max(1, v + d))

def horn(evs, T, Q, ppq):
    L = []
    scale(evs, T, Q, 11, 326, 333, mul(0.7), L, 'x0.7 (contracanto medido +6 dB sobre la melodia en c.328)'); scale(evs, T, Q, 1, 326, 333, add(-8), L, '-8')
    scale(evs, T, Q, 11, 334, 341, mul(0.75), L, 'x0.75 (melodia 4 dB por encima de la de violines de c.326)')
    scale(evs, T, Q, 11, 342, 349, mul(0.7), L, 'x0.7 (contracanto medido +2.9 dB SOBRE la melodia del climax)'); scale(evs, T, Q, 1, 342, 349, add(-14), L, '-14')
    scale(evs, T, Q, 11, 358, 359, mul(0.77), L, 'x0.77 (recuerdo pp: salia 8 dB sobre la cama)'); scale(evs, T, Q, 1, 358, 359, add(-8), L, '-8')
    return L
def flute(evs, T, Q, ppq):
    L = []
    scale(evs, T, Q, 1, 290, 290, add(-10), L, '-10 (Do#6 salia 7-10 dB sobre el resto de la frase)')
    scale(evs, T, Q, 11, 326, 333, mul(0.62), L, 'x0.62 (doblaje 8a: medido +2.4 dB SOBRE los violines)')
    scale(evs, T, Q, 1, 330, 330, add(-12), L, '-12 (Si6 tenido: +6.6 dB sobre la melodia)')
    scale(evs, T, Q, 11, 346, 349, mul(0.72), L, 'x0.72 (respuestas)'); scale(evs, T, Q, 1, 349, 349, add(-10), L, '-10 (Sol#6 final tapaba el Mi5 de los violines)')
    return L
def vcleg(evs, T, Q, ppq):
    L = []; scale(evs, T, Q, 1, 310, 317, add(-14), L, '-14 (CC1 74-127: melodia 3.6 dB sobre la del coral anterior y 6.6 sobre la siguiente)'); return L
def vln1leg(evs, T, Q, ppq):
    L = []
    scale(evs, T, Q, 1, 318, 325, add(12), L, '+12'); scale(evs, T, Q, 11, 318, 325, mul(1.15), L, 'x1.15 (melodia del tercer coral: la mas baja de las tres y casi tapada por contrabajos y violas)')
    scale(evs, T, Q, 11, 360, 363, mul(1.27), L, 'x1.27'); scale(evs, T, Q, 1, 360, 363, add(6), L, '+6 (respuesta de la coda: quedaba bajo la cama)')
    return L
def cb(evs, T, Q, ppq):
    L = []; scale(evs, T, Q, 11, 302, 349, mul(0.71), L, 'x0.71 = -3 dB (medido 4-6 dB sobre los chelos en todas las secciones, y la medida K se queda corta en graves)'); return L
def vc(evs, T, Q, ppq):
    L = []
    for b in (293, 299, 333, 339, 347): scale(evs, T, Q, 11, b, b, mul(0.56), L, 'x0.56 (Fa#2: esa nota sale 5-7 dB mas fuerte que las vecinas)')
    return L
def vla(evs, T, Q, ppq):
    L = []
    for b in (319, 321, 324): scale(evs, T, Q, 11, b, b, mul(0.65), L, 'x0.65 (La#3: +4-5 dB sobre las vecinas)')
    for b in (311, 313, 316): scale(evs, T, Q, 11, b, b, mul(0.8), L, 'x0.8 (Sib3: +2 dB)')
    return L
def cym(evs, T, Q, ppq):
    L = []; scale(evs, T, Q, 1, 324, 326, lambda v: 24 + (v - 24) * 0.68 if v > 24 else v, L, 'crescendo de plato recortado (pico medido 2 dB sobre la melodia en c.325)'); return L
def horns(evs, T, Q, ppq):
    L = []; scale(evs, T, Q, 11, 342, 349, mul(0.8), L, 'x0.8 = -2 dB (acordes casi al nivel de la melodia)'); return L
def texture(evs, T, Q, ppq):
    n = 0
    for e in evs[:-1]:
        if is_cc(e, 7): setcc(e, e[2][2] - 10 if e[2][2] > 30 else e[2][2]); n += 1
    return [f'CC7 -10 en los {n} puntos por encima de 30 (el bordon del sinte media 3-5 dB sobre la cuerda en flautando en intro y coda)']
def choir(evs, T, Q, ppq):
    pts = [(round(Q(e[0]) - 0, 2), e[2][2]) for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, 0x55)]
    def pos(q):
        b = int((q - 994 + 1e-6) // 3) + 276; return f"{b}:{q - bq(b) + 1:.2f}"
    print('    CC85 actual:', ' '.join(f"{pos(q)}={v}" for q, v in pts))
    return CHOIR_EDIT(evs, T, Q) if CHOIR_EDIT else ['solo lectura']
def CHOIR_EDIT(evs, T, Q):
    last = evs[-1]; ch = next(e[2][0] for e in evs if is_cc(e, 0x55)) & 15
    evs[:] = [e for e in evs[:-1] if not (is_cc(e, 0x55) and bq(313) <= Q(e[0]) < bq(318) - 0.01)] + [last]
    new = []; lastv = None; q = bq(313)
    while q < bq(318) - 0.01:
        v = round(32 + 10 * (q - bq(313)) / 15)
        if v != lastv: new.append(mk(T(q), 0xB0 | ch, 0x55, v)); lastv = v
        q += 0.125
    evs[-1:-1] = new
    return ['CC85 c.313-317: 32 -> 42 en rampa (antes escalon 32 -> 40 en c.317: +5 dB medidos de un compas a otro)']

def horn2(evs, T, Q, ppq):
    L = []; scale(evs, T, Q, 11, 342, 349, mul(0.63), L, 'x0.63 (2a medida: seguia +0.5 dB sobre la melodia; objetivo -3)'); return L
def flute2(evs, T, Q, ppq):
    L = []
    for b, why in ((290, 'Do#6 seguia 6 dB sobre la frase'), (330, 'Si6 seguia sobre la melodia'), (349, 'Sol#6 igualaba al Mi5 de violines')): scale(evs, T, Q, 11, b, b, mul(0.75), L, 'x0.75 (' + why + ')')
    return L
NAME = 'M2 medido'
JOBS = [('HN LEG', 3, horn2), ('FL SSO', 3, flute2)]
for tr, idx, fn in JOBS:
    if not only or tr in only: P.take(tr, idx, NAME, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')