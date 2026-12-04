"""Per-note performance features of a monophonic line (reference recording or a render).

usage: ref_features.py AUDIO.wav NOTES.json OUT.json [--t0 S --t1 S] [--offset S]
NOTES.json: {"notes": [{"t","dur","pitch"}...]} in seconds of AUDIO (after --offset is added to every note time).
Per note: onset/offset, level contour (5 ms dB), peak, peak position, entry/exit level vs peak, attack time,
vibrato extent/rate (+ onset), pitch-arrival time, transition from the previous note (gap / dip / glide).
Also frame series (t, db, cents vs note, vib extent) so curves can be rebuilt.
"""
import sys, os, json, argparse
import numpy as np
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('notes'); ap.add_argument('out')
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--offset', type=float, default=0.0)
ap.add_argument('--fmin', type=float, default=180); ap.add_argument('--fmax', type=float, default=3000)
a = ap.parse_args()

notes = json.load(open(a.notes))['notes']
notes = [dict(n, t=n['t'] + a.offset) for n in notes]
if a.t1:
    notes = [n for n in notes if a.t0 <= n['t'] < a.t1]
T0 = max(0, (notes[0]['t'] if notes else a.t0) - 1.0)
T1 = (notes[-1]['t'] + notes[-1]['dur'] + 1.5) if notes else a.t1
x, sr = load(a.audio, T0, T1, sr_out=44100)
t, db = rms_db(x, sr, win_s=0.03)
tf, f0, aper = yin(x, sr, fmin=a.fmin, fmax=a.fmax)
n = min(len(t), len(tf)); t = t[:n] + T0; db = db[:n]; f0 = f0[:n]
m = hz_to_midi(np.where(np.isfinite(f0) & (f0 > 0), f0, np.nan))
HOP = 0.005
dbs = uniform_filter1d(db, int(0.12 / HOP), mode='nearest')  # vibrato-free level for contours


def idx(tt):
    return int(np.clip(round((tt - t[0]) / HOP), 0, n - 1))


def vib_ext(c):
    c = np.asarray(c, float)
    ok = np.isfinite(c)
    if ok.sum() < 40:
        return None, None
    c = np.interp(np.arange(len(c)), np.where(ok)[0], c[ok])
    tr = uniform_filter1d(c, int(0.3 / HOP) | 1, mode='nearest')
    d = c - tr
    ext = float(np.sqrt(2) * np.sqrt((d ** 2).mean()))
    F = np.abs(np.fft.rfft(d * np.hanning(len(d)), 8192)); fr = np.fft.rfftfreq(8192, HOP)
    b = (fr > 3) & (fr < 9.5)
    return ext, float(fr[b][np.argmax(F[b])])


feats = []
cents_series = np.full(n, np.nan); vib_series = np.full(n, np.nan)
for k, nt in enumerate(notes):
    on = nt['t']; off = on + nt['dur']
    nxt = notes[k + 1]['t'] if k + 1 < len(notes) else off + 0.3
    i0, i1 = idx(on), idx(max(on + 0.02, min(off, nxt)))
    seg = db[i0:i1 + 1]
    pk = float(seg.max()); ipk = int(np.argmax(seg))
    L = max(1, len(seg) - 1)
    c = (m[i0:i1 + 1] - nt['pitch']) * 100
    c = np.where(np.abs(c) < 150, c, np.nan)
    cents_series[i0:i1 + 1] = c
    # vibrato: extent in sliding 0.25 s windows inside the note
    W = int(0.25 / HOP)
    prof = []
    for j in range(0, len(c) - W + 1, int(0.05 / HOP)):
        e, _ = vib_ext(c[j:j + W]); prof.append(e if e is not None else np.nan)
        if e is not None:
            vib_series[i0 + j + W // 2] = e
    ext, rate = vib_ext(c[int(len(c) * 0.25):]) if len(c) > 80 else (None, None)
    vib_on = None
    if prof and np.nanmax(prof) > 8:
        jj = int(np.argmax(np.array(prof) > 8)); vib_on = round(jj * 0.05 + 0.125, 3)
    # pitch arrival: first frame from which |cents| < 35 for 50 ms
    arr = None
    for j in range(len(c) - 10):
        if np.all(np.abs(np.nan_to_num(c[j:j + 10], nan=999)) < 35):
            arr = round(j * HOP, 3); break
    # transition from previous note
    trans = None
    if k > 0:
        pv = notes[k - 1]; pend = pv['t'] + pv['dur']
        gap = on - pend
        w0, w1 = idx(on - 0.08), idx(on + 0.08)
        dip = float(db[w0:w1 + 1].min() - max(db[idx(on - 0.25):idx(on - 0.05) + 1].mean(), db[idx(on + 0.05):idx(on + 0.25) + 1].mean()))
        trans = {'gap': round(gap, 3), 'dip_db': round(dip, 1), 'interval': nt['pitch'] - pv['pitch']}
    contour = [round(float(dbs[i0 + int(round(q * L))]), 2) for q in np.linspace(0, 1, 11)]
    att = None
    above = np.where(seg > pk - 3)[0]
    if len(above):
        att = round(float(above[0] * HOP), 3)
    feats.append({'i': k, 'pitch': nt['pitch'], 't': round(on, 4), 'dur': round(nt['dur'], 4), 'peak_db': round(pk, 2), 'peak_pos': round(ipk / L, 3),
                  'entry_db': round(float(seg[:max(2, int(0.05 / HOP))].mean()) - pk, 2), 'exit_db': round(float(seg[-max(2, int(0.05 / HOP)):].mean()) - pk, 2),
                  'mean_db': round(float(seg.mean()), 2), 'attack_s': att, 'contour': contour,
                  'vib_ext': None if ext is None else round(ext, 1), 'vib_rate': None if rate is None else round(rate, 2), 'vib_on_s': vib_on,
                  'arrive_s': arr, 'trans': trans,
                  'cents_med': None if not np.isfinite(c).any() else round(float(np.nanmedian(c[int(len(c) * 0.2):] if len(c) > 10 else c)), 1)})
out = {'audio': a.audio, 'T0': T0, 'hop': HOP, 'notes': feats,
       'frames': {'t': [round(float(v), 3) for v in t], 'db': [round(float(v), 2) for v in db],
                  'cents': [None if not np.isfinite(v) else round(float(v), 1) for v in cents_series],
                  'vib': [None if not np.isfinite(v) else round(float(v), 1) for v in vib_series],
                  'midi': [None if not np.isfinite(v) else round(float(v), 2) for v in m]}}
json.dump(out, open(a.out, 'w'))
P = np.array([f['peak_db'] for f in feats])
print(f'{len(feats)} notes; peak dB range {P.min():.1f}..{P.max():.1f}; vib ext median', np.nanmedian([f['vib_ext'] or np.nan for f in feats]))
