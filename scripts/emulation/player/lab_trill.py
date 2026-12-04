"""Lab: how to play a D5/E5 trill on SSO Solo Violin Performance.
usage: lab_trill.py gen OUT_take.json | lab_trill.py measure RENDER.wav [REF.wav t0 t1]"""
import sys, json, numpy as np
# name, per-note IOI (s), overlap (s; negative = gap), velocity, mode
CASES = [('ligado 75 ms v60', 0.075, 0.01, 60, 'notes'), ('ligado 75 ms v100', 0.075, 0.01, 100, 'notes'), ('ligado 75 ms v30', 0.075, 0.01, 30, 'notes'),
         ('ligado 75 ms solape 40', 0.075, 0.04, 60, 'notes'), ('ligado 75 ms hueco 5', 0.075, -0.005, 60, 'notes'),
         ('ligado 100 ms v60', 0.10, 0.01, 60, 'notes'), ('ligado 100 ms v100', 0.10, 0.01, 100, 'notes'),
         ('ligado 125 ms v60', 0.125, 0.01, 60, 'notes'), ('ligado 150 ms v60', 0.15, 0.01, 60, 'notes'),
         ('pitch bend sobre Mib5, 75 ms', 0.075, 0, 60, 'pb'), ('pitch bend sobre Mib5, 100 ms', 0.10, 0, 60, 'pb'),
         ('ligado 75 ms v60 sin vibrato', 0.075, 0.01, 60, 'notes_senza')]
SLOT = 3.0; T0 = 2.0; TR = 1.2
if sys.argv[1] == 'gen':
    notes = []; cc = [{'beat': 0, 'cc': 1, 'value': 100}, {'beat': 0, 'cc': 11, 'value': 127}, {'beat': 0, 'cc': 17, 'value': 0}, {'beat': 0, 'cc': 21, 'value': 100}, {'beat': 0, 'pb': 0}]
    for k, (nm, ioi, ov, vel, mode) in enumerate(CASES):
        t = T0 + SLOT * k
        cc.append({'beat': t - 0.3, 'cc': 21, 'value': 30 if mode == 'notes_senza' else 100})
        n = int(round(TR / ioi)); n -= n % 2
        if mode == 'pb':
            notes.append({'pitch': 74, 'beat': t, 'len': 0.4 + 0.01, 'vel': 8})
            notes.append({'pitch': 75, 'beat': t + 0.4, 'len': n * ioi + 0.01, 'vel': 60})
            for j in range(n):                       # E, D, E, D ... on an E-flat: +100 / -100 cents, 10 ms edges
                v = 8191 if j % 2 == 0 else -8192
                cc.append({'beat': round(t + 0.4 - 0.03 + j * ioi, 4), 'pb': v})
            cc.append({'beat': round(t + 0.4 + n * ioi - 0.03, 4), 'pb': 0})
            notes.append({'pitch': 74, 'beat': t + 0.4 + n * ioi, 'len': 0.5, 'vel': 60})
        else:
            notes.append({'pitch': 74, 'beat': t, 'len': 0.4 + ov, 'vel': 8})
            for j in range(n):
                notes.append({'pitch': 76 if j % 2 == 0 else 74, 'beat': round(t + 0.4 + j * ioi, 4), 'len': round(ioi + ov, 4), 'vel': vel})
            notes.append({'pitch': 74, 'beat': t + 0.4 + n * ioi, 'len': 0.5, 'vel': vel})
    cc.sort(key=lambda c: c['beat'])
    bars = int((T0 + SLOT * len(CASES)) / 4) + 2
    json.dump({'midi': [{'bar': 1, 'bars': bars, 'name': 'lab trino', 'cc_shape': 'square', 'notes': notes, 'cc': cc}]}, open(sys.argv[2], 'w')); print('bars', bars)
else:
    import soundfile as sf
    def track(path, a, b, tune=0.0):
        x, sr = sf.read(path, start=int(a * 48000), stop=int(b * 48000)); x = x.mean(1) if x.ndim > 1 else x
        W = int(0.02 * sr); H = int(0.004 * sr); NF = 1 << 15; f = np.fft.rfftfreq(NF, 1 / sr); out = []
        for s in range(0, len(x) - W, H):
            S = np.abs(np.fft.rfft(x[s:s + W] * np.hanning(W), NF))
            m = (f > 540) & (f < 720); fp = f[m][np.argmax(S[m])]
            out.append(1200 * np.log2(fp / 587.33) - tune)
        return np.array(out)
    def describe(c):
        hi = c > 100                                  # nearer E5 (200 c) than D5 (0 c)
        flips = int((hi[1:] != hi[:-1]).sum())
        up = np.median(c[hi]) if hi.any() else float('nan'); dn = np.median(c[~hi]) if (~hi).any() else float('nan')
        runs = np.diff(np.where(np.concatenate(([True], hi[1:] != hi[:-1], [True])))[0]) * 4.0
        return flips, up - dn, np.median(runs) if len(runs) else 0, (runs.max() if len(runs) else 0)
    print('%-32s | cambios de nota | salto entre las dos (c) | duracion tipica / mas larga de cada nota (ms)' % 'caso')
    if len(sys.argv) > 3:
        fl, sp, md, mxr = describe(track(sys.argv[3], float(sys.argv[4]), float(sys.argv[5]), 13.0))
        print('%-32s |      %3d        |        %5.0f            |   %4.0f / %4.0f' % ('REFERENCIA (%.1f s)' % (float(sys.argv[5]) - float(sys.argv[4])), fl, sp, md, mxr))
    for k, (nm, ioi, ov, vel, mode) in enumerate(CASES):
        t = T0 + SLOT * k
        n = int(round(TR / ioi)); n -= n % 2
        fl, sp, md, mxr = describe(track(sys.argv[2], t + 0.45, t + 0.4 + n * ioi + 0.05))
        print('%-32s |   %3d de %3d    |        %5.0f            |   %4.0f / %4.0f' % (nm, fl, n, sp, md, mxr))
