"""How fast does each note 'arrive' in a mono-line render compared with the reference (fast-passage study, 25 nov 2026).

usage: onset_profile.py REF_FEAT.json OUT.json NAME=audio.wav [NAME=audio.wav ...] [--t0 S] [--t1 S] [--tune-ref C]
       [--offset NAME=S ...]

Per reference note k (score onset t_k = reference pitch change, next onset t_k1):
  arr_ms    pitch arrival: first time from t_k-0.30 at which f0 stays within +-45 c of the note for 25 ms, minus t_k
  full_ms   time from t_k until the level first reaches (plateau - 3 dB) after the arrival (plateau = p85 of the level
            between arrival and t_k1); this is the 'when is the note really there' number
  rise_ms   full_ms - arr_ms (how long the note swells after its pitch is there)
  dip_db    lowest level in [t_k-0.10, arrival+0.08] minus plateau (transition hole)
  early_db  mean level in the first 150 ms after the arrival minus plateau (how weak the start of the note is)
  hf_jump   2-8 kHz band: max in [arrival-0.03, arrival+0.06] minus median of the 120 ms before (bow/articulation noise)
  ghost     median YIN aperiodicity in [arrival, arrival+0.12] (two pitches at once raise it)
  plat_db   plateau level (for evenness)
Renders are in project time = reference time (60 BPM projects, REF at 0).
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--tune-ref', type=float, default=13.0, help='reference tuning offset in cents (Pachelbel ~ +13 c)')
ap.add_argument('--offset', action='append', default=[], help='NAME=seconds added to the audio time (render latency tests)')
ap.add_argument('--fmin', type=float, default=180)
a = ap.parse_args()

rn = json.load(open(a.feat))['notes']
sel = [k for k, n in enumerate(rn) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)]
offs = dict((s.split('=')[0], float(s.split('=')[1])) for s in a.offset)
HOP = 0.005


def analyse(path, tune):
    T0 = max(0.0, rn[sel[0]]['t'] - 1.0)
    T1 = rn[sel[-1]]['t'] + rn[sel[-1]]['dur'] + 0.8
    x, sr = load(path, T0, T1)
    t, db = rms_db(x, sr, hop_s=HOP, win_s=0.03); t = t + T0
    db = uniform_filter1d(db, 3, mode='nearest')
    tf, f0, aper = yin(x, sr, fmin=a.fmin, fmax=2500, hop_s=HOP); tf = tf + T0
    cents = 100 * hz_to_midi(np.where(np.isfinite(f0), f0, 1.0)) - tune
    sos = signal.butter(4, [2000, 8000], btype='band', fs=sr, output='sos')
    tb, hdb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.02); tb = tb + T0
    res = []
    for k in sel:
        n = rn[k]
        tk = n['t']
        tk1 = rn[k + 1]['t'] if k + 1 < len(rn) else tk + n['dur']
        tk1 = min(tk1, tk + n['dur'] + 0.1)
        target = 100 * n['pitch']
        ok = np.isfinite(f0) & (np.abs(cents - target) < 45)
        w = (tf >= tk - 0.30) & (tf <= min(tk1, tk + 0.6))
        idx = np.where(w)[0]
        arr = None
        need = int(0.025 / HOP)
        for j in idx:
            if j + need < len(ok) and ok[j:j + need].all():
                arr = tf[j]; break
        o = {'i': k, 'pitch': n['pitch'], 't': round(tk, 3), 'ioi': round(tk1 - tk, 3)}
        if arr is None:
            o.update({'arr_ms': None}); res.append(o); continue
        wp = (t >= arr) & (t <= tk1)
        if wp.sum() < 5:
            wp = (t >= arr) & (t <= arr + 0.15)
        plat = float(np.percentile(db[wp], 85))
        jf = np.where((t >= arr) & (t <= tk1 + 0.05) & (db >= plat - 3))[0]
        full = t[jf[0]] if len(jf) else None
        wd = (t >= tk - 0.10) & (t <= arr + 0.08)
        dip = float(db[wd].min() - plat) if wd.any() else None
        we = (t >= arr) & (t <= arr + 0.15)
        early = float(db[we].mean() - plat)
        wh = (tb >= arr - 0.03) & (tb <= arr + 0.06); wb = (tb >= arr - 0.15) & (tb < arr - 0.03)
        hj = float(hdb[wh].max() - np.median(hdb[wb])) if wh.any() and wb.any() else None
        wg = (tf >= arr) & (tf <= arr + 0.12)
        gh = float(np.median(aper[wg])) if wg.any() else None
        o.update({'arr_ms': round(1000 * (arr - tk)), 'full_ms': None if full is None else round(1000 * (full - tk)),
                  'rise_ms': None if full is None else round(1000 * (full - arr)), 'dip_db': None if dip is None else round(dip, 1),
                  'early_db': round(early, 1), 'hf_jump': None if hj is None else round(hj, 1),
                  'ghost': None if gh is None else round(gh, 3), 'plat_db': round(plat, 1)})
        res.append(o)
    return res


out = {}
for it in a.items:
    name, path = it.split('=', 1)
    tune = a.tune_ref if name.upper().startswith('REF') else 0.0
    out[name] = analyse(path, tune)

json.dump({'sel': sel, 'res': out}, open(a.out, 'w'), indent=0)
names = list(out)
keys = ['arr_ms', 'full_ms', 'rise_ms', 'dip_db', 'early_db', 'hf_jump', 'ghost']


def med(name, key, ks=None):
    v = [o.get(key) for o in out[name] if (ks is None or o['i'] in ks) and o.get(key) is not None]
    return (round(float(np.median(v)), 3 if key == 'ghost' else 1), len(v)) if v else (None, 0)


print('median per render:', ', '.join(keys))
for nm in names:
    print(f'{nm:>14}', ' '.join(f'{k}={med(nm, k)[0]}' for k in keys))
# evenness: std of plateau (note-to-note), after removing a 5-note moving median
for nm in names:
    p = np.array([o.get('plat_db', np.nan) if o.get('plat_db') is not None else np.nan for o in out[nm]], float)
    ok = np.isfinite(p)
    if ok.sum() > 6:
        pm = p.copy(); pm[ok] = p[ok] - np.convolve(np.pad(p[ok], 2, mode='edge'), np.ones(5) / 5, mode='valid')
        print(f'{nm:>14} plateau note-to-note jitter (dB, sd after 5-note trend): {np.nanstd(pm[ok]):.2f}  |d| med {np.nanmedian(np.abs(np.diff(p[ok]))):.2f}')
