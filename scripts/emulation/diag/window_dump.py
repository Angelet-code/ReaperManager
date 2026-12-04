"""Print a time window: render level (and reference level), CC1/CC11/CC21 in force and note events, every STEP s.

usage: window_dump.py REN_FEAT.json REF_FEAT.json RPP_MIDI.json TRACK T0 T1 [--step 0.02]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('ren'); ap.add_argument('ref'); ap.add_argument('midi'); ap.add_argument('track')
ap.add_argument('t0', type=float); ap.add_argument('t1', type=float); ap.add_argument('--step', type=float, default=0.02)
a = ap.parse_args()
X = json.load(open(a.ren)); R = json.load(open(a.ref)); it = json.load(open(a.midi))[a.track]['items'][0]
tx = np.array(X['frames']['t']); dx = np.array(X['frames']['db']); tr = np.array(R['frames']['t']); dr = np.array(R['frames']['db'])
cx = np.array([np.nan if v is None else v for v in X['frames']['cents']], float)


def cc(num, t):
    p = it['cc'].get(str(num))
    if not p:
        return np.nan
    ts = [q[0] for q in p]; j = np.searchsorted(ts, t, side='right') - 1
    return p[max(j, 0)][1] if j >= 0 else np.nan


ev = []
for n in it['notes']:
    ev.append((n['t'], f"ON  p{n['pitch']} v{n['vel']}")); ev.append((n['t'] + n['len'], f"off p{n['pitch']}"))
for n in R['notes']:
    ev.append((n['t'], f"REF note p{n['pitch']}"))
ev.sort()
print('   t     ren_dB  ref_dB  cents  CC1 CC11 CC21  events')
for t in np.arange(a.t0, a.t1, a.step):
    e = [s for (te, s) in ev if t - a.step / 2 <= te < t + a.step / 2]
    i = np.argmin(np.abs(tx - t)); j = np.argmin(np.abs(tr - t))
    print(f'{t:7.2f}  {dx[i]:6.1f}  {dr[j]:6.1f}  {cx[i]:5.0f}  {cc(1,t):3.0f} {cc(11,t):4.0f} {cc(21,t):4.0f}  {"; ".join(e)}')
