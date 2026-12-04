"""Measure a render of tpt_lab.py micro-tests (SSO Trumpet Solo - Total Performance).

usage: tpt_lab_measure.py SCHEDULE.json STEM.wav OUT.json [--only kind,kind]
Brightness = power above 4.5*f0 minus power in 0.5..2.5*f0 (dB, pitch-normalised, as render_notes.py).
Centroid in harmonics = spectral centroid / f0. Vibrato extent = sqrt(2) * RMS of the f0 deviation from a 0.35 s
trend (cents). "Arrive" = first time the f0 stays within +-35 c of the new pitch for 60 ms (ms after the note-on).
"""
import sys, os, json, argparse
import numpy as np
from scipy import signal
from scipy.ndimage import uniform_filter1d
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi, midi_to_hz

ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('stem'); ap.add_argument('out')
ap.add_argument('--only', default=None)
a = ap.parse_args()
S = json.load(open(a.schedule))
xs, sr = load(a.stem, sr_out=44100, mono=False)
x = xs.mean(axis=1)
HOP = 0.005
t, db = rms_db(x, sr, hop_s=HOP, win_s=0.03)
tf, f0, aper = yin(x, sr, fmin=180, fmax=1400, hop_s=HOP)
n = min(len(t), len(tf)); t, db, f0, aper = t[:n], db[:n], f0[:n], aper[:n]
m = hz_to_midi(np.where(np.isfinite(f0), f0, np.nan))
nper = 2048; shop = int(sr * 0.01)
fq, ts, Z = signal.stft(x, sr, nperseg=nper, noverlap=nper - shop, boundary=None, padded=False)
PW = np.abs(Z) ** 2 + 1e-14
R = lambda v, d=1: None if v is None or (isinstance(v, float) and not np.isfinite(v)) else round(float(v), d)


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


def cent_h(a0, a1, pitch):
    w = W(a0, a1, ts)
    if not w.any():
        return float('nan')
    P = PW[:, w]; band = (fq > 100) & (fq < 12000)
    c = (fq[band, None] * P[band]).sum(0) / P[band].sum(0)
    return float(np.median(c) / midi_to_hz(pitch))


def vib(a0, a1):
    c = 100 * m[W(a0, a1)]
    c = c[np.isfinite(c)]
    if len(c) < 40:
        return None
    tr = uniform_filter1d(c, int(0.35 / HOP) | 1, mode='nearest')
    return round(float(np.sqrt(2) * np.sqrt(((c - tr) ** 2).mean())), 1)


def on_pitch(a0, a1, pitch):
    mm = m[W(a0, a1)]
    return round(float(np.mean(np.abs(np.nan_to_num(mm, nan=999) - pitch) < 0.5)), 2) if len(mm) else None


def apm(a0, a1):
    w = W(a0, a1)
    return round(float(np.median(aper[w])), 3) if w.any() else None


def env_corr(a0, a1, b0, b1):
    wa = W(a0, a1); wb = W(b0, b1)
    k = min(wa.sum(), wb.sum())
    if k < 20:
        return None
    ea = db[wa][:k]; eb = db[wb][:k]
    return round(float(np.corrcoef(ea - ea.mean(), eb - eb.mean())[0, 1]), 2)


def stereo(a0, a1):
    i0, i1 = int(a0 * sr), int(a1 * sr)
    L, Rr = xs[i0:i1, 0], xs[i0:i1, 1]
    return round(float(np.corrcoef(L, Rr)[0, 1]), 2)


def arrive(ton, pa, pb, span=1.0):
    w = W(ton - 0.3, ton + span); tt = t[w] - ton; mm = m[w]
    left = np.where((np.abs(np.nan_to_num(mm, nan=99) - pa) > 0.4) & (tt > -0.05))[0]
    t_leave = float(tt[left[0]]) if len(left) else None
    t_arr = None
    for i in np.where(np.abs(mm - pb) < 0.35)[0]:
        if tt[i] > -0.05 and i + 12 < len(mm) and np.all(np.abs(np.nan_to_num(mm[i:i + 12], nan=99) - pb) < 0.4):
            t_arr = float(tt[i]); break
    return (None if t_leave is None else round(1000 * t_leave)), (None if t_arr is None else round(1000 * t_arr))


res = {'stem': os.path.basename(a.stem)}
only = a.only.split(',') if a.only else None
by = {}
for s in S['segments']:
    by.setdefault(s['kind'], []).append(s)
