"""When does each note really sound? Crossover of the new note's fundamental over the previous note's, per join.
usage: arrival.py NOTES.json RENDER.wav [TAKE.json]   (NOTES = the times the notes are meant to sound at)"""
import sys, json, numpy as np, soundfile as sf
notes = json.load(open(sys.argv[1]))['notes']
x, sr = sf.read(sys.argv[2]); x = x.mean(1) if x.ndim > 1 else x
take = [n for n in json.load(open(sys.argv[3]))['midi'][0]['notes'] if n['beat'] > 1.5] if len(sys.argv) > 3 else None
W = int(0.03 * sr); H = int(0.004 * sr); NF = 1 << 14; f = np.fft.rfftfreq(NF, 1 / sr)
res = []
for i in range(1, len(notes)):
    a, b = notes[i - 1], notes[i]
    if a['pitch'] == b['pitch'] or b['dur'] < 0.15 or a['dur'] < 0.15: continue
    fa, fb = (440 * 2 ** ((p - 69) / 12) for p in (a['pitch'], b['pitch']))
    ma = (f > fa * 0.98) & (f < fa * 1.02); mb = (f > fb * 0.98) & (f < fb * 1.02)
    ts, d = [], []
    for s in range(int((b['t'] - 0.2) * sr), int((b['t'] + 0.2) * sr), H):
        S = np.abs(np.fft.rfft(x[s:s + W] * np.hanning(W), NF)) ** 2
        ts.append((s + W / 2) / sr - b['t']); d.append(10 * np.log10((S[mb].sum() + 1e-14) / (S[ma].sum() + 1e-14)))
    ts = np.array(ts); d = np.array(d)
    up = np.where((d[1:] > 0) & (d[:-1] <= 0))[0]
    if len(up) == 0: continue
    k = up[np.argmin(abs(ts[up]))]                      # the crossover nearest to the intended time
    res.append((i, 1000 * ts[k + 1]))
e = np.array([r[1] for r in res])
print('uniones medidas %d | mediana %+.0f ms | p10 %+.0f | p90 %+.0f | desviacion %.0f ms | fuera de +-50 ms: %d' % (len(e), np.median(e), np.percentile(e, 10), np.percentile(e, 90), e.std(), (abs(e - np.median(e)) > 50).sum()))
if take:
    for lab, sel in (('arco', lambda n: n['vel'] >= 85), ('ligadura', lambda n: 9 < n['vel'] < 85)):
        for dl, ds in (('larga', lambda i: notes[i]['dur'] >= 0.9), ('media', lambda i: 0.45 <= notes[i]['dur'] < 0.9), ('corta', lambda i: notes[i]['dur'] < 0.45)):
            v = np.array([t for i, t in res if sel(take[i]) and ds(i)])
            if len(v): print('  %-8s %-5s n=%2d mediana %+4.0f  p10 %+4.0f  p90 %+4.0f' % (lab, dl, len(v), np.median(v), np.percentile(v, 10), np.percentile(v, 90)))
    import bisect
    c1 = sorted((c['beat'], c['value']) for c in json.load(open(sys.argv[3]))['midi'][0]['cc'] if c.get('cc') == 1); tt = [t for t, v in c1]
    lay = lambda i: 'fuerte' if c1[bisect.bisect_right(tt, take[i]['beat'] + 0.05) - 1][1] >= 86 else 'suave'
    for L in ('suave', 'fuerte'):
        for lab, sel in (('arco', lambda n: n['vel'] >= 85), ('ligadura', lambda n: 9 < n['vel'] < 85)):
            v = np.array([t for i, t in res if sel(take[i]) and lay(i) == L])
            if len(v): print('  capa %-6s %-8s n=%2d mediana %+4.0f  p10 %+4.0f  p90 %+4.0f' % (L, lab, len(v), np.median(v), np.percentile(v, 10), np.percentile(v, 90)))
    print('  peores (ms, nota, intervalo, velocity):', [(t, i, notes[i]['pitch'] - notes[i - 1]['pitch'], take[i]['vel']) for t, i in sorted(((round(t), i) for i, t in res), key=lambda z: -abs(z[0]))[:12]])
