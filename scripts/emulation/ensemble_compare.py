"""Compare an ensemble render (master) with the reference over an excerpt: macro loudness curve, band balance,
and write per-second macro corrections for perform_ensemble.py --corr.

usage: ensemble_compare.py REF.wav REF_T0 REF_T1 RENDER.wav REN_T0 [--corr-in C] [--corr-out C] [--gain 0.7]
REN_T0 = project time of REF_T0 in the render (usually the same when the project timeline = reference time).
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('ref'); ap.add_argument('t0', type=float); ap.add_argument('t1', type=float)
ap.add_argument('ren'); ap.add_argument('rt0', type=float)
ap.add_argument('--corr-in'); ap.add_argument('--corr-out'); ap.add_argument('--gain', type=float, default=0.7)
a = ap.parse_args()


def loud(path, t0, t1):
    x, sr = load(path, t0, t1, sr_out=22050)
    sos = signal.butter(2, 60, 'highpass', fs=sr, output='sos'); y = signal.sosfilt(sos, x)
    hop = int(0.05 * sr); win = int(0.4 * sr); n = max(1, (len(y) - win) // hop)
    L = np.array([10 * np.log10(np.mean(y[i * hop:i * hop + win] ** 2) + 1e-12) for i in range(n)])
    bands = {}
    for name, (lo, hi) in {'low': (60, 250), 'mid': (250, 2000), 'high': (2000, 8000)}.items():
        sb = signal.butter(4, [lo, hi], 'bandpass', fs=sr, output='sos'); z = signal.sosfilt(sb, x)
        bands[name] = float(10 * np.log10(np.mean(z ** 2) + 1e-12))
    t = (np.arange(n) * hop + win / 2) / sr
    return t, uniform_filter1d(L, 20, mode='nearest'), bands


tr, Lr, Br = loud(a.ref, a.t0, a.t1)
tx, Lx, Bx = loud(a.ren, a.rt0, a.rt0 + (a.t1 - a.t0))
n = min(len(Lr), len(Lx)); tr, Lr, Lx = tr[:n], Lr[:n], Lx[:n]
act = Lr > np.percentile(Lr, 90) - 40
off = float(np.median((Lx - Lr)[act]))
err = (Lx - off) - Lr
corr = float(np.corrcoef(Lr[act], Lx[act])[0, 1])
span_r = float(np.percentile(Lr[act], 95) - np.percentile(Lr[act], 5)); span_x = float(np.percentile(Lx[act], 95) - np.percentile(Lx[act], 5))
bal_r = {k: round(v - Br['mid'], 1) for k, v in Br.items()}; bal_x = {k: round(v - Bx['mid'], 1) for k, v in Bx.items()}
summary = {'macro_corr': round(corr, 3), 'macro_err_rms_db': round(float(np.sqrt(np.mean(err[act] ** 2))), 2), 'span_ref': round(span_r, 1), 'span_ren': round(span_x, 1),
           'band_balance_ref': bal_r, 'band_balance_ren': bal_x, 'offset_db': round(off, 1)}
print(json.dumps(summary))
if a.corr_out:
    c = json.load(open(a.corr_in)) if a.corr_in else {}
    mc = {float(k): v for k, v in c.get('macro_db', {}).items()}
    for s in np.arange(np.floor(tr[0]), tr[-1], 1.0):
        w = (tr >= s) & (tr < s + 1) & act
        if w.any():
            key = round(float(s + 0.5 + a.t0), 1)
            mc[key] = round(mc.get(key, 0.0) - a.gain * float(np.clip(np.mean(err[w]), -10, 10)), 2)
    c['macro_db'] = {str(k): v for k, v in sorted(mc.items())}
    c['summary'] = summary
    json.dump(c, open(a.corr_out, 'w'))
