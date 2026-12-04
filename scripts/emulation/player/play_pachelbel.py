"""Pachelbel 0-42 s on SSO Solo Violin Performance, written the way a keyboard player performs the patch
(fresh start, 26 nov 2026, after reading Spitfire's own walkthroughs: docs/spitfire-youtube-notas.md).

Nothing here copies the reference's envelope into a controller. The reference gives only the notes, their timing
(rubato) and where the player changes bow. Everything else is a small set of hand gestures:

  notes      overlapped legato; velocity picks the transition (finger slur / bow change), never the loudness
  Dynamics   CC1: one slow mod-wheel line per phrase + a small swell on long notes; one sample layer (<= 82)
  Expression CC11 fixed at 127
  Vibrato    CC21: the patch's own recorded vibrato (mode "patch"), or late vibrato on long notes (mode "late")
  Bow Emph.  CC17: only on the few marked bow changes of the slow part

usage: play_pachelbel.py OUT_take.json [--vib patch|late] [--name NAME]
"""
import sys, json, math, argparse

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--vib', default='patch', choices=['patch', 'late', 'pb', 'ramp', 'on'])
ap.add_argument('--dyn', default='soft', choices=['soft', 'full'], help='full: both sample layers, loud phrases in the strong one')
ap.add_argument('--bows', default='hand', choices=['hand', 'ref'], help='ref: bow changes where the recording re-articulates, in the slow part too')
ap.add_argument('--upto', default='42', choices=['42', '79'], help='how far into the recording (s)')
ap.add_argument('--attack', action='store_true', help='every new bow is a real attack (60 ms gap), not a legato transition')
ap.add_argument('--tempo', action='store_true', help='score rhythm on the beat of the recording: even subdivisions, no per-note rubato')
ap.add_argument('--ease', action='store_true', help='strong layer played a little lower (top 114 instead of 124)')
ap.add_argument('--shape', action='store_true', help='long notes bloom after the bow change and release into the next one')
ap.add_argument('--expr', type=float, default=0.0, help='dB of Expression (CC11) arch on each long note; Dynamics keeps the phrase')
ap.add_argument('--emph', default='4,8,10,13,16')
ap.add_argument('--porta', default='', help='note indexes played as a portamento slide (velocity < 20), comma separated')
ap.add_argument('--name', default='P1')
ap.add_argument('--inst', default='sso', choices=['sso', 'swam'])
ap.add_argument('--warm', default=None, help='take JSON to copy the silent warm-up notes from')
a = ap.parse_args()

