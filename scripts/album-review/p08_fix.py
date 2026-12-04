"""«Nana rota» (project bars 654-733, 3/4): revision 27 nov, every change a new take on the active one."""
import sys, os, json
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p08'; os.makedirs(ed.TMP, exist_ok=True)   # own scratch: other sessions use ed/ at the same time
from ed import *
APPLY = '--apply' in sys.argv
only = [a for a in sys.argv[1:] if not a.startswith('--')]
Q0 = 2357.0
P = Piece(Q0, '08', APPLY); EXP = '08 Nana rota'
def bq(bar, beat=1.0): return Q0 + (bar - 654) * 3 + (beat - 1)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def setcc(e, v): v = max(0, min(127, int(round(v)))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
def find(evs, Q, q, pitch, tol=0.12):
    hit = [(on, off) for on, off in notes(evs) if on[2][1] == pitch and abs(Q(on[0]) - q) <= tol]
    if len(hit) != 1: raise SystemExit(f'esperaba 1 nota {nn(pitch)} en {q}, hay {len(hit)}')
    return hit[0]
def drop_cc(evs, Q, a, b, ccs):
    last = evs[-1]; n = len(evs)
    evs[:] = [e for e in evs[:-1] if not (any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) < b)] + [last]
    return n - len(evs)
def ramp(T, st, cc, pts, step=0.25):
    """dense linear CC ramp through (q, value) points: these items have square CC shapes, a sparse point is a step"""
    out = []; lastv = None
    for (qa, va), (qb, vb) in zip(pts, pts[1:]):
        q = qa
        while q < qb - 1e-6:
            v = round(va + (vb - va) * (q - qa) / (qb - qa))
            if v != lastv: out.append(mk(T(q), 0xB0 | (st & 0x0F), cc, v)); lastv = v
            q += step
    if pts[-1][1] != lastv: out.append(mk(T(pts[-1][0]), 0xB0 | (st & 0x0F), cc, pts[-1][1]))
    return out
def end_early(evs, T, Q, on_q, pitches, new_end, ccs=(1, 11, 21)):
    """a wind note ends earlier: move the note-offs and squeeze the note's own CC shape (rise, fade) into the shorter note,
    so it still dies away; the faded value then holds through the rest"""
    old = None
    for p in pitches:
        on, off = find(evs, Q, on_q, p, 0.15); old = Q(off[0]); off[0] = T(new_end)
    a = on_q + 0.3
    for e in evs[:-1]:
        if any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) <= old + 0.02:
            e[0] = T(a + (Q(e[0]) - a) * (new_end - a) / (old - a))
    return old

# ---- 1) VLN1 LEG, second statement of the lullaby (670-677): it was a literal repeat of 662-669.
#      The answer after the silence now starts on C flat 6 (the Phrygian b2 over the tonic) and walks down
#      Cb6 Bb5 | Ab5 | Gb5 Eb5 Db5 (the original continuation): one long Phrygian descent. Same rhythm, bows, CC shapes.
def vln_answer(evs, T, Q, ppq):
    log = []
    for q, a, b in ((bq(672, 2), 'Ab5', 'B5'), (bq(672, 3.5), 'F#5', 'Bb5'), (bq(673, 1), 'F5', 'Ab5')):
        on, off = find(evs, Q, q, pc(a)); setp(on, pc(b)); setp(off, pc(b)); log.append(f'{a}->{b}')
    return ['c.672-673 (2a vez): la respuesta tras el silencio La b5 Sol b5 | Fa5 -> Do b6 Si b5 | La b5 (' + ', '.join(log) + ')',
            'Do b6 = el bII sobre la tonica (apoyatura de tiempo y medio) y la linea baja por grados hasta el Sol b5 de c.674; mismas duraciones, arcos y curvas']

