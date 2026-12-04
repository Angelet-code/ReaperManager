"""Lab: what gives a note a consonant on SSO Solo Violin Performance. Each case plays A (1.0 s) then B (1.0 s).
usage: lab_attack.py gen OUT_take.json | lab_attack.py measure RENDER.wav"""
import sys, json, numpy as np
CASES = [  # name, velocity of B, gap in s (negative = overlap), Bow Emph.
    ('ligado dedo v60', 60, -0.06, 0), ('ligado arco v90', 90, -0.06, 0), ('ligado arco v127', 127, -0.06, 0),
    ('arco + Bow Emph.', 100, -0.06, 1), ('hueco 60 v30', 30, 0.06, 0), ('hueco 60 v60', 60, 0.06, 0),
    ('hueco 60 v90', 90, 0.06, 0), ('hueco 60 v120', 120, 0.06, 0), ('hueco 100 v90', 90, 0.10, 0),
    ('hueco 30 v90', 90, 0.03, 0), ('hueco 60 v45', 45, 0.06, 0), ('hueco 60 v75', 75, 0.06, 0)]
if 'matrix' in sys.argv:   # legato only: does it speak faster with the vibrato samples and a higher Dynamics?
    CASES = [('%s vib%s dyn%d' % (nm, 'ON ' if v21 > 64 else 'off', c1), vel, -0.06, 0, v21, c1)
             for c1 in (55, 80, 100, 120) for v21 in (30, 100) for nm, vel in (('dedo', 60), ('arco', 100))]
PAIRS = [(74, 73), (67, 71), (78, 76)]
SLOT = 2.2; T0 = 2.0


def slots():
    k = 0
    for pa, pb in PAIRS:
        for c in CASES:
            yield T0 + SLOT * k, pa, pb, c; k += 1


if sys.argv[1] == 'gen':
    notes = []; cc = [{'beat': 0, 'cc': 1, 'value': 70}, {'beat': 0, 'cc': 11, 'value': 127}, {'beat': 0, 'cc': 17, 'value': 0},
                      {'beat': 0, 'cc': 21, 'value': 30}, {'beat': 0, 'pb': 0}]
    for t, pa, pb, c in slots():
        nm, vel, gap, emph = c[:4]
        if len(c) > 4:
            cc.append({'beat': t - 0.5, 'cc': 21, 'value': c[4]}); cc.append({'beat': t - 0.5, 'cc': 1, 'value': c[5]})
        notes.append({'pitch': pa, 'beat': t, 'len': 0.9 - max(0, gap) + max(0, -gap), 'vel': 60})
        notes.append({'pitch': pb, 'beat': t + 0.9, 'len': 0.9, 'vel': vel})
        if emph:
            cc.append({'beat': t + 0.85, 'cc': 17, 'value': 110}); cc.append({'beat': t + 1.1, 'cc': 17, 'value': 0})
    cc.sort(key=lambda c: c['beat'])
    bars = int((T0 + SLOT * len(CASES) * len(PAIRS)) / 4) + 2
    json.dump({'midi': [{'bar': 1, 'bars': bars, 'name': 'lab ataque', 'cc_shape': 'square', 'notes': notes, 'cc': cc}]}, open(sys.argv[2], 'w'))
    print('bars', bars)
else:
    import soundfile as sf
    x, sr = sf.read(sys.argv[2]); x = x.mean(1) if x.ndim > 1 else x
    H = int(0.002 * sr); W = int(0.012 * sr)

    def envs(a, b, midi):
        f0 = 440 * 2 ** ((midi - 69) / 12); nfft = 1 << 13; f = np.fft.rfftfreq(nfft, 1 / sr)
        mask = np.zeros(len(f), bool)
        for k in range(1, 7): mask |= (f > f0 * k * 0.955) & (f < f0 * k * 1.045)
        hf = (f > 5000) & (f < 14000)
        ts, p, h, tot = [], [], [], []
        for s in range(int(a * sr), int(b * sr), H):
            S = np.abs(np.fft.rfft(x[s:s + W] * np.hanning(W), nfft)) ** 2
            ts.append((s + W / 2) / sr); p.append(S[mask].sum()); h.append(S[hf].sum()); tot.append(S.sum())
        db = lambda v: 10 * np.log10(np.array(v) + 1e-14)
        return np.array(ts), db(p), db(h), db(tot)
    res = {}
    for t, pa, pb, c in slots():
        nm, vel, gap, emph = c[:4]
        tb = t + 0.9
        ts, p, h, tot = envs(tb - 0.3, tb + 0.9, pb)
        body = np.median(p[(ts > tb + 0.45) & (ts < tb + 0.8)]); hbody = np.median(h[(ts > tb + 0.45) & (ts < tb + 0.8)])
        abody = np.median(tot[(ts > tb - 0.3) & (ts < tb - 0.12)])
        up = np.where((ts > tb - 0.05) & (p > body - 20))[0]
        t20 = ts[up[0]]
        t3 = ts[np.where((ts >= t20) & (p > body - 3))[0][0]]
        w = (ts >= t20) & (ts < t20 + 0.12)
        t6 = ts[np.where((ts >= t20) & (p > body - 6))[0][0]]
        res.setdefault(nm, []).append((1000 * (t6 - tb), 1000 * (t3 - t20), p[w].max() - body, h[w].max() - hbody,
                                       tot[(ts > tb - 0.12) & (ts < t3)].min() - abody,
                                       np.median(p[(ts > t20 + 0.12) & (ts < t20 + 0.25)]) - body))
    print('%-18s | -6 dB a los | de -20 a -3 dB | pico inicial | soplo de arco | hueco antes | bajón 120-250 ms' % 'caso (3 intervalos)')
    for nm, v in res.items():
        m = np.median(np.array(v), 0); 
        print('%-18s |   %4.0f ms   |    %4.0f ms    |   %+5.1f dB   |   %+5.1f dB    |  %+6.1f dB  |  %+5.1f dB   %s' % (nm, m[0], m[1], m[2], m[3], m[4], m[5], ' '.join('%.0f' % r[1] for r in v)))
