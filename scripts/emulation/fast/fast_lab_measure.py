"""Measure a fast_lab.py render: per note and per segment (25 nov 2026).

usage: fast_lab_measure.py SCHEDULE.json AUDIO.wav OUT.json [--only kind,kind] [--quiet]
Per note (times relative to its note-on):
  arr_ms    pitch arrival (f0 within +-45 c of the note for 25 ms), None = never arrives before the next note sounds
  m6_ms     new note's own harmonics reach -6 dB of their peak (old note's harmonics excluded)
  hf_db     2-8 kHz burst at the arrival: max in [arr-30, arr+60 ms] minus median of the 120 ms before
  plat_db   level plateau (p85 of 30 ms RMS from the arrival to the next arrival)
  dip_db    lowest level between the note-on and arrival+80 ms minus the previous plateau
  ghost     YIN aperiodicity in the 120 ms after the arrival (two pitches at once / noisy transition)
  ok_frac   fraction of the note's sounding span (arrival..next arrival) whose f0 is the right note
Per segment: medians of the inner notes (2nd .. 2nd to last), heard IOI (arrival to arrival) median and sd,
plateau sd (evenness), notes missing.
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('audio'); ap.add_argument('out')
ap.add_argument('--only', default=None); ap.add_argument('--quiet', action='store_true')
a = ap.parse_args()
S = json.load(open(a.schedule))
x, sr = load(a.audio)
HOP = 0.005
t, db = rms_db(x, sr, hop_s=HOP, win_s=0.03); db = uniform_filter1d(db, 3, mode='nearest')
tf, f0, aper = yin(x, sr, fmin=180, fmax=2500, hop_s=HOP)
cents = 100 * hz_to_midi(np.where(np.isfinite(f0), f0, 1.0))
sos = signal.butter(4, [2000, 8000], btype='band', fs=sr, output='sos')
tb, hdb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.02)
NPER = 2048; hop = int(sr * HOP)
fq, ts, Z = signal.stft(x, sr, window='hann', nperseg=NPER, noverlap=NPER - hop, boundary=None, padded=False)
PW = np.abs(Z) ** 2


def harm_level(fo, other):
    df = fq[1] - fq[0]
    oth = np.array([other * h for h in range(1, 18)]) if other else np.array([1e9])
    idx = []
    for h in range(1, 7):
        fh = fo * h
        if fh > 9000:
            break
        if np.min(np.abs(oth - fh)) > max(2.5 * df, 0.04 * fh):
            j = int(round(fh / df)); idx += [j - 1, j, j + 1]
    if not idx:
        return None
    return uniform_filter1d(10 * np.log10(PW[idx].sum(0) + 1e-14), 3)


only = set(a.only.split(',')) if a.only else None
rows = []
for si, s in enumerate(S['segments']):
    if only and s['kind'] not in only:
        continue
    ns = sorted(s['notes'], key=lambda n: n[1])
    ons = [n[1] for n in ns]
    res = []
    arrs = []
    for k, (p, on, L, v) in enumerate(ns):
        nxt_on = ons[k + 1] if k + 1 < len(ns) else on + L
        ok = np.isfinite(f0) & (np.abs(cents - 100 * p) < 45)
        need = int(0.025 / HOP)
        arr = None
        for j in np.where((tf >= on - 0.05) & (tf <= nxt_on + 0.4))[0]:
            if j + need < len(ok) and ok[j:j + need].all():
                arr = tf[j]; break
        arrs.append(arr)
        res.append({'k': k, 'pitch': p, 'on': round(on, 3), 'vel': v, 'arr_ms': None if arr is None else round(1000 * (arr - on))})
    for k, r in enumerate(res):
        p, on, L, v = ns[k]
        arr = arrs[k]
        if arr is None:
            continue
        nxt = next((x_ for x_ in arrs[k + 1:] if x_ is not None), None)
        end = nxt if nxt is not None else min(on + L + 0.05, arr + 1.0)
        if end - arr < 0.04:
            end = arr + 0.04
        wp = (t >= arr) & (t <= end)
        plat = float(np.percentile(db[wp], 85))
        wh = (tb >= arr - 0.03) & (tb <= arr + 0.06); wb = (tb >= arr - 0.15) & (tb < arr - 0.03)
        hf = float(hdb[wh].max() - np.median(hdb[wb]))
        wg = (tf >= arr) & (tf <= arr + 0.12)
        gh = float(np.median(aper[wg]))
        ws = (tf >= arr) & (tf <= end)
        okf = float(np.mean(np.isfinite(f0[ws]) & (np.abs(cents[ws] - 100 * p) < 50))) if ws.any() else None
        prev_p = ns[k - 1][0] if k else None
        Ln = harm_level(midi_to_hz(p), midi_to_hz(prev_p) if prev_p and prev_p != p else None)
        m6 = None
        if Ln is not None:
            wpk = (ts >= on) & (ts <= min(end, on + 0.6))
            if wpk.any():
                pk = Ln[wpk].max()
                j = np.where((ts >= on - 0.05) & (Ln >= pk - 6))[0]
                m6 = round(1000 * (ts[j[0]] - on)) if len(j) else None
        r.update({'m6_ms': m6, 'hf_db': round(hf, 1), 'plat_db': round(plat, 1), 'ghost': round(gh, 3),
                  'ok_frac': None if okf is None else round(okf, 2)})
        if k:
            prev_plat = res[k - 1].get('plat_db')
            wd = (t >= on) & (t <= arr + 0.08)
            if prev_plat is not None and wd.any():
                r['dip_db'] = round(float(db[wd].min() - prev_plat), 1)
    inner = res[1:-1] if len(res) > 2 else res

    def med(key):
        v = [r.get(key) for r in inner if r.get(key) is not None]
        return round(float(np.median(v)), 3 if key == 'ghost' else 1) if v else None
    heard = [1000 * (arrs[k + 1] - arrs[k]) for k in range(len(arrs) - 1) if arrs[k] is not None and arrs[k + 1] is not None]
    plats = [r.get('plat_db') for r in inner if r.get('plat_db') is not None]
    meta = {k_: v_ for k_, v_ in s.items() if k_ not in ('notes', 'cc', 'base', 't0')}
    row = {'seg': si, 't0': s['t0'], **meta, 'cc1': s['base'].get(1), 'vib21': s['base'].get(21),
           'arr_ms': med('arr_ms'), 'm6_ms': med('m6_ms'), 'hf_db': med('hf_db'), 'dip_db': med('dip_db'),
           'ghost': med('ghost'), 'ok_frac': med('ok_frac'),
           'heard_ioi_med': round(float(np.median(heard))) if heard else None,
           'heard_ioi_sd': round(float(np.std(heard))) if len(heard) > 1 else None,
           'plat_sd': round(float(np.std(plats)), 2) if len(plats) > 1 else None,
           'plat_med': round(float(np.median(plats)), 1) if plats else None,
           'missing': sum(1 for x_ in arrs if x_ is None), 'notes': res}
    rows.append(row)

json.dump(rows, open(a.out, 'w'), indent=0)
if not a.quiet:
    cols = ['seg', 'kind', 'art', 'ioi', 'vel', 'gap_s', 'len_s', 'cc1', 'vib', 'overlap', 'arr_ms', 'm6_ms', 'hf_db', 'dip_db',
            'ghost', 'ok_frac', 'heard_ioi_med', 'heard_ioi_sd', 'plat_med', 'plat_sd', 'missing']
    print(' '.join(f'{c[:9]:>9}' for c in cols))
    for r in rows:
        print(' '.join(f'{str(r.get(c, "")) if r.get(c) is not None else "-":>9}'[:9].rjust(9) for c in cols))