A = 'reference-audio/analysis/'
feat = json.load(open(A + f'pachelbel_feat_score_0_{a.upto}.json'))['notes']
targ = json.load(open(A + f'pachelbel_targets_0_{a.upto}.json'))['notes']
score = json.load(open(A + f'pachelbel_score_0_{a.upto}.json'))['notes']
ORN = {i for i, n in enumerate(score) if n.get('orn')}          # trill notes the player adds
BARS = 13 if a.upto == '42' else 21
REMAP = None
if a.tempo:
    # "A tempo": the recording gives only where each quarter-note beat falls (lightly smoothed, so the pulse breathes
    # but does not lurch); inside the beat every note sits where the score puts it. Rhythm of the first 45 notes:
    # quarters from bar 3 (qn 8), then eighths from bar 7 (qn 24).
    import bisect
    qn = [8 + i if i < 16 else 24 + 0.5 * (i - 16) for i in range(45)] + [score[i].get('qn') for i in range(45, len(score))]
    anchors = sorted((q, feat[i]['t']) for i, q in enumerate(qn) if q is not None and float(q).is_integer())
    aq = [q for q, t in anchors]; at = [t for q, t in anchors]
    beats = list(range(int(aq[0]), int(aq[-1]) + 1))
    bt = [at[aq.index(b)] if b in aq else None for b in beats]
    for k, v in enumerate(bt):                      # beats nobody plays on: straight between their neighbours
        if v is None:
            lo = max(j for j in range(k) if bt[j] is not None); hi = min(j for j in range(k + 1, len(bt)) if bt[j] is not None)
            bt[k] = bt[lo] + (bt[hi] - bt[lo]) * (k - lo) / (hi - lo)
    sm = list(bt)
    for _ in range(4):                              # the pulse may drift over bars, not jump from beat to beat
        sm = [sm[0]] + [0.25 * sm[k - 1] + 0.5 * sm[k] + 0.25 * sm[k + 1] for k in range(1, len(sm) - 1)] + [sm[-1]]

    def beat_time(q):
        k = min(len(sm) - 2, max(0, int(q - beats[0]))); return sm[k] + (sm[k + 1] - sm[k]) * (q - beats[0] - k)
    old_t = [n['t'] for n in feat]; moved = []
    last_shift = 0.0
    for i, n in enumerate(feat):
        if qn[i] is None: n['t'] = round(old_t[i] + last_shift, 4); continue          # trill notes ride with their note
        nt = beat_time(qn[i]); last_shift = nt - old_t[i]; moved.append(last_shift); n['t'] = round(nt, 4)
    for i, n in enumerate(feat[:-1]):
        gap = (old_t[i + 1] - old_t[i]) - n['dur']                                   # keep real rests, close the rest
        n['dur'] = round((feat[i + 1]['t'] - n['t']) - (gap if gap > 0.3 else 0.0), 4)
    # The trill (lab_trill.py): the patch does alternate cleanly if the notes are even, ~70 ms each, and separated by
    # a 5 ms gap instead of overlapping (16 changes of 16, 197 c apart; with overlaps or the recording's uneven
    # 42-132 ms notes it sticks on one pitch). So: the written D5 speaks first, then an even E-D trill, then the D5 rests.
    orn = sorted(ORN)
    if orn:
        main = orn[0] - 1; nxt = orn[-1] + 1
        span = feat[nxt]['t'] - feat[main]['t']; step = 0.072
        k = len(orn) - 1                                # short trill notes; the last listed one is the held D5
        while k > 1 and 0.2 * span + k * step > 0.72 * span: k -= 2
        t0 = feat[main]['t'] + 0.2 * span
        feat[main]['dur'] = round(t0 - feat[main]['t'], 4)
        for j, i in enumerate(orn[:-1]):
            if j < k: feat[i]['t'] = round(t0 + j * step, 4); feat[i]['dur'] = step
            else: feat[i]['t'] = None                   # notes that do not fit at this speed are dropped
        feat[orn[-1]]['t'] = round(t0 + k * step, 4); feat[orn[-1]]['dur'] = round(feat[nxt]['t'] - feat[orn[-1]]['t'], 4)
        keep = [i for i in range(len(feat)) if feat[i]['t'] is not None]
        if len(keep) < len(feat):
            m = {old: new for new, old in enumerate(keep)}
            feat = [feat[i] for i in keep]; targ = [targ[i] for i in keep]; score = [score[i] for i in keep]
            ORN = {m[i] for i in ORN if i in m}; REMAP = m
        print('trill: %d notes of %d ms after %.0f ms of D5, then D5 for %.0f ms' % (k, step * 1000, 200 * span, 1000 * feat[max(ORN)]['dur']))
    print('a tempo: notes moved by median %.0f ms, max %.0f ms' % (1000 * sorted(abs(m) for m in moved)[len(moved) // 2], 1000 * max(abs(m) for m in moved)))
    json.dump({'notes': [{'t': n['t'], 'dur': n['dur'], 'pitch': n['pitch']} for n in feat]}, open(a.out.replace('.json', '_grid.json'), 'w'))
REST = 0.30                                                     # s of silence that makes the next note a new entry
N = len(feat)
PORTA = {int(x) for x in a.porta.split(',') if x}

PHRASE_STARTS = [0, 8, 16, 24, 32, 40, 58, 74, 90, 106, 122, 127, 131]   # two-bar phrases, then the bar starts          # two-bar phrases of the canon line
if REMAP: PHRASE_STARTS = [REMAP[i] for i in PHRASE_STARTS if i in REMAP]
BOW_EMPH = {int(x) for x in a.emph.split(',') if x}                   # marked bow changes of the slow part (deepest dips in the recording)
LONG = 0.9                                      # s: a note the hand has time to shape

# ---- bows: a join is a new bow where the recording really re-articulates, a slur otherwise
kind = []
for i, n in enumerate(feat):
    tr = n['trans']
    if i == 0 or tr is None or tr['gap'] >= REST:
        kind.append('start')
    elif i in ORN:
        kind.append('slur')
    elif a.inst == 'sso' and a.bows == 'hand' and (n['dur'] >= LONG or feat[i - 1]['dur'] >= LONG):
        kind.append('slur')                     # slow cantabile: finger legato, the bow is felt through Dynamics
    else:
        kind.append('slur' if (tr['dip_db'] > -4.5 and tr['gap'] < 0.03) else 'bow')

# ---- phrase line (dB, 0 = loudest phrase): the curated phrase level, widened, one point per note, then smoothed
lvl = [t['level_db'] for t in targ]
mx = max(lvl[:45])                              # 0 dB = loudest phrase of the first 42 s, so that part never moves
pts = [(n['t'] + n['dur'] / 2, (l - mx) * 1.6) for n, l in zip(feat, lvl)]
T_END = feat[-1]['t'] + feat[-1]['dur']
STEP = 0.05


def interp(pts, t):
    if t <= pts[0][0]: return pts[0][1]
    if t >= pts[-1][0]: return pts[-1][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t0 <= t <= t1:
            return v0 + (v1 - v0) * (t - t0) / (t1 - t0)


grid = [round(1.5 + k * STEP, 3) for k in range(int((T_END + 1.0 - 1.5) / STEP) + 1)]
line = [interp(pts, t) for t in grid]


def smooth(x, sec):
    w = max(1, int(sec / STEP)); out = []
    for k in range(len(x)):
        seg = x[max(0, k - w):k + w + 1]
        out.append(sum(seg) / len(seg))
    return out


line = smooth(smooth(line, 0.8), 0.8)

# ---- hand gestures on top: a swell on each long note, a taper on the last note of the passage
for i, n in enumerate(feat):
    if n['dur'] < LONG: continue
    last = i == N - 1
    fall = 10 if a.upto == '42' else 5              # the 79 s cut is not the end of the piece
    for k, t in enumerate(grid):
        x = (t - n['t']) / n['dur']
        if 0 <= x <= 1:
            if a.shape:
                # one bow per long note: it speaks, the sound opens until a little before the middle and is let go
                # towards the change of bow. One arch per note, joined to its neighbours (both ends at the same level).
                line[k] += 3.6 * math.sin(math.pi * x ** 0.85) - 1.9
            else:
                line[k] += 1.5 * math.sin(math.pi * min(1.0, x / 0.9)) ** 2 * (1 if x < 0.45 else 1.0) - 0.5
            if last and x > 0.35:
                line[k] -= fall * ((x - 0.35) / 0.65) ** 1.5
line = smooth(line, 0.15)


if a.inst == 'swam':
    # SWAM Violin: a modelled instrument, so the hand does everything. CC11 = bow (level and timbre), CC1 = vibrato
    # depth (0.28 c per step), velocity = attack / slur speed. A gap re-bows, an overlap slurs.
    import bisect
    DYN = [[1, -32.0], [20, -24.8], [40, -14.5], [60, -7.0], [80, -2.6], [100, -0.4], [127, 1.8]]

    def db_to_cc11(db):
        db = db - 1.5                                   # top of the passage a little under the brightest zone
        for (c0, d0), (c1, d1) in zip(DYN, DYN[1:]):
            if d0 <= db <= d1:
                return round(c0 + (c1 - c0) * (db - d0) / (d1 - d0))
        return 100 if db > 0 else 20
    OPEN = {55, 62, 69, 76}
    ANT = 0.04
    on = [round(n['t'] - ANT, 4) for n in feat]
    bow = list(line)
    vib = [0.0] * len(grid)
    for i, n in enumerate(feat):
        short = n['dur'] < LONG
        for k, t in enumerate(grid):
            x = (t - n['t']) / n['dur']
            if not 0 <= x < 1: continue
            if short:                                   # short notes: a light arch, the bow keeps moving
                bow[k] += 1.0 * math.sin(math.pi * x) - 0.5
            depth = 9.0 + 0.9 * line[k]                 # cents; the vibrato rides with the dynamics
            depth = max(4.0, depth)
            if n['pitch'] in OPEN: depth *= 0.3
            if short: depth *= 0.7
            sec = t - n['t']
            enter = 0.45 + 0.55 * min(1.0, sec / 0.35)  # comes in after the bow has spoken, never from nothing
            leave = 1.0 - 0.25 * max(0.0, (x - 0.8) / 0.2)
            vib[k] = depth * enter * leave
    bow = smooth(bow, 0.1); vib = smooth(vib, 0.1)
    cc = [{'beat': 0.0, 'cc': 11, 'value': db_to_cc11(bow[0])}, {'beat': 0.0, 'cc': 1, 'value': 0}, {'beat': 0.0, 'pb': 0}]
    p11 = p1 = None
    for t, b, v in zip(grid, bow, vib):
        c11 = db_to_cc11(b); c1 = max(0, min(127, round(v / 0.28)))
        if c11 != p11: cc.append({'beat': t, 'cc': 11, 'value': c11}); p11 = c11
        if c1 != p1: cc.append({'beat': t, 'cc': 1, 'value': c1}); p1 = c1
    notes = []
    for i, n in enumerate(feat):
        k = kind[i]
        vel = 45 if k == 'start' else (88 if k == 'slur' else 72)
        if i < N - 1:
            end = on[i + 1] + 0.04 if kind[i + 1] == 'slur' else on[i + 1] - 0.03
        else:
            end = n['t'] + n['dur']
        notes.append({'pitch': n['pitch'], 'beat': on[i], 'len': round(end - on[i], 4), 'vel': vel})
    item = {'bar': 1, 'bars': 13, 'name': a.name, 'cc_shape': 'square', 'notes': notes, 'cc': cc}
    json.dump({'midi': [item]}, open(a.out, 'w'))
    print(a.name, 'SWAM notes', len(notes), 'cc', len(cc), 'kinds', {k: kind.count(k) for k in set(kind)},
          'cc11', min(c['value'] for c in cc if c.get('cc') == 11), max(c['value'] for c in cc if c.get('cc') == 11),
          'cc1', max(c['value'] for c in cc if c.get('cc') == 1))
    sys.exit(0)


def db_to_cc1(db):
    """layer A of the patch is plain gain: CC1 60 = -2.6 dB under CC1 84 (lab10b); top kept at 82"""
    return max(12 if a.upto == '42' else 28, min(82, round(82 * 10 ** (db / 18.0))))   # under ~28 the patch turns to air


cc = [{'beat': 0.0, 'cc': 1, 'value': 0}, {'beat': 0.0, 'cc': 11, 'value': 127}, {'beat': 0.0, 'cc': 17, 'value': 0},
      {'beat': 0.0, 'cc': 21, 'value': 100}, {'beat': 0.0, 'cc': 64, 'value': 0}, {'beat': 0.0, 'pb': 0}]
prev = None
for t, d in zip(grid, line):
    v = db_to_cc1(d)
    if v != prev:
        cc.append({'beat': t, 'cc': 1, 'value': v}); prev = v

# ---- notes
ANT = {'start': 0.02, 'slur_slow': 0.125, 'slur_fast': 0.075, 'bow': 0.075, 'emph': 0.20}
notes = []
on = []
for i, n in enumerate(feat):
    k = kind[i]
    if a.tempo and i in ORN: ant = 0.05
    elif i in PORTA: ant = 0.20
    elif i in BOW_EMPH: ant = 0.25 if k == 'bow' else ANT['emph']
    elif k == 'start': ant = ANT['start']
    elif a.tempo and k != 'start': ant = (0.085 if n['dur'] >= LONG else 0.07) if k == 'bow' else (0.12 if n['dur'] >= LONG else 0.11)   # one lead per kind (arrival.py): a finger slur speaks ~35 ms later than a bow change
    elif a.tempo: ant = 0.0
    elif k == 'bow' and a.attack: ant = 0.005   # an attack speaks at once; a legato transition needs ~0.1 s
    elif k == 'bow': ant = 0.11 if n['dur'] >= LONG else ANT['bow']
    else: ant = ANT['slur_slow'] if n['dur'] >= LONG else ANT['slur_fast']
    on.append(round(n['t'] - ant, 4))
for i, n in enumerate(feat):
    d = interp(pts, n['t'])                     # phrase level at this note, dB (<= 0)
    k = kind[i]
    if i in PORTA: vel = 12                     # portamento zone (1-19): one expressive slide
    elif k == 'start': vel = 8 if i == 0 else 40  # first entry: the natural attack of the long; after a rest: a clear bow
    elif k == 'bow': vel = int(max(90, min(118, 106 + 2.0 * d)))
    else: vel = int(max(40, min(80, 68 + 2.5 * d)))
    if i in ORN: vel = 60
    elif a.bows == 'ref' and i not in PORTA and k != 'start':
        # velocity = the bow. Zones of the patch: 1-19 slide, 20-84 finger slur (same bow), 85-127 new bow.
        # Inside its zone it follows the dynamics, the place in the phrase and how hard the player re-articulates.
        dip = n['trans']['dip_db']
        if k == 'bow':
            vel = 100 + 3.0 * d + (10 if i in PHRASE_STARTS else 0) + max(0.0, min(8.0, -dip - 5.0))
            vel = int(max(86, min(124, vel)))
            if a.attack:
                # Lab 26 nov (lab_attack.py): a legato join, finger or bow, takes 260-400 ms to reach the note and has
                # no onset peak (the "vowel"). After a 60 ms gap the note speaks in ~90 ms with a bow burst, and the
                # hole is no deeper than a legato's (-7 dB). Velocity is the hardness of the consonant: 75 = clear,
                # 90 = +2 dB peak, 120 = +3.6 dB and a strong burst. Under ~70 the attack sample is slow again.
                vel = 90 + 2.5 * d + (8 if i in PHRASE_STARTS else 0) + max(0.0, min(6.0, -dip - 5.0))
                lo = 88 if n['pitch'] in (66, 67, 71) else 76   # F#4, G4 and B4 have slow mid-velocity attacks
                vel = int(max(lo, min(112, vel)))
        else:
            vel = 62 + 3.5 * d + min(0.0, dip + 2.0) * -2.0 - (10 if n['dur'] < 0.5 else 0)
            vel = int(max(40 if a.tempo else 24, min(82, vel)))
            if a.tempo and abs(n['trans']['interval']) >= 5: vel = 90   # a slurred leap slides on the finger samples; the bow zone does not
    if a.tempo and i < N - 1 and (i + 1) in ORN:
        end = on[i + 1] - 0.005                 # trill notes: a 5 ms gap, never an overlap
    elif a.tempo and i < N - 1 and feat[i + 1]['pitch'] == n['pitch'] and kind[i + 1] != 'start':
        end = on[i + 1] - 0.03                  # a repeated pitch never overlaps: its note-off would cut the new note
    elif a.attack and i < N - 1 and kind[i + 1] == 'bow':
        end = max(on[i] + 0.08, on[i + 1] - 0.06)   # 60 ms of air: under 55 ms the patch still plays a legato
    elif i < N - 1 and kind[i + 1] != 'start':
        end = on[i + 1] + min(0.06, 0.3 * feat[i + 1]['dur'])
    else:
        end = n['t'] + n['dur']                 # before a rest the note is simply let go
    notes.append({'pitch': n['pitch'], 'beat': on[i], 'len': round(end - on[i], 4), 'vel': vel})
    if i in BOW_EMPH:
        cc.append({'beat': round(on[i] - 0.03, 4), 'cc': 17, 'value': 110})
        cc.append({'beat': round(on[i] + 0.15, 4), 'cc': 17, 'value': 0})

# ---- vibrato
if a.vib == 'late':
    # long stopped notes start still and the vibrato comes in, as a player does; open strings stay still
    OPEN = {55, 62, 69, 76}
    for i, n in enumerate(feat):
        if n['dur'] >= LONG:
            cc.append({'beat': round(on[i] - 0.004, 4), 'cc': 21, 'value': 30})
            if n['pitch'] not in OPEN:
                cc.append({'beat': round(n['t'] + 0.28 * n['dur'], 4), 'cc': 21, 'value': 100})
        elif i > 0 and feat[i - 1]['dur'] >= LONG:
            cc.append({'beat': round(on[i] - 0.004, 4), 'cc': 21, 'value': 100})

if a.vib == 'ramp':
    # The slider is drawn as a player would move it: every stopped note starts with a still hand and the vibrato is
    # fed in, sooner and further when the phrase is loud, later (or not at all on short soft notes) when it is quiet.
    # In this patch the control switches samples at 64/65, so what is heard is WHEN the line crosses 65; switching
    # down inside a note leaves a hole, so the hand only comes back down at the next note.
    cc = [c for c in cc if c.get('cc') != 21]
    cc.append({'beat': 0.0, 'cc': 21, 'value': 30})
    OPEN = {55, 62, 69}
    for i, n in enumerate(feat):
        d = interp(pts, n['t'] + n['dur'] / 2)
        loud = max(0.0, min(1.0, (d + 8.0) / 8.0))
        base = round(30 + 22 * loud)
        cc.append({'beat': round(on[i] - 0.004, 4), 'cc': 21, 'value': base})
        if n['pitch'] in OPEN or i in ORN: continue
        target = 72 + 43 * loud
        tc = 0.50 - 0.30 * loud                         # s after the note sounds until the vibrato comes in
        if tc > 0.6 * n['dur']:
            target = 60; tr = 0.8 * n['dur']            # short or quiet: the hand moves but the note stays still
        else:
            tr = min(0.85 * n['dur'], tc * (target - base) / (65 - base))
        end = min(on[i + 1] - 0.02, n['t'] + n['dur']) if i < N - 1 else n['t'] + n['dur'] - 0.03   # hand is back down before the next note-on
        t = n['t'] + 0.05; prev = base
        while t < end:
            x = min(1.0, (t - n['t']) / tr)
            v = base + (target - base) * x
            if x >= 1.0:                                # after it is in, it breathes with the Dynamics line
                v = target + 2.5 * (line[min(len(grid) - 1, int((t - 1.5) / STEP))] - d)
            v = int(max(0, min(127, round(v))))
            if target > 64 and (x >= 1.0 or (t - n['t']) >= tc): v = max(v, 66)
            if v != prev: cc.append({'beat': round(t, 3), 'cc': 21, 'value': v}); prev = v
            t += 0.05

if a.vib == 'pb':
    # The patch's Vibrato control is a switch (CC21 <= 64: 3 c, >= 65: 31 c falling to 20 c; lab of 26 nov), so a
    # vibrato that can be dosed has to be played on the still samples with pitch bend: +-8192 = +-100 c, and the
    # patch returns 0.74 of what is written. Depth rides with the dynamics, shorter notes get less, open strings
    # almost none; it comes in after the bow has spoken and never from nothing; rate and depth wander like a hand.
    import random
    rnd = random.Random(7)
    for c in cc:
        if c.get('cc') == 21: c['value'] = 30
    OPEN = {55, 62, 69}
    H = 0.01; t = 1.5; phase = 0.0; wr = 0.0; wd = 0.0; prev = None
    k_of = lambda t: min(len(grid) - 1, max(0, int(round((t - 1.5) / STEP))))
    ni = 0
    while t < T_END + 0.3:
        while ni < N - 1 and t >= feat[ni + 1]['t']: ni += 1
        n = feat[ni]; x = (t - n['t']) / n['dur']; sec = t - n['t']
        db = line[k_of(t)]
        depth = max(4.0, 9.0 + 0.9 * db)
        if n['pitch'] in OPEN: depth *= 0.3
        if n['dur'] < LONG: depth *= 0.7 if n['dur'] >= 0.55 else 0.5
        if t < feat[0]['t']: depth = 0.0
        enter = 0.45 + 0.55 * min(1.0, max(0.0, sec) / 0.35)
        leave = 1.0 - 0.3 * max(0.0, (x - 0.8) / 0.2) if x <= 1 else 0.7
        wr += (rnd.uniform(-1, 1) - wr) * 0.03; wd += (rnd.uniform(-1, 1) - wd) * 0.03
        rate = 5.7 + 0.03 * db + 0.5 * wr           # Hz: a little faster when louder, never mechanical
        phase += 2 * math.pi * rate * H
        cents = depth * enter * leave * (1 + 0.35 * wd) * math.sin(phase)
        v = int(round(cents / 0.74 * 81.92))
        if v != prev:
            cc.append({'beat': round(t, 3), 'pb': v}); prev = v
        t += H
    cc.append({'beat': round(t, 3), 'pb': 0})

# ---- silent warm-up (first pass after opening a project is late otherwise)
warm = []
if a.warm:
    w = json.load(open(a.warm)); w = w['midi'][0] if 'midi' in w else w
    warm = [x for x in w['notes'] if x['beat'] < 1.4]

if a.vib == 'on':
    # Lab 26 nov (lab_attack.py matrix): the legato transitions were recorded loud and with vibrato. Into the vibrato
    # samples a slur reaches the note in ~140 ms (at once in the strong layer, hole -1..-3 dB); into the still samples
    # it takes 260-280 ms and sags -7 dB: the "slow vowel". So the vibrato stays in for every note; the slider only
    # breathes with the dynamics above the switch point (65), which this patch does not turn into less vibrato.
    cc = [c for c in cc if c.get('cc') != 21]
    cc.append({'beat': 0.0, 'cc': 21, 'value': 80}); prev = 80
    for t, dline in zip(grid, line):
        v = int(max(68, min(124, round(104 + 5.0 * dline))))
        if v != prev: cc.append({'beat': t, 'cc': 21, 'value': v}); prev = v

if a.dyn == 'full':
    # Dynamics over both layers: phrases within 4 dB of the loudest go to the strong layer (CC1 88-124), the rest
    # stay in the soft one (50-83). The border (84-86) restarts the sample if crossed on a sounding note, so the
    # hand crosses it 0.2 s before a note-on and never inside a note.
    TH = -2.5 if a.ease else -4.0                   # eased: only the phrases within 2.5 dB of the loudest use the strong layer
    lay = ['B' if interp(pts, n['t'] + n['dur'] / 2) >= TH else 'A' for n in feat]
    for i in range(1, N - 1):
        if lay[i - 1] == lay[i + 1] != lay[i]: lay[i] = lay[i - 1]
    cc = [c for c in cc if c.get('cc') != 1 or c['beat'] < 1.5]
    bounds = [on[i] - 0.2 for i in range(N)]; ni = 0; prev = None
    for t, dline in zip(grid, line):
        while ni < N - 1 and t >= bounds[ni + 1]: ni += 1
        if lay[ni] == 'B' and a.ease: v = int(max(88, min(116 if a.shape else 110, round(88 + (dline - TH) * 8.0))))
        elif a.ease: v = int(max(50, min(83, round(82 * 10 ** ((dline - TH) / 25.0)))))
        elif lay[ni] == 'B': v = int(max(88, min(124, round(88 + (dline + 4.0) * 9.0))))
        else: v = int(max(50, min(83, round(82 * 10 ** ((dline + 4.0) / 25.0)))))
        if v != prev: cc.append({'beat': t, 'cc': 1, 'value': v}); prev = v
    print('layers:', ''.join(lay))

if a.expr > 0:
    # Inside one sample layer Dynamics moves the level very little (strong layer: 88->116 is ~1.2 dB), so the shape
    # of a long bow is drawn with Expression: the note speaks at once (no fade-in from nothing), opens until a little
    # before its middle and is let go towards the bow change. Neighbouring long notes meet at the same level; next to
    # shorter notes the arch is shallow, so nothing steps. Expression gain: ~16.7 dB per decade (lab9).
    ex = [0.0] * len(grid)
    for i, n in enumerate(feat):
        if n['dur'] < LONG or i == N - 1: continue
        ds = a.expr if (i > 0 and feat[i - 1]['dur'] >= LONG and kind[i] != 'start') else 0.4 * a.expr
        de = a.expr if (feat[i + 1]['dur'] >= LONG and kind[i + 1] != 'start') else 0.4 * a.expr
        for k, t in enumerate(grid):
            x = (t - n['t']) / n['dur']
            if 0 <= x < 1:
                ex[k] = -ds * math.cos(0.5 * math.pi * x / 0.42) ** 2 if x < 0.42 else -de * math.sin(0.5 * math.pi * (x - 0.42) / 0.58) ** 2
    ex = smooth(ex, 0.1); prev = 127
    for t, e in zip(grid, ex):
        v = int(max(60, min(127, round(127 * 10 ** (e / 16.7)))))
        if v != prev: cc.append({'beat': t, 'cc': 11, 'value': v}); prev = v
    print('expression: min CC11', min(c['value'] for c in cc if c.get('cc') == 11))

cc.sort(key=lambda c: c['beat'])
item = {'bar': 1, 'bars': BARS, 'name': a.name, 'cc_shape': 'square', 'notes': warm + notes, 'cc': cc}
json.dump({'midi': [item]}, open(a.out, 'w'))
print(a.name, 'notes', len(notes), 'cc', len(cc), 'kinds', {k: kind.count(k) for k in set(kind)},
      'cc1 range', min(c['value'] for c in cc if c.get('cc') == 1 and c['beat'] > 1.5), max(c['value'] for c in cc if c.get('cc') == 1))
