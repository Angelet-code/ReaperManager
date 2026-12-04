"""Measure a join_lab.py render (JOIN A + JOIN B summed). sso_v6.md section 2.

usage: join_lab_measure.py join_lab.json AUDIO.wav OUT.json
Partial energies as micro_compare.py (partials 1..10 of the expected note, +-40 c, 46 ms STFT, hop 5 ms).
Block J, per join (T2 = sounding time of note 2):
  hole_db   lowest (old + new partials) in [T2 - 0.12, T2 + 0.15] minus the lower body median (micro_compare)
  arr_ms    pitch arrival re T2 (YIN f0 within +-45 c of the new note for 25 ms)
  cross_ms  new-note partials louder than the old note's (re T2)
  t3_ms     new note within 3 dB of its body (re T2); rise15_ms -15 -> -3 dB of its body
  slide_ms  voiced f0 between the two notes (> 50 c from both) in [T2 - 0.15, T2 + 0.25]: audible glide
  hf_db     2-8 kHz burst in [arr - 30, arr + 60 ms] minus the 2-8 kHz median of note 2's body (bow consonant)
  both_ms   time both notes are within 10 dB of their bodies (audible overlap)
  jump_db   largest 50 ms level change inside note 2's body; step_db body b - body a
Block V: vib_c over [T1 + 0.10, T1 + 0.60] (a Pachelbel-length note) and over the whole note, body level.
Block C: per note vib_c, arr_ms re sounding time, hole_db.
"""
import sys, os, json
import numpy as np
from scipy import signal
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, yin, band_db

S = json.load(open(sys.argv[1]))
x, sr = load(sys.argv[2])
HOP = 0.005
tf, f0, aper = yin(x, sr, fmin=180, fmax=2500, hop_s=HOP)
th, dbh = band_db(x, sr, 2000, 8000, hop_s=HOP, win_s=0.02)


def stft(x0, t0):
    nper = int(0.046 * sr)
    f, t, Z = signal.stft(x0, sr, nperseg=nper, noverlap=nper - int(HOP * sr), nfft=8192, boundary=None, padded=False)
    return f, t + nper / 2 / sr + t0, np.abs(Z) ** 2


def pmask(f, p, width=40):
    fr = 440.0 * 2 ** ((p - 69) / 12)
    m = np.zeros(len(f), bool)
    for h in range(1, 11):
        fh = h * fr
        if fh > sr / 2 - 500:
            break
        m |= (f >= fh * 2 ** (-width / 1200)) & (f <= fh * 2 ** (width / 1200))
    return m, fr


def pitch_dev(f, P, fr):
    devs, ws = [], []
    for h in range(1, 5):
        fh = h * fr
        m = (f >= fh * 2 ** (-60 / 1200)) & (f <= fh * 2 ** (60 / 1200))
        if m.sum() < 3:
            continue
        idx = np.where(m)[0]; sub = P[idx]; j = sub.argmax(0); jj = np.clip(j, 1, len(idx) - 2)
        a0, a1, a2 = [np.log(sub[np.clip(jj + d, 0, len(idx) - 1), np.arange(sub.shape[1])] + 1e-20) for d in (-1, 0, 1)]
        den = a0 - 2 * a1 + a2
        off = np.where(np.abs(den) > 1e-9, 0.5 * (a0 - a2) / den, 0.0)
        frq = f[idx[jj]] + np.clip(off, -1, 1) * (f[1] - f[0])
        devs.append(1200 * np.log2(frq / fh)); ws.append(sub.max(0))
    if not devs:
        return None
    D = np.array(devs); W = np.array(ws)
    return (D * W).sum(0) / (W.sum(0) + 1e-20)


