"""Note attack shape measured on the note's own harmonics (so accompaniment in the REF mix counts less).

usage: attack_harmonic.py REF_FEAT.json OUT.json NAME=audio.wav [...] [--tune-ref C] [--t0 S] [--t1 S]

Per reference note k (onset t_k, pitch p, next onset t_k1):
  E(t) = energy of partials 1..10 of p (+-40 c) from a 46 ms STFT, hop 5 ms, in dB.
  peak  = max E in [t_k - 0.1, t_k + min(ioi, EARLY)]  (EARLY = 0.25 s: the attack, not the later swell)
  start = last time before the -6 dB point where E is below peak - 20 dB (searched from t_k - 0.25)
  t6/t3/t1 = first time E reaches peak - 6 / -3 / -1 dB (after start)
  rise_ms  = t3 - start   (how long the note takes to speak)
  t3_ms    = t3 - t_k     (when the note is 'there', relative to the written onset)
  old15_ms = when the previous pitch's partials have fallen 15 dB below their level just before t_k
  slope    = dB gained in the first 40 ms after E crosses peak - 15 dB (attack steepness)
Renders are in project time = reference time.
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--tune-ref', type=float, default=13.0)
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--early', type=float, default=0.25, help='peak window after t_k (s); short = attack, not swell')
a = ap.parse_args()

rn = json.load(open(a.feat))['notes']
sel = [k for k, n in enumerate(rn) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)]
HOP = 0.005


def harm_env(x, sr, pitch_c):
    nper = int(0.046 * sr)
    f, t, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - int(HOP * sr), boundary=None, padded=False)
    P = np.abs(Z) ** 2
    f0 = 440.0 * 2 ** ((pitch_c / 100.0 - 69) / 12)
    m = np.zeros(len(f), bool)
    for h in range(1, 11):
        fh = h * f0
        if fh > sr / 2 - 500:
            break
        m |= (f >= fh * 2 ** (-40 / 1200)) & (f <= fh * 2 ** (40 / 1200))
    e = P[m].sum(0)
    return t + nper / 2 / sr, 10 * np.log10(e + 1e-12)


def analyse(path, tune):
    res = []
    for k in sel:
        n = rn[k]
        tk = n['t']
        tk1 = rn[k + 1]['t'] if k + 1 < len(rn) else tk + n['dur']
        ioi = tk1 - tk
        T0 = tk - 0.35
        x, sr = load(path, max(0.0, T0), tk + min(ioi, 0.6) + 0.1)
        t, E = harm_env(x, sr, 100 * n['pitch'] + tune)
        t = t + max(0.0, T0)
        old = None
        if k > 0 and rn[k - 1]['pitch'] != n['pitch']:
            tp, Ep = harm_env(x, sr, 100 * rn[k - 1]['pitch'] + tune)
            tp = tp + max(0.0, T0)
            wl = (tp >= tk - 0.15) & (tp <= tk - 0.05)
            if wl.any():
                L = np.median(Ep[wl])
                jd = np.where((tp >= tk - 0.05) & (Ep < L - 15))[0]
                old = round(1000 * (tp[jd[0]] - tk)) if len(jd) else None
        wpk = (t >= tk - 0.1) & (t <= tk + min(ioi, a.early))
        if wpk.sum() < 3:
            continue
        peak = E[wpk].max()
        o = {'i': k, 'pitch': n['pitch'], 't': round(tk, 3), 'ioi': round(ioi, 3), 'trans': n.get('trans')}
        after = np.where((t >= tk - 0.25) & (E >= peak - 6))[0]
        if not len(after):
            res.append(o); continue
        j6 = after[0]
        below = np.where((t >= tk - 0.25) & (t <= t[j6]) & (E < peak - 20))[0]
        js = below[-1] if len(below) else np.where(t >= tk - 0.25)[0][0]
        def first(th):
            jj = np.where((np.arange(len(t)) >= js) & (E >= peak - th))[0]
            return t[jj[0]] if len(jj) else None
        t15, t6, t3, t1 = first(15), first(6), first(3), first(1)
        slope = None
        if t15 is not None:
            j15 = np.searchsorted(t, t15)
            j40 = min(len(E) - 1, j15 + int(0.04 / HOP))
            slope = round(float(E[j40] - E[j15]), 1)
        o.update({'start_ms': round(1000 * (t[js] - tk)), 't6_ms': round(1000 * (t6 - tk)),
                  't3_ms': None if t3 is None else round(1000 * (t3 - tk)),
                  'rise_ms': None if t3 is None else round(1000 * (t3 - t[js])),
                  'r15_3': None if (t3 is None or t15 is None) else round(1000 * (t3 - t15)),
                  'slope40': slope, 'old15_ms': old})
        res.append(o)
    return res


out = {}
for it in a.items:
    name, path = it.split('=', 1)
    out[name] = analyse(path, a.tune_ref if name.upper().startswith('REF') else 0.0)
json.dump({'sel': sel, 'res': out}, open(a.out, 'w'), indent=0)

keys = ['t6_ms', 't3_ms', 'r15_3', 'slope40', 'old15_ms']
print('median (and p90) per render:', keys)
for nm, rs in out.items():
    s = []
    for k in keys:
        v = [o[k] for o in rs if o.get(k) is not None]
        s.append(f'{k}={np.median(v):.0f}/{np.percentile(v, 90):.0f}' if v else f'{k}=-')
    print(f'{nm:>8}', ' '.join(s))
