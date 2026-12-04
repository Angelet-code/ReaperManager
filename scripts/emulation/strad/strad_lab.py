"""Micro-tests for the NI Stradivari Violin (Kontakt, stereo NKI, our preset: KS 36 Virtuoso, 38 Detache,
40 Staccato, 41 Pizz). 60 BPM, 1 beat = 1 s. 25 nov 2026.

usage: strad_lab.py BATCH OUT_DIR [--track "STRAD LAB"]
Writes OUT_DIR/<BATCH>_midi.json (one MIDI item for build_beat / replace_midi) and OUT_DIR/<BATCH>_schedule.json
(notes with absolute times and a test label, read by sched_pitch.py). Every segment re-sends CC1/CC11/CC14 0.5 s
and its keyswitch 0.3 s before its first note and leaves >= 1.4 s of silence after it. One variable at a time.

Batches:
  L  Virtuoso (KS 36): when does a note after a gap stop being legato (gap sweep at velocity 110 and 90, after a
     0.5 s and a 1.0 s note, up and down), the 104/105 boundary on real slurs (+4, -3), repeated notes, a +9 leap
     with CC21 0/64/127, and the Bow Change key (50) on +2 slurs.
  X  Pachelbel v3: vibrato on 0.6 s legato notes (CC14 sweep, CC20 styles, CC14 switched per note), unknown slots
     43/45/47/48, slur leaps at velocity 100 (-12, +9, +7, +12, -4).
  Y  Pachelbel slow part: vibrato depth on 1.3 s legato notes vs CC1 40/90 and CC14 0/127.
  Z  Pachelbel v4: Strad vibrato on 0.6 s notes (Detache bowed legato, CC1 120/127, CC14 held), Detache 1.3 s notes.
  LLP  LLP Solo Violin (track LLP LAB): CC sweep 2-22 for the vibrato crossfade, pitch bend +-2048.
  LLP2 LLP CC21 calibration on a 0.6 s legato chain + 1.4 s note (CC21 0/40/64/90/110/127).
  D  Bach Double opening (first 24 reference notes, reference timing): Detache (KS 38) with gaps 15-75 ms,
     Staccato (KS 40) at velocity 100/120, and Virtuoso with a 45 ms gap for comparison.
"""
import json, os, argparse

ap = argparse.ArgumentParser()
ap.add_argument('batch'); ap.add_argument('out')
ap.add_argument('--track', default='STRAD LAB')
ap.add_argument('--bach', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                                               'reference-audio', 'analysis', 'bach_feat_b1_16.json'))
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)

notes, ccs, sched = [], [], []
T = [1.0]


def seg(label, ks, evs, base=None, gap=1.4, extra_cc=()):
    """evs: list of (pitch, t_rel, len, vel); label: test id. Returns the segment start."""
    t0 = T[0]
    b = {1: 80, 11: 110, 14: 40}
    b.update(base or {})
    for c, v in b.items():
        ccs.append({'beat': round(t0 - 0.5, 4), 'cc': int(c), 'value': int(v)})
    for (tr, c, v) in extra_cc:
        ccs.append({'beat': round(t0 + tr, 4), 'cc': int(c), 'value': int(v)})
    if ks is not None:
        notes.append({'pitch': ks, 'beat': round(t0 - 0.3, 4), 'len': 0.05, 'vel': 100})
    end = t0
    for i, (p, tr, L, v) in enumerate(evs):
        notes.append({'pitch': p, 'beat': round(t0 + tr, 4), 'len': round(L, 4), 'vel': int(v)})
        if p > 54:
            sched.append({'pitch': p, 't': round(t0 + tr, 4), 'len': round(L, 4), 'vel': int(v), 'group': label, 'i': i})
        end = max(end, t0 + tr + L)
    T[0] = round(end + gap + 0.5, 3)
    return t0


def pair(label, p0, p1, gap, v1, len0=0.5, len1=0.6, v0=90, ks=36, **kw):
    """note A then note B; gap < 0 = overlap."""
    return seg(label, ks, [(p0, 0.0, len0, v0), (p1, len0 + gap, len1, v1)], **kw)


