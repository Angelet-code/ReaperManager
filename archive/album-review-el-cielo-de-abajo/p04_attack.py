"""p04_attack.py <stem.wav> [<stem2.wav>] : per-note attack of VLN1 LEG in bars 294-301 of piece 4 (stem rendered from bar 292).
For each written note: level (dB re. the note's own peak) at +60/+120/+250 ms, time to reach peak-3 dB, peak level, and K level of the passage."""
import sys, math
import numpy as np, soundfile as sf
from scipy.signal import lfilter
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, __file__.rsplit('\\', 1)[0])
import piece as P
def q2t(q):
    lo, hi = 0.0, 4000.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if P.t2q(mid) < q: lo = mid
        else: hi = mid
    return lo
def bq(bar, beat=1.0): return 994 + (bar - 276) * 3 + (beat - 1)
T0 = q2t(bq(292))
# written notes (bar, beat, beats, name, kind): S = phrase start after a rest, B = bow change (vel 80), L = slur (vel 50)
NOTES = [(294, 1, 2, 'E5', 'S'), (294, 3, 1, 'B5', 'B'), (295, 1, 1, 'G#5', 'B'), (295, 2, 2, 'F#5', 'L'),
         (296, 2, 2, 'D#6', 'S'), (297, 1, 2, 'C#6', 'B'), (297, 3, 1, 'B5', 'B'), (298, 1, 3, 'A#5', 'B'),
         (299, 1, 1, 'B5', 'B'), (299, 2, 1, 'C#6', 'L'), (299, 3, 1, 'D#6', 'B'), (300, 1, 2, 'E6', 'B'),
         (300, 3, .5, 'D#6', 'B'), (300, 3.5, .5, 'C#6', 'L'), (301, 1, 1, 'B5', 'B'), (301, 2, 2, 'G#5', 'L')]
kb1, ka1 = [1.53512485958697, -2.69169618940638, 1.19839281085285], [1.0, -1.69065929318241, 0.73248077421585]
kb2, ka2 = [1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621]
def analyse(path):
    x, sr = sf.read(path, dtype='float64', always_2d=True)
    y = lfilter(kb2, ka2, lfilter(kb1, ka1, x, axis=0), axis=0); p = (y ** 2).sum(1)
    w = int(0.03 * sr); env = np.convolve(p, np.ones(w) / w, 'same')
    db = lambda v: 10 * math.log10(max(v, 1e-14))
    rows = []
    for bar, beat, beats, name, kind in NOTES:
        t = q2t(bq(bar, beat)) - T0; d = q2t(bq(bar, beat + beats)) - T0 - t
        i0 = int(t * sr); seg = env[i0:i0 + int(d * sr)]
        sus = np.median(seg[int(len(seg) * .4):int(len(seg) * .8)]); ipk = seg.argmax()   # reference = sustained part of the note
        at = lambda ms: db(env[i0 + int(ms / 1000 * sr)]) - db(sus)
        # time to come within 3 dB of the sustain, counted after the link dip (minimum in the first 150 ms)
        j = int(np.argmin(seg[:int(.15 * sr)])); ok = np.nonzero(seg[j:] >= sus * 10 ** (-0.3))[0]
        k = j + (int(ok[0]) if len(ok) else 0)
        over = db(seg[:int(.2 * sr)].max()) - db(sus)
        rows.append((f"{bar}:{beat:g}", name, kind, beats, at(60), at(120), at(250), k / sr * 1000, over, db(sus) - 0.691, db(seg.mean()) - 0.691))
    a, b = int((q2t(bq(294)) - T0) * sr), int((q2t(bq(302)) - T0) * sr)
    return rows, db(p[a:b].mean()) - 0.691
res = [analyse(f) for f in sys.argv[1:]]
for (rows, lv), f in zip(res, sys.argv[1:]):
    print(f"\n{f}\n  nivel K c.294-301: {lv:.1f} LUFS")
    print("  (dB respecto al sosten de la nota = mediana del 40-80 %)")
    print("  nota        tipo  dur  +60ms +120ms +250ms  t(-3dB)  max200  sosten  media")
    for r in rows: print(f"  {r[0]:>6s} {r[1]:4s}  {r[2]}   {r[3]:3g}  {r[4]:6.1f} {r[5]:6.1f} {r[6]:6.1f}  {r[7]:6.0f}ms  {r[8]:+5.1f}  {r[9]:6.1f} {r[10]:6.1f}")
    print(f"  mediana t(-3dB): {np.median([r[7] for r in rows]):.0f} ms · media +120ms: {np.mean([r[5] for r in rows]):.1f} dB · media +250ms: {np.mean([r[6] for r in rows]):.1f} dB · rango de sosten: {max(r[9] for r in rows) - min(r[9] for r in rows):.1f} dB")