# ---- 2) winds breathe: a full beat of air at each phrase end (the notes already faded, but ran to 0.2 beat before the next)
def flute_breath(evs, T, Q, ppq):
    log = []
    for bar, n in ((681, 'F#5'), (689, 'C#6'), (692, 'Eb6')):
        old = end_early(evs, T, Q, bq(bar) - 0.06, [pc(n)], bq(bar, 3) - 0.05)
        log.append(f'c.{bar} {n}: acaba en el tiempo 3 (antes {old - bq(bar) + 1:.2f}); un tiempo de aire antes de la frase siguiente')
    return ['frases: 678-681 | 682-685 || 688-689 | 690-692 | 693'] + log
def horns_breath(evs, T, Q, ppq):
    log = []
    for bar, ns in ((687, ('F4', 'C#4')), (689, ('Eb4', 'F#4')), (691, ('F4', 'C#4'))):
        old = end_early(evs, T, Q, bq(bar) - 0.06, [pc(n) for n in ns], bq(bar, 3) - 0.05, ccs=(1, 11))
        log.append(f'c.{bar} {"+".join(ns)}: acaban en el tiempo 3 (antes {old - bq(bar) + 1:.2f})')
    return ['colchon en frases de dos compases (686-687 | 688-689 | 690-691 | 692-693) con un tiempo de aire'] + log

# ---- 3) the break (694-706). Design: the cellos enter p (CC1 40) and swell to the cut (82); the old melody boost left
#      them at 78-111 from the first bar, so nothing grew. Take D: CC1 -30 at the entry, back to the current level by 702.
def vc_soft(evs, T, Q, ppq):
    a, b, c = bq(694) - 0.15, bq(697, 3), bq(702) - 0.03; n = 0; lo = [127, 127]; hi = [0, 0]
    for e in evs[:-1]:
        if is_cc(e, 1) and a <= Q(e[0]) < c:
            q = Q(e[0]); d = -30 if q <= b else -30 * (c - q) / (c - b); v0 = e[2][2]; setcc(e, max(1, v0 + d)); n += 1
            lo = [min(lo[0], v0), min(lo[1], e[2][2])]; hi = [max(hi[0], v0), max(hi[1], e[2][2])]
    return [f'c.694-701 CC1: -30 en la entrada (694-697), vuelve al nivel actual en c.702; {n} puntos, {lo[0]}-{hi[0]} -> {lo[1]}-{hi[1]}',
            'mismas notas y formas; c.702-706 (subida y corte) sin tocar']

#      Take R: the lullaby itself breaks. 694-697 = H intact (so we know what breaks); the second half never comes:
#      after a beat of silence the cello restarts the head and it comes out as R (Bb E | Db Cb), stutters (Bb Bb E)
#      and R's answer (G Gb E) climbs into the existing rise (Db4 ... Bb3-F4 = the pure fifth at full voice, cut).
LEAD = {'start': 0.07, 'slur': 0.055, 'bow': 0.012, 'rep': 0.03}
VEL = {'start': 7, 'slur': 50, 'bow': 80, 'rep': 62}
R_PH = [([('Bb2', 698, 1, 1), ('E3', 698, 2, 1.5)], True),
        ([('C#3', 699, 1, 1), ('B2', 699, 2, 1)], True),
        ([('Bb2', 700, 1.5, .5, 'rep'), ('Bb2', 700, 2, .5, 'rep'), ('E3', 700, 2.5, 1.5), ('G3', 701, 1, 1.5, 'bow'), ('F#3', 701, 2.5, .5), ('E3', 701, 3, 1)], False)]
