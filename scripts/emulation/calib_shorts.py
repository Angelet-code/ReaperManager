"""Calibration of fast detached notes (16ths at IOI 0.1 s): velocity x length-ratio x dyn CC.

usage: calib_shorts.py gen ARTICS.json OUT_DIR      -> build.json + schedule.json
       calib_shorts.py measure OUT_DIR RENDER_DIR PREFIX
ARTICS.json: {"tracks":[{"name","fx":{patch},"ks":key|null,"dyn":cc,"expr":cc|null,"base":{cc:v}}]}
"""
import sys, os, json, re, glob
import numpy as np

VELS = [30, 50, 70, 90, 110, 127]
RATIOS = [0.5, 0.8, 1.0]
IOI = 0.1
PAT = [74, 73, 71, 69, 71, 73, 74, 76]


def gen(cfg, out):
    os.makedirs(out, exist_ok=True)
    build = {'type': 'build_beat', 'tempo': 60, 'timesig': [4, 4], 'tracks': []}
    sched = {}
    for tr in cfg['tracks']:
        t = 1.0; notes = []; ccs = []; groups = []
        if tr.get('ks') is not None:
            notes.append({'pitch': tr['ks'], 'beat': 0.2, 'len': 0.1, 'vel': 100})
        for c, v in tr.get('base', {}).items():
            ccs.append({'beat': 0.0, 'cc': int(c), 'value': v})
        combos = [(v, r, tr.get('dyn_default', 90)) for r in RATIOS for v in VELS] + [(90, 0.8, d) for d in (40, 60, 110)]
        for (v, r, d) in combos:
            ccs.append({'beat': round(t - 0.3, 3), 'cc': tr['dyn'], 'value': d})
            g = {'vel': v, 'ratio': r, 'dyn': d, 'notes': []}
            for k, p in enumerate(PAT):
                on = t + k * IOI
                notes.append({'pitch': p, 'beat': round(on, 4), 'len': round(IOI * r, 4), 'vel': v})
                g['notes'].append([p, on, IOI * r])
            groups.append(g); t += len(PAT) * IOI + 0.6
        bars = int(t // 4) + 2
        build['tracks'].append({'name': tr['name'], 'fx': [tr['fx']], 'midi': [{'bar': 1, 'bars': bars, 'name': 'SHORTS', 'cc_shape': 'square', 'notes': notes, 'cc': sorted(ccs, key=lambda c: c['beat'])}]})
        sched[tr['name']] = {'groups': groups, 'end': t, 'bars': bars}
    json.dump(build, open(os.path.join(out, 'build.json'), 'w'))
    json.dump(sched, open(os.path.join(out, 'schedule.json'), 'w'))
    print({k: (round(v['end'], 1), v['bars']) for k, v in sched.items()})


def measure(out, rdir, prefix):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from audio_tools import load, rms_db
    sched = json.load(open(os.path.join(out, 'schedule.json')))
    res = {}
    for track, info in sched.items():
        key = re.sub(r'[^A-Za-z0-9]+', '_', track).lower()
        f = [g for g in glob.glob(os.path.join(rdir, '*.wav')) if os.path.basename(g).lower().startswith(prefix.lower()) and key in re.sub(r'[^a-z0-9]+', '_', os.path.basename(g).lower())]
        if not f:
            print('missing', track); continue
        x, sr = load(f[0], sr_out=44100)
        t, db = rms_db(x, sr, win_s=0.02)
        rows = []
        for g in info['groups']:
            pk = []; lat = []; dips = []
            for (p, on, L) in g['notes']:
                w = (t >= on - 0.01) & (t < on + IOI)
                seg = db[w]; tt = t[w]
                pk.append(float(seg.max())); lat.append(float(tt[np.argmax(seg > seg.max() - 6)] - on))
            for k in range(1, len(g['notes'])):
                on = g['notes'][k][1]
                w = (t >= on - 0.05) & (t < on + 0.03)
                dips.append(float(db[w].min() - (pk[k - 1] + pk[k]) / 2))
            rows.append({'vel': g['vel'], 'ratio': g['ratio'], 'dyn': g['dyn'], 'peak_db': round(float(np.median(pk)), 2),
                         'peak_spread': round(float(np.std(pk)), 2), 'dip_db': round(float(np.median(dips)), 2), 'lat_ms': round(1000 * float(np.median(lat)))})
        res[track] = rows
        print('==', track)
        for r in rows:
            print(f"  v{r['vel']:3d} r{r['ratio']} dyn{r['dyn']:3d}: peak {r['peak_db']:6.1f} ±{r['peak_spread']:.1f}  dip {r['dip_db']:5.1f}  lat {r['lat_ms']}")
    json.dump(res, open(os.path.join(out, 'shorts_calib.json'), 'w'))


if sys.argv[1] == 'gen':
    gen(json.load(open(sys.argv[2])), sys.argv[3])
else:
    measure(sys.argv[2], sys.argv[3], sys.argv[4])