if a.batch == 'L':
    gaps = [0.0, 0.015, 0.03, 0.045, 0.06, 0.08, 0.10, 0.15, 0.25]
    # L1 gap sweep, B at 110 (marcato), A 0.5 s; second pass in reverse order (bow parity differs)
    for rep, order in (('a', gaps), ('b', gaps[::-1])):
        for g in order:
            pair(f'L1{rep} up4 v110 g{int(g*1000)}', 74, 78, g, 110)
    # L1d the same downwards (-4, like Pachelbel notes 37 and 49)
    for g in (0.015, 0.06, 0.10, 0.15):
        pair(f'L1d dn4 v110 g{int(g*1000)}', 66, 62, g, 110)
    # L2 gap sweep, B at 90 (sustain attack)
    for rep, order in (('a', [0.015, 0.045, 0.08, 0.15, 0.25]), ('b', [0.25, 0.15, 0.08, 0.045, 0.015])):
        for g in order:
            pair(f'L2{rep} up4 v90 g{int(g*1000)}', 74, 78, g, 90)
    # L3 A held 1.0 s (does the previous note length move the window?)
    for g in (0.015, 0.06, 0.10, 0.15):
        pair(f'L3 up4 v110 A1.0 g{int(g*1000)}', 74, 78, g, 110, len0=1.0)
    # L4 legato velocity boundary on slurs (60 ms overlap), +4 and -3
    for v in (60, 100, 104, 105, 110, 127, 104, 105):
        pair(f'L4 up4 slur v{v}', 74, 78, -0.06, v, len0=1.0)
    for v in (60, 104, 105, 110):
        pair(f'L4 dn3 slur v{v}', 74, 71, -0.06, v, len0=1.0)
    # L5 repeated notes
    for v in (110, 90):
        for g in (0.01, 0.04, 0.08):
            pair(f'L5 rep v{v} g{int(g*1000)}', 74, 74, g, v)
    # L7 Bow Change key (50): plain +2 slurs, then the same with the key in the middle of A on every other pair
    for i in range(6):
        pair(f'L7a up2 slur #{i}', 74, 76, -0.06, 60, len0=1.0, len1=0.8)
    for i in range(6):
        t0 = pair(f'L7b up2 slur{" +bc" if i % 2 else ""} #{i}', 74, 76, -0.06, 60, len0=1.0, len1=0.8)
        if i % 2:
            notes.append({'pitch': 50, 'beat': round(t0 + 0.5, 4), 'len': 0.05, 'vel': 100})
    # L6 +9 leap slurred with CC21 (position preference) 0 / 64 / 127; last, then back to 64
    for v21 in (0, 64, 127):
        pair(f'L6 up9 slur cc21={v21}', 64, 73, -0.06, 60, len0=1.0, base={21: v21})
    ccs.append({'beat': T[0], 'cc': 21, 'value': 64})
elif a.batch == 'D':
    B = json.load(open(a.bach))['notes'][:24]
    t00 = B[0]['t']
    fig = [(n['pitch'], n['t'] - t00) for n in B]

    def run(label, ks, gap, vel, base=None, length=None):
        ev = []
        for k, (p, tr) in enumerate(fig):
            nxt = fig[k + 1][1] if k + 1 < len(fig) else tr + 0.4
            L = length if length else max(0.03, nxt - tr - gap)
            ev.append((p, tr, L, vel))
        seg(label, ks, ev, base=base)
    for g in (0.015, 0.03, 0.045, 0.06, 0.075):
        run(f'D det g{int(g*1000)}', 38, g, 90, base={1: 100, 11: 127, 14: 20})
    run('D det g45 again', 38, 0.045, 90, base={1: 100, 11: 127, 14: 20})
    run('D stac v100 g30', 40, 0.03, 100, base={1: 100, 11: 127, 14: 20})
    run('D stac v120 g30', 40, 0.03, 120, base={1: 100, 11: 127, 14: 20})
    run('D virt v90 g45', 36, 0.045, 90, base={1: 100, 11: 127, 14: 20})
elif a.batch == 'V':
    # Bach Double notes 0-44 (the scale passage where STRAD DET scoops 40-90 ms): Detache vel 90, one variable at a
    # time: vibrato CC14 0/20/40 at CC1 100, then CC1 60, then the gap 15 vs 60 ms.
    B = json.load(open(a.bach))['notes'][:45]
    t00 = B[0]['t']
    fig = [(n['pitch'], n['t'] - t00) for n in B]

    def run(label, gap, base):
        ev = []
        for k, (p, tr) in enumerate(fig):
            nxt = fig[k + 1][1] if k + 1 < len(fig) else tr + 0.4
            ev.append((p, tr, max(0.018, nxt - tr - gap), 90))
        seg(label, 38, ev, base=base)
    for c1, c14, g in ((100, 0, 0.015), (100, 20, 0.015), (100, 40, 0.015), (60, 0, 0.015), (60, 20, 0.015),
                       (60, 20, 0.06), (60, 0, 0.06)):
        run(f'V det cc1={c1} vib={c14} g{int(g * 1000)}', g, {1: c1, 11: 127, 14: c14})
