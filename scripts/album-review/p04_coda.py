"""«La luz que encontramos» (c.278-369): timpani on chord tones + new coda ending (c.358-369). Every change a new take."""
import sys, os
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p04'; os.makedirs(ed.TMP, exist_ok=True)      # own scratch: other sessions share the bridge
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
def drop_cc(evs, Q, a, b, ccs):
    last = evs[-1]; n = len(evs)
    evs[:] = [e for e in evs[:-1] if not (any(is_cc(e, c) for c in ccs) and a <= Q(e[0]) < b)] + [last]
    return n - len(evs)
def drop_notes(evs, Q, a, b):
    old = [(on, off) for on, off in notes(evs) if a <= Q(on[0]) < b]
    for on, off in old: evs.remove(on); evs.remove(off)
    return old
def cc_before(evs, Q, q, num):
    v = [e[2][2] for e in sorted(evs[:-1], key=lambda e: e[0]) if is_cc(e, num) and Q(e[0]) < q]
    return v[-1] if v else None
def env(points):
    pts = [(bq(b, t), v) for b, t, v in points]
    def f(q):
        if q <= pts[0][0]: return pts[0][1]
        for (q0, v0), (q1, v1) in zip(pts, pts[1:]):
            if q <= q1: return v0 + (v1 - v0) * (q - q0) / (q1 - q0)
        return pts[-1][1]
    return f, pts[0][0], pts[-1][0]
def ramp(evs, T, num, points, ch=0):
    """dense CC ramp (the album's items play CCs as steps)"""
    f, q0, q1 = env(points); new = []; lastv = None; q = q0
    while q <= q1 + 1e-6:
        v = max(0, min(127, round(f(q))))
        if v != lastv: new.append(mk(T(q), 0xB0 | ch, num, v)); lastv = v
        q += 0.125
    v = max(0, min(127, round(f(q1))))
    if v != lastv: new.append(mk(T(q1), 0xB0 | ch, num, v))
    evs[-1:-1] = new
def note(evs, T, bar, beat, beats, name, vel, lead=0.05, tail=-0.02):
    add_note(evs, T, bq(bar, beat) - lead, beats + lead + tail, pc(name), vel)

def write_line(evs, T, phrases, curve, cc11, lead, vel, dip, vib=None):
    st = note_st(evs); cst = 0xB0 | (st & 0x0F); new = []; f, _, _ = env(curve)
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

# ---- timpani: the three rolls sat on notes foreign to the chord
def timp(evs, T, Q, ppq):
    a = find(evs, Q, bq(309), pc('Ab3')); b = find(evs, Q, bq(317), pc('E4'))
    for e in a: setp(e, pc('C4'))
    for e in b: setp(e, pc('Ab3'))
    roll = find(evs, Q, bq(345), pc('B3')); ks = find(evs, Q, bq(345) - 0.06, pc('D2'))
    c7, c1 = cc_before(evs, Q, bq(345) - 0.1, 7), cc_before(evs, Q, bq(345) - 0.1, 1)
    end7, end1 = cc_before(evs, Q, bq(350) - 0.01, 7), cc_before(evs, Q, bq(349, 3.4), 1)
    n = drop_cc(evs, Q, bq(345) - 0.1, bq(349, 3.4), (1, 7))
    ks[0][0], ks[1][0] = T(bq(348) - 0.06), T(bq(348) - 0.03)
    roll[0][0], roll[1][0] = T(bq(348)), T(bq(349) - 0.07)
    ramp(evs, T, 7, [(347, 3.98, 76), (348, 2, 86), (348, 3.8, 102)]); ramp(evs, T, 1, [(347, 3.98, 32), (348, 3.8, 48)])
    add_note(evs, T, bq(349) - 0.055, 0.03, pc('C2'), 100)                       # hit keyswitch
    evs[-1:-1] = [mk(T(bq(349) - 0.03), 0xB0, 7, 127)]
    add_note(evs, T, bq(349), 0.6, pc('E4'), 92)
    evs[-1:-1] = [mk(T(bq(349, 3)), 0xB0, 7, end7), mk(T(bq(349, 3)), 0xB0, 1, end1)]
    return ['c.309: redoble La♭ -> Do (sobre Do mayor; Do es nota comun con el La♭ que llega en c.310)',
            'c.317: redoble Mi -> La♭ (sobre La♭ mayor; La♭ = Sol♯, nota comun con el Mi que llega en c.318)',
            f'c.345-347: fuera el redoble de Si sobre Do♯m - La - Fa♯m ({n} CC); ahora redoble de Si en c.348 (acorde de Si) y golpe de Mi en c.349',
            f'CC7/CC1 restaurados al final ({end7}/{end1}); antes del redoble {c7}/{c1}']

