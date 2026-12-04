"""Read the saved option state of an SSO (Spitfire) Kontakt patch from a REAPER project, without opening the UI.
25 nov 2026.

usage: kontakt_options.py PROJECT.rpp TRACK [--all] [--dump DIR]

How it works:
- the track's first VST chunk (base64) holds Kontakt's NI container; the instrument is one 'DSIN' block compressed
  with FastLZ level 2 (header: u32 1, u32 raw size, u32 packed size);
- the unpacked block contains the (obfuscated) KSP script and, after it, the persistent variables as
  length-prefixed strings '$name value' (block 'Instrument' / 'Unified');
- option labels come from the script ('!label[i] := "..."' + '%ids[i] := get_ui_id($var)') and menus from
  'add_menu_item($var,"text",n)'. The obfuscated names are the same in every SSO patch of this build.
Prints label, variable, saved value (menu text when it is a menu). --dump writes the script text and the state.
"""
import sys, os, re, json, base64, struct, argparse


def fastlz2(d):
    out = bytearray(); ip = 0; n = len(d)
    ctrl = d[ip] & 31; ip += 1
    while True:
        if ctrl >= 32:
            ln = (ctrl >> 5) - 1
            ofs = (ctrl & 31) << 8
            if ln == 6:
                while True:
                    code = d[ip]; ip += 1; ln += code
                    if code != 255:
                        break
            code = d[ip]; ip += 1
            ref = len(out) - ofs - 1 - code
            ln += 3
            if code == 255 and ofs == (31 << 8):
                ofs = (d[ip] << 8) + d[ip + 1]; ip += 2
                ref = len(out) - ofs - 8191 - 1
            if ref < 0:
                raise ValueError('bad FastLZ reference')
            for k in range(ln):
                out.append(out[ref + k])
        else:
            ctrl += 1
            out += d[ip:ip + ctrl]; ip += ctrl
        if ip >= n:
            return bytes(out)
        ctrl = d[ip]; ip += 1


def track_chunk(rpp, track):
    lines = open(rpp, encoding='utf-8', errors='replace').read().split('\n')
    i = next(k for k, l in enumerate(lines) if l.strip() == f'NAME "{track}"')
    j = next(k for k in range(i, len(lines)) if lines[k].strip().startswith('<VST'))
    b64, k = [], j + 1
    while not lines[k].strip().startswith('>'):
        b64.append(lines[k].strip()); k += 1
    return b''.join(base64.b64decode(l) for l in b64)


def unpack(raw):
    pat = b'DSIN\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01\x00\x00\x00\x01'
    i = 0
    while True:
        j = raw.find(pat, i)
        if j < 0:
            raise ValueError('no compressed DSIN block')
        usize, csize = struct.unpack('<II', raw[j + 21:j + 29])
        s = j + 29
        if csize >= 100 and s + csize <= len(raw) and usize >= csize:
            out = fastlz2(raw[s:s + csize])
            if len(out) == usize:
                return out
        i = j + 4


def state(dec):
    k = dec.find(b'\x0a\x00\x00\x00Instrument')
    vals, j, miss = {}, k, 0
    while j < len(dec) - 4 and miss < 2000:
        L = int.from_bytes(dec[j:j + 4], 'little')
        if 1 <= L < 100000 and j + 4 + L <= len(dec):
            s = dec[j + 4:j + 4 + L]
            if all(32 <= c < 127 for c in s):
                p = s.decode().split(' ', 1)
                if len(p) == 2:
                    vals[p[0].lstrip('$%@!')] = p[1]
                j += 4 + L; miss = 0; continue
        j += 1; miss += 1
    return vals


def options(dec):
    txt = ''.join(ch if (32 <= ord(ch) < 127 or ch in '\n\t') else '\x00' for ch in dec.decode('latin-1'))
    lines = txt.split('\n')
    lr = next(i for i, l in enumerate(lines) if '"Legato related"' in l)
    starts = [i for i, l in enumerate(lines) if re.search(r'declare const \$\w+ := 617', l)] or [0]
    b0 = max([s for s in starts if s < lr] or [0]); b1 = min([s for s in starts if s > lr] + [len(lines)])
    lab, ctl, menus, kind = {}, {}, {}, {}
    for l in lines[b0:b1]:
        m = re.search(r'!\w+\[(\d+)\] := "(.*)"', l)
        if m: lab[int(m.group(1))] = m.group(2).strip()
        m = re.search(r'%\w+\[(\d+)\] := get_ui_id\(\$(\w+)\)', l)
        if m: ctl[int(m.group(1))] = m.group(2)
        m = re.search(r'add_menu_item\(\$(\w+),"(.*?)",(-?\d+)\)', l)
        if m: menus.setdefault(m.group(1), {})[m.group(3)] = m.group(2).strip()
        m = re.search(r'declare (ui_\w+) \$(\w+)', l)
        if m: kind[m.group(2)] = m.group(1)
    return lab, ctl, menus, kind, txt


# hidden/extended options whose labels are set elsewhere in the script (same obfuscated names in this SSO build)
EXTRA = {'dca1o': 'Speed class threshold 0 (ms)', 'kngh0': 'Speed class threshold 1 (ms)',
         'uf1gl': 'Speed class threshold 2 (ms)', 'xel0o': 'Speed class threshold 3 (ms)',
         '02wta': 'Speed class threshold 4 (ms)', 'lqlqg': 'Round robin menu', 'zdiqz': 'Short artic RTs menu',
         'im40w': 'Legato > octave menu', 'b30dh': 'Velocity response curve', 'iooxo': 'KS / UACC mode',
         'Opt__Preset': 'Options preset', 'dxenb': 'Sync to Tempo (shown as "Utilise TM" when Alt TM name = 1)'}

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('rpp'); ap.add_argument('track')
    ap.add_argument('--all', action='store_true'); ap.add_argument('--dump')
    a = ap.parse_args()
    dec = unpack(track_chunk(a.rpp, a.track))
    vals = state(dec)
    lab, ctl, menus, kind, txt = options(dec)
    rows = []
    for i in sorted(ctl):
        v = ctl[i]
        if v in vals and lab.get(i) and not re.fullmatch(r'[a-z0-9]+(_[a-z0-9]+)+', lab[i]):  # skip picture names
            rows.append((lab[i], v, vals[v]))
    for v, l in EXTRA.items():
        if v in vals:
            rows.append((l, v, vals[v]))
    for l, v, val in rows:
        shown = menus.get(v, {}).get(val, val) if v in menus else val
        print('%-45s $%-12s %s' % (l[:45], v, shown))
    if a.all:
        for v, val in sorted(vals.items()):
            print('  %-14s %s' % (v, val[:100]))
    if a.dump:
        os.makedirs(a.dump, exist_ok=True)
        open(os.path.join(a.dump, 'script.txt'), 'w', encoding='utf-8').write(txt)
        json.dump(vals, open(os.path.join(a.dump, 'state.json'), 'w'), indent=0)
