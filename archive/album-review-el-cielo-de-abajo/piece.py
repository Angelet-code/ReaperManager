"""piece.py OUT BAR0 BAR1 : active-take MIDI of the saved .rpp between project bars, any metre.
Positions are bar:eighth (1-based eighths inside the bar). Importable: load() -> tracks, helpers."""
import sys, json, math
RPP = r'A:\CERBATANA\Ableton\2026-11-04 Disco Arcane Zelda Wada\El cielo de abajo_002.rpp'
NAMES = 'C C# D Eb E F F# G Ab A Bb B'.split()
def nn(p): return f"{NAMES[p%12]}{p//12-1}"
lines = open(RPP, encoding='utf-8', errors='replace').read().splitlines()
TP = []; inT = False
for ln in lines:
    s = ln.strip()
    if s.startswith('<TEMPOENVEX'): inT = True; continue
    if inT:
        if s == '>': break
        if s.startswith('PT '):
            p = s.split(); TP.append((float(p[1]), float(p[2]), int(p[3]), int(p[4]) if len(p) > 4 else 0))
def t2q(t):
    q = 0.0
    for i, (t0, b0, sh, _) in enumerate(TP):
        t1, b1 = (TP[i+1][0], TP[i+1][1]) if i + 1 < len(TP) else (1e12, b0)
        e = min(t, t1)
        if e <= t0: break
        if sh == 0 and t1 < 1e12:
            be = b0 + (b1 - b0) * (e - t0) / (t1 - t0); q += (b0 + be) / 2 * (e - t0) / 60
        else: q += b0 * (e - t0) / 60
    return q
# metre map: [(qn_start, bar_start, qn_per_bar)]
MM = []
for t, b, sh, sig in TP:
    if sig:
        num, den = sig & 0xFFFF, sig >> 16; qpb = num * 4 / den; q = t2q(t)
        if MM:
            q0, bar0, l0 = MM[-1]; bar = bar0 + round((q - q0) / l0)
        else: bar = 1
        if not MM or MM[-1][2] != qpb: MM.append((q, bar, qpb))
def bar_qn(bar):
    m = [x for x in MM if x[1] <= bar][-1]; return m[0] + (bar - m[1]) * m[2]
def q_bar(q):
    m = [x for x in MM if x[0] <= q + 1e-6][-1]; b = int((q - m[0] + 1e-6) // m[2]); return m[1] + b, q - m[0] - b * m[2]
def pos(q): b, r = q_bar(q); return f"{b}:{r*2+1:.2f}"

def load(b0, b1):
    qa, qb = bar_qn(b0) - 0.5, bar_qn(b1 + 1)
    tracks = []; stack = []; tr = None; item = None; take = None
    for ln in lines:
        s = ln.strip()
        if s.startswith('<'):
            tag = s[1:].split()[0]; stack.append(tag)
            if tag == 'TRACK' and len(stack) == 2: tr = {'name': '', 'items': [], 'mute': 0, 'vol': ''}; tracks.append(tr)
            elif tag == 'ITEM':
                item = {'pos': 0.0, 'len': 0.0, 'mute': 0, 'takes': [], 'use': False}
                take = {'sel': False, 'name': '', 'ev': [], 'ppq': 960, 'tick': 0}; item['takes'].append(take)
            elif tag in ('X', 'x') and item and 'SOURCE' in stack: take['tick'] += int(s[1:].split()[1])
            continue
        if s == '>':
            tag = stack.pop() if stack else None
            if tag == 'ITEM':
                if item['use']: tr['items'].append(item)
                item = None
            continue
        if not stack: continue
        top = stack[-1]
        if top == 'TRACK' and len(stack) == 2:
            if s.startswith('NAME '): tr['name'] = s[5:].strip().strip('"')
            elif s.startswith('MUTESOLO '): tr['mute'] = int(s.split()[1])
            elif s.startswith('VOLPAN '): tr['vol'] = s
        elif top == 'ITEM':
            if s.startswith('POSITION '): item['pos'] = float(s.split()[1]); item['q0'] = t2q(item['pos'])
            elif s.startswith('LENGTH '):
                item['len'] = float(s.split()[1]); item['q1'] = t2q(item['pos'] + item['len'])
                item['use'] = item['q0'] < qb and item['q1'] > qa
            elif s.startswith('MUTE '): item['mute'] = int(s.split()[1])
            elif s.startswith('NAME '): take['name'] = s[5:].strip().strip('"')
            elif s == 'TAKE' or s.startswith('TAKE '):
                take = {'sel': 'SEL' in s, 'name': '', 'ev': [], 'ppq': 960, 'tick': 0}; item['takes'].append(take)
        elif top == 'SOURCE' and item is not None and item['use']:
            if s.startswith('HASDATA'): take['ppq'] = int(s.split()[2])
            elif s[:2] in ('E ', 'e ') or s[:3] in ('Em ', 'em '):
                p = s.split(); take['tick'] += int(p[1])
                take['ev'].append((take['tick'], int(p[2], 16), int(p[3], 16), int(p[4], 16)))
    return [t for t in tracks if t['items']]

def notes_cc(it):
    tk = next((x for x in it['takes'] if x['sel']), it['takes'][0]); q0 = it['q0']
    on = {}; notes = []; cc = {}
    for tick, st, d1, d2 in tk['ev']:
        q = q0 + tick / tk['ppq']; k = st & 0xF0
        if k == 0x90 and d2:
            if d1 in on: on[d1][2] = q - on[d1][0]; on[d1].append('OVERLAP')
            n = [q, d1, None, d2]; on[d1] = n; notes.append(n)
        elif k == 0x80 or (k == 0x90 and d2 == 0):
            n = on.pop(d1, None)
            if n: n[2] = q - n[0]
        elif k == 0xB0: cc.setdefault(d1, []).append((q, d2))
    return tk, notes, cc

if __name__ == '__main__':
    OUT, B0, B1 = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    out = [f"metre map {MM[:8]}"]
    for t in load(B0, B1):
        v = t['vol'].split(); db = 20 * math.log10(float(v[1])) if float(v[1]) > 0 else -150
        out.append(f"\n=== {t['name']}  fader {db:+.1f} dB  mute {t['mute']}")
        for it in t['items']:
            tk, notes, cc = notes_cc(it)
            out.append(f"-- item {pos(it['q0'])} -> {pos(it['q1'])} mute {it['mute']} take «{tk['name']}» ({len(it['takes'])} takes) ev {len(tk['ev'])}")
            bybar = {}
            for n in notes:
                b, r = q_bar(n[0] + 0.12)   # a note leading the barline by <0.12 qn belongs to the next bar
                if B0 <= b <= B1: bybar.setdefault(b, []).append(n)
            for b in sorted(bybar):
                bq = bar_qn(b); ql = bar_qn(b + 1) - bq
                txt = ' '.join(f"{nn(n[1])}@{(n[0]-bq)*2+1:.1f}/{(n[2] or 0)*2:.1f}v{n[3]}{'!' if len(n) > 4 else ''}" for n in sorted(bybar[b]))
                ccs = ''
                for c in (1, 11):
                    vals = [v for q, v in cc.get(c, []) if bq <= q < bq + ql]
                    if vals: ccs += f" cc{c}[{vals[0]} {min(vals)}-{max(vals)} {vals[-1]}]"
                out.append(f"{b:4d}: {txt} |{ccs}")
    open(OUT, 'w', encoding='utf-8').write('\n'.join(out)); print(len(out), 'lines')
