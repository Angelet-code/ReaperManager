"""Minimal standard-library MIDI reader: notes per track in quarter notes and seconds (tempo map aware)."""
import struct


def _vlq(b, i):
    v = 0
    while True:
        c = b[i]; i += 1
        v = (v << 7) | (c & 0x7F)
        if not c & 0x80:
            return v, i


def read_midi(path):
    data = open(path, 'rb').read()
    assert data[:4] == b'MThd'
    fmt, ntrk, div = struct.unpack('>HHH', data[8:14])
    i = 14
    tracks = []
    tempos = []  # (tick, us_per_qn)
    timesigs = []
    for _ in range(ntrk):
        assert data[i:i + 4] == b'MTrk'
        ln = struct.unpack('>I', data[i + 4:i + 8])[0]
        b = data[i + 8:i + 8 + ln]; i += 8 + ln
        t = 0; j = 0; run = None; name = ''
        on = {}; notes = []; ccs = []
        while j < len(b):
            dt, j = _vlq(b, j); t += dt
            st = b[j]
            if st == 0xFF:
                typ = b[j + 1]; l, k = _vlq(b, j + 2); payload = b[k:k + l]; j = k + l
                if typ == 0x03:
                    name = payload.decode('latin-1')
                elif typ == 0x51:
                    tempos.append((t, int.from_bytes(payload, 'big')))
                elif typ == 0x58:
                    timesigs.append((t, payload[0], 2 ** payload[1]))
                continue
            if st in (0xF0, 0xF7):
                l, k = _vlq(b, j + 1); j = k + l; continue
            if st & 0x80:
                run = st; j += 1
            s = run; hi = s & 0xF0; ch = s & 0x0F
            if hi in (0xC0, 0xD0):
                d = (b[j],); j += 1
            else:
                d = (b[j], b[j + 1]); j += 2
            if hi == 0x90 and d[1] > 0:
                on.setdefault((ch, d[0]), []).append((t, d[1]))
            elif hi == 0x80 or (hi == 0x90 and d[1] == 0):
                lst = on.get((ch, d[0]))
                if lst:
                    t0, v = lst.pop(0)
                    notes.append({'tick': t0, 'end': t, 'pitch': d[0], 'vel': v, 'ch': ch})
            elif hi == 0xB0:
                ccs.append({'tick': t, 'cc': d[0], 'value': d[1], 'ch': ch})
        notes.sort(key=lambda n: (n['tick'], n['pitch']))
        tracks.append({'name': name, 'notes': notes, 'cc': ccs})
    tempos.sort()
    if not tempos or tempos[0][0] > 0:
        tempos.insert(0, (0, 500000))

    def tick_to_s(tk):
        s = 0.0; last_t, last_us = tempos[0]
        for tt, us in tempos[1:]:
            if tt >= tk:
                break
            s += (tt - last_t) / div * last_us / 1e6; last_t, last_us = tt, us
        return s + (tk - last_t) / div * last_us / 1e6

    for tr in tracks:
        for n in tr['notes']:
            n['qn'] = n['tick'] / div; n['len_qn'] = (n['end'] - n['tick']) / div
            n['t'] = tick_to_s(n['tick']); n['dur'] = tick_to_s(n['end']) - n['t']
    return {'division': div, 'tempos': tempos, 'timesigs': timesigs, 'tracks': tracks}