elif a.batch == 'W':
    # CC1 floor for clean Detache 16ths (CC1 80 / 90, same passage as V) and the CC11 level curve at CC1 100
    # (first 24 notes, CC11 127/110/90/70/50) to move the soft dynamics from CC1 to CC11.
    B = json.load(open(a.bach))['notes'][:45]
    t00 = B[0]['t']
    fig = [(n['pitch'], n['t'] - t00) for n in B]

    def run(label, nn, base):
        ev = []
        for k, (p, tr) in enumerate(fig[:nn]):
            nxt = fig[k + 1][1] if k + 1 < len(fig) else tr + 0.4
            ev.append((p, tr, max(0.018, nxt - tr - 0.015), 90))
        seg(label, 38, ev, base=base)
    for c1 in (80, 90, 100, 60):
        run(f'W det cc1={c1} cc11=127', 45, {1: c1, 11: 127, 14: 20})
    for c11 in (110, 90, 70, 50):
        run(f'W det cc1=100 cc11={c11}', 45, {1: 100, 11: c11, 14: 20})
elif a.batch == 'B':
    # Bow Change key (50) at a slur note-on: does it give a re-bow (new stroke, no finger slide)? +2 and +4 slurs at
    # vel 60 with 60 ms overlap; key at B-0.08 / B-0.03 / B+0.0 or none. Then repeated notes with a 10 ms gap.
    for rep in range(2):
        for p1 in (76, 78):
            for kpos in (None, -0.08, -0.03, 0.0):
                lab = f'B{rep} up{p1 - 74} ' + ('none' if kpos is None else f'bc{int(kpos * 1000)}')
                t0 = pair(lab, 74, p1, -0.06, 60, len0=1.0, len1=0.8)
                if kpos is not None:
                    notes.append({'pitch': 50, 'beat': round(t0 + 1.0 - 0.06 + kpos, 4), 'len': 0.03, 'vel': 100})
        for v in (90, 60):
            for kpos in (None, -0.03):
                lab = f'B{rep} rep v{v} ' + ('none' if kpos is None else f'bc{int(kpos * 1000)}')
                t0 = pair(lab, 74, 74, 0.01, v, len0=1.0, len1=0.8)
                if kpos is not None:
                    notes.append({'pitch': 50, 'beat': round(t0 + 1.01 + kpos, 4), 'len': 0.03, 'vel': 100})
elif a.batch == 'X':
    # Pachelbel v3 (score-corrected notes, continuous joins): vibrato on 0.6 s legato notes and slur leaps at vel 100.
    # X1 CC14 0/64/127 (style untouched); X2 CC20 style 12/38/64/90/116 at CC14 127; X3 CC14 alternating 127/0 per note
    # (switched 0.1 s before each note-on); X4 unknown slots 43/45/47/48 (slur chain + one attack); X5 leaps at vel 100.
    chain = [62, 66, 69, 67, 66, 71]

    def chain_seg(label, ks, base, ioi=0.6, last_long=1.4, vel=100, alt14=None):
        ev = []; t = 0.0; extra = []
        for i, p in enumerate(chain):
            L = (last_long if i == len(chain) - 1 else ioi) + 0.06
            ev.append((p, t, L, vel if i else 90))
            if alt14 is not None and i:
                extra.append((t - 0.1, 14, alt14[i % 2]))
            t += ioi
        seg(label, ks, ev, base=base, extra_cc=extra)
    for v14 in (0, 64, 127):
        chain_seg(f'X1 cc14={v14}', 36, {1: 80, 11: 120, 14: v14})
    for v20 in (12, 38, 64, 90, 116):
        chain_seg(f'X2 cc20={v20}', 36, {1: 80, 11: 120, 14: 127, 20: v20})
    ccs.append({'beat': T[0] - 0.6, 'cc': 20, 'value': 12})
    chain_seg('X3 cc14 alt', 36, {1: 80, 11: 120, 14: 127}, alt14=(127, 0))
    for ks in (43, 45, 47, 48):
        chain_seg(f'X4 slot{ks}', ks, {1: 80, 11: 120, 14: 64})
        seg(f'X4 slot{ks} att', ks, [(69, 0.0, 0.8, 90)], base={1: 80, 11: 120, 14: 64})
    for rep in range(2):
        for p0, p1 in ((81, 69), (64, 73), (62, 69), (69, 81), (71, 67)):
            pair(f'X5 {p0}-{p1} v100 #{rep}', p0, p1, -0.06, 100, len0=0.6, len1=0.7, base={1: 80, 11: 120, 14: 64})
