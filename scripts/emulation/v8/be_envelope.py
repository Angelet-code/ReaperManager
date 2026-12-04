"""Bow Emph. as a track envelope from a take's CC lane (26 nov 2026). lab8b: Kontakt follows a track envelope on
'Bow Emph.' note by note even 0.03 s before the note-on, but the same values through REAPER parameter modulation
(link_fx_param_cc, MIDI link) were applied erratically (the same notes failed in every render, also 0.7 s ahead).
So the take keeps its CC lane (the musical intent) and this script mirrors it into the track envelope.
usage: be_envelope.py BUILD_OR_TAKE.json TRACK OUT_CMD.json [--cc 90] [--zero] [--bars 13] [--sec-per-bar 4]
--zero writes an all-off envelope (for takes without Bow Emph.). Send OUT_CMD.json with reaper-manager.js send.
"""
import json, argparse
ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('track'); ap.add_argument('out')
ap.add_argument('--cc', type=int, default=90); ap.add_argument('--zero', action='store_true')
ap.add_argument('--bars', type=float, default=13); ap.add_argument('--sec-per-bar', type=float, default=4.0)
a = ap.parse_args()
d = json.load(open(a.src))
item = d['item'] if 'item' in d else (d['midi'][0] if 'midi' in d else d)
pts = [[1.0, 0.0, 1]]
last = 0
if not a.zero:
    for c in sorted((c for c in item['cc'] if c.get('cc') == a.cc), key=lambda c: c['beat']):
        v = 1.0 if c['value'] >= 64 else 0.0
        if v != last:
            pts.append([round(1 + c['beat'] / a.sec_per_bar, 6), v, 1]); last = v
pts.append([1 + a.bars, 0.0, 1])
json.dump({'type': 'write_envelope', 'track': a.track, 'fx': 0, 'param': 'Bow Emph.', 'points': pts}, open(a.out, 'w'))
print('envelope points', len(pts), [p for p in pts if p[1] > 0][:8])