want = lambda k: k in by and (not only or k in only)

if want('cc1_map'):
    print('== CC1 map (separate 2 s notes, body 0.7-1.8 s): level dB / brightness dB / centroid (harmonics) / env corr with previous step / on-pitch')
    out = {}
    prev = {}
    for s in by['cc1_map']:
        p, t0, L, v = s['notes'][0]
        r = {'cc1': s['value'], 'db': R(lvl(t0 + 0.7, t0 + 1.8), 2), 'bright': R(bright(t0 + 0.7, t0 + 1.8, p), 2),
             'cent_h': R(cent_h(t0 + 0.7, t0 + 1.8, p), 2), 'vib': vib(t0 + 0.6, t0 + 1.9), 'onp': on_pitch(t0 + 0.4, t0 + 1.9, p),
             'aper': apm(t0 + 0.7, t0 + 1.8), 'acc': R(float(db[W(t0 - 0.02, t0 + 0.15)].max()) - lvl(t0 + 0.7, t0 + 1.8), 1),
             'corr_prev': env_corr(t0 + 0.05, t0 + 1.9, prev[p] + 0.05, prev[p] + 1.9) if p in prev and not s.get('floor') else None}
        if not s.get('floor'):
            prev[p] = t0
        out.setdefault(str(p), []).append(r)
    for p, rows in out.items():
        rows.sort(key=lambda r: r['cc1'])
        print(f'  pitch {p}')
        for r in rows:
            print(f"    CC1 {r['cc1']:3d}: lvl {r['db']:6.1f}  br {r['bright']:6.1f}  cent {r['cent_h']:5.2f}  vib {r['vib']}  onp {r['onp']}  ap {r['aper']}  acc {r['acc']}  corr {r['corr_prev']}")
    res['cc1_map'] = out
    print('  stereo corr (all map notes, body):', R(np.median([stereo(s['t0'] + 0.7, s['t0'] + 1.8) for s in by['cc1_map']]), 2))

if want('cc1_ramp'):
    print('== Slow CC1 ramp inside one layer on a held note: level / brightness every 0.25 s, deepest 60 ms dip vs its 0.5 s trend')
    rows = []
    for s in by['cc1_ramp']:
        p, t0, L, v = s['notes'][0]
        prof = [(round(q - t0, 2), R(lvl(q, q + 0.25), 1), R(bright(q, q + 0.25, p), 1)) for q in np.arange(t0 + 0.5, t0 + L - 0.25, 0.25)]
        w = W(t0 + 0.5, t0 + L - 0.2)
        tr = uniform_filter1d(db[w], int(0.5 / HOP), mode='nearest'); dd = uniform_filter1d(db[w], int(0.06 / HOP), mode='nearest') - tr
        r = {'pitch': p, 'prof': prof, 'min_vs_trend': R(float(dd.min()), 1), 't_min': R(float(t[w][np.argmin(dd)] - t0), 2), 'vib': vib(t0 + 0.5, t0 + L - 0.2)}
        rows.append(r)
        print(f"  pitch {p}: vib {r['vib']} deepest dip vs trend {r['min_vs_trend']} dB at +{r['t_min']} s\n     {prof}")
    res['cc1_ramp'] = rows

if want('gap'):
    print('== Gap between different pitches: gap -> pitch leave/arrive ms after note-on 2, min level between (dB rel. note 1)')
    rows = []
    for s in by['gap']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        lv_, ar = arrive(ton, pa, pb)
        pre = lvl(ta + 0.5, ta + La - 0.05)
        mn = float(np.min(db[W(ta + La - 0.05, ton + 0.3)])) - pre
        r = {'gap': s['gap_s'], 'leave_ms': lv_, 'arrive_ms': ar, 'min_between': R(mn, 1),
             'prof': [R(lvl(ton + d, ton + d + 0.03) - pre, 1) for d in np.arange(-0.15, 0.4, 0.03)]}
        rows.append(r)
        print(f"  gap {r['gap']:.2f}: leave {lv_} arrive {ar} min {r['min_between']}\n     {r['prof']}")
    res['gap'] = rows

