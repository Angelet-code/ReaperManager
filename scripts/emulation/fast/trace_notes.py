"""Print f0 (cents re. the note, '.' = unvoiced) and level every 10 ms around chosen reference notes, for several audios.

usage: trace_notes.py REF_FEAT.json --notes 21,42,46 NAME=audio.wav [...] [--pre 0.25] [--post 0.40] [--tune-ref 13]
"""
import sys, os, json, argparse
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load, rms_db, yin, hz_to_midi

ap = argparse.ArgumentParser()
ap.add_argument('feat'); ap.add_argument('items', nargs='+')
ap.add_argument('--notes', required=True); ap.add_argument('--pre', type=float, default=0.25); ap.add_argument('--post', type=float, default=0.40)
ap.add_argument('--tune-ref', type=float, default=13.0); ap.add_argument('--step', type=float, default=0.01)
a = ap.parse_args()
rn = json.load(open(a.feat))['notes']
for k in [int(s) for s in a.notes.split(',')]:
    n = rn[k]; prev = rn[k - 1] if k else None
    print(f"--- note {k} pitch {n['pitch']} (prev {prev['pitch'] if prev else None}) t={n['t']:.3f} dur={n['dur']:.3f}")
    for it in a.items:
        name, path = it.split('=', 1)
        tune = a.tune_ref if name.upper().startswith('REF') else 0.0
        T0 = n['t'] - a.pre - 0.1; T1 = n['t'] + a.post + 0.1
        x, sr = load(path, T0, T1)
        t, db = rms_db(x, sr, hop_s=0.005, win_s=0.03); t += T0
        tf, f0, ap_ = yin(x, sr, fmin=180, fmax=2500, hop_s=0.005); tf += T0
        grid = np.arange(n['t'] - a.pre, n['t'] + a.post, a.step)
        ref_db = np.percentile(db[(t >= n['t']) & (t <= n['t'] + a.post)], 85)
        cs = []; ls = []
        for g in grid:
            j = int(np.argmin(np.abs(tf - g)))
            c = 100 * hz_to_midi(f0[j]) - tune - 100 * n['pitch'] if np.isfinite(f0[j]) else None
            cs.append('   .' if c is None else f'{int(round(np.clip(c, -999, 999))):4d}')
            jl = int(np.argmin(np.abs(t - g))); ls.append(f'{int(round(db[jl] - ref_db)):4d}')
        print(f'{name:>6} c ' + ''.join(cs))
        print(f'{"":>6} dB' + ''.join(ls))
    print('        t ' + ''.join(f'{int(round(1000 * (g - n["t"]))):4d}' for g in np.arange(n['t'] - a.pre, n['t'] + a.post, a.step)))
