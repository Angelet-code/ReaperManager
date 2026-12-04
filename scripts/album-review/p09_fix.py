"""«Engranajes de guerra» (project bars 736-863, 7/8 -> 4/4 -> 7/8): revision 27 nov, every change a new take on the active one."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p09'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
P = Piece(2604.0, '09', APPLY); EXP = '09 Engranajes'
def bq(bar, off=0.0):
    """quarter-note position of a project bar (+ offset in quarters)"""
    k = bar - 735
    if k <= 32: q = 2604 + (k - 1) * 3.5
    elif k <= 112: q = 2716 + (k - 33) * 4
    elif k <= 124: q = 3036 + (k - 113) * 3.5
    else: q = 3078 + (k - 125) * 4
    return q + off
def bar_of(q):
    b = 736
    while bq(b + 1) <= q + 0.12: b += 1
    return b
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def setcc(e, v): v = max(1, min(127, int(round(v)))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
def rng(evs, Q, a, b, lo=28): return sorted([(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b and on[2][1] >= lo], key=lambda x: x[0][0])
def find(evs, Q, q, pitch, tol=0.3):
    hit = [(on, off) for on, off in notes(evs) if on[2][1] == pitch and abs(Q(on[0]) - q) <= tol]
    if len(hit) != 1: raise SystemExit(f'esperaba 1 nota {nn(pitch)} en {q}, hay {len(hit)}')
    return hit[0]
def last_cc(evs, Q, num, q):
    v = None
    for e in sorted(evs[:-1], key=lambda e: e[0]):
        if is_cc(e, num) and Q(e[0]) < q: v = e[2][2]
    return v
def idx_of(track):
    for i in range(0, 14):
        try: header, takes = parse(dump(track, i))
        except SystemExit: break
        if EXP in tname(next(t for t in takes if t['sel'])): return i
    raise SystemExit(f'{track}: no encuentro el item de la pieza 09')

def dedupe859(evs, Q):
    """VC bar 859 carries the ostinato and the stuck D flat at once: keep the D flat (the design's jam)"""
    by = {}
    for on, off in rng(evs, Q, bq(859) - 0.1, bq(860) - 0.1): by.setdefault(round((Q(on[0]) - bq(859)) / 0.5), []).append((on, off))
    drop = []
    for i, g in by.items():
        g.sort(key=lambda x: x[0][2][1] != 49); drop += g[1:]
    for on, off in drop: evs.remove(on); evs.remove(off)
    return drop

# ---- N) levels the old stacked balance trims crushed (design: the ostinato grows 60 -> 84 under everything, bars 9-32) ----
ACC = [8, -6, 2, -6, 6, -4, -2]
def ost_levels(base_a, base_b, late=0, dedupe=False):
    def fn(evs, T, Q, ppq):
        st = {}; log = []
        if dedupe:
            drop = dedupe859(evs, Q)
            log.append(f'c.859: fuera {len(drop)} notas duplicadas (el ostinato y el Re b repetido sonaban a la vez, con un solape de la misma nota)')
        for on, off in rng(evs, Q, bq(744) - 0.1, bq(768) - 0.3):
            if Q(off[0]) - Q(on[0]) > 1.0: continue
            q = Q(on[0]); b = bar_of(q); i = max(0, min(6, round((q - bq(b)) / 0.5)))
            v0 = on[2][2]; v = base_a + (base_b - base_a) * (b - 744) / 23 + ACC[i] + (v0 % 5 - 2)
            setv(on, v); s = st.setdefault((b - 744) // 8, [0, 127, 0, 127, 0]); s[0] += 1
            s[1] = min(s[1], v0); s[2] = max(s[2], v0); s[3] = min(s[3], on[2][2]); s[4] = max(s[4], on[2][2])
        for k, s in sorted(st.items()): log.append(f'c.{744 + k * 8}-{751 + k * 8}: {s[0]} notas, vel {s[1]}-{s[2]} -> {s[3]}-{s[4]}')
        if late:
            n = 0; lo = [127, 0]
            for on, off in rng(evs, Q, bq(848) - 0.1, bq(860) - 0.1):
                lo = [min(lo[0], on[2][2]), max(lo[1], on[2][2])]; setv(on, on[2][2] + late); n += 1
            log.append(f'c.848-859 (los engranajes otra vez, diseno 84 -> 100): {n} notas, vel {lo[0]}-{lo[1]} -> +{late}')
        return ['el motor no se hunde cuando entran metales, luz y hermanas (recorte viejo -13...-22 dB):'] + log
    return fn
def cb_hits(evs, T, Q, ppq):
    ns = rng(evs, Q, bq(744) - 0.1, bq(760) - 0.1); old = [on[2][2] for on, _ in ns]
    if len(ns) != 16: raise SystemExit(f'esperaba 16 golpes de CB, hay {len(ns)}')
    for k, (on, _) in enumerate(ns): setv(on, (76 if k < 8 else 72) + k % 8 + (4 if k % 4 == 0 else 0))
    n = 0; lo = [127, 0]
    for on, off in rng(evs, Q, bq(852) - 0.1, bq(860) - 0.1):
        lo = [min(lo[0], on[2][2]), max(lo[1], on[2][2])]; setv(on, on[2][2] + 10); n += 1
    return [f'c.744-759 golpe marcato de cada compas: vel {old} -> {[on[2][2] for on, _ in ns]}', f'c.852-859: {n} notas, vel {lo[0]}-{lo[1]} -> +10']
def trem_lift(late=0):
    def fn(evs, T, Q, ppq):
        a, b = bq(752) - 0.5, bq(760); n = 0; lo = [127, 0, 127, 0]
        for e in evs[:-1]:
            if is_cc(e, 1) and a <= Q(e[0]) < b:
                q = Q(e[0]); k = 30 if q < bq(759, 2.0) else 30 * max(0.0, (b - q) / 1.5); v0 = e[2][2]; setcc(e, v0 + k); n += 1
                lo = [min(lo[0], v0), max(lo[1], v0), min(lo[2], e[2][2]), max(lo[3], e[2][2])]
        if not n: raise SystemExit('sin CC1 en el tremolo')
        log = [f'c.752-759 tremolo de la luz (diseno 50 -> 64): CC1 {lo[0]}-{lo[1]} -> {lo[2]}-{lo[3]} ({n} puntos; vuelve a su valor al soltar)']
        if late:
            m = 0; r = [127, 0]
            for on, off in rng(evs, Q, bq(854) - 0.1, bq(860) - 0.1):
                r = [min(r[0], on[2][2]), max(r[1], on[2][2])]; setv(on, on[2][2] + late); m += 1
            log.append(f'c.854-859: {m} notas, vel {r[0]}-{r[1]} -> +{late}')
        return log
    return fn
def piano_fix(evs, T, Q, ppq):
    ns = rng(evs, Q, bq(816) - 0.3, bq(824) - 0.3); old = [on[2][2] for on, _ in ns]
    if len(ns) != 8: raise SystemExit(f'esperaba 8 notas de piano, hay {len(ns)}')
    for on, _ in ns: setv(on, 44 if on[2][1] >= 44 else 38)
    return [f'c.816-823 bajos del respiro (diseno 46 / 40): vel {old} -> {[on[2][2] for on, _ in ns]}']
def perc_fix(evs, T, Q, ppq):
    ns = rng(evs, Q, bq(816) - 0.1, bq(824) - 0.1, lo=0); log = []
    sub = {816: 56, 818: 54, 820: 58, 822: 60}; mid = {816: 40, 818: 38, 820: 42, 822: 46}
    for on, _ in ns:
        b = bar_of(Q(on[0])); v0 = on[2][2]; setv(on, (sub if on[2][1] < 36 else mid)[b]); log.append(f'{b} {nn(on[2][1])} {v0}->{on[2][2]}')
    for on, _ in rng(evs, Q, bq(824) - 0.1, bq(828) - 0.1, lo=0):
        if on[2][1] < 36 and on[2][2] < 58: log.append(f'{bar_of(Q(on[0]))} {nn(on[2][1])} {on[2][2]}->60'); setv(on, 60)
    for on, _ in rng(evs, Q, bq(859, 3.0), bq(860) + 0.5, lo=0):
        if on[2][2] <= 5: log.append(f'[sin tocar] {bar_of(Q(on[0]))} {nn(on[2][1])} v{on[2][2]} @{Q(on[0]) - bq(860):+.2f}')
    return ['golpes del respiro (sub a medio tiempo, diseno ~70 / 60; estaban en 1-15): ' + ', '.join(log)]

# ---- S) brass stabs 744-751: eight identical bars -> the last two get a fourth stab that pushes into the light ----
def stab_extra(evs, T, Q, ppq):
    new = []; st = note_st(evs)
    for b in (750, 751):
        src = rng(evs, Q, bq(b, 1.5) - 0.05, bq(b, 1.5) + 0.05)
        if not src: raise SystemExit(f'sin golpe en {b}')
        for on, off in src:
            new += [mk(on[0] + T(2604 + 1.0), st, on[2][1], max(1, on[2][2] - 8)), mk(off[0] + T(2604 + 1.0), st & 0x0F | 0x80, on[2][1], 0)]
    evs[-1:-1] = new
    return [f'c.750-751: golpe anadido en la 6a corchea ({len(new) // 2} notas): X..X..X -> X..X.XX, los dos ultimos compases empujan hacia la luz']

# ---- TRUMPETS ----
def tpt_dim(evs, T, Q, ppq):
    old = rng(evs, Q, bq(758) - 0.1, bq(759) - 0.1)
    if [on[2][1] for on, _ in old] != [pc(x) for x in ('C4', 'G4', 'D5', 'F#5', 'G5')]: raise SystemExit('c.758 trompetas: no es L')
    v0 = old[0][0][2][2]
    for on, off in old: evs.remove(on); evs.remove(off)
    for k in (0, 1):
        for n, o, ln, a in (('C4', 0, .22, 0), ('G4', .25, .22, -4), ('D5', .5, .45, 2), ('F#5', 1.0, .22, -2), ('G5', 1.25, .45, 4)):
            add_note(evs, T, bq(758, k * 1.75 + o), ln, pc(n), min(127, v0 + a + k * 4))
    return ['c.758 (4a vez de L como arma): en disminucion, dos disparos en el compas (C4 G4 D5 F#5 G5 en semicorcheas x2); 752, 754 y 756 quedan igual']
def tpt_gallop(evs, T, Q, ppq):
    old = rng(evs, Q, bq(776) - 0.25, bq(784) - 0.25)
    if len(old) != 18: raise SystemExit(f'trompetas 776-783: esperaba 18 notas, hay {len(old)}')
    for on, off in old: evs.remove(on); evs.remove(off)
    ks = [(on, off) for on, off in notes(evs) if on[2][1] == 0 and bq(776) - 0.5 <= Q(on[0]) < bq(776)]
    if len(ks) != 1: raise SystemExit('no encuentro el KS largo de c.775')
    for e in ks[0]: setp(e, 2)                                    # long -> marcato for the answers
    M = lambda bar, o, n, ln, v: add_note(evs, T, bq(bar, o), ln, pc(n), v)
    for o, n, ln, v in ((2, 'G4', .45, 96), (2.5, 'G4', .2, 86), (2.75, 'G4', .2, 90), (3, 'Bb4', .9, 100)): M(777, o, n, ln, v)
    for o, n, ln, v in ((1, 'C5', .45, 98), (1.5, 'C5', .2, 88), (1.75, 'C5', .2, 92), (2, 'Ab4', .45, 96), (2.5, 'C5', .45, 98), (3, 'F5', .9, 104)): M(779, o, n, ln, v)
    M(780, 0, 'D5', 1.0, 102)
    for o, n, ln, v in ((1, 'B4', .45, 100), (1.5, 'B4', .2, 90), (1.75, 'B4', .2, 94), (2, 'D5', .45, 100), (2.5, 'G5', 1.0, 106)): M(781, o, n, ln, v)
    add_note(evs, T, bq(782) - 0.2, 0.05, 0, 100)                 # back to long (the stretto heads at 785 need it)
    for bar, o, n, ln in ((782, 0, 'Eb5', 2), (782, 2, 'C5', 2), (783, 0, 'Bb4', 2), (783, 2, 'D5', 1), (783, 3, 'F5', 1)):
        add_note(evs, T, bq(bar, o) - 0.1, ln + 0.05, pc(n), 90)
    return [f'c.776-783: fuera las {len(old)} notas de H al unisono con trompas (8a baja de violines); respuestas en los huecos de H:',
            '777 G4 ta-taka Bb4 (silencio de H) | 779 C5 ta-taka Ab4 C5 F5 (H aguanta Sol) | 780 D5 | 781 B4 ta-taka D5 G5 (H aguanta Re) | marcato',
            '782-783 largas en intercambio de voces con H: Eb5 C5 (H: C5 Eb5) | Bb4 D5 F5 (H: D5 F5 D5); mismos CC1/CC11; KS marcato en 775, largo otra vez en 782']
def tpt_echo(evs, T, Q, ppq):
    a, b = bq(800) - 0.25, bq(808) - 0.25
    ns = rng(evs, Q, a, b)
    if len(ns) != 20: raise SystemExit(f'trompetas 800-807: esperaba 20 notas, hay {len(ns)}')
    d = T(2604 + 2.0)
    for on, off in ns:
        ln = off[0] - on[0]; on[0] += d; off[0] = on[0] + (min(ln, T(2604 + 2.95)) if ln > T(2604 + 4) else ln)
    n = 0
    for e in evs[:-1]:
        if (is_cc(e, 1) or is_cc(e, 11)) and a <= Q(e[0]) < bq(808): e[0] += d; n += 1
    return ['c.800-807: L ya no va al unisono (8a baja) con los violines: entra dos tiempos despues, en stretto (violin C6 G6 D6 . F6 G6 / trompeta C5 G5 D5 . F5 G5),',
            f'y suelta la nota final con ellos al acabar cada celula de dos compases (5 tiempos -> 3); {n} puntos CC1/CC11 desplazados con las notas']

# ---- HN LEG climax 810-815: was the violins' line two octaves below -> contrary motion, same rhythm and note shapes ----
def horn_climax(evs, T, Q, ppq):
    plan = [(bq(810), 'C4', 'A3'), (bq(810, 2), 'Bb3', 'C4'), (bq(810, 3), 'A3', 'F4'), (bq(811), 'Ab3', 'Ab4'),
            (bq(812), 'F4', 'C#5'), (bq(812, 3), 'C#5', 'F4'), (bq(813, 2), 'Bb4', 'C#4'), (bq(813, 3), 'Ab4', 'F4'), (bq(814), 'B4', 'G4'), (bq(815), 'D5', 'F4')]
    hits = [find(evs, Q, q - 0.15, pc(a), 0.35) for q, a, b in plan]
    for (on, off), (q, a, b) in zip(hits, plan): setp(on, pc(b)); setp(off, pc(b))
    return ['c.810-815: A3 C4 F4 | Ab4 | Db5 (Ab4) F4 | Db4 F4 | G4 | F4   (antes C4 Bb3 A3 | Ab3 | F4 Ab4 Db5 | Bb4 Ab4 | B4 | D5 = la linea de violines)',
            'sube cuando los violines bajan (La natural -> La b: el giro del lamento), baja en la napolitana mientras ellos suben, y pone la 7a (Fa) sobre Sol antes del corte',
            'solo cambian alturas: ritmo, ligados, velocidades y CC intactos; 808-809 (cabeza de H) igual']

# ---- VC LEG respiro: the celli (silent since bar 767) answer the flute's H in its rests ----
def vc_answers(evs, T, Q, ppq):
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []
    present = sorted({e[2][1] for e in evs[:-1] if e[3] == 'E' and e[2][0] & 0xF0 == 0xB0})
    keep = {c: last_cc(evs, Q, c, bq(817)) for c in (1, 11, 21) if c in present}
    if rng(evs, Q, bq(768), bq(864)): raise SystemExit('VC LEG ya tiene notas despues de 767')
    PH = [(818, 1.0, [('Eb3', .5), ('C4', 1), ('Ab3', .5), ('G3', 2)], (30, 46, 30)),
          (820, 0.5, [('A3', 1), ('Ab3', .5), ('G3', 2.5)], (34, 44, 26)),
          (822, 1.0, [('D3', .5), ('Bb3', 1), ('G3', .5), ('F3', 2)], (32, 50, 34))]
    for bar, o, ph, (c0, c1, c2) in PH:
        q = bq(bar, o); ns = []
        for i, (n, ln) in enumerate(ph): ns.append([pc(n), q - (0.12 if i == 0 else 0.2), q + ln]); q += ln
        for i, x in enumerate(ns):
            if i + 1 < len(ns): x[2] = ns[i + 1][1] + 0.06
            new += [mk(T(x[1]), st, x[0], 7 if i == 0 else 56), mk(T(x[2]), st & 0x0F | 0x80, x[0], 0)]
        q0, q1 = ns[0][1], ns[-1][2]; peak = q0 + (q1 - q0) * 0.45; t = q0 - 0.1; lastv = None
        new.append(mk(T(q0 - 0.13), cst, 11, 100))
        if 21 in present: new += [mk(T(q0 - 0.13), cst, 21, 34), mk(T(peak), cst, 21, 56)]
        while t <= q1 + 1e-6:
            v = round(c0 + (c1 - c0) * (t - q0 + 0.1) / (peak - q0 + 0.1)) if t <= peak else round(c1 + (c2 - c1) * (t - peak) / (q1 - peak))
            if v != lastv: new.append(mk(T(t), cst, 1, v)); lastv = v
            t += 0.125
    end = bq(823, 1.3)
    for c, v in keep.items():
        if v is not None: new.append(mk(T(end), cst, c, v))
    evs[-1:-1] = new
    return ['c.818, 820 y 822: los chelos responden a la flauta en sus silencios (antes callaban desde c.767):',
            '818 Eb3 C4 Ab3 G3 (pone la 7a mayor que el diseno nombra, Abmaj7) | 820 A3 Ab3 G3 (el eco de la flauta se tuerce a menor: el giro del lamento) | 822 D3 Bb3 G3 F3',
            f'pp: CC1 26-50, CC11 100, entradas suaves (vel 7), ligadas adelantadas 0,2; CC presentes {present}, devueltos a {keep} en c.823']

# ---- J) the jam: only the cellos stuck, and only in the last bar -> the whole engine fails over three bars ----
JAM = {857: [0, 0, 1, 0, 0, 1, 0], 858: [0, 1, 0, 1, 0, 1, 1], 859: [1] * 7}
def jam(base, dedupe=False):
    def fn(evs, T, Q, ppq):
        log = []
        for b, pat in JAM.items():
            ns = rng(evs, Q, bq(b) - 0.1, bq(b + 1) - 0.1)
            if dedupe and b == 859 and len(ns) == 14: dedupe859(evs, Q); ns = rng(evs, Q, bq(b) - 0.1, bq(b + 1) - 0.1)
            if len(ns) != 7: raise SystemExit(f'c.{b}: esperaba 7 notas, hay {len(ns)}')
            for on, off in ns:
                i = max(0, min(6, round((Q(on[0]) - bq(b)) / 0.5))); p = pc(base) + pat[i]; setp(on, p); setp(off, p)
                if b == 859: setv(on, on[2][2] + 4 + i)
            log.append(f"c.{b}: " + ' '.join(nn(pc(base) + x) for x in pat))
        return ['el atasco llega por pasos: falla el Mi b (857), el engranaje patina Do/Re b (858), se clava en Re b (859, crescendo) -> golpe en Do:'] + log
    return fn
def tbn_jam(evs, T, Q, ppq):
    ns = rng(evs, Q, bq(859) - 0.1, bq(860) - 0.1)
    if [on[2][1] for on, _ in ns] != [48] * 3: raise SystemExit('trombones 859: esperaba 3 Do3')
    for on, off in ns: setp(on, 49); setp(off, 49)
    return ['c.859: los tres golpes Do3 -> Re b3 (dos compases de napolitana, 858-859, y cae a Do en el golpe final: el freno)']

N = 'N sin aplastar c744-767 y c848-859'
SPEC = [
 ('levels', 'VC', N, ost_levels(84, 96, late=14, dedupe=True)), ('levels', 'VLA', N, ost_levels(58, 78, late=10)), ('levels', 'CB', N, cb_hits),
 ('levels', 'VLN1', 'N tremolo sin aplastar c752-759', trem_lift()), ('levels', 'VLN2', 'N tremolo sin aplastar c752-759 y c854-859', trem_lift(late=10)),
 ('levels', 'PIANO', 'N respiro audible c816-823', piano_fix), ('levels', 'PERC', 'N respiro audible c816-827', perc_fix),
 ('stabs', 'HORNS', 'S cuarto golpe c750-751', stab_extra), ('stabs', 'TROMBONES', 'S cuarto golpe c750-751', stab_extra),
 ('luz', 'TRUMPETS', 'D luz en disminucion c758', tpt_dim),
 ('galope', 'TRUMPETS', 'C respuestas a H c776-783', tpt_gallop),
 ('climax', 'TRUMPETS', 'E stretto a dos tiempos c800-807', tpt_echo), ('climax', 'HN LEG', 'E contracanto climax c810-815', horn_climax),
 ('respiro', 'VC LEG', 'R chelos responden c818-822', vc_answers),
 ('jam', 'VC', 'J atasco por pasos c857-859', jam('C3', dedupe=True)), ('jam', 'VLA', 'J atasco por pasos c857-859', jam('C4')),
 ('jam', 'CB', 'J atasco por pasos c857-859', jam('C2')), ('jam', 'VLN2', 'J atasco por pasos c857-859', jam('C5')),
 ('jam', 'TROMBONES', 'J atasco napolitana c859', tbn_jam)]
IDX = {}
for key, tr, name, fn in SPEC:
    if only and key not in only and tr not in only: continue
    if tr not in IDX: IDX[tr] = idx_of(tr)
    P.take(tr, IDX[tr], name, fn, expect=EXP)
print('\nindices:', IDX)
if APPLY: save(); print('aplicado y guardado')
else: print('SIMULACION')
