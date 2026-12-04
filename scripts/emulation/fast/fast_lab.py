"""Micro-tests for fast / medium-fast passages on the SSO solo violin (60 BPM, 1 beat = 1 s). 25 nov 2026.

usage: fast_lab.py BATCH OUT_DIR [--track NAME]
Writes OUT_DIR/<BATCH>_replace.json (replace_midi) and OUT_DIR/<BATCH>_schedule.json (segments with absolute times,
read by fast_lab_measure.py). Every segment re-sends CC1/CC11/CC21 0.5 s before its first note and leaves >= 1.4 s
of silence after it, so segments are independent. One variable changes at a time.

Figure (Pachelbel-like corcheas, steps of 1-2 st): D5 C#5 B4 A4 B4 C#5 (74 73 71 69 71 73); the last note is held 1 s.
Batches:
  F  'SSO - Solo Violin - Performance' (Bow Emph. 0): legato speed sweep, legato velocity, CC1 layer, detached
     (gap) variants, short held notes, CC21 flips, overlap length, big leaps.
  B  Performance: bow-change transitions (overlap + velocity 60/85/100/120/127) at IOI 0.5 and 0.25; render it with
     Bow Emph. 0 and 127.
  V  Performance: CC21 senza (30) vs vib (100) as a transition-set selector (IOI 0.75-0.2, three figures, CC21 64/65,
     repeats); render it with the Tree (default) and the Close mic.
  M  Performance: short material for mic tests (render once per Mic 1/2/3 level / Mic Mix Distance setting).
  S  'SSO - Solo Violin - All techniques': staccato (KS 2) and spiccato (KS 1), same figure, IOI 0.55 / 0.25 / 0.15.
Results: reference-audio/analysis/sso_pasajes_rapidos.md.
"""
import json, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument('batch'); ap.add_argument('out')
ap.add_argument('--track', default=None)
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


def legato(ioi, vel=60, overlap=0.06, fig=FIG, first_vel=30, last_len=1.0, vels=None):
    ns = []
    for k, p in enumerate(fig):
        last = k == len(fig) - 1
        L = last_len if last else ioi + overlap
        v = first_vel if k == 0 else (vels[k] if vels else vel)
        ns.append((p, k * ioi, L, v))
    return ns


def detached(ioi, gap, vel, fig=FIG, last_len=1.0, length=None):
    return [(p, k * ioi, last_len if k == len(fig) - 1 else (length or (ioi - gap)), vel) for k, p in enumerate(fig)]


if a.batch == 'F':
    track = a.track or 'SVN FAST'
    # F1 legato speed sweep, vel 60, overlap 60 ms
    for ioi in (0.75, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2, 0.167, 0.125, 0.1):
        seg('speed', legato(ioi), ioi=ioi, vel=60, art='legato')
    # F2 legato velocity (transition family) at IOI 0.55 and 0.2
    for ioi in (0.55, 0.2):
        for v in (30, 60, 84, 100, 120):
            seg('leg_vel', legato(ioi, vel=v), ioi=ioi, vel=v, art='legato')
    # F3 CC1 layer B (100) at IOI 0.55 / 0.2, vel 60 and 100
    for ioi in (0.55, 0.2):
        for v in (60, 100):
            seg('layer', legato(ioi, vel=v), base={1: 100}, ioi=ioi, vel=v, cc1=100, art='legato')
    # F4 detached on the Performance patch (no overlap): gap and velocity
    for ioi, gap, v in ((0.55, 0.12, 30), (0.55, 0.12, 60), (0.55, 0.12, 100), (0.55, 0.08, 60), (0.55, 0.04, 60),
                        (0.25, 0.10, 60), (0.25, 0.10, 100)):
        seg('detached', detached(ioi, gap, v), ioi=ioi, gap_s=gap, vel=v, art='detached')
    # F4a detached at the other eighth-note speeds of Pachelbel: real gap (0.12) vs minimal attack gap (0.08)
    for ioi in (0.45, 0.75):
        for gap in (0.12, 0.08):
            seg('detached', detached(ioi, gap, 60), ioi=ioi, gap_s=gap, vel=60, art='detached')
    # F4b short held notes (does the Performance patch switch to a short articulation?) at IOI 0.55
    for L, v in ((0.25, 60), (0.12, 60), (0.12, 100)):
        seg('held_short', detached(0.55, None, v, length=L), ioi=0.55, len_s=L, vel=v, art='detached')
    # F5 CC21 flips at IOI 0.55 (constant senza; alternating senza/vib per note, written 3 ms before each note-on)
    seg('vib', legato(0.55), base={21: 30}, ioi=0.55, vel=60, vib='senza', art='legato')
    alt = [(k * 0.55 - 0.003, 21, 30 if k % 2 == 0 else 100) for k in range(1, len(FIG))]
    seg('vib', legato(0.55), alt, base={21: 30}, ioi=0.55, vel=60, vib='alternating', art='legato')
    # F6 overlap length at IOI 0.55
    for ov in (0.01, 0.2):
        seg('overlap', legato(0.55, overlap=ov), ioi=0.55, vel=60, overlap=ov, art='legato')
    # F7 big leaps at IOI 0.55 (Pachelbel 59 -> 78 -> 81 -> 69): legato vel 60 vs detached gap 0.12 vel 60
    LEAP = [74, 59, 78, 81, 69, 71]
    seg('leap', legato(0.55, fig=LEAP), ioi=0.55, vel=60, art='legato', fig=LEAP)
    seg('leap', detached(0.55, 0.12, 60, fig=LEAP), ioi=0.55, vel=60, gap_s=0.12, art='detached', fig=LEAP)