# ---- coda ending c.358-369: was E pedal -> Bb major in sul ponticello (tritone away); now the hymn remembered, an open fifth, L left hanging
def bed(first, plan, pitch0):
    def fn(evs, T, Q, ppq):
        on, off = find(evs, Q, bq(358) - 0.05, pc(pitch0)); off[0] = T(bq(359) - 0.02)
        old = drop_notes(evs, Q, bq(359) - 0.3, bq(372))
        r1, r11 = cc_before(evs, Q, bq(372), 1), cc_before(evs, Q, bq(372), 11)
        drop_cc(evs, Q, bq(358) + 0.02, bq(372), (1, 11, 21))
        for bar, beat, beats, name in plan: note(evs, T, bar, beat, beats, name, 52)
        c1 = cc_before(evs, Q, bq(358) + 0.02, 1)
        ramp(evs, T, 1, [(358, 1.05, c1), (359, 1, 42), (360, 1, 48), (361, 1, 46), (362, 1, 42), (363, 3.9, 34), (364, 1, 32), (366, 1, 26), (368, 2.6, 6)])
        ramp(evs, T, 11, [(358, 1.05, 122), (365, 1, 122), (366, 1, 104), (367, 1, 78), (368, 1, 44), (368, 2.6, 12)])
        evs[-1:-1] = [mk(T(bq(358) + 0.03), 0xB0, 21, 20), mk(T(bq(369, 2.5)), 0xB0, 1, r1), mk(T(bq(369, 2.5)), 0xB0, 11, r11)]
        return [f'c.359-369: fuera {len(old)} notas (incl. el cambio a sul ponticello y el acorde de Si♭); sigue en flautando:',
                ' '.join(f"{n}@{b}" for b, _, _, n in plan), f'se apaga a nada en c.368; CC1/CC11 restaurados a {r1}/{r11} en c.369']
    return fn
V2 = [(359, 1, 3, 'Bb4'), (360, 1, 3, 'Ab4'), (360, 1, 3, 'B4'), (361, 1, 3, 'F#4'), (361, 1, 3, 'Bb4'), (362, 1, 6, 'Ab4'), (364, 1, 13.6, 'B4')]
VA = [(359, 1, 3, 'C#4'), (360, 1, 3, 'E4'), (361, 1, 3, 'C#4'), (362, 1, 11.9, 'E4'), (366, 1, 7.6, 'E4')]
def pedal(pitch, end, fade):
    def fn(evs, T, Q, ppq):
        on, off = find(evs, Q, bq(350) - 0.05, pc(pitch), 0.1); off[0] = T(bq(*end))
        r1, r11 = cc_before(evs, Q, bq(372), 1), cc_before(evs, Q, bq(372), 11)
        drop_cc(evs, Q, bq(358), bq(372), (1,)); drop_cc(evs, Q, bq(362) - 0.03, bq(372), (11,))
        c1, c11 = cc_before(evs, Q, bq(358), 1), cc_before(evs, Q, bq(362), 11)
        eb, et = end
        ramp(evs, T, 1, [(358, 1, c1), (360, 1, max(c1, 38)), (362, 1, 34), (fade, 1, 28), (eb, et, 6)])
        ramp(evs, T, 11, [(362, 1, c11), (fade, 1, c11), (eb - 1, 1, 84), (eb, 1, 44), (eb, et, 12)])
        evs[-1:-1] = [mk(T(bq(eb + 1, 2.5)), 0xB0, 1, r1), mk(T(bq(eb + 1, 2.5)), 0xB0, 11, r11)]
        return [f'pedal de {pitch}: antes acababa en c.362 (donde entraba el Si♭); ahora sigue hasta c.{eb}:{et} apagandose (CC1 {c1}->6, CC11 {c11}->12, restaurados {r1}/{r11})']
    return fn
