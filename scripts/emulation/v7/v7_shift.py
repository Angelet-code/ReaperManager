"""Pachelbel SSO v7: keep v6's per-note arrival (hand-tuned, sso_v6.md) while the CC11 curve changes (26 nov 2026).

usage: v7_shift.py METRICS_V6.json METRICS_NEW.json OUT_shift.json [--prev PREV_shift.json]
A note whose arrival error (metrics_vs_ref) moved more than 25 ms from v6h gets 0.6 x the difference (<= 30 ms per pass)
added to its extra shift (s earlier). The reference's own late arrivals (notes 7 8 18 27 28 37 38 40) are skipped:
chasing them is what v6 had to undo.
"""
import json, argparse
ap = argparse.ArgumentParser()
ap.add_argument('v6'); ap.add_argument('new'); ap.add_argument('out'); ap.add_argument('--prev', default=None)
a = ap.parse_args()
A = json.load(open(a.v6))['SSO']['per_note']; B = json.load(open(a.new))['SSO']['per_note']
try:
    prev = {k: float(v) for k, v in json.load(open(a.prev)).items()} if a.prev else {}
except FileNotFoundError:
    prev = {}
SKIP = {7, 8, 18, 27, 28, 37, 38, 40, 44}  # 44: the last note flips +-50 ms between renders whatever the shift
sh = dict(prev); moved = {}
for k in A:
    ea, eb = A[k].get('arr_err'), B.get(k, {}).get('arr_err')
    if int(k) in SKIP or ea is None or eb is None or abs(eb - ea) <= 25:
        continue
    d = max(-0.03, min(0.03, 0.6 * (eb - ea) / 1000))
    sh[k] = round(prev.get(k, 0.0) + d, 3); moved[k] = (ea, eb)
json.dump(sh, open(a.out, 'w'))
print('shift', sh, 'moved (v6h, new)', moved)
