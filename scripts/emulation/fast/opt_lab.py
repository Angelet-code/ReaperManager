"""Micro-tests for the hidden options of the SSO Performance patches (60 BPM, 1 beat = 1 s). 25 nov 2026.

usage:
  opt_lab.py O OUT_DIR [--track NAME]          option batch (same MIDI rendered once per option setting)
  opt_lab.py P OUT_DIR --src PLAN.json --from S --to E [--track NAME]
                                               an excerpt of a perform_sso.py plan (realtime vs offline test)
Writes OUT_DIR/<B>_replace.json (replace_midi) and OUT_DIR/<B>_schedule.json (read by fast_lab_measure.py).
Segment conventions as fast_lab.py: CC1/CC11/CC21 re-sent 0.5 s before each segment, >= 1.4 s of silence after it.

Batch O (figure D5 C#5 B4 A4 B4 C#5 = 74 73 71 69 71 73, CC1 60, CC11 100, CC21 100, velocity 60):
  L055/L025/L015  legato (overlap 60 ms) at IOI 0.55 / 0.25 / 0.15
  D055/D025/D015  the same, separated by a 0.08 s gap
  REP055/REP025   four repeated D5, gap 0.08
  LEAPL / LEAPD   D5 -> B3 (-15 st) legato / separated
  TRILL           B4 A4 x3 + B4, legato, IOI 0.15 (Trillable legato)
  GAP040/050/060  the figure at IOI 0.55 with a 40 / 50 / 60 ms gap (script 'Legato overlap' = 55 ms)
  HALL            one 3.5 s D5, CC1 100 dropped to 10 in 0.15 s at +1.5 s (Hall trigger)
"""
import json, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument('batch'); ap.add_argument('out')
ap.add_argument('--track', default='SVN FAST')
ap.add_argument('--src'); ap.add_argument('--from', dest='t_from', type=float); ap.add_argument('--to', dest='t_to', type=float)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
FIG = [74, 73, 71, 69, 71, 73]
segs = []
T = [1.0]


def seg(kind, notes, ccs=(), base=None, gap=1.4, **meta):
    t0 = T[0]
    b = {1: 60, 11: 100, 21: 100}
    b.update(base or {})
    cc_abs = [(t0 - 0.5, c, v) for c, v in b.items()] + [(t0 + tr, c, v) for (tr, c, v) in ccs]
    n_abs = [(p, t0 + tr, L, v) for (p, tr, L, v) in notes]
    end = max(t + L for (_, t, L, _) in n_abs)
    segs.append({'kind': kind, 't0': t0, 'notes': n_abs, 'cc': cc_abs, 'base': b, **meta})
    T[0] = round(end + gap + 0.5, 3)
    return segs[-1]


def legato(ioi, vel=60, overlap=0.06, fig=FIG, first_vel=30, last_len=1.0):
    return [(p, k * ioi, last_len if k == len(fig) - 1 else ioi + overlap, first_vel if k == 0 else vel)
            for k, p in enumerate(fig)]


def detached(ioi, gap, vel=60, fig=FIG, last_len=1.0):
    return [(p, k * ioi, last_len if k == len(fig) - 1 else round(ioi - gap, 4), vel) for k, p in enumerate(fig)]


notes, ccs = [], []
if a.batch == 'O':
    for ioi in (0.55, 0.25, 0.15):
        seg('L%03d' % round(ioi * 100), legato(ioi), ioi=ioi, art='legato')
    for ioi in (0.55, 0.25, 0.15):
        seg('D%03d' % round(ioi * 100), detached(ioi, 0.08), ioi=ioi, gap_s=0.08, art='detached')
    for ioi in (0.55, 0.25):
        seg('REP%03d' % round(ioi * 100), detached(ioi, 0.08, fig=[74, 74, 74, 74]), ioi=ioi, gap_s=0.08, art='repeat')
    seg('LEAPL', legato(0.55, fig=[74, 59]), ioi=0.55, art='legato', fig=[74, 59])
    seg('LEAPD', detached(0.55, 0.08, fig=[74, 59]), ioi=0.55, gap_s=0.08, art='detached', fig=[74, 59])
    seg('TRILL', legato(0.15, fig=[71, 69, 71, 69, 71, 69, 71]), ioi=0.15, art='legato')
    for g in (0.04, 0.05, 0.06):
        seg('GAP%03d' % round(g * 1000), detached(0.55, g), ioi=0.55, gap_s=g, art='detached')
    seg('HALL', [(74, 0.0, 3.5, 30)], [(1.5, 1, 100), (1.55, 1, 70), (1.6, 1, 40), (1.65, 1, 10), (3.6, 1, 100)],
        base={1: 100}, ioi=3.5, art='long', gap=2.5)
    for s in segs:
        for (p, t, L, v) in s['notes']:
            notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
        for (t, c, v) in s['cc']:
            ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
    ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
