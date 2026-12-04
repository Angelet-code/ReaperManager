"""Measure calibration renders made from calib_gen.py's schedule.

usage: calib_measure.py SCHEDULE.json RENDER_DIR PREFIX OUT.json
Stems are RENDER_DIR/<PREFIX>_<track with non-alnum -> _>.wav (render_audio stems naming) or the closest match.
"""
import sys, os, re, json, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_tools import load, rms_db, yin, hz_to_midi

a_fmin = float(os.environ.get("FMIN", 150))
sched = json.load(open(sys.argv[1])); rdir = sys.argv[2]; prefix = sys.argv[3]; outp = sys.argv[4]


def find_stem(track):
    key = re.sub(r'[^A-Za-z0-9]+', '_', track).strip('_').lower()
    for f in glob.glob(os.path.join(rdir, '*.wav')):
        b = os.path.basename(f).lower()
        if b.startswith(prefix.lower()) and key in re.sub(r'[^a-z0-9]+', '_', b):
            return f
    return None


def centroid(x, sr, t0, t1):
    s = x[int(t0 * sr):int(t1 * sr)]
    if len(s) < 1024:
        return float('nan')
    S = np.abs(np.fft.rfft(s * np.hanning(len(s))))
    f = np.fft.rfftfreq(len(s), 1 / sr)
    return float((S * f).sum() / (S.sum() + 1e-12))


def vib_stats(cents, hop=0.005):
    """cents: f0 in cents (nan allowed). Returns (semi-extent cents, rate Hz)."""
    c = np.asarray(cents, float)
    c = c[np.isfinite(c)]
    if len(c) < 80:
        return None, None
    k = int(0.35 / hop) | 1
    from scipy.ndimage import uniform_filter1d
    trend = uniform_filter1d(c, k, mode='nearest')
    d = c - trend
    ext = float(np.sqrt(2) * np.sqrt((d ** 2).mean()))
    F = np.abs(np.fft.rfft(d * np.hanning(len(d)), 8192)); fr = np.fft.rfftfreq(8192, hop)
    band = (fr > 3) & (fr < 9.5)
    rate = float(fr[band][np.argmax(F[band])]) if band.any() else None
    return ext, rate


