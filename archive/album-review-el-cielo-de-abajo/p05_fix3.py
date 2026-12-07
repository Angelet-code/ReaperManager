"""«El puente roto», third round (27 nov): harmonic audit of the dark sections after the user's «suenan algunas cosas raras».
Every dissonance must read as a decision: the timpani roll sat on A under B flat 7, the D-A drone of «La rota» contradicted the
flute's A flat (R is Locrian), the flute's R in the passacaglia ended on C sharp over C natural, var. 3 held Gm under an F major
melody, and three piano notes hung over the next chord (a generator artefact: last note of a line +1 beat)."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
from p05_fix import *

def retime(on, off, T, a=None, b=None):
    if a is not None: on[0] = T(a)
    if b is not None: off[0] = T(b)

# ---- 1) TIMP: the roll was on A for two bars, the first of them under B flat 7 (A against B flat and A flat in the bass register)
def timp(evs, T, Q, ppq):
    log = []
    for bar in (402, 408):
        on, off = find(evs, Q, bq(bar), pc('A3'), 0.05); end = off[0]; v = on[2][2]
        setp(on, pc('Bb3')); setp(off, pc('Bb3')); off[0] = T(bq(bar + 1) - 0.02)
        add_note(evs, T, bq(bar + 1) - 0.06, 0.03, pc('D2'), 100)          # roll keyswitch again, as before every roll
        st = on[2][0]; evs[-1:-1] = [mk(T(bq(bar + 1)), st, pc('A3'), v), mk(end, st & 0x0F | 0x80, pc('A3'), 0)]
        log.append(f'c.{bar}-{bar+1}: redoble La 8 tiempos -> Si b (c.{bar}, bajo de Si b7) + La (c.{bar+1}); mismo regulador CC1')
    return log

# ---- 2) HN LEG 404: my countermelody's F4 rubbed a minor second against the trumpets' held E4 in the same octave
def hn404(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(404, 2.95), pc('F4'), 0.05); setp(on, pc('A4')); setp(off, pc('A4'))
    return ['c.404.3: Fa4 -> La4 (Re4 - La4 - Sol4 | La4): ya no roza en segunda menor con el Mi4 tenido de las trompetas']

# ---- 3) «La rota»: R is Locrian (flat 5, flat 2) but the bed held D-A, so every A flat of the flute sounded against A natural,
#         and my viola E flat added a second clash. Now the bed gives way WITH the flute: A -> A flat when the flute breaks the
#         fifth, D -> E flat when it reaches its E flat, back to D-A in the flute's silence; second time it resolves under F / D.
W1, W2 = (413, 1.46), (416, 1.70)       # the flute's A flat
E1, E2 = (413, 2.94), (416, 2.95)       # the flute's E flat
def rota_vln2(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(412) - 0.045, pc('A4'), 0.05); end = off[0]; st = on[2][0]; v = on[2][2]
    off[0] = T(bq(*W1) + 0.03)
    segs = [('Ab4', bq(*W1) - 0.02, T(bq(415) + 0.03)), ('A4', bq(415) - 0.02, T(bq(*W2) + 0.03)),
            ('Ab4', bq(*W2) - 0.02, T(bq(418) + 0.03)), ('A4', bq(418) - 0.02, end)]
    for p, a, b in segs: evs[-1:-1] = [mk(T(a), st, pc(p), v), mk(b, st & 0x0F | 0x80, pc(p), 0)]
    return ['La4 tenido 8 compases -> La4 | La b4 (c.413.1½-414) | La4 (c.415-416.1½) | La b4 (c.416.1¾-417) | La4 (c.418-419)',
            'la quinta del pedal cede con el La b de la flauta y vuelve cuando la flauta calla; mismo sul pont, mismo CC1']
def rota_vla(evs, T, Q, ppq):
    ns = sorted([(on, off) for on, off in notes(evs) if bq(412) - 0.1 <= Q(on[0]) < bq(420) and on[2][1] in (pc('D4'), pc('Eb4'))], key=lambda x: x[0][0])
    if [nn(on[2][1]) for on, _ in ns] != ['D4', 'Eb4', 'D4', 'Eb4', 'D4']: raise SystemExit('viola c.412-419 inesperada')
    (d1, e1, d2, e2, d3) = ns
    retime(*d1, T, b=bq(*E1) + 0.03); retime(*e1, T, a=bq(*E1) - 0.02)
    retime(*d2, T, b=bq(*E2) + 0.03); retime(*e2, T, a=bq(*E2) - 0.02)
    return ['Mi b4 ya no ocupa los compases 414 y 417 enteros: entra con el Mi b de la flauta (c.413.3 y c.416.3) y dura hasta c.415 y c.418',
            'con el La b de los segundos: Re-La se cierra a Mi b-La b (cuarta) sobre el Re del bajo = el locrio de R, una sola disonancia (b2)']
def rota_tex(evs, T, Q, ppq):
    on, off = find(evs, Q, bq(412), pc('A3'), 0.05); setp(on, pc('D4')); setp(off, pc('D4'))
    return ['c.412-419: Re3 + La3 -> Re3 + Re4: el sinte ya no sostiene el La natural contra el La b; la quinta queda solo en los violines, que la mueven']

# ---- 4) FL SSO in the passacaglia: R's head G-C# over B flat/F (C# against the held D's) and its tail E-Eb-C# over D7
#         (C# against the chord's C natural and its root). Same intervals, placed on the harmony:
def flute(evs, T, Q, ppq):
    for q, a, b in ((bq(425, 3.43), 'G4', 'D5'), (bq(425, 3.64), 'G4', 'D5'), (bq(425, 3.94), 'C#5', 'Ab5'),
                    (bq(427, 2.94), 'E5', 'F#5'), (bq(427, 3.19), 'Eb5', 'F5'), (bq(427, 3.44), 'C#5', 'Eb5')):
        on, off = find(evs, Q, q, pc(a), 0.06); setp(on, pc(b)); setp(off, pc(b))
    return ['c.425.3½: Sol4 Sol4 Do#5 -> Re5 Re5 La b5 (R en su altura): el La b es la septima de Si b7/Fa y resuelve en el Sol5 de los violines (c.426)',
            'c.427.3: Mi5 Mi b5 Do#5 -> Fa#5 Fa5 Mi b5: acaba en la b9 de Re7 y resuelve en el Re5 con que empiezan los violines (c.428)']

# ---- 5) var. 3: the beds held Gm for three bars; the melody (C6 Bb5 A5 held) and the cellos (A G F held) sing F major in 429,
#         and in 430 the viola's D4 sat a minor second under the horns' E flat 4
def v3_horns(evs, T, Q, ppq):
    for a, b in (('G4', 'F4'), ('D4', 'C4'), ('Bb4', 'A4')):
        on, off = find(evs, Q, bq(429) - 0.05, pc(a), 0.03); setp(on, pc(b)); setp(off, pc(b))
    return ['c.429: Re4 Sol4 Si b4 -> Do4 Fa4 La4 (Fa mayor): Sol m | Fa | Mi b | Re7, la cadencia andaluza sobre el bajo Sol Fa Mi b Re']
def v3_bed(p0, p1, p2):
    def fn(evs, T, Q, ppq):
        on, off = find(evs, Q, bq(428) - 0.05, pc(p0), 0.03); end = off[0]; st = on[2][0]; v = on[2][2]
        off[0] = T(bq(429) + 0.03)
        evs[-1:-1] = [mk(T(bq(429) - 0.02), st, pc(p1), v), mk(T(bq(430) + 0.03), st & 0x0F | 0x80, pc(p1), 0),
                      mk(T(bq(430) - 0.02), st, pc(p2), v), mk(end, st & 0x0F | 0x80, pc(p2), 0)]
        return [f'c.428-430: {p0} tenido 3 compases -> {p0} | {p1} | {p2}']
    return fn

# ---- 6) PIANO: notes that hang one beat into the next chord and contradict it, and one cross relation
def piano(evs, T, Q, ppq):
    for (bar, beat, p, ln) in ((379, 1, 'C#5', 3.95), (435, 1, 'F#5', 3.95), (443, 3, 'F#4', 1.95)):
        on, off = find(evs, Q, bq(bar, beat), pc(p), 0.05); off[0] = on[0] + round(ln * ppq)
    on, off = find(evs, Q, bq(383, 2), pc('C#4'), 0.05); setp(on, pc('A3')); setp(off, pc('A3'))
    return ['c.379 Do#5, c.435 Fa#5 y c.443 Fa#4 acaban en la barra: se quedaban un tiempo sobre Si b (Do# contra Re) y sobre Sol m (la sensible sobre su resolucion)',
            'c.383: Do#4 interior -> La3: el lamento Do6 Si b5 La5 ya no suena contra el Do# del acorde (La sin tercera bajo la linea)']

JOBS3 = [
 ('timp', 'TIMP', 4, 'T timbal en el acorde c402-409', timp),
 ('hn', 'HN LEG', 4, 'H sin roce con trompetas c404', hn404),
 ('rota', 'VLN2', 4, 'R la quinta cede c413-417', rota_vln2), ('rota', 'VLA', 4, 'R la quinta cede c413-417', rota_vla),
 ('rota', 'TEXTURE', 2, 'R la quinta cede c413-417', rota_tex),
 ('fl', 'FL SSO', 4, 'R sobre su acorde c425-427', flute),
 ('v3', 'HORNS', 4, 'P var3 sigue al bajo c429-430', v3_horns), ('v3', 'VLN2', 4, 'P var3 sigue al bajo c429-430', v3_bed('G4', 'F4', 'G4')),
 ('v3', 'VLA', 4, 'P var3 sigue al bajo c429-430', v3_bed('D4', 'C4', 'Bb3')),
 ('pno', 'PIANO', 2, 'H notas que no cuelgan c379-443', piano)]
if __name__ == '__main__':
    for key, tr, idx, name, fn in JOBS3:
        if not only or key in only or tr in only: P.take(tr, idx, name, fn, expect=EXP)
    if APPLY: save(); print('\naplicado y guardado')
    else: print('\nSIMULACION')
