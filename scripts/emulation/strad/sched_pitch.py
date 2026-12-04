"""Pitch arrival / slide / pitch-correct share for every note of a lab schedule render (fixed MIDI, known note-ons).

usage: sched_pitch.py AUDIO.wav NOTES.json OUT.json [--render-start 0] [--fmin 180] [--group-key g]
NOTES.json: {"notes": [{"pitch", "t" (note-on, project s), "len", "group" (any label), ...}]}
Per note k (pitch change from the previous note of the same group):
  arr_ms     note-on -> first 30 ms run within 35 c of the new pitch (sub-octave tracker errors folded)
  slide_ms   frames strictly between old and new pitch before arrival (continuous path = portamento)
  ok_share   share of [on, next on) with the right pitch (+-50 c)
  lead_db    level at arrival minus the median level of the previous note body (positive = accent)
  sep_db     deepest 30 ms level in [on-0.03, arrival] minus the louder neighbouring body (articulation)
  rise_ms    note-on -> level within 6 dB of the note's own peak (peak = max in [on, on + min(IOI, 0.5)])
  acc_db     peak in [on, on+0.15] minus the median of [on+0.2, next on) (accent; None for short notes)
Prints a per-group summary.
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('audio'); ap.add_argument('notes'); ap.add_argument('out')
ap.add_argument('--render-start', type=float, default=0.0); ap.add_argument('--fmin', type=float, default=180)
ap.add_argument('--tol', type=float, default=0.35)
a = ap.parse_args()
N = json.load(open(a.notes))['notes']
x, sr = load(a.audio, sr_out=44100)
t, db = rms_db(x, sr, win_s=0.03)
tf, f0, aper = yin(x, sr, fmin=a.fmin, fmax=3000)
n = min(len(t), len(tf)); t = t[:n] + a.render_start; db = db[:n]
m = hz_to_midi(np.where(np.isfinite(f0[:n]) & (f0[:n] > 0), f0[:n], np.nan))
HOP = 0.005


def on_pitch(mm, p, other, tol):
    ok = np.abs(mm - p) < tol
    for d in (12, 19, 24):
        if other is None or abs(p - d - other) > 1:
            ok |= np.abs(mm - (p - d)) < tol
    return ok


def w(t0, t1):
    return np.where((t >= t0) & (t < t1))[0]


out = []
for k, nt in enumerate(N):
    prev = N[k - 1] if k and N[k - 1].get('group') == nt.get('group') else None
    nxt = N[k + 1] if k + 1 < len(N) and N[k + 1].get('group') == nt.get('group') else None
    on = nt['t']; end = nxt['t'] if nxt else on + max(nt['len'], 0.3)
    p1 = nt['pitch']; p0 = prev['pitch'] if prev else None
    j = w(on - 0.01, end + 0.25)
    ok = on_pitch(m[j], p1, p0, a.tol)
    arr = None; run = 0
    for jj, o in zip(j, ok):
        run = run + 1 if o else 0
        if run >= 6:
            arr = t[jj - 5]; break
    slide = None
    if p0 is not None and p0 != p1:
        jj = w(on - 0.01, arr if arr is not None else end)
        lo_p, hi_p = min(p0, p1), max(p0, p1)
        mm = m[jj]
        slide = 5.0 * int(np.sum(np.isfinite(mm) & (mm > lo_p + a.tol) & (mm < hi_p - a.tol)))
    jo = w(on, end)
    ok_share = float(np.mean(np.abs(m[jo] - p1) < 0.5)) if len(jo) else None
    lead = sep = None
    if prev is not None:
        pb = w(prev['t'] + 0.3 * (on - prev['t']), on - 0.01)
        if len(pb):
            ref = float(np.median(db[pb]))
            if arr is not None:
                ja = w(arr, arr + 0.03)
                lead = round(float(db[ja].max() - ref), 1) if len(ja) else None
            js = w(on - 0.03, (arr if arr is not None else on + 0.08))
            if len(js):
                nb = w(on + 0.3 * (end - on), end)
                top = max(ref, float(np.median(db[nb])) if len(nb) else ref)
                sep = round(float(db[js].min() - top), 1)
    jr = w(on, on + min(end - on, 0.5))
    rise = acc = None
    if len(jr):
        pk = float(db[jr].max())
        r6 = jr[db[jr] >= pk - 6]
        rise = round(1000 * (t[r6[0]] - on)) if len(r6) else None
        jb = w(on + 0.2, end)
        jp = w(on, on + 0.15)
        if len(jb) > 10 and len(jp):
            acc = round(float(db[jp].max() - np.median(db[jb])), 1)
    out.append(dict(nt, rise_ms=rise, acc_db=acc, arr_ms=None if arr is None else round(1000 * (arr - on)), slide_ms=slide,
                    ok_share=None if ok_share is None else round(ok_share, 2), lead_db=lead, sep_db=sep))
json.dump(out, open(a.out, 'w'), indent=0)
groups = []
for o in out:
    if not groups or groups[-1][0] != o.get('group'):
        groups.append((o.get('group'), []))
    groups[-1][1].append(o)
print(f'{"group":40s} n  arr med  p90  miss | slide>=40 | ok_share med | sep med')
for g, os_ in groups:
    ch = [o for o in os_[1:] if o['pitch'] != os_[os_.index(o) - 1]['pitch']] if len(os_) > 1 else []
    ar = np.array([np.nan if o['arr_ms'] is None else o['arr_ms'] for o in os_], float)
    sl = np.array([np.nan if o['slide_ms'] is None else o['slide_ms'] for o in os_], float)
    oks = np.array([np.nan if o['ok_share'] is None else o['ok_share'] for o in os_], float)
    sp = np.array([np.nan if o['sep_db'] is None else o['sep_db'] for o in os_], float)
    f = lambda v, q: (np.nanpercentile(v, q) if np.isfinite(v).any() else np.nan)
    print(f'{str(g):40s} {len(os_):2d} {f(ar,50):7.0f} {f(ar,90):5.0f} {int(np.isnan(ar).sum()):4d} | {int(np.nansum(sl >= 40)):9d} | {f(oks,50):12.2f} | {f(sp,50):6.1f}')
