"""p04_measure.py <stems dir> [prefix] : per-track K-weighted level of piece 4 stems per section and per bar (diagnostic only)."""
import sys, os, math
import numpy as np, soundfile as sf
from scipy.signal import lfilter
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, __file__.rsplit('\\', 1)[0])
import piece as P
D = sys.argv[1]; PRE = sys.argv[2] if len(sys.argv) > 2 else 's'
B0, B1 = 278, 369
def q2t(q):
    lo, hi = 0.0, 4000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if P.t2q(mid) < q: lo = mid
        else: hi = mid
    return lo
edges = np.array([q2t(P.bar_qn(b)) for b in range(B0, B1 + 2)]); edges -= edges[0]
SECT = [('Intro 278-285', 278, 285, []), ('Himno1 286-293', 286, 293, ['FL SSO']), ('Himno2 294-301', 294, 301, ['VLN1 LEG']),
        ('Coral Do 302-309', 302, 309, ['HN LEG']), ('Coral Lab 310-317', 310, 317, ['VC LEG']), ('Coral Mi 318-325', 318, 325, ['VLN1 LEG']),
        ("A'1 326-333", 326, 333, ['VLN1 LEG']), ("A'2 334-341", 334, 341, ['HN LEG']), ('Climax 342-349', 342, 349, ['VLN1 LEG']),
        ('Coda 350-357', 350, 357, []), ('Coda fin 358-369', 358, 369, [])]
kb1, ka1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
kb2, ka2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
def kms(x, sr):
    assert sr == 48000, sr
    y = lfilter(kb2, ka2, lfilter(kb1, ka1, x, axis=0), axis=0)
    return (y ** 2).sum(1)
def db(v): return -0.691 + 10 * math.log10(v) if v > 1e-12 else -99.0
stems = {}; total = None
for f in sorted(os.listdir(D)):
    if not (f.startswith(PRE + '_') and f.lower().endswith('.wav')): continue
    x, sr = sf.read(os.path.join(D, f), dtype='float64', always_2d=True)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    total = x.copy() if total is None else total[:min(len(total), len(x))] + x[:min(len(total), len(x))]
    stems[f[len(PRE) + 1:-4]] = kms(x, sr)
stems['SUMA'] = kms(total, sr)
ed = (edges * sr).astype(int)
bar = {n: np.array([k[ed[i]:ed[i + 1]].mean() if ed[i + 1] <= len(k) else 0 for i in range(len(ed) - 1)]) for n, k in stems.items()}
names = [n for n in stems if n != 'SUMA']
print('POR SECCION (LUFS K; entre parentesis, dB respecto a la melodia de la seccion)')
for title, a, b, mel in SECT:
    i0, i1 = a - B0, b - B0 + 1
    lv = {n: db(stems[n][ed[i0]:ed[i1]].mean()) for n in stems}
    ref = lv[mel[0]] if mel else None
    row = '  '.join(f"{n} {lv[n]:.1f}" + (f"({lv[n]-ref:+.1f})" if ref is not None and n != mel[0] else '') for n in sorted(names, key=lambda n: -lv[n]) if lv[n] > -70)
    print(f"\n{title}: SUMA {lv['SUMA']:.1f}" + (f" · melodia {mel[0]} {ref:.1f}" if mel else '') + f"\n   {row}")
print('\nPOR COMPAS (LUFS K, -- = silencio)')
cols = ['SUMA'] + names
print('comp ' + ' '.join(f"{n.replace(' ', '')[:6]:>6s}" for n in cols))
for i in range(B1 - B0 + 1):
    print(f"{B0 + i:4d} " + ' '.join((f"{db(bar[n][i]):6.1f}" if bar[n][i] > 1e-9 else '    --') for n in cols))
