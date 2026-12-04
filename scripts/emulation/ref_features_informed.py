"""Pitch-informed per-note features for a solo line inside a dense mix (e.g. trumpet + orchestra).

Same output format as ref_features.py. Level = energy of the expected note's harmonics (h = 1..8, +-45 cents),
pitch deviation = magnitude-weighted interpolated peak of harmonics 2..5 around the expected pitch.
usage: ref_features_informed.py AUDIO.wav NOTES.json OUT.json [--hmax 8]
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('notes'); ap.add_argument('out')
ap.add_argument('--hmax', type=int, default=8)
a = ap.parse_args()
notes = [n for n in json.load(open(a.notes))['notes'] if not n.get('grace')]
T0 = max(0, notes[0]['t'] - 1.0); T1 = notes[-1]['t'] + notes[-1]['dur'] + 1.5
x, sr = load(a.audio, T0, T1, sr_out=44100)
HOP = 0.005; hop = int(sr * HOP); nfft = 8192
f, tt, Z = signal.stft(x, sr, window='hann', nperseg=4096, noverlap=4096 - hop, nfft=nfft, boundary=None)
M = np.abs(Z)
t = tt + T0 + 0.0  # frame centres
df = f[1] - f[0]
n = len(t)
note_of = np.full(n, -1)
for k, nt in enumerate(notes):
    end = notes[k + 1]['t'] if k + 1 < len(notes) and notes[k + 1]['t'] - (nt['t'] + nt['dur']) < 0.08 else nt['t'] + nt['dur']
    note_of[(t >= nt['t']) & (t < end)] = k
db = np.full(n, -120.0); cents = np.full(n, np.nan)
for j in range(n):
    k = note_of[j]
    if k < 0:
        # between notes: level of the previous/next note's harmonics (for dips); use previous note
        prev = [i for i in range(len(notes)) if notes[i]['t'] <= t[j]]
        k = prev[-1] if prev else 0
    f0 = 440 * 2 ** ((notes[k]['pitch'] - 69) / 12)
    e = 0.0; num = 0.0; den = 0.0
    for h in range(1, a.hmax + 1):
        fh = f0 * h
        if fh > sr / 2 - 200:
            break
        lo = int(fh * 2 ** (-45 / 1200) / df); hi = int(np.ceil(fh * 2 ** (45 / 1200) / df)) + 1
        seg = M[lo:hi, j]
        if not len(seg):
            continue
        i = int(np.argmax(seg)); e += float((seg ** 2).sum())
        if 2 <= h <= 5 and 0 < i < len(seg) - 1:
            y0, y1, y2 = np.log(seg[i - 1] + 1e-12), np.log(seg[i] + 1e-12), np.log(seg[i + 1] + 1e-12)
            d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-12)
            fp = (lo + i + d) * df
            c = 1200 * np.log2(fp / fh)
            num += c * seg[i]; den += seg[i]
    db[j] = 10 * np.log10(e + 1e-12)
    if den > 0 and note_of[j] >= 0:
        cents[j] = num / den
db -= 20 * np.log10(nfft)  # rough scale
dbs = uniform_filter1d(db, int(0.12 / HOP), mode='nearest')


def vib_ext(c):
    c = np.asarray(c, float); ok = np.isfinite(c)
    if ok.sum() < 40:
        return None, None
    c = np.interp(np.arange(len(c)), np.where(ok)[0], c[ok])
    tr = uniform_filter1d(c, int(0.3 / HOP) | 1, mode='nearest'); d = c - tr
    ext = float(np.sqrt(2) * np.sqrt((d ** 2).mean()))
    F = np.abs(np.fft.rfft(d * np.hanning(len(d)), 8192)); fr = np.fft.rfftfreq(8192, HOP)
    b = (fr > 3) & (fr < 9.5)
    return ext, float(fr[b][np.argmax(F[b])])


idx = lambda tt_: int(np.clip(round((tt_ - t[0]) / HOP), 0, n - 1))
vib_series = np.full(n, np.nan); feats = []
for k, nt in enumerate(notes):
    on = nt['t']; off = on + nt['dur']
    nxt = notes[k + 1]['t'] if k + 1 < len(notes) else off + 0.3
    i0, i1 = idx(on), idx(max(on + 0.02, min(off, nxt)))
    seg = db[i0:i1 + 1]; segs = dbs[i0:i1 + 1]
    pk = float(segs.max()); ipk = int(np.argmax(segs)); L = max(1, len(seg) - 1)
    c = cents[i0:i1 + 1]
    W = int(0.25 / HOP); prof = []
    for j in range(0, len(c) - W + 1, int(0.05 / HOP)):
        e, _ = vib_ext(c[j:j + W]); prof.append(e if e is not None else np.nan)
        if e is not None:
            vib_series[i0 + j + W // 2] = e
    ext, rate = vib_ext(c[int(len(c) * 0.25):]) if len(c) > 80 else (None, None)
    vib_on = None
    if prof and np.nanmax(prof) > 8:
        vib_on = round(int(np.argmax(np.array(prof) > 8)) * 0.05 + 0.125, 3)
    trans = None
    if k > 0:
        pv = notes[k - 1]; pend = pv['t'] + pv['dur']
        w0, w1 = idx(on - 0.08), idx(on + 0.08)
        dip = float(dbs[w0:w1 + 1].min() - max(dbs[idx(on - 0.25):idx(on - 0.05) + 1].mean(), dbs[idx(on + 0.05):idx(on + 0.25) + 1].mean()))
        trans = {'gap': round(on - pend, 3), 'dip_db': round(dip, 1), 'interval': nt['pitch'] - pv['pitch']}
    above = np.where(segs > pk - 3)[0]
    feats.append({'i': k, 'pitch': nt['pitch'], 't': round(on, 4), 'dur': round(nt['dur'], 4), 'peak_db': round(pk, 2), 'peak_pos': round(ipk / L, 3),
                  'entry_db': round(float(segs[:max(2, int(0.05 / HOP))].mean()) - pk, 2), 'exit_db': round(float(segs[-max(2, int(0.05 / HOP)):].mean()) - pk, 2),
                  'mean_db': round(float(segs.mean()), 2), 'attack_s': round(float(above[0] * HOP), 3) if len(above) else None,
                  'contour': [round(float(segs[int(round(q * L))]), 2) for q in np.linspace(0, 1, 11)],
                  'vib_ext': None if ext is None else round(ext, 1), 'vib_rate': None if rate is None else round(rate, 2), 'vib_on_s': vib_on,
                  'arrive_s': 0.0, 'trans': trans, 'slur': bool(nt.get('slur_from_prev')), 'breath': bool(nt.get('after_breath'))})
json.dump({'audio': a.audio, 'T0': T0, 'hop': HOP, 'notes': feats,
           'frames': {'t': [round(float(v), 3) for v in t], 'db': [round(float(v), 2) for v in db],
                      'cents': [None if not np.isfinite(v) else round(float(v), 1) for v in cents],
                      'vib': [None if not np.isfinite(v) else round(float(v), 1) for v in vib_series]}}, open(a.out, 'w'))
P = np.array([q['peak_db'] for q in feats]); V = [q['vib_ext'] for q in feats if q['vib_ext'] is not None]
print(f'{len(feats)} notes; peak range {P.min():.1f}..{P.max():.1f}; vib median {np.median(V) if V else None}, rates', np.nanmedian([q['vib_rate'] or np.nan for q in feats]))
