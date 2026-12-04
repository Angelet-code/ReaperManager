"""Measure lab8 (see lab8.py). Per segment, on the note's partials (46 ms STFT, hop 5 ms): level, tilt (partials 4-10
minus 1-3), pitch (cents, partials 1-4), vibrato half-depth over 0.2 s windows, AM depth of the partial energy.
Nulls: waveform difference between two segments on the same pitch, aligned on the note start (dB under the signal).
usage: lab8_measure.py GEN_DIR RENDER.wav OUT.json
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

G, WAV, OUT = sys.argv[1:4]
D = json.load(open(os.path.join(G, 'lab8.json')))
SEG = D['segments']
HOP = 0.005


def series(t0, t1, pitch):
    x, sr = load(WAV, t0, t1)
    nper = int(0.046 * sr)
    f, t, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
    t = t + nper / 2 / sr + t0
    P = np.abs(Z) ** 2
    f0 = 440.0 * 2 ** ((pitch - 69) / 12)
    band = lambda h, c: (f >= h * f0 * 2 ** (-c / 1200)) & (f <= h * f0 * 2 ** (c / 1200))
    H = [band(h, 40) for h in range(1, 11)]
    lo = sum(P[m].sum(0) for m in H[:3]); hi = sum(P[m].sum(0) for m in H[3:])
    lev = 10 * np.log10(lo + hi + 1e-12); tilt = 10 * np.log10(hi / (lo + 1e-20) + 1e-12)
    devs, ws = [], []
    for h in range(1, 5):
        idx = np.where(band(h, 80))[0]
        sub = P[idx]
        j = np.clip(sub.argmax(0), 1, len(idx) - 2); cols = np.arange(sub.shape[1])
        a0, a1, a2 = (np.log(sub[j + d, cols] + 1e-20) for d in (-1, 0, 1))
        den = a0 - 2 * a1 + a2
        off = np.where(np.abs(den) > 1e-9, 0.5 * (a0 - a2) / den, 0.0)
        fr = f[idx[j]] + np.clip(off, -1, 1) * (f[1] - f[0])
        devs.append(1200 * np.log2(fr / (h * f0))); ws.append(sub.max(0))
    cents = (np.array(devs) * np.array(ws)).sum(0) / (np.array(ws).sum(0) + 1e-20)
    return t, lev, tilt, cents


def vib_track(t, cents, lev):
    d = cents - np.convolve(cents, np.ones(41) / 41, mode='same')
    a = lev - np.convolve(lev, np.ones(41) / 41, mode='same')
    W = int(0.2 / HOP); out = []
    for s in range(20, len(d) - W - 20, W // 2):
        q = d[s:s + W]; r = a[s:s + W]
        out.append((round(float(t[s + W // 2]), 2), round(float(0.5 * (np.percentile(q, 95) - np.percentile(q, 5))), 1),
                    round(float(0.5 * (np.percentile(r, 95) - np.percentile(r, 5))), 2)))
    return out


def stat(t, v, a, b):
    m = (t >= a) & (t <= b)
    return round(float(np.median(v[m])), 2) if m.sum() else None


res = []
for k, s in enumerate(SEG):
    p = s.get('pitch') or s['notes'][0][0]
    o = {'k': k, 'block': s['block'], **{q: s[q] for q in s if q not in ('notes', 'block')}}
    t0, t1 = s['T1'], s['end']
    if s['block'] in ('V', 'PB', 'PBref', 'D', 'Ea'):
        t, lev, tilt, c = series(t0 - 0.1, t1 + 0.05, p)
        o['level'] = stat(t, lev, t0 + 0.5, t1 - 0.2); o['tilt'] = stat(t, tilt, t0 + 0.5, t1 - 0.2)
        vt = vib_track(t[(t >= t0 + 0.3) & (t <= t1 - 0.1)], c[(t >= t0 + 0.3) & (t <= t1 - 0.1)],
                       lev[(t >= t0 + 0.3) & (t <= t1 - 0.1)])
        o['vib_c'] = round(float(np.median([v[1] for v in vt])), 1) if vt else None
        o['am_db'] = round(float(np.median([v[2] for v in vt])), 2) if vt else None
        if s['block'] == 'Ea':
            o['attack_peak'] = round(float(lev[(t >= t0) & (t <= t0 + 0.15)].max() - stat(t, lev, t0 + 0.4, t1 - 0.2)), 1)
    elif s['block'] in ('VR', 'DR'):
        t, lev, tilt, c = series(t0 - 0.1, t1 + 0.05, p)
        vt = vib_track(t, c, lev)
        o['track'] = [(tt, vc, am, round(float(np.interp(tt, t, lev)), 1), round(float(np.interp(tt, t, tilt)), 1)) for tt, vc, am in vt]
    elif s['block'] in ('E', 'Ef'):
        TT = s['T']; rows = []
        for j in range(1, len(TT)):
            p0, p1 = s['notes'][j - 1][0], s['notes'][j][0]
            a, b = TT[j] - 0.35, TT[j] + 0.45
            t, lev, tilt, c = series(a, b, p1)
            _, lev0, _, _ = series(a, b, p0)
            body = stat(t, lev, TT[j] + 0.3, TT[j] + 0.42)
            prev = stat(t, lev0, TT[j] - 0.3, TT[j] - 0.18)
            # bump on the old note before the change, trough between, arrival of the new pitch
            m_old = (t >= TT[j] - 0.2) & (t <= TT[j] + 0.05)
            bump = float(lev0[m_old].max() - prev) if m_old.sum() else None
            tot = 10 * np.log10(10 ** (lev / 10) + 10 ** (lev0 / 10))
            m_tr = (t >= TT[j] - 0.1) & (t <= TT[j] + 0.3)
            trough = float(tot[m_tr].min() - max(body, prev)) if m_tr.sum() else None
            arr = t[(t >= TT[j] - 0.2) & (lev > lev0 + 3)]
            # bow noise: energy 2-8 kHz between the partials around the change
            rows.append({'j': j, 'bump_db': round(bump, 1), 'trough_db': round(trough, 1),
                         'arrival_ms': round(float((arr[0] - TT[j]) * 1000), 0) if len(arr) else None})
        o['changes'] = rows
    elif s['block'] == 'W':
        T2 = s['T2']; a, b = T2 - 0.35, T2 + 0.5
        t, lev, tilt, c = series(a, b, 76); _, lev0, _, _ = series(a, b, 74)
        prev = stat(t, lev0, T2 - 0.3, T2 - 0.18); body = stat(t, lev, T2 + 0.3, T2 + 0.45)
        m_old = (t >= T2 - 0.2) & (t <= T2 + 0.05)
        tot = 10 * np.log10(10 ** (lev / 10) + 10 ** (lev0 / 10)); m_tr = (t >= T2 - 0.1) & (t <= T2 + 0.3)
        arr = t[(t >= T2 - 0.2) & (lev > lev0 + 3)]
        o.update({'bump_db': round(float(lev0[m_old].max() - prev), 1), 'trough_db': round(float(tot[m_tr].min() - max(body, prev)), 1),
                  'arrival_ms': round(float((arr[0] - T2) * 1000), 0) if len(arr) else None, 'body_db': body})
    res.append(o)


def null(sa, sb, a=0.5, b=2.2):
    xa, sr = load(WAV, sa['T1'] + a, sa['T1'] + b); xb, _ = load(WAV, sb['T1'] + a, sb['T1'] + b)
    n = min(len(xa), len(xb)); xa, xb = xa[:n], xb[:n]
    best = None
    for lag in range(-64, 65, 2):      # sub-block misalignment
        ya = xa[max(0, lag):n + min(0, lag)]; yb = xb[max(0, -lag):n - max(0, lag)]
        e = 10 * np.log10(np.sum((ya - yb) ** 2) / (np.sum(ya ** 2) + 1e-20) + 1e-20)
        best = e if best is None or e < best else best
    return round(float(best), 1)


V = [s for s in SEG if s['block'] == 'V']
nulls = {'V_adjacent': [(V[i]['cc21'], V[i + 1]['cc21'], null(V[i], V[i + 1])) for i in range(len(V) - 1)],
         'V_100_vs_100': null(V[8], V[10]), 'V_65_vs_127': null(V[5], V[9]), 'V_0_vs_64': null(V[0], V[4])}
Dn = [s for s in SEG if s['block'] == 'D']
nulls['D_adjacent'] = [(Dn[i]['cc1'], Dn[i + 1]['cc1'], Dn[i]['cc21'], null(Dn[i], Dn[i + 1])) for i in range(len(Dn) - 1) if Dn[i]['cc21'] == Dn[i + 1]['cc21']]
json.dump({'res': res, 'nulls': nulls}, open(OUT, 'w'), indent=0)
for o in res:
    b = o['block']
    if b in ('V', 'D', 'PB', 'PBref', 'Ea'):
        print(b, {q: o[q] for q in o if q not in ('k', 'block', 'T1', 'end', 'track')})
    elif b in ('VR', 'DR'):
        print(b, o.get('cc21_from', o.get('cc1_from')), '->', o.get('cc21_to', o.get('cc1_to')), '(t, vib_c, am_db, level, tilt):')
        for r in o['track']:
            print('    ', r)
    elif b in ('E', 'Ef'):
        print(b, 'vel', o['vel'], 'BE', o['be'], o['changes'])
    else:
        print(b, {q: o[q] for q in o if q not in ('k', 'block', 'T1', 'T2', 'end')})
print(json.dumps(nulls))
