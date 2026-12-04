"""Offline layering test: a Performance legato segment + an All-techniques short segment shifted and attenuated.

usage: layer_sim.py F_SCHEDULE F_AUDIO F_SEG S_SCHEDULE S_AUDIO S_SEG OUT_DIR [--lead 0.11] [--gains -6,-12,-18]
The short layer's note k is placed at (legato note-on k + lead): with legato note-ons anticipated 0.145 s and shorts
0.035 s, lead = 0.11 puts the short's attack at the written (reference) time. Writes mixed WAVs + a schedule with the
legato notes, measures them with fast_lab_measure.py and prints the summary.
"""
import sys, os, json, argparse, subprocess
import numpy as np
import soundfile as sf
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from audio_tools import load

ap = argparse.ArgumentParser()
ap.add_argument('fs'); ap.add_argument('fa'); ap.add_argument('fseg', type=int)
ap.add_argument('ss'); ap.add_argument('sa'); ap.add_argument('sseg', type=int); ap.add_argument('out')
ap.add_argument('--lead', type=float, default=0.11); ap.add_argument('--gains', default='-6,-12,-18')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
F = json.load(open(a.fs))['segments'][a.fseg]; Sg = json.load(open(a.ss))['segments'][a.sseg]
t0f = F['t0']; t0s = Sg['t0']
dur = max(n[1] + n[2] for n in F['notes']) - t0f + 2.0
xf, sr = load(a.fa, t0f - 0.6, t0f + dur, mono=False)
xs, _ = load(a.sa, t0s - 0.6 - a.lead, t0s + dur - a.lead, mono=False)
n = min(len(xf), len(xs)); xf = xf[:n]; xs = xs[:n]
sched = {'segments': []}
here = os.path.dirname(os.path.abspath(__file__))
for g in [None] + [float(v) for v in a.gains.split(',')]:
    mix = xf if g is None else xf + xs * 10 ** (g / 20)
    name = 'legato' if g is None else f'layer{int(g)}'
    p = os.path.join(a.out, f'{name}.wav'); sf.write(p, mix, sr)
    seg = {'kind': name, 't0': 0.6, 'notes': [[q[0], q[1] - t0f + 0.6, q[2], q[3]] for q in F['notes']], 'cc': [], 'base': {},
           'art': name, 'ioi': F.get('ioi'), 'vel': F.get('vel')}
    json.dump({'segments': [seg]}, open(os.path.join(a.out, f'{name}_sched.json'), 'w'))
    r = subprocess.run([sys.executable, os.path.join(here, 'fast_lab_measure.py'), os.path.join(a.out, f'{name}_sched.json'), p,
                        os.path.join(a.out, f'{name}_meas.json'), '--quiet'], capture_output=True, text=True)
    m = json.load(open(os.path.join(a.out, f'{name}_meas.json')))[0]
    print(f'{name:9}', 'arr', [q.get('arr_ms') for q in m['notes']][1:], 'hf', m['hf_db'], 'm6', m['m6_ms'], 'ghost', m['ghost'],
          'ok', m['ok_frac'], 'dip', m['dip_db'], 'plat', m['plat_med'])
