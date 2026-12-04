"""Per-transition crossfade between the old and the new note, measured on their own harmonics (fast-passage study).

Total RMS hides a slow attack when the old note keeps ringing; here each note is tracked on harmonics that do not
collide with the other note's harmonics.

usage: pitch_xfade.py NOTES.json OUT.json NAME=audio.wav [...] [--t0 S --t1 S] [--tune-ref 13]
NOTES.json: a features file ({"notes": [{pitch, t, dur}, ...]}) or a lab schedule converted by the caller.
Per transition k-1 -> k (different pitches; onset t_k):
  new_rise_ms   new note: time from -20 dB to -3 dB of its own peak (peak = max in [t_k, t_k + min(IOI, 0.6)])
  new_m6_ms     time (re t_k) at which the new note reaches -6 dB of its peak
  old_m10_ms    time (re t_k) at which the old note has fallen 10 dB below its level at t_k - 0.15
  both_ms       how long both notes are within 12 dB of their own peaks at the same time (audible overlap)
  new_at50      new-note level 50 ms after new_m6 relative to its peak (does it keep swelling?)
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('notes'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--tune-ref', type=float, default=13.0)
ap.add_argument('--offset', type=float, default=0.0, help='seconds added to note times for the audio (all items)')
a = ap.parse_args()
rn = json.load(open(a.notes))['notes']
sel = [k for k in range(1, len(rn)) if rn[k]['pitch'] != rn[k - 1]['pitch']
       and (a.t0 is None or rn[k]['t'] >= a.t0) and (a.t1 is None or rn[k]['t'] < a.t1)]

NPER = 2048; HOP_S = 0.005


def harm_bins(f, fo, other, nh=6):
    """harmonics of fo (1..nh) farther than 2.5 bins (and 4 %) from any harmonic of 'other'"""
    df = f[1] - f[0]
    oth = np.array([other * h for h in range(1, 3 * nh)])
    keep = []
    for h in range(1, nh + 1):
        fh = fo * h
        if fh > 9000:
            break
        if np.min(np.abs(oth - fh)) > max(2.5 * df, 0.04 * fh):
            keep.append(fh)
    return keep


def band_level(f, P, freqs):
    if not freqs:
        return None
    idx = []
    for fh in freqs:
        j = int(round(fh / (f[1] - f[0])))
        idx += [j - 1, j, j + 1]
    return 10 * np.log10(P[np.clip(idx, 0, len(f) - 1)].sum(0) + 1e-14)


def first(t, cond, after):
    j = np.where((t >= after) & cond)[0]
    return t[j[0]] if len(j) else None


out = {}
for it in a.items:
    name, path = it.split('=', 1)
    tune = a.tune_ref if name.upper().startswith('REF') else 0.0
    T0 = max(0.0, rn[sel[0]]['t'] + a.offset - 1.0); T1 = rn[sel[-1]]['t'] + a.offset + rn[sel[-1]]['dur'] + 1.0
    x, sr = load(path, T0, T1)
    hop = int(sr * HOP_S)
    f, ts, Z = signal.stft(x, sr, window='hann', nperseg=NPER, noverlap=NPER - hop, boundary=None, padded=False)
    ts = ts + T0 - a.offset  # note time axis
    P = np.abs(Z) ** 2
    res = []
    for k in sel:
        n0, n1 = rn[k - 1], rn[k]
        tk = n1['t']; ioi = (rn[k + 1]['t'] - tk) if k + 1 < len(rn) else n1['dur']
        fo = midi_to_hz(n0['pitch']) * 2 ** (tune / 1200); fn = midi_to_hz(n1['pitch']) * 2 ** (tune / 1200)
        ho = harm_bins(f, fo, fn); hn = harm_bins(f, fn, fo)
        Lo = band_level(f, P, ho); Ln = band_level(f, P, hn)
        o = {'i': k, 'from': n0['pitch'], 'to': n1['pitch'], 't': round(tk, 3), 'ioi': round(ioi, 3), 'nh': [len(ho), len(hn)]}
        if Lo is None or Ln is None:
            res.append(o); continue
        Lo = uniform_filter1d(Lo, 3); Ln = uniform_filter1d(Ln, 3)
        wpk = (ts >= tk) & (ts <= tk + min(ioi, 0.6))
        pk = Ln[wpk].max()
        lo_ref = np.median(Lo[(ts >= tk - 0.2) & (ts <= tk - 0.1)])
        t20 = first(ts, Ln >= pk - 20, tk - 0.35); t3 = first(ts, Ln >= pk - 3, tk - 0.35)
        t6 = first(ts, Ln >= pk - 6, tk - 0.35)
        tod = first(ts, Lo <= lo_ref - 10, tk - 0.15)
        wb = (ts >= tk - 0.35) & (ts <= tk + 0.5)
        both = np.sum((Ln[wb] >= pk - 12) & (Lo[wb] >= lo_ref - 12)) * HOP_S
        at50 = None
        if t6 is not None:
            at50 = float(np.interp(t6 + 0.05, ts, Ln) - pk)
        o.update({'new_rise_ms': None if (t20 is None or t3 is None) else round(1000 * (t3 - t20)),
                  'new_m6_ms': None if t6 is None else round(1000 * (t6 - tk)),
                  'old_m10_ms': None if tod is None else round(1000 * (tod - tk)),
                  'both_ms': round(1000 * both), 'new_at50': None if at50 is None else round(at50, 1)})
        res.append(o)
    out[name] = res

json.dump(out, open(a.out, 'w'), indent=0)
keys = ['new_rise_ms', 'new_m6_ms', 'old_m10_ms', 'both_ms', 'new_at50']
for nm, res in out.items():
    def m(key):
        v = [r[key] for r in res if r.get(key) is not None]
        return (round(float(np.median(v)), 1), round(float(np.percentile(v, 90)), 1)) if v else None
    print(f'{nm:>8}', ' '.join(f'{k}={m(k)}' for k in keys))
