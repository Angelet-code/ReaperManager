"""Monophonic transcription of a solo line: YIN f0 -> stable-pitch segments -> notes (+ repeated-note split by onsets).

usage: transcribe_mono.py AUDIO.wav OUT.json [--t0 S] [--t1 S] [--fmin HZ] [--fmax HZ] [--min-ms 45]
OUT.json: {"frames": {"t","f0","ap","db"} (5 ms), "notes": [{"t","dur","pitch","cents","db_peak"}]}
"""
import sys, json, argparse
import numpy as np
from scipy.ndimage import median_filter
sys.path.insert(0, __file__.rsplit('\\', 1)[0] if '\\' in __file__ else __file__.rsplit('/', 1)[0])
from audio_tools import load, yin, rms_db, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('out')
ap.add_argument('--t0', type=float, default=0); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--fmin', type=float, default=180); ap.add_argument('--fmax', type=float, default=3000)
ap.add_argument('--min-ms', type=float, default=45)
ap.add_argument('--sr', type=int, default=44100)
a = ap.parse_args()

x, sr = load(a.audio, a.t0, a.t1, sr_out=a.sr)
t, f0, aper = yin(x, sr, fmin=a.fmin, fmax=a.fmax)
tr, db = rms_db(x, sr)
n = min(len(t), len(tr)); t, f0, aper, db = t[:n], f0[:n], aper[:n], db[:n]
m = hz_to_midi(np.where(np.isfinite(f0), f0, np.nan))
voiced = np.isfinite(m) & (db > db.max() - 50)
# octave-error repair: a frame an octave off its neighbourhood median is folded back
ms = median_filter(np.nan_to_num(m, nan=0), size=9)
for k in np.where(voiced)[0]:
    d = m[k] - ms[k]
    if ms[k] > 0 and abs(abs(d) - 12) < 0.7:
        m[k] -= 12 * np.sign(d)
q = np.where(voiced, np.round(median_filter(np.nan_to_num(m, nan=0), size=5)), 0)

# segments of constant rounded pitch
notes = []
min_fr = int(a.min_ms / 5)
k = 0
while k < n:
    if q[k] == 0:
        k += 1; continue
    j = k
    while j + 1 < n and q[j + 1] == q[k]:
        j += 1
    if j - k + 1 >= min_fr:
        seg = slice(k, j + 1)
        cents = float(np.nanmedian((m[seg] - q[k]) * 100))
        notes.append({'i0': k, 'i1': j, 'pitch': int(q[k]), 'cents': round(cents, 1)})
    k = j + 1

# merge same-pitch neighbours separated by short glitches (< 40 ms) unless the level dips (re-attack)
merged = []
for nt in notes:
    if merged and nt['pitch'] == merged[-1]['pitch'] and nt['i0'] - merged[-1]['i1'] <= 8:
        gap = db[merged[-1]['i1']:nt['i0'] + 1]
        if gap.min() > max(db[merged[-1]['i1']], db[nt['i0']]) - 6:
            merged[-1]['i1'] = nt['i1']; continue
    merged.append(nt)

# split repeated notes inside one segment at clear onsets (level rise >= 6 dB within 40 ms after a dip)
final = []
for nt in merged:
    i0, i1 = nt['i0'], nt['i1']
    cuts = [i0]
    seg = db[i0:i1 + 1]
    for r in range(6, len(seg) - 6):
        dip = seg[r]
        if dip < seg[max(0, r - 8):r].max() - 6 and seg[r:r + 8].max() > dip + 6 and r + i0 - cuts[-1] > 16:
            if seg[r] == seg[max(0, r - 3):r + 4].min():
                cuts.append(i0 + r)
    cuts.append(i1 + 1)
    for c0, c1 in zip(cuts[:-1], cuts[1:]):
        if c1 - c0 >= min_fr:
            final.append({**nt, 'i0': c0, 'i1': c1 - 1})

out_notes = []
for nt in final:
    s = slice(nt['i0'], nt['i1'] + 1)
    out_notes.append({'t': round(float(t[nt['i0']]) + a.t0 - 0.0125, 4), 'dur': round(float(t[nt['i1']] - t[nt['i0']]) + 0.005, 4),
                      'pitch': nt['pitch'], 'cents': nt['cents'], 'db_peak': round(float(db[s].max()), 1)})
json.dump({'audio': a.audio, 't0': a.t0, 'frames': {'t': [round(float(v) + a.t0, 4) for v in t], 'midi': [None if not np.isfinite(v) else round(float(v), 3) for v in m],
           'ap': [round(float(v), 3) for v in aper], 'db': [round(float(v), 2) for v in db]}, 'notes': out_notes}, open(a.out, 'w'))
print(f'{len(out_notes)} notes; first:', ' '.join(f"{o['pitch']}@{o['t']:.2f}/{o['dur']:.2f}" for o in out_notes[:40]))