res = {}
for track, info in sched.items():
    path = find_stem(track)
    if not path:
        print('missing stem for', track); continue
    x, sr = load(path, sr_out=44100)
    t, db = rms_db(x, sr)
    tf, f0, ap = yin(x, sr, fmin=a_fmin, fmax=2500)
    n = min(len(t), len(tf)); t, db, f0 = t[:n], db[:n], f0[:n]
    m = hz_to_midi(np.where(np.isfinite(f0), f0, np.nan))

    def win(a, b):
        return (t >= a) & (t < b)

    def lvl(a, b):
        w = win(a, b)
        return float(np.median(db[w])) if w.any() else float('nan')

    out = {'stem': path, 'dyn': [], 'expr': [], 'ramp': [], 'vib': [], 'leg': [], 'att': [], 'rep': [], 'rel': []}
    for s in info['segments']:
        k = s['kind']
        if k == 'dyn':
            p, t0, L, v = s['notes'][0]
            w = win(t0, t0 + 1.0)
            pk = db[w].max() if w.any() else np.nan
            on = t[w][np.argmax(db[w] > pk - 6)] - t0 if w.any() else np.nan
            out['dyn'].append({'pitch': p, 'cc': s['value'], 'db': round(lvl(t0 + 0.8, t0 + 2.3), 2), 'centroid': round(centroid(x, sr, t0 + 0.8, t0 + 2.3)),
                               'latency_ms': round(1000 * float(on)), 'ext_rate': vib_stats(100 * m[win(t0 + 0.6, t0 + 2.4)])})
        elif k == 'expr':
            p, t0, L, v = s['notes'][0]
            for i, val in enumerate(s['values']):
                out['expr'].append({'cc': val, 'db': round(lvl(t0 + i + 0.35, t0 + i + 0.95), 2)})
        elif k == 'ramp':
            p, t0, L, v = s['notes'][0]
            for j in range(0, 61, 5):
                tt = t0 + 0.1 * j
                out['ramp'].append({'cc': round(10 + 117 * j / 60), 'db': round(lvl(tt, tt + 0.1), 2), 'centroid': round(centroid(x, sr, tt, tt + 0.25))})
        elif k == 'vib':
            p, t0, L, v = s['notes'][0]
            ext, rate = vib_stats(100 * m[win(t0 + 0.6, t0 + 2.8)])
            # onset of vibrato: extent in 0.4 s windows
            prof = []
            for a in np.arange(t0, t0 + 2.6, 0.2):
                e, _ = vib_stats(100 * m[win(a, a + 0.4)])
                prof.append(None if e is None else round(e, 1))
            out['vib'].append({'cc': s['value'], 'ext_cents': None if ext is None else round(ext, 1), 'rate': rate, 'db': round(lvl(t0 + 0.6, t0 + 2.8), 2), 'profile': prof})
        elif k == 'leg':
            (pa, ta, La, va), (pb, tb, Lb, vb) = s['notes']
            tc = s['t_change']
            w = win(tc - 0.3, tc + 1.0); tt = t[w]; mm = m[w]; dd = db[w]
            left = np.where(np.abs(mm - pa) > 0.3)[0]
            arrive = np.where(np.abs(mm - pb) < 0.3)[0]
            t_leave = float(tt[left[0]] - tc) if len(left) else None
            # arrival: first frame from which pitch stays near B for 60 ms
            t_arr = None
            for i in arrive:
                if i + 12 < len(mm) and np.all(np.abs(np.nan_to_num(mm[i:i + 12], nan=99) - pb) < 0.35):
                    t_arr = float(tt[i] - tc); break
            pre = lvl(tc - 0.5, tc - 0.1)
            dip = float(np.min(db[win(tc - 0.1, tc + 0.4)]) - pre)
            post = lvl(tc + 0.5, tc + 1.2)
            out['leg'].append({'vel': vb, 'interval': s['interval'], 'leave_ms': None if t_leave is None else round(1000 * t_leave),
                               'arrive_ms': None if t_arr is None else round(1000 * t_arr),
                               'glide_ms': None if (t_leave is None or t_arr is None) else round(1000 * (t_arr - t_leave)),
                               'dip_db': round(dip, 1), 'post_minus_pre_db': round(post - pre, 1)})
        elif k == 'att':
            p, t0, L, v = s['notes'][0]
            w = win(t0 - 0.05, t0 + 1.2); tt = t[w] - t0; dd = db[w]
            pk = dd.max(); ipk = int(np.argmax(dd))
            first = lambda thr: float(tt[np.argmax(dd > pk - thr)])
            out['att'].append({'vel': v, 'dyn': s['dyn'], 'peak_db': round(float(pk), 1), 't_peak_ms': round(1000 * float(tt[ipk])),
                               't_m30_ms': round(1000 * first(30)), 't_m6_ms': round(1000 * first(6)), 't_m3_ms': round(1000 * first(3)),
                               'sustain_db': round(lvl(t0 + 0.8, t0 + 1.4), 1)})
        elif k in ('rep8', 'rep16'):
            pk = []; dips = []
            for (p, t0, L, v) in s['notes']:
                w = win(t0, t0 + L + 0.02); pk.append(float(db[w].max()) if w.any() else np.nan)
            for (a, b) in zip(s['notes'][:-1], s['notes'][1:]):
                w = win(a[1] + a[2] * 0.5, b[1] + 0.05)
                dips.append(float(db[w].min() - max(pk[0], -200)))
            on = []
            for (p, t0, L, v) in s['notes']:
                w = win(t0 - 0.02, t0 + 0.25); tt = t[w]; dd = db[w]
                on.append(round(1000 * float(tt[np.argmax(dd > dd.max() - 6)] - t0)) if w.any() else None)
            out['rep'].append({'kind': k, 'peaks_db': [round(v, 1) for v in pk], 'dip_db': [round(v, 1) for v in dips], 'lat_ms': on})
        elif k == 'rel':
            p, t0, L, v = s['notes'][0]
            off = t0 + L
            w = win(off, off + 2.0); tt = t[w] - off; dd = db[w]
            ref = lvl(t0 + min(0.05, L / 3), off) if L > 0.1 else float(db[win(t0, off)].max())
            t40 = float(tt[np.argmax(dd < ref - 40)]) if (dd < ref - 40).any() else None
            t20 = float(tt[np.argmax(dd < ref - 20)]) if (dd < ref - 20).any() else None
            out['rel'].append({'len': L, 'level_db': round(ref, 1), 't_m20_ms': None if t20 is None else round(1000 * t20), 't_m40_ms': None if t40 is None else round(1000 * t40)})
    res[track] = out
json.dump(res, open(outp, 'w'), indent=1)

# compact report
for track, o in res.items():
    print('==', track)
    for p in sorted({d['pitch'] for d in o['dyn']}):
        row = [d for d in o['dyn'] if d['pitch'] == p]
        print(f"  dyn p{p}: " + ' '.join(f"{d['cc']}:{d['db']:.1f}" for d in row), '| centroid', ' '.join(str(d['centroid']) for d in row), '| lat', ' '.join(str(d['latency_ms']) for d in row))
    if o['expr']:
        print('  expr:', ' '.join(f"{d['cc']}:{d['db']:.1f}" for d in o['expr']))
    print('  ramp:', ' '.join(f"{d['cc']}:{d['db']:.1f}" for d in o['ramp']))
    for d in o['vib']:
        print(f"  vib cc{d['cc']}: ext ±{d['ext_cents']} c rate {d['rate'] and round(d['rate'],1)} Hz db {d['db']} prof {d['profile']}")
    for d in o['leg']:
        print(f"  leg +{d['interval']} v{d['vel']}: leave {d['leave_ms']} arrive {d['arrive_ms']} glide {d['glide_ms']} dip {d['dip_db']} post-pre {d['post_minus_pre_db']}")
    for d in o['att']:
        print(f"  att v{d['vel']} dyn{d['dyn']}: -30dB@{d['t_m30_ms']} -6@{d['t_m6_ms']} -3@{d['t_m3_ms']} peak@{d['t_peak_ms']} pk {d['peak_db']} sus {d['sustain_db']}")
    for d in o['rep']:
        print(f"  {d['kind']}: peaks {d['peaks_db']} lat {d['lat_ms']}")
    for d in o['rel']:
        print(f"  rel {d['len']}s: lvl {d['level_db']} -20@{d['t_m20_ms']} -40@{d['t_m40_ms']}")
