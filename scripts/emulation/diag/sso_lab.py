"""Micro-test MIDI for an SSO Performance soloist (violin by default), 60 BPM 4/4 (1 beat = 1 s).

usage: sso_lab.py BATCH OUT_DIR [--pitch 74] [--track "SVN LAB"]
Writes OUT_DIR/<BATCH>_replace.json (replace_midi for TRACK), OUT_DIR/<BATCH>_schedule.json (segments with exact
times, read by sso_lab_measure.py). Each segment re-sends CC1/CC11/CC21 before its first note so segments are
independent. Batches:
  A  CC21 threshold + mid-note switch + ramp; CC timing at a legato transition; CC1 ramps (layer map);
     attack velocity zones; legato velocity/overlap edge cases; CC11 monotonicity; repeated notes.
  (more batches are added below as the tests go on)
"""
import sys, json, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument('batch'); ap.add_argument('out')
ap.add_argument('--pitch', type=int, default=74)
ap.add_argument('--track', default='SVN LAB')
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

segs = []
T = [1.0]  # running time cursor


def seg(kind, notes, ccs, gap=1.5, base=None, **meta):
    """notes: (pitch, t_rel, len, vel); ccs: (t_rel, cc, value). t_rel relative to the segment start (cursor)."""
    t0 = T[0]
    b = {1: 70, 11: 127, 21: 30}
    b.update(base or {})
    cc_abs = [(t0 - 0.5, c, v) for c, v in b.items()]
    cc_abs += [(t0 + tr, c, v) for (tr, c, v) in ccs]
    n_abs = [(p, t0 + tr, L, v) for (p, tr, L, v) in notes]
    end = max([t + L for (_, t, L, _) in n_abs] + [t for (t, _, _) in cc_abs])
    segs.append({'kind': kind, 't0': t0, 'notes': n_abs, 'cc': cc_abs, 'base': b, **meta})
    T[0] = end + gap
    return segs[-1]


P = a.pitch
if a.batch == 'A':
    # --- T1 CC21 threshold: one 2.5 s note per value, CC21 sent 0.5 s before the note
    for v in (50, 56, 60, 62, 63, 64, 65, 66, 68, 70, 74):
        seg('vib_step', [(P, 0.0, 2.5, 50)], [], base={1: 70, 21: v}, value=v, gap=1.0)
    # --- T1b CC21 switched inside a held note: 30 -> 100 at +2.5 s -> 30 at +5 s
    seg('vib_mid', [(P, 0.0, 7.0, 50)], [(2.5, 21, 100), (5.0, 21, 30)], base={1: 70, 21: 30}, switches=[2.5, 5.0])
    # --- T1c slow CC21 ramp 40 -> 90 between +1.5 and +5.5 s
    seg('vib_ramp', [(P, 0.0, 7.0, 50)], [(1.5 + 0.1 * k, 21, round(40 + 50 * k / 40)) for k in range(41)], base={1: 70, 21: 40},
        ramp=[1.5, 5.5, 40, 90])
    # --- T2 when does a CC act at a legato transition (A4 -> B4, vel 50, overlap 60 ms); note 2 written at +2.0
    lo, hi = P - 5, P - 3
    def pair(extra, base=None, **meta):
        return seg('cc_timing', [(lo, 0.0, 2.06, 50), (hi, 2.0, 2.0, 50)], extra, base=base or {1: 80, 21: 30}, t_on=2.0, **meta)
    pair([], var='none')
    pair([(1.97, 11, 57), (2.03, 11, 127)], var='cc11_dip_at_on')
    pair([(2.16, 11, 57), (2.22, 11, 127)], var='cc11_dip_at_on+190')
    pair([(2.0, 1, 110)], base={1: 50, 21: 30}, var='cc1_step_at_on')
    pair([(2.19, 1, 110)], base={1: 50, 21: 30}, var='cc1_step_at_on+190')
    pair([(1.8, 1, 110)], base={1: 50, 21: 30}, var='cc1_step_at_on-200')
    # --- T3 CC1 ramps 1 -> 127 over 12 s (0.05 s steps): D5 senza, D5 vib, D4, A5 (senza)
    for p, vib in ((P, 30), (P, 100), (P - 12, 30), (P + 7, 30)):
        seg('cc1_ramp', [(p, 0.0, 13.0, 50)], [(0.5 + 0.05 * k, 1, round(1 + 126 * k / 240)) for k in range(241)],
            base={1: 1, 21: vib}, pitch=p, vib=vib, ramp=[0.5, 12.5, 1, 127])
    # --- T4 attack velocity zones (isolated notes), CC1 60 then CC1 30
    for dyn, vels in ((60, (5, 12, 19, 20, 30, 50, 80, 110)), (30, (10, 19, 20, 60, 110))):
        for v in vels:
            seg('attack', [(P, 0.0, 2.0, v)], [], base={1: dyn, 21: 30}, vel=v, dyn=dyn, gap=1.2)
    # --- T6 legato edge cases: P -> P+2, note 2 at +1.5; overlaps at vel 50, then velocities at overlap 60 ms
    for ov in (-0.02, 0.0, 0.01, 0.03, 0.06, 0.15, 0.30):
        seg('legato', [(P, 0.0, 1.5 + ov, 50), (P + 2, 1.5, 1.5, 50)], [], base={1: 80, 21: 30}, overlap=ov, vel=50, t_on=1.5, gap=1.2)
    for v in (12, 19, 20, 40, 76, 80, 84, 85, 100):
        seg('legato', [(P, 0.0, 1.56, 50), (P + 2, 1.5, 1.5, v)], [], base={1: 80, 21: 30}, overlap=0.06, vel=v, t_on=1.5, gap=1.2)
    # --- T8 CC11 monotonicity: steps 127/110/90/70/50 of 1 s inside one note, twice
    for rep in range(2):
        seg('cc11_steps', [(P, 0.0, 5.5, 50)], [(0.25 + i, 11, v) for i, v in enumerate((127, 110, 90, 70, 50))], base={1: 80, 21: 30},
            values=[127, 110, 90, 70, 50], rep=rep)
    # --- T9 repeated notes: rep16 (P / P+2 alternating, IOI 0.167, len 0.133) twice; 8 x same pitch IOI 0.4
    for rep in range(2):
        seg('rep16', [(P + (2 if k % 2 else 0), k / 6, 0.8 / 6, 90) for k in range(16)], [], base={1: 90, 21: 30}, rep=rep)
    seg('rep_same', [(P, 0.4 * k, 0.36, 60) for k in range(8)], [], base={1: 80, 21: 30})
