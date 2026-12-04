"""view.py B0 B1 [lead tracks...] : compact score view of the saved project (active takes)."""
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, __file__.rsplit('\\', 1)[0])
import piece as P
B0, B1 = int(sys.argv[1]), int(sys.argv[2]); LEADS = sys.argv[3:]
KS = 28
tr = P.load(B0, B1); data = {}
qa, qb = P.bar_qn(B0), P.bar_qn(B1 + 1)
for t in tr:
    for it in t['items']:
        tk, notes, cc = P.notes_cc(it)
        ns = [n for n in notes if n[1] >= KS and qa - 0.15 <= n[0] < qb and not (t['name'] == 'GUITARRA' and n[1] < 36)]
        if t['name'] in ('TIMP', 'CYMBALS', 'PERC', 'CYM LO SSO'): ns = [n for n in notes if qa - 0.15 <= n[0] < qb and n[2] and n[2] > 0.1]
        if ns or any(qa <= q < qb for c in cc.values() for q, v in c):
            d = data.setdefault(t['name'], {'notes': [], 'cc': {}, 'take': tk['name'], 'mute': t['mute'] or it['mute']})
            d['notes'] += ns
            for c in (1, 11): d['cc'].setdefault(c, []).extend(cc.get(c, []))
print('TRACKS:')
for n, d in data.items():
    bars = sorted({P.q_bar(x[0] + 0.12)[0] for x in d['notes']})
    runs = []
    for b in bars:
        if runs and b == runs[-1][1] + 1: runs[-1][1] = b
        else: runs.append([b, b])
    print(f"  {n:11s} {'MUTE ' if d['mute'] else ''}«{d['take'][-34:]}» " + ' '.join(f"{a}-{b}" if a != b else str(a) for a, b in runs))
PERC = ('TIMP', 'CYMBALS', 'PERC', 'CYM LO SSO')
print('\nHARMONY per bar (bass @beat1 / pitch classes sounding at beats 1 and 3; pitched tracks):')
for b in range(B0, B1 + 1):
    bq = P.bar_qn(b); ql = P.bar_qn(b + 1) - bq; row = []
    for frac in (0.02, 0.52):
        q = bq + ql * frac + 0.1; snd = [n[1] for nm, d in data.items() if nm not in PERC and not d['mute'] for n in d['notes'] if n[0] <= q < n[0] + (n[2] or 0)]
        if snd: row.append(f"{P.nn(min(snd))}/" + ' '.join(sorted({P.NAMES[p % 12] for p in snd}, key=P.NAMES.index)))
        else: row.append('-')
    act = [nm for nm, d in data.items() if any(bq - 0.12 <= n[0] < bq + ql - 0.12 for n in d['notes'])]
    print(f"{b:4d} {row[0]:34s}| {row[1]:34s}| {' '.join(a.replace(' ', '') for a in act)}")
print('\nLEADS (pitch@beat/len in quarter notes):')
for nm in LEADS:
    d = data.get(nm)
    if not d: continue
    print(f"== {nm}")
    by = {}
    for n in sorted(d['notes']):
        b, r = P.q_bar(n[0] + 0.12); by.setdefault(b, []).append(f"{P.nn(n[1])}@{r+1-0.12 if False else (n[0]-P.bar_qn(b))+1:.1f}/{(n[2] or 0):.1f}v{n[3]}")
    for b in sorted(by):
        ccs = ''
        for c in (1, 11):
            v = [x for q, x in d['cc'].get(c, []) if P.bar_qn(b) <= q < P.bar_qn(b + 1)]
            if v: ccs += f" cc{c}[{min(v)}-{max(v)}]"
        print(f"{b:4d}: {' '.join(by[b])} |{ccs}")
print('\nANOMALIES:')
for nm, d in data.items():
    low = [n for n in d['notes'] if n[3] <= 5 and nm not in ('VLN1 LEG', 'VC LEG', 'HN LEG', 'FL SSO', 'CL SOLO', 'OB SOLO')]
    if low: print(f"  {nm}: {len(low)} notas con vel<=5: " + ' '.join(f"{P.pos(n[0])}{P.nn(n[1])}v{n[3]}" for n in low[:14]))
    ov = [n for n in d['notes'] if len(n) > 4]
    if ov: print(f"  {nm}: solapes misma nota: " + ' '.join(f"{P.pos(n[0])}{P.nn(n[1])}" for n in ov[:10]))
    for c in (1,):
        pts = sorted(q for q in d['cc'].get(c, []) if qa <= q[0] < qb)
        if not pts or nm in PERC: continue
        lo = sorted({P.q_bar(n[0] + 0.12)[0] for n in d['notes'] if (n[2] or 0) > 1.5 and max([v for q, v in pts if n[0] - 0.05 <= q <= n[0] + n[2]] or [([v for q, v in pts if q <= n[0]] or [0])[-1]]) <= 6})
        if lo: print(f"  {nm}: notas largas con CC1 <= 6 todo el rato en c. {lo}")
        hi = sorted({P.q_bar(n[0] + 0.12)[0] for n in d['notes'] if (n[2] or 0) > 1.5 and min([v for q, v in pts if n[0] - 0.05 <= q <= n[0] + n[2]] or [0]) >= 118})
        if hi: print(f"  {nm}: notas largas con CC1 >= 118 todo el rato en c. {hi}")
