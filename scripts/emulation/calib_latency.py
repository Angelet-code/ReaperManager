"""Latency grid: legato pitch-arrival by velocity x interval x dynamics, attack arrival by velocity x dynamics.

usage: calib_latency.py gen INSTRUMENTS.json OUT_DIR
       calib_latency.py measure OUT_DIR RENDER_DIR PREFIX
INSTRUMENTS.json: {"tracks":[{"name","fx":{...},"dyn":cc,"base":{cc:v},"pitch":p}]}
Legato: A (1.3 s) overlapped 60 ms by B (1.2 s). Attack: isolated 1.5 s notes after 1.5 s of silence.
"""
import sys, os, json, re, glob
import numpy as np

IVS = [1, 2, 4, 7, 12, -2, -5]
VELS = [20, 50, 80, 110]
DYNS = [40, 100]
AVELS = [20, 50, 80, 110, 127]
ADYNS = [20, 50, 80, 110]


def gen(cfg, out):
    os.makedirs(out, exist_ok=True)
    build = {'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': []}; sched = {}
    for tr in cfg['tracks']:
        p = tr['pitch']; t = 1.0; notes = []; ccs = [{'beat': 0.0, 'cc': int(c), 'value': v} for c, v in tr.get('base', {}).items()]
        legs = []; atts = []
        for d in DYNS:
            for iv in IVS:
                for v in VELS:
                    ccs.append({'beat': round(t - 0.5, 3), 'cc': tr['dyn'], 'value': d})
                    notes.append({'pitch': p, 'beat': round(t, 3), 'len': 1.36, 'vel': 70})
                    notes.append({'pitch': p + iv, 'beat': round(t + 1.3, 3), 'len': 1.2, 'vel': v})
                    legs.append({'dyn': d, 'iv': iv, 'vel': v, 'tA': t, 'tB': t + 1.3, 'pA': p, 'pB': p + iv}); t += 3.6
        for d in ADYNS:
            for v in AVELS:
                ccs.append({'beat': round(t - 0.8, 3), 'cc': tr['dyn'], 'value': d})
                notes.append({'pitch': p, 'beat': round(t, 3), 'len': 1.5, 'vel': v})
                atts.append({'dyn': d, 'vel': v, 't': t, 'p': p}); t += 3.0
        bars = int(t // 4) + 2
        build['tracks'].append({'name': tr['name'], 'fx': [tr['fx']], 'midi': [{'bar': 1, 'bars': bars, 'name': 'LAT', 'cc_shape': 'square', 'notes': notes, 'cc': sorted(ccs, key=lambda c: c['beat'])}]})
        sched[tr['name']] = {'legs': legs, 'atts': atts, 'bars': bars, 'end': t}
    json.dump(build, open(os.path.join(out, 'build.json'), 'w')); json.dump(sched, open(os.path.join(out, 'schedule.json'), 'w'))
    print({k: (round(v['end']), v['bars']) for k, v in sched.items()})


def measure(out, rdir, prefix):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from audio_tools import load, rms_db, yin, hz_to_midi
    sched = json.load(open(os.path.join(out, 'schedule.json'))); res = {}
    for track, info in sched.items():
        key = re.sub(r'[^A-Za-z0-9]+', '_', track).lower()
        f = [g for g in glob.glob(os.path.join(rdir, '*.wav')) if os.path.basename(g).lower().startswith(prefix.lower()) and key in re.sub(r'[^a-z0-9]+', '_', os.path.basename(g).lower())]
        x, sr = load(f[0], sr_out=44100)
        t, db = rms_db(x, sr); tf, f0, _ = yin(x, sr, fmin=float(os.environ.get('FMIN', 150)), fmax=2500)
        n = min(len(t), len(tf)); t, db = t[:n], db[:n]; m = hz_to_midi(np.where(np.isfinite(f0[:n]), f0[:n], np.nan))
        legs = []
        for L in info['legs']:
            w = (t >= L['tB'] - 0.1) & (t < L['tB'] + 1.0); tt = t[w] - L['tB']; mm = m[w]
            arr = None
            for i in range(len(mm) - 12):
                seg = np.nan_to_num(mm[i:i + 12], nan=-99)
                if np.all(np.abs(seg - L['pB']) < 0.4) or np.all(np.abs(np.abs(seg - L['pB']) - 12) < 0.4):
                    arr = float(tt[i]); break
            legs.append({**{k: L[k] for k in ('dyn', 'iv', 'vel')}, 'arrive_ms': None if arr is None else round(1000 * arr)})
        atts = []
        for A in info['atts']:
            w = (t >= A['t'] - 0.05) & (t < A['t'] + 1.4); tt = t[w] - A['t']; dd = db[w]
            sus = float(np.median(db[(t >= A['t'] + 0.9) & (t < A['t'] + 1.4)]))
            r6 = tt[np.argmax(dd > sus - 6)] if (dd > sus - 6).any() else None
            r3 = tt[np.argmax(dd > sus - 3)] if (dd > sus - 3).any() else None
            atts.append({'dyn': A['dyn'], 'vel': A['vel'], 't_m6_ms': None if r6 is None else round(1000 * float(r6)), 't_m3_ms': None if r3 is None else round(1000 * float(r3)),
                         'peak_over_sus_db': round(float(dd.max() - sus), 1)})
        res[track] = {'legato': legs, 'attack': atts}
        print('==', track)
        for d in DYNS:
            print(f'  legato arrival ms (dyn {d}) rows=interval, cols=vel {VELS}')
            for iv in IVS:
                row = [next(l['arrive_ms'] for l in legs if l['dyn'] == d and l['iv'] == iv and l['vel'] == v) for v in VELS]
                print(f'    {iv:+3d}: ' + ' '.join(f'{(r if r is not None else -1):5d}' for r in row))
        print(f'  attack -6dB ms rows=dyn, cols=vel {AVELS}')
        for d in ADYNS:
            row = [next(a for a in atts if a['dyn'] == d and a['vel'] == v) for v in AVELS]
            print(f'    {d:3d}: ' + ' '.join(f"{(a['t_m6_ms'] if a['t_m6_ms'] is not None else -1):5d}" for a in row) + '   accent dB: ' + ' '.join(f"{a['peak_over_sus_db']:+.1f}" for a in row))
    json.dump(res, open(os.path.join(out, 'latency.json'), 'w'))


if sys.argv[1] == 'gen':
    gen(json.load(open(sys.argv[2])), sys.argv[3])
else:
    measure(sys.argv[2], sys.argv[3], sys.argv[4])
