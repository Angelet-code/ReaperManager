"""Micro-test MIDI for SSO Trumpet Solo - Total Performance (60 BPM 4/4, 1 beat = 1 s). 2-3 note fragments, one
variable at a time. Same schedule format as diag/sso_lab.py, measured by tpt_lab_measure.py.

usage: tpt_lab.py BATCH OUT_DIR [--tracks "TPT LAB,TPT LAB C"]
Writes OUT_DIR/<BATCH>_replace_<n>.json (one replace_midi per track: same MIDI on the Tree and Close tracks) and
OUT_DIR/<BATCH>_schedule.json. Each segment re-sends CC1/CC11/CC21 0.7 s before its first note (CC21 never <= 9
unless the test is about flutter). Batches:
  A  CC1 layer map with separate held notes on five pitches; CC1 floor (diag test 6); CC11 law; sample envelope;
     CC1 response speed on a held note.
  B  attack velocity zones; same-pitch re-attacks; legato velocity zones; legato latency per interval; CC21 zones
     and mid-note switch; playing speed; Il Silenzio notes 40-44 with the old CC1/CC11 vs flat CC.
"""
import json, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument('batch'); ap.add_argument('out')
ap.add_argument('--tracks', default='TPT LAB,TPT LAB C')
ap.add_argument('--old-plan', default=None, help='B, C: gen/it2/SSO_TPT_PERF.json of Il Silenzio (fragment test)')
ap.add_argument('--v2-plan', default=None, help='C: gen/v2/SSO_TPT_v2.json (the same fragment written by perform_sso.py v2)')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

segs = []
T = [1.0]
BASE = {1: 70, 11: 127, 21: 25}


def seg(kind, notes, ccs, gap=1.0, base=None, lead=0.7, **meta):
    """notes: (pitch, t_rel, len, vel); ccs: (t_rel, cc, value), relative to the segment start (cursor)."""
    t0 = T[0]
    b = dict(BASE); b.update(base or {})
    cc_abs = [(t0 - lead, c, v) for c, v in b.items()] + [(t0 + tr, c, v) for (tr, c, v) in ccs]
    n_abs = [(p, t0 + tr, L, v) for (p, tr, L, v) in notes]
    end = max([t + L for (_, t, L, _) in n_abs] + [t for (t, _, _) in cc_abs])
    segs.append({'kind': kind, 't0': t0, 'notes': n_abs, 'cc': cc_abs, 'base': {str(k): v for k, v in b.items()}, **meta})
    T[0] = end + gap
    return segs[-1]


if a.batch == 'A':
    # A1 CC1 layer map: separate 2.0 s notes at a fixed CC1 (sent 0.7 s before), CC21 25 (no vibrato), vel 30
    for p in (58, 65, 70, 74, 79):
        for v in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 127):
            seg('cc1_map', [(p, 0.0, 2.0, 30)], [], base={1: v}, pitch=p, value=v, gap=0.8)
    # A2 CC1 floor: Bb3 / D4 at CC1 1 and 5 (the old take wrote CC1 = 1 on note 3)
    for p in (58, 62):
        for v in (1, 5):
            seg('cc1_map', [(p, 0.0, 2.0, 30)], [], base={1: v}, pitch=p, value=v, gap=0.8, floor=True)
    # A3 CC11 law: separate notes, CC11 fixed before the note
    for v in (127, 100, 80, 60, 40):
        seg('cc11_note', [(70, 0.0, 2.0, 30)], [], base={11: v}, value=v, gap=0.8)
    # A4 sample envelope of a 6 s note (loop point / natural swell), CC fixed
    for dyn, vib in ((50, 25), (90, 25), (50, 100), (90, 100)):
        seg('envelope', [(70, 0.0, 6.0, 30)], [], base={1: dyn, 21: vib}, dyn=dyn, vib=vib, gap=1.0)
    # A5 CC1 response speed on a held note: 50 -> 100 at +2.5 s, back to 50 at +5 s; then 60 -> 85 -> 60 (layer edge?)
    seg('cc1_slew', [(70, 0.0, 7.0, 30)], [(2.5, 1, 100), (5.0, 1, 50)], base={1: 50}, steps=[2.5, 5.0], vals=[50, 100, 50])
    seg('cc1_slew', [(70, 0.0, 7.0, 30)], [(2.5, 1, 85), (5.0, 1, 60)], base={1: 60}, steps=[2.5, 5.0], vals=[60, 85, 60])