elif a.batch == 'Y':
    # Pachelbel slow part: does the Virtuoso vibrato depth on 1.3 s legato notes (E5 D5 B4 A4) depend on CC1?
    # (CC1, CC14) in (40,127) (90,127) (40,0) (90,0), twice (bow parity).
    for rep in range(2):
        for c1, c14 in ((40, 127), (90, 127), (40, 0), (90, 0)):
            ev = [(p, 1.3 * i, 1.36, 90 if i == 0 else 100) for i, p in enumerate((76, 74, 71, 69))]
            seg(f'Y{rep} cc1={c1} cc14={c14}', 36, ev, base={1: c1, 11: 120, 14: c14})
elif a.batch == 'Z':
    # Pachelbel v4: anything that gives the Strad vibrato on 0.6 s notes. Detache (KS 38, bowed legato / rebow) with
    # overlap or a 20 ms gap, CC14 127 vs 0; Virtuoso with CC1 120/127 and CC14 127 held from 2 s before the phrase;
    # Detache on 1.3 s notes (does it sustain?).
    chain = [62, 66, 69, 67, 66, 71]

    def chain_seg(label, ks, base, ioi=0.6, last=1.4, vel=100, gap=-0.06):
        ev = []; t = 0.0
        for i, p in enumerate(chain):
            L = (last if i == len(chain) - 1 else ioi) - gap
            ev.append((p, t, L, vel if i else 90)); t += ioi
        seg(label, ks, ev, base=base)
    chain_seg('Z1 det ovl cc14=127', 38, {1: 80, 11: 120, 14: 127})
    chain_seg('Z2 det ovl cc14=0', 38, {1: 80, 11: 120, 14: 0})
    chain_seg('Z3 det gap20 cc14=127', 38, {1: 80, 11: 120, 14: 127}, gap=0.02)
    T[0] += 1.5  # CC14 127 two seconds before the phrase
    chain_seg('Z4 virt cc1=120 cc14=127', 36, {1: 120, 11: 120, 14: 127})
    chain_seg('Z5 virt cc1=127 cc14=127', 36, {1: 127, 11: 120, 14: 127})
    chain_seg('Z6 det ovl cc1=110 cc14=127', 38, {1: 110, 11: 120, 14: 127})
    seg('Z7 det long', 38, [(p, 1.3 * i, 1.36, 100 if i else 90) for i, p in enumerate((76, 74, 71, 69))],
        base={1: 80, 11: 120, 14: 127})
elif a.batch == 'LLP':
    # LLP Solo Violin legato NV-V BPD: which CC is the non-vibrato -> vibrato crossfade? Per candidate CC c: legato
    # D5 (c = 0) -> B4 (c = 127, sent 0.1 s before), 1.5 s each, then c back to 64. Then pitch bend on a held A4.
    for c in (2, 3, 4, 11, 14, 15, 16, 17, 18, 19, 20, 21, 22):
        t0 = seg(f'LLP cc{c}', None, [(74, 0.0, 1.56, 64), (71, 1.5, 1.5, 64)], base={1: 80, c: 0},
                 extra_cc=((1.4, c, 127), (3.3, c, 64)))
    t0 = seg('LLP pb', None, [(69, 0.0, 4.0, 64)], base={1: 80})
    for tr, v in ((1.0, 2048), (2.0, -2048), (3.0, 0)):
        ccs.append({'beat': round(t0 + tr, 4), 'pb': v})
elif a.batch == 'LLP2':
    # LLP CC21 (non-vibrato -> vibrato crossfade) calibration: Pachelbel-like legato chain (5 x 0.6 s + 1.4 s), slur
    # velocity 64 with 60 ms overlap, CC21 0/40/64/90/110/127 held from 0.5 s before.
    chain = [62, 66, 69, 67, 66, 71]
    for v21 in (0, 40, 64, 90, 110, 127):
        ev = []; t = 0.0
        for i, p in enumerate(chain):
            ev.append((p, t, (1.4 if i == len(chain) - 1 else 0.6) + 0.06, 64)); t += 0.6
        seg(f'LLP2 cc21={v21}', None, ev, base={1: 80, 21: v21})
else:
    raise SystemExit('unknown batch')

notes.sort(key=lambda n: n['beat']); ccs.sort(key=lambda c: c['beat'])
end = T[0] + 1
item = {'bar': 1, 'bars': int(end // 4) + 2, 'name': f'{a.batch} LAB', 'notes': notes, 'cc': ccs, 'cc_shape': 'square'}
json.dump({'track': a.track, 'item': item}, open(os.path.join(a.out, f'{a.batch}_midi.json'), 'w'))
json.dump({'notes': sched, 'end': end}, open(os.path.join(a.out, f'{a.batch}_schedule.json'), 'w'))
print(a.batch, 'segments', len({s['group'] for s in sched}), 'notes', len(notes), 'cc', len(ccs), 'end', round(end, 1), 's =', int(end // 4) + 2, 'bars')