if want('cc11_note'):
    print('== CC11 law (separate notes)')
    rows = []
    for s in by['cc11_note']:
        p, t0, L, v = s['notes'][0]
        rows.append({'cc11': s['value'], 'db': R(lvl(t0 + 0.7, t0 + 1.8), 2), 'bright': R(bright(t0 + 0.7, t0 + 1.8, p), 2),
                     'law': round(20 * np.log10(s['value'] / 127), 2)})
    ref = rows[0]['db']
    for r in rows:
        r['rel'] = R(r['db'] - ref, 2)
        print(f"  CC11 {r['cc11']:3d}: {r['rel']:+6.2f} dB (amp law {r['law']:+6.2f})  br {r['bright']}")
    res['cc11_note'] = rows

if want('envelope'):
    print('== Envelope of a 6 s note (level every 0.25 s rel. to 1.5-3 s) / tail after note-off')
    rows = []
    for s in by['envelope']:
        p, t0, L, v = s['notes'][0]
        ref = lvl(t0 + 1.5, t0 + 3.0)
        prof = [R(lvl(t0 + q, t0 + q + 0.25) - ref, 1) for q in np.arange(0, L + 0.75, 0.25)]
        tail = R(lvl(t0 + L + 0.25, t0 + L + 0.35) - ref, 1)
        r = {'dyn': s['dyn'], 'vib21': s['vib'], 'prof': prof, 'tail_0.3': tail, 'vib': vib(t0 + 1.0, t0 + L - 0.3),
             'stereo': stereo(t0 + 1.0, t0 + L - 0.3), 'bright_t': [R(bright(t0 + q, t0 + q + 0.5, p), 1) for q in np.arange(0.5, L, 0.5)]}
        rows.append(r)
        print(f"  CC1 {r['dyn']} CC21 {r['vib21']}: vib {r['vib']} stereo {r['stereo']} tail0.3 {r['tail_0.3']}\n     lvl {prof}\n     br  {r['bright_t']}")
    res['envelope'] = rows

if want('cc1_slew'):
    print('== CC1 step on a held note: level / brightness every 50 ms from -0.2 s around each step')
    rows = []
    for s in by['cc1_slew']:
        p, t0, L, v = s['notes'][0]
        for k, st in enumerate(s['steps']):
            ta = t0 + st
            pre = lvl(ta - 0.6, ta - 0.05)
            post = lvl(ta + 1.0, ta + 1.8)
            prof = [R(lvl(ta + d, ta + d + 0.05) - pre, 1) for d in np.arange(-0.2, 1.2, 0.05)]
            tot = post - pre
            tt = np.arange(-0.2, 1.2, 0.05)
            j90 = next((i for i, q in enumerate(prof) if q is not None and abs(q) >= 0.9 * abs(tot)), None)
            r = {'from': s['vals'][k], 'to': s['vals'][k + 1], 'delta_db': R(tot, 1), 't90_ms': None if j90 is None else round(1000 * tt[j90]),
                 'br_pre': R(bright(ta - 0.6, ta - 0.05, p), 1), 'br_post': R(bright(ta + 1.0, ta + 1.8, p), 1), 'prof': prof}
            rows.append(r)
            print(f"  {r['from']}->{r['to']}: {r['delta_db']:+.1f} dB, 90 % at {r['t90_ms']} ms, br {r['br_pre']} -> {r['br_post']}\n     {prof}")
    res['cc1_slew'] = rows

if want('attack'):
    print('== Attack velocity (isolated 2 s notes): accent (peak 0-150 ms minus sustain), -6/-3 dB time (ms), sustain dB, brightness attack/sustain')
    rows = []
    for s in by['attack']:
        p, t0, L, v = s['notes'][0]
        w = W(t0 - 0.05, t0 + 1.0); tt = t[w] - t0; dd = db[w]
        sus = lvl(t0 + 0.8, t0 + L - 0.1)
        pk = float(dd[tt < 0.15].max())
        first = lambda thr: round(1000 * float(tt[np.argmax(dd > sus - thr)])) if (dd > sus - thr).any() else None
        r = {'vel': v, 'dyn': s['dyn'], 'pitch': p, 'acc_db': R(pk - sus, 1), 't_m6': first(6), 't_m3': first(3), 'sus_db': R(sus, 1),
             'br_att': R(bright(t0, t0 + 0.12, p), 1), 'br_sus': R(bright(t0 + 0.8, t0 + L - 0.1, p), 1),
             'env': [R(lvl(t0 + d, t0 + d + 0.03) - sus, 1) for d in np.arange(-0.03, 0.6, 0.03)]}
        rows.append(r)
        print(f"  {p} CC1 {r['dyn']:3d} vel {r['vel']:3d}: acc {r['acc_db']:+5.1f}  -6@{r['t_m6']} -3@{r['t_m3']}  sus {r['sus_db']}  br att/sus {r['br_att']}/{r['br_sus']}\n       env30ms {r['env']}")
    res['attack'] = rows