elif a.batch == 'B':
    P = 70
    # B1 attack velocity zones (isolated 2 s notes), CC1 60 on Bb4; then CC1 30 on Bb4; then CC1 50 on D4
    for dyn, p, vels in ((60, P, (1, 5, 9, 10, 20, 40, 60, 80, 100, 123, 124, 127)), (30, P, (5, 40, 100, 125)), (50, 62, (5, 40, 125))):
        for v in vels:
            seg('attack', [(p, 0.0, 2.0, v)], [], base={1: dyn}, vel=v, dyn=dyn, pitch=p, gap=1.0)
    # B2 same-pitch re-attack: note 1 (1.0 s, vel 30) then note 2 (1.5 s) after a gap, vel of note 2 varies
    for g, v in ((0.08, 5), (0.08, 40), (0.08, 100), (0.03, 40), (0.15, 40), (0.03, 5)):
        seg('repeat', [(P, 0.0, 1.0, 30), (P, 1.0 + g, 1.5, v)], [], base={1: 60}, gap_s=g, vel=v, t_on=1.0 + g, gap=1.0)
    # B3 legato velocity zones: Bb4 -> C5, overlap 60 ms, note 2 written at +1.5
    for v in (20, 50, 84, 85, 100, 124, 127):
        seg('legato', [(P, 0.0, 1.56, 30), (P + 2, 1.5, 1.5, v)], [], base={1: 60}, vel=v, iv=2, t_on=1.5, gap=1.0)
    # B4 legato latency per interval, vel 50 (slur) and 100 (tongued legato)
    for v in (50, 100):
        for (p1, p2) in ((70, 72), (72, 70), (70, 75), (75, 70), (70, 77), (74, 62), (62, 65)):
            seg('legato', [(p1, 0.0, 1.56, 30), (p2, 1.5, 1.5, v)], [], base={1: 60}, vel=v, iv=p2 - p1, t_on=1.5, gap=1.0)
    # B5 CC21 zones: 2.5 s notes, CC21 fixed before the note (5 = flutter check)
    for v in (5, 10, 25, 39, 40, 52, 64, 65, 100):
        seg('vib_step', [(P, 0.0, 2.5, 30)], [], base={1: 60, 21: v}, value=v, gap=1.0)
    # B6 CC21 switched inside a held note (late vibrato): 25 -> 100 at +1.5 s; 52 -> 100 at +1.5 s
    for v0 in (25, 52):
        seg('vib_mid', [(P, 0.0, 4.5, 30)], [(1.5, 21, 100)], base={1: 60, 21: v0}, switches=[1.5], v0=v0)
    # B7 CC21 changed 3 ms before a slurred note-on (25 -> 100) vs held 25 / 100
    for nm, v0, v1 in (('25->100', 25, 100), ('25', 25, 25), ('100', 100, 100)):
        seg('vib_legato', [(P, 0.0, 1.56, 30), (P + 2, 1.5, 2.5, 50)], [(1.497, 21, v1)], base={1: 60, 21: v0}, var=nm, t_on=1.5)
    # B8 playing speed: Bb4 C5 D5 slurred (vel 50) and tongued legato (vel 100), IOI variants
    for v, iois in ((50, (0.6, 0.3, 0.15, 0.09)), (100, (0.3, 0.15))):
        for ioi in iois:
            ns = [(P, 0.0, ioi + 0.06, 30), (P + 2, ioi, ioi + 0.06, v), (P + 4, 2 * ioi, 1.2, v)]
            seg('speed', ns, [], base={1: 60}, ioi=ioi, vel=v, ons=[0.0, ioi, 2 * ioi], gap=1.0)
    # B9 Il Silenzio notes 40-44 (54.0-56.6 s) as written in the old take (it2: CC1/CC11 per note), vs flat CC
    if a.old_plan:
        it = json.load(open(a.old_plan))
        item = it['item'] if 'item' in it else it['midi'][0]
        ns = [n for n in item['notes'] if 53.6 <= n['beat'] < 56.6]
        t_a = min(n['beat'] for n in ns) - 0.3
        t_b = max(n['beat'] + n['len'] for n in ns) + 0.2
        cc_old = [c for c in item['cc'] if t_a <= c['beat'] < t_b and c['cc'] in (1, 11, 21)]
        def at(num):
            v = None
            for c in sorted([c for c in item['cc'] if c['cc'] == num], key=lambda c: c['beat']):
                if c['beat'] <= t_a:
                    v = c['value']
            return v
        rel = [(n['pitch'], n['beat'] - t_a, n['len'], n['vel']) for n in ns]
        seg('frag', rel, [(c['beat'] - t_a, c['cc'], c['value']) for c in cc_old], base={1: at(1), 11: at(11), 21: at(21)}, var='old',
            src_t=t_a, gap=1.5)
        seg('frag', rel, [], base={1: 70, 11: 100, 21: 100}, var='flat', src_t=t_a, gap=1.5)
