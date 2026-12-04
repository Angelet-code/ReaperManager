"""Micro view of a solo line, note by note, against the reference: level jumps inside notes, holes at the joins,
note-to-note level steps and vibrato depth (user, 25 nov 2026: "saltos de microdinamica que parecen bug", "le falta
aire" at the joins, vibrato too wide or missing).

usage: micro_compare.py NOTES.json OUT.json REF=ref.wav NAME=render.wav [...] [--tune-ref 13] [--t0 S] [--t1 S]
NOTES.json: {"notes": [{"t","dur","pitch"}]} in project time (= reference time). Every item is measured on the
partials of the expected note (1..10, +-40 c, 46 ms STFT, hop 5 ms), so the reference mix counts its accompaniment
less. Per note k (onset t_k, next onset t_k1):
  body     = [t_k + 0.10, t_k1 - 0.03] (the note after its attack, before the next join)
  jump_db  = largest level change over 50 ms inside the body (dB); a bow change or vibrato pulse in the reference
             gives 2-5 dB, a sample crossfade or a CC step can give more
  swing_db = p95 - p5 of the level inside the body
  hole_db  = lowest level of (old + new note partials) in [t_k - 0.12, t_k + 0.15] minus the lower of the two
             notes' body medians (negative = a hole at the join; the reference's legato joins are the target)
  step_db  = body median of k minus body median of k-1 (compare with the reference after removing the median offset)
  vib_c    = median half peak-to-peak pitch deviation (cents) over 0.2 s windows of the body, from the partials'
             interpolated peak frequency (vibrato depth); vib_rate_hz = median zero-crossing rate / 2
Prints a per-note table (REF vs each render) and a summary per range (--split S, default 23.4 = bar 7).
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('notes'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--tune-ref', type=float, default=13.0)
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--split', type=float, default=23.4)
ap.add_argument('--quiet', action='store_true')
a = ap.parse_args()

NOTES = json.load(open(a.notes))['notes']
sel = [k for k, n in enumerate(NOTES) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)]
HOP = 0.005
NM = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def stft(x, sr):
    nper = int(0.046 * sr)
    f, t, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
    return f, t + nper / 2 / sr, np.abs(Z) ** 2


def partial_mask(f, sr, pitch_c, width=40):
    f0 = 440.0 * 2 ** ((pitch_c / 100.0 - 69) / 12)
    m = np.zeros(len(f), bool)
    for h in range(1, 11):
        fh = h * f0
        if fh > sr / 2 - 500:
            break
        m |= (f >= fh * 2 ** (-width / 1200)) & (f <= fh * 2 ** (width / 1200))
    return m, f0


def pitch_dev(f, P, f0):
    """cents deviation from f0 per frame: power-weighted mean of the interpolated peaks of partials 1..4"""
    devs, ws = [], []
    for h in range(1, 5):
        fh = h * f0
        m = (f >= fh * 2 ** (-60 / 1200)) & (f <= fh * 2 ** (60 / 1200))
        if m.sum() < 3:
            continue
        idx = np.where(m)[0]
        sub = P[idx]
        j = sub.argmax(0)
        jj = np.clip(j, 1, len(idx) - 2)
        a0, a1, a2 = [np.log(sub[np.clip(jj + d, 0, len(idx) - 1), np.arange(sub.shape[1])] + 1e-20) for d in (-1, 0, 1)]
        den = a0 - 2 * a1 + a2
        off = np.where(np.abs(den) > 1e-9, 0.5 * (a0 - a2) / den, 0.0)
        fr = f[idx[jj]] + np.clip(off, -1, 1) * (f[1] - f[0])
        devs.append(1200 * np.log2(fr / fh)); ws.append(sub.max(0))
    if not devs:
        return None
    D = np.array(devs); W = np.array(ws)
    return (D * W).sum(0) / (W.sum(0) + 1e-20)


def analyse(path, tune):
    res = []
    for k in sel:
        n = NOTES[k]
        tk = n['t']
        tk1 = NOTES[k + 1]['t'] if k + 1 < len(NOTES) else tk + n['dur']
        T0 = max(0.0, tk - 0.4)
        x, sr = load(path, T0, tk1 + 0.1)
        f, t, P = stft(x, sr)
        t = t + T0
        m, f0 = partial_mask(f, sr, 100 * n['pitch'] + tune)
        E = 10 * np.log10(P[m].sum(0) + 1e-12)
        o = {'i': k, 'pitch': n['pitch'], 't': round(tk, 3)}
        wb = (t >= tk + 0.10) & (t <= tk1 - 0.03)
        if wb.sum() >= 6:
            eb = E[wb]
            L = int(round(0.05 / HOP))
            if len(eb) > L:
                o['jump_db'] = round(float(np.max(np.abs(eb[L:] - eb[:-L]))), 1)
            o['swing_db'] = round(float(np.percentile(eb, 95) - np.percentile(eb, 5)), 1)
            o['body_db'] = round(float(np.median(eb)), 2)
            d = pitch_dev(f, P[:, wb], f0)
            if d is not None:
                d = d - np.median(d)
                W = int(round(0.2 / HOP)); hp = []
                for s in range(0, len(d) - W + 1, W // 2):
                    seg = d[s:s + W]
                    hp.append(0.5 * (np.percentile(seg, 95) - np.percentile(seg, 5)))
                if hp:
                    o['vib_c'] = round(float(np.median(hp)), 1)
                zc = np.sum(np.diff(np.sign(d - np.mean(d))) != 0)
                dur = len(d) * HOP
                o['vib_rate_hz'] = round(float(zc / 2 / dur), 1) if dur > 0.25 else None
        if k > 0 and k - 1 in sel or (k > 0 and a.t0 is not None):
            p = NOTES[k - 1]
            mp, _ = partial_mask(f, sr, 100 * p['pitch'] + tune)
            Ej = 10 * np.log10(P[mp | m].sum(0) + 1e-12)
            Ep = 10 * np.log10(P[mp].sum(0) + 1e-12)
            wj = (t >= tk - 0.12) & (t <= tk + 0.15)
            wpb = (t >= max(p['t'] + 0.10, tk - 0.45)) & (t <= tk - 0.12)
            if wj.any() and wpb.sum() >= 3 and 'body_db' in o:
                lo = min(float(np.median(Ep[wpb])), o['body_db'])
                o['hole_db'] = round(float(Ej[wj].min() - lo), 1)
        res.append(o)
    for j in range(1, len(res)):
        if 'body_db' in res[j] and 'body_db' in res[j - 1] and res[j]['i'] == res[j - 1]['i'] + 1:
            res[j]['step_db'] = round(res[j]['body_db'] - res[j - 1]['body_db'], 1)
    return res


out = {}
for it in a.items:
    name, path = it.split('=', 1)
    out[name] = analyse(path, a.tune_ref if name.upper().startswith('REF') else 0.0)
names = list(out)
ref = out.get('REF')
by = {nm: {o['i']: o for o in out[nm]} for nm in names}

# step error vs REF (after removing each render's median step offset, which is ~0 anyway)
summary = {}
for nm in names:
    rows = by[nm]
    for rng, cond in (('before', lambda n: n['t'] < a.split), ('after', lambda n: n['t'] >= a.split)):
        ks = [k for k in sel if cond(NOTES[k])]
        def col(key):
            return [rows[k][key] for k in ks if k in rows and rows[k].get(key) is not None]
        s = {}
        for key in ('jump_db', 'swing_db', 'hole_db', 'vib_c'):
            v = col(key)
            if v:
                s[key] = [round(float(np.median(v)), 1), round(float(np.percentile(v, 90 if key != 'hole_db' else 10)), 1)]
        if ref is not None and nm != 'REF':
            e = [rows[k]['step_db'] - by['REF'][k]['step_db'] for k in ks
                 if k in rows and k in by['REF'] and rows[k].get('step_db') is not None and by['REF'][k].get('step_db') is not None]
            if e:
                e = np.array(e)
                s['step_err_rms'] = round(float(np.sqrt(np.mean((e - np.median(e)) ** 2))), 1)
                s['step_err_max'] = round(float(np.max(np.abs(e - np.median(e)))), 1)
        summary[f'{nm}:{rng}'] = s
json.dump({'notes': a.notes, 'sel': sel, 'res': out, 'summary': summary}, open(a.out, 'w'), indent=0)

if not a.quiet:
    hdr = f"{'k':>3} {'note':4} {'t':>6} | " + ' | '.join(f'{nm[:8]:>8} jump hole  step  vib' for nm in names)
    print(hdr)
    for k in sel:
        n = NOTES[k]
        cells = []
        for nm in names:
            o = by[nm].get(k, {})
            f = lambda key, w=5: ('-' if o.get(key) is None else f"{o[key]:.1f}").rjust(w)
            cells.append(f"{'':8} {f('jump_db')}{f('hole_db', 6)}{f('step_db', 6)}{f('vib_c')}")
        print(f"{k:3d} {NM[n['pitch'] % 12] + str(n['pitch'] // 12 - 1):4} {n['t']:6.2f} | " + ' | '.join(cells))
print('summary (median / p90; hole: median / p10):')
for key, s in summary.items():
    print(f'  {key:>14}', json.dumps(s))