elif a.batch == 'B':
    # bow-change transitions (overlap + velocity 85-127); rendered twice: Bow Emph. 0 and Bow Emph. 127
    track = a.track or 'SVN FAST'
    for ioi in (0.5, 0.25):
        for v in ((60, 85, 100, 120, 127) if ioi == 0.5 else (60, 100, 127)):
            seg('bow', legato(ioi, vel=v), ioi=ioi, vel=v, art='legato')
    # every second note a bow change (vel 100), the others fingered (60), IOI 0.5
    seg('bow', legato(0.5, vels=[30, 100, 60, 100, 60, 100]), ioi=0.5, vel='60/100', art='legato')
elif a.batch == 'V':
    # CC21 (vibrato switch) as a transition-set selector: senza (30) vs vib (100), one variable at a time
    track = a.track or 'SVN FAST'
    for ioi in (0.75, 0.55, 0.4, 0.25, 0.2):
        for vib in (30, 100):
            seg('vibset', legato(ioi), base={21: vib}, ioi=ioi, vel=60, cc21=vib, fig='FIG', art='legato')
    SCALE = [74, 76, 78, 79, 81, 76]
    PACH = [66, 69, 67, 66, 62, 66, 64, 62, 59, 62]  # Pachelbel notes 21-30
    for nm, fg in (('SCALE', SCALE), ('PACH', PACH)):
        for vib in (30, 100):
            seg('vibset', legato(0.55, fig=fg), base={21: vib}, ioi=0.55, vel=60, cc21=vib, fig=nm, art='legato')
    seg('vibset', legato(0.55, fig=SCALE), base={21: 30, 1: 80}, ioi=0.55, vel=60, cc21=30, cc1=80, fig='SCALE', art='legato')
    seg('vibset', legato(0.55, vel=100), base={21: 30}, ioi=0.55, vel=100, cc21=30, fig='FIG', art='legato')
    seg('vibset', legato(0.55), base={21: 30, 1: 100}, ioi=0.55, vel=60, cc21=30, cc1=100, fig='FIG', art='legato')
    for vib in (64, 65):
        seg('vibset', legato(0.55), base={21: vib}, ioi=0.55, vel=60, cc21=vib, fig='FIG', art='legato')
    for vib in (30, 100):  # repeat (determinism)
        seg('vibset', legato(0.55), base={21: vib}, ioi=0.55, vel=60, cc21=vib, fig='FIG', art='legato', rep=2)
elif a.batch == 'M':
    # mic test material (rendered once per mic setting): legato IOI 0.5, detached IOI 0.5 (gap 0.12), one 2 s note
    track = a.track or 'SVN FAST'
    seg('mic', legato(0.5), ioi=0.5, vel=60, art='legato')
    seg('mic', detached(0.5, 0.12, 60), ioi=0.5, gap_s=0.12, vel=60, art='detached')
    seg('mic', [(74, 0.0, 2.0, 30)], ioi=2.0, vel=30, art='long', gap=2.5)
elif a.batch == 'S':
    track = a.track or 'SVN FAST AT'
    ks = []
    for name, key in (('staccato', 2), ('spiccato', 1)):
        for ioi in (0.55, 0.25, 0.15):
            for v in (60, 100):
                s = seg('short', detached(ioi, None, v, length=round(0.8 * ioi, 3), last_len=round(0.8 * ioi, 3)),
                        base={1: 90, 21: 40}, ioi=ioi, vel=v, art=name, ks=key)
                ks.append((s['t0'] - 0.3, key))
else:
    raise SystemExit('unknown batch')

notes, ccs = [], []
if a.batch == 'S':
    for (t, key) in ks:
        notes.append({'pitch': key, 'beat': round(t, 4), 'len': 0.05, 'vel': 100})
for s in segs:
    for (p, t, L, v) in s['notes']:
        notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
    for (t, c, v) in s['cc']:
        ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
ccs.sort(key=lambda c: c['beat'])
end = T[0] + 1
bars = int(end // 4) + 2
item = {'bar': 1, 'bars': bars, 'name': f'FAST {a.batch}', 'cc_shape': 'square', 'notes': notes, 'cc': ccs}
json.dump({'type': 'replace_midi', 'track': track, 'midi': [item]}, open(os.path.join(a.out, f'{a.batch}_replace.json'), 'w'))
json.dump({'track': track, 'batch': a.batch, 'end': end, 'bars': bars, 'segments': segs},
          open(os.path.join(a.out, f'{a.batch}_schedule.json'), 'w'), indent=0)
print(a.batch, 'segments', len(segs), 'end %.1f s' % end, 'bars', bars, 'notes', len(notes), 'cc', len(ccs))
