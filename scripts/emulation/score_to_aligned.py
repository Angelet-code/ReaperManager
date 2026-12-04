"""Turn a subagent score JSON (parts with qn notes + bars with beat times in a recording) into aligned notes.

usage: score_to_aligned.py SCORE.json OUT.json --beats-key live_beats [--bar-key live_t] [--drop-unison-b]
Note times are interpolated piecewise-linearly between the given beat times (quarter-note beats of each bar,
scaled to the bar's time signature). Divisi 'div 2' lines flagged unison are dropped with --drop-unison-b.
"""
import sys, json, argparse, re
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('score'); ap.add_argument('out')
ap.add_argument('--beats-key', default='live_beats'); ap.add_argument('--bar-key', default='live_t')
ap.add_argument('--drop-unison-b', action='store_true')
ap.add_argument('--end-t', type=float, default=None, help='time of the end of the last bar')
ap.add_argument('--points-key', default=None, help='list of {qn, t} anchors in the score JSON (e.g. attack_times)')
ap.add_argument('--split-chords', type=int, default=0, help='split simultaneous notes of a part into N voices (top first); extra notes dropped')
ap.add_argument('--map', default=None, help='audio_dtw_map.py JSON: convert the resulting times from recording A to B')
a = ap.parse_args()
S = json.load(open(a.score))
qs, ts = [], []
for b in S['bars']:
    num, den = b.get('timesig', [4, 4])
    bar_qn = num * 4 / den
    beats = b.get(a.beats_key)
    if beats:
        step = bar_qn / len(beats)
        for i, bt in enumerate(beats):
            qs.append(b['qn'] + i * step); ts.append(bt)
    elif b.get(a.bar_key) is not None:
        qs.append(b['qn']); ts.append(b[a.bar_key])
if a.points_key:
    for pt in S[a.points_key]:
        qs.append(pt['qn']); ts.append(pt['t'])
last = S['bars'][-1]; num, den = last.get('timesig', [4, 4])
end_q = last['qn'] + num * 4 / den
if a.end_t:
    qs.append(end_q); ts.append(a.end_t)
else:
    k = np.polyfit(qs[-4:], ts[-4:], 1)[0]; qs.append(end_q); ts.append(ts[-1] + k * (end_q - qs[-2]))
qs = np.array(qs); ts = np.array(ts)
o = np.argsort(qs, kind='stable'); qs, ts = qs[o], ts[o]
_, keep = np.unique(qs, return_index=True); qs, ts = qs[keep], ts[keep]
q2t_raw = lambda q: float(np.interp(q, qs, ts, left=ts[0] + (q - qs[0]) * (ts[1] - ts[0]) / (qs[1] - qs[0])))
if a.map:
    MP = json.load(open(a.map)); ma = np.array(MP['a']); mb = np.array(MP['b'])
    q2t = lambda q: float(np.interp(q2t_raw(q), ma, mb))
else:
    q2t = q2t_raw
notes = []
for p in S['parts']:
    nm = p['name']
    short = re.sub(r'\s*div\s*1', 'a', re.sub(r'\s*div\s*2', 'b', nm)).replace(' ', '')
    for n in p['notes']:
        if a.drop_unison_b and re.search(r'div\s*2', nm) and (n.get('unison') or n.get('unis')):
            continue
        t0 = q2t(n['qn']); t1 = q2t(n['qn'] + n['len_qn'])
        notes.append({'part': short, 'qn': n['qn'], 'len_qn': n['len_qn'], 'pitch': n['pitch'], 't': round(t0, 4), 'dur': round(t1 - t0, 4),
                      'slur_id': (f"{short}:{n['slur_id']}" if n.get('slur_id') is not None else None), 'artic': n.get('artic', [])})
if a.split_chords:
    from collections import defaultdict
    groups = defaultdict(list)
    for n in notes:
        groups[(n['part'], n['qn'])].append(n)
    out, dropped = [], 0
    for (part, q), ns in groups.items():
        ns.sort(key=lambda n: -n['pitch'])
        if len(ns) == 1:
            out.append(dict(ns[0], part=part + 'a')); continue
        for k, n in enumerate(ns):
            if k < a.split_chords:
                out.append(dict(n, part=part + 'ab'[k] if a.split_chords <= 2 else part + 'abcd'[k],
                                slur_id=(n['slur_id'] + 'ab'[min(k, 1)]) if n.get('slur_id') else None))
            else:
                dropped += 1
    notes = sorted(out, key=lambda n: (n['t'], -n['pitch']))
    print('split chords: dropped', dropped, 'notes beyond', a.split_chords, 'voices')
json.dump({'score': a.score, 'notes': notes, 'beat_map': {'qn': qs.tolist(), 't': ts.tolist()}}, open(a.out, 'w'))
from collections import Counter
print(len(notes), 'notes', dict(Counter(n['part'] for n in notes)), f't {min(n["t"] for n in notes):.2f}..{max(n["t"]+n["dur"] for n in notes):.2f}')