elif a.batch == 'C':
    # C1 slow CC1 ramp inside the middle layer on a held note, molto vibrato: 40 -> 80 in 3 s, hold, 80 -> 40 in 3 s
    for p in (70, 74):
        ramp = [(0.8 + 0.1 * k, 1, round(40 + 40 * k / 30)) for k in range(31)] + [(4.8 + 0.1 * k, 1, round(80 - 40 * k / 30)) for k in range(31)]
        seg('cc1_ramp', [(p, 0.0, 8.5, 5)], ramp, base={1: 40, 21: 100}, pitch=p, ramp=[[0.8, 3.8, 40, 80], [4.8, 7.8, 80, 40]], gap=1.0)
    # C2 CC1 map with molto vibrato (the v2 zone) on Bb4 and F5
    for p in (70, 77):
        for v in (30, 40, 50, 60, 70, 80, 90, 100, 110):
            seg('cc1_map', [(p, 0.0, 2.0, 5)], [], base={1: v, 21: 100}, pitch=p, value=v, gap=0.8, vib=100)
    # C3 gap tolerance between different pitches: Bb4 -> C5, note 2 vel 40, gap 0 .. 0.15
    for g in (0.0, 0.02, 0.04, 0.08, 0.15):
        seg('gap', [(70, 0.0, 1.5 - g, 5), (72, 1.5, 1.5, 40)], [], base={1: 60, 21: 100}, gap_s=g, t_on=1.5, gap=1.0)
    # C4 tenuto / staccato entries at CC1 40 and 80, molto vibrato (Bb4)
    for dyn in (40, 80):
        for v in (5, 40):
            seg('attack', [(70, 0.0, 2.0, v)], [], base={1: dyn, 21: 100}, vel=v, dyn=dyn, pitch=70, gap=1.0)
    # C5 same-pitch re-attack at CC1 50, molto: gap 0.03 / 0.05, vel 40 and 5
    for g, v in ((0.03, 40), (0.05, 40), (0.03, 5)):
        seg('repeat', [(70, 0.0, 1.0, 5), (70, 1.0 + g, 1.5, v)], [], base={1: 50, 21: 100}, gap_s=g, vel=v, t_on=1.0 + g, gap=1.0)
    # C6 Il Silenzio notes 40-44 as written by perform_sso.py v2 (Tree plan) next to the old take (same window as B9)
    for var, path in (('v2', a.v2_plan), ('old', a.old_plan)):
        if not path:
            continue
        it = json.load(open(path)); item = it['item']
        ns = [n for n in item['notes'] if 53.6 <= n['beat'] < 56.6]
        t_a = min(n['beat'] for n in ns) - 0.3
        t_b = max(n['beat'] + n['len'] for n in ns) + 0.2
        def at(num):
            v = None
            for c in sorted([c for c in item['cc'] if c['cc'] == num], key=lambda c: c['beat']):
                if c['beat'] <= t_a:
                    v = c['value']
            return v
        cc_in = [c for c in item['cc'] if t_a <= c['beat'] < t_b and c['cc'] in (1, 11, 21)]
        seg('frag', [(n['pitch'], n['beat'] - t_a, n['len'], n['vel']) for n in ns], [(c['beat'] - t_a, c['cc'], c['value']) for c in cc_in],
            base={1: at(1), 11: at(11), 21: at(21) or 100}, var=var, src_t=t_a, gap=1.5)
elif a.batch == 'D':
    # D1 CC1 map with molto vibrato (CC21 100, the v2 zone) over the Il Silenzio range, tenuto attack (vel 5)
    for p in (58, 62, 65, 70, 74, 77, 79, 82):
        for v in (40, 50, 60, 70, 80, 90, 100):
            seg('cc1_map', [(p, 0.0, 2.0, 5)], [], base={1: v, 21: 100}, pitch=p, value=v, gap=0.8, vib=100)
elif a.batch == 'E':
    # E1 every pitch Il Silenzio uses, molto, CC1 60 and 75 (the v2 range): per-pitch level of the samples
    for v in (60, 75):
        for p in (58, 60, 62, 63, 65, 67, 69, 70, 72, 74, 75, 77, 79, 81, 82):
            seg('cc1_map', [(p, 0.0, 2.0, 5)], [], base={1: v, 21: 100}, pitch=p, value=v, gap=0.8, vib=100)
else:
    raise SystemExit('unknown batch ' + a.batch)

notes = []; ccs = []
for s in segs:
    for (p, t, L, v) in s['notes']:
        notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
    for (t, c, v) in s['cc']:
        ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
ccs.sort(key=lambda c: (c['beat'], c['cc']))
end = T[0] + 1
bars = int(end // 4) + 2
tracks = [t.strip() for t in a.tracks.split(',') if t.strip()]
for i, tr in enumerate(tracks):
    item = {'bar': 1, 'bars': bars, 'name': f'TPT {a.batch}', 'cc_shape': 'square', 'notes': notes, 'cc': ccs}
    json.dump({'type': 'replace_midi', 'track': tr, 'midi': [item]}, open(os.path.join(a.out, f'{a.batch}_replace_{i}.json'), 'w'))
json.dump({'tracks': tracks, 'batch': a.batch, 'end': end, 'bars': bars, 'segments': segs},
          open(os.path.join(a.out, f'{a.batch}_schedule.json'), 'w'), indent=0)
print(a.batch, 'segments', len(segs), 'end %.1f s' % end, 'bars', bars, 'notes', len(notes), 'cc', len(ccs))
