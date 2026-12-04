"""How far the dynamics CC at the start (first 120 ms of the sound) and at the end (last 180 ms before the next
reference onset) of each note departs from the CC of the note's body. Big values = the CC of the neighbouring
note leaks into this one (correction smoothing + the note-on shift applied to the CC curve).

usage: cc_edges.py RPP_MIDI.json TRACK REF_FEAT.json [--cc 1] [--thr 25]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('midi'); ap.add_argument('track'); ap.add_argument('feat'); ap.add_argument('--cc', type=int, default=1); ap.add_argument('--thr', type=float, default=25)
a = ap.parse_args()
it = json.load(open(a.midi))[a.track]['items'][0]; R = json.load(open(a.feat))['notes']
p = it['cc'][str(a.cc)]; ts = np.array([q[0] for q in p]); vs = np.array([q[1] for q in p], float)
val = lambda t: vs[np.clip(np.searchsorted(ts, t, side='right') - 1, 0, len(vs) - 1)]
st, en, rows = [], [], []
for k, n in enumerate(R):
    e = min(n['t'] + n['dur'], R[k + 1]['t'] if k + 1 < len(R) else 1e9)
    if e - n['t'] < 0.45:
        continue
    body = np.median(val(np.linspace(n['t'] + 0.15, e - 0.2, 40)))
    s = val(np.linspace(n['t'], n['t'] + 0.12, 8)); z = val(np.linspace(e - 0.18, e, 8))
    ds = s[np.argmax(np.abs(s - body))] - body; dz = z[np.argmax(np.abs(z - body))] - body
    st.append(ds); en.append(dz); rows.append((k, n['t'], body, ds, dz))
st = np.array(st); en = np.array(en)
print(f'{a.track} CC{a.cc}: notes >= 0.45 s: {len(st)}; start departs >= {a.thr:.0f}: {np.sum(np.abs(st) >= a.thr)}; end departs >= {a.thr:.0f}: {np.sum(np.abs(en) >= a.thr)}; median |start| {np.median(np.abs(st)):.0f} |end| {np.median(np.abs(en)):.0f}')
worst = sorted(rows, key=lambda r: -max(abs(r[3]), abs(r[4])))[:6]
for k, t, b, ds, dz in worst:
    print(f'   note {k:3d} t {t:6.2f}: body CC{a.cc} {b:4.0f}, start {ds:+4.0f}, end {dz:+4.0f}')