if want('repeat'):
    print('== Same-pitch re-attack: gap, vel2 -> min level between (dB rel. note 1), accent of note 2, -6 dB onset ms')
    rows = []
    for s in by['repeat']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        pre = lvl(ta + 0.4, ta + La - 0.05)
        mn = float(np.min(db[W(ta + La - 0.05, ton + 0.1)])) - pre
        post = lvl(ton + 0.6, ton + Lb - 0.1)
        w = W(ton - 0.02, ton + 0.4); tt = t[w] - ton; dd = db[w]
        r = {'gap': s['gap_s'], 'vel': vb, 'min_between': R(mn, 1), 'acc2': R(float(dd[tt < 0.15].max()) - post, 1),
             't_m6': round(1000 * float(tt[np.argmax(dd > post - 6)])) if (dd > post - 6).any() else None, 'post_pre': R(post - pre, 1),
             'prof': [R(lvl(ton + d, ton + d + 0.03) - pre, 1) for d in np.arange(-0.15, 0.4, 0.03)]}
        rows.append(r)
        print(f"  gap {r['gap']:.2f} vel {r['vel']:3d}: min {r['min_between']} acc2 {r['acc2']} -6@{r['t_m6']} post-pre {r['post_pre']}\n     {r['prof']}")
    res['repeat'] = rows

if want('legato'):
    print('== Legato: interval, vel -> leave/arrive/glide ms, dip dB, post-pre dB, peak-post, level prof (40 ms from -0.2 s)')
    rows = []
    for s in by['legato']:
        (pa, ta, La, va), (pb, tb_, Lb, vb) = s['notes']
        ton = s['t0'] + s['t_on']
        lv_, ar = arrive(ton, pa, pb)
        pre = lvl(ton - 0.5, ton - 0.1)
        dip = float(np.min(db[W(ton - 0.1, ton + 0.45)]) - pre)
        post = lvl(ton + 0.6, ton + 1.3)
        r = {'iv': s['iv'], 'vel': vb, 'leave_ms': lv_, 'arrive_ms': ar, 'glide_ms': None if (lv_ is None or ar is None) else ar - lv_,
             'dip': R(dip, 1), 'post_pre': R(post - pre, 1), 'acc': R(float(np.max(db[W(ton, ton + 0.45)])) - post, 1),
             'br_pre': R(bright(ton - 0.5, ton - 0.1, pa), 1), 'br_post': R(bright(ton + 0.6, ton + 1.3, pb), 1),
             'prof': [R(lvl(ton + d, ton + d + 0.04) - pre, 1) for d in np.arange(-0.2, 0.6, 0.04)]}
        rows.append(r)
        print(f"  iv {r['iv']:+3d} vel {r['vel']:3d}: leave {r['leave_ms']} arrive {r['arrive_ms']} glide {r['glide_ms']} dip {r['dip']} post-pre {r['post_pre']} peak-post {r['acc']} br {r['br_pre']}->{r['br_post']}\n       prof {r['prof']}")
    res['legato'] = rows

if want('vib_step'):
    print('== CC21 zones (2.5 s notes): vibrato extent c, level, brightness, aperiodicity, 2-6 kHz AM')
    rows = []
    sos = signal.butter(4, [2000, 6000], btype='band', fs=sr, output='sos')
    tb, bdb = rms_db(signal.sosfilt(sos, x), sr, hop_s=HOP, win_s=0.02)
    for s in by['vib_step']:
        p, t0, L, v = s['notes'][0]
        w = W(t0 + 0.6, t0 + L - 0.2, tb); bb = bdb[w]; tr = uniform_filter1d(bb, int(0.3 / HOP), mode='nearest')
        r = {'cc21': s['value'], 'ext': vib(t0 + 0.6, t0 + L - 0.2), 'db': R(lvl(t0 + 0.6, t0 + L - 0.2), 2),
             'bright': R(bright(t0 + 0.6, t0 + L - 0.2, p), 2), 'aper': apm(t0 + 0.6, t0 + L - 0.2), 'hfam': R(float(np.std(bb - tr)), 2),
             'prof': [vib(q, q + 0.4) for q in np.arange(t0, t0 + L - 0.3, 0.25)]}
        rows.append(r)
        print(f"  CC21 {r['cc21']:3d}: ext ±{r['ext']} c  lvl {r['db']}  br {r['bright']}  aper {r['aper']}  hfam {r['hfam']}  prof {r['prof']}")
    res['vib_step'] = rows

