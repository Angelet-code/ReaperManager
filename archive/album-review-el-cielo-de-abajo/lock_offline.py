"""lock_offline.py ID B0 B1 : compare a lock snapshot with the active takes of the SAVED .rpp (no bridge: usable while
other sessions keep the bridge busy and locks.py verify cannot run)."""
import sys, json
sys.stdout.reconfigure(encoding='utf-8'); sys.path.insert(0, __file__.rsplit('\\', 1)[0])
import piece as P
LID, B0, B1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
snap = json.load(open(rf'A:\CERBATANA\Ableton\2026-11-04 Disco Arcane Zelda Wada\locks\{LID}.json', encoding='utf8'))
q0, q1 = P.bar_qn(B0), P.bar_qn(B1 + 1)
tr = {t['name']: t for t in P.load(B0, B1)}
def interp(pts):
    def f(q):
        prev = None; nxt = None
        for a, v in pts:
            if a > q: nxt = (a, v); break
            prev = (a, v)
        if prev is None: return nxt[1]
        if nxt is None: return prev[1]
        return prev[1] + (nxt[1] - prev[1]) * (q - prev[0]) / (nxt[0] - prev[0])
    return f
bad = 0
for name, s in snap.items():
    notes = []; cc = []; tname = None
    for it in tr[name]['items']:
        tk = next((x for x in it['takes'] if x['sel']), it['takes'][0])
        for tick, st, d1, d2 in tk['ev']:
            q = it['q0'] + tick / tk['ppq']
            if not (q0 - 0.002 <= q < q1 - 0.002): continue
            tname = tk['name']
            if st & 0xF0 == 0x90 and d2 > 0: notes.append([round(q, 3), d1, d2])
            elif st == 0xB0 and d1 in (1, 11): cc.append([round(q, 3), d1, d2])
    a, b = sorted(notes), sorted(s['notes'])
    same = len(a) == len(b) and all(abs(x[0] - y[0]) < 0.004 and x[1:] == y[1:] for x, y in zip(a, b))
    ccd = 0
    for num in (1, 11):
        pa = sorted((q, v) for q, n, v in cc if n == num); pb = sorted((q, v) for q, n, v in s['cc'] if n == num)
        if not pa or not pb: continue
        fa, fb = interp(pa), interp(pb)
        for k in range(int((q1 - q0) * 8)):
            q = q0 + k / 8
            if pb[0][0] <= q <= pb[-1][0] and abs(round(fa(q)) - round(fb(q))) > 1: ccd += 1
    print(f"{name:10s} notas {'=' if same else 'CAMBIO'} ({len(a)}/{len(b)})  cc distintos {ccd}  toma «{tname}»")
    bad += (not same) or ccd > 0
print(f'cierre #{LID} intacto' if not bad else f'{bad} pistas distintas')
