"""Compare renders of the same opt_lab.py batch (one per option setting). 25 nov 2026.

usage: opt_lab_compare.py SCHEDULE.json BASE.wav LABEL=OTHER.wav [LABEL=OTHER.wav ...] [--out OUT.json]
For every render: fast_lab_measure.py numbers per segment (arrival, -6 dB of the new note, bow burst, dip, heard IOI
sd, plateau sd), and against BASE: per-note arrival and plateau differences and a null test (residual after the best
sample alignment within +-50 ms, in dB below the base signal; < -40 dB = same audio, > -20 dB = clearly different),
per segment and for the whole file. HALL segments also get the tail energy (dB, 0.3-2.0 s after the CC1 drop and
0-1.5 s after the note-off).
"""
import sys, os, json, subprocess, argparse, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser()
ap.add_argument('schedule'); ap.add_argument('base'); ap.add_argument('others', nargs='+')
ap.add_argument('--out', default=None)
a = ap.parse_args()
S = json.load(open(a.schedule))


def measure(wav):
    tmp = os.path.join(tempfile.gettempdir(), 'optlab_' + os.path.basename(wav) + '.json')
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'fast_lab_measure.py'), a.schedule, wav, tmp, '--quiet'],
                   check=True)
    return json.load(open(tmp))


def mono(x):
    return x.mean(axis=1) if x.ndim > 1 else x


def null_db(x, y, sr, t0=None, t1=None):
    if t0 is not None:
        i0, i1 = int(t0 * sr), int(t1 * sr)
        x, y = x[i0:i1], y[i0:i1]
    n = min(len(x), len(y))
    x, y = x[:n], y[:n]
    best = None
    for lag in range(-int(0.05 * sr), int(0.05 * sr) + 1, max(1, int(sr / 4000))):
        if lag >= 0:
            r = x[lag:] - y[:n - lag]; ref = x[lag:]
        else:
            r = x[:n + lag] - y[-lag:]; ref = x[:n + lag]
        v = 10 * np.log10((r ** 2).sum() + 1e-20) - 10 * np.log10((ref ** 2).sum() + 1e-20)
        if best is None or v < best[0]:
            best = (v, lag)
    # refine around the best lag sample by sample
    v0, l0 = best
    for lag in range(l0 - 12, l0 + 13):
        if lag >= 0:
            r = x[lag:] - y[:n - lag]; ref = x[lag:]
        else:
            r = x[:n + lag] - y[-lag:]; ref = x[:n + lag]
        v = 10 * np.log10((r ** 2).sum() + 1e-20) - 10 * np.log10((ref ** 2).sum() + 1e-20)
        if v < best[0]:
            best = (v, lag)
    return round(float(best[0]), 1), round(1000.0 * best[1] / sr, 2)


def hall_tail(x, sr, s):
    t_drop = s['t0'] + 1.5; t_off = s['t0'] + 3.5

    def db(t0, t1):
        seg = x[int(t0 * sr):int(t1 * sr)]
        return round(10 * np.log10((seg ** 2).mean() + 1e-20), 1)
    return {'pre_drop': db(t_drop - 0.8, t_drop - 0.1), 'after_drop': db(t_drop + 0.3, t_drop + 2.0),
            'after_off': db(t_off, t_off + 1.5)}


base_m = measure(a.base)
xb, sr = load(a.base); xb = mono(xb)
renders = [('BASE', a.base, base_m, xb)]
for o in a.others:
    lab, path = o.split('=', 1)
    x, sr2 = load(path); x = mono(x)
    renders.append((lab, path, measure(path), x))

report = {'base': a.base, 'renders': {}}
cols = ['arr_ms', 'm6_ms', 'hf_db', 'dip_db', 'heard_ioi_sd', 'plat_sd', 'missing']
print('%-8s %-8s ' % ('seg', 'render') + ' '.join('%8s' % c[:8] for c in cols) + '   d_arr(ms) per note   d_plat(dB)   null(dB) lag')
for si, s in enumerate(S['segments']):
    t0 = s['t0'] - 0.1
    t1 = max(t + L for (_, t, L, _) in s['notes']) + 1.2
    bn = {r['seg']: r for r in base_m}.get(si)
    for lab, path, m, x in renders:
        r = {q['seg']: q for q in m}.get(si)
        if r is None:
            continue
        line = '%-8s %-8s ' % (s['kind'][:8], lab[:8]) + ' '.join('%8s' % ('-' if r.get(c) is None else r.get(c)) for c in cols)
        extra = {}
        if lab != 'BASE' and bn is not None:
            da = [None if (p.get('arr_ms') is None or q.get('arr_ms') is None) else q['arr_ms'] - p['arr_ms']
                  for p, q in zip(bn['notes'], r['notes'])]
            dp = [None if (p.get('plat_db') is None or q.get('plat_db') is None) else round(q['plat_db'] - p['plat_db'], 1)
                  for p, q in zip(bn['notes'], r['notes'])]
            nd = null_db(xb, x, sr, t0, t1)
            line += '   %s   %s   %s' % (da, dp, nd)
            extra = {'d_arr': da, 'd_plat': dp, 'null_db': nd[0], 'lag_ms': nd[1]}
        if s['kind'] == 'HALL':
            extra['hall'] = hall_tail(x, sr, s)
            line += '   hall %s' % extra['hall']
        print(line)
        report['renders'].setdefault(lab, {})[s['kind'] + '#%d' % si] = {**{c: r.get(c) for c in cols}, **extra,
                                                                          'notes': r['notes']}
for lab, path, m, x in renders[1:]:
    nd = null_db(xb, x, sr)
    report['renders'][lab]['_file_null_db'] = nd
    print('file null %-8s %s dB (lag %s ms)' % (lab, nd[0], nd[1]))
if a.out:
    json.dump(report, open(a.out, 'w'), indent=0)
