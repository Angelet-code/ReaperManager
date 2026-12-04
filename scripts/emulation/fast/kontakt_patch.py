"""Change saved SSO Kontakt option values in a COPY of a REAPER project, without the UI. 25 nov 2026.

usage: kontakt_patch.py SRC.rpp DST.rpp TRACK VAR=VALUE [VAR=VALUE ...] [--render1x N] [--drop-track NAME]
  VAR is the obfuscated persistent variable (see kontakt_options.py), e.g. 5pw0m=0 (Hall trigger off).
  VALUE must have the same number of characters as the saved one (e.g. 55 -> 20, 119 -> 000).

The instrument block is FastLZ-compressed. A value byte can be changed in place only when the compressor stored it
as a literal; the patch flips that byte in the compressed stream (same length, so no container size changes) and
then decompresses again to check that ONLY the requested variables changed (later back-references could copy the
byte). If a byte is not a literal, or other values change, it stops without writing anything.
Always work on a copy and open it as its own tab; never patch the user's projects.
"""
import sys, os, re, base64, struct, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kontakt_options import state

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst'); ap.add_argument('track'); ap.add_argument('sets', nargs='+')
ap.add_argument('--render1x', type=int, default=None); ap.add_argument('--drop-track', action='append', default=[])
a = ap.parse_args()


def fastlz2_trace(d):
    """FastLZ level 2 decode that also returns, for every output byte, the input offset of its literal (or -1)."""
    out = bytearray(); src = []; ip = 0; n = len(d)
    ctrl = d[ip] & 31; ip += 1
    while True:
        if ctrl >= 32:
            ln = (ctrl >> 5) - 1; ofs = (ctrl & 31) << 8
            if ln == 6:
                while True:
                    code = d[ip]; ip += 1; ln += code
                    if code != 255: break
            code = d[ip]; ip += 1
            ref = len(out) - ofs - 1 - code; ln += 3
            if code == 255 and ofs == (31 << 8):
                ofs = (d[ip] << 8) + d[ip + 1]; ip += 2
                ref = len(out) - ofs - 8191 - 1
            for k in range(ln):
                out.append(out[ref + k]); src.append(-1)
        else:
            ctrl += 1
            out += d[ip:ip + ctrl]; src += list(range(ip, ip + ctrl)); ip += ctrl
        if ip >= n:
            return bytes(out), src
        ctrl = d[ip]; ip += 1


def fastlz2_compress(data):
    """Greedy FastLZ level-2 encoder (near matches only, distance < 8191)."""
    n = len(data); out = bytearray(); lit = bytearray(); table = {}
    def flush():
        i = 0
        while i < len(lit):
            c = lit[i:i + 32]; out.append(len(c) - 1); out.extend(c); i += 32
        lit.clear()
    i = 0
    while i < n:
        if i + 3 <= n:
            key = data[i:i + 3]; ref = table.get(key); table[key] = i
            if ref is not None and i - ref - 1 < 8191:
                ln = 3
                while i + ln < n and data[ref + ln] == data[i + ln] and ln < 264:
                    ln += 1
                flush()
                d = i - ref - 1
                if ln < 9:
                    out.append(((ln - 2) << 5) + (d >> 8))
                else:
                    out.append((7 << 5) + (d >> 8)); rem = ln - 9
                    while rem >= 255:
                        out.append(255); rem -= 255
                    out.append(rem)
                out.append(d & 255)
                for q in range(i + 1, min(i + ln, n - 2)):
                    table[data[q:q + 3]] = q
                i += ln
                continue
        lit.append(data[i]); i += 1
    flush()
    out[0] |= (1 << 5)
    return bytes(out)


raw = open(a.src, 'rb').read().decode('utf-8', errors='surrogateescape')
lines = raw.split('\r\n')
ti = next(k for k, l in enumerate(lines) if l.strip() == f'NAME "{a.track}"')
vj = next(k for k in range(ti, len(lines)) if lines[k].strip().startswith('<VST'))
k = vj + 1; b64_idx = []
while not lines[k].strip().startswith('>'):
    b64_idx.append(k); k += 1
pieces = [base64.b64decode(lines[i].strip()) for i in b64_idx]
blob = bytearray(b''.join(pieces))
pat = b'DSIN\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01'
j = 0
while True:
    j = blob.find(pat, j)
    usize, csize = struct.unpack('<II', blob[j + 21:j + 29]); s = j + 29
    if csize >= 100 and s + csize <= len(blob) and usize >= csize:
        break
    j += 4