elif a.batch == 'B':
    # --- B1 gap tolerance: when is a short gap still read as legato? P->P+2 and P+2->P, vel 60 on note 2
    for g in (0.02, 0.03, 0.04, 0.06, 0.10, 0.15):
        for (p1, p2) in ((P, P + 2), (P + 2, P)):
            seg('gap', [(p1, 0.0, 1.5 - g, 60), (p2, 1.5, 1.5, 60)], [], base={1: 80, 21: 30}, gap_s=g, t_on=1.5, pair=[p1, p2], gap=1.2)
    # --- B2 attack, low velocities (CC1 60) + two at CC1 100
    for dyn, vels in ((60, (1, 3, 5, 7, 9, 10, 11)), (100, (5, 9, 30))):
        for v in vels:
            seg('attack', [(P, 0.0, 2.0, v)], [], base={1: dyn, 21: 30}, vel=v, dyn=dyn, gap=1.0)
    # --- B3 portamento zone: overlapped pairs at low velocity
    for v in (1, 5, 9, 10, 11, 12):
        seg('legato', [(P, 0.0, 1.56, 50), (P + 2, 1.5, 1.5, v)], [], base={1: 80, 21: 30}, overlap=0.06, vel=v, t_on=1.5, gap=1.0)
    # --- B4 CC11 law: separate 3 s notes with CC11 fixed before the note (same time window for all)
    for v in (127, 110, 90, 70, 50, 30):
        seg('cc11_note', [(P, 0.0, 3.0, 50)], [], base={1: 80, 21: 30, 11: v}, value=v, gap=1.0)
    # --- B5 natural envelope of the long sample: 8 s notes, CC fixed
    for vib in (30, 100):
        for dyn in (40, 70, 100):
            seg('envelope', [(P, 0.0, 8.0, 50)], [], base={1: dyn, 21: vib}, dyn=dyn, vib=vib, gap=1.5)
    # --- B6 CC1 response speed on a held note: 50 -> 110 at +3 s, back to 50 at +5.5 s
    seg('cc1_slew', [(P, 0.0, 8.0, 50)], [(3.0, 1, 110), (5.5, 1, 50)], base={1: 50, 21: 30}, steps=[3.0, 5.5])
    # --- B7 CC11 around a fingered slur, applied at the SOUNDING change (+0.22 s): base 90, fill +3 dB, dip -3/-6 dB
    def ccshape(target, base=90):
        return [(1.5 + 0.12, 11, round((base + target) / 2)), (1.5 + 0.20, 11, target), (1.5 + 0.45, 11, target),
                (1.5 + 0.55, 11, round((base + target) / 2)), (1.5 + 0.65, 11, base)]
    for nm, tg in (('none', None), ('fill+3', 127), ('dip-3', 64), ('dip-6', 45)):
        seg('cc11_trans', [(P, 0.0, 1.56, 50), (P + 2, 1.5, 2.0, 50)], ccshape(tg) if tg else [], base={1: 80, 21: 30, 11: 90},
            var=nm, t_on=1.5, gap=1.2)
    # --- B9 playing speed: P -> P+2 -> P+4 slurred (vel 50, overlap 60 ms), first note vel 40, IOI variants; last uneven
    for ioi in (0.6, 0.35, 0.2, 0.12):
        ns = [(P, 0.0, ioi + 0.06, 40), (P + 2, ioi, ioi + 0.06, 50), (P + 4, 2 * ioi, 1.2, 50)]
        seg('speed', ns, [], base={1: 80, 21: 30}, ioi=ioi, ons=[0.0, ioi, 2 * ioi], gap=1.2)
    ns = [(P, 0.0, 0.195 + 0.06, 40), (P + 2, 0.195, 0.35 + 0.06, 50), (P + 4, 0.545, 1.2, 50)]
    seg('speed', ns, [], base={1: 80, 21: 30}, ioi='uneven', ons=[0.0, 0.195, 0.545], gap=1.2)
    # --- B10 CC21 change at a legato note-on: senza -> vib at the written note-on / at the sounding change / before
    for nm, tc in (('at_on', 1.5), ('at_sound', 1.72), ('pre_on_0.3', 1.2)):
        seg('vib_legato', [(P, 0.0, 1.56, 50), (P + 2, 1.5, 2.5, 50)], [(tc, 21, 100)], base={1: 80, 21: 30}, var=nm, t_on=1.5, t_cc=tc,
            gap=1.2)
    # --- B8 bowed vs fingered (Bow Emph. is set from outside between renders of these bars): vel 80, 100 up, 100 down
    T[0] = float(int(T[0] / 4) + 1) * 4 + 1.0  # start on a bar boundary + 1 s
    S8 = T[0]
    for (p1, p2, v) in ((P, P + 2, 80), (P, P + 2, 100), (P + 2, P, 100), (P - 5, P, 100)):
        seg('bow', [(p1, 0.0, 1.56, 50), (p2, 1.5, 1.5, v)], [], base={1: 80, 21: 30}, vel=v, pair=[p1, p2], t_on=1.5, gap=1.2)
    segs[-1]['bow_bars'] = [int((S8 - 1.0) / 4) + 1, int(T[0] / 4) + 2]