R_CURVE = [(698, 0.9, 56), (698, 2, 70), (698, 2.9, 74), (698, 3.45, 50), (699, 0.9, 60), (699, 2, 70), (699, 2.4, 68), (699, 2.95, 46),
           (700, 1.4, 70), (700, 2.5, 82), (700, 3.5, 88), (701, 1, 92), (701, 2.2, 100), (701, 3, 104), (701, 3.97, 110)]
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f
def vc_break(evs, T, Q, ppq):
    st = note_st(evs); cst = 0xB0 | (st & 0x0F)
    nxt, _ = find(evs, Q, bq(702), pc('C#4'), 0.1); join = Q(nxt[0]) + 0.05          # existing bow change into the rise
    # the first phrase ends: F3 (697) stops on beat 3 and dies away instead of slurring on
    on, off = find(evs, Q, bq(697), pc('F3'), 0.1); a = Q(on[0]) + 0.3; old = bq(698) - 0.03; new = bq(697, 3)
    for e in evs[:-1]:
        if (is_cc(e, 1) or is_cc(e, 11) or is_cc(e, 21)) and a <= Q(e[0]) < old:
            e[0] = T(a + (Q(e[0]) - a) * (new - a) / (old - a)); d = Q(e[0]) - (new - 0.7)
            if d > 0 and not is_cc(e, 21): setcc(e, max(1, e[2][2] * (1 - (0.5 if is_cc(e, 1) else 0.2) * d / 0.7)))
    off[0] = T(new)
    gone = [(o, f) for o, f in notes(evs) if bq(698) - 0.1 <= Q(o[0]) < bq(702) - 0.1 and o[2][1] >= 28]
    for o, f in gone: evs.remove(o); evs.remove(f)
    drop_cc(evs, Q, old, bq(702) - 0.03, (1, 11, 21))
    f1 = env(R_CURVE); new_ev = []; txt = []
    for ph, final in R_PH:
        ns = []
        for i, (n, bar, beat, ln, *k) in enumerate(ph):
            kind = k[0] if k else ('start' if i == 0 else 'slur')
            ns.append([pc(n), bq(bar, beat) - LEAD[kind], None, kind, bq(bar, beat) + ln])
        for i, x in enumerate(ns):
            if i + 1 < len(ns): x[2] = ns[i + 1][1] - 0.08 if ns[i + 1][0] == x[0] else ns[i + 1][1] + 0.05
            else: x[2] = x[4] - 0.05 if final else join
        q0, q1 = ns[0][1], ns[-1][2]
        for p, on_q, off_q, kind, _ in ns:
            new_ev += [mk(T(on_q), st, p, VEL[kind]), mk(T(off_q), st & 0x0F | 0x80, p, 0), mk(T(on_q), cst, 21, 38)]
            if off_q - on_q >= 1.4: new_ev += [mk(T(on_q + 0.3 * (off_q - on_q)), cst, 21, 44), mk(T(on_q + 0.5 * (off_q - on_q)), cst, 21, 50)]
        lastv = None; q = q0 - 0.12
        while q <= q1 - (0 if final else 0.07) + 1e-6:
            d = 0
            for p, on_q, off_q, kind, _ in ns[1:]:
                if on_q <= q < on_q + 0.4: d = {'bow': 5, 'slur': 2, 'rep': 3}[kind] * (1 - (q - on_q) / 0.4)
            v = max(1, min(127, round(f1(q) - d)))
            if v != lastv: new_ev.append(mk(T(q), cst, 1, v)); lastv = v
            q += 0.125
        new_ev.append(mk(T(q0 - 0.13), cst, 11, 118))
        if final: new_ev += [mk(T(q1 - 0.3), cst, 11, 112), mk(T(q1 - 0.12), cst, 11, 104)]
        txt.append(' '.join(n for n, *_ in ph))
    evs[-1:-1] = new_ev
    return [f'c.697: Fa3 acaba en el tiempo 3 y se apaga (antes ligaba con la 2a mitad de la nana); un tiempo de silencio',
            f'c.698-701: fuera {len(gone)} notas (Sol b Mi b Re b | Mi b Re b Do b | Si b Re b Fa | Si b3: la nana seguia entera); ahora R:',
            ' | '.join(txt), 'Si b-Mi (la quinta caida a tritono) · Re b-Do b · silencio · Si b Si b Mi (tartamudeo, a la vez que el cristal) · Sol Sol b Mi que sube al Re b4 de c.702',
            'silencios desiguales (medio tiempo, un tiempo, tiempo y medio); CC1 56 -> 110 hasta el nivel que ya tenia c.702; la subida 702-706 queda igual']