elif a.batch in ('S', 'Q'):
    if a.batch == 'S':
        # speed sweep around the script's speed classes (115 / 350 ms between note-ons) and the CC119 curve
        for ioi in (0.09, 0.105, 0.125, 0.15, 0.18, 0.22, 0.26, 0.30, 0.33, 0.37, 0.45, 0.55, 0.70):
            seg('S%03d' % round(ioi * 1000), legato(ioi), ioi=ioi, art='legato')
    else:
        # legato at low dynamics / senza vibrato (transitions are recorded ff with vibrato only)
        for ioi in (0.55, 0.25):
            for cc1 in (30, 45, 60, 90):
                seg('Q%03d_c%d' % (round(ioi * 100), cc1), legato(ioi), base={1: cc1}, ioi=ioi, cc1=cc1, art='legato')
            for cc1 in (40, 60):
                seg('Q%03d_c%ds' % (round(ioi * 100), cc1), legato(ioi), base={1: cc1, 21: 30}, ioi=ioi, cc1=cc1,
                    vib='senza', art='legato')
        # the same notes played as separate attacks (no transition samples) as the reference timbre
        for cc1 in (30, 60):
            seg('QATT_c%d' % cc1, detached(0.55, 0.15), base={1: cc1}, ioi=0.55, cc1=cc1, gap_s=0.15, art='detached')
    for s in segs:
        for (p, t, L, v) in s['notes']:
            notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
        for (t, c, v) in s['cc']:
            ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
    ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
elif a.batch == 'T':
    # trumpet (Trumpet Solo - Total Performance): Legato overlap 50 ms, trill logic on (Leg. Trill Vel. 127,
    # Trill Lmt 200 ms), speed CC119. Figure Bb4 A4 G4 F4 G4 A4.
    FT = [70, 69, 67, 65, 67, 69]
    for ioi in (0.55, 0.25, 0.15):
        seg('TL%03d' % round(ioi * 100), legato(ioi, fig=FT), ioi=ioi, art='legato')
    for g in (0.04, 0.045, 0.055, 0.08):
        seg('TGAP%03d' % round(g * 1000), detached(0.55, g, fig=FT), ioi=0.55, gap_s=g, art='detached')
    TR = [67, 65, 67, 65, 67, 65, 67, 65, 67]
    for ioi, v in ((0.15, 60), (0.15, 127), (0.12, 60), (0.55, 127), (0.55, 100)):
        seg('TTR%03d_v%d' % (round(ioi * 100), v), legato(ioi, vel=v, fig=TR), ioi=ioi, vel=v, art='legato')
    for ioi in (0.12, 0.18, 0.25, 0.35, 0.45, 0.70):
        seg('TS%03d' % round(ioi * 1000), legato(ioi, fig=FT), ioi=ioi, art='legato')
    for s in segs:
        for (p, t, L, v) in s['notes']:
            notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
        for (t, c, v) in s['cc']:
            ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
    ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
elif a.batch == 'P':
    src = json.load(open(a.src))
    item = src['item'] if 'item' in src else src['midi'][0]
    shift = 1.0 - a.t_from
    last = {}
    for c in sorted(item['cc'], key=lambda c: c['beat']):
        if c['beat'] < a.t_from:
            last[c['cc']] = c['value']
    for c, v in last.items():
        ccs.append({'beat': 0.5, 'cc': c, 'value': v})
    for c in item['cc']:
        if a.t_from <= c['beat'] < a.t_to + 1.5:
            ccs.append({'beat': round(c['beat'] + shift, 4), 'cc': c['cc'], 'value': c['value']})
    sel = [n for n in item['notes'] if a.t_from <= n['beat'] < a.t_to]
    for n in sel:
        notes.append({**n, 'beat': round(n['beat'] + shift, 4)})
    n_abs = [(n['pitch'], n['beat'], n['len'], n['vel']) for n in notes]
    segs.append({'kind': 'excerpt', 't0': 1.0, 'notes': n_abs, 'cc': [], 'base': {}, 'src': a.src,
                 'from': a.t_from, 'to': a.t_to})
    T[0] = max(t + L for (_, t, L, _) in n_abs) + 2.0
else:
    raise SystemExit('unknown batch')

ccs.sort(key=lambda c: c['beat'])
end = T[0] + 1
bars = int(end // 4) + 2
item = {'bar': 1, 'bars': bars, 'name': f'OPT {a.batch}', 'cc_shape': 'square', 'notes': notes, 'cc': ccs}
json.dump({'type': 'replace_midi', 'track': a.track, 'midi': [item]}, open(os.path.join(a.out, f'{a.batch}_replace.json'), 'w'))
json.dump({'track': a.track, 'batch': a.batch, 'end': end, 'bars': bars, 'segments': segs},
          open(os.path.join(a.out, f'{a.batch}_schedule.json'), 'w'), indent=0)
print(a.batch, 'segments', len(segs), 'end %.1f s' % end, 'bars', bars, 'notes', len(notes), 'cc', len(ccs))
