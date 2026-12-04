"""Note-by-note attack shape of renders against the reference (user feedback 25 nov: "the MIDI attacks are much
longer than the reference's"). sso_v4.md section 5.

usage: attack_profile.py FEAT.json OUT.json NAME=audio.wav [...] [--t0 S --t1 S] [--win 0.02]
Per reference note k (onset t_k, next onset t_k1):
  body_db   p85 of the 20 ms RMS level in [t_k, t_k1 - 0.02] (the note's "cuerpo")
  trough    lowest level in [t_k - 0.15, t_k + 0.10] (the junction with the previous note, or the silence floor),
            time trough_ms re t_k and depth trough_rel = trough - body (dB, floored at -40)
  t6_ms / t3_ms   first time after the trough at which the level reaches body - 6 / body - 3 dB (ms re t_k)
  rise15_ms -15 dB -> -3 dB of the body (from the last time under -15 dB, or the trough), the bow-attack target <= 80 ms
  rise_ms   10 -> 90 % of the body amplitude (-20 dB -> -0.9 dB), from the last time under -20 dB (or the trough
            when the junction never falls that low) to the first time over -0.9 dB
  slope50   dB gained in the first 50 ms after the trough
Renders are in project time = reference time (60 BPM). Prints medians per render and the notes whose -3 dB time is
furthest behind the reference.
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db

ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('out'); ap.add_argument('items', nargs='+')
ap.add_argument('--t0', type=float, default=None); ap.add_argument('--t1', type=float, default=None)
ap.add_argument('--win', type=float, default=0.02); ap.add_argument('--hop', type=float, default=0.002)
a = ap.parse_args()
rn = json.load(open(a.feat))['notes']
sel = [k for k, n in enumerate(rn) if (a.t0 is None or n['t'] >= a.t0) and (a.t1 is None or n['t'] < a.t1)]


def analyse(path):
    T0 = max(0.0, rn[sel[0]]['t'] - 1.0); T1 = rn[sel[-1]]['t'] + rn[sel[-1]]['dur'] + 1.0
    x, sr = load(path, T0, T1)
    t, db = rms_db(x, sr, hop_s=a.hop, win_s=a.win); t = t + T0
    res = {}
    for k in sel:
        n = rn[k]; tk = n['t']
        tk1 = rn[k + 1]['t'] if k + 1 < len(rn) else tk + n['dur']
        wb = (t >= tk) & (t <= max(tk + 0.04, tk1 - 0.02))
        body = float(np.percentile(db[wb], 85))
        wt = (t >= tk - 0.15) & (t <= tk + min(0.10, 0.5 * (tk1 - tk)))
        jt = np.where(wt)[0][int(np.argmin(db[wt]))]
        trough = max(float(db[jt]), body - 40)
        after = np.arange(jt, len(t))
        after = after[t[after] <= tk1 + 0.3]

        def first(th):
            j = after[db[after] >= th]
            return float(t[j[0]]) if len(j) else None
        t6, t3, t90 = first(body - 6), first(body - 3), first(body - 0.92)
        if t90 is not None:
            under = np.where((t >= t[jt]) & (t <= t90) & (db <= body - 20))[0]
            t10 = float(t[under[-1]]) if len(under) else float(t[jt])
        r15 = None
        if t3 is not None:
            u15 = np.where((t >= t[jt]) & (t <= t3) & (db <= body - 15))[0]
            r15 = round(1000 * (t3 - (float(t[u15[-1]]) if len(u15) else float(t[jt]))))
        jj = min(len(t) - 1, jt + int(round(0.05 / a.hop)))
        res[k] = {'body_db': round(body, 1), 'trough_ms': round(1000 * (t[jt] - tk)), 'trough_rel': round(trough - body, 1),
                  't6_ms': None if t6 is None else round(1000 * (t6 - tk)), 't3_ms': None if t3 is None else round(1000 * (t3 - tk)),
                  'rise_ms': None if t90 is None else round(1000 * (t90 - t10)), 'rise15_ms': r15,
                  'slope50': round(float(db[jj] - db[jt]), 1)}
    return res


out = {}
for it in a.items:
    name, path = it.split('=', 1)
    out[name] = analyse(path)
json.dump(out, open(a.out, 'w'), indent=0)
names = list(out); ref = names[0]
print(f"{'':>10} {'t-6 ms':>7} {'t-3 ms':>7} {'-15>-3':>7} {'10-90 ms':>9} {'+dB 50ms':>9} {'trough':>7} {'n>80':>5}  (medians; ref = {ref})")
for nm in names:
    col = lambda key: [v[key] for v in out[nm].values() if v[key] is not None]
    print(f"{nm:>10} {np.median(col('t6_ms')):7.0f} {np.median(col('t3_ms')):7.0f} {np.median(col('rise15_ms')):7.0f} {np.median(col('rise_ms')):9.0f} "
          f"{np.median(col('slope50')):9.1f} {np.median(col('trough_rel')):7.1f} {sum(1 for v in col('rise15_ms') if v > 80):5d}")
for nm in names[1:]:
    d = [(k, out[nm][k]['t3_ms'] - out[ref][k]['t3_ms']) for k in sel
         if out[nm][k]['t3_ms'] is not None and out[ref][k]['t3_ms'] is not None]
    dd = np.array([v for _, v in d])
    print(f"{nm}: t-3 dB behind the ref: median {np.median(dd):+.0f} ms, p90 {np.percentile(dd, 90):+.0f}, "
          f"> +100 ms in {int((dd > 100).sum())} of {len(dd)}; worst: " + ', '.join(f'{k}:{v:+d}' for k, v in sorted(d, key=lambda q: -q[1])[:8]))
