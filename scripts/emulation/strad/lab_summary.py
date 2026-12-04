"""One line per lab test (the second note of each pair, or the whole run for multi-note groups), from one or more
sched_pitch.py outputs of the same batch (repeated renders side by side).

usage: lab_summary.py PITCH1.json [PITCH2.json ...] [--prefix L1]
"""
import sys, json, argparse
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument('files', nargs='+'); ap.add_argument('--prefix', default='')
a = ap.parse_args()
runs = [json.load(open(f)) for f in a.files]
groups = []
for o in runs[0]:
    if o['group'] not in groups and o['group'].startswith(a.prefix):
        groups.append(o['group'])


def f(v, w=5):
    return f'{"-":>{w}s}' if v is None or (isinstance(v, float) and not np.isfinite(v)) else f'{v:>{w}.0f}' if isinstance(v, (int, float)) and abs(v) >= 10 else f'{v:>{w}}'


print(f'{"test":32s} | ' + ' | '.join('arr slide rise   sep   acc' for _ in runs))
for g in groups:
    rows = []
    for r in runs:
        ns = [o for o in r if o['group'] == g]
        if len(ns) == 2:
            o = ns[1]
            rows.append(f"{f(o['arr_ms'])} {f(o['slide_ms'])} {f(o['rise_ms'])} {f(o['sep_db'])} {f(o['acc_db'])}")
        else:
            A = lambda k: np.array([np.nan if o[k] is None else o[k] for o in ns[1:]], float)
            ar, sl, ok, sp = A('arr_ms'), A('slide_ms'), A('ok_share'), A('sep_db')
            rows.append(f"arr {np.nanmedian(ar):.0f}/p90 {np.nanpercentile(ar, 90):.0f} miss {int(np.isnan(ar).sum())} slide>=40 {int(np.nansum(sl >= 40))} ok {np.nanmedian(ok):.2f} sep {np.nanmedian(sp):.1f}")
    print(f'{g:32s} | ' + ' | '.join(rows))
