"""How each note speaks: level of the note's own partials at fixed times after its onset, relative to the note's body.
usage: onset_shape.py NOTES.json NAME=wav [NAME=wav ...] [--tune NAME=cents] [--dump out.json]
The onset of each note is found per file (first frame within -0.15..+0.25 s of the listed time where the new pitch's
partials pass the old pitch's), so a late or early render is not counted as a slow attack."""
import sys, json, numpy as np, soundfile as sf
args = [a for a in sys.argv[1:] if not a.startswith('--')]
notes = json.load(open(args[0]))['notes']
tune = {'REF': 13.0}
HOP = 0.005; WIN = 0.030
OFFS = [0.02, 0.04, 0.07, 0.10, 0.15, 0.22, 0.30]


def band_env(x, sr, t0, t1, midi, cents):
    f0 = 440 * 2 ** ((midi - 69) / 12) * 2 ** (cents / 1200)
    a = max(0, int((t0 - WIN) * sr)); b = min(len(x), int((t1 + WIN) * sr))
    seg = x[a:b]; w = int(WIN * sr); h = int(HOP * sr); nfft = 1 << 14
    f = np.fft.rfftfreq(nfft, 1 / sr); mask = np.zeros(len(f), bool)
    for k in range(1, 9):
        if f0 * k < sr / 2 - 500: mask |= (f > f0 * k * 0.97) & (f < f0 * k * 1.03)
    env = []; ts = []
    for s in range(0, len(seg) - w, h):
        S = np.abs(np.fft.rfft(seg[s:s + w] * np.hanning(w), nfft))
        env.append(10 * np.log10((S[mask] ** 2).sum() + 1e-12)); ts.append((a + s + w / 2) / sr)
    return np.array(ts), np.array(env)


out = {}
for spec in args[1:]:
    name, path = spec.split('=', 1)
    x, sr = sf.read(path); x = x.mean(1) if x.ndim > 1 else x
    c = tune.get(name, 0.0); rows = []
    for i, n in enumerate(notes):
        if n.get('orn') or n['dur'] < 0.25: rows.append(None); continue
        ts, e = band_env(x, sr, n['t'] - 0.2, n['t'] + n['dur'], n['pitch'], c)
        body = np.median(e[(ts > n['t'] + 0.4 * n['dur']) & (ts < n['t'] + 0.8 * n['dur'])])
        # onset: first time the note's partials come within 12 dB of the body and stay
        m = (ts > n['t'] - 0.15) & (ts < n['t'] + 0.25)
        idx = np.where(m & (e > body - 12))[0]
        if i > 0 and notes[i - 1]['pitch'] == n['pitch']: on = n['t']
        else: on = ts[idx[0]] if len(idx) else n['t']
        r = {'on': round(float(on - n['t']), 3)}
        for o in OFFS: r[o] = round(float(np.interp(on + o, ts, e) - body), 1)
        pk = (ts > on) & (ts < on + min(0.3, n['dur']))
        r['t90'] = round(float(ts[pk][np.argmax(e[pk] > body - 1.5)] - on), 3) if (e[pk] > body - 1.5).any() else None
        r['over'] = round(float(e[pk].max() - body), 1)
        rows.append(r)
    out[name] = rows
classes = {'largas (>=0.9 s)': lambda n: n['dur'] >= 0.9, 'medias (0.45-0.9)': lambda n: 0.45 <= n['dur'] < 0.9, 'cortas (0.25-0.45)': lambda n: n['dur'] < 0.45}
for cn, fn in classes.items():
    print(cn)
    for name, rows in out.items():
        sel = [r for r, n in zip(rows, notes) if r and fn(n)]
        if not sel: continue
        med = lambda k: np.median([r[k] for r in sel if r[k] is not None])
        print('  %-5s n=%3d | dB sobre el cuerpo a +20/40/70/100/150/220/300 ms: %s | hasta -1,5 dB: %3.0f ms | pico inicial %+.1f dB' % (
            name, len(sel), ' '.join('%5.1f' % med(o) for o in OFFS), 1000 * med('t90'), med('over')))
for a in sys.argv:
    if a.startswith('--dump='): json.dump(out, open(a[7:], 'w'))