# ---- 4) GRIT: «the gritty bass rises (raise, distort)» was three steps (CC7 29 / 51 / 80) and the filter CC1 sat at 0
#      until the last 0.2 beat: square CC shapes, the design's ramps never happened.
def grit(evs, T, Q, ppq):
    st = note_st(evs); a, b = bq(700), bq(705, 3.9)
    n = drop_cc(evs, Q, a - 0.01, bq(706) - 0.05, (1, 7))
    evs[-1:-1] = ramp(T, st, 7, [(a, 12), (bq(703), 51), (b, 80)]) + ramp(T, st, 1, [(a, 0), (bq(702), 10), (b, 64)])
    return [f'c.700-705: {n} puntos en escalon -> rampas: volumen CC7 12 -> 51 (c.703) -> 80, filtro CC1 0 -> 10 (c.702) -> 64; el corte de c.706 igual']

# ---- 5) TEXTURE drone: same square steps on entry (26 then 69 at bar 665; 9 then 30 at 713), and it stopped dead on the
#      section downbeats (678, 726). Ramps in, and it carries one bar across each seam fading out.
def texture(evs, T, Q, ppq):
    st = note_st(evs); log = []
    for on_bar, top_bar, v0, top, endv, seam, restore in ((662, 665, 8, 69, 62, 678, 51), (710, 713, 3, 30, 23, 726, 0)):
        on, off = find(evs, Q, bq(on_bar), pc('Bb2'), 0.1)
        n = drop_cc(evs, Q, bq(on_bar) - 0.02, bq(seam) + 0.02, (7,))
        off[0] = T(bq(seam + 1) - 0.02)
        evs[-1:-1] = ramp(T, st, 7, [(bq(on_bar) - 0.02, v0), (bq(top_bar), top), (bq(seam) - 0.4, endv), (bq(seam + 1) - 0.1, 0)]) + [mk(T(bq(seam + 1)), 0xB0 | (st & 0x0F), 7, restore)]
        log.append(f'c.{on_bar}-{seam}: CC7 {v0} -> {top} (c.{top_bar}) -> {endv} en rampa; la nota sigue un compas mas (c.{seam}) apagandose a 0; despues CC7 = {restore} como estaba')
    return ['entradas en escalon -> rampas; el dron ya no se corta en seco en el cambio de seccion:'] + log

# ---- 6) canon (710-725): both passes were identical (celesta one beat behind). Second pass: the celesta falls further
#      behind (1, 1.5, 2, 2.5, 3 beats), ends a whole bar late on the fifth and never reaches the tonic.
CAN = [('Bb4', 718, 2, 1, 46), ('F5', 718, 3, 2, 45), ('C#5', 719, 2, 1, 44), ('B4', 719, 3, 2, 44),
       ('Ab5', 720, 3.5, 1.5, 42), ('F#5', 721, 2, .5, 41), ('F5', 721, 2.5, 2.5, 40),
       ('F#5', 722, 3, 1, 40), ('Eb5', 723, 1, 1, 39), ('C#5', 723, 2, 1, 38),
       ('Eb5', 723, 3.5, 1.5, 37), ('C#5', 724, 2, .5, 36), ('B4', 724, 2.5, 1, 35),
       ('Bb4', 725, 1, 1, 34), ('C#5', 725, 2, 1, 33), ('F5', 725, 3, 2.5, 32)]
def celesta_canon(evs, T, Q, ppq):
    gone = [(o, f) for o, f in notes(evs) if bq(718) + 0.5 <= Q(o[0]) < bq(726) and o[2][1] >= 28]
    for o, f in gone: evs.remove(o); evs.remove(f)
    for n, bar, beat, ln, v in CAN: add_note(evs, T, bq(bar, beat), ln, pc(n), v)
    return [f'c.718-725 (2a vuelta): fuera {len(gone)} notas (la nana un tiempo detras, igual que en la 1a vuelta); ahora se va descolgando:',
            '718-719 a un tiempo (igual) · 720-721 a tiempo y medio · 722 a dos · 723-724 a dos y medio · 725 a tres (un compas entero)',
            'acaba Si b4 Re b5 Fa5 en c.725 y se queda en la quinta: no llega a la tonica (su ultimo Si b desaparece); vel 46 -> 32',
            'la caja no cambia (es el mecanismo); 1a vuelta 710-717 intacta']

