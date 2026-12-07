"""«La luz que encontramos», CHOIR volume (CC85, stepped): first chord silent at c.302, +9 dB step at c.318."""
import sys
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
from ed import *
APPLY = '--apply' in sys.argv
P = Piece(1000.0, '04', APPLY)
def bq(bar, beat=1.0): return 994 + (bar - 276) * 3 + (beat - 1)
def choir(evs, T, Q, ppq):
    log = []; cc = [e for e in evs[:-1] if e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == 85]
    def setcc(e, v): e[1][3] = f"{v:02x}"; e[2] = (e[2][0], 85, v)
    def at(q, old):
        hit = [e for e in cc if abs(Q(e[0]) - q) < 0.02 and e[2][2] == old]
        if len(hit) != 1: raise SystemExit(f'CC85={old} en {q}: {len(hit)}')
        return hit[0]
    e = at(bq(302), 0); st = e[2][0]; setcc(e, 22)
    evs[-1:-1] = [mk(T(bq(302) + k * 0.5), st, 85, 22 + 2 * k) for k in range(1, 5)]
    log.append('c.302: CC85 0 todo el compas (el fundido del diseno quedo como escalon) -> 22 que sube a 30; en c.303 sigue en 32')
    setcc(at(bq(318), 63), 42); setcc(at(bq(325, 3.6), 53), 38)
    log.append('c.318-325: CC85 63 -> 42 (venia de 40 en c.317: escalon de +23 puntos por recortes viejos de balance), final 53 -> 38 (c.334 ya esta en 38)')
    return log
P.take('CHOIR', 2, 'V volumen c302 y c318', choir, expect='04 La luz')
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
