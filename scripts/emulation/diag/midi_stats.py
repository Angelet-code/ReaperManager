"""Per-note MIDI table for one track of rpp_midi.py output: velocity, overlap, CC values at onset / inside the sounding window.

usage: midi_stats.py RPP_MIDI.json TRACK REF_FEAT.json [PLAN.json] [--csv OUT.csv]
Sounding window of note k = reference time [t_k, t_k + dur_k] (the generator shifts note-ons earlier so the sound lands there).
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('midi'); ap.add_argument('track'); ap.add_argument('feat'); ap.add_argument('plan', nargs='?')
ap.add_argument('--csv'); ap.add_argument('--json')
a = ap.parse_args()
it = json.load(open(a.midi))[a.track]['items'][0]
rn = json.load(open(a.feat))['notes']
plan = json.load(open(a.plan))['plan'] if a.plan else None
notes = it['notes']
assert len(notes) == len(rn), (len(notes), len(rn))


def series(cc):
    p = it['cc'].get(str(cc), [])
    return np.array([q[0] for q in p]), np.array([q[1] for q in p], float)


def val_at(ts, vs, t):
    if len(ts) == 0:
        return np.nan
    j = np.searchsorted(ts, t, side='right') - 1
    return vs[max(j, 0)] if j >= 0 else np.nan


def in_win(ts, vs, t0, t1):
    """values in force during [t0, t1]: the one at t0 plus every point inside."""
    if len(ts) == 0:
        return np.array([np.nan])
    w = (ts > t0) & (ts <= t1)
    return np.concatenate([[val_at(ts, vs, t0)], vs[w]])


S = {c: series(c) for c in (1, 11, 21, 7, 14)}
rows = []
for k, (n, r) in enumerate(zip(notes, rn)):
    prev = notes[k - 1] if k else None
    ov = None if prev is None else round(prev['t'] + prev['len'] - n['t'], 3)  # >0 overlap, <0 gap
    s0 = r['t']; s1 = r['t'] + r['dur']
    if k + 1 < len(rn):
        s1 = min(s1, rn[k + 1]['t'])
    row = {'i': k, 'pitch': n['pitch'], 'on': n['t'], 'len': n['len'], 'vel': n['vel'], 'overlap': ov,
           'kind': plan[k]['kind'] if plan else None, 'snd_t': s0, 'snd_end': s1}
    for c, (ts, vs) in S.items():
        if len(ts) == 0:
            continue
        w = in_win(ts, vs, s0, s1)
        tw = np.linspace(s0, s1, 50); wv = np.array([val_at(ts, vs, x) for x in tw])
        pts = vs[(ts > s0) & (ts <= s1)]
        steps = np.abs(np.diff(np.concatenate([[val_at(ts, vs, s0)], pts]))) if len(pts) else np.array([0.0])
        row[f'cc{c}_on'] = val_at(ts, vs, n['t'])
        row[f'cc{c}_snd'] = val_at(ts, vs, s0 + 0.02)
        row[f'cc{c}_mean'] = round(float(np.mean(wv)), 1)
        row[f'cc{c}_min'] = float(np.min(w)); row[f'cc{c}_max'] = float(np.max(w))
        row[f'cc{c}_maxstep'] = float(steps.max())
        row[f'cc{c}_npts'] = int(len(pts))
    rows.append(row)
for k in range(1, len(rows)):
    for c in (1, 11, 21):
        if f'cc{c}_mean' in rows[k]:
            rows[k][f'cc{c}_jump'] = round(rows[k][f'cc{c}_mean'] - rows[k - 1][f'cc{c}_mean'], 1)
if a.json:
    json.dump(rows, open(a.json, 'w'))
if a.csv:
    import csv
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(a.csv, 'w', newline='') as f:
        w = csv.DictWriter(f, keys); w.writeheader(); w.writerows(rows)
# summary
vel = np.array([r['vel'] for r in rows]); ov = np.array([np.nan if r['overlap'] is None else r['overlap'] for r in rows])
print(a.track, 'notes', len(rows), 'vel counts', dict(zip(*np.unique(vel, return_counts=True))))
print(' overlap s: min %.3f p10 %.3f median %.3f max %.3f; gaps<0.03 (not legato, tight): %d' % (np.nanmin(ov), np.nanpercentile(ov, 10), np.nanmedian(ov), np.nanmax(ov), int(np.nansum((ov < 0) & (ov > -0.03)))))
for c in (1, 11, 21):
    if f'cc{c}_mean' not in rows[0]:
        continue
    m = np.array([r[f'cc{c}_mean'] for r in rows]); j = np.array([r.get(f'cc{c}_jump', np.nan) for r in rows])
    rng = np.array([r[f'cc{c}_max'] - r[f'cc{c}_min'] for r in rows]); st = np.array([r[f'cc{c}_maxstep'] for r in rows])
    print(f' CC{c}: note-mean p5 {np.percentile(m,5):.0f} p50 {np.median(m):.0f} p95 {np.percentile(m,95):.0f}; |jump between notes| median {np.nanmedian(np.abs(j)):.1f} p90 {np.nanpercentile(np.abs(j),90):.1f} max {np.nanmax(np.abs(j)):.0f}; range inside note median {np.median(rng):.0f} max {rng.max():.0f}; max single step {st.max():.0f}')
