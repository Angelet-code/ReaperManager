"""Measure lab7.py renders (sso_v7.md section 2).

usage: lab7_measure.py lab7.json OUT.json NAME=render.wav [NAME=render.wav ...]
Per render, on the partials of the expected note (46 ms STFT, hop 5 ms), as micro_compare / expressive_compare:
  P1/P2/P3  median pitch (cents from equal temperament, partials 1-4 power-weighted) -> does pitch bend move it?
  B         tilt (partials 4-10 minus 1-3, dB), body level, vib_c
  L         note B: contour10 over [T2, end], vibrato half-depth over time (0.2 s windows, hop 0.05 s), vib_early
            (window centres 0.10-0.30 s), vib_late (0.6-1.3 s), vib_on_s (first centre >= half of vib_late), dip at the
            CC21 switch (min over [sw, sw + 0.2] minus the median over [sw - 0.15, sw - 0.01]; V0/S use T2 + 0.30),
            tilt, arrival
  C         per note: arrival (YIN within +-45 c for 25 ms), hole at the join, tilt, vib_c
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, yin

S = json.load(open(sys.argv[1]))
HOP = 0.005


def hz(p):
    return 440.0 * 2 ** ((p - 69) / 12)


class R:
    def __init__(self, path):
        self.x, self.sr = load(path)
        self.tf, self.f0, self.aper = yin(self.x, self.sr, fmin=180, fmax=2500, hop_s=HOP)

    def spec(self, a, b):
        sr = self.sr; i0, i1 = int(max(0, a) * sr), int(b * sr)
        nper = int(0.046 * sr)
        f, t, Z = signal.stft(self.x[i0:i1], sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
        return f, t + nper / 2 / sr + i0 / sr, np.abs(Z) ** 2

    def arrival(self, p, T, lim):
        cents = 1200 * np.log2(np.maximum(self.f0, 1) / hz(p))
        idx = np.where((self.tf >= T - 0.15) & (self.tf <= lim))[0]
        run = 0
        for j in idx:
            run = run + 1 if abs(cents[j]) <= 45 else 0
            if run * HOP >= 0.025:
                return round(1000 * (self.tf[j - run + 1] - T))
        return None


def pmask(f, p, sr, width=40, hs=range(1, 11)):
    m = np.zeros(len(f), bool)
    for h in hs:
        fh = h * hz(p)
        if fh > sr / 2 - 500:
            break
        m |= (f >= fh * 2 ** (-width / 1200)) & (f <= fh * 2 ** (width / 1200))
    return m


def pitch_dev(f, P, p):
    devs, ws = [], []
    for h in range(1, 5):
        fh = h * hz(p)
        m = (f >= fh * 2 ** (-120 / 1200)) & (f <= fh * 2 ** (120 / 1200))
        idx = np.where(m)[0]
        if len(idx) < 3:
            continue
        sub = P[idx]; j = np.clip(sub.argmax(0), 1, len(idx) - 2); cols = np.arange(sub.shape[1])
        a0, a1, a2 = (np.log(sub[j + d, cols] + 1e-20) for d in (-1, 0, 1))
        den = a0 - 2 * a1 + a2
        off = np.where(np.abs(den) > 1e-9, 0.5 * (a0 - a2) / den, 0.0)
        fr = f[idx[j]] + np.clip(off, -1, 1) * (f[1] - f[0])
        devs.append(1200 * np.log2(fr / fh)); ws.append(sub.max(0))
    D = np.array(devs); W = np.array(ws)
    return (D * W).sum(0) / (W.sum(0) + 1e-20)


def cents(r, p, a, b):
    f, t, P = r.spec(a - 0.1, b + 0.1)
    w = (t >= a) & (t <= b)
    return round(float(np.median(pitch_dev(f, P[:, w], p))), 1)


def vib_trace(r, p, a, b):
    f, t, P = r.spec(a - 0.1, b + 0.1)
    w = (t >= a) & (t <= b)
    d = pitch_dev(f, P[:, w], p); tb = t[w]
    d = d - np.convolve(d, np.ones(41) / 41, mode='same')
    W = int(0.2 / HOP); out = []
    for s in range(0, len(d) - W + 1, int(0.05 / HOP)):
        q = d[s:s + W]; out.append((float(tb[s + W // 2]), float(0.5 * (np.percentile(q, 95) - np.percentile(q, 5)))))
    return out


def tilt(r, p, a, b):
    f, t, P = r.spec(a - 0.1, b + 0.1)
    w = (t >= a) & (t <= b); Pb = P[:, w]
    lo = sum(Pb[pmask(f, p, r.sr, hs=[h])].sum() for h in (1, 2, 3))
    hi = sum(Pb[pmask(f, p, r.sr, hs=[h])].sum() for h in range(4, 11) if h * hz(p) < r.sr / 2 - 500)
    return round(float(10 * np.log10(hi / lo + 1e-12)), 1)


def level(r, p, a, b):
    f, t, P = r.spec(a - 0.1, b + 0.1)
    E = 10 * np.log10(P[pmask(f, p, r.sr)].sum(0) + 1e-12)
    return t, E


def measure(r):
    res = []
    for s in S['segments']:
        o = {k: s[k] for k in ('block', 'pitch', 'pb', 'cc21', 'cc1', 'pair', 'var', 'a', 'b') if k in s}
        bl = s['block']
        if bl == 'P1':
            o['cents'] = cents(r, s['pitch'], s['T1'] + 0.15, s['end'] - 0.05)
        elif bl == 'P2':
            o['cents_before'] = cents(r, 69, s['T1'] + 0.2, s['tchg'] - 0.05)
            o['cents_after'] = cents(r, 69, s['tchg'] + 0.25, s['end'] - 0.05)
            f, t, P = r.spec(s['tchg'] - 0.2, s['end'])
            d = pitch_dev(f, P, 69); half = 0.5 * (o['cents_after'] + o['cents_before'])
            j = np.where((t >= s['tchg']) & ((d - half) * np.sign(o['cents_after'] - o['cents_before'] + 1e-9) > 0))[0]
            o['move_ms'] = round(1000 * (t[j[0]] - s['tchg'])) if len(j) else None
        elif bl == 'P3':
            o['cents_a_tail'] = cents(r, s['a'], s['T2'] - 0.07, s['T2'] - 0.01)
            o['cents_b'] = cents(r, s['b'], s['T2'] + 0.2, s['end'] - 0.05)
            o['arr_ms'] = r.arrival(s['b'], s['T2'], s['end'])
        elif bl == 'B':
            a, b = s['T1'] + 0.15, s['end'] - 0.05
            o['tilt'] = tilt(r, s['pitch'], a, b)
            t, E = level(r, s['pitch'], a, b); o['body_db'] = round(float(np.median(E[(t >= a) & (t <= b)])), 1)
            vt = vib_trace(r, s['pitch'], a, b); o['vib_c'] = round(float(np.median([v for _, v in vt])), 1)
        elif bl == 'L':
            T2, end, pb_ = s['T2'], s['end'], s['b']
            t, E = level(r, pb_, T2 - 0.4, end)
            wn = np.where((t >= T2) & (t <= end))[0]
            seg = np.array_split(wn, 10)
            cont = np.array([10 * np.log10(np.mean(10 ** (E[q] / 10)) + 1e-12) for q in seg])
            o['contour'] = [round(float(c - cont.max()), 1) for c in cont]
            o['peak_pos'] = round(float(np.argmax(cont) / 9), 2)
            sw = s['sw'] if s.get('sw') else T2 + 0.30
            pre = (t >= sw - 0.15) & (t <= sw - 0.01); post = (t >= sw) & (t <= sw + 0.2)
            o['dip_db'] = round(float(E[post].min() - np.median(E[pre])), 1)
            o['bump_db'] = round(float(E[post].max() - np.median(E[pre])), 1)
            vt = vib_trace(r, pb_, T2 + 0.05, end - 0.03)
            rel = [(c - T2, v) for c, v in vt]
            o['vib_trace'] = [[round(c, 2), round(v, 1)] for c, v in rel]
            ve = [v for c, v in rel if 0.10 <= c <= 0.30]; vl = [v for c, v in rel if 0.6 <= c <= 1.3]
            o['vib_early'] = round(float(np.median(ve)), 1) if ve else None
            o['vib_late'] = round(float(np.median(vl)), 1) if vl else None
            if vl:
                on = [c for c, v in rel if v >= 0.5 * np.median(vl)]
                o['vib_on_s'] = round(on[0], 2) if on else None
            o['tilt'] = tilt(r, pb_, T2 + 0.15, end - 0.05)
            o['arr_ms'] = r.arrival(pb_, T2, end)
        else:
            snd = s['sound']; ps = [n[0] for n in s['notes']]; rows = []
            for k, (p, ts) in enumerate(zip(ps, snd)):
                nx = snd[k + 1] if k + 1 < len(snd) else s['end']
                row = {'pitch': p, 'arr_ms': r.arrival(p, ts, nx), 'tilt': tilt(r, p, ts + 0.1, nx - 0.03)}
                vt = vib_trace(r, p, ts + 0.08, nx - 0.03)
                row['vib_c'] = round(float(np.median([v for _, v in vt])), 1) if vt else None
                if k:
                    f, t, P = r.spec(snd[k - 1], nx)
                    m = pmask(f, p, r.sr); mp = pmask(f, ps[k - 1], r.sr)
                    Ej = 10 * np.log10(P[m | mp].sum(0) + 1e-12); Ep = 10 * np.log10(P[mp].sum(0) + 1e-12); En = 10 * np.log10(P[m].sum(0) + 1e-12)
                    lo = min(float(np.median(Ep[(t >= snd[k - 1] + 0.10) & (t <= ts - 0.12)])), float(np.median(En[(t >= ts + 0.10) & (t <= nx - 0.03)])))
                    row['hole_db'] = round(float(Ej[(t >= ts - 0.12) & (t <= ts + 0.15)].min() - lo), 1)
                rows.append(row)
            o['notes'] = rows
        res.append(o)
    return res


out = {}
for it in sys.argv[3:]:
    nm, p = it.split('=', 1)
    out[nm] = measure(R(p))
json.dump(out, open(sys.argv[2], 'w'), indent=0)
for nm, res in out.items():
    print('=====', nm)
    print('P1 pitch bend -> cents:', [(o['pitch'], o['pb'], o['cents']) for o in res if o['block'] == 'P1'])
    print('P2:', [(o['cents_before'], o['cents_after'], o['move_ms']) for o in res if o['block'] == 'P2'])
    print('P3:', [(o['pb'], o['cents_a_tail'], o['cents_b'], o['arr_ms']) for o in res if o['block'] == 'P3'])
    print('B pitch cc21 cc1 tilt body vib:', [(o['pitch'], o['cc21'], o['cc1'], o['tilt'], o['body_db'], o['vib_c']) for o in res if o['block'] == 'B'])
    print('L pair var: vib_early vib_late vib_on dip bump tilt arr peak')
    for o in res:
        if o['block'] == 'L':
            print(f"  {o['pair']:>7} {o['var']:>4} {o['vib_early']!s:>5} {o['vib_late']!s:>5} {o.get('vib_on_s')!s:>5} {o['dip_db']:>5} {o['bump_db']:>5} {o['tilt']:>5} {o['arr_ms']!s:>4} {o['peak_pos']} {o['contour']}")
    for o in res:
        if o['block'] == 'C':
            n = o['notes']
            print('C arr', [q['arr_ms'] for q in n], 'hole', [q.get('hole_db') for q in n], 'tilt', [q['tilt'] for q in n],
                  'med tilt %.1f' % np.median([q['tilt'] for q in n]), 'vib', [q['vib_c'] for q in n])