def vib(f, t, P, fr, a, b):
    w = (t >= a) & (t <= b)
    if w.sum() < 30:
        return None
    d = pitch_dev(f, P[:, w], fr)
    d = d - np.median(d)
    W = int(round(0.2 / HOP)); hp = [0.5 * (np.percentile(d[s:s + W], 95) - np.percentile(d[s:s + W], 5)) for s in range(0, len(d) - W + 1, W // 2)]
    return round(float(np.median(hp)), 1) if hp else None


def seg_spec(a, b):
    i0, i1 = int(max(0, a) * sr), int(b * sr)
    return stft(x[i0:i1], i0 / sr)


def arrival(p, T, lim):
    cents = 1200 * np.log2(np.maximum(f0, 1) / (440.0 * 2 ** ((p - 69) / 12)))
    ok = (np.abs(cents) <= 45) & (tf >= T - 0.15) & (tf <= lim)
    run = 0
    for j in np.where((tf >= T - 0.15) & (tf <= lim))[0]:
        run = run + 1 if ok[j] else 0
        if run * HOP >= 0.025:
            return round(1000 * (tf[j - run + 1] - T))
    return None


def first_over(t, E, a, thr):
    j = np.where((t >= a) & (E >= thr))[0]
    return float(t[j[0]]) if len(j) else None


res = []
for si, s in enumerate(S['segments']):
    o = {k: s[k] for k in ('block', 'pair', 'var', 'pitch', 'cc21', 'cc1') if k in s}
    if s['block'] == 'J':
        T1, T2, end, pa, pb = s['T1'], s['T2'], s['end'], s['a'], s['b']
        f, t, P = seg_spec(T1 - 0.3, end + 0.4)
        ma, _ = pmask(f, pa); mb, frb = pmask(f, pb)
        Ea = 10 * np.log10(P[ma & ~mb].sum(0) + 1e-12); Eb = 10 * np.log10(P[mb & ~ma].sum(0) + 1e-12)
        Eab = 10 * np.log10(P[ma | mb].sum(0) + 1e-12)
        Ea_f = 10 * np.log10(P[ma].sum(0) + 1e-12); Eb_f = 10 * np.log10(P[mb].sum(0) + 1e-12)
        ba = float(np.median(Ea_f[(t >= T1 + 0.10) & (t <= T2 - 0.12)])); bb = float(np.median(Eb_f[(t >= T2 + 0.10) & (t <= end - 0.03)]))
        wj = (t >= T2 - 0.12) & (t <= T2 + 0.15)
        o['hole_db'] = round(float(Eab[wj].min() - min(ba, bb)), 1)
        o['step_db'] = round(bb - ba, 1)
        o['arr_ms'] = arrival(pb, T2, end)
        bA = float(np.median(Ea[(t >= T1 + 0.10) & (t <= T2 - 0.12)])); bB = float(np.median(Eb[(t >= T2 + 0.10) & (t <= end - 0.03)]))
        cr = np.where((t >= T2 - 0.15) & (t <= end) & (Eb - bB > Ea - bA))[0]
        o['cross_ms'] = round(1000 * (t[cr[0]] - T2)) if len(cr) else None
        t3 = first_over(t, Eb_f, T2 - 0.15, bb - 3)
        o['t3_ms'] = None if t3 is None else round(1000 * (t3 - T2))
        if t3 is not None:
            u = np.where((t >= T2 - 0.15) & (t <= t3) & (Eb_f <= bb - 15))[0]
            o['rise15_ms'] = round(1000 * (t3 - (t[u[-1]] if len(u) else T2 - 0.15)))
        both = (Ea - bA > -10) & (Eb - bB > -10) & (t >= T2 - 0.2) & (t <= T2 + 0.3)
        o['both_ms'] = round(1000 * both.sum() * HOP)
        ca = 1200 * np.log2(np.maximum(f0, 1) / (440.0 * 2 ** ((pa - 69) / 12)))
        cb = 1200 * np.log2(np.maximum(f0, 1) / frb)
        lo, hi = min(0, cb.min() if False else 0), 0
        between = (np.abs(ca) > 50) & (np.abs(cb) > 50) & (aper < 0.3) & (f0 > 0)
        if pb > pa:
            between &= (ca > 0) & (cb < 0)
        else:
            between &= (ca < 0) & (cb > 0)
        ws = (tf >= T2 - 0.15) & (tf <= T2 + 0.25)
        o['slide_ms'] = round(1000 * (between & ws).sum() * HOP)
        if o['arr_ms'] is not None:
            ar = T2 + o['arr_ms'] / 1000
            hb = float(np.median(dbh[(th >= T2 + 0.15) & (th <= end - 0.03)]))
            o['hf_db'] = round(float(dbh[(th >= ar - 0.03) & (th <= ar + 0.06)].max() - hb), 1)
        eb = Eb_f[(t >= T2 + 0.10) & (t <= end - 0.03)]; L = int(round(0.05 / HOP))
        o['jump_db'] = round(float(np.max(np.abs(eb[L:] - eb[:-L]))), 1) if len(eb) > L else None
    elif s['block'] == 'V':
        T1, end, p = s['T1'], s['end'], s['pitch']
        f, t, P = seg_spec(T1 - 0.2, end + 0.2)
        m, fr = pmask(f, p)
        E = 10 * np.log10(P[m].sum(0) + 1e-12)
        o['vib_06'] = vib(f, t, P, fr, T1 + 0.10, T1 + 0.60)
        o['vib_all'] = vib(f, t, P, fr, T1 + 0.10, end - 0.03)
        o['vib_late'] = vib(f, t, P, fr, T1 + 0.60, end - 0.03)
        o['body_db'] = round(float(np.median(E[(t >= T1 + 0.10) & (t <= end - 0.03)])), 1)
    else:
        snd = s['sound']; ps = [n[0] for n in s['notes']]
        f, t, P = seg_spec(s['T1'] - 0.3, s['end'] + 0.3)
        rows = []
        for k, (p, ts) in enumerate(zip(ps, snd)):
            nx = snd[k + 1] if k + 1 < len(snd) else s['end']
            m, fr = pmask(f, p)
            r = {'pitch': p, 'vib_c': vib(f, t, P, fr, ts + 0.10, nx - 0.03), 'arr_ms': arrival(p, ts, nx), 'ref_vib': s['ref_vib'][k]}
            if k:
                mp, _ = pmask(f, ps[k - 1])
                Ej = 10 * np.log10(P[m | mp].sum(0) + 1e-12); Ep = 10 * np.log10(P[mp].sum(0) + 1e-12); En = 10 * np.log10(P[m].sum(0) + 1e-12)
                lo = min(float(np.median(Ep[(t >= snd[k - 1] + 0.10) & (t <= ts - 0.12)])), float(np.median(En[(t >= ts + 0.10) & (t <= nx - 0.03)])))
                r['hole_db'] = round(float(Ej[(t >= ts - 0.12) & (t <= ts + 0.15)].min() - lo), 1)
            rows.append(r)
        o['notes'] = rows
    res.append(o)
json.dump(res, open(sys.argv[3], 'w'), indent=0)

# summaries
J = [r for r in res if r['block'] == 'J']
keys = ('hole_db', 'arr_ms', 'cross_ms', 't3_ms', 'rise15_ms', 'slide_ms', 'hf_db', 'both_ms', 'jump_db', 'step_db')
print('J per pair/variant: ' + ' '.join(f'{k[:-3] if k.endswith(("_db", "_ms")) else k:>7}' for k in keys))
for r in J:
    print(f"{r['pair']:>7} {r['var']:>4} " + ' '.join(f"{'-' if r.get(k) is None else r[k]:>7}" for k in keys))
print('J medians per variant:')
for v in ('GAP', 'L60', 'L100', 'TW', 'TWF'):
    rr = [r for r in J if r['var'] == v]
    med = {k: (round(float(np.median([r[k] for r in rr if r.get(k) is not None])), 1) if any(r.get(k) is not None for r in rr) else None) for k in keys}
    print(f'  {v:>4}', json.dumps(med))
print('V: pitch cc21 cc1 vib_06 vib_all vib_late body')
for r in res:
    if r['block'] == 'V':
        print(f"  {r['pitch']} {r['cc21']:>3} {r['cc1']:>3} {r['vib_06']} {r['vib_all']} {r['vib_late']} {r['body_db']}")
for r in res:
    if r['block'] == 'C':
        print('C', r['var'], [(n['pitch'], n['ref_vib'], n['vib_c'], n['arr_ms'], n.get('hole_db')) for n in r['notes']])