# ---- 7) small defects left by the old stacked trims
def vc_pizz(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(710), pc('Bb2'), 0.1); v = on[2][2]; setv(on, 43)
    return [f'c.710: primer pizz Si b2 vel {v} -> 43 (los otros 15 estan en 40-50; el canon empezaba sin su bajo)']
def harp_in(evs, T, Q, ppq):
    log = []
    for bar, n, v in ((662, 'Bb2', 54), (662, 'F3', 50), (686, 'B2', 35)):
        on, off = find(evs, Q, bq(bar) + (0.06 if n == 'F3' else 0), pc(n), 0.1); log.append(f'c.{bar} {n} vel {on[2][2]} -> {v}'); setv(on, v)
    return ['bajos de entrada de seccion aplastados (c.662: 22/28 frente a 57-69 despues; c.686: 12 frente a 31-39): ' + ', '.join(log)]
def cb_end(evs, T, Q, ppq):
    a, b, c, d = bq(726) - 0.1, bq(731), bq(732, 2.5), bq(733); n1 = n11 = 0
    for e in evs[:-1]:
        q = Q(e[0])
        if is_cc(e, 1) and a <= q < d:
            add = 11 - 6 * (q - a) / (b - a) if q < b else max(0, 5 * (c - q) / (c - b)); setcc(e, max(1, e[2][2] + add)); n1 += 1
        elif is_cc(e, 11) and b <= q < d:
            setcc(e, e[2][2] * (1 - 0.6 * (q - b) / (d - b))); n11 += 1
    return [f'c.726-732 pedal flautando: CC1 estaba clavado en 1-3 (diseno 18 -> 12 -> 6); ahora ~12 -> 6 (c.731) -> 1 ({n1} puntos)',
            f'y se apaga de verdad: CC11 x1 -> x0,4 de c.731 al final ({n11} puntos); antes aguantaba plano y se cortaba']

IDX_FILE = ed.TMP + '/idx.json'
IDX = json.load(open(IDX_FILE)) if os.path.exists(IDX_FILE) else {}
def idx(track):
    if track not in IDX:
        for i in range(0, 14):
            _, takes = parse(dump(track, i))
            if any(EXP in tname(t) for t in takes): IDX[track] = i; break
        else: raise SystemExit(f'{track}: no encuentro el item de la pieza 8')
        json.dump(IDX, open(IDX_FILE, 'w'))
    return IDX[track]

JOBS = [
 ('vln', 'VLN1 LEG', 'V segunda vez desde el bII c672-673', vln_answer),
 ('breath', 'FL SSO', 'R respira c681 c689 c692', flute_breath),
 ('breath', 'HORNS', 'R respira cada dos compases c686-693', horns_breath),
 ('soft', 'VC LEG', 'D entra piano y crece c694-701', vc_soft),
 ('break', 'VC LEG', 'R la nana se rompe c697-701', vc_break),
 ('grit', 'GRIT', 'G sube en rampa c700-705', grit),
 ('texture', 'TEXTURE', 'T entra y sale sin escalon c662-679 c710-726', texture),
 ('canon', 'CELESTA', 'C canon que se descuelga c718-725', celesta_canon),
 ('small', 'VC', 'P primer pizz c710', vc_pizz),
 ('small', 'HARP', 'P bajos de entrada c662 c686', harp_in),
 ('small', 'CB', 'M pedal que se apaga c726-732', cb_end)]
for key, tr, name, fn in JOBS:
    if not only or key in only or tr in only: P.take(tr, idx(tr), name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