for kind in ('vib_mid', 'vib_legato'):
    if want(kind):
        print(f'== {kind}: vibrato (0.4 s windows every 0.25 s), level rel. to first second')
        rows = []
        for s in by[kind]:
            notes = s['notes']; t0 = s['t0']; tend = max(q[1] + q[2] for q in notes)
            ref = lvl(t0 + 0.3, t0 + 1.2)
            prof = [(round(q - t0, 2), vib(q, q + 0.4), R(lvl(q, q + 0.25) - ref, 1)) for q in np.arange(t0 + 0.25, tend - 0.3, 0.25)]
            r = {'var': s.get('var') or f"{s.get('v0')}->100 @+{s.get('switches')}", 'prof': prof}
            if kind == 'vib_legato':
                (pa, ta, La, va), (pb, tb_, Lb, vb) = notes
                r['leave_arrive'] = arrive(t0 + s['t_on'], pa, pb)
            for sw in s.get('switches', []):
                ta_ = t0 + sw
                r['sw_prof'] = [R(lvl(ta_ + d, ta_ + d + 0.02) - lvl(ta_ - 0.6, ta_ - 0.1), 1) for d in np.arange(-0.2, 0.6, 0.04)]
            rows.append(r)
            print(f"  {r['var']}: {prof}" + (f"\n    arrive {r.get('leave_arrive')}" if 'leave_arrive' in r else '') +
                  (f"\n    level at switch (40 ms steps from -0.2 s) {r['sw_prof']}" if 'sw_prof' in r else ''))
        res[kind] = rows

if want('speed'):
    print('== Playing speed (Bb4 C5 D5): IOI, vel -> arrive ms of notes 2 and 3, dips')
    rows = []
    for s in by['speed']:
        ns = s['notes']; t0 = s['t0']
        arr = []
        for k in (1, 2):
            ton = ns[k][1]
            arr.append(arrive(ton, ns[k - 1][0], ns[k][0], span=0.6)[1])
        pre = lvl(ns[0][1] + 0.03, ns[0][1] + max(0.06, s['ioi'] - 0.02)) if s['ioi'] >= 0.15 else None
        r = {'ioi': s['ioi'], 'vel': s['vel'], 'arrive_ms': arr, 'onp_last': on_pitch(ns[2][1] + 0.3, ns[2][1] + 1.0, ns[2][0]),
             'prof': [R(lvl(t0 + d, t0 + d + 0.03), 1) for d in np.arange(-0.05, 2 * s['ioi'] + 0.5, 0.03)]}
        rows.append(r)
        print(f"  IOI {r['ioi']:.2f} vel {r['vel']}: arrive {arr}  last on-pitch {r['onp_last']}")
    res['speed'] = rows

if want('frag'):
    print('== Il Silenzio fragment (notes 40-44): per note level / brightness (body of each note: on+0.12 .. next on)')
    rows = []
    for s in by['frag']:
        ns = s['notes']
        per = []
        for k, (p, tn, L, v) in enumerate(ns):
            e = ns[k + 1][1] if k + 1 < len(ns) else tn + L
            a0, a1 = tn + 0.15, max(tn + 0.2, e + 0.1)
            per.append({'pitch': p, 'vel': v, 't_src': round(s['src_t'] + tn - s['t0'], 2), 'db': R(lvl(a0, a1), 1),
                        'bright': R(bright(a0, a1, p), 1), 'dip': R(float(np.min(db[W(a0, a1)])) - lvl(a0, a1), 1) if W(a0, a1).any() else None})
        rows.append({'var': s['var'], 'notes': per})
        print(f"  {s['var']}: " + ' | '.join(f"{q['pitch']} v{q['vel']} @{q['t_src']}: {q['db']} dB br {q['bright']} dip {q['dip']}" for q in per))
    res['frag'] = rows

json.dump(res, open(a.out, 'w'), indent=0)