comp = bytearray(blob[s:s + csize]); comp[0] &= 0x1f
dec, src = fastlz2_trace(bytes(comp))
before = state(dec)
want = {}
dec_new = bytearray(dec)
for kv in a.sets:
    var, val = kv.split('=', 1)
    if var not in before:
        raise SystemExit(f'unknown variable {var}')
    if len(val) != len(before[var]):
        raise SystemExit(f'{var}: new value {val!r} must have {len(before[var])} characters (saved {before[var]!r})')
    rec = (f'${var} ' + before[var]).encode()
    pos = dec.find(struct.pack('<I', len(rec)) + rec, dec.find(b'\x0a\x00\x00\x00Instrument'))
    if pos < 0:
        raise SystemExit(f'{var}: record not found')
    vpos = pos + 4 + len(rec) - len(val)
    dec_new[vpos:vpos + len(val)] = val.encode()
    want[var] = val
after = state(bytes(dec_new))
changed = {v: (before[v], after.get(v)) for v in before if before[v] != after.get(v)}
if set(changed) != set(want) or any(after[v] != want[v] for v in want):
    raise SystemExit(f'unexpected side effects: {changed}')
# recompress the whole instrument block and fix every container size that encloses it
new = fastlz2_compress(bytes(dec_new))
from kontakt_options import fastlz2
if fastlz2(new) != bytes(dec_new):
    raise SystemExit('compressor round trip failed')
delta = len(new) - csize
block_end = s + csize
fixed = []
for off in range(0, j):
    v = struct.unpack_from('<I', blob, off)[0]
    if v >= csize and block_end <= off + v <= len(blob) + 16:
        struct.pack_into('<I', blob, off, v + delta); fixed.append((off, v))
struct.pack_into('<I', blob, j + 25, len(new))
segs_len = [len(p) for p in pieces]
# REAPER splits the chunk in segments (header / component state / trailer); a line shorter than 96 bytes ends one
bounds, acc, start = [], 0, 0
for n_ in segs_len:
    acc += n_
    if n_ != 96:
        bounds.append((start, acc)); start = acc
if start < acc:
    bounds.append((start, acc))
blob[s:block_end] = new
seg_new = [(b0, b1 + delta) if b0 <= s < b1 else ((b0 + delta, b1 + delta) if b0 > s else (b0, b1)) for (b0, b1) in bounds]
ind = lines[b64_idx[0]][:len(lines[b64_idx[0]]) - len(lines[b64_idx[0]].lstrip())]
new_lines = []
for (b0, b1) in seg_new:
    for q in range(b0, b1, 96):
        new_lines.append(ind + base64.b64encode(bytes(blob[q:min(q + 96, b1)])).decode())
lines[b64_idx[0]:b64_idx[-1] + 1] = new_lines
# check: decode what we wrote
chk = bytearray(b''.join(base64.b64decode(l.strip()) for l in new_lines))
cu, cc = struct.unpack('<II', chk[j + 21:j + 29])
cb = bytearray(chk[j + 29:j + 29 + cc]); cb[0] &= 0x1f
if state(fastlz2(bytes(cb))) != after:
    raise SystemExit('verification of the written chunk failed')
print('recompressed', csize, '->', len(new), 'bytes; size fields fixed at', [f for f, _ in fixed])
out = []; i = 0
while i < len(lines):
    l = lines[i]
    if l.startswith('  <TRACK'):
        e = i + 1
        while not lines[e].startswith('  >'):
            e += 1
        name = next((b.strip()[5:].strip().strip('"') for b in lines[i:i + 5] if b.strip().startswith('NAME ')), '')
        if name not in a.drop_track:
            out += lines[i:e + 1]
        i = e + 1; continue
    if a.render1x is not None and l.strip().startswith('RENDER_1X '):
        parts = l.split(); l = l[:len(l) - len(l.lstrip())] + 'RENDER_1X %d %s' % (a.render1x, ' '.join(parts[2:]))
    out.append(l); i += 1
open(a.dst, 'wb').write('\r\n'.join(out).encode('utf-8', errors='surrogateescape'))
print('patched', {v: changed[v] for v in changed}, '->', a.dst)