elif a.batch == 'C':
    # run with Bow Emph. OFF (set from outside). C1 CC1 layer map with separate notes, same time window
    for p, vib in ((P, 30), (P, 100), (P - 7, 30), (P + 7, 30)):
        for v in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 127):
            seg('cc1_note', [(p, 0.0, 3.0, 50)], [], base={1: v, 21: vib}, value=v, pitch=p, vib=vib, gap=0.8)
    # C2 legato arrival by interval (vel 50 and 80) and bowed (100), note 2 at +1.5, CC1 80
    for iv in (-5, -2, -1, 1, 2, 5):
        for v in (50, 80):
            seg('legato', [(P, 0.0, 1.56, 50), (P + iv, 1.5, 1.5, v)], [], base={1: 80, 21: 30}, overlap=0.06, vel=v, iv=iv, t_on=1.5, gap=1.0)
    for iv in (-2, 2):
        seg('legato', [(P, 0.0, 1.56, 50), (P + iv, 1.5, 1.5, 100)], [], base={1: 80, 21: 30}, overlap=0.06, vel=100, iv=iv, t_on=1.5, gap=1.0)
    for dyn in (40, 110):
        seg('legato', [(P, 0.0, 1.56, 50), (P + 2, 1.5, 1.5, 50)], [], base={1: dyn, 21: 30}, overlap=0.06, vel=50, iv=2, dyn=dyn, t_on=1.5, gap=1.0)
    # C3 playing speed: 5-note scale P, P+2, P+4, P+5, P+7 slurred (vel 50), IOI variants
    for ioi in (0.6, 0.35, 0.25, 0.2, 0.15, 0.12):
        ps = [P, P + 2, P + 4, P + 5, P + 7]
        ns = [(pp, k * ioi, (ioi + 0.06) if k < 4 else 1.0, 40 if k == 0 else 50) for k, pp in enumerate(ps)]
        seg('speed', ns, [], base={1: 80, 21: 30}, ioi=ioi, ons=[k * ioi for k in range(5)], gap=1.2)
    # C5 repeated same pitch: gaps 0.01 / 0.04 / 0.10 and an overlap of 0.05 (vel 60), 4 notes of 0.5 s IOI
    for g in (-0.05, 0.01, 0.04, 0.10):
        seg('repeat', [(P, 0.5 * k, 0.5 - g, 60) for k in range(4)], [], base={1: 80, 21: 30}, gap_s=g, ons=[0.5 * k for k in range(4)], gap=1.2)
