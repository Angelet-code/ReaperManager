"""Measure a render of sso_lab.py micro-tests.

usage: sso_lab_measure.py SCHEDULE.json STEM.wav OUT.json [--fmin 150]
Prints a compact report per test kind and writes all numbers to OUT.json.
Brightness = power above 4.5*f0 minus power in 0.5..2.5*f0 (dB, pitch-normalised; same as render_notes.py).
Vibrato extent = sqrt(2) * RMS of the f0 deviation (cents) from a 0.35 s moving trend (same as calib_measure.py).
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('stem'); ap.add_argument('out')
ap.add_argument('--fmin', type=float, default=150)
ap.add_argument('--only', default=None, help='comma list of kinds to report')
a = ap.parse_args()
S = json.load(open(a.schedule))
x, sr = load(a.stem, sr_out=44100)
HOP = 0.005
t, db = rms_db(x, sr, hop_s=HOP, win_s=0.03)
tf, f0, aper = yin(x, sr, fmin=a.fmin, fmax=2500, hop_s=HOP)
n = min(len(t), len(tf)); t, db, f0, aper = t[:n], db[:n], f0[:n], aper[:n]
m = hz_to_midi(np.where(np.isfinite(f0), f0, np.nan))
nper = 2048; shop = int(sr * 0.01)
fq, ts, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - shop, boundary=None, padded=False)
PW = np.abs(Z) ** 2 + 1e-14
sos = signal.butter(4, [2000, 6000], btype='band', fs=sr, output='sos')
tb, bdb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.02)


def W(a0, a1, tt=None):
    tt = t if tt is None else tt
    return (tt >= a0) & (tt < a1)


def lvl(a0, a1):
    w = W(a0, a1)
    return float(np.median(db[w])) if w.any() else float('nan')


def bright(a0, a1, pitch):
    fr = midi_to_hz(pitch); w = W(a0, a1, ts)
    if not w.any():
        return float('nan')
    P = PW[:, w]; lo = (fq > 0.5 * fr) & (fq < 2.5 * fr); hi = fq > 4.5 * fr
    return float(np.median(10 * np.log10(P[hi].sum(0) / P[lo].sum(0))))


def bright_series(a0, a1, pitch):
    fr = midi_to_hz(pitch); w = W(a0, a1, ts)
    P = PW[:, w]; lo = (fq > 0.5 * fr) & (fq < 2.5 * fr); hi = fq > 4.5 * fr
    return ts[w], 10 * np.log10(P[hi].sum(0) / P[lo].sum(0))


def vib(a0, a1):
    c = 100 * m[W(a0, a1)]
    c = c[np.isfinite(c)]
    if len(c) < 40:
        return None
    tr = uniform_filter1d(c, int(0.35 / HOP) | 1, mode='nearest')
    return round(float(np.sqrt(2) * np.sqrt(((c - tr) ** 2).mean())), 1)


def hfam(a0, a1):
    w = W(a0, a1, tb)
    if w.sum() < 40:
        return None
    bb = bdb[w]; tr = uniform_filter1d(bb, int(0.3 / HOP), mode='nearest')
    return round(float(np.std(bb - tr)), 2)


def apm(a0, a1):
    w = W(a0, a1)
    return round(float(np.median(aper[w])), 3) if w.any() else None


def cc_at(seg, num, tt):
    pts = sorted([(c[0], c[2]) for c in seg['cc'] if c[1] == num])
    v = None
    for (tc, vv) in pts:
        if tc <= tt:
            v = vv
    return v


res = {}
only = a.only.split(',') if a.only else None
by = {}
for s in S['segments']:
    by.setdefault(s['kind'], []).append(s)

R = lambda v, d=1: None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(v, d)

if 'vib_step' in by and (not only or 'vib_step' in only):
    print('== CC21 threshold (2.5 s notes): CC21 -> vibrato extent c, level dB, brightness dB, aper')
    rows = []
    for s in by['vib_step']:
        p, t0, L, v = s['notes'][0]
        r = {'cc21': s['value'], 'ext': vib(t0 + 0.6, t0 + L - 0.2), 'db': R(lvl(t0 + 0.6, t0 + L - 0.2), 2),
             'bright': R(bright(t0 + 0.6, t0 + L - 0.2, p), 2), 'aper': apm(t0 + 0.6, t0 + L - 0.2), 'hfam': hfam(t0 + 0.6, t0 + L - 0.2),
             'prof': [vib(q, q + 0.4) for q in np.arange(t0, t0 + L - 0.3, 0.25)]}
        rows.append(r)
        print(f"  CC21 {r['cc21']:3d}: ext ±{r['ext']} c  lvl {r['db']}  bright {r['bright']}  aper {r['aper']}  hfam {r['hfam']}  prof {r['prof']}")
    res['vib_step'] = rows

if 'vib_mid' in by and (not only or 'vib_mid' in only):
    for s in by['vib_mid'] + by.get('vib_ramp', []):
        p, t0, L, v = s['notes'][0]
        print(f"== {s['kind']} (note {p} {L}s at {t0:.1f}); 0.25 s windows: rel time, CC21 in force, ext c, lvl dB, bright dB, aper")
        rows = []
        for q in np.arange(t0 + 0.25, t0 + L - 0.2, 0.25):
            r = {'t': round(q - t0, 2), 'cc21': cc_at(s, 21, q + 0.2), 'ext': vib(q, q + 0.4), 'db': R(lvl(q, q + 0.25), 2),
                 'bright': R(bright(q, q + 0.25, p), 2), 'aper': apm(q, q + 0.25)}
            rows.append(r)
            print(f"   +{r['t']:4.2f} cc21 {r['cc21']} ext {r['ext']} lvl {r['db']} br {r['bright']} ap {r['aper']}")
        # fine level around switches: 20 ms steps from -0.3 to +0.6 s
        for sw in s.get('switches', []):
            ta = t0 + sw
            prof = [R(lvl(ta + d, ta + d + 0.02) - lvl(ta - 0.6, ta - 0.1), 1) for d in np.arange(-0.3, 0.6, 0.02)]
            print(f"   switch +{sw}: level rel. to pre, 20 ms steps from -0.30 s: {prof}")
        res.setdefault(s['kind'], []).append(rows)

if 'cc_timing' in by and (not only or 'cc_timing' in only):
    print('== CC at a legato transition (written note-on = 0 ms). Level (dB rel. to [-0.6,-0.2] s), every 40 ms from -0.36 s;'
          ' pitch leave/arrive ms; brightness before/after')
    rows = []
    for s in by['cc_timing']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        pre = lvl(ton - 0.6, ton - 0.2)
        prof = [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.36, 0.6, 0.04)]
        w = W(ton - 0.4, ton + 1.0); tt = t[w] - ton; mm = m[w]
        left = np.where(np.abs(mm - pa) > 0.4)[0]
        t_leave = float(tt[left[0]]) if len(left) else None
        t_arr = None
        for i in np.where(np.abs(mm - pb) < 0.35)[0]:
            if i + 12 < len(mm) and np.all(np.abs(np.nan_to_num(mm[i:i + 12], nan=99) - pb) < 0.4):
                t_arr = float(tt[i]); break
        br = [R(bright(ton + d, ton + d + 0.08, pa if d < 0.15 else pb), 1) for d in np.arange(-0.4, 0.6, 0.08)]
        r = {'var': s['var'], 'leave_ms': None if t_leave is None else round(1000 * t_leave), 'arrive_ms': None if t_arr is None else round(1000 * t_arr),
             'prof40': prof, 'bright80': br, 'post_minus_pre': R(lvl(ton + 0.6, ton + 1.4) - pre, 1)}
        rows.append(r)
        print(f"  {r['var']:22s} leave {r['leave_ms']} arrive {r['arrive_ms']} post-pre {r['post_minus_pre']}\n     lvl {prof}\n     bright(80ms from -0.4) {br}")
    res['cc_timing'] = rows

if 'cc1_ramp' in by and (not only or 'cc1_ramp' in only):
    print('== CC1 ramp 1->127 in 12 s (bands of 6): level dB, brightness dB, vibrato c, aper, hf-AM dB')
    out = []
    for s in by['cc1_ramp']:
        p, t0, L, v = s['notes'][0]
        r0, r1, c0, c1 = s['ramp']
        rows = []
        for lo_ in range(1, 128, 6):
            # times when CC1 is within [lo_, lo_+6)
            ta = t0 + r0 + (lo_ - c0) / (c1 - c0) * (r1 - r0); tb2 = t0 + r0 + (lo_ + 6 - c0) / (c1 - c0) * (r1 - r0)
            ta = max(ta, t0 + 0.3)
            if tb2 <= ta:
                continue
            rows.append({'cc': lo_, 'db': R(lvl(ta, tb2), 2), 'bright': R(bright(ta, tb2, p), 2), 'ext': vib(ta - 0.1, tb2 + 0.1),
                         'aper': apm(ta, tb2), 'hfam': hfam(ta - 0.15, tb2 + 0.15)})
        # finest level: 10 ms frames vs CC, largest 0.1 s level dip (crossfade cancellation)
        print(f"  pitch {p} CC21 {s['vib']}:")
        for r in rows:
            print(f"    CC1 {r['cc']:3d}-{r['cc']+5:3d}: lvl {r['db']:6.1f}  br {r['bright']:6.1f}  vib {r['ext']}  ap {r['aper']}  hfam {r['hfam']}")
        out.append({'pitch': p, 'vib': s['vib'], 'rows': rows})
    res['cc1_ramp'] = out

if 'attack' in by and (not only or 'attack' in only):
    print('== Attack velocity (isolated notes): peak in first 150 ms minus sustain, t -6/-3 dB (ms from note-on), sustain dB, '
          'brightness first 120 ms vs sustain')
    rows = []
    for s in by['attack']:
        p, t0, L, v = s['notes'][0]
        w = W(t0 - 0.05, t0 + 1.0); tt = t[w] - t0; dd = db[w]
        sus = lvl(t0 + 0.8, t0 + L - 0.1)
        pk = float(dd[tt < 0.15].max())
        first = lambda thr: round(1000 * float(tt[np.argmax(dd > sus - thr)])) if (dd > sus - thr).any() else None
        r = {'vel': v, 'dyn': s['dyn'], 'acc_db': R(pk - sus, 1), 't_m6': first(6), 't_m3': first(3), 'sus_db': R(sus, 1),
             'br_att': R(bright(t0, t0 + 0.12, p), 1), 'br_sus': R(bright(t0 + 0.8, t0 + L - 0.1, p), 1),
             'env': [R(lvl(t0 + d, t0 + d + 0.03) - sus, 1) for d in np.arange(-0.03, 0.5, 0.03)]}
        rows.append(r)
        print(f"  CC1 {r['dyn']:3d} vel {r['vel']:3d}: acc {r['acc_db']:+5.1f}  -6@{r['t_m6']} -3@{r['t_m3']}  sus {r['sus_db']}  br att/sus {r['br_att']}/{r['br_sus']}\n       env30ms {r['env']}")
    res['attack'] = rows

if 'legato' in by and (not only or 'legato' in only):
    print('== Legato P->P+2: overlap s, vel -> leave/arrive/glide ms, dip dB, post-pre dB, level prof (40 ms from -0.2 s)')
    rows = []
    for s in by['legato']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        w = W(ton - 0.3, ton + 1.0); tt = t[w] - ton; mm = m[w]
        left = np.where(np.abs(mm - pa) > 0.4)[0]
        t_leave = float(tt[left[0]]) if len(left) else None
        t_arr = None
        for i in np.where(np.abs(mm - pb) < 0.35)[0]:
            if i + 12 < len(mm) and np.all(np.abs(np.nan_to_num(mm[i:i + 12], nan=99) - pb) < 0.4):
                t_arr = float(tt[i]); break
        pre = lvl(ton - 0.5, ton - 0.1)
        dip = float(np.min(db[W(ton - 0.1, ton + 0.45)]) - pre)
        post = lvl(ton + 0.6, ton + 1.3)
        r = {'overlap': s['overlap'], 'vel': vb, 'leave_ms': None if t_leave is None else round(1000 * t_leave),
             'arrive_ms': None if t_arr is None else round(1000 * t_arr), 'dip': R(dip, 1), 'post_pre': R(post - pre, 1),
             'acc': R(float(np.max(db[W(ton, ton + 0.45)])) - post, 1),
             'prof': [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.2, 0.6, 0.04)]}
        r['glide_ms'] = None if (r['leave_ms'] is None or r['arrive_ms'] is None) else r['arrive_ms'] - r['leave_ms']
        r['iv'] = s.get('iv', pb - pa); r['dyn'] = s['base'].get('1')
        rows.append(r)
        print(f"  iv {r['iv']:+d} CC1 {r['dyn']} ov {r['overlap']:+.2f} vel {r['vel']:3d}: leave {r['leave_ms']} arrive {r['arrive_ms']} glide {r['glide_ms']} dip {r['dip']} post-pre {r['post_pre']} peak-post {r['acc']}\n       prof {r['prof']}")
    res['legato'] = rows

if 'cc11_steps' in by and (not only or 'cc11_steps' in only):
    print('== CC11 steps (1 s each): value -> level dB (median of +0.3..+0.9 s after the step)')
    rows = []
    for s in by['cc11_steps']:
        p, t0, L, v = s['notes'][0]
        vals = s['values']
        lv = [R(lvl(t0 + 0.25 + i + 0.3, t0 + 0.25 + i + 0.9), 2) for i in range(len(vals))]
        rows.append({'rep': s['rep'], 'values': vals, 'db': lv, 'law_db': [round(20 * np.log10(v / 127), 1) for v in vals]})
        print(f"  rep {s['rep']}: " + '  '.join(f"{v}:{d}" for v, d in zip(vals, lv)) + '   (amp law: ' + ' '.join(str(round(20 * np.log10(v / 127), 1)) for v in vals) + ')')
    res['cc11_steps'] = rows

for k in ('rep16', 'rep_same'):
    if k in by and (not only or k in only):
        print(f'== {k}: per-note peak dB and onset (-6 dB) latency ms')
        rows = []
        for s in by[k]:
            pk = []; lat = []
            for (p, t0, L, v) in s['notes']:
                w = W(t0 - 0.02, t0 + 0.25); tt = t[w] - t0; dd = db[w]
                w2 = W(t0, t0 + L + 0.02)
                pk.append(R(float(db[w2].max()), 1))
                lat.append(round(1000 * float(tt[np.argmax(dd > dd.max() - 6)])) if w.any() else None)
            rows.append({'peaks': pk, 'lat': lat})
            print(f"  peaks {pk}\n  lat   {lat}")
        res[k] = rows

def pitch_change(ton, pa, pb, span=1.0):
    w = W(ton - 0.4, ton + span); tt = t[w] - ton; mm = m[w]
    left = np.where((np.abs(mm - pa) > 0.4) & (tt > -0.05))[0]
    t_leave = float(tt[left[0]]) if len(left) else None
    t_arr = None
    for i in np.where(np.abs(mm - pb) < 0.35)[0]:
        if tt[i] > -0.05 and i + 12 < len(mm) and np.all(np.abs(np.nan_to_num(mm[i:i + 12], nan=99) - pb) < 0.4):
            t_arr = float(tt[i]); break
    return (None if t_leave is None else round(1000 * t_leave)), (None if t_arr is None else round(1000 * t_arr))


if 'gap' in by and (not only or 'gap' in only):
    print('== Gap tolerance: gap s, pair -> pitch leave/arrive ms after note-on 2, onset -6 dB ms, min level between (dB rel. pre), accent')
    rows = []
    for s in by['gap']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        lv, ar = pitch_change(ton, pa, pb)
        pre = lvl(ton - 0.5, ton - s['gap_s'] - 0.05)
        post = lvl(ton + 0.6, ton + 1.3)
        mn = float(np.min(db[W(ton - s['gap_s'], ton + 0.4)]))
        w = W(ton - 0.02, ton + 0.4); tt = t[w] - ton; dd = db[w]
        r = {'gap': s['gap_s'], 'pair': s['pair'], 'leave_ms': lv, 'arrive_ms': ar, 'min_rel_pre': R(mn - pre, 1),
             'acc': R(float(dd[tt < 0.15].max()) - post, 1),
             'prof': [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.2, 0.5, 0.04)]}
        r['kind'] = 'legato' if (ar is not None and ar > 120) else 'attack'
        rows.append(r)
        print(f"  gap {r['gap']:.2f} {r['pair']}: leave {lv} arrive {ar} -> {r['kind']}  min {r['min_rel_pre']}  acc {r['acc']}\n      prof {r['prof']}")
    res['gap'] = rows

if 'cc11_note' in by and (not only or 'cc11_note' in only):
    print('== CC11 law (separate notes, same window 0.8-2.6 s): value -> dB, rel. to 127, amp law')
    rows = []
    ref = None
    for s in by['cc11_note']:
        p, t0, L, v = s['notes'][0]
        d = lvl(t0 + 0.8, t0 + 2.6)
        ref = d if ref is None else ref
        rows.append({'cc11': s['value'], 'db': R(d, 2), 'rel': R(d - ref, 2), 'amp': round(20 * np.log10(s['value'] / 127), 2),
                     'bright': R(bright(t0 + 0.8, t0 + 2.6, p), 2)})
        print(f"  CC11 {s['value']:3d}: {d:.2f} dB  rel {d-ref:+.2f}  amp-law {20*np.log10(s['value']/127):+.2f}  bright {rows[-1]['bright']}")
    res['cc11_note'] = rows

if 'envelope' in by and (not only or 'envelope' in only):
    print('== Natural envelope of the long (8 s notes): level every 0.25 s rel. to the 2-6 s median; brightness and vib per second')
    rows = []
    for s in by['envelope']:
        p, t0, L, v = s['notes'][0]
        ref = lvl(t0 + 2.0, t0 + 6.0)
        env = [R(lvl(t0 + q, t0 + q + 0.25) - ref, 1) for q in np.arange(0, L + 0.75, 0.25)]
        br = [R(bright(t0 + q, t0 + q + 1, p), 1) for q in range(int(L))]
        vb = [vib(t0 + q, t0 + q + 1) for q in range(int(L))]
        rows.append({'dyn': s['dyn'], 'vib': s['vib'], 'ref_db': R(ref, 2), 'env': env, 'bright': br, 'ext': vb})
        print(f"  CC1 {s['dyn']:3d} CC21 {s['vib']:3d}: ref {ref:.1f} dB\n     env {env}\n     bright/s {br}  vib/s {vb}")
    res['envelope'] = rows

if 'cc1_slew' in by and (not only or 'cc1_slew' in only):
    print('== CC1 step on a held note: level (dB rel. to the 0.5 s before the step) every 20 ms from -0.1 s')
    for s in by['cc1_slew']:
        for st in s['steps']:
            ta = s['t0'] + st
            pre = lvl(ta - 0.5, ta)
            prof = [R(lvl(ta + d, ta + d + 0.02) - pre, 1) for d in np.arange(-0.1, 0.9, 0.02)]
            fin = lvl(ta + 0.8, ta + 1.2) - pre
            j = next((i for i, v in enumerate(prof) if v is not None and abs(v) >= 0.9 * abs(fin)), None)
            print(f"  step at +{st}: final {fin:+.1f} dB, 90 % reached at {None if j is None else round(1000*(-0.1+0.02*j))} ms\n     {prof}")
            res.setdefault('cc1_slew', []).append({'step': st, 'final': R(fin, 1), 'prof': prof})

if 'cc11_trans' in by and (not only or 'cc11_trans' in only):
    print('== CC11 shape at the sounding change of a fingered slur (base CC11 90): level every 40 ms from -0.2 s rel. to pre')
    rows = []
    for s in by['cc11_trans']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        pre = lvl(ton - 0.5, ton - 0.1)
        prof = [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.2, 0.9, 0.04)]
        dip = float(np.min(db[W(ton + 0.1, ton + 0.7)]) - pre)
        rows.append({'var': s['var'], 'dip': R(dip, 1), 'prof': prof, 'post': R(lvl(ton + 0.8, ton + 1.4) - pre, 1),
                     'rises': None})
        print(f"  {s['var']:8s}: deepest {dip:+.1f}  post {rows[-1]['post']}\n     {prof}")
    res['cc11_trans'] = rows

if 'speed' in by and (not only or 'speed' in only):
    print('== Playing speed: IOI -> per transition pitch leave/arrive ms (rel. to its note-on), level dip, accent')
    rows = []
    for s in by['speed']:
        ons = [s['t0'] + o for o in s['ons']]
        ps = [n[0] for n in s['notes']]
        tr = []
        for k in range(1, len(ons)):
            lv, ar = pitch_change(ons[k], ps[k - 1], ps[k], span=0.6)
            tr.append({'leave': lv, 'arrive': ar})
        heard = [ons[k] + (tr[k - 1]['arrive'] or 0) / 1000 for k in range(1, len(ons))]
        rows.append({'ioi': s['ioi'], 'trans': tr, 'arrive_ms': [q['arrive'] for q in tr], 'heard_ioi_ms': [round(1000 * (b - a_)) for a_, b in zip(heard[:-1], heard[1:])],
                     'prof': [R(lvl(ons[0] + d, ons[0] + d + 0.04) - lvl(ons[0] + 0.1, ons[0] + 0.25), 1) for d in np.arange(0, 1.6, 0.04)]})
        print(f"  IOI {s['ioi']}: trans {tr}  heard IOIs {rows[-1]['heard_ioi_ms']}\n     prof {rows[-1]['prof']}")
    res['speed'] = rows

if 'vib_legato' in by and (not only or 'vib_legato' in only):
    print('== CC21 senza->vib at a legato note: vibrato per 0.2 s window from -0.4 s (rel. to note-on 2), level every 20 ms around the CC')
    rows = []
    for s in by['vib_legato']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']; tc = s['t0'] + s['t_cc']
        vp = [vib(ton + d, ton + d + 0.3) for d in np.arange(-0.4, 1.8, 0.2)]
        pre = lvl(ton - 0.6, ton - 0.15)
        lp = [R(lvl(tc + d, tc + d + 0.02) - pre, 1) for d in np.arange(-0.1, 0.5, 0.02)]
        lv, ar = pitch_change(ton, pa, pb)
        rows.append({'var': s['var'], 'vib_prof': vp, 'lvl_prof': lp, 'leave': lv, 'arrive': ar})
        print(f"  {s['var']:10s} (CC at {s['t_cc']-s['t_on']:+.2f} s) arrive {ar}\n     vib {vp}\n     lvl@CC {lp}")
    res['vib_legato'] = rows

if 'bow' in by and (not only or 'bow' in only):
    print('== Bowed/fingered pairs: leave/arrive ms, dip, peak after change, level prof (40 ms from -0.2 s), brightness around change')
    rows = []
    for s in by['bow']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        lv, ar = pitch_change(ton, pa, pb)
        pre = lvl(ton - 0.5, ton - 0.1); post = lvl(ton + 0.7, ton + 1.3)
        prof = [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.2, 0.7, 0.04)]
        r = {'vel': vb, 'pair': s['pair'], 'leave': lv, 'arrive': ar, 'dip': R(float(np.min(db[W(ton, ton + 0.5)])) - pre, 1),
             'bump': R(float(np.max(db[W(ton, ton + 0.5)])) - pre, 1), 'post': R(post - pre, 1), 'prof': prof,
             'br': [R(bright(ton + d, ton + d + 0.1, pa if d < 0.2 else pb), 1) for d in np.arange(-0.2, 0.7, 0.1)],
             'hfam': hfam(ton, ton + 0.5)}
        rows.append(r)
        print(f"  vel {vb:3d} {s['pair']}: leave {lv} arrive {ar} dip {r['dip']} bump {r['bump']} post {r['post']} hfam {r['hfam']}\n     prof {prof}\n     bright {r['br']}")
    res['bow'] = rows

if 'cc1_note' in by and (not only or 'cc1_note' in only):
    print('== CC1 on separate notes (window 0.8-2.6 s): level, brightness, vib, envelope-shape correlation with the previous step')
    out = []
    groups = {}
    for s in by['cc1_note']:
        groups.setdefault((s['pitch'], s['vib']), []).append(s)
    for (p, vb_), ss in groups.items():
        print(f"  pitch {p} CC21 {vb_}:")
        prev_env = None; rows = []
        for s in ss:
            p_, t0, L, v = s['notes'][0]
            env = np.array([lvl(t0 + q, t0 + q + 0.1) for q in np.arange(0.2, 2.9, 0.1)])
            envn = env - np.mean(env)
            fine = db[W(t0 + 0.3, t0 + 2.8)]
            corr = None if prev_env is None else round(float(np.corrcoef(envn, prev_env)[0, 1]), 2)
            # fine-shape correlation (5 ms frames) catches sample identity better than 0.1 s means
            corr5 = None
            if prev_env is not None:
                k = min(len(fine), len(prev_fine)); corr5 = round(float(np.corrcoef(fine[:k], prev_fine[:k])[0, 1]), 2)
            r = {'cc1': s['value'], 'db': R(lvl(t0 + 0.8, t0 + 2.6), 2), 'bright': R(bright(t0 + 0.8, t0 + 2.6, p), 2),
                 'ext': vib(t0 + 0.8, t0 + 2.6), 'corr_prev': corr, 'corr5_prev': corr5, 'hfam': hfam(t0 + 0.8, t0 + 2.6), 'aper': apm(t0 + 0.8, t0 + 2.6)}
            rows.append(r); prev_env = envn; prev_fine = fine
            print(f"    CC1 {r['cc1']:3d}: lvl {r['db']:6.1f}  br {r['bright']:6.1f}  vib {r['ext']}  shape-corr {corr} / fine {corr5}  hfam {r['hfam']} ap {r['aper']}")
        out.append({'pitch': p, 'vib': vb_, 'rows': rows})
    res['cc1_note'] = out

if 'repeat' in by and (not only or 'repeat' in only):
    print('== Repeated same pitch (IOI 0.5 s): gap -> per-note onset ms (-6 dB), peak dB, min level between notes')
    rows = []
    for s in by['repeat']:
        ons = [s['t0'] + o for o in s['ons']]
        lat = []; pk = []; mins = []
        for k, o in enumerate(ons):
            w = W(o - 0.02, o + 0.3); tt = t[w] - o; dd = db[w]
            lat.append(round(1000 * float(tt[np.argmax(dd > dd.max() - 6)])))
            pk.append(R(float(dd.max()), 1))
            if k:
                mins.append(R(float(np.min(db[W(o - 0.1, o + 0.1)])) - lvl(o - 0.3, o - 0.1), 1))
        rows.append({'gap': s['gap_s'], 'lat': lat, 'peaks': pk, 'mins': mins})
        print(f"  gap {s['gap_s']:+.2f}: lat {lat} peaks {pk} min-between {mins}")
    res['repeat'] = rows

if 'short' in by and (not only or 'short' in only):
    print('== Isolated shorts: peak dB, onset (-6 dB of peak) ms, peak time ms, length above peak-20 dB ms, brightness')
    rows = []
    for s in by['short']:
        p, t0, L, v = s['notes'][0]
        w = W(t0 - 0.02, t0 + 0.55); tt = t[w] - t0; dd = db[w]
        pk = float(dd.max()); ip = int(np.argmax(dd))
        on = round(1000 * float(tt[np.argmax(dd > pk - 6)]))
        above = np.where(dd > pk - 20)[0]
        ln = round(1000 * float(tt[above[-1]] - tt[above[0]])) if len(above) else None
        r = {'vel': v, 'dyn': s['dyn'], 'peak_db': R(pk, 1), 'onset_ms': on, 'peak_ms': round(1000 * float(tt[ip])), 'len_ms': ln,
             'br': R(bright(t0, t0 + 0.08, p), 1)}
        rows.append(r)
        print(f"  CC1 {r['dyn']:3d} vel {r['vel']:3d}: peak {r['peak_db']:6.1f}  onset {r['onset_ms']} ms  peak@{r['peak_ms']} ms  len {r['len_ms']} ms  br {r['br']}")
    res['short'] = rows

if 'fast' in by and (not only or 'fast' in only):
    print('== Fast 16ths: gap, vel -> share of notes with the right pitch 40-80 ms after the note-on, median onset (-6 dB of the'
          ' note peak) ms, p90 onset, note peak sd dB, notes arriving > 80 ms late')
    rows = []
    for s in by['fast']:
        ok = 0; lat = []; pk = []; late = 0
        for (p, t0, L, v) in s['notes']:
            w = W(t0 + 0.04, t0 + 0.08)
            mm = m[w]; mm = mm[np.isfinite(mm)]
            if len(mm) and np.median(np.abs(mm - p)) < 0.5:
                ok += 1
            w2 = W(t0 - 0.01, t0 + 0.1); tt = t[w2] - t0; dd = db[w2]
            j = np.argmax(dd > dd.max() - 6); lat.append(1000 * float(tt[j])); pk.append(float(dd.max()))
            # pitch arrival
            w3 = W(t0, t0 + 0.2); tt3 = t[w3] - t0; m3 = m[w3]
            arr = next((tt3[i] for i in range(len(m3)) if np.isfinite(m3[i]) and abs(m3[i] - p) < 0.4), None)
            late += int(arr is None or arr > 0.08)
        rows.append({'gap': s['gap_s'], 'vel': s['vel'], 'pitch_ok': round(ok / len(s['notes']), 2), 'lat_med': round(float(np.median(lat))),
                     'lat_p90': round(float(np.percentile(lat, 90))), 'peak_sd': round(float(np.std(pk)), 1), 'late': late})
        r = rows[-1]
        print(f"  gap {r['gap']:+.3f} vel {r['vel']}: pitch ok {r['pitch_ok']}  onset med {r['lat_med']} p90 {r['lat_p90']} ms  peak sd {r['peak_sd']} dB  late {r['late']}/{len(s['notes'])}")
    res['fast'] = rows

json.dump(res, open(a.out, 'w'), indent=1)