def vln_farewell(evs, T, Q, ppq):
    r1, r11, r21 = (cc_before(evs, Q, bq(372), c) for c in (1, 11, 21))
    drop_cc(evs, Q, bq(360), bq(372), (1, 11, 21))
    txt = write_line(evs, T, [([('Eb6', 360, 2, 2), ('C#6', 361, 1, 2), ('B5', 361, 3, 1), ('Ab5', 362, 1, 5.6, 'bow')], 0.2)],
                     [(360, 2, 30), (361, 1, 44), (361, 3, 40), (362, 1, 42), (362, 3, 34), (363, 3.4, 12)], 100, vib=(40, 58), **STR)
    evs[-1:-1] = [mk(T(bq(364, 2.5)), 0xB0 | (note_st(evs) & 15), c, v) for c, v in ((1, r1), (11, r11), (21, r21))]
    return ['c.360-363: los violines responden con el final de H, pp: ' + txt[0], 'acaba en Sol♯5 (la tercera), que se apaga; CC1 30-44 -> 12, CC11 100']
def horn_farewell(evs, T, Q, ppq):
    r1, r11 = cc_before(evs, Q, bq(372), 1), cc_before(evs, Q, bq(372), 11)
    drop_cc(evs, Q, bq(358) - 0.2, bq(372), (1, 11))
    txt = write_line(evs, T, [([('E4', 358, 1, 2), ('B4', 358, 3, 1), ('Ab4', 359, 1, 1), ('F#4', 359, 2, 2)], 0.35)],
                     [(358, 1, 30), (358, 3, 42), (359, 1, 40), (359, 2, 36), (359, 3.6, 14)], 104, **WIND)
    evs[-1:-1] = [mk(T(bq(360, 2.5)), 0xB0 | (note_st(evs) & 15), c, v) for c, v in ((1, r1), (11, r11))]
    return ['c.358-359: las trompas recuerdan la cabeza del himno, pp y de lejos: ' + txt[0], 'CC1 30-42 -> 14, CC11 104']
def celesta(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(366), pc('Bb6')); off[0] = T(bq(369, 3))
    return ['c.365-366: L (Mi Si Fa♯ La♯) se queda igual; el La♯6 final se deja sonar hasta c.369 (antes se cortaba en c.367)']
def glass(evs, T, Q, ppq):
    old = drop_notes(evs, Q, bq(362), bq(372)); drop_cc(evs, Q, bq(362) - 0.05, bq(369, 3.5), (7,))
    add_note(evs, T, bq(366), 10.5, pc('Bb6'), 30)
    c7 = cc_before(evs, Q, bq(362), 7); end7 = cc_before(evs, Q, bq(372), 7)
    ramp(evs, T, 7, [(367, 1, c7), (369, 3.4, end7)])
    return [f'fuera {len(old)} notas (triada de Si♭ en c.362 y Si♭-Fa en c.367); La♯6 con la celesta en c.366, hasta c.369:3, CC7 {c7}->{end7}']
def texture(evs, T, Q, ppq):
    for p in ('E3', 'B3'):
        on, off = find(evs, Q, bq(350), pc(p)); off[0] = T(bq(368, 3))
    old = drop_notes(evs, Q, bq(361), bq(372)); end7 = cc_before(evs, Q, bq(372), 7)
    drop_cc(evs, Q, bq(351), bq(372), (7,)); c7 = cc_before(evs, Q, bq(351), 7)
    ramp(evs, T, 7, [(360, 1, c7), (364, 1, c7 - 8), (368, 2.9, 24)]); evs[-1:-1] = [mk(T(bq(369, 2)), 0xB0, 7, end7)]
    return [f'fuera {len(old)} notas (Si♭-Fa); el bordon Mi-Si sigue hasta c.368:3, CC7 {c7}->24 (restaurado {end7})']

N = 'C coda nueva c358-369'
JOBS = [('timp', 'TIMP', 3, 'T timbal en el acorde', timp),
        ('coda', 'VLN2', 3, N, bed(None, V2, 'Ab4')), ('coda', 'VLA', 3, N, bed(None, VA, 'E4')),
        ('coda', 'VC', 3, N, pedal('E3', (368, 2.6), 364)), ('coda', 'CB', 3, N, pedal('E2', (366, 2.6), 363)),
        ('coda', 'VLN1 LEG', 3, N, vln_farewell), ('coda', 'HN LEG', 3, N, horn_farewell),
        ('coda', 'CELESTA', 3, N, celesta), ('coda', 'GLASS', 2, N, glass), ('coda', 'TEXTURE', 1, N, texture)]
for key, tr, idx, name, fn in JOBS:
    if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