elif a.batch == 'D':
    # Bach Double opening (20 notes, IOI 0.105 s) on the Performance patch: can a gap make clean detached 16ths?
    BACH = [71, 71, 69, 67, 66, 64, 62, 61, 59, 62, 61, 59, 58, 61, 62, 64, 66, 68, 70, 71]
    for vel in (50, 80):
        for g in (0.02, 0.035, 0.05, 0.065):
            ns = [(p, 0.105 * k, 0.105 - g, vel) for k, p in enumerate(BACH)]
            seg('fast', ns, [], base={1: 70, 21: 30}, gap_s=g, vel=vel, ons=[0.105 * k for k in range(len(BACH))], gap=1.5)
    # the same with slurred pairs written as legato (overlap) for reference: run behaviour
    ns = [(p, 0.105 * k, 0.105 + 0.03, 50) for k, p in enumerate(BACH)]
    seg('fast', ns, [], base={1: 70, 21: 30}, gap_s=-0.03, vel=50, ons=[0.105 * k for k in range(len(BACH))], gap=1.5)
elif a.batch == 'E':
    # Performance patch, Bach opening at IOI 0.105 with longer gaps (D showed 65 ms = 60 % right pitch)
    BACH = [71, 71, 69, 67, 66, 64, 62, 61, 59, 62, 61, 59, 58, 61, 62, 64, 66, 68, 70, 71]
    for vel in (30, 50):
        for g in (0.075, 0.085, 0.095):
            ns = [(p, 0.105 * k, 0.105 - g, vel) for k, p in enumerate(BACH)]
            seg('fast', ns, [], base={1: 70, 21: 30}, gap_s=g, vel=vel, ons=[0.105 * k for k in range(len(BACH))], gap=1.5)
elif a.batch == 'S':
    # 'All techniques' patch, spiccato keyswitch (note 1, latching) on its own track: velocity -> level/onset of
    # isolated shorts at CC1 90 and 60; Bach run at IOI 0.105 (length 0.8 IOI) at vel 70 and 110; 8 repeated D5.
    BACH = [71, 71, 69, 67, 66, 64, 62, 61, 59, 62, 61, 59, 58, 61, 62, 64, 66, 68, 70, 71]
    for dyn in (90, 60):
        for v in (10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 127):
            seg('short', [(P, 0.0, 0.1, v)], [], base={1: dyn, 21: 40}, vel=v, dyn=dyn, gap=0.6)
    for v in (70, 110):
        ns = [(p, 0.105 * k, 0.084, v) for k, p in enumerate(BACH)]
        seg('fast', ns, [], base={1: 90, 21: 40}, gap_s=0.021, vel=v, ons=[0.105 * k for k in range(len(BACH))], gap=1.5)
    ns = [(P, 0.105 * k, 0.084, 90) for k in range(16)]
    seg('fast', ns, [], base={1: 90, 21: 40}, gap_s=0.021, vel=90, rep=True, ons=[0.105 * k for k in range(16)], gap=1.5)
else:
    raise SystemExit('unknown batch ' + a.batch)

notes = []; ccs = []
if a.batch == 'S':
    notes.append({'pitch': 1, 'beat': 0.1, 'len': 0.05, 'vel': 100})  # spiccato keyswitch (latching)
for s in segs:
    for (p, t, L, v) in s['notes']:
        notes.append({'pitch': p, 'beat': round(t, 4), 'len': round(L, 4), 'vel': int(v)})
    for (t, c, v) in s['cc']:
        ccs.append({'beat': round(max(0.0, t), 4), 'cc': c, 'value': int(v)})
ccs.append({'beat': 0.0, 'cc': 64, 'value': 0})
ccs.sort(key=lambda c: c['beat'])
end = T[0] + 1
bars = int(end // 4) + 2
item = {'bar': 1, 'bars': bars, 'name': f'LAB {a.batch}', 'cc_shape': 'square', 'notes': notes, 'cc': ccs}
json.dump({'type': 'replace_midi', 'track': a.track, 'midi': [item]}, open(os.path.join(a.out, f'{a.batch}_replace.json'), 'w'))
json.dump({'track': a.track, 'batch': a.batch, 'end': end, 'bars': bars, 'segments': segs},
          open(os.path.join(a.out, f'{a.batch}_schedule.json'), 'w'), indent=0)
print(a.batch, 'segments', len(segs), 'end %.1f s' % end, 'bars', bars, 'notes', len(notes), 'cc', len(ccs))
