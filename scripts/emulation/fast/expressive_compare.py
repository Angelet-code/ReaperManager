"""What a real violin does inside each note that a render may not (user, 25 nov 2026: "ahí falta algo que no estás
teniendo en cuenta"). Per note, on the note's own partials (46 ms STFT, hop 5 ms):
  shape_r     correlation of the 10-segment level contour with the reference's (bow envelope: swell, taper)
  shape_db    level range inside the note body (max - min of the 10-segment contour)
  peak_pos    where the contour peaks (0..1)
  intonation  median pitch of the body in cents from equal temperament (REF: minus --tune-ref)
  drift_c     pitch change from the first to the last third of the body (cents)
  vib_c       vibrato half-depth (median over 0.2 s windows), vib_cv = its variation inside the note (std/mean)
  vib_hz      vibrato rate; rate_cv = variation of the cycle length inside the note
  vib_on_s    time from the note start until the vibrato reaches half its median depth
  tilt        level of partials 4-10 minus partials 1-3 (dB): brightness
  noise_db    energy between the partials (2-8 kHz, outside +-60 c of every partial) minus the partials' energy there:
              bow noise / air
usage: expressive_compare.py NOTES.json OUT.json REF=ref.wav NAME=render.wav ... [--t0 S --t1 S] [--tune-ref 13]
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
a = ap.parse_args()
NOTES = json.load(open(a.notes))['notes']
sel = [k for k, n in enumerate(NOTES) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)]
HOP = 0.005
NM = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def analyse(path, tune):
    res = []
    for k in sel:
        n = NOTES[k]; tk = n['t']
        tk1 = NOTES[k + 1]['t'] if k + 1 < len(NOTES) else tk + n['dur']
        x, sr = load(path, max(0.0, tk - 0.1), tk1 + 0.05)
        nper = int(0.046 * sr)
        f, t, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
        t = t + nper / 2 / sr + max(0.0, tk - 0.1)
        P = np.abs(Z) ** 2
        f0 = 440.0 * 2 ** ((n['pitch'] - 69) / 12) * 2 ** (tune / 1200)
        def band(h, c):
            return (f >= h * f0 * 2 ** (-c / 1200)) & (f <= h * f0 * 2 ** (c / 1200))
        H = [band(h, 40) for h in range(1, 11) if h * f0 < sr / 2 - 500]
        allp = np.zeros(len(f), bool)
        for m in H:
            allp |= m
        E = 10 * np.log10(P[allp].sum(0) + 1e-12)
        o = {'i': k, 'pitch': n['pitch'], 't': round(tk, 3)}
        wn = (t >= tk) & (t <= tk1)
        if wn.sum() < 20:
            res.append(o); continue
        seg = np.array_split(np.where(wn)[0], 10)
        cont = np.array([10 * np.log10(np.mean(10 ** (E[s] / 10)) + 1e-12) for s in seg])
        o['contour'] = [round(float(c - cont.max()), 1) for c in cont]
        body = cont[1:]
        o['shape_db'] = round(float(body.max() - body.min()), 1)
        o['peak_pos'] = round(float(np.argmax(cont) / 9), 2)
        wb = (t >= tk + 0.12) & (t <= tk1 - 0.04)
        if wb.sum() < 20:
            res.append(o); continue
        # pitch from partials 1..4 (power-weighted interpolated peaks), cents vs ET (tune removed)
        devs, ws = [], []
        for h in range(1, 5):
            m = (f >= h * f0 * 2 ** (-80 / 1200)) & (f <= h * f0 * 2 ** (80 / 1200))
            idx = np.where(m)[0]
            if len(idx) < 3:
                continue
            sub = P[idx][:, wb]
            j = np.clip(sub.argmax(0), 1, len(idx) - 2)
            cols = np.arange(sub.shape[1])
            a0, a1, a2 = (np.log(sub[j + d, cols] + 1e-20) for d in (-1, 0, 1))
            den = a0 - 2 * a1 + a2
            off = np.where(np.abs(den) > 1e-9, 0.5 * (a0 - a2) / den, 0.0)
            fr = f[idx[j]] + np.clip(off, -1, 1) * (f[1] - f[0])
            devs.append(1200 * np.log2(fr / (h * f0))); ws.append(sub.max(0))
        D = (np.array(devs) * np.array(ws)).sum(0) / (np.array(ws).sum(0) + 1e-20)
        tb = t[wb]
        o['intonation'] = round(float(np.median(D)), 1)
        th = len(D) // 3
        o['drift_c'] = round(float(np.median(D[-th:]) - np.median(D[:th])), 1) if th >= 5 else None
        d = D - np.convolve(D, np.ones(41) / 41, mode='same')  # remove slow drift (0.2 s) -> vibrato
        W = int(0.2 / HOP); hp = []; hpt = []
        for s in range(0, len(d) - W + 1, W // 4):
            q = d[s:s + W]; hp.append(0.5 * (np.percentile(q, 95) - np.percentile(q, 5))); hpt.append(tb[s + W // 2])
        if hp:
            hp = np.array(hp)
            o['vib_c'] = round(float(np.median(hp)), 1)
            o['vib_cv'] = round(float(np.std(hp) / (np.mean(hp) + 1e-9)), 2)
            above = np.where(hp >= 0.5 * np.median(hp))[0]
            o['vib_on_s'] = round(float(hpt[above[0]] - tk), 2) if len(above) else None
        zc = np.where(np.diff(np.sign(d)) > 0)[0]
        if len(zc) >= 3:
            per = np.diff(tb[zc])
            per = per[(per > 0.1) & (per < 0.35)]
            if len(per) >= 2:
                o['vib_hz'] = round(float(1 / np.median(per)), 2)
                o['rate_cv'] = round(float(np.std(per) / np.mean(per)), 2)
        Pb = P[:, wb]
        lo = np.array([Pb[m].sum() for m in H[:3]]).sum(); hi = np.array([Pb[m].sum() for m in H[3:]]).sum()
        o['tilt'] = round(float(10 * np.log10(hi / lo + 1e-12)), 1)
        wide = np.zeros(len(f), bool)
        for h in range(1, 60):
            if h * f0 > sr / 2:
                break
            wide |= band(h, 60)
        hf = (f >= 2000) & (f <= 8000)
        nz = Pb[hf & ~wide].sum(); pt = Pb[hf & wide].sum()
        o['noise_db'] = round(float(10 * np.log10(nz / (pt + 1e-20) + 1e-12)), 1)
        res.append(o)
    return res


out = {}
for it in a.items:
    nm, p = it.split('=', 1)
    out[nm] = analyse(p, a.tune_ref if nm.upper().startswith('REF') else 0.0)
json.dump({'sel': sel, 'res': out}, open(a.out, 'w'), indent=0)
ref = {o['i']: o for o in out.get('REF', [])}
keys = ['shape_db', 'peak_pos', 'intonation', 'drift_c', 'vib_c', 'vib_cv', 'vib_hz', 'rate_cv', 'vib_on_s', 'tilt', 'noise_db']
print('median per item (REF first); shape_r = median correlation of note contours with the REF')
print(f"{'':10}" + ''.join(f'{k:>10}' for k in ['shape_r'] + keys))
for nm, rs in out.items():
    row = []
    rr = []
    for o in rs:
        if nm != 'REF' and o['i'] in ref and 'contour' in o and 'contour' in ref[o['i']]:
            rr.append(np.corrcoef(o['contour'], ref[o['i']]['contour'])[0, 1])
    row.append(f'{np.median(rr):10.2f}' if rr else f"{'-':>10}")
    for k in keys:
        v = [o[k] for o in rs if o.get(k) is not None]
        row.append(f'{np.median(v):10.2f}' if v else f"{'-':>10}")
    print(f'{nm:10}' + ''.join(row))
print('\nintonation per note (cents from ET):')
print('  ' + ' '.join(f"{NM[NOTES[k]['pitch'] % 12]}{NOTES[k]['pitch'] // 12 - 1}" .rjust(6) for k in sel))
for nm, rs in out.items():
    d = {o['i']: o for o in rs}
    print(f'{nm[:8]:8}' + ' '.join(('-' if d.get(k, {}).get('intonation') is None else f"{d[k]['intonation']:.0f}").rjust(6) for k in sel))
