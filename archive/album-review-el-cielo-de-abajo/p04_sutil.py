"""«La luz que encontramos»: VLN1 LEG y VC LEG mucho mas sutiles en toda la pieza (usuario, 27 nov: «casi inexistente» los violines,
el chelo menos). CC11 (amplitud lineal) escalado en todo el item; valor inicial explicito y valor original repuesto al final.
Toma nueva «S sutil»; simula sin --apply.  KV / KC = factor de violines / chelo."""
import sys, os, math
sys.path.insert(0, __file__.rsplit('\\', 1)[0]); sys.stdout.reconfigure(encoding='utf-8')
import ed
ed.TMP = ed.TMP + '_p04'; os.makedirs(ed.TMP, exist_ok=True)
from ed import *
APPLY = '--apply' in sys.argv
KV, KC = float(os.environ.get('KV', '0.35')), float(os.environ.get('KC', '0.56'))
P = Piece(1000.0, '04', APPLY)
def is_cc(e, num): return e[3] == 'E' and e[2][0] & 0xF0 == 0xB0 and e[2][1] == num
def setcc(e, v): v = max(1, min(127, int(round(v)))); e[1][3] = f"{v:02x}"; e[2] = (e[2][0], e[2][1], v)
def job(k):
    def edit(evs, T, Q, ppq):
        cc = sorted([e for e in evs[:-1] if is_cc(e, 11)], key=lambda e: e[0])
        ch = cc[0][2][0] & 15; first_note = min(e[0] for e in evs[:-1] if e[3] == 'E' and e[2][0] & 0xF0 == 0x90)
        lastv = cc[-1][2][2]; lo, hi = min(e[2][2] for e in cc), max(e[2][2] for e in cc)
        for e in cc: setcc(e, e[2][2] * k)
        new = [mk(evs[-1][0], 0xB0 | ch, 11, lastv)]
        if cc[0][0] > first_note: new.append(mk(0, 0xB0 | ch, 11, round(127 * k)))
        evs[-1:-1] = new
        return [f"CC11 x{k} = {20 * math.log10(k):.1f} dB en {len(cc)} puntos ({lo}-{hi} -> {round(lo * k)}-{round(hi * k)}); al final del item vuelve a {lastv}"
                + ('; valor inicial explicito' if len(new) > 1 else '')]
    return edit
P.take('VLN1 LEG', 3, 'S sutil', job(KV), expect='04 La luz')
P.take('VC LEG', 2, 'S sutil', job(KC), expect='04 La luz')
if APPLY: save(); print('\naplicado y guardado')
else: print('\nSIMULACION')
